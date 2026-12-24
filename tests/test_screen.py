"""Rules the Medicaid LTSS screen must satisfy for the household examples."""

from __future__ import annotations


from dataclasses import replace

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from policyengine_us import Simulation

from wish_ltss import arr
from wish_ltss.households import MONTH, Case, Person, base_cases, screen, situation

ELIGIBLE = "is_medicaid_ltss_financial_threshold_eligible"


def eligible_along(case: Case, variable: str, low: float, high: float, count: int = 21):
    """Eligibility of the first person as ``variable`` runs from low to high."""
    sit = situation(case)
    sit["axes"] = [[{"name": variable, "count": count, "min": low, "max": high, "period": MONTH}]]
    sim = Simulation(situation=sit)
    ids = np.asarray(sim.populations["person"].ids).astype(str)
    applicant = np.char.startswith(ids, "applicant")
    assert applicant.sum() == count
    flags = arr(sim.calculate(ELIGIBLE, MONTH))[applicant]
    varied = arr(sim.calculate(variable, MONTH))[applicant].astype(float)
    order = np.argsort(varied, kind="stable")
    assert np.isclose(varied[order][0], low) and np.isclose(varied[order][-1], high)
    return flags[order]


def is_monotone_nonincreasing(flags):
    """True once False never becomes True again (pass, then fail, never back)."""
    seen_fail = False
    for flag in flags:
        if not flag:
            seen_fail = True
        elif seen_fail:
            return False
    return True


@pytest.mark.parametrize("case", base_cases(), ids=lambda c: f"{c.key}-{c.state}")
def test_every_case_is_modeled(case):
    for row in screen(Simulation(situation=situation(case)), case):
        assert row["pathway"] != "UNMODELED"


cases = st.builds(
    lambda state, income, spouse, snapshot, spouse_resources, home: Case(
        key="drawn",
        description="drawn",
        state=state,
        married=spouse,
        community_spouse=spouse,
        couple_snapshot=snapshot if spouse else 0.0,
        people=(
            Person("applicant", 78, income, 0, 0, True, True, home, 0, 1.0),
        )
        + ((Person("spouse", 70, 0, 0, spouse_resources, False, False),) if spouse else ()),
    ),
    state=st.sampled_from(["TX", "DE", "WA"]),
    income=st.sampled_from([900.0, 2_400.0, 2_900.0, 3_500.0]),
    spouse=st.booleans(),
    snapshot=st.sampled_from([0.0, 40_000.0, 150_000.0, 400_000.0]),
    spouse_resources=st.sampled_from([0.0, 20_000.0, 90_000.0]),
    home=st.sampled_from([0.0, 500_000.0, 800_000.0, 1_200_000.0]),
)


@given(cases)
def test_passing_never_gets_harder_as_resources_fall(case):
    # Resources run from high to low: once the screen passes, less never fails.
    flags = eligible_along(case, "medicaid_ltss_individual_countable_resources", 0, 200_000)
    assert is_monotone_nonincreasing(flags), flags


@given(cases)
def test_passing_never_gets_easier_as_income_rises(case):
    flags = eligible_along(case, "medicaid_ltss_reported_gross_unearned_income", 0, 12_000)
    assert is_monotone_nonincreasing(flags), flags


@given(cases)
def test_passing_never_gets_easier_as_home_value_rises(case):
    flags = eligible_along(case, "medicaid_ltss_home_market_value", 0, 2_000_000)
    assert is_monotone_nonincreasing(flags), flags


def test_couple_limits_are_at_least_individual_limits():
    sim = Simulation(situation=situation(base_cases()[0]))
    p = sim.tax_benefit_system.parameters(MONTH)
    ltc = p.gov.hhs.medicaid.eligibility.long_term_care.financial
    fbr = p.gov.ssa.ssi.amount
    resources = p.gov.ssa.ssi.eligibility.resources.limit
    assert resources.couple >= resources.individual
    assert ltc.tx.special_income_limit.couple_multiplier >= 1
    assert ltc.de.special_income_limit.rate * fbr.couple >= ltc.de.special_income_limit.rate * fbr.individual


