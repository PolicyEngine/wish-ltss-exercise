"""Run one financing scenario on the pinned population file for 2026.

Writes group aggregates only (national totals, leaf changes, and tables by
baseline income decile, state, household head's age band and worker's age
band). No record-level output leaves the process.

Usage: uv run python scripts/run_financing.py --scenario hr4289 --out results/financing/hr4289
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")

import numpy as np
import pandas as pd

from wish_ltss import arr, decompose, pins
from wish_ltss.scenarios import LEVIES, reform_for, surcharge

YEAR = pins.YEAR

# The 28 November smoke test (policyengine-us 2.154.3, default dataset), in
# dollars: (baseline, reform). The hr4289 run must reproduce these.
SMOKE = {
    "employee_medicare_tax": (170.20e9, 204.84e9),
    "employer_medicare_tax": (170.20e9, 204.84e9),
    "self_employment_medicare_tax": (27.11e9, 32.61e9),
    "employment_income": (11_738.09e9, 11_704.88e9),
    "income_tax": (2_595.03e9, 2_587.05e9),
    "household_net_income": (17_245.92e9, 17_184.82e9),
    "employer_payroll_tax_fixed_employer_cost_change": (0.0, -33.21e9),
}

DECILE_LABELS = {-1: "negative income"} | {d: str(d) for d in range(1, 11)}
HEAD_AGE_BANDS = [(0, 25), (25, 35), (35, 45), (45, 55), (55, 61), (61, 62), (62, 65), (65, 200)]


def band(age: np.ndarray, bands=HEAD_AGE_BANDS) -> np.ndarray:
    labels = np.full(age.shape, "", dtype=object)
    for low, high in bands:
        name = f"{low}-{high - 1}" if high - low > 1 else f"{low}"
        if high >= 200:
            name = f"{low}+"
        if low == 0:
            name = f"under {high}"
        labels[(age >= low) & (age < high)] = name
    return labels


def values(sim, variable, map_to=None):
    return decompose.annual(sim, variable, YEAR, map_to)


NATIONAL_VARIABLES = [
    "employee_medicare_tax",
    "employer_medicare_tax",
    "self_employment_medicare_tax",
    "employee_social_security_tax",
    "employer_social_security_tax",
    "self_employment_social_security_tax",
    "employer_federal_unemployment_tax",
    "income_tax",
    "household_net_income",
    "employment_income",
]


def weighted_total(sim, variable) -> float:
    """A variable's 2026 total, weighted by its own entity's weight."""
    entity = sim.tax_benefit_system.get_variable(variable).entity.key
    return float(
        np.sum(values(sim, variable) * values(sim, f"{entity}_weight"))
    )


def peak_gb() -> float:
    """This process's peak resident memory so far (macOS reports bytes)."""
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9, 2)


STARTED = time.time()


def progress(message: str) -> None:
    stamp = datetime.now(timezone.utc).strftime("%H:%M:%SZ")
    print(f"{stamp} +{time.time() - STARTED:,.0f}s peak {peak_gb()} GB: {message}", flush=True)


