"""Piece B: the population file run through the monthly Medicaid LTSS screen.

Every choice here is fixed in ``docs/piece-b-validation-rule.md`` (the
addendum of 2 December 2026), written before this code: who is a target,
one applicant at a time with the spouse at home, the same-facility
sensitivity, the two ownership scenarios, Washington's assumed cost of care
and medical expenses, and the screen inputs. Functions here are plain numpy
on person arrays, so the property tests can run them without a simulation.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

MONTH = "2026-07"
YEAR = 2026
STATES = ("TX", "DE", "WA")
TARGET_AGE = 65
ONSET = (2026, 5)  # the stay began in May 2026, as in piece C
SAME_FACILITY_MONTHS = 3
OWNERSHIP = ("carrier", "pooled")
# Washington's medically needy route: (cost of care, medical expenses), $ a month.
WA_VARIANTS = {
    "headline": (9_000.0, 0.0),
    "cost_6000": (6_000.0, 0.0),
    "cost_12000": (12_000.0, 0.0),
    "expenses_1000": (9_000.0, 1_000.0),
}
ASSET_VARIABLES = ("bank_account_assets", "stock_assets", "bond_assets")
# Model values the screen reads outside its own folder (and that the hand
# checks pass through as given). ssi_unearned_income leaves out interest and
# dividends, which SSI excludes from July 2004 (20 CFR 416.1124(c)(22));
# ssi_gross_unearned_income adds them back, as the screen's own gross
# unearned income does.
INCOME_VARIABLES = (
    "ssi_unearned_income",
    "ssi_gross_unearned_income",
    "ssi_earned_income",
    "interest_income",
    "dividend_income",
)
STATUS_VARIABLES = ("is_blind", "meets_ssi_disability_criteria", "is_ssi_aged_blind_disabled")

OUTPUT_VARIABLES = (
    "medicaid_ltss_financial_pathway",
    "medicaid_ltss_assistance_unit_size",
    "medicaid_ltss_countable_income",
    "medicaid_ltss_special_income_limit",
    "is_medicaid_ltss_income_eligible",
    "medicaid_ltss_countable_resources",
    "medicaid_ltss_community_spouse_countable_resources",
    "medicaid_ltss_csra",
    "medicaid_ltss_couple_countable_resources_at_first_institutionalization",
    "wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization",
    "medicaid_ltss_csra_resource_eligible",
    "medicaid_ltss_home_equity_eligible",
    "is_medicaid_ltss_financial_threshold_eligible",
)


@dataclass(frozen=True)
class Structure:
    """People, by position, with the indices that tie them together."""

    person_id: np.ndarray  # int
    household: np.ndarray  # household index, 0..H-1
    marital_unit: np.ndarray  # marital unit index, 0..M-1
    age: np.ndarray
    state: np.ndarray  # two-letter code
    assets: np.ndarray  # bank + stock + bond, 2026

    @property
    def target(self) -> np.ndarray:
        return (self.age >= TARGET_AGE) & np.isin(self.state, STATES)

    def check(self) -> None:
        n = self.person_id.size
        for name in ("household", "marital_unit", "age", "state", "assets"):
            if getattr(self, name).shape != (n,):
                raise ValueError(f"{name} has the wrong shape")
        sizes = np.bincount(self.marital_unit)
        if sizes.max(initial=0) > 2:
            raise ValueError("a marital unit has more than two members")
        unit_household = np.full(sizes.size, -1)
        unit_household[self.marital_unit] = self.household
        if np.any(unit_household[self.marital_unit] != self.household):
            raise ValueError("a marital unit spans households")
        if np.unique(self.person_id).size != n:
            raise ValueError("person IDs repeat")


def indices(ids: np.ndarray) -> np.ndarray:
    """Position of each ID among the sorted unique IDs."""
    return np.unique(ids, return_inverse=True)[1].astype(np.int64)


def spouse(s: Structure) -> np.ndarray:
    """Each person's marital-unit partner's position, or -1."""
    order = np.lexsort((s.person_id, s.marital_unit))
    units = s.marital_unit[order]
    partner = np.full(s.person_id.size, -1, dtype=np.int64)
    same = units[1:] == units[:-1]
    first, second = order[:-1][same], order[1:][same]
    partner[first] = second
    partner[second] = first
    return partner


def applicants(s: Structure, mode: str, pass_number: int = 1) -> np.ndarray:
    """Who applies in this run.

    ``alone``: each target applies exactly once across passes 1 and 2. Pass 1
    takes the target with the lower person ID in each marital unit, pass 2
    the other target where both spouses are targets.
    ``same_facility``: both spouses, where both are targets.
    """
    partner = spouse(s)
    has_partner = partner >= 0
    partner_target = has_partner & s.target[np.where(has_partner, partner, 0)]
    if mode == "same_facility":
        return s.target & partner_target
    if mode != "alone":
        raise ValueError(mode)
    partner_id = np.where(has_partner, s.person_id[np.where(has_partner, partner, 0)], -1)
    second = partner_target & (partner_id < s.person_id)
    if pass_number == 1:
        return s.target & ~second
    if pass_number == 2:
        return s.target & second
    raise ValueError(pass_number)


def assign_resources(s: Structure, ownership: str) -> np.ndarray:
    """Each person's countable resources under an ownership scenario.

    ``carrier``: their own assets, as the file places them. ``pooled``: the
    household's total split equally across its marital units that contain a
    target, and within each such unit equally across its members; members of
    other units get 0.
    """
    assets = np.asarray(s.assets, dtype=np.float64)
    if ownership == "carrier":
        return assets.copy()
    if ownership != "pooled":
        raise ValueError(ownership)
    n_households = int(s.household.max(initial=-1)) + 1
    n_units = int(s.marital_unit.max(initial=-1)) + 1
    household_total = np.bincount(s.household, weights=assets, minlength=n_households)
    unit_has_target = (
        np.bincount(s.marital_unit, weights=s.target.astype(float), minlength=n_units) > 0
    )
    unit_household = np.full(n_units, -1, dtype=np.int64)
    unit_household[s.marital_unit] = s.household
    older_units = np.bincount(
        unit_household[unit_has_target & (unit_household >= 0)], minlength=n_households
    )
    unit_size = np.bincount(s.marital_unit, minlength=n_units)
    in_older_unit = unit_has_target[s.marital_unit]
    share = household_total[s.household] / np.maximum(older_units[s.household], 1)
    return np.where(in_older_unit, share / unit_size[s.marital_unit], 0.0)


def screen_inputs(
    s: Structure,
    resources: np.ndarray,
    applicant: np.ndarray,
    mode: str,
    wa: tuple[float, float],
) -> tuple[dict, dict]:
    """The screen's inputs for July 2026: (by person, by marital unit)."""
    n = s.person_id.size
    partner = spouse(s)
    has_partner = partner >= 0
    partner_resources = np.where(has_partner, resources[np.where(has_partner, partner, 0)], 0.0)
    alone = mode == "alone"
    community_spouse = applicant & has_partner & alone
    cost, expenses = wa
    # Same facility: Texas tests the couple as a unit of 2; Delaware derives
    # its own unit and ignores this input; Washington is modeled only with
    # one-person units, so its couples are two individual budgets.
    unit_size = np.where(
        applicant & has_partner & (mode == "same_facility") & (s.state == "TX"), 2, 1
    )
    person = {
        "medicaid_ltss_setting": np.where(applicant, "INSTITUTIONAL", "UNKNOWN"),
        "medicaid_ltss_waiver": np.full(n, "NONE"),
        "medicaid_ltss_is_initial_eligibility_determination": np.ones(n, dtype=bool),
        "medicaid_ltss_individual_countable_resources": resources.astype(np.float64),
        "medicaid_ltss_has_community_spouse": community_spouse,
        "medicaid_ltss_non_delaware_assistance_unit_size": unit_size.astype(np.int64),
        "medicaid_ltss_home_market_value": np.zeros(n),
        "medicaid_ltss_home_encumbrances": np.zeros(n),
        # No home in the file, so no ownership share. Delaware adds the
        # spouses' shares (one owner, DSSM 20320.7.C) and fails closed above 1,
        # so a share of 1 each would fail every Delaware couple without the
        # spouse-in-home exception.
        "medicaid_ltss_home_ownership_share": np.zeros(n),
        "medicaid_ltss_home_occupied_by_spouse": community_spouse,
        "medicaid_ltss_home_occupied_by_child_under_21": np.zeros(n, dtype=bool),
        "medicaid_ltss_home_occupied_by_blind_or_disabled_child": np.zeros(n, dtype=bool),
        "medicaid_ltss_home_equity_hardship_waiver": np.zeros(n, dtype=bool),
        "medicaid_ltss_couple_countable_resources_at_first_institutionalization": np.where(
            applicant & has_partner, resources + partner_resources, 0.0
        ),
        "wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization": np.where(
            applicant & has_partner, resources + partner_resources, 0.0
        ),
        "wa_medicaid_ltss_most_recent_institutionalization_start_year": np.full(n, ONSET[0]),
        "wa_medicaid_ltss_most_recent_institutionalization_start_month": np.full(n, ONSET[1]),
        "medicaid_ltss_cost_of_care": np.where(applicant & (s.state == "WA"), cost, 0.0),
        "medicaid_ltss_medically_needy_expenses": np.where(
            applicant & (s.state == "WA"), expenses, 0.0
        ),
    }
    n_units = int(s.marital_unit.max(initial=-1)) + 1
    both_apply = np.bincount(
        s.marital_unit, weights=applicant.astype(float), minlength=n_units
    ) >= 2
    together = both_apply & (mode == "same_facility")
    unit = {
        "medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility": together,
        "medicaid_ltss_spouses_months_in_same_institutional_facility": np.where(
            together, SAME_FACILITY_MONTHS, 0
        ).astype(np.int64),
        "medicaid_ltss_spouses_requesting_or_receiving_hcbs_at_same_address": np.zeros(
            n_units, dtype=bool
        ),
    }
    return person, unit


