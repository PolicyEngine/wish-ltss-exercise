"""Piece B's adapter and the screen's own rules, as properties.

The adapter tests run on generated households, with no simulation. The
screen tests run the household API: a couple's resource limit is at least an
individual's, and passing never gets harder as resources fall.
"""

import numpy as np
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from wish_ltss import arr
from wish_ltss import population as pop


@st.composite
def structures(draw):
    """Households of one to four marital units of one or two people."""
    ids, households, units, ages, states, assets = [], [], [], [], [], []
    unit = 0
    for household in range(draw(st.integers(1, 6))):
        state = draw(st.sampled_from(["TX", "DE", "WA", "CA"]))
        for _ in range(draw(st.integers(1, 4))):
            for _ in range(draw(st.integers(1, 2))):
                ids.append(len(ids) * 7 + draw(st.integers(0, 6)))
                households.append(household)
                units.append(unit)
                ages.append(draw(st.integers(0, 95)))
                states.append(state)
                assets.append(draw(st.sampled_from([0.0, 0.0, 500.0, 2_500.0, 40_000.0, 1e6])))
            unit += 1
    s = pop.Structure(
        person_id=np.array(ids, dtype=np.int64),
        household=np.array(households, dtype=np.int64),
        marital_unit=np.array(units, dtype=np.int64),
        age=np.array(ages, dtype=float),
        state=np.array(states),
        assets=np.array(assets),
    )
    s.check()
    return s


@given(structures())
def test_carrier_keeps_each_persons_own_assets(s):
    np.testing.assert_array_equal(pop.assign_resources(s, "carrier"), s.assets)


@given(structures())
def test_pooled_conserves_household_assets_and_reaches_only_older_units(s):
    pooled = pop.assign_resources(s, "pooled")
    assert np.all(pooled >= 0)
    totals = np.bincount(s.household, weights=s.assets)
    assigned = np.bincount(s.household, weights=pooled, minlength=totals.size)
    with_target = np.unique(s.household[s.target])
    np.testing.assert_allclose(assigned[with_target], totals[with_target], rtol=1e-12, atol=1e-6)
    unit_has_target = np.bincount(s.marital_unit, weights=s.target.astype(float)) > 0
    assert np.all(pooled[~unit_has_target[s.marital_unit]] == 0)
    # Spouses in an older unit get equal shares.
    partner = pop.spouse(s)
    paired = partner >= 0
    np.testing.assert_allclose(pooled[paired], pooled[partner[paired]])
    # Every older unit within a household gets the same total pooled share.
    for hh in with_target:
        units = np.unique(s.marital_unit[(s.household == hh) & unit_has_target[s.marital_unit]])
        unit_totals = [pooled[s.marital_unit == u].sum() for u in units]
        np.testing.assert_allclose(unit_totals, totals[hh] / len(units), rtol=1e-12, atol=1e-6)


@given(structures())
def test_each_target_applies_exactly_once_across_the_two_passes(s):
    first = pop.applicants(s, "alone", 1)
    second = pop.applicants(s, "alone", 2)
    assert not np.any(first & second)
    np.testing.assert_array_equal(first | second, s.target)
    # Pass 1 has at most one applicant per marital unit, and so does pass 2.
    for chosen in (first, second):
        assert np.bincount(s.marital_unit[chosen]).max(initial=0) <= 1
    # Where both spouses are targets, the lower person ID applies in pass 1.
    partner = pop.spouse(s)
    paired_targets = s.target & (partner >= 0)
    both_targets = paired_targets & s.target[np.where(paired_targets, partner, 0)]
    if np.any(both_targets):
        idx = np.flatnonzero(both_targets)
        lower = s.person_id[idx] < s.person_id[partner[idx]]
        assert np.all(first[idx[lower]]) and np.all(second[idx[~lower]])


@given(structures())
def test_same_facility_takes_both_spouses_only_when_both_are_targets(s):
    together = pop.applicants(s, "same_facility")
    assume(together.any())
    partner = pop.spouse(s)
    assert np.all(partner[together] >= 0)
    assert np.all(s.target[partner[together]])
    np.testing.assert_array_equal(together[partner[together]], True)


