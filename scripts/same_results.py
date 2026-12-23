"""Do two runs of one financing scenario give the same answers?

Compares every number in meta.json's national and bases, every leaf and every
table cell. Exits 1 if one differs or is missing from either side.

Totals may differ by $1,000 (or 1,000 people) or one part in a million, and
per-worker and per-household amounts by a cent or one part in a million.
Columns that hold only rounding noise may reach the $1 million each run
already allows them.

Usage: uv run python scripts/same_results.py FOLDER_A FOLDER_B
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

SAME_RUN = ("scenario", "versions", "policyengine_us_commit", "dataset_sha256_checked", "year")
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
                found[key] = float(cell) if cell else math.nan
    return meta, found


def allowed(key: str, value: float) -> float:
    name = key.rsplit("/", 1)[-1]
    if "unexplained" in name or name == "employer_cost_gap":
        return 1e6
    if name.startswith(("mean_", "share_")):
        return 1e-6
    return max(0.01 if "_per_" in name else 1000.0, 1e-6 * abs(value))


def differences(a: Path, b: Path) -> tuple[int, list[tuple]]:
    (meta_a, ours), (meta_b, theirs) = numbers(a), numbers(b)
    for key in SAME_RUN:
        if meta_a[key] != meta_b[key]:
            raise RuntimeError(f"the two runs differ on {key}")
    out = [(key, ours.get(key), theirs.get(key)) for key in sorted(set(ours) ^ set(theirs))]
    for key in sorted(set(ours) & set(theirs)):
        x, y = ours[key], theirs[key]
        if math.isnan(x) and math.isnan(y):
            continue
        if not abs(x - y) <= allowed(key, x):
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
