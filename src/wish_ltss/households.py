"""Household examples against PolicyEngine US's monthly Medicaid LTSS screen.

Each case sets its income, resources, home, marriage and facility stay
explicitly. Inputs it has no use for, such as income trusts, keep the screen's
defaults. Each case is a person 65 or older who has
been in a nursing facility for at least 30 consecutive days in July 2026
(``medicaid_ltss_setting = INSTITUTIONAL``), as a counterfactual. The screen
is financial only: it says nothing about functional eligibility, take-up,
spend-down over time, transfer look-back or patient liability.

Benefit cases are hypothetical. H.R. 2082 pays no benefit before a person
has six quarters of coverage counted from 2026 and has reached retirement
age (67), and it sets no dollar amount: the benefit is the median cost of
six hours a day of paid personal assistance, prorated by quarters of
coverage up to 40. We use ARC's modeled full benefit, $3,600 a month (ARC
report, Exhibit 1.1, 2025 dollars), and its six-quarter proration, $540.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

MONTH = "2026-07"
YEAR = "2026"

ARC_FULL_MONTHLY_BENEFIT = 3_600.0
EARLIEST_PRORATED_BENEFIT = ARC_FULL_MONTHLY_BENEFIT * 6 / 40

# Washington's medically needy route compares income less medical expenses
# with the cost of care, which the screen takes as an input. We have no
# sourced Washington rate here, so these are stated assumptions.
WA_COST_OF_CARE_ASSUMED = 9_000.0
WA_COST_OF_CARE_LOW = 3_000.0


@dataclass(frozen=True)
class Person:
    name: str
    age: int
    social_security_monthly: float = 0.0
    wages_annual: float = 0.0
    resources: float = 0.0
    applicant: bool = False
    in_facility: bool = False
    home_value: float = 0.0
    home_mortgage: float = 0.0
    home_share: float = 0.0
    lives_in_home: bool = False


@dataclass(frozen=True)
class Case:
    key: str
    description: str
    state: str
    people: tuple[Person, ...]
    married: bool = False
    community_spouse: bool = False
    couple_snapshot: float = 0.0  # couple's countable resources at onset
    onset: tuple[int, int] = (2026, 5)  # year, month the stay began
    same_facility_months: int = 0
    unit_size_outside_delaware: int = 1
    wa_cost_of_care: float = WA_COST_OF_CARE_ASSUMED
    wa_medical_expenses: float = 0.0
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def applicants(self):
        return [p for p in self.people if p.applicant]


def _person_inputs(case: Case, person: Person, extra_unearned=0.0, extra_resources=0.0):
    m, y = MONTH, YEAR
    inputs = {
        "age": {y: person.age},
        "social_security_retirement": {y: 12 * person.social_security_monthly},
        "employment_income": {y: person.wages_annual},
        # The screen's income, stated for the month rather than defaulted
        # from annual SSI-counted sources.
        "medicaid_ltss_reported_gross_unearned_income": {
            m: person.social_security_monthly + (extra_unearned if person.applicant else 0)
        },
        "medicaid_ltss_reported_gross_earned_income": {m: person.wages_annual / 12},
        "medicaid_ltss_individual_countable_resources": {
            m: person.resources + (extra_resources if person.applicant else 0)
        },
        "medicaid_ltss_setting": {m: "INSTITUTIONAL" if person.in_facility else "UNKNOWN"},
        "medicaid_ltss_waiver": {m: "NONE"},
        "medicaid_ltss_home_market_value": {m: person.home_value},
        "medicaid_ltss_home_encumbrances": {m: person.home_mortgage},
        "medicaid_ltss_home_ownership_share": {m: person.home_share},
        "medicaid_ltss_home_occupied_by_spouse": {
            m: bool(person.applicant and case.community_spouse and _spouse_in_home(case))
        },
        "medicaid_ltss_home_occupied_by_child_under_21": {m: False},
        "medicaid_ltss_home_occupied_by_blind_or_disabled_child": {m: False},
        "medicaid_ltss_home_equity_hardship_waiver": {m: False},
        "medicaid_ltss_has_community_spouse": {m: bool(person.applicant and case.community_spouse)},
        "medicaid_ltss_is_initial_eligibility_determination": {m: True},
        "medicaid_ltss_non_delaware_assistance_unit_size": {m: case.unit_size_outside_delaware},
        "medicaid_ltss_couple_countable_resources_at_first_institutionalization": {
            m: case.couple_snapshot
        },
        "wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization": {
            m: case.couple_snapshot
        },
        "wa_medicaid_ltss_most_recent_institutionalization_start_year": {m: case.onset[0]},
        "wa_medicaid_ltss_most_recent_institutionalization_start_month": {m: case.onset[1]},
        "medicaid_ltss_cost_of_care": {m: case.wa_cost_of_care if person.applicant else 0},
        "medicaid_ltss_medically_needy_expenses": {
            m: case.wa_medical_expenses if person.applicant else 0
        },
    }
    return inputs


def _spouse_in_home(case: Case) -> bool:
    return any(p.lives_in_home and not p.applicant for p in case.people)


def situation(case: Case, extra_unearned=0.0, extra_resources=0.0) -> dict:
    names = [p.name for p in case.people]
    people = {
        p.name: _person_inputs(case, p, extra_unearned, extra_resources) for p in case.people
    }
    marital_units = (
        {"couple": {"members": names}}
        if case.married
        else {f"mu_{n}": {"members": [n]} for n in names}
    )
    if case.married:
        marital_units["couple"].update(
            {
                "medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility": {
                    MONTH: case.same_facility_months > 0
                },
                "medicaid_ltss_spouses_months_in_same_institutional_facility": {
                    MONTH: case.same_facility_months
                },
                "medicaid_ltss_spouses_requesting_or_receiving_hcbs_at_same_address": {
                    MONTH: False
                },
            }
        )
    return {
        "people": people,
        "marital_units": marital_units,
        "tax_units": {"tax_unit": {"members": names}} if case.married else {
            f"tu_{n}": {"members": [n]} for n in names
        },
        "spm_units": {"spm_unit": {"members": names}},
        "families": {"family": {"members": names}},
        "households": {"household": {"members": names, "state_code": {YEAR: case.state}}},
    }


def base_cases() -> list[Case]:
    """Case types, each run in Texas, Delaware and Washington."""
    single = dict(
        married=False,
        unit_size_outside_delaware=1,
    )
    cases = [
        (
            "single_modest",
            "Single, 80, Social Security $1,600 a month, $1,500 in resources, renter",
            dict(**single, people=(Person("applicant", 80, 1_600, 0, 1_500, True, True),)),
        ),
        (
            "single_250_300",
            "Single, 80, Social Security $2,700 a month (between 250% and 300% of SSI), $1,500 in resources",
            dict(**single, people=(Person("applicant", 80, 2_700, 0, 1_500, True, True),)),
        ),
        (
            "single_above_300",
            "Single, 80, Social Security $3,300 a month (above 300% of SSI), $1,500 in resources",
            dict(**single, people=(Person("applicant", 80, 3_300, 0, 1_500, True, True),)),
        ),
        (
            "single_resources_12k",
            "Single, 80, Social Security $1,600 a month, $12,000 in countable resources",
            dict(**single, people=(Person("applicant", 80, 1_600, 0, 12_000, True, True),)),
        ),
        (
            "single_home_900k",
            "Single, 80, $1,600 a month, $1,500 in resources, owns a $900,000 home outright, nobody living in it",
            dict(
                **single,
                people=(
                    Person("applicant", 80, 1_600, 0, 1_500, True, True, 900_000, 0, 1.0),
                ),
            ),
        ),
        (
            "single_home_1250k",
            "Single, 80, $1,600 a month, $1,500 in resources, owns a $1,250,000 home outright, nobody living in it",
            dict(
                **single,
                people=(
                    Person("applicant", 80, 1_600, 0, 1_500, True, True, 1_250_000, 0, 1.0),
                ),
            ),
        ),
        (
            "couple_spouse_63",
            "Couple: applicant 70 in a facility ($1,500 a month, $10,000), community spouse 63 at home earning $48,000 ($50,000); $60,000 at onset; $350,000 home the spouse lives in",
            dict(
                married=True,
                community_spouse=True,
                couple_snapshot=60_000,
                unit_size_outside_delaware=1,
                people=(
                    Person("applicant", 70, 1_500, 0, 10_000, True, True, 350_000, 0, 0.5),
                    Person("spouse", 63, 0, 48_000, 50_000, False, False, 350_000, 0, 0.5, True),
                ),
            ),
        ),
        (
            "couple_spouse_58",
            "Same couple, but the community spouse is 58",
            dict(
                married=True,
                community_spouse=True,
                couple_snapshot=60_000,
                unit_size_outside_delaware=1,
                people=(
                    Person("applicant", 70, 1_500, 0, 10_000, True, True, 350_000, 0, 0.5),
                    Person("spouse", 58, 0, 48_000, 50_000, False, False, 350_000, 0, 0.5, True),
                ),
            ),
        ),
        (
            "couple_same_facility",
            "Couple, both 85, in the same facility for 3 months: $1,400 and $900 a month, $1,200 in resources each",
            dict(
                married=True,
                community_spouse=False,
                same_facility_months=3,
                unit_size_outside_delaware=2,
                people=(
                    Person("applicant", 85, 1_400, 0, 1_200, True, True),
                    Person("spouse", 85, 900, 0, 1_200, True, True),
                ),
            ),
        ),
    ]
    out = []
    for key, description, kwargs in cases:
        for state in ("TX", "DE", "WA"):
            kw = dict(kwargs)
            notes = []
            if state == "WA" and kw.get("unit_size_outside_delaware") == 2:
                # The screen models Washington only with one-person units.
                kw["unit_size_outside_delaware"] = 1
                notes.append("Washington couples are modeled as two individual budgets")
            out.append(
                Case(key=key, description=description, state=state, notes=tuple(notes), **kw)
            )
    # Washington's medically needy route with a low assumed cost of care.
    above = next(c for c in out if c.key == "single_above_300" and c.state == "WA")
    out.append(
        replace(
            above,
            key="single_above_300_low_cost",
            description=above.description + f"; cost of care assumed ${WA_COST_OF_CARE_LOW:,.0f}",
            wa_cost_of_care=WA_COST_OF_CARE_LOW,
        )
    )
    return out


SCREEN_VARIABLES = [
    "medicaid_ltss_financial_pathway",
    "medicaid_ltss_assistance_unit_size",
    "medicaid_ltss_countable_income",
    "medicaid_ltss_special_income_limit",
    "is_medicaid_ltss_income_eligible",
    "medicaid_ltss_countable_resources",
    "medicaid_ltss_community_spouse_countable_resources",
    "medicaid_ltss_csra",
    "medicaid_ltss_csra_resource_eligible",
    "medicaid_ltss_home_equity_eligible",
    "is_medicaid_ltss_financial_threshold_eligible",
]


def check_gaps(row: dict) -> None:
    """Fail if a gap this module works out contradicts the screen's own test."""
    for test in ("income", "resource", "equity"):
        gap = row[f"{test}_gap"]
        if gap is None:  # no home equity, or a spouse living in the home
            if not row["equity_eligible"]:
                raise RuntimeError(f"{row['case']} {row['state']}: fails on home equity without a gap")
        elif abs(gap) > 0.01 and (gap > 0) != row[f"{test}_eligible"]:
            raise RuntimeError(f"{row['case']} {row['state']}: {test} gap {gap} contradicts the screen")


