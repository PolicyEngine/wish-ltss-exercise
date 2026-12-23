"""Piece C: household examples in Texas, Delaware and Washington.

For each case: the July 2026 screen result and the gap to each threshold;
what the household pays in 2026 under each financing scenario; and what a
hypothetical WISH benefit would change, with section 235(h)'s disregard and
without it.

Usage: uv run python scripts/run_households.py --out results/households
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from wish_ltss import arr, pins
from wish_ltss.households import (
    ARC_FULL_MONTHLY_BENEFIT,
    EARLIEST_PRORATED_BENEFIT,
    MONTH,
    base_cases,
    screen,
    situation,
)
from wish_ltss.scenarios import ARC_EXEMPT_62, HR4289, reform_for, surcharge

LEVIES_PAID = (HR4289, ARC_EXEMPT_62)

YEAR = 2026


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    versions = pins.check_versions()

    from policyengine_us import Simulation

    screen_rows, levy_rows, benefit_rows, inputs = [], [], [], {}
    for case in base_cases():
        sit = situation(case)
        inputs[f"{case.key}:{case.state}"] = sit
        sim = Simulation(situation=sit)
        rows = screen(sim, case)
        for row in rows:
            if row["pathway"] == "UNMODELED":
                raise RuntimeError(f"{case.key} in {case.state} is unmodeled: {row}")
            row["description"] = case.description
            row["notes"] = "; ".join(case.notes)
        screen_rows += rows

        # What the household pays under each scenario, with the employer
        # half passed through to wages. Constructed July 2026 households use
        # 2026 ages, so ARC's 61+ at 30 July 2025 exempts 62+ in 2026.
        for levy in LEVIES_PAID:
            reformed = Simulation(situation=sit, reform=reform_for(levy))
            base = reformed.baseline
            parts = surcharge(reformed, levy, YEAR)

            def change(variable):
                return float(
                    np.sum(arr(reformed.calculate(variable, YEAR)))
                    - np.sum(arr(base.calculate(variable, YEAR)))
                )

            still = arr(reformed.calculate("is_medicaid_ltss_financial_threshold_eligible", MONTH))
            before = arr(sim.calculate("is_medicaid_ltss_financial_threshold_eligible", MONTH))
            levy_rows.append(
                {
                    "case": case.key,
                    "state": case.state,
                    "scenario": levy.name,
                    "earners": ", ".join(
                        f"{p.name} {p.age}" for p in case.people if p.wages_annual > 0
                    )
                    or "none",
                    "surcharge_employee": float(parts["employee"].sum()),
                    "surcharge_employer": float(parts["employer"].sum()),
                    "surcharge_self_employment": float(parts["self_employment"].sum()),
                    "wage_change": change("employment_income"),
                    "federal_income_tax_change": change("income_tax"),
                    "household_net_income_change": change("household_net_income"),
                    "screen_unchanged": bool(np.array_equal(still, before)),
                }
            )

        # Hypothetical WISH benefit for applicants 67 or older.
        if all(p.age >= 67 for p in case.applicants):
            for amount, label in (
                (EARLIEST_PRORATED_BENEFIT, "6/40 prorated"),
                (ARC_FULL_MONTHLY_BENEFIT, "full (ARC's $3,600)"),
            ):
                counted_income = screen(
                    Simulation(situation=situation(case, extra_unearned=amount)), case
                )
                counted_resource = screen(
                    Simulation(situation=situation(case, extra_resources=amount)), case
                )
                for base_row, inc_row, res_row in zip(rows, counted_income, counted_resource):
                    benefit_rows.append(
                        {
                            "case": case.key,
                            "state": case.state,
                            "applicant": base_row["applicant"],
                            "benefit": label,
                            "monthly_benefit": amount,
                            "passes_with_235h_disregard": base_row["passes"],
                            "passes_if_counted_as_income": inc_row["passes"],
                            "pathway_if_counted_as_income": inc_row["pathway"],
                            "passes_if_one_month_saved_counted_as_resource": res_row["passes"],
                        }
                    )

    pd.DataFrame(screen_rows).to_csv(args.out / "screen.csv", index=False)
    pd.DataFrame(levy_rows).to_csv(args.out / "levies.csv", index=False)
    pd.DataFrame(benefit_rows).to_csv(args.out / "benefit_235h.csv", index=False)
    (args.out / "inputs.json").write_text(json.dumps(inputs, indent=1, sort_keys=True))
    (args.out / "meta.json").write_text(
        json.dumps(
            {
                "month": MONTH,
                "year": YEAR,
                "levies": {levy.name: levy.settings for levy in LEVIES_PAID},
                "versions": versions,
                "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
                "finished_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            indent=2,
        )
    )
    print(pd.DataFrame(screen_rows)[["case", "state", "pathway", "passes"]].to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
