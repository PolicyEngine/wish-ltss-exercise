"""Piece D: steady-state beneficiary MOOP-reduction and dual-side WISH interactions.

Once H.R. 2082 benefits vest and pay out alongside a financing levy, a
beneficiary's out-of-pocket long-term care spending (MOOP) can fall, shifting
multiple tax and means-tested transfer rules on the same unified engine:

1. Federal itemized medical expense deduction (IRC §213, 7.5% AGI floor);
2. State medical expense deductions (e.g., NJ's 2% gross-income floor and
   DE's Schedule A conformity, contrasted with TX and WA's zero income tax);
3. SNAP elderly/disabled excess medical expense deduction (7 CFR 273.9(d)(3));
4. HUD / Section 8 adjusted income and housing assistance payment
   (24 CFR 5.611);
5. Supplemental Poverty Measure (SPM) net income, which deducts MOOP directly.

Under H.R. 2082 §235(h), WISH benefits are excluded from SNAP, HUD, and
Medicaid countable income/resources. Potential federal income taxation of cash
benefits under IRC §86 is omitted; tax changes here isolate the loss of
medical-expense deductions (and, in the dual-side couple case, simultaneous
employer/employee payroll levy incidence under ARC 1.70%).
"""

from __future__ import annotations

from dataclasses import dataclass

from wish_ltss import pins

YEAR = pins.YEAR
STATES = ("TX", "DE", "WA", "NJ")
# Representative populous county per state (5-digit string) for SPM housing subsidy cap.
COUNTY_FIPS = {
    "TX": "48201",  # Harris County (Houston)
    "DE": "10003",  # New Castle County (Wilmington)
    "WA": "53033",  # King County (Seattle)
    "NJ": "34003",  # Bergen County
}
FULL_WISH_ANNUAL = 3_600.0 * 12  # ARC Exhibit 1.1 ($3,600/mo, 2025 dollars)
MIN_WISH_ANNUAL = 540.0 * 12  # 6/40 prorated minimum ($540/mo)


@dataclass(frozen=True)
class MoopCase:
    """One constructed steady-state household archetype for 2026."""

    name: str
    description: str
    applicant_age: int
    applicant_ss: float
    applicant_pension: float
    applicant_moop: float
    applicant_bank: float = 1_500.0
    spouse_age: int | None = None
    spouse_wages: float = 0.0
    spouse_bank: float = 0.0
    takes_up_snap: bool = False
    receives_hud: bool = False
    rent: float = 0.0
    wish_annual: float = FULL_WISH_ANNUAL
    oop_offset_shares: tuple[float, ...] = (1.0, 0.5)
    apply_arc_levy: bool = False