@given(structures(), st.sampled_from(pop.OWNERSHIP))
def test_screen_inputs_follow_the_rule(s, ownership):
    resources = pop.assign_resources(s, ownership)
    partner = pop.spouse(s)
    for mode, number in (("alone", 1), ("alone", 2), ("same_facility", 1)):
        applicant = pop.applicants(s, mode, number)
        person, unit = pop.screen_inputs(s, resources, applicant, mode, pop.WA_VARIANTS["headline"])
        size = person["medicaid_ltss_non_delaware_assistance_unit_size"]
        community = person["medicaid_ltss_has_community_spouse"]
        snapshot = person["medicaid_ltss_couple_countable_resources_at_first_institutionalization"]
        paired = applicant & (partner >= 0)
        if mode == "alone":
            assert np.all(size == 1)
            np.testing.assert_array_equal(community, paired)
            assert not unit["medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility"].any()
        else:
            np.testing.assert_array_equal(size == 2, paired & (s.state == "TX"))
            assert not community.any()
            together = unit["medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility"]
            np.testing.assert_array_equal(together[s.marital_unit[applicant]], True)
        np.testing.assert_allclose(
            snapshot[paired], resources[paired] + resources[partner[paired]]
        )
        assert np.all(snapshot[~paired] == 0)
        cost = person["medicaid_ltss_cost_of_care"]
        np.testing.assert_array_equal(cost > 0, applicant & (s.state == "WA"))
        np.testing.assert_array_equal(person["medicaid_ltss_setting"] == "INSTITUTIONAL", applicant)
        share = person["medicaid_ltss_home_ownership_share"]
        assert np.all(np.bincount(s.marital_unit, weights=share) <= 1)


@given(structures())
def test_spouse_is_symmetric_and_within_the_marital_unit(s):
    partner = pop.spouse(s)
    paired = np.flatnonzero(partner >= 0)
    np.testing.assert_array_equal(partner[partner[paired]], paired)
    np.testing.assert_array_equal(s.marital_unit[partner[paired]], s.marital_unit[paired])
    sizes = np.bincount(s.marital_unit)
    np.testing.assert_array_equal(partner >= 0, sizes[s.marital_unit] == 2)


# The screen itself, through the household API.

MONTH = pop.MONTH


def _person(age, resources, applicant, community_spouse, unit_size, snapshot, state):
    m = MONTH
    return {
        "age": {"2026": age},
        "social_security_retirement": {"2026": 18_000},
        "medicaid_ltss_setting": {m: "INSTITUTIONAL" if applicant else "UNKNOWN"},
        "medicaid_ltss_waiver": {m: "NONE"},
        "medicaid_ltss_is_initial_eligibility_determination": {m: True},
        "medicaid_ltss_individual_countable_resources": {m: resources},
        "medicaid_ltss_has_community_spouse": {m: community_spouse},
        "medicaid_ltss_home_occupied_by_spouse": {m: community_spouse},
        "medicaid_ltss_non_delaware_assistance_unit_size": {m: unit_size},
        "medicaid_ltss_couple_countable_resources_at_first_institutionalization": {m: snapshot},
        "wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization": {m: snapshot},
        "wa_medicaid_ltss_most_recent_institutionalization_start_year": {m: pop.ONSET[0]},
        "wa_medicaid_ltss_most_recent_institutionalization_start_month": {m: pop.ONSET[1]},
        "medicaid_ltss_cost_of_care": {m: 9_000 if (applicant and state == "WA") else 0},
    }


def _run(state, people, married, same_facility=False):
    from policyengine_us import Simulation

    names = list(people)
    units = {"couple": {"members": names}} if married else {f"mu_{n}": {"members": [n]} for n in names}
    if married:
        units["couple"].update(
            {
                "medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility": {
                    MONTH: same_facility
                },
                "medicaid_ltss_spouses_months_in_same_institutional_facility": {
                    MONTH: pop.SAME_FACILITY_MONTHS if same_facility else 0
                },
            }
        )
    situation = {
        "people": people,
        "marital_units": units,
        "tax_units": {"tu": {"members": names}},
        "spm_units": {"spm": {"members": names}},
        "families": {"family": {"members": names}},
        "households": {"household": {"members": names, "state_code": {"2026": state}}},
    }
    sim = Simulation(situation=situation)
    return {
        "resource": arr(sim.calculate("medicaid_ltss_csra_resource_eligible", MONTH)),
        "passes": arr(sim.calculate("is_medicaid_ltss_financial_threshold_eligible", MONTH)),
    }


