"""Piece B's 30 hand checks: validation rule check 1, apart from the adapter.

This script doesn't import ``wish_ltss.population``. It reads the file's ID
columns (person, household, marital unit, household state) and independently
computes 2026 age, bank, stock and bond assets, annual SSI-counted income and
SSI status from a fresh ``Microsimulation`` bound to the SHA-verified dataset.
It verifies those arrays match the pass files and the file's ``age``, works out
who the targets are, which 10 per state to check, who applies in which pass,
who the spouse is, the pooled shares and the couple snapshots. It then rebuilds
each case as a household API situation and compares the five screen fields plus
resolved assistance unit, resources, community-spouse resources, CSRA,
snapshots and countable income with the population run's, in both ownership
scenarios.

Reads each ``pass<N>.npz`` into memory once so the SHA-256 hash matches the
exact bytes checked. Prints match counts and aggregates only, and writes
``<dir>/hand_checks.json``. Exits 10 if any field differs (an error exits 1).

Usage:
  uv run python scripts/hand_check.py --dir results/population
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")

import h5py
import numpy as np

from wish_ltss import arr, pins

MONTH = "2026-07"
YEAR = 2026
FIPS = {48: "TX", 10: "DE", 53: "WA"}
PER_STATE = 10
MISMATCH = 10  # exit code when a field differs; uncaught errors exit 1
WA_COST_OF_CARE = 9_000.0  # the headline assumption
COMPARED = (
    "medicaid_ltss_financial_pathway",
    "is_medicaid_ltss_income_eligible",
    "medicaid_ltss_csra_resource_eligible",
    "medicaid_ltss_home_equity_eligible",
    "is_medicaid_ltss_financial_threshold_eligible",
)
RESOURCE_FIELDS = (
    "medicaid_ltss_countable_resources",
    "medicaid_ltss_community_spouse_countable_resources",
    "medicaid_ltss_csra",
)
ASSET_COMPONENTS = ("bank_account_assets", "stock_assets", "bond_assets")
INCOME_VARIABLES = (
    "ssi_unearned_income",
    "ssi_gross_unearned_income",
    "ssi_earned_income",
    "interest_income",
    "dividend_income",
)
STATUS = ("is_blind", "meets_ssi_disability_criteria", "is_ssi_aged_blind_disabled")


def file_ids(dataset_path: Path):
    with h5py.File(dataset_path, "r") as f:
        person = f["person/table"]
        household = f["household/table"]
        ids = {
            "person": person["person_id"][:].astype(np.int64),
            "household": person["person_household_id"][:].astype(np.int64),
            "marital_unit": person["person_marital_unit_id"][:].astype(np.int64),
            "h5_age": person["age"][:].astype(np.float64),
        }
        state_by_household = dict(
            zip(
                household["household_id"][:].astype(np.int64).tolist(),
                household["state_fips"][:].tolist(),
            )
        )
    ids["state"] = np.array(
        [FIPS.get(int(state_by_household[h]), "other") for h in ids["household"]]
    )
    return ids


def sample(person_ids_sorted: list[int]) -> list[int]:
    n = len(person_ids_sorted)
    return [person_ids_sorted[round(i * (n - 1) / (PER_STATE - 1))] for i in range(PER_STATE)]


def load_npz_checked(path: Path) -> tuple[dict[str, np.ndarray], str]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    with np.load(io.BytesIO(raw), allow_pickle=False) as zf:
        arrays = {k: zf[k] for k in zf.files}
    return arrays, digest


def case_situation(state, applicant, spouse, values, resources):
    """A household API situation for one applicant and, if any, the spouse at home."""
    members = [applicant] + ([spouse] if spouse is not None else [])
    total = sum(resources[i] for i in members)
    people = {}
    for i in members:
        is_applicant = bool(i == applicant)
        has_spouse = bool(is_applicant and spouse is not None)
        inputs = {
            "age": {YEAR: float(values["age"][i])},
            **{s: {YEAR: bool(values[f"status:{s}"][i])} for s in STATUS},
            "medicaid_ltss_reported_gross_unearned_income": {
                # Reported gross unearned income includes the interest and
                # dividends reported below, so it is SSI's unearned income
                # before SSI's interest and dividend exclusion. No less than
                # zero, since the screen reads -1 as "not reported".
                MONTH: max(float(values["model:ssi_gross_unearned_income"][i]) / 12, 0.0)
            },
            # The screen's own default also takes off other pretax payroll contributions, such
            # as to a health savings account, which ssi_earned_income leaves in.
            "medicaid_ltss_reported_gross_earned_income": {
                MONTH: max(float(values["model:ssi_earned_income"][i]) / 12, 0.0)
            },
            "medicaid_ltss_reported_interest_income": {
                MONTH: max(float(values["model:interest_income"][i]) / 12, 0.0)
            },
            "medicaid_ltss_reported_dividend_income": {
                MONTH: max(float(values["model:dividend_income"][i]) / 12, 0.0)
            },
            "medicaid_ltss_setting": {MONTH: "INSTITUTIONAL" if is_applicant else "UNKNOWN"},
            "medicaid_ltss_waiver": {MONTH: "NONE"},
            "medicaid_ltss_is_initial_eligibility_determination": {MONTH: True},
            "medicaid_ltss_individual_countable_resources": {MONTH: float(resources[i])},
            "medicaid_ltss_has_community_spouse": {MONTH: has_spouse},
            "medicaid_ltss_non_delaware_assistance_unit_size": {MONTH: 1},
            "medicaid_ltss_home_market_value": {MONTH: 0.0},
            "medicaid_ltss_home_encumbrances": {MONTH: 0.0},
            "medicaid_ltss_home_ownership_share": {MONTH: 0.0},
            "medicaid_ltss_home_occupied_by_spouse": {MONTH: has_spouse},
            "medicaid_ltss_home_occupied_by_child_under_21": {MONTH: False},
            "medicaid_ltss_home_occupied_by_blind_or_disabled_child": {MONTH: False},
            "medicaid_ltss_home_equity_hardship_waiver": {MONTH: False},
            "medicaid_ltss_couple_countable_resources_at_first_institutionalization": {
                MONTH: float(total) if has_spouse else 0.0
            },
            "wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization": {
                MONTH: float(total) if has_spouse else 0.0
            },
            "wa_medicaid_ltss_most_recent_institutionalization_start_year": {MONTH: 2026},
            "wa_medicaid_ltss_most_recent_institutionalization_start_month": {MONTH: 5},
            "medicaid_ltss_cost_of_care": {
                MONTH: WA_COST_OF_CARE if (is_applicant and state == "WA") else 0.0
            },
            "medicaid_ltss_medically_needy_expenses": {MONTH: 0.0},
        }
        people[f"p{i}"] = inputs
    names = list(people)
    return {
        "people": people,
        "marital_units": {
            "unit": {
                "members": names,
                "medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility": {
                    MONTH: False
                },
                "medicaid_ltss_spouses_months_in_same_institutional_facility": {MONTH: 0},
                "medicaid_ltss_spouses_requesting_or_receiving_hcbs_at_same_address": {MONTH: False},
            }
        },
        "tax_units": {"tax_unit": {"members": names}},
        "spm_units": {"spm_unit": {"members": names}},
        "families": {"family": {"members": names}},
        "households": {"household": {"members": names, "state_code": {YEAR: state}}},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args()
    output = args.dir / "hand_checks.json"
    output.unlink(missing_ok=True)  # never leave an earlier attempt's result in place
    pins.check_versions()
    dataset_path = pins.check_dataset()

    from policyengine_us import Microsimulation, Simulation
    from policyengine_us.system import DEFAULT_DATASET, DEFAULT_DATASET_SHA256

    if DEFAULT_DATASET != pins.DATASET_URI or DEFAULT_DATASET_SHA256 != pins.DATASET_SHA256:
        raise RuntimeError("the package's default dataset isn't the pinned one")

    ids = file_ids(dataset_path)
    passes = {}
    pass_hashes = {}
    pass_meta = {}
    for n in (1, 2):
        arrays, digest = load_npz_checked(args.dir / f"pass{n}.npz")
        meta = json.loads((args.dir / f"pass{n}.json").read_text())
        if meta.get("dataset_sha256_checked") != pins.DATASET_SHA256:
            raise RuntimeError(f"pass {n} checked a different dataset SHA-256")
        if meta.get("npz_sha256") != digest:
            raise RuntimeError(f"pass {n} manifest npz_sha256 does not match pass{n}.npz bytes")
        if not np.array_equal(arrays["person_id"], ids["person"]):
            raise RuntimeError(f"pass {n}'s person order differs from the file's")
        passes[n] = arrays
        pass_hashes[n] = digest
        pass_meta[n] = meta

    # Independently reconstruct age, all three asset components, incomes and
    # statuses from a fresh Microsimulation bound to the verified dataset.
    pop_sim = Microsimulation(dataset=str(dataset_path))
    if not np.array_equal(arr(pop_sim.calculate("person_id", YEAR)).astype(np.int64), ids["person"]):
        raise RuntimeError("fresh simulation's person IDs differ from H5")
    indep_age = arr(pop_sim.calculate("age", YEAR)).astype(np.float64)
    if not np.array_equal(indep_age, ids["h5_age"]):
        raise RuntimeError("2026 model age differs from H5 age")
    indep_components = {
        v: arr(pop_sim.calculate(v, YEAR)).astype(np.float64) for v in ASSET_COMPONENTS
    }
    indep_assets = sum(indep_components.values())
    values = {
        "age": indep_age,
        "assets": indep_assets,
        **{
            f"model:{v}": arr(pop_sim.calculate(v, YEAR)).astype(np.float64)
            for v in INCOME_VARIABLES
        },
        **{
            f"status:{v}": arr(pop_sim.calculate(v, YEAR)).astype(bool)
            for v in STATUS
        },
    }
    del pop_sim

    for n in (1, 2):
        for key, expected in values.items():
            if not np.allclose(passes[n][key], expected, rtol=1e-6, atol=1e-6) if expected.dtype.kind == "f" else not np.array_equal(passes[n][key], expected):
                raise RuntimeError(f"pass {n} disagrees with independently computed {key}")

    age, assets, state = values["age"], values["assets"], ids["state"]
    target = (age >= 65) & np.isin(state, list(FIPS.values()))
    position = {int(p): i for i, p in enumerate(ids["person"])}
    by_household: dict[int, list[int]] = {}
    by_unit: dict[int, list[int]] = {}
    for i, (h, u) in enumerate(zip(ids["household"].tolist(), ids["marital_unit"].tolist())):
        by_household.setdefault(h, []).append(i)
        by_unit.setdefault(u, []).append(i)

    def resources(i: int, ownership: str) -> float:
        if ownership == "carrier":
            return float(assets[i])
        members = by_household[int(ids["household"][i])]
        units = {int(ids["marital_unit"][j]) for j in members}
        older = [u for u in units if any(target[j] for j in by_unit[u])]
        unit = int(ids["marital_unit"][i])
        if unit not in older:
            return 0.0
        total = sum(float(assets[j]) for j in members)
        return total / len(older) / len(by_unit[unit])

    results, counts, cases = [], Counter(), []
    for state_code in FIPS.values():
        chosen = sample(sorted(int(p) for p in ids["person"][target & (state == state_code)]))
        cases += [(state_code, position[p]) for p in chosen]
    for state_code, i in cases:
        unit = by_unit[int(ids["marital_unit"][i])]
        if len(unit) > 2:
            raise RuntimeError("a marital unit has more than two members")
        spouse = next((j for j in unit if j != i), None)
        second = spouse is not None and target[spouse] and ids["person"][spouse] < ids["person"][i]
        pass_number = 2 if second else 1
        for ownership in ("carrier", "pooled"):
            members = [i] + ([spouse] if spouse is not None else [])
            assigned = {j: resources(j, ownership) for j in members}
            sim = Simulation(situation=case_situation(state_code, i, spouse, values, assigned))
            row = 0  # the applicant is the situation's first person
            saved = passes[pass_number]
            run = f"alone:{ownership}:headline"
            where = np.flatnonzero(saved[f"{run}:index"] == i)
            if where.size != 1:
                raise RuntimeError("a sampled target isn't an applicant in its pass")
            k = int(where[0])
            match = {}
            for variable in COMPARED:
                if variable == "medicaid_ltss_financial_pathway":
                    ours = str(arr(sim.calculate(variable, MONTH, decode_enums=True))[row])
                    theirs = str(saved[f"{run}:{variable}"][k])
                else:
                    ours = bool(arr(sim.calculate(variable, MONTH))[row])
                    theirs = bool(saved[f"{run}:{variable}"][k])
                match[variable] = ours == theirs
                counts[(state_code, ownership, variable, match[variable])] += 1
            unit_match = int(arr(sim.calculate("medicaid_ltss_assistance_unit_size", MONTH))[row]) == int(
                saved[f"{run}:medicaid_ltss_assistance_unit_size"][k]
            )
            income_gap = abs(
                float(arr(sim.calculate("medicaid_ltss_countable_income", MONTH))[row])
                - float(saved[f"{run}:medicaid_ltss_countable_income"][k])
            )
            resource_gaps = {
                var: abs(
                    float(arr(sim.calculate(var, MONTH))[row])
                    - float(saved[f"{run}:{var}"][k])
                )
                for var in RESOURCE_FIELDS
            }
            max_res_gap = max(resource_gaps.values())
            snapshot_expected = sum(assigned.values()) if spouse is not None else 0.0
            snapshot_f32_expected = float(np.float32(snapshot_expected))
            snapshot_first_pop = float(
                saved[f"{run}:medicaid_ltss_couple_countable_resources_at_first_institutionalization"][k]
            )
            snapshot_recent_pop = float(
                saved[f"{run}:wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization"][k]
            )
            snapshot_first_hh = float(
                arr(
                    sim.calculate(
                        "medicaid_ltss_couple_countable_resources_at_first_institutionalization",
                        MONTH,
                    )
                )[row]
            )
            snapshot_recent_hh = float(
                arr(
                    sim.calculate(
                        "wa_medicaid_ltss_couple_countable_resources_at_most_recent_institutionalization",
                        MONTH,
                    )
                )[row]
            )
            snapshots_finite = all(
                np.isfinite(x)
                for x in (
                    snapshot_expected,
                    snapshot_first_pop,
                    snapshot_recent_pop,
                    snapshot_first_hh,
                    snapshot_recent_hh,
                )
            )
            snapshot_gap = (
                max(
                    abs(snapshot_first_pop - snapshot_f32_expected),
                    abs(snapshot_recent_pop - snapshot_f32_expected),
                    abs(snapshot_first_pop - snapshot_first_hh),
                    abs(snapshot_recent_pop - snapshot_recent_hh),
                )
                if snapshots_finite
                else float("inf")
            )
            snapshot_f64_tol = max(0.01, float(np.spacing(np.float32(abs(snapshot_expected)))))
            snapshot_f64_gap = (
                max(
                    abs(snapshot_first_pop - snapshot_expected),
                    abs(snapshot_recent_pop - snapshot_expected),
                )
                if snapshots_finite
                else float("inf")
            )
            all_ok = (
                all(match.values())
                and unit_match
                and np.isfinite(income_gap)
                and income_gap <= 0.01
                and np.isfinite(max_res_gap)
                and max_res_gap <= 0.01
                and snapshots_finite
                and snapshot_gap <= 0.01
                and snapshot_f64_gap <= snapshot_f64_tol
            )
            results.append(
                {
                    "state": state_code,
                    "ownership": ownership,
                    "pass": pass_number,
                    "has_spouse": spouse is not None,
                    "all_match": all_ok,
                    "unit_match": unit_match,
                    "countable_income_abs_gap": income_gap,
                    "max_resource_abs_gap": max_res_gap,
                    "snapshot_abs_gap": snapshot_gap,
                }
            )

    summary = {
        "passes_checked": {
            str(n): {
                "npz_sha256": pass_hashes[n],
                "finished_utc": pass_meta[n]["finished_utc"],
            }
            for n in (1, 2)
        },
        "dataset_sha256_checked": pins.DATASET_SHA256,
        "independent_age_matches_h5": True,
        "independent_asset_components": list(ASSET_COMPONENTS),
        "cases": len(cases),
        "checks": len(results),
        "all_match": all(r["all_match"] for r in results),
        "unit_size_mismatches": sum(1 for r in results if not r["unit_match"]),
        "mismatches_by_field": {
            v: sum(n for (_, _, f, ok), n in counts.items() if f == v and not ok) for v in COMPARED
        },
        "by_state_and_ownership": {
            f"{s}:{o}": {
                "checks": sum(1 for r in results if r["state"] == s and r["ownership"] == o),
                "all_match": sum(1 for r in results if r["state"] == s and r["ownership"] == o and r["all_match"]),
                "with_spouse": sum(1 for r in results if r["state"] == s and r["ownership"] == o and r["has_spouse"]),
                "in_pass_2": sum(1 for r in results if r["state"] == s and r["ownership"] == o and r["pass"] == 2),
            }
            for s in FIPS.values()
            for o in ("carrier", "pooled")
        },
        "max_countable_income_abs_gap": max(r["countable_income_abs_gap"] for r in results),
        "max_resource_abs_gap": max(r["max_resource_abs_gap"] for r in results),
        "max_snapshot_abs_gap": max(r["snapshot_abs_gap"] for r in results),
        "finished_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    output.write_text(json.dumps(summary, indent=2, sort_keys=True))
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["all_match"] else MISMATCH


if __name__ == "__main__":
    sys.exit(main())
