"""Run Piece D steady-state beneficiary MOOP-reduction & dual-side WISH cases.

Usage:
  uv run python scripts/run_moop_offsets.py --out results/moop_offsets
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from policyengine_us import Simulation

from wish_ltss import arr, pins
from wish_ltss import moop_offsets as mo
from wish_ltss.scenarios import ARC, reform_for, surcharge


def scalar(sim: Simulation, variable: str, period: int = mo.YEAR) -> float:
    return float(arr(sim.calculate(variable, period)).sum())


def eval_case(case: mo.MoopCase, state: str, oop_offset_share: float) -> dict:
    base_sit = mo.situation(case, state, moop_override=case.applicant_moop)
    delta_moop = mo.moop_reduction(case, oop_offset_share)
    new_moop = case.applicant_moop - delta_moop
    ref_sit = mo.situation(case, state, moop_override=new_moop)

    base = Simulation(situation=base_sit)
    if case.apply_arc_levy:
        # Matched ARC-in-force baseline (before MOOP cut) to isolate incremental
        # MOOP-reduction clawback cleanly from levy-induced wage pass-through offsets.
        base_arc = Simulation(situation=base_sit, reform=reform_for(ARC))
        base_arc.baseline = base
        ref = Simulation(situation=ref_sit, reform=reform_for(ARC))
        # Ensure employer-incidence module reads the baseline branch for wage pass-through.
        ref.baseline = base
        levy_parts = surcharge(ref, ARC, mo.YEAR)
        levy_total = float(
            levy_parts["employee"].sum()
            + levy_parts["employer"].sum()
            + levy_parts["self_employment"].sum()
        )
    else:
        base_arc = base
        ref = Simulation(situation=ref_sit)
        levy_total = 0.0

    # Compare every key tax, transfer, wage, rent, MOOP, and SPM resource variable.
    base_fed = scalar(base, "income_tax")
    ref_fed = scalar(ref, "income_tax")
    base_state = scalar(base, "state_income_tax")
    ref_state = scalar(ref, "state_income_tax")
    base_snap = scalar(base, "snap")
    ref_snap = scalar(ref, "snap")
    base_hud = scalar(base, "housing_assistance")
    ref_hud = scalar(ref, "housing_assistance")
    base_tenant_rent = scalar(base, "rent")
    ref_tenant_rent = scalar(ref, "rent")
    base_med_ded = scalar(base, "medical_expense_deduction")
    ref_med_ded = scalar(ref, "medical_expense_deduction")
    base_moop_spm = scalar(base, "spm_unit_medical_out_of_pocket_expenses")
    ref_moop_spm = scalar(ref, "spm_unit_medical_out_of_pocket_expenses")
    base_wages = scalar(base, "employment_income")
    ref_wages = scalar(ref, "employment_income")
    base_hh_net = scalar(base, "household_net_income")
    ref_hh_net = scalar(ref, "household_net_income")
    base_spm_net = scalar(base, "spm_unit_net_income")
    ref_spm_net = scalar(ref, "spm_unit_net_income")

    d_fed = ref_fed - base_fed
    d_state = ref_state - base_state
    d_snap = ref_snap - base_snap
    d_hud = ref_hud - base_hud
    d_wages = ref_wages - base_wages
    d_moop_actual = ref_moop_spm - base_moop_spm  # negative when MOOP falls
    d_hh_net = ref_hh_net - base_hh_net
    d_spm_net = ref_spm_net - base_spm_net

    # Incremental MOOP-reduction clawback holds ARC policy fixed (comparing ref vs base_arc).
    inc_moop_clawback = -(ref_hh_net - scalar(base_arc, "household_net_income"))
    unreimbursed_oop_savings = -d_moop_actual
    clawback_pct = (100.0 * inc_moop_clawback / delta_moop) if delta_moop > 0 else 0.0
    total_spm_gain = d_spm_net

    # The four changes behind that clawback, measured the same way.
    cut = {
        f"cut_{name}_change": scalar(ref, variable) - scalar(base_arc, variable)
        for name, variable in {"fed_income_tax": "income_tax", "state_income_tax": "state_income_tax", "snap": "snap", "hud_assistance": "housing_assistance"}.items()
    }

    return {
        "case": case.name,
        "description": case.description,
        "state": state,
        "oop_offset_share": oop_offset_share,
        "apply_arc_levy": case.apply_arc_levy,
        "wish_annual": case.wish_annual,
        "baseline_moop": case.applicant_moop,
        "moop_reduction": delta_moop,
        "remaining_moop": new_moop,
        "arc_surcharge": levy_total,
        "wage_change": d_wages,
        "base_tenant_rent": base_tenant_rent,
        "ref_tenant_rent": ref_tenant_rent,
        "base_snap": base_snap,
        "ref_snap": ref_snap,
        "base_hud": base_hud,
        "ref_hud": ref_hud,
        "base_fed_med_deduction": base_med_ded,
        "ref_fed_med_deduction": ref_med_ded,
        "base_itemizes": bool(scalar(base, "tax_unit_itemizes")),
        "ref_itemizes": bool(scalar(ref, "tax_unit_itemizes")),
        "fed_income_tax_change": d_fed,
        "state_income_tax_change": d_state,
        "snap_change": d_snap,
        "hud_assistance_change": d_hud,
        "household_net_income_change": d_hh_net,
        "incremental_moop_clawback": inc_moop_clawback,
        **cut,
        "spm_moop_change": d_moop_actual,
        "spm_net_income_change": total_spm_gain,
        "oop_savings": unreimbursed_oop_savings,
        "tax_benefit_clawback_pct_of_moop": round(clawback_pct, 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    versions = pins.check_versions()
    args.out.mkdir(parents=True, exist_ok=True)

    rows = []
    inputs = {}
    for case in mo.CASES:
        for state in mo.STATES:
            inputs[f"{case.name}:{state}"] = mo.situation(case, state)
            for share in case.oop_offset_shares:
                rows.append(eval_case(case, state, share))

    df = pd.DataFrame(rows)
    df.to_csv(args.out / "moop_offsets.csv", index=False)
    (args.out / "inputs.json").write_text(json.dumps(inputs, indent=2, sort_keys=True))
    meta = {
        "versions": versions,
        "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
        "year": mo.YEAR,
        "states": list(mo.STATES),
        "cases": [c.name for c in mo.CASES],
        "rows": len(rows),
        "levies": {ARC.name: ARC.settings},
        "finished_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (args.out / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True))
    print(f"wrote {len(rows)} MOOP-offset rows to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
