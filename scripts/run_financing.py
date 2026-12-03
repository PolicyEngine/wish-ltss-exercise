"""Run one financing scenario on the pinned population file for 2026.

Current law runs once, in its own process, and saves its arrays by person
and household (``baseline.npz``, kept out of git). Each scenario then runs
in a second process and writes group aggregates only (national totals, leaf
changes, and tables by baseline income decile, state, household head's age
band and worker's age band).

Usage:
  uv run python scripts/run_financing.py --side baseline --out results/financing/baseline
  uv run python scripts/run_financing.py --scenario hr4289 \
      --baseline-from results/financing/baseline --out results/financing/hr4289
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


BASELINE_ARRAYS = "baseline.npz"
BASELINE_META = "baseline.json"
LEAF_PREFIX = "leaf::"


def sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def sum_to_household(sim, person_values) -> np.ndarray:
    return np.asarray(sim.map_result(person_values, "person", "household"), dtype=np.float64)


def setup():
    """Check the pins and return (versions, dataset path, Microsimulation)."""
    found_versions = pins.check_versions()
    dataset_path = pins.check_dataset()

    from policyengine_us import Microsimulation
    from policyengine_us.system import DEFAULT_DATASET, DEFAULT_DATASET_SHA256

    if DEFAULT_DATASET != pins.DATASET_URI or DEFAULT_DATASET_SHA256 != pins.DATASET_SHA256:
        raise RuntimeError("the package's default dataset isn't the pinned one")
    return found_versions, dataset_path, Microsimulation


def run_baseline(out: Path) -> int:
    """Current law, once for every scenario, in its own process.

    Computing current law's and a reform's household-net-income trees in one
    process passed 20 GB, even after dropping the first tree's arrays, so
    current law runs alone and saves what the scenario runs need:
    ``baseline.npz`` (arrays by person and household; not committed) and
    ``baseline.json`` (national totals, pins, the arrays file's hash).
    """
    started = time.time()
    found_versions, dataset_path, Microsimulation = setup()
    sim = Microsimulation(dataset=str(dataset_path))
    decompose.check_tree(sim.tax_benefit_system, YEAR)
    progress("baseline side")
    age = values(sim, "age")
    is_head = values(sim, "is_household_head")
    arrays = {
        "person_id": arr(sim.calculate("person_id", YEAR)),
        "household_id": arr(sim.calculate("household_id", YEAR)),
        "person_weight": values(sim, "person_weight"),
        "household_weight": values(sim, "household_weight"),
        "age": age,
        "age_2024": decompose.annual(sim, "age", 2024),
        "is_head": is_head,
        "wages_base": values(sim, "payroll_tax_gross_wages"),
        "se_base": values(sim, "taxable_self_employment_income"),
        "employment_base": values(sim, "employment_income"),
        "state": arr(sim.calculate("state_code", YEAR, decode_enums=True)).astype(str),
        "decile": arr(sim.calculate("household_income_decile", YEAR)).astype(int),
        "head_age": sum_to_household(sim, age * is_head),
    }
    heads = sum_to_household(sim, is_head)
    if not np.all(heads == 1):
        raise RuntimeError(f"{int(np.sum(heads != 1))} households lack exactly one head")
    for key, value in decompose.leaf_values(sim, YEAR).items():
        arrays[LEAF_PREFIX + key] = np.asarray(value)
    national = {v: weighted_total(sim, v) for v in NATIONAL_VARIABLES}
    progress("baseline side done")

    out.mkdir(parents=True, exist_ok=True)
    path = out / BASELINE_ARRAYS
    np.savez_compressed(path, **arrays)
    meta = {
        "versions": found_versions,
        "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
        "dataset": pins.DATASET_URI,
        "dataset_sha256_checked": pins.DATASET_SHA256,
        "dataset_cache_path_checked": str(dataset_path.name),
        "python": sys.version.split()[0],
        "year": YEAR,
        "people": int(arrays["person_id"].size),
        "households": int(arrays["household_id"].size),
        "arrays_file": BASELINE_ARRAYS,
        "arrays_sha256": sha256(path),
        "arrays_bytes": path.stat().st_size,
        "memory_peak_gb": peak_gb(),
        "seconds": round(time.time() - started),
        "finished_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "national": national,
    }
    (out / BASELINE_META).write_text(json.dumps(meta, indent=2, sort_keys=True))
    print(json.dumps({k: meta[k] for k in ("people", "households", "arrays_bytes", "memory_peak_gb", "seconds")}))
    return 0


def load_baseline(directory: Path, found_versions: dict) -> tuple[dict, dict, dict]:
    """The saved current-law arrays, leaves and metadata, after checking them."""
    meta = json.loads((directory / BASELINE_META).read_text())
    if meta["versions"] != found_versions:
        raise RuntimeError(f"baseline ran on {meta['versions']}, this run on {found_versions}")
    if meta["dataset_sha256_checked"] != pins.DATASET_SHA256 or meta["year"] != YEAR:
        raise RuntimeError("baseline ran on another dataset or year")
    path = directory / meta["arrays_file"]
    if sha256(path) != meta["arrays_sha256"]:
        raise RuntimeError(f"{path} doesn't match the hash its run recorded")
    with np.load(path, allow_pickle=False) as data:
        saved = {key: data[key] for key in data.files}
    leaves = {
        key[len(LEAF_PREFIX):]: saved.pop(key)
        for key in list(saved)
        if key.startswith(LEAF_PREFIX)
    }
    return saved, leaves, meta


def same(name: str, ours: np.ndarray, saved: np.ndarray, checks: dict) -> None:
    """Fail unless a value this run computes matches the saved baseline."""
    ours = np.asarray(ours)
    saved = np.asarray(saved)
    if ours.shape != saved.shape:
        raise RuntimeError(f"{name}: shape {ours.shape} here, {saved.shape} saved")
    if ours.dtype.kind in "USiub" or saved.dtype.kind in "USiub":
        if not np.array_equal(ours, saved):
            raise RuntimeError(f"{name} differs from the saved baseline")
        checks[name] = 0.0
        return
    gap = float(np.max(np.abs(ours.astype(np.float64) - saved.astype(np.float64)), initial=0.0))
    checks[name] = gap
    if not np.allclose(ours, saved, rtol=1e-6, atol=0.01):
        raise RuntimeError(f"{name} differs from the saved baseline by up to {gap}")


def untouched_households(reform_leaves, base_leaves, untouched, household_weight) -> dict:
    """Leaf gaps in households the reform shouldn't touch.

    Where no member is a liable baseline worker, every leaf of household net
    income must be unchanged, up to float32 spacing on the baseline leaf value.
    A gap means this run's current law and the saved baseline differ, or the
    levy reaches someone it shouldn't.
    """
    worst_gap, worst_leaf, failing = 0.0, None, []
    for key, base in base_leaves.items():
        base = np.asarray(base, dtype=np.float64)[untouched]
        ours = np.asarray(reform_leaves[key], dtype=np.float64)[untouched]
        gap = np.abs(ours - base)
        if gap.size and float(gap.max()) > worst_gap:
            worst_gap, worst_leaf = float(gap.max()), key
        bound = 2.0 * np.spacing(np.float32(np.abs(base))).astype(np.float64) + 0.01
        if np.any(gap > bound):
            failing.append(key)
    return {
        "households": int(np.sum(untouched)),
        "weighted_households": float(np.sum(household_weight[untouched])),
        "max_abs_leaf_gap": worst_gap,
        "worst_leaf": worst_leaf,
        "leaves_failing": failing,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--side", choices=["baseline", "reform"], default="reform")
    parser.add_argument("--scenario", choices=sorted(LEVIES))
    parser.add_argument("--baseline-from", type=Path, help="directory a --side baseline run wrote")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.side == "baseline":
        return run_baseline(args.out)
    if not args.scenario or not args.baseline_from:
        parser.error("a reform run needs --scenario and --baseline-from")
    levy = LEVIES[args.scenario]
    args.out.mkdir(parents=True, exist_ok=True)
    started = time.time()

    found_versions, dataset_path, Microsimulation = setup()
    saved, base_leaves, base_meta = load_baseline(args.baseline_from, found_versions)
    base_national = base_meta["national"]

    reform = Microsimulation(
        dataset=str(dataset_path), reform=reform_for(levy)
    )
    if reform.baseline is None:
        raise RuntimeError("reform simulation has no baseline branch")
    decompose.check_tree(reform.tax_benefit_system, YEAR)
    memory = {"baseline_process_gb": base_meta["memory_peak_gb"]}

    # The saved arrays must be this simulation's current law, record for
    # record: same people, households, weights, ages, groups and baseline
    # income/tax bases.
    progress("reform side")
    alignment = {}
    same("person_id", arr(reform.calculate("person_id", YEAR)), saved["person_id"], alignment)
    same("household_id", arr(reform.calculate("household_id", YEAR)), saved["household_id"], alignment)
    same(
        "baseline_branch_person_id",
        arr(reform.baseline.calculate("person_id", YEAR)),
        saved["person_id"],
        alignment,
    )
    same(
        "baseline_branch_household_id",
        arr(reform.baseline.calculate("household_id", YEAR)),
        saved["household_id"],
        alignment,
    )
    hh_id_r = arr(reform.calculate("household_id", YEAR))
    hh_id_b = arr(reform.baseline.calculate("household_id", YEAR))
    same(
        "person_household_membership",
        np.asarray(reform.map_result(hh_id_r, "household", "person")),
        np.asarray(reform.baseline.map_result(hh_id_b, "household", "person")),
        alignment,
    )
    same("person_weight", values(reform, "person_weight"), saved["person_weight"], alignment)
    same("household_weight", values(reform, "household_weight"), saved["household_weight"], alignment)
    same("age", values(reform, "age"), saved["age"], alignment)
    age_b = values(reform.baseline, "age")
    is_head_b = values(reform.baseline, "is_household_head")
    same("baseline_branch_is_head", is_head_b, saved["is_head"], alignment)
    same(
        "baseline_branch_head_age",
        np.asarray(reform.baseline.map_result(age_b * is_head_b, "person", "household"), dtype=np.float64),
        saved["head_age"],
        alignment,
    )
    same(
        "baseline_branch_state",
        arr(reform.baseline.calculate("state_code", YEAR, decode_enums=True)).astype(str),
        saved["state"],
        alignment,
    )
    same(
        "baseline_branch_employment_income",
        values(reform.baseline, "employment_income"),
        saved["employment_base"],
        alignment,
    )
    same(
        "baseline_branch_payroll_tax_gross_wages",
        values(reform.baseline, "payroll_tax_gross_wages"),
        saved["wages_base"],
        alignment,
    )
    same(
        "baseline_branch_taxable_self_employment_income",
        values(reform.baseline, "taxable_self_employment_income"),
        saved["se_base"],
        alignment,
    )
    progress("baseline alignment checked")

    person_weight = saved["person_weight"]
    household_weight = saved["household_weight"]
    age = saved["age"]
    age_2024 = saved["age_2024"]
    wages_base = saved["wages_base"]
    se_base = saved["se_base"]
    employment_base = saved["employment_base"]
    state = saved["state"]
    decile = saved["decile"]
    head_age = saved["head_age"]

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
    memory["reform_process_gb"] = peak_gb()
    progress("reform side done")

    def to_household(person_values):
        return np.asarray(
            reform.map_result(person_values, "person", "household"), dtype=np.float64
        )

    worker = (wages_base > 0) | (se_base > 0)
    levy_person = levy_parts["employee"] + levy_parts["employer"] + levy_parts["self_employment"]
    liable = age < levy.exempt_age
    liable_base_worker = liable & ((wages_base > 0) | (se_base > 0) | (employment_base > 0))

    levy_household = {key: to_household(value) for key, value in levy_parts.items()}
    leaf, groups = decompose.household_changes(reform_leaves, base_leaves, levy_household)
    # Define untouched households solely from baseline inputs, then verify no
    # levy or wage movement leaked into them and every net-income leaf holds.
    untouched = to_household(liable_base_worker.astype(float)) == 0
    leaked_levy = float(
        np.max(
            np.abs(levy_household["employee"][untouched])
            + np.abs(levy_household["employer"][untouched])
            + np.abs(levy_household["self_employment"][untouched]),
            initial=0.0,
        )
    )
    leaked_pass_through = float(
        np.max(to_household(np.abs(pass_through))[untouched], initial=0.0)
    )
    leaked_wage = float(
        np.max(to_household(np.abs(wage_change))[untouched], initial=0.0)
    )
    untouched_wage_bound = (
        2.0 * np.spacing(np.float32(np.abs(to_household(employment_base)[untouched]))).astype(np.float64)
        + 1e-4
    )
    if (
        leaked_levy > 0
        or np.any(to_household(np.abs(pass_through))[untouched] > untouched_wage_bound)
        or np.any(to_household(np.abs(wage_change))[untouched] > untouched_wage_bound)
    ):
        raise RuntimeError(
            f"untouched baseline households received levy/wage spillovers: "
            f"levy={leaked_levy}, pass_through={leaked_pass_through}, wage={leaked_wage}"
        )
    untouched_check = untouched_households(reform_leaves, base_leaves, untouched, household_weight)
    untouched_check["max_abs_pass_through_leak"] = leaked_pass_through
    untouched_check["max_abs_wage_leak"] = leaked_wage
    untouched_check["max_abs_levy_leak"] = leaked_levy
    if untouched_check["leaves_failing"]:
        raise RuntimeError(f"untouched households changed: {untouched_check}")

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
        "group_abs_unexplained": total(np.abs(groups["unexplained"]), household_weight),
    }
    for variable in NATIONAL_VARIABLES:
        national[f"baseline_{variable}"] = base_national[variable]
        national[f"reform_{variable}"] = reform_national[variable]
        national[f"change_{variable}"] = reform_national[variable] - base_national[variable]
    if wish_employer_levy is not None:
        national["reform_wish_employer_levy"] = total(wish_employer_levy, person_weight)

    unexplained = abs(national["group_unexplained"])
    abs_unexplained = national["group_abs_unexplained"]
    if unexplained > 1e6 or abs_unexplained > 1e6:
        raise RuntimeError(
            f"decomposition leaves signed ${unexplained:,.0f} / abs ${abs_unexplained:,.0f} unexplained"
        )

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
        failed_smoke = [k for k, v in smoke_check.items() if not v["matches_to_0.01b"]]
        if failed_smoke:
            raise RuntimeError(f"smoke check failed on {failed_smoke}: {smoke_check}")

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

    meta = {
        "scenario": levy.name,
        "baseline_from": {
            "arrays_sha256": base_meta["arrays_sha256"],
            "finished_utc": base_meta["finished_utc"],
            "alignment_max_abs_gap": alignment,
        },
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
        "untouched_households": untouched_check,
    }
    (args.out / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True))
    print(json.dumps({k: meta[k] for k in ("scenario", "seconds", "finished_utc")}))
    print(json.dumps(national, indent=1))
    if smoke_check:
        print(json.dumps(smoke_check, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