CASES: tuple[MoopCase, ...] = (
    MoopCase(
        name="itemizing_retiree_middle",
        description="Single 78yo, $80k pension + $24k SS, $72k/yr paid LTC MOOP",
        applicant_age=78,
        applicant_ss=24_000.0,
        applicant_pension=80_000.0,
        applicant_moop=72_000.0,
        wish_annual=FULL_WISH_ANNUAL,
        oop_offset_shares=(1.0, 0.5),
    ),
    MoopCase(
        name="itemizing_retiree_high",
        description="Single 78yo, $160k pension + $36k SS, $108k/yr nursing-home MOOP",
        applicant_age=78,
        applicant_ss=36_000.0,
        applicant_pension=160_000.0,
        applicant_moop=108_000.0,
        wish_annual=FULL_WISH_ANNUAL,
        oop_offset_shares=(1.0, 0.5),
    ),
    MoopCase(
        name="modest_retiree_snap_min",
        description="Single 78yo, $18k SS, $12k/yr home-care MOOP, SNAP, $540/mo WISH",
        applicant_age=78,
        applicant_ss=18_000.0,
        applicant_pension=0.0,
        applicant_moop=12_000.0,
        applicant_bank=1_500.0,
        takes_up_snap=True,
        wish_annual=MIN_WISH_ANNUAL,
        oop_offset_shares=(1.0, 0.5),
    ),
    MoopCase(
        name="modest_retiree_snap_hud_full",
        description="Single 78yo, $18k SS, $12k/yr home-care MOOP, SNAP + HUD voucher, $3,600/mo WISH",
        applicant_age=78,
        applicant_ss=18_000.0,
        applicant_pension=0.0,
        applicant_moop=12_000.0,
        applicant_bank=1_500.0,
        takes_up_snap=True,
        receives_hud=True,
        rent=18_000.0,
        wish_annual=FULL_WISH_ANNUAL,
        oop_offset_shares=(1.0,),
    ),
    MoopCase(
        name="couple_both_in_effect_arc",
        description="Couple: 72yo beneficiary ($18k SS, $72k MOOP, $3,600/mo WISH) + 58yo worker ($90k wages) paying ARC 1.70%",
        applicant_age=72,
        applicant_ss=18_000.0,
        applicant_pension=0.0,
        applicant_moop=72_000.0,
        applicant_bank=10_000.0,
        spouse_age=58,
        spouse_wages=90_000.0,
        spouse_bank=50_000.0,
        wish_annual=FULL_WISH_ANNUAL,
        oop_offset_shares=(1.0, 0.5),
        apply_arc_levy=True,
    ),
    MoopCase(
        name="couple_financing_only_arc",
        description="Comparator couple: 72yo non-beneficiary ($18k SS, $0 MOOP, $0 WISH) + 58yo worker ($90k wages) paying ARC 1.70%",
        applicant_age=72,
        applicant_ss=18_000.0,
        applicant_pension=0.0,
        applicant_moop=0.0,
        applicant_bank=10_000.0,
        spouse_age=58,
        spouse_wages=90_000.0,
        spouse_bank=50_000.0,
        wish_annual=0.0,
        oop_offset_shares=(1.0,),
        apply_arc_levy=True,
    ),
)


def moop_reduction(case: MoopCase, oop_offset_share: float) -> float:
    """Dollar reduction in unreimbursed medical out-of-pocket expenses."""
    return min(case.applicant_moop, case.wish_annual * oop_offset_share)


def situation(case: MoopCase, state: str, moop_override: float | None = None) -> dict:
    """Build a PolicyEngine US 2026 household situation for ``case`` in ``state``."""
    moop = case.applicant_moop if moop_override is None else moop_override
    people: dict[str, dict] = {
        "applicant": {
            "age": {YEAR: case.applicant_age},
            "social_security_retirement": {YEAR: case.applicant_ss},
            "taxable_private_pension_income": {YEAR: case.applicant_pension},
            "other_medical_expenses": {YEAR: moop},
            "bank_account_assets": {YEAR: case.applicant_bank},
        }
    }
    if case.receives_hud:
        # Use pre_subsidy_rent so policyengine-us computes tenant-paid rent
        # dynamically as pre_subsidy_rent - housing_assistance (which SNAP's
        # shelter deduction then reads as tenant-paid rent).
        people["applicant"]["pre_subsidy_rent"] = {YEAR: case.rent}
    else:
        people["applicant"]["rent"] = {YEAR: case.rent}
    members = ["applicant"]
    if case.spouse_age is not None:
        people["spouse"] = {
            "age": {YEAR: case.spouse_age},
            "employment_income": {YEAR: case.spouse_wages},
            "bank_account_assets": {YEAR: case.spouse_bank},
        }
        members.append("spouse")

    spm_unit: dict = {
        "members": members,
        "takes_up_snap_if_eligible": {YEAR: case.takes_up_snap},
        "takes_up_housing_assistance_if_eligible": {YEAR: case.receives_hud},
        "receives_housing_assistance": {YEAR: case.receives_hud},
    }
    if case.receives_hud:
        # Set explicit gross rent / payment standard so HUD TTP reductions flow cleanly
        # without depending on missing county/ZIP geography defaults.
        spm_unit["hud_gross_rent"] = {YEAR: case.rent}

    household: dict = {
        "members": members,
        "state_code": {YEAR: state},
        "county_fips": {YEAR: COUNTY_FIPS[state]},
    }
    if case.receives_hud:
        household["pha_payment_standard"] = {YEAR: case.rent}

    return {
        "people": people,
        "marital_units": {"unit": {"members": members}},
        "tax_units": {"tax_unit": {"members": members}},
        "spm_units": {"spm_unit": spm_unit},
        "families": {"family": {"members": members}},
        "households": {"household": household},
    }