def test_texas_couple_passes_where_two_individuals_would():
    couple = next(c for c in base_cases() if c.key == "couple_same_facility" and c.state == "TX")
    rows = screen(Simulation(situation=situation(couple)), couple)
    assert all(r["unit_size"] == 2 for r in rows)
    assert all(r["passes"] for r in rows)
    # Asymmetric couple resources ($2,200 and $200, sum $2,400 <= $3,000): passes
    # under unit 2, while the $2,200 spouse fails an individual $2,000 budget.
    asym = Case(
        key="asym_couple",
        description="Asymmetric TX couple",
        state="TX",
        married=True,
        same_facility_months=3,
        unit_size_outside_delaware=2,
        people=(
            Person("applicant", 85, 1_400, 0, 2_200, True, True),
            Person("spouse", 85, 900, 0, 200, True, True),
        ),
    )
    couple_rows = screen(Simulation(situation=situation(asym)), asym)
    assert all(r["unit_size"] == 2 and r["passes"] for r in couple_rows)
    indiv = Case(
        key="asym_indiv",
        description="Asymmetric TX as individuals",
        state="TX",
        married=False,
        unit_size_outside_delaware=1,
        people=(
            Person("applicant", 85, 1_400, 0, 2_200, True, True),
            Person("spouse", 85, 900, 0, 200, True, True),
        ),
    )
    indiv_rows = screen(Simulation(situation=situation(indiv)), indiv)
    assert not indiv_rows[0]["passes"] and indiv_rows[1]["passes"]


def test_disregarded_benefit_changes_no_input():
    """Section 235(h) as modeled: a nonzero disregarded benefit preserves eligibility."""
    case = next(c for c in base_cases() if c.key == "single_modest" and c.state == "TX")
    assert situation(case) == situation(case, extra_unearned=0.0, extra_resources=0.0)
    # Under §235(h) a $3,600 monthly WISH benefit is disregarded; without disregard
    # (counted as unearned income or saved as a resource), this case flips from pass to fail.
    disregarded = screen(Simulation(situation=situation(case)), case)[0]
    counted_inc = screen(Simulation(situation=situation(case, extra_unearned=3_600.0)), case)[0]
    counted_res = screen(Simulation(situation=situation(case, extra_resources=540.0)), case)[0]
    assert disregarded["passes"] and not counted_inc["passes"] and not counted_res["passes"]


def test_delaware_couple_combines_spousal_home_equity_shares():
    de_couple = next(c for c in base_cases() if c.key == "couple_spouse_63" and c.state == "DE")
    tx_couple = next(c for c in base_cases() if c.key == "couple_spouse_63" and c.state == "TX")
    de_row = screen(Simulation(situation=situation(de_couple)), de_couple)[0]
    tx_row = screen(Simulation(situation=situation(tx_couple)), tx_couple)[0]
    assert de_row["home_equity"] == 350_000.0
    assert tx_row["home_equity"] == 175_000.0


def test_counting_a_full_benefit_as_income_fails_a_texas_case_that_passes():
    case = next(c for c in base_cases() if c.key == "single_modest" and c.state == "TX")
    passes = screen(Simulation(situation=situation(case)), case)[0]["passes"]
    counted = screen(Simulation(situation=situation(case, extra_unearned=3_600)), case)[0]["passes"]
    assert passes and not counted


@pytest.mark.parametrize("state", ["TX", "DE", "WA"])
def test_a_home_the_spouse_lives_in_is_exempt_whatever_its_equity(state):
    """The couples' own home is under every limit, so only a dearer one shows the exemption at work."""
    case = next(c for c in base_cases() if c.key == "couple_spouse_63" and c.state == state)

    def passes(lives_there):
        people = tuple(replace(p, home_value=5_000_000.0, lives_in_home=lives_there and not p.applicant) for p in case.people)
        sim = Simulation(situation=situation(replace(case, people=people)))
        return bool(arr(sim.calculate("medicaid_ltss_home_equity_eligible", MONTH))[0])

    assert passes(True) and not passes(False)


def test_home_equity_between_the_two_limits_splits_the_states():
    rows = {}
    for case in base_cases():
        if case.key == "single_home_900k":
            rows[case.state] = screen(Simulation(situation=situation(case)), case)[0]
    assert not rows["TX"]["equity_eligible"] and not rows["DE"]["equity_eligible"]
    assert rows["WA"]["equity_eligible"]
