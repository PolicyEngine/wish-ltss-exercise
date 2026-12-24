"""The population run's branch mechanism, on a few households, against one-case runs.

The population script sets every applicant's inputs as arrays on a branch of
one simulation. Here a small simulation with households in all three states,
couples, a non-target adult child, a non-target state, and marital-unit IDs
out of order goes through the script's own ``structure``, ``screen_inputs``
and branch code, and each applicant's answers must equal a one-case household
API run built by the hand-check script.
"""

import importlib.util
from pathlib import Path

import numpy as np
import pytest
from policyengine_us import Simulation

from wish_ltss import arr
from wish_ltss import population as pop

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


screen = load("run_population_screen")
hand = load("hand_check")
Y = pop.YEAR

# person: (id, household, marital unit id, age, bank assets, Social Security a year, taxable interest a year)
PEOPLE = {
    "a": (101, "tx", 9, 70, 3_000, 18_000, 0),
    "b": (102, "tx", 9, 72, 1_000, 12_000, 0),
    "c": (201, "de", 3, 80, 1_500, 30_000, 600),  # nonzero interest_income path
    "d": (202, "de", 7, 40, 20_000, 0, 0),  # non-target adult child whose assets pool to c
    "e": (301, "wa", 5, 68, 50_000, 40_000, 0),  # > 300% SSI -> WA medically needy
    "f": (302, "wa", 5, 60, 0, 0, 0),
    "g": (401, "ca", 1, 70, 2_000, 20_000, 0),  # non-target state
    "h": (501, "tx2", 2, 85, 500, 60_000, 0),  # income above Texas's special income limit
    "i": (601, "wa2", 4, 75, 1_000, 20_000, 0),  # a Washington couple, both targets
    "j": (602, "wa2", 4, 77, 1_500, 15_000, 0),
    "k": (701, "de2", 6, 66, 2_500, 24_000, 0),  # a Delaware couple, both targets
    "l": (702, "de2", 6, 90, 500, 9_000, 0),
    "m": (801, "tx3", 8, 74, 2_500, 18_000, 0),  # TX couple failing couple resource limit -> unit 1 fallback
    "n": (802, "tx3", 8, 76, 1_000, 12_000, 0),
    # WA high-income target ($114k/yr = $9,500/mo): fails cost_6000 & headline ($9k),
    # passes cost_12000 ($12k) and expenses_1000 ($9.5k - $1k <= $9k).
    "o": (901, "wa3", 10, 78, 1_000, 114_000, 0),
}
HOUSEHOLDS = {
    "tx": (14, "TX"),
    "de": (12, "DE"),
    "wa": (13, "WA"),
    "ca": (11, "CA"),
    "tx2": (15, "TX"),
    "wa2": (16, "WA"),
    "de2": (17, "DE"),
    "tx3": (18, "TX"),
    "wa3": (19, "WA"),
}
TARGETS = [True, True, True, False, True, False, False, True, True, True, True, True, True, True, True]


# Each person's unearned amounts for a year. "two_parts" is off by more than the limit unless its pension is taken apart.
INCOMES = {
    "several": {"social_security_retirement": 12_345.67, "taxable_private_pension_income": 8_000.01, "taxable_interest_income": 33.33, "rental_income": 1_200.10},
    "loss": {"social_security_retirement": 24_000.0, "rental_income": -6_000.0},
    "pension": {"taxable_private_pension_income": 3_600_001.0},
    "pensions": {"taxable_private_pension_income": 1_234_567.89, "tax_exempt_private_pension_income": 98_765.43, "taxable_public_pension_income": 222_222.22},
    "two_parts": {"taxable_private_pension_income": 118_952.55, "tax_exempt_private_pension_income": 70_492.37},
    "large_loss": {"taxable_private_pension_income": 1_200_000.0, "rental_income": -1.0},
}


