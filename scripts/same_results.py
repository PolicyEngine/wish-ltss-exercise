"""Do two ways of splitting the households give one scenario the same answers?

Compares every number in meta.json's national and bases, every leaf and every
table cell. Exits 1 if one differs or is missing from either side. Refuses two
runs of different scenarios, rates, versions or data, two runs that split the
households the same way, and a number that isn't finite.

Dollar totals may differ by $1,000 or one part in a million, per-worker and
per-household amounts by a cent or one part in a million, and counts of people
and households by one or one part in a million. Columns that hold only rounding
noise may reach the $1 million each run already allows them.

Usage: uv run python scripts/same_results.py FOLDER_A FOLDER_B
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

SAME_RUN = (
    "scenario", "rates", "exempt_age", "versions", "policyengine_us_commit", "dataset_sha256_checked", "year",
)  # fmt: skip
COUNTS = ("people", "households", "worker", "workers", "liable_worker", "liable_workers")
TABLES = ("by_decile", "by_state", "by_head_age", "by_worker_age", "bases_by_single_age", "leaves")


def numbers(folder: Path) -> tuple[dict, dict[str, float]]:
    meta = json.loads((folder / "meta.json").read_text())
    found = {f"{part}/{k}": float(v) for part in ("national", "bases") for k, v in meta[part].items()}
    for table in TABLES:
        with (folder / f"{table}.csv").open() as handle:
            head, *rows = csv.reader(handle)
        for row in rows:
            for name, cell in zip(head[1:], row[1:], strict=True):
                key = f"{table}/{row[0]}/{name}"
                if key in found:
                    raise RuntimeError(f"{folder} holds {key} twice")
                if cell == "" and "_per_" in name:
                    found[key] = None  # an average over nobody
                    continue
                found[key] = float(cell)
    for key, value in found.items():
        if value is not None and not math.isfinite(value):
            raise RuntimeError(f"{folder} holds {value} for {key}")
    return meta, found


def allowed(key: str, value: float) -> float:
    name = key.rsplit("/", 1)[-1]
    if "unexplained" in name or name == "employer_cost_gap":
        return 1e6
    if name.startswith(("mean_", "share_")):
        return 1e-6
    least = 1.0 if name in COUNTS else 0.01 if "_per_" in name else 1000.0
    return max(least, 1e-6 * abs(value))


def differences(a: Path, b: Path) -> tuple[int, list[tuple]]:
    (meta_a, ours), (meta_b, theirs) = numbers(a), numbers(b)
    for key in SAME_RUN:
        if meta_a[key] != meta_b[key]:
            raise RuntimeError(f"the two runs differ on {key}")
    if meta_a.get("slices") == meta_b.get("slices"):
        raise RuntimeError(f"both runs split the households the same way: {meta_a.get('slices')}")
    out = [(key, ours.get(key), theirs.get(key)) for key in sorted(set(ours) ^ set(theirs))]
    for key in sorted(set(ours) & set(theirs)):
        x, y = ours[key], theirs[key]
        if x is None or y is None:
            if x is not y:
                out.append((key, x, y))
        elif abs(x - y) > allowed(key, x):
            out.append((key, x, y))
    return len(ours), out


def main() -> int:
    count, out = differences(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"{count:,} numbers compared, {len(out)} differ")
    for row in out[:60]:
        print("  ", *row)
    return 1 if out or not count else 0


if __name__ == "__main__":
    raise SystemExit(main())
