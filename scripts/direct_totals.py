"""H.R. 4289's national totals worked out a second way, to check run_financing.py.

``run_financing.py`` weights its own arrays and takes its rates from
``wish_ltss.scenarios``. This script writes the bill's three rates out as plain
parameters and lets the engine slice, weight and add. It also works out the levy
itself, as the bill's share of each Medicare tax. The two answers should agree
to $0.01 billion.

It checks the weights, the adding up and the rates, and, for current law, the
slicing: run_financing.py runs current law over every household at once. It
can't catch a fault in the engine, the data file, the names of the three
parameters or the engine's slicing of a reform, because both routes use the
same ones. tests/test_slices.py compares sliced reforms with whole ones.

It uses 16 household slices where run_financing.py uses 10, so agreement also
shows that these national totals come out the same from two ways of splitting
the households.

Usage (one process per side, because each holds a full tree):
  uv run python scripts/direct_totals.py --side baseline --out results/direct_totals
  uv run python scripts/direct_totals.py --side reform --out results/direct_totals
  uv run python scripts/direct_totals.py --check results/financing/hr4289/meta.json --out results/direct_totals
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")

from wish_ltss import pins

VARIABLES = [
    "employee_medicare_tax",
    "employer_medicare_tax",
    "self_employment_medicare_tax",
    "employment_income",
    "income_tax",
    "household_net_income",
]
WAGE_CHANGE = "employer_payroll_tax_fixed_employer_cost_change"
# 2026 current law is 1.45%, 1.45% and 2.9%; H.R. 4289 section 5 adds 0.3, 0.3 and 0.6 points.
RATES = {
    "gov.irs.payroll.medicare.rate.employee": 0.0175,
    "gov.irs.payroll.medicare.rate.employer": 0.0175,
    "gov.irs.self_employment.rate.medicare": 0.035,
}
# The levy's share of each Medicare tax once it is in force.
LEVY_SHARES = {
    "surcharge_employee": ("employee_medicare_tax", 0.003 / 0.0175),
    "surcharge_employer": ("employer_medicare_tax", 0.003 / 0.0175),
    "surcharge_self_employment": ("self_employment_medicare_tax", 0.006 / 0.035),
}
SLICES = 16
SAME_RUN = ("versions", "policyengine_us_commit", "dataset_sha256_checked", "year")
TOLERANCE = 0.01e9


def compute(side: str, out: Path) -> None:
    versions = pins.check_versions()
    dataset = pins.check_dataset()

    from policyengine_core.reforms import Reform
    from policyengine_us import Microsimulation
    from policyengine_us.tools.calculate_chunked import calculate_chunked

    reform = None
    if side == "reform":
        reform = Reform.from_dict(
            {name: {"2026-01-01.2100-12-31": rate} for name, rate in RATES.items()},
            country_id="us",
        )
    names = VARIABLES + ([WAGE_CHANGE] if side == "reform" else [])
    totals = calculate_chunked(
        lambda part: Microsimulation(dataset=part, reform=reform),
        names,
        pins.YEAR,
        SLICES,
        dataset=str(dataset),
    ).weighted_sums
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{side}.json").write_text(
        json.dumps(
            {
                "side": side,
                "slices": SLICES,
                "versions": versions,
                "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
                "dataset_sha256_checked": pins.DATASET_SHA256,
                "year": pins.YEAR,
                "finished_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "totals": totals,
            },
            indent=2,
            sort_keys=True,
        )
    )


def compare(meta: dict, baseline: dict, reform: dict) -> dict:
    """Each total from both routes, and whether every one agrees.

    Raises if the three files don't come from the same engine, data and year.
    """
    if meta["scenario"] != "hr4289" or baseline["side"] != "baseline" or reform["side"] != "reform":
        raise RuntimeError("wrong files: needs hr4289's meta.json and the two direct sides")
    for key in SAME_RUN:
        if not meta[key] == baseline[key] == reform[key]:
            raise RuntimeError(f"the files differ on {key}")
    if not baseline["slices"] == reform["slices"] == SLICES or meta["slices"]["count"] == SLICES:
        raise RuntimeError("the two routes must split the households differently")
    national = meta["national"]
    pairs = {f"baseline_{v}": (national[f"baseline_{v}"], baseline["totals"][v]) for v in VARIABLES}
    pairs |= {f"reform_{v}": (national[f"reform_{v}"], reform["totals"][v]) for v in VARIABLES}
    pairs[WAGE_CHANGE] = (national["pass_through_variable"], reform["totals"][WAGE_CHANGE])
    levy = {name: reform["totals"][tax] * share for name, (tax, share) in LEVY_SHARES.items()}
    pairs |= {name: (national[name], value) for name, value in levy.items()}
    pairs["surcharge_total"] = (national["surcharge_total"], sum(levy.values()))
    rows = {
        name: {"run_financing": ours, "direct": direct, "agrees": abs(ours - direct) < TOLERANCE}
        for name, (ours, direct) in pairs.items()
    }
    return {
        **{key: meta[key] for key in SAME_RUN},
        "finished_utc": {
            "run_financing": meta["finished_utc"],
            "direct_baseline": baseline["finished_utc"],
            "direct_reform": reform["finished_utc"],
        },
        "slices": {"run_financing": meta["slices"]["count"], "direct": SLICES},
        "tolerance_dollars": TOLERANCE,
        "all_agree": all(row["agrees"] for row in rows.values()),
        "totals": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--side", choices=["baseline", "reform"])
    what.add_argument("--check", type=Path, help="hr4289's meta.json from run_financing.py")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.side:
        compute(args.side, args.out)
        return 0
    result = compare(
        json.loads(args.check.read_text()),
        json.loads((args.out / "baseline.json").read_text()),
        json.loads((args.out / "reform.json").read_text()),
    )
    (args.out / "check.json").write_text(json.dumps(result, indent=2, sort_keys=True))
    print(json.dumps(result, indent=1))
    return 0 if result["all_agree"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
