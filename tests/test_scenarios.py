"""Rules the financing scenarios must satisfy."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest
from policyengine_core.reforms import Reform
from policyengine_us import Simulation

from wish_ltss import arr
from wish_ltss.decompose import household_changes, leaf_values
from wish_ltss.scenarios import (
    ARC,
    ARC_ALL_WORKERS,
    ARC_EXEMPT_59,
    ARC_EXEMPT_60,
    ARC_EXEMPT_62,
    HR4289,
    MEDICARE_EMPLOYEE,
    MEDICARE_EMPLOYER,
    MEDICARE_SELF_EMPLOYMENT,
    NOBODY_EXEMPT,
    PERIOD,
    parameter_reform,
    structural_reform,
    surcharge,
)

YEAR = 2026

# Households spanning wage levels (below and above the Social Security cap),
# self-employment, ages either side of ARC's cutoff, and three states.
PEOPLE = [
    # (household, state, age, wages, self-employment income)
    ("h1", "TX", 30, 45_000, 0),
    ("h1", "TX", 28, 0, 20_000),
    ("h2", "DE", 60, 250_000, 0),
    ("h2", "DE", 62, 80_000, 15_000),
    ("h3", "WA", 61, 30_000, 60_000),
    ("h4", "CA", 45, 0, 0),
    ("h5", "NY", 67, 120_000, 0),
]


def population_situation(people=PEOPLE):
    situation = {
        "people": {},
        "tax_units": {},
        "spm_units": {},
        "families": {},
        "marital_units": {},
        "households": {},
    }
    for index, (household, state, age, wages, se) in enumerate(people):
        name = f"p{index}"
        situation["people"][name] = {
            "age": {YEAR: age},
            "employment_income": {YEAR: wages},
            "self_employment_income": {YEAR: se},
        }
        situation["tax_units"][f"tu{index}"] = {"members": [name]}
        situation["marital_units"][f"mu{index}"] = {"members": [name]}
        for group in ("spm_units", "families", "households"):
            entry = situation[group].setdefault(f"{household}", {"members": []})
            entry["members"].append(name)
        situation["households"][household]["state_code"] = {YEAR: state}
    return situation


# Income and deductions PEOPLE leaves out, one adult per household.
OTHER_INCOME = [
    {"farm_operations_income": 40_000},
    {"partnership_self_employment_net_earnings": 90_000},
    {"sstb_self_employment_income": 30_000, "self_employment_income": 5_000},
    {"employment_income": 70_000, "health_savings_account_payroll_contributions": 3_000},
    {"employment_income": 200_000, "pre_tax_health_insurance_premiums": 6_000, "farm_operations_income": -8_000},
]


def other_income_situation():
    states = ("TX", "DE", "WA", "CA", "NY")
    situation = population_situation([(f"h{i}", s, 45, 0, 0) for i, s in enumerate(states)])
    for index, inputs in enumerate(OTHER_INCOME):
        situation["people"][f"p{index}"] |= {name: {YEAR: value} for name, value in inputs.items()}
    return situation


def calc(sim, variable, period=YEAR):
    return arr(sim.calculate(variable, period)).astype(float)


# PolicyEngine stores computed values as float32, which carries about seven
# significant digits. Where a test compares values computed along different
# paths (not the same formula twice), it allows up to ten parts per million
# plus a cent.
FLOAT32 = dict(rtol=1e-5, atol=1e-2)


def test_current_law_rates_match_the_pin():
    sim = Simulation(situation=population_situation())
    p = sim.tax_benefit_system.parameters(f"{YEAR}-01-01").gov.irs
    assert p.payroll.medicare.rate.employee == MEDICARE_EMPLOYEE
    assert p.payroll.medicare.rate.employer == MEDICARE_EMPLOYER
    assert p.self_employment.rate.medicare == MEDICARE_SELF_EMPLOYMENT


COMPARED = [
    "employment_income",
    "payroll_tax_gross_wages",
    "employer_payroll_tax_fixed_employer_cost_change",
    "employee_medicare_tax",
    "taxable_self_employment_income",
    "self_employment_medicare_tax",
    "self_employment_social_security_tax",
    "income_tax",
    "state_income_tax",
    "household_net_income",
]


@pytest.mark.parametrize("people", [population_situation, other_income_situation])
@pytest.mark.parametrize("levy", [HR4289, ARC_ALL_WORKERS], ids=lambda l: l.name)
def test_structural_reform_matches_parameter_reform_when_nobody_exempt(levy, people):
    """A differential test: two implementations of the same levy agree."""
    unexempt = replace(levy, exempt_age=NOBODY_EXEMPT)
    by_parameter = Simulation(situation=people(), reform=parameter_reform(unexempt))
    by_structure = Simulation(situation=people(), reform=structural_reform(unexempt))
    for variable in COMPARED:
        np.testing.assert_allclose(
            calc(by_structure, variable), calc(by_parameter, variable), atol=1e-6, err_msg=variable
        )
    # The employer side: the parameter reform raises employer_medicare_tax;
    # the structural one leaves it at current law and reports the levy apart.
    np.testing.assert_allclose(
        calc(by_structure, "employer_medicare_tax") + calc(by_structure, "wish_employer_levy"),
        calc(by_parameter, "employer_medicare_tax"),
        atol=1e-6,
    )
    # And the wage change is not zero, so the comparison has teeth.
    assert calc(by_parameter, "employer_payroll_tax_fixed_employer_cost_change").min() < -1


def test_the_other_income_cases_reach_the_levys_bases():
    """Each case's income counts, and its deductions come off wages."""
    sim = Simulation(situation=other_income_situation())
    base = calc(sim, "taxable_self_employment_income")
    assert np.all(base[:3] > 0) and np.all(base[3:] == 0)
    np.testing.assert_allclose(calc(sim, "payroll_tax_gross_wages"), [0, 0, 0, 67_000, 194_000])


