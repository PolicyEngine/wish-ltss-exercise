"""Piece B's 30 hand checks: validation rule check 1, apart from the adapter.

This script doesn't import ``wish_ltss.population``. It reads the file's ID
columns (person, household, marital unit, household state) and, from the two
pass files, each person's model values: 2026 age, 2026 bank, stock and bond
assets, annual SSI-counted income, and SSI status. From those it works out
for itself who the targets are, which 10 per state to check, who applies in
which pass, who the spouse is, the pooled shares and the couple snapshots.
It then rebuilds each case as a household API situation, with monthly income
reported as one twelfth of the annual amounts, and compares the pathway, the
income, resource and home-equity tests and the overall result with the
population run's, in both ownership scenarios.

Prints match counts and aggregates only, and writes
``<dir>/hand_checks.json`` with the hash and finish time of each pass file
it checked. Exits 10 if any field differs (an error exits 1).

Usage:
  uv run python scripts/hand_check.py --dir results/population
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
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
STATUS = ("is_blind", "meets_ssi_disability_criteria", "is_ssi_aged_blind_disabled")


def file_ids():
    with h5py.File(pins.check_dataset(), "r") as f:
        person = f["person/table"]
        household = f["household/table"]
        ids = {
            "person": person["person_id"][:].astype(np.int64),
            "household": person["person_household_id"][:].astype(np.int64),
            "marital_unit": person["person_marital_unit_id"][:].astype(np.int64),
        }
        state_by_household = dict(
            zip(household["household_id"][:].astype(np.int64).tolist(), household["state_fips"][:].tolist())
        )
    ids["state"] = np.array([FIPS.get(int(state_by_household[h]), "other") for h in ids["household"]])
    return ids


def sample(person_ids_sorted: list[int]) -> list[int]:
    n = len(person_ids_sorted)
    return [person_ids_sorted[round(i * (n - 1) / (PER_STATE - 1))] for i in range(PER_STATE)]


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
                MONTH: max(float(values["model:ssi_unearned_income"][i]) / 12, 0.0)
            },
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
            "medicaid_ltss_home_ownership_share": {MONTH: 1.0},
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
    from policyengine_us import Simulation

    ids = file_ids()
    passes = {n: np.load(args.dir / f"pass{n}.npz", allow_pickle=False) for n in (1, 2)}
    for n, saved in passes.items():
        if not np.array_equal(saved["person_id"], ids["person"]):
            raise RuntimeError(f"pass {n}'s person order differs from the file's")
    values = passes[1]
    for key in ("age", "assets", *(k for k in values.files if k.startswith(("model:", "status:")))):
        if not np.array_equal(passes[2][key], values[key]):
            raise RuntimeError(f"the passes disagree on {key}")

    age, assets, state = values["age"], values["assets"].astype(np.float64), ids["state"]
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
            income_gap = abs(
                float(arr(sim.calculate("medicaid_ltss_countable_income", MONTH))[row])
                - float(saved[f"{run}:medicaid_ltss_countable_income"][k])
            )
            results.append(
                {
                    "state": state_code,
                    "ownership": ownership,
                    "pass": pass_number,
                    "has_spouse": spouse is not None,
                    "all_match": all(match.values()),
                    "countable_income_abs_gap": income_gap,
                }
            )

    summary = {
        "passes_checked": {
            str(n): {
                "npz_sha256": hashlib.sha256((args.dir / f"pass{n}.npz").read_bytes()).hexdigest(),
                "finished_utc": json.loads((args.dir / f"pass{n}.json").read_text())["finished_utc"],
            }
            for n in (1, 2)
        },
        "cases": len(cases),
        "checks": len(results),
        "all_match": all(r["all_match"] for r in results),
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
    }
    output.write_text(json.dumps(summary, indent=2, sort_keys=True))
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["all_match"] else MISMATCH


if __name__ == "__main__":
    sys.exit(main())