def test_the_screens_default_is_rebuilt_exactly_from_the_engines_own_sources():
    """The production calculation on the engine's variables: right as it stands, and wrong with $1 a year more."""
    names = list(INCOMES)
    alone = {n: {"members": [n]} for n in names}
    sim = Simulation(
        situation={
            "people": {n: {"age": {Y: 80}, **{k: {Y: v} for k, v in amounts.items()}} for n, amounts in INCOMES.items()},
            **{unit: alone for unit in ("families", "marital_units", "spm_units", "tax_units")},
            "households": {n: {"members": [n], "state_code": {Y: "TX"}} for n in names},
        }
    )
    sources = {v: arr(sim.calculate(v, Y)).astype(np.float64) for v in screen.unearned_sources(sim)}
    exact = {v: screen.as_the_screen_adds(sim, v) for v in sources}
    gross = arr(sim.calculate("ssi_gross_unearned_income", Y)).astype(np.float64)
    default = screen.screen_default_income(sim)
    for name, amounts in INCOMES.items():
        assert np.isclose(sum(v[names.index(name)] for v in exact.values()), sum(amounts.values()), atol=0.07)

    def off(default, gross):
        report = screen.default_against_gross(default, gross, sources, exact)
        return report["records_off_from_floored_sources_by_more_than_rounding"], report["records_with_gross_off_by_more_than_rounding"]

    assert off(default, gross) == (0, 0)
    whole = screen.default_against_gross(default, gross, sources)  # each source as stored, not taken apart
    assert whole["records_off_from_floored_sources_by_more_than_rounding"] >= 1
    single = lambda v: v.astype(np.float32).astype(np.float64)  # noqa: E731
    assert off(single(default + 1 / 12), gross) == (len(names), 0)
    assert off(default, single(gross + 1)) == (0, len(names))


def population_situation():
    people = {
        name: {
            "person_id": {Y: pid},
            "person_household_id": {Y: HOUSEHOLDS[h][0]},
            "person_marital_unit_id": {Y: unit},
            "age": {Y: age},
            "bank_account_assets": {Y: bank},
            "social_security_retirement": {Y: ss},
            "taxable_interest_income": {Y: interest},
        }
        for name, (pid, h, unit, age, bank, ss, interest) in PEOPLE.items()
    }
    units = {}
    for name, (_, _, unit, *_rest) in PEOPLE.items():
        units.setdefault(f"mu{unit}", {"members": [], "marital_unit_id": {Y: unit}})["members"].append(name)
    households = {
        f"h_{h}": {
            "members": [n for n, p in PEOPLE.items() if p[1] == h],
            "household_id": {Y: hid},
            "state_code": {Y: state},
        }
        for h, (hid, state) in HOUSEHOLDS.items()
    }
    return {
        "people": people,
        "marital_units": units,
        "tax_units": {f"t_{h}": {"members": v["members"]} for h, v in households.items()},
        "spm_units": {f"s_{h}": {"members": v["members"]} for h, v in households.items()},
        "families": {f"f_{h}": {"members": v["members"]} for h, v in households.items()},
        "households": households,
    }


@pytest.fixture(scope="module")
def sim():
    return Simulation(situation=population_situation())


def test_structure_follows_the_simulations_unit_order(sim):
    s, _ = screen.structure(sim)
    unit_ids = arr(sim.calculate("marital_unit_id", Y))
    assert not np.array_equal(np.sort(unit_ids), unit_ids)  # the case this guards
    np.testing.assert_array_equal(unit_ids[s.marital_unit], arr(sim.calculate("person_marital_unit_id", Y)))
    np.testing.assert_array_equal(s.target, TARGETS)


def model_values(sim, s):
    return {
        "age": s.age,
        **{f"model:{v}": arr(sim.calculate(v, Y)).astype(float) for v in pop.INCOME_VARIABLES},
        **{f"status:{v}": arr(sim.calculate(v, Y)).astype(bool) for v in pop.STATUS_VARIABLES},
    }


