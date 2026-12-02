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

# person: (id, household, marital unit id, age, bank assets, Social Security a year)
PEOPLE = {
    "a": (101, "tx", 9, 70, 3_000, 18_000),
    "b": (102, "tx", 9, 72, 1_000, 12_000),
    "c": (201, "de", 3, 80, 1_500, 30_000),
    "d": (202, "de", 7, 40, 20_000, 0),
    "e": (301, "wa", 5, 68, 50_000, 40_000),
    "f": (302, "wa", 5, 60, 0, 0),
    "g": (401, "ca", 1, 70, 2_000, 20_000),
    "h": (501, "tx2", 2, 85, 500, 60_000),  # income above Texas's special income limit
}
HOUSEHOLDS = {"tx": (14, "TX"), "de": (12, "DE"), "wa": (13, "WA"), "ca": (11, "CA"), "tx2": (15, "TX")}


def population_situation():
    people = {
        name: {
            "person_id": {Y: pid},
            "person_household_id": {Y: HOUSEHOLDS[h][0]},
            "person_marital_unit_id": {Y: unit},
            "age": {Y: age},
            "bank_account_assets": {Y: bank},
            "social_security_retirement": {Y: ss},
        }
        for name, (pid, h, unit, age, bank, ss) in PEOPLE.items()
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
    np.testing.assert_array_equal(s.target, [True, True, True, False, True, False, False, True])


@pytest.mark.parametrize("ownership", pop.OWNERSHIP)
@pytest.mark.parametrize("pass_number", [1, 2])
def test_branch_answers_equal_one_case_runs(sim, ownership, pass_number):
    s, _ = screen.structure(sim)
    values = {
        "age": s.age,
        **{f"model:{v}": arr(sim.calculate(v, Y)).astype(float) for v in pop.INCOME_VARIABLES},
        **{f"status:{v}": arr(sim.calculate(v, Y)).astype(bool) for v in pop.STATUS_VARIABLES},
    }
    resources = pop.assign_resources(s, ownership)
    applicant = pop.applicants(s, "alone", pass_number)
    person_inputs, unit_inputs = pop.screen_inputs(
        s, resources, applicant, "alone", pop.WA_VARIANTS["headline"]
    )
    name = f"test_{ownership}_{pass_number}"
    branch = sim.get_branch(name)
    screen.set_inputs(branch, person_inputs, unit_inputs)
    out = screen.read_outputs(branch, applicant)
    sim.branches.pop(name, None)
    partner = pop.spouse(s)
    seen = set()
    for k, i in enumerate(np.flatnonzero(applicant)):
        spouse = int(partner[i]) if partner[i] >= 0 else None
        members = [i] + ([spouse] if spouse is not None else [])
        case = Simulation(
            situation=hand.case_situation(
                str(s.state[i]), i, spouse, values, {j: resources[j] for j in members}
            )
        )
        for variable in hand.COMPARED:
            if variable == "medicaid_ltss_financial_pathway":
                ours = str(arr(case.calculate(variable, pop.MONTH, decode_enums=True))[0])
            else:
                ours = bool(arr(case.calculate(variable, pop.MONTH))[0])
            theirs = out[variable][k]
            assert ours == (str(theirs) if isinstance(ours, str) else bool(theirs)), (i, variable)
        seen.add((out["medicaid_ltss_financial_pathway"][k], bool(out[hand.COMPARED[1]][k])))
        assert float(arr(case.calculate("medicaid_ltss_countable_income", pop.MONTH))[0]) == pytest.approx(
            float(out["medicaid_ltss_countable_income"][k]), rel=1e-5, abs=0.01
        )
    if pass_number == 1:  # the cases cover an income failure and both pathways
        assert ("SPECIAL_INCOME", False) in seen
        assert any(pathway == "INSTITUTIONAL_MEDICALLY_NEEDY" for pathway, _ in seen)