def weighted_groups(frame: pd.DataFrame, by: str, weight: str, columns: list[str]):
    weighted = frame[columns].multiply(frame[weight], axis=0)
    weighted[by] = frame[by]
    weighted["count"] = frame[weight]
    return weighted.groupby(by, sort=True).sum()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True, choices=sorted(LEVIES))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    levy = LEVIES[args.scenario]
    args.out.mkdir(parents=True, exist_ok=True)
    started = time.time()

    found_versions = pins.check_versions()
    dataset_path = pins.check_dataset()

    from policyengine_us import Microsimulation
    from policyengine_us.system import DEFAULT_DATASET, DEFAULT_DATASET_SHA256

    if DEFAULT_DATASET != pins.DATASET_URI or DEFAULT_DATASET_SHA256 != pins.DATASET_SHA256:
        raise RuntimeError("the package's default dataset isn't the pinned one")

    reform = Microsimulation(reform=reform_for(levy))
    baseline = reform.baseline
    if baseline is None:
        raise RuntimeError("reform simulation has no baseline branch")
    decompose.check_tree(reform.tax_benefit_system, YEAR)
    memory = {}

    def to_household(person_values):
        return np.asarray(
            baseline.map_result(person_values, "person", "household"), dtype=np.float64
        )

    # 1. The baseline side, on the reform's baseline branch. Everything the
    # outputs need from current law is copied into arrays here, then the
    # branch's computed arrays are dropped, so the process holds one full
    # calculation tree at a time.
    progress("baseline side")
    person_weight = values(baseline, "person_weight")
    household_weight = values(baseline, "household_weight")
    age = values(baseline, "age")
    age_2024 = decompose.annual(baseline, "age", 2024)
    is_head = values(baseline, "is_household_head")
    wages_base = values(baseline, "payroll_tax_gross_wages")
    se_base = values(baseline, "taxable_self_employment_income")
    employment_base = values(baseline, "employment_income")
    state = arr(baseline.calculate("state_code", YEAR, decode_enums=True)).astype(str)
    decile = arr(baseline.calculate("household_income_decile", YEAR)).astype(int)
    head_age = to_household(age * is_head)
    heads = to_household(is_head)
    if not np.all(heads == 1):
        raise RuntimeError(f"{int(np.sum(heads != 1))} households lack exactly one head")
    base_leaves = decompose.leaf_values(baseline, YEAR)
    base_national = {v: weighted_total(baseline, v) for v in NATIONAL_VARIABLES}
    memory["after_baseline_gb"] = peak_gb()
    memory["baseline_arrays_dropped"] = baseline.drop_computed_arrays()
    progress(f"baseline side done; dropped {memory['baseline_arrays_dropped']} arrays")

    # 2. The reform side.
    progress("reform side")
    if not np.array_equal(values(reform, "age"), age):
        raise RuntimeError("reform and baseline ages differ")
    wages_reform = values(reform, "payroll_tax_gross_wages")
    se_reform = values(reform, "taxable_self_employment_income")
    pass_through = values(reform, "employer_payroll_tax_fixed_employer_cost_change")
    wage_change = values(reform, "employment_income") - employment_base
    levy_parts = surcharge(reform, levy, YEAR)
    reform_leaves = decompose.leaf_values(reform, YEAR)
    reform_national = {v: weighted_total(reform, v) for v in NATIONAL_VARIABLES}
    wish_employer_levy = (
        values(reform, "wish_employer_levy") if levy.has_exemption else None
    )
    memory["after_reform_gb"] = peak_gb()
    progress("reform side done")

    worker = (wages_base > 0) | (se_base > 0)
    levy_person = levy_parts["employee"] + levy_parts["employer"] + levy_parts["self_employment"]
    liable = age < levy.exempt_age

    levy_household = {key: to_household(value) for key, value in levy_parts.items()}
    leaf, groups = decompose.household_changes(reform_leaves, base_leaves, levy_household)

    households = pd.DataFrame(
        {
            "weight": household_weight,
            "state": state,
            "decile": [DECILE_LABELS[d] for d in decile],
            "head_age_band": band(head_age),
            "people": to_household(np.ones_like(age)),
            "workers": to_household(worker.astype(float)),
            "liable_workers": to_household((worker & liable).astype(float)),
            "surcharge_employee": levy_household["employee"],
            "surcharge_employer": levy_household["employer"],
            "surcharge_self_employment": levy_household["self_employment"],
            "pass_through": to_household(pass_through),
            **{f"g_{k}": v for k, v in groups.items()},
        }
    )
    households["surcharge_total"] = households[
        ["surcharge_employee", "surcharge_employer", "surcharge_self_employment"]
    ].sum(axis=1)
    households["net_burden"] = -households["g_net_income"]

    columns = [
        "people",
        "workers",
        "liable_workers",
        "surcharge_employee",
        "surcharge_employer",
        "surcharge_self_employment",
        "surcharge_total",
        "pass_through",
        *[f"g_{k}" for k in groups],
        "net_burden",
    ]
    for by, name in (("decile", "by_decile"), ("state", "by_state"), ("head_age_band", "by_head_age")):
        table = weighted_groups(households, by, "weight", columns)
        table = table.rename(columns={"count": "households"})
        table["surcharge_per_worker"] = table["surcharge_total"] / table["workers"]
        table["net_burden_per_worker"] = table["net_burden"] / table["workers"]
        table["net_burden_per_household"] = table["net_burden"] / table["households"]
        table.to_csv(args.out / f"{name}.csv")

    people = pd.DataFrame(
        {
            "weight": person_weight,
            "age_band": band(age),
            "worker": worker.astype(float),
            "liable_worker": (worker & liable).astype(float),
            "surcharge_employee": levy_parts["employee"],
            "surcharge_employer": levy_parts["employer"],
            "surcharge_self_employment": levy_parts["self_employment"],
            "surcharge_total": levy_person,
            "wage_change": wage_change,
        }
    )
    by_age = weighted_groups(
        people[people.worker > 0],
        "age_band",
        "weight",
        [
            "worker",
            "liable_worker",
            "surcharge_employee",
            "surcharge_employer",
            "surcharge_self_employment",
            "surcharge_total",
            "wage_change",
        ],
    ).rename(columns={"count": "workers"})
    by_age["surcharge_per_worker"] = by_age["surcharge_total"] / by_age["workers"]
    by_age["wage_change_per_worker"] = by_age["wage_change"] / by_age["workers"]
    by_age.to_csv(args.out / "by_worker_age.csv")

    # Baseline (static) bases by single year of age, for any cutoff: wages
    # and taxable self-employment income before the levy moves wages.
    single = pd.DataFrame(
        {
            "weight": person_weight,
            "age": np.clip(np.floor(age), 0, 85).astype(int),
            "worker": worker.astype(float),
            "wages": wages_base,
            "taxable_self_employment_income": se_base,
        }
    )
    weighted_groups(
        single, "age", "weight", ["worker", "wages", "taxable_self_employment_income"]
    ).rename(columns={"count": "people", "worker": "workers"}).to_csv(
        args.out / "bases_by_single_age.csv"
    )

    def total(person_or_household_values, weight):
        return float(np.sum(person_or_household_values * weight))

    national = {
        "surcharge_employee": total(levy_parts["employee"], person_weight),
        "surcharge_employer": total(levy_parts["employer"], person_weight),
        "surcharge_self_employment": total(levy_parts["self_employment"], person_weight),
        "surcharge_total": total(levy_person, person_weight),
        "pass_through_variable": total(pass_through, person_weight),
        "employment_income_change": total(wage_change, person_weight),
        "workers": total(worker.astype(float), person_weight),
        "liable_workers": total((worker & liable).astype(float), person_weight),
        "households": float(np.sum(household_weight)),
        **{f"group_{k}": total(v, household_weight) for k, v in groups.items()},
    }
    for variable in NATIONAL_VARIABLES:
        national[f"baseline_{variable}"] = base_national[variable]
        national[f"reform_{variable}"] = reform_national[variable]
        national[f"change_{variable}"] = reform_national[variable] - base_national[variable]
    if wish_employer_levy is not None:
        national["reform_wish_employer_levy"] = total(wish_employer_levy, person_weight)

    # Static bases for the ARC reconciliation: baseline wages and
    # self-employment income, with and without the exempt cohort.
    bases = {
        "wages_all": total(wages_base, person_weight),
        "wages_liable": total(wages_base * liable, person_weight),
        "se_all": total(se_base, person_weight),
        "se_liable": total(se_base * liable, person_weight),
        "wages_reform_liable": total(wages_reform * liable, person_weight),
        "se_reform_liable": total(se_reform * liable, person_weight),
        "mean_age_2026": float(np.sum(age * person_weight) / np.sum(person_weight)),
    }
    bases["mean_age_2024"] = float(np.sum(age_2024 * person_weight) / np.sum(person_weight))
    bases["share_people_age_differs_2024_2026"] = float(
        np.sum((age_2024 != age) * person_weight) / np.sum(person_weight)
    )

    leaves = pd.Series({k: total(v, household_weight) for k, v in leaf.items()})
    leaves.to_csv(args.out / "leaves.csv", header=["change"])

    smoke_check = {}
    if levy.name == "hr4289":
        for variable, (smoke_base, smoke_reform) in SMOKE.items():
            if variable == "employer_payroll_tax_fixed_employer_cost_change":
                ours_base, ours_reform = 0.0, national["pass_through_variable"]
            else:
                ours_base = national[f"baseline_{variable}"]
                ours_reform = national[f"reform_{variable}"]
            smoke_check[variable] = {
                "smoke_baseline_b": smoke_base / 1e9,
                "ours_baseline_b": round(ours_base / 1e9, 2),
                "smoke_reform_b": smoke_reform / 1e9,
                "ours_reform_b": round(ours_reform / 1e9, 2),
                "matches_to_0.01b": abs(round(ours_base / 1e9, 2) - smoke_base / 1e9) < 0.006
                and abs(round(ours_reform / 1e9, 2) - smoke_reform / 1e9) < 0.006,
            }

    meta = {
        "scenario": levy.name,
        "label": levy.label,
        "rates": {
            "employee": levy.employee,
            "employer": levy.employer,
            "self_employment": levy.self_employment,
        },
        "exempt_age": levy.exempt_age if levy.has_exemption else None,
        "year": YEAR,
        "versions": found_versions,
        "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
        "dataset": pins.DATASET_URI,
        "dataset_sha256_checked": pins.DATASET_SHA256,
        "dataset_cache_path_checked": str(dataset_path.name),
        "python": sys.version.split()[0],
        "memory_peak_gb": {**memory, "final": peak_gb()},
        "seconds": round(time.time() - started),
        "finished_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "national": national,
        "bases": bases,
        "smoke_check": smoke_check,
    }
    (args.out / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True))
    print(json.dumps({k: meta[k] for k in ("scenario", "seconds", "finished_utc")}))
    print(json.dumps(national, indent=1))
    if smoke_check:
        print(json.dumps(smoke_check, indent=1))
    unexplained = abs(national["group_unexplained"])
    if unexplained > 1e6:
        raise RuntimeError(f"decomposition leaves ${unexplained:,.0f} unexplained")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