def answers(case, row):
    got = {}
    for variable in hand.COMPARED:
        if variable == "medicaid_ltss_financial_pathway":
            got[variable] = str(arr(case.calculate(variable, pop.MONTH, decode_enums=True))[row])
        else:
            got[variable] = bool(arr(case.calculate(variable, pop.MONTH))[row])
    got["income"] = float(arr(case.calculate("medicaid_ltss_countable_income", pop.MONTH))[row])
    return got


def assert_same(got, out, k, where):
    for variable in hand.COMPARED:
        theirs = out[variable][k]
        theirs = str(theirs) if isinstance(got[variable], str) else bool(theirs)
        assert got[variable] == theirs, (where, variable)
    assert got["income"] == pytest.approx(float(out["medicaid_ltss_countable_income"][k]), rel=1e-5, abs=0.01)


def assert_gaps_agree(out, gap):
    counts = pop.gap_disagreements(
        out["medicaid_ltss_financial_pathway"],
        gap["income_gap"],
        out["is_medicaid_ltss_income_eligible"],
        gap["resource_gap"],
        out["medicaid_ltss_csra_resource_eligible"],
    )
    assert counts == {"income": 0, "resource": 0}
    # No home value anywhere, so nobody fails home equity (a Delaware couple
    # with ownership shares summing above 1 would fail closed).
    assert np.asarray(out["medicaid_ltss_home_equity_eligible"], bool).all()


@pytest.mark.parametrize("ownership", pop.OWNERSHIP)
@pytest.mark.parametrize("pass_number", [1, 2])
@pytest.mark.parametrize("wa_variant", list(pop.WA_VARIANTS))
def test_branch_answers_equal_one_case_runs(sim, ownership, pass_number, wa_variant):
    s, _ = screen.structure(sim)
    values = model_values(sim, s)
    limits = screen.resource_limits(sim)
    resources = pop.assign_resources(s, ownership)
    applicant, _, out, gap = screen.screen_run(
        sim, s, resources, "alone", pass_number, wa_variant, limits, f"test_{ownership}_{pass_number}_{wa_variant}"
    )
    assert_gaps_agree(out, gap)
    partner = pop.spouse(s)
    seen = set()
    by_pid = {}
    for k, i in enumerate(np.flatnonzero(applicant)):
        spouse = int(partner[i]) if partner[i] >= 0 else None
        members = [i] + ([spouse] if spouse is not None else [])
        sit = hand.case_situation(
            str(s.state[i]), i, spouse, values, {j: resources[j] for j in members}
        )
        cost, expenses = pop.WA_VARIANTS[wa_variant]
        sit["people"][f"p{i}"]["medicaid_ltss_cost_of_care"] = {
            pop.MONTH: cost if s.state[i] == "WA" else 0.0
        }
        sit["people"][f"p{i}"]["medicaid_ltss_medically_needy_expenses"] = {
            pop.MONTH: expenses if s.state[i] == "WA" else 0.0
        }
        case = Simulation(situation=sit)
        assert_same(answers(case, 0), out, k, i)
        seen.add((out["medicaid_ltss_financial_pathway"][k], bool(out[hand.COMPARED[1]][k])))
        by_pid[int(s.person_id[i])] = {
            "income": bool(out[hand.COMPARED[1]][k]),
            "resource": bool(out[hand.COMPARED[2]][k]),
            "both": bool(out[hand.COMPARED[4]][k]),
            "pathway": str(out[hand.COMPARED[0]][k]),
        }
    if pass_number == 1 and wa_variant == "headline":
        assert ("SPECIAL_INCOME", False) in seen
        assert any(pathway == "INSTITUTIONAL_MEDICALLY_NEEDY" for pathway, _ in seen)
        # Independent expectations:
        # pid 201 (DE, $30,000+$600=$2,550/mo > $2,485 limit; $1,500 carrier vs $10,750 pooled):
        # carrier passes resource only; pooled fails both income and resource (> $2,000).
        assert not by_pid[201]["income"]
        assert by_pid[201]["resource"] == (ownership == "carrier")
        # pid 301 (WA, $40k/12 = $3,333.33 -> INSTITUTIONAL_MEDICALLY_NEEDY, $50k < WA $74,529 threshold).
        assert by_pid[301]["pathway"] == "INSTITUTIONAL_MEDICALLY_NEEDY"
        assert by_pid[301]["both"]
        # pid 501 (TX, $5,000/mo > $2,982 -> fails income).
        assert not by_pid[501]["income"] and by_pid[501]["resource"]
    if pass_number == 1:
        # pid 901 (WA, $9,500/mo, $1k bank): eligibility MUST flip across WA variants.
        assert by_pid[901]["pathway"] == "INSTITUTIONAL_MEDICALLY_NEEDY"
        expected_901 = wa_variant in ("cost_12000", "expenses_1000")
        assert by_pid[901]["income"] is expected_901
        assert by_pid[901]["both"] is expected_901


