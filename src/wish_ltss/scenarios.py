"""Financing scenarios for H.R. 2082, which sets no dedicated financing.

Two scenarios, each as designed, plus an illustrative one:

- ``hr4289``: H.R. 4289 (117th Congress) section 5's levy on every worker:
  0.3% on employees' wages, 0.3% on employers' wages and 0.6% on
  self-employment income, all uncapped. It is a parameter reform: the levy
  adds to the existing Medicare rates, which the model's employer-incidence
  module and self-employment deduction factor already read.
- ``arc``: ARC/Oliver Wyman/GCG's solved 1.70% level rate on uncapped wages
  and self-employment income, split 0.85% employee and 0.85% employer, since
  ARC gives no split. People 61 or older at the program's start pay nothing.
  A rate parameter can't vary by age, so this is a structural reform.
- ``arc_all_workers``: ARC's rate on every worker, for illustration only.

The structural reform mirrors every reader of the three rate parameters at
the pinned commit (employee and self-employment Medicare tax, the
self-employment deduction factor, and the employer cost the incidence module
holds fixed), applied to liable people only. With nobody exempt it must
reproduce the parameter reform person by person; tests check that.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from policyengine_core.reforms import Reform
from policyengine_us.model_api import (
    USD,
    YEAR,
    Person,
    Variable,
    add,
    where,
)
from policyengine_us.variables.gov.simulation.employer_payroll_tax_incidence import (
    employer_payroll_tax_fixed_employer_cost_change as incidence,
)

START = "2026-01-01"
STOP = "2100-12-31"
PERIOD = f"{START}.{STOP}"

# 2026 current-law rates at the pin; tests check them against the system.
MEDICARE_EMPLOYEE = 0.0145
MEDICARE_EMPLOYER = 0.0145
MEDICARE_SELF_EMPLOYMENT = 0.029

# ARC's projection, and so its program, starts on 30 July 2025 (ARC report
# section 3). "61 or older at the start" is then everyone born before about
# August 1964: roughly 62 or older during calendar 2026. ``exempt_age`` is
# the age in the modeled year at which people stop paying.
ARC_START = "2025-07-30"
ARC_EXEMPT_AGE_COHORT = 62
ARC_EXEMPT_AGE_LITERAL = 61
NOBODY_EXEMPT = 10_000


@dataclass(frozen=True)
class Levy:
    """Surcharge rates on top of current law, and who is exempt."""

    name: str
    employee: float
    employer: float
    self_employment: float
    exempt_age: float = NOBODY_EXEMPT
    label: str = ""

    @property
    def has_exemption(self) -> bool:
        return self.exempt_age < NOBODY_EXEMPT


HR4289 = Levy(
    "hr4289",
    0.003,
    0.003,
    0.006,
    label="H.R. 4289 (117th) section 5: 0.3% + 0.3%, 0.6% self-employed, all workers",
)
ARC = Levy(
    "arc",
    0.0085,
    0.0085,
    0.017,
    exempt_age=ARC_EXEMPT_AGE_COHORT,
    label="ARC 1.70% (0.85% + 0.85%), exempt if older than 60 on 30 July 2025 (frame age 62+ in 2026)",
)
ARC_LITERAL_61 = Levy(
    "arc_exempt_61",
    0.0085,
    0.0085,
    0.017,
    exempt_age=ARC_EXEMPT_AGE_LITERAL,
    label="ARC 1.70%, exempt from frame age 61 in 2026 (sensitivity)",
)
ARC_ALL_WORKERS = Levy(
    "arc_all_workers",
    0.0085,
    0.0085,
    0.017,
    label="ARC 1.70% on every worker (illustrative only)",
)

LEVIES = {levy.name: levy for levy in (HR4289, ARC, ARC_LITERAL_61, ARC_ALL_WORKERS)}


def parameter_reform(levy: Levy) -> Reform:
    """The levy as changes to the three Medicare rate parameters.

    Exact only when nobody is exempt.
    """
    if levy.has_exemption:
        raise ValueError(f"{levy.name} exempts people by age; use structural_reform")
    return Reform.from_dict(
        {
            "gov.irs.payroll.medicare.rate.employee": {
                PERIOD: MEDICARE_EMPLOYEE + levy.employee
            },
            "gov.irs.payroll.medicare.rate.employer": {
                PERIOD: MEDICARE_EMPLOYER + levy.employer
            },
            "gov.irs.self_employment.rate.medicare": {
                PERIOD: MEDICARE_SELF_EMPLOYMENT + levy.self_employment
            },
        },
        country_id="us",
    )


def structural_reform(levy: Levy) -> type[Reform]:
    """The levy with an age exemption, as replacement formulas.

    Each formula is the pinned commit's formula plus the levy on liable
    people. The employer side can't go through ``employer_medicare_tax``: the
    incidence module refuses a formula it doesn't model. So the employer
    levy enters the employer cost the module holds fixed as one more
    uncapped component whose rate is the levy for liable people and zero for
    the exempt. Its revenue is reported from ``wish_employer_levy``.
    """
    employee_rate = levy.employee
    employer_rate = levy.employer
    se_rate = levy.self_employment
    exempt_age = levy.exempt_age

    def liable(person, period):
        return person("age", period) < exempt_age

    class wish_levy_liable(Variable):
        value_type = bool
        entity = Person
        label = "Liable for the WISH financing levy"
        definition_period = YEAR

        def formula(person, period, parameters):
            return liable(person, period)

    class wish_employer_levy(Variable):
        value_type = float
        entity = Person
        label = "Employer WISH financing levy"
        definition_period = YEAR
        unit = USD

        def formula(person, period, parameters):
            wages = person("payroll_tax_gross_wages", period)
            return employer_rate * wages * person("wish_levy_liable", period)

    class employee_medicare_tax(Variable):
        value_type = float
        entity = Person
        label = "employee-side health insurance payroll tax"
        documentation = (
            "Total liability for employee-side health insurance payroll tax, "
            "plus the WISH financing levy on liable people."
        )
        definition_period = YEAR
        unit = USD

        def formula(person, period, parameters):
            p = parameters(period).gov.irs.payroll.medicare.rate
            wages = person("payroll_tax_gross_wages", period)
            levy_rate = employee_rate * person("wish_levy_liable", period)
            return (p.employee + levy_rate) * wages

    class taxable_self_employment_income(Variable):
        value_type = float
        entity = Person
        label = "Taxable self-employment income"
        definition_period = YEAR
        unit = USD
        reference = "https://www.law.cornell.edu/uscode/text/26/1402#a"

        def formula(person, period, parameters):
            SEI_SOURCES = [
                "self_employment_income",
                "sstb_self_employment_income",
                "farm_operations_income",
                "partnership_self_employment_net_earnings",
            ]
            gross_sei = add(person, period, SEI_SOURCES)
            p = parameters(period).gov.irs
            combined_rate = (
                p.self_employment.rate.social_security
                + p.self_employment.rate.medicare
                + se_rate * person("wish_levy_liable", period)
            )
            deduction_rate = p.ald.misc.employer_share * combined_rate
            net_sei = gross_sei * (1 - deduction_rate)
            return where(net_sei < p.self_employment.net_earnings_exemption, 0, net_sei)

    class self_employment_medicare_tax(Variable):
        value_type = float
        entity = Person
        label = "Self-employment Medicare tax"
        definition_period = YEAR
        unit = USD
        reference = "https://www.law.cornell.edu/uscode/text/26/1401#b_1"

        def formula(person, period, parameters):
            p = parameters(period).gov.irs.self_employment.rate
            levy_rate = se_rate * person("wish_levy_liable", period)
            return (p.medicare + levy_rate) * person(
                "taxable_self_employment_income", period
            )

    class employer_payroll_tax_fixed_employer_cost_change(Variable):
        value_type = float
        entity = Person
        label = "wage change from an employer payroll tax reform"
        documentation = (
            "The pinned module's fixed-employer-cost wage change, with the "
            "employer WISH levy added to the reform's federal employer taxes "
            "as an uncapped component at the levy rate for liable people and "
            "zero for exempt people."
        )
        unit = USD
        definition_period = YEAR

        def formula(person, period, parameters):
            share = parameters(
                period
            ).gov.simulation.employer_payroll_tax_incidence.employee_share
            baseline = person.simulation.baseline
            if share == 0 or baseline is None:
                return 0
            baseline_schedule, reform_schedule = incidence.employer_cost_schedules(
                baseline.tax_benefit_system,
                person.simulation.tax_benefit_system,
                period,
                person.household("state_code", period),
            )
            baseline_fica, reform_fica = incidence.fica_pre_tax_totals(
                person, period, baseline
            )
            baseline_exclusions = incidence.payroll_wage_exclusions(
                person,
                period,
                baseline.tax_benefit_system,
                baseline_schedule.wage_rule,
                baseline_fica,
            )
            reform_exclusions = incidence.payroll_wage_exclusions(
                person,
                period,
                person.simulation.tax_benefit_system,
                reform_schedule.wage_rule,
                reform_fica,
            )
            levy_rate = employer_rate * np.asarray(
                person("wish_levy_liable", period), dtype=np.float64
            )
            reform_components = list(reform_schedule.components) + [
                (levy_rate, np.inf)
            ]
            if incidence.components_match(
                baseline_schedule.components, reform_components
            ) and np.array_equal(baseline_exclusions, reform_exclusions):
                return 0
            pay = person("employment_income_before_lsr", period) + person(
                "employment_income_behavioral_response", period
            )
            return incidence.fixed_employer_cost_wage_change(
                pay,
                baseline_exclusions,
                reform_exclusions,
                baseline_schedule.components,
                reform_components,
                share,
            )

    variables = (
        wish_levy_liable,
        wish_employer_levy,
        employee_medicare_tax,
        taxable_self_employment_income,
        self_employment_medicare_tax,
        employer_payroll_tax_fixed_employer_cost_change,
    )

    class wish_levy_reform(Reform):
        def apply(self):
            for variable in variables:
                if variable.__name__ in self.variables:
                    self.update_variable(variable)
                else:
                    self.add_variable(variable)

    wish_levy_reform.__name__ = f"wish_levy_{levy.name}"
    return wish_levy_reform


def reform_for(levy: Levy):
    """The reform each scenario runs with."""
    if levy.has_exemption:
        return structural_reform(levy)
    return parameter_reform(levy)


def surcharge(sim, levy: Levy, period: int) -> dict:
    """Each side's new levy: its rate times the reform's own base.

    Person-level arrays. The base is the reform simulation's: wages after the
    pass-through, and self-employment income after the reform's deduction
    factor. Liability follows the levy's exemption.
    """
    from wish_ltss import arr

    age = arr(sim.calculate("age", period)).astype(float)
    liable = age < levy.exempt_age
    wages = arr(sim.calculate("payroll_tax_gross_wages", period)).astype(float)
    se_base = arr(sim.calculate("taxable_self_employment_income", period)).astype(float)
    return {
        "employee": levy.employee * wages * liable,
        "employer": levy.employer * wages * liable,
        "self_employment": levy.self_employment * se_base * liable,
    }
