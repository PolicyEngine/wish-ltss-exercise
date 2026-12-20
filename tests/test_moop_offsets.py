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
    if state == "DE":
        # Delaware itemizes medical expenses above the federal floor
        # (30 Del. C. 1109(a)), so losing part of the deduction raises
        # Delaware tax, by at most the 6.6% top rate on the deduction lost.
        lost = full["base_fed_med_deduction"] - full["ref_fed_med_deduction"]
        assert 0 < full["state_income_tax_change"] <= 0.066 * lost + 0.01
    else:
        # At $80k pension (under NJ's senior pension exclusion / $100k gross
        # threshold) and in no-income-tax TX/WA, state tax change is zero.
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
    # Tenant-paid rent rises dynamically from $2,175 to $5,235 as HUD assistance falls by $3,060.
    assert snap_hud["base_tenant_rent"] == pytest.approx(2_175.0, abs=5.0)
    assert snap_hud["ref_tenant_rent"] == pytest.approx(5_235.0, abs=5.0)
    assert snap_hud["hud_assistance_change"] == pytest.approx(-3_060.0, abs=5.0)
    expected_snap = {
        "TX": (2_496.0, 291.0, -2_205.0, 6_735.0),
        "DE": (2_496.0, 291.0, -2_205.0, 6_735.0),
        "WA": (3_600.0, 291.0, -3_309.0, 5_631.0),
        "NJ": (2_496.0, 1_140.0, -1_356.0, 7_584.0),
    }[state]
    assert snap_hud["base_snap"] == expected_snap[0]
    assert snap_hud["ref_snap"] == expected_snap[1]
    assert snap_hud["snap_change"] == expected_snap[2]
    assert snap_hud["spm_net_income_change"] == pytest.approx(expected_snap[3], abs=5.0)
    assert snap_hud["tax_benefit_clawback_pct_of_moop"] > 35.0


def test_dual_side_couple_winners_vs_losers_under_arc():
    winner = runner.eval_case(BY_NAME["couple_both_in_effect_arc"], "NJ", 1.0)
    winner_half = runner.eval_case(BY_NAME["couple_both_in_effect_arc"], "NJ", 0.5)
    loser = runner.eval_case(BY_NAME["couple_financing_only_arc"], "NJ", 1.0)
    # Both pay ARC 1.70% on the 58-year-old spouse's $90k wages (~$1,518 surcharge).
    assert winner["arc_surcharge"] == pytest.approx(loser["arc_surcharge"], abs=1.0)
    assert winner["arc_surcharge"] > 1_400.0
    assert winner["wage_change"] < -500.0
    # Non-beneficiary couple is a pure net loser; beneficiary couple is a huge net SPM winner.
    assert loser["spm_net_income_change"] < -1_000.0
    assert winner["spm_net_income_change"] > 30_000.0
    assert winner["fed_income_tax_change"] > 2_000.0
    assert winner["state_income_tax_change"] > 500.0
    # Matched ARC-in-force incremental MOOP clawback (11.93% full / 13.65% half in NJ).
    assert winner["tax_benefit_clawback_pct_of_moop"] == pytest.approx(11.93, abs=0.05)
    assert winner_half["tax_benefit_clawback_pct_of_moop"] == pytest.approx(13.65, abs=0.05)