def same_facility_situation(state, i, j, values, resources):
    """Both spouses institutional in the same facility for three months."""
    situation = hand.case_situation(state, i, j, values, resources)
    total = float(resources[i] + resources[j])
    for name in situation["people"]:
        person = situation["people"][name]
        m = pop.MONTH
        person["medicaid_ltss_setting"] = {m: "INSTITUTIONAL"}
        person["medicaid_ltss_has_community_spouse"] = {m: False}
        person["medicaid_ltss_home_occupied_by_spouse"] = {m: False}
        person["medicaid_ltss_non_delaware_assistance_unit_size"] = {m: 2 if state == "TX" else 1}
        person["medicaid_ltss_couple_countable_resources_at_first_institutionalization"] = {m: total}
        person["wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization"] = {m: total}
        person["medicaid_ltss_cost_of_care"] = {m: pop.WA_VARIANTS["headline"][0] if state == "WA" else 0.0}
    unit = situation["marital_units"]["unit"]
    unit["medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility"] = {
        pop.MONTH: True
    }
    unit["medicaid_ltss_spouses_months_in_same_institutional_facility"] = {pop.MONTH: pop.SAME_FACILITY_MONTHS}
    return situation


@pytest.mark.parametrize("ownership", pop.OWNERSHIP)
def test_same_facility_branch_answers_equal_one_case_runs(sim, ownership):
    s, _ = screen.structure(sim)
    values = model_values(sim, s)
    limits = screen.resource_limits(sim)
    resources = pop.assign_resources(s, ownership)
    applicant, community, out, gap = screen.screen_run(
        sim, s, resources, "same_facility", 1, "headline", limits, f"test_same_{ownership}"
    )
    assert not community.any()
    assert_gaps_agree(out, gap)
    index = np.flatnonzero(applicant)
    assert sorted(s.state[index].tolist()) == ["DE", "DE", "TX", "TX", "TX", "TX", "WA", "WA"]
    size = out["medicaid_ltss_assistance_unit_size"]
    state = s.state[index]
    pids = s.person_id[index]
    assert np.all(size[state == "WA"] == 1)  # two individual budgets
    assert np.all(size[state == "DE"] == 2)  # a couple unit for the first six months
    # TX couple tx3 (pids 801/802, combined $3,500 > $3,000) must fall back to unit 1 (G-6120).
    assert np.all(size[(pids == 801) | (pids == 802)] == 1)
    assert np.all(np.isin(size[state == "TX"], [1, 2]))
    partner = pop.spouse(s)
    for k, i in enumerate(index):
        j = int(partner[i])
        case = Simulation(
            situation=same_facility_situation(str(s.state[i]), i, j, values, {i: resources[i], j: resources[j]})
        )
        assert_same(answers(case, 0), out, k, i)