def single(state, resources):
    return _run(state, {"a": _person(80, resources, True, False, 1, 0, state)}, married=False)


def community_couple(state, own, spouse_resources):
    total = own + spouse_resources
    return _run(
        state,
        {
            "a": _person(80, own, True, True, 1, total, state),
            "b": _person(78, spouse_resources, False, False, 1, total, state),
        },
        married=True,
    )


def same_facility_couple(state, own, spouse_resources):
    total = own + spouse_resources
    return _run(
        state,
        {
            "a": _person(85, own, True, False, 2, total, state),
            "b": _person(85, spouse_resources, True, False, 2, total, state),
        },
        married=True,
        same_facility=True,
    )


# Amounts drawn where the answers change: near the $2,000 individual limit
# for one person, and up to past the spousal allowance for a couple. With
# ``assume`` every counted example reaches its assertion.
near_individual_limit = st.integers(0, 80).map(lambda k: 50.0 * k)  # $0 to $4,000
couple_totals = st.integers(0, 24).map(lambda k: 2_500.0 * k)  # $0 to $60,000 (spanning passing & failing CSRA floor band)
states = st.sampled_from(pop.STATES)


@settings(max_examples=12)
@given(states, near_individual_limit, st.integers(0, 100))
def test_a_couples_resource_test_is_no_harder_than_an_individuals(state, total, share):
    """If one person passes the resource test holding the total alone, a couple
    holding the same total, split any way, passes it too: with a spouse at home,
    and (Texas and Delaware) in the same facility."""
    assume(single(state, total)["resource"][0])
    own = total * share / 100
    assert community_couple(state, own, total - own)["resource"][0]
    if state != "WA":
        assert same_facility_couple(state, total / 2, total / 2)["resource"].all()


@settings(max_examples=12)
@given(states, near_individual_limit, st.floats(0, 1))
def test_one_persons_pass_never_gets_harder_as_resources_fall(state, high, fraction):
    """Lower resources never turn a pass into a fail."""
    assume(single(state, high)["passes"][0])
    assert single(state, high * fraction)["passes"][0]


@settings(max_examples=12)
@given(states, couple_totals, st.floats(0, 1), st.integers(0, 100))
def test_a_couples_pass_never_gets_harder_as_resources_fall(state, high, fraction, share):
    """Lower couple resources, with the snapshots falling with them, never turn a pass into a fail."""
    assume(community_couple(state, high * share / 100, high * (100 - share) / 100)["passes"][0])
    low = high * fraction
    assert community_couple(state, low * share / 100, low * (100 - share) / 100)["passes"][0]


@settings(max_examples=12)
@given(states, near_individual_limit, st.floats(0, 1), st.integers(0, 100))
def test_same_facility_pass_never_gets_harder_as_resources_fall(state, high, fraction, share):
    """Lower resources never turn a same-facility pass into a fail."""
    res = same_facility_couple(state, high * share / 100, high * (100 - share) / 100)["passes"]
    assume(res.all())
    low = high * fraction
    assert same_facility_couple(state, low * share / 100, low * (100 - share) / 100)["passes"].all()