def gaps(
    state: np.ndarray,
    unit: np.ndarray,
    pathway: np.ndarray,
    income: np.ndarray,
    special_limit: np.ndarray,
    resources: np.ndarray,
    spouse_resources: np.ndarray,
    csra: np.ndarray,
    community_spouse: np.ndarray,
    wa: tuple[float, float],
    limits: dict,
) -> dict[str, np.ndarray]:
    """Threshold less value for the income and resource tests (as piece C)."""
    cost, expenses = wa
    medically_needy = pathway == "INSTITUTIONAL_MEDICALLY_NEEDY"
    income_gap = np.where(
        medically_needy, cost - np.maximum(income - expenses, 0.0), special_limit - income
    )
    individual_limit = np.where(
        state == "WA",
        limits["wa_individual"],
        np.where(unit == 2, limits["ssi_couple"], limits["ssi_individual"]),
    )
    tested = np.where(community_spouse, resources + spouse_resources, resources)
    threshold = np.where(community_spouse, csra + individual_limit, individual_limit)
    return {
        "income_gap": income_gap,
        "resources_tested": tested,
        "resource_threshold": threshold,
        "resource_gap": threshold - tested,
    }


def gap_disagreements(
    pathway: np.ndarray,
    income_gap: np.ndarray,
    income_eligible: np.ndarray,
    resource_gap: np.ndarray,
    resource_eligible: np.ndarray,
    tolerance: float = 0.01,
) -> dict[str, int]:
    """Modeled cases where a gap is nonfinite or contradicts the screen's own test.

    ``gaps`` re-derives each threshold, so a nonzero count means the gap
    figures misstate the screen and must not be reported. Exact boundary ties
    (``gap == 0``) must pass; values strictly below zero beyond ``tolerance``
    must fail, and values strictly above ``tolerance`` must pass.
    """
    modeled = pathway != "UNMODELED"

    def count(gap, eligible):
        gap = np.asarray(gap, dtype=np.float64)
        elig = np.asarray(eligible, bool)
        nonfinite = ~np.isfinite(gap)
        boundary_tie = np.isfinite(gap) & (gap == 0.0) & ~elig
        sign_mismatch = np.isfinite(gap) & (np.abs(gap) > tolerance) & ((gap > 0) != elig)
        return int(np.sum(modeled & (nonfinite | boundary_tie | sign_mismatch)))

    return {
        "income": count(income_gap, income_eligible),
        "resource": count(resource_gap, resource_eligible),
    }


def income_difference_explained(report: dict | None) -> bool:
    """Whether losses and rounding account for the whole difference between the screen's
    default income and SSI's gross income, for every person (the rule's additions of
    23 December 2026). `report` is run_population_screen.py's `default_against_gross`.
    """
    limits = {
        "largest_gap_from_floored_sources": 0.01,  # dollars a month
        "largest_share_among_those_without_a_loss": 1e-6,  # single precision holds about seven digits
        "largest_share_of_ssi_gross_from_its_sources": 1e-6,
        "records_with_a_missing_amount": 1,
    }
    return report is not None and all(name in report and 0 <= report[name] < limit for name, limit in limits.items())