def test_exempt_people_pay_nothing_and_keep_their_income():
    for levy in (ARC_EXEMPT_60, ARC_EXEMPT_62):
        sim = Simulation(situation=population_situation(), reform=structural_reform(levy))
        base = sim.baseline
        age = calc(sim, "age")
        exempt = age >= levy.exempt_age
        assert exempt.any() and (~exempt).any()
        parts = surcharge(sim, levy, YEAR)
        for side in parts.values():
            assert np.all(side[exempt] == 0)
        wage_change = calc(sim, "employment_income") - calc(base, "employment_income")
        assert np.all(wage_change[exempt] == 0)
        for variable in ["employee_medicare_tax", "self_employment_tax"]:
            change = calc(sim, variable) - calc(base, variable)
            assert np.all(change[exempt] == 0), variable
        earns = (calc(base, "payroll_tax_gross_wages") > 0) & ~exempt
        assert np.all(wage_change[earns] < 0)


def test_cutoff_falls_at_stated_exempt_age():
    assert ARC_EXEMPT_59.exempt_age == 59
    assert ARC_EXEMPT_60.exempt_age == 60
    assert ARC_EXEMPT_62.exempt_age == 62
    sim59 = Simulation(
        situation=population_situation([("h", "TX", 58, 50_000, 0), ("h", "TX", 59, 50_000, 0)]),
        reform=structural_reform(ARC_EXEMPT_59),
    )
    parts59 = surcharge(sim59, ARC_EXEMPT_59, YEAR)
    assert parts59["employee"][0] > 0 and parts59["employee"][1] == 0
    sim60 = Simulation(
        situation=population_situation([("h", "TX", 59, 50_000, 0), ("h", "TX", 60, 50_000, 0)]),
        reform=structural_reform(ARC_EXEMPT_60),
    )
    parts60 = surcharge(sim60, ARC_EXEMPT_60, YEAR)
    assert parts60["employee"][0] > 0 and parts60["employee"][1] == 0
    sim62 = Simulation(
        situation=population_situation([("h", "TX", 61, 50_000, 0), ("h", "TX", 62, 50_000, 0)]),
        reform=structural_reform(ARC_EXEMPT_62),
    )
    parts62 = surcharge(sim62, ARC_EXEMPT_62, YEAR)
    assert parts62["employee"][0] > 0 and parts62["employee"][1] == 0


EMPLOYER_TAXES = [
    "employer_social_security_tax",
    "employer_medicare_tax",
    "employer_federal_unemployment_tax",
]


@pytest.mark.parametrize("levy", [HR4289, ARC_EXEMPT_60, ARC_EXEMPT_62], ids=lambda l: l.name)
def test_employer_cost_stays_fixed(levy):
    """Wages plus federal employer taxes don't change for any worker."""
    reform = parameter_reform(levy) if not levy.has_exemption else structural_reform(levy)
    sim = Simulation(situation=population_situation(), reform=reform)
    base = sim.baseline

    def cost(s, with_levy):
        total = calc(s, "employment_income") + sum(calc(s, v) for v in EMPLOYER_TAXES)
        if with_levy:
            total = total + calc(s, "wish_employer_levy")
        return total

    np.testing.assert_allclose(
        cost(sim, levy.has_exemption), cost(base, False), atol=1e-6
    )