def screen(sim, case: Case) -> list[dict]:
    """The screen's results and gaps for each applicant in ``case``."""
    from wish_ltss import arr

    p = sim.tax_benefit_system.parameters(MONTH)
    ltc = p.gov.hhs.medicaid.eligibility.long_term_care
    ssi_resources = p.gov.ssa.ssi.eligibility.resources.limit
    values = {}
    for variable in SCREEN_VARIABLES:
        result = sim.calculate(variable, MONTH)
        if variable == "medicaid_ltss_financial_pathway":
            result = sim.calculate(variable, MONTH, decode_enums=True)
        values[variable] = arr(result)
    rows = []
    for index, person in enumerate(case.people):
        if not person.applicant:
            continue
        get = {k: v[index] for k, v in values.items()}
        unit = int(get["medicaid_ltss_assistance_unit_size"])
        if case.state in ("TX", "DE"):
            resource_limit = ssi_resources.couple if unit == 2 else ssi_resources.individual
            equity_limit = min(ltc.home_equity.minimum_limit, ltc.home_equity.limit)
        else:
            resource_limit = ltc.financial.wa.resources.individual
            equity_limit = ltc.home_equity.limit
        pathway = str(get["medicaid_ltss_financial_pathway"])
        income = float(get["medicaid_ltss_countable_income"])
        if pathway == "INSTITUTIONAL_MEDICALLY_NEEDY":
            income_gap = case.wa_cost_of_care - max(income - case.wa_medical_expenses, 0)
            income_threshold = f"cost of care ${case.wa_cost_of_care:,.0f} (assumed)"
        else:
            income_gap = float(get["medicaid_ltss_special_income_limit"]) - income
            income_threshold = f"special income limit ${float(get['medicaid_ltss_special_income_limit']):,.0f}"
        resources = float(get["medicaid_ltss_countable_resources"])
        if case.community_spouse:
            couple_resources = resources + float(
                get["medicaid_ltss_community_spouse_countable_resources"]
            )
            resource_threshold = float(get["medicaid_ltss_csra"]) + resource_limit
            resource_gap = resource_threshold - couple_resources
            resources_tested = couple_resources
        else:
            resource_threshold = resource_limit
            resource_gap = resource_limit - resources
            resources_tested = resources
        # DSSM 20320.7.C treats spouses in Delaware as one owner by summing
        # the marital unit's ownership shares against the home's equity.
        ownership_share = (
            sum(p.home_share for p in case.people)
            if (case.state == "DE" and case.married)
            else person.home_share
        )
        equity = max(person.home_value - person.home_mortgage, 0) * ownership_share
        exception = case.community_spouse and _spouse_in_home(case)
        rows.append(
            {
                "case": case.key,
                "state": case.state,
                "applicant": person.name,
                "pathway": pathway,
                "unit_size": unit,
                "countable_income": income,
                "income_threshold": income_threshold,
                "income_gap": income_gap,
                "income_eligible": bool(get["is_medicaid_ltss_income_eligible"]),
                "resources_tested": resources_tested,
                "resource_threshold": resource_threshold,
                "csra": float(get["medicaid_ltss_csra"]),
                "resource_gap": resource_gap,
                "resource_eligible": bool(get["medicaid_ltss_csra_resource_eligible"]),
                "home_equity": equity,
                "equity_limit": equity_limit,
                "equity_gap": None if exception or equity == 0 else equity_limit - equity,
                "equity_exception": exception,
                "equity_eligible": bool(get["medicaid_ltss_home_equity_eligible"]),
                "passes": bool(get["is_medicaid_ltss_financial_threshold_eligible"]),
            }
        )
        check_gaps(rows[-1])
    return rows
