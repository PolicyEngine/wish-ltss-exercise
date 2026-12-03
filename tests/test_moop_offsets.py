"""Tests for Piece D steady-state beneficiary MOOP-reduction & dual-side WISH interactions."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from wish_ltss import moop_offsets as mo

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_moop_offsets", ROOT / "scripts" / "run_moop_offsets.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

BY_NAME = {c.name: c for c in mo.CASES}


@pytest.mark.parametrize("state", mo.STATES)
def test_itemizing_retiree_loses_medical_deduction_and_pays_more_tax(state):
    full = runner.eval_case(BY_NAME["itemizing_retiree_middle"], state, 1.0)
    half = runner.eval_case(BY_NAME["itemizing_retiree_middle"], state, 0.5)
    assert full["moop_reduction"] == pytest.approx(mo.FULL_WISH_ANNUAL)
    assert full["ref_fed_med_deduction"] < full["base_fed_med_deduction"]
    assert full["fed_income_tax_change"] > 5_000.0
    # 50% OOP offset reduces medical deduction less than 100% OOP offset.
    assert 0 < half["fed_income_tax_change"] < full["fed_income_tax_change"]
    # SPM net income rises by OOP savings less higher taxes.
    assert full["spm_net_income_change"] == pytest.approx(
        full["household_net_income_change"] + full["oop_savings"], abs=1.0
    )
    # At $80k pension (under NJ's senior pension exclusion / $100k gross threshold)
    # and in no-income-tax TX/WA (and DE where pinned policyengine-us omits medical
    # expenses from de_itemized_deductions_unit), state tax change is zero.
    assert full["state_income_tax_change"] == pytest.approx(0.0, abs=0.01)


def test_nj_2pct_floor_creates_large_state_clawback():
    nj = runner.eval_case(BY_NAME["itemizing_retiree_high"], "NJ", 1.0)
    tx = runner.eval_case(BY_NAME["itemizing_retiree_high"], "TX", 1.0)
    assert nj["state_income_tax_change"] > 2_000.0
    assert tx["state_income_tax_change"] == pytest.approx(0.0, abs=0.01)
    assert nj["tax_benefit_clawback_pct_of_moop"] > tx["tax_benefit_clawback_pct_of_moop"]


@pytest.mark.parametrize("state", ("TX", "DE", "WA", "NJ"))
def test_modest_retiree_snap_and_hud_decline_when_moop_falls(state):
    snap_only = runner.eval_case(BY_NAME["modest_retiree_snap_min"], state, 1.0)
    assert snap_only["snap_change"] < -1_000.0
    assert snap_only["spm_net_income_change"] > 0.0

    snap_hud = runner.eval_case(BY_NAME["modest_retiree_snap_hud_full"], state, 1.0)
    assert snap_hud["hud_assistance_change"] < -2_500.0
    if state in ("TX", "DE", "NJ"):
        assert snap_hud["snap_change"] < -1_000.0
        assert snap_hud["tax_benefit_clawback_pct_of_moop"] > 35.0
    else:
        # In WA, SNAP stays at its ceiling across the HUD rent change, leaving a >25% HUD clawback.
        assert snap_hud["tax_benefit_clawback_pct_of_moop"] > 25.0


def test_dual_side_couple_winners_vs_losers_under_arc():
    winner = runner.eval_case(BY_NAME["couple_both_in_effect_arc"], "NJ", 1.0)
    loser = runner.eval_case(BY_NAME["couple_financing_only_arc"], "NJ", 1.0)
    # Both pay ARC 1.70% on the 58-year-old spouse's $90k wages (~$1,518 surcharge).
    assert winner["arc_surcharge"] == pytest.approx(loser["arc_surcharge"], abs=1.0)
    assert winner["arc_surcharge"] > 1_400.0
    assert winner["wage_change"] < -500.0
    # Non-beneficiary couple is a pure net loser; beneficiary couple is a huge net SPM winner,
    # partially offset by §213 federal + NJ state tax clawback.
    assert loser["spm_net_income_change"] < -1_000.0
    assert winner["spm_net_income_change"] > 30_000.0
    assert winner["fed_income_tax_change"] > 2_000.0
    assert winner["state_income_tax_change"] > 500.0