@pytest.mark.parametrize("state", pop.STATES)
def test_the_screens_limits_order_as_expected(state):
    """Anchors the properties rest on: each conditional above holds for many of its draws."""
    assert single(state, 0)["resource"][0]
    assert single(state, 1_500)["passes"][0]
    assert not single(state, 1e6)["resource"][0]
    # A couple above the $2,000 individual limit still passes with CSRA.
    assert not single(state, 20_000)["resource"][0]
    assert community_couple(state, 10_000, 10_000)["passes"][0]
    # Past the $162,660 CSRA cap + $2,000 ($164,660) fails even with max allowance.
    assert not community_couple(state, 100_000, 100_000)["resource"][0]
    # Fixed $400,000 onset snapshot and $180,000 current resources distinguishes capped
    # ($162,660 + $2,000 = $164,660 -> fails) from uncapped ($200,000 + $2,000 -> would pass).
    capped_sit = {
        "people": {
            "a": {
                "age": {pop.YEAR: 75},
                "social_security_retirement": {pop.YEAR: 18_000},
                "medicaid_ltss_setting": {pop.MONTH: "INSTITUTIONAL"},
                "medicaid_ltss_waiver": {pop.MONTH: "NONE"},
                "medicaid_ltss_is_initial_eligibility_determination": {pop.MONTH: True},
                "medicaid_ltss_individual_countable_resources": {pop.MONTH: 90_000.0},
                "medicaid_ltss_has_community_spouse": {pop.MONTH: True},
                "medicaid_ltss_non_delaware_assistance_unit_size": {pop.MONTH: 1},
                "medicaid_ltss_couple_countable_resources_at_first_institutionalization": {
                    pop.MONTH: 400_000.0
                },
                "wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization": {
                    pop.MONTH: 400_000.0
                },
                "wa_medicaid_ltss_most_recent_institutionalization_start_year": {pop.MONTH: 2026},
                "wa_medicaid_ltss_most_recent_institutionalization_start_month": {pop.MONTH: 5},
                "medicaid_ltss_cost_of_care": {pop.MONTH: 9_000.0 if state == "WA" else 0.0},
            },
            "s": {
                "age": {pop.YEAR: 73},
                "medicaid_ltss_setting": {pop.MONTH: "UNKNOWN"},
                "medicaid_ltss_waiver": {pop.MONTH: "NONE"},
                "medicaid_ltss_is_initial_eligibility_determination": {pop.MONTH: True},
                "medicaid_ltss_individual_countable_resources": {pop.MONTH: 90_000.0},
                "medicaid_ltss_has_community_spouse": {pop.MONTH: False},
                "medicaid_ltss_non_delaware_assistance_unit_size": {pop.MONTH: 1},
            },
        },
        "marital_units": {"u": {"members": ["a", "s"]}},
        "tax_units": {"t": {"members": ["a", "s"]}},
        "spm_units": {"sp": {"members": ["a", "s"]}},
        "families": {"f": {"members": ["a", "s"]}},
        "households": {"h": {"members": ["a", "s"], "state_code": {pop.YEAR: state}}},
    }
    from policyengine_us import Simulation

    capped_sim = Simulation(situation=capped_sit)
    assert not bool(arr(capped_sim.calculate("medicaid_ltss_csra_resource_eligible", pop.MONTH))[0])
    assert float(arr(capped_sim.calculate("medicaid_ltss_csra", pop.MONTH))[0]) == pytest.approx(162_660.0)


def test_gap_disagreements_catches_nonfinite_and_exact_ties():
    pathway = np.array(["SPECIAL_INCOME", "SPECIAL_INCOME", "SPECIAL_INCOME", "UNMODELED"])
    inc_gap = np.array([0.0, np.nan, 100.0, np.nan])
    inc_elig = np.array([False, True, True, False])
    res_gap = np.array([100.0, 100.0, -50.0, 100.0])
    res_elig = np.array([True, True, True, False])
    # First row: gap==0 but eligible==False; second row: NaN; third row: res_gap=-50 but eligible=True; fourth: UNMODELED ignored.
    got = pop.gap_disagreements(pathway, inc_gap, inc_elig, res_gap, res_elig)
    assert got == {"income": 2, "resource": 1}


def screen_script():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "scripts" / "run_population_screen.py"
    spec = importlib.util.spec_from_file_location("run_population_screen", path)
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    return run


def test_only_losses_may_separate_the_screens_default_from_ssi_gross_income():
    run = screen_script()
    sources = {"social_security": np.array([24_000.0, 12_000.0, 0.0]), "rental_income": np.array([0.0, -6_000.0, -600.0])}
    gross = sum(sources.values())
    floored = np.array([2_000.0, 1_000.0, 0.0])
    report = run.default_against_gross(floored, gross, sources)
    assert report == {
        "records_that_differ": 2,
        "records_that_differ_without_a_loss": 0,
        "largest_gap_without_a_loss": 0.0,
        "largest_share_among_those_without_a_loss": 0.0,
        "largest_gap_from_floored_sources": 0.0,
        "largest_gap_of_ssi_gross_from_its_sources": 0.0,
        "largest_share_of_ssi_gross_from_its_sources": 0.0,
        "records_off_from_floored_sources_by_more_than_rounding": 0,
        "records_with_gross_off_by_more_than_rounding": 0,
        "records_with_a_missing_amount": 0,
        "records_with_a_loss_by_source": {"rental_income": 2},
    }
    assert pop.income_difference_explained(report)
    unexplained = run.default_against_gross(floored + np.array([5.0, 0.0, 0.0]), gross, sources)
    assert unexplained["records_that_differ_without_a_loss"] == 1
    assert unexplained["largest_gap_from_floored_sources"] == 5.0
    assert unexplained["largest_gap_without_a_loss"] == 5.0
    assert unexplained["largest_share_among_those_without_a_loss"] == 5.0 / 2_005.0
    assert not pop.income_difference_explained(unexplained)