def no_pass_through(levy, scale=1.0):
    return Reform.from_dict(
        {
            "gov.irs.payroll.medicare.rate.employee": {PERIOD: MEDICARE_EMPLOYEE + scale * levy.employee},
            "gov.irs.payroll.medicare.rate.employer": {PERIOD: MEDICARE_EMPLOYER + scale * levy.employer},
            "gov.irs.self_employment.rate.medicare": {
                PERIOD: MEDICARE_SELF_EMPLOYMENT + scale * levy.self_employment
            },
            "gov.simulation.employer_payroll_tax_incidence.employee_share": {PERIOD: 0},
        },
        country_id="us",
    )


def test_employee_surcharge_is_rate_times_wages_and_scales_with_the_rate():
    """With wages held fixed the surcharge is linear in the rate."""
    base = Simulation(situation=population_situation())
    wages = calc(base, "payroll_tax_gross_wages")
    changes = {}
    for scale in (1.0, 2.0, 0.5):
        sim = Simulation(situation=population_situation(), reform=no_pass_through(HR4289, scale))
        np.testing.assert_allclose(calc(sim, "payroll_tax_gross_wages"), wages)
        changes[scale] = calc(sim, "employee_medicare_tax") - calc(base, "employee_medicare_tax")
        np.testing.assert_allclose(changes[scale], scale * HR4289.employee * wages, **FLOAT32)
    np.testing.assert_allclose(changes[2.0], 2 * changes[1.0], **FLOAT32)
    np.testing.assert_allclose(changes[0.5], 0.5 * changes[1.0], **FLOAT32)


def test_surcharge_function_reproduces_the_levy_on_the_reform_base():
    sim = Simulation(situation=population_situation(), reform=parameter_reform(HR4289))
    parts = surcharge(sim, HR4289, YEAR)
    # The reform's employee Medicare tax is current law's rate plus the levy,
    # both on the reform's wages.
    wages = calc(sim, "payroll_tax_gross_wages")
    np.testing.assert_allclose(
        calc(sim, "employee_medicare_tax") - MEDICARE_EMPLOYEE * wages, parts["employee"], **FLOAT32
    )
    se = calc(sim, "taxable_self_employment_income")
    np.testing.assert_allclose(
        calc(sim, "self_employment_medicare_tax") - MEDICARE_SELF_EMPLOYMENT * se,
        parts["self_employment"],
        **FLOAT32,
    )


@pytest.mark.parametrize("levy", [HR4289, ARC, ARC_ALL_WORKERS], ids=lambda l: l.name)
def test_net_income_never_rises_for_anyone(levy):
    reform = structural_reform(levy) if levy.has_exemption else parameter_reform(levy)
    sim = Simulation(situation=population_situation(), reform=reform)
    change = calc(sim, "household_net_income") - calc(sim.baseline, "household_net_income")
    assert np.all(change <= 1e-6)


def test_higher_rate_never_raises_net_income():
    low = Simulation(situation=population_situation(), reform=parameter_reform(HR4289))
    high = Simulation(situation=population_situation(), reform=parameter_reform(ARC_ALL_WORKERS))
    assert np.all(calc(high, "household_net_income") <= calc(low, "household_net_income") + 1e-6)


@pytest.mark.parametrize("levy", [HR4289, ARC], ids=lambda l: l.name)
def test_decomposition_accounts_for_every_dollar(levy):
    reform = structural_reform(levy) if levy.has_exemption else parameter_reform(levy)
    sim = Simulation(situation=population_situation(), reform=reform)
    parts = surcharge(sim, levy, YEAR)
    to_household = {
        key: arr(sim.map_result(value, "person", "household")).astype(float)
        for key, value in parts.items()
    }
    leaf, groups = household_changes(
        leaf_values(sim, YEAR), leaf_values(sim.baseline, YEAR), to_household
    )
    # float32 values near $250,000 are 1.6 cents apart, and the identity sums
    # about a dozen of them, so allow a millionth of the household's income.
    income = np.abs(arr(sim.baseline.calculate("household_net_income", YEAR)).astype(float))
    assert np.all(np.abs(groups["unexplained"]) <= 1e-6 * income + FLOAT32["atol"]), groups["unexplained"]
    np.testing.assert_allclose(
        sum(v for k, v in leaf.items() if k != "net_income"), leaf["net_income"], **FLOAT32
    )
    assert groups["wages"].sum() < 0