def test_rounding_is_what_single_precision_allows_and_no_more():
    """At high incomes a dollar is more than rounding, and a cent a month can be less."""
    run = screen_script()

    def explained(sources, gross, default):
        stored = {k: np.array([v], dtype=np.float32).astype(np.float64) for k, v in sources.items()}
        single = lambda v: np.array([v], dtype=np.float32).astype(np.float64)  # noqa: E731
        return pop.income_difference_explained(run.default_against_gross(single(default), single(gross), stored))

    with_a_loss = {"pension": 1_200_000.0, "rental_income": -1.0}
    assert explained(with_a_loss, 1_199_999.0, 100_000.0)
    assert not explained(with_a_loss, 1_200_000.0, 100_000.0)
    assert explained({"pension": 3_600_001.0}, 3_600_001.0, 3_600_001.0 / 12)
    assert not explained({"pension": 3_600_001.0}, 3_600_001.0, 3_600_002.0 / 12)
    assert not explained({"pension": 24_000.0}, 24_000.0, 2_000.01)


@given(st.lists(st.floats(min_value=-200_000, max_value=2_000_000, width=32), min_size=1, max_size=18))
def test_the_engines_own_rounding_is_always_accepted(amounts):
    run = screen_script()
    stored = [np.float32(a) for a in amounts]
    gross = np.float32(0)
    for amount in stored:
        gross = np.float32(gross + amount)
    default = np.float32(sum(max(float(np.round(float(a), 2)) if abs(a) < 131_072 and abs(np.round(float(a), 2) - float(a)) <= np.spacing(abs(a)) / 2 else float(a), 0.0) for a in stored) / 12)
    report = run.default_against_gross(np.array([float(default)]), np.array([float(gross)]), {str(i): np.array([float(a)]) for i, a in enumerate(stored)})
    assert report["records_with_gross_off_by_more_than_rounding"] == 0
    assert report["records_off_from_floored_sources_by_more_than_rounding"] == 0


@pytest.mark.parametrize("gross", [0.0, 23_900.0, 24_000.0, float("nan"), float("inf")])
def test_a_loss_explains_only_its_own_dollars(gross):
    """A $12 rental loss can't account for a $24,000 difference."""
    run = screen_script()
    sources = {"pension": np.array([24_000.0]), "rental_income": np.array([-12.0])}
    default = np.array([2_000.0])
    assert pop.income_difference_explained(run.default_against_gross(default, np.array([23_988.0]), sources))
    assert not pop.income_difference_explained(run.default_against_gross(default, np.array([gross]), sources))
    assert not pop.income_difference_explained(run.default_against_gross(default, np.array([23_988.0]), {**sources, "rental_income": np.array([np.nan])}))


def test_the_run_goes_on_only_when_the_screens_own_default_is_plausible():
    run = screen_script()
    weight = np.ones(100)
    fine = np.where(np.arange(100) < 14, 0.0, 2_500.0)
    many_zeros = np.where(np.arange(100) < 15, 0.0, 2_500.0)
    assert run.income_summary(fine, weight) == {"median": 2_500.0, "zero_share": 0.14, "in_bands": True}
    for monthly in (many_zeros, fine * 0.3, fine * 2):
        assert not run.income_summary(monthly, weight)["in_bands"]
    good, bad = run.income_summary(fine, weight), run.income_summary(many_zeros, weight)
    assert run.may_run({"counts_match_rule": True, "income_check_passes": False, "screen_default": good})
    assert not run.may_run({"counts_match_rule": True, "income_check_passes": True, "screen_default": bad})
    assert not run.may_run({"counts_match_rule": False, "income_check_passes": True, "screen_default": good})
