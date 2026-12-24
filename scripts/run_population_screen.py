"""Piece B: run the monthly Medicaid LTSS screen on the population, one pass.

Choices are fixed in ``docs/piece-b-validation-rule.md`` (addendum of 2
December 2026). Each pass first runs the input checks: target counts
against the claim rule's, check 4 as written, and the screen's own default
income. It stops before any screen result exists if the counts differ or the
screen's own default falls outside check 4's bands. A failure of check 4
itself is recorded and doesn't stop the run (the rule's addition of 23
December 2026). Each pass then runs every ownership
scenario and Washington variant as a branch of one simulation, and pass 1
also runs the same-facility sensitivity.

Writes ``<out>/pass<N>.npz`` (applicants' results and the person arrays the
hand checks read; not committed) and ``<out>/pass<N>.json``. Prints only
counts and aggregates.

Usage:
  uv run python scripts/run_population_screen.py --pass 1 --out results/population
  uv run python scripts/run_population_screen.py --pass 2 --out results/population
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")

import numpy as np

from wish_ltss import arr, pins
from wish_ltss import population as pop

# The claim rule's unweighted counts (docs/piece-b-validation-rule.md).
EXPECTED_TARGETS = (543, 636)  # each state's 65+ records lie in this range
EXPECTED_SELF_CARE = 93  # pooled, 65+, PEDISDRS == 1
INCOME_MEDIAN_BAND = (1_000.0, 4_000.0)
INCOME_ZERO_SHARE_MAX = 0.15

STARTED = time.time()


def peak_gb() -> float:
    """This process's peak resident memory so far, without anything swapped out."""
    unit = 1 if sys.platform == "darwin" else 1024  # macOS reports bytes, Linux KiB
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * unit / 1e9, 2)


def progress(message: str) -> None:
    stamp = datetime.now(timezone.utc).strftime("%H:%M:%SZ")
    print(f"{stamp} +{time.time() - STARTED:,.0f}s peak {peak_gb()} GB: {message}", flush=True)


def weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    order = np.argsort(values, kind="stable")
    cumulative = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(cumulative, cumulative[-1] / 2)])


def structure(sim) -> tuple[pop.Structure, np.ndarray]:
    def person(variable):
        return arr(sim.calculate(variable, pop.YEAR))

    household_ids = arr(sim.calculate("household_id", pop.YEAR))
    household_states = arr(sim.calculate("state_code", pop.YEAR, decode_enums=True)).astype(str)
    person_household = person("person_household_id")
    import pandas as pd

    position = pd.Index(household_ids).get_indexer(person_household)
    if np.any(position < 0) or pd.Index(household_ids).has_duplicates:
        raise RuntimeError("households don't line up")
    # Marital-unit inputs are set in the simulation's own unit order, so each
    # person's unit index is its position in that order, not among sorted IDs.
    unit_ids = arr(sim.calculate("marital_unit_id", pop.YEAR))
    unit = pd.Index(unit_ids).get_indexer(person("person_marital_unit_id"))
    if (
        np.any(unit < 0)
        or pd.Index(unit_ids).has_duplicates
        or np.bincount(unit, minlength=unit_ids.size).min(initial=1) < 1
    ):
        raise RuntimeError("marital units don't line up")
    assets = sum(person(v).astype(np.float64) for v in pop.ASSET_VARIABLES)
    s = pop.Structure(
        person_id=person("person_id").astype(np.int64),
        household=position.astype(np.int64),
        marital_unit=unit.astype(np.int64),
        age=person("age").astype(np.float64),
        state=household_states[position],
        assets=assets,
    )
    s.check()
    return s, person("person_weight").astype(np.float64)


def self_care(person_ids: np.ndarray) -> np.ndarray:
    """The file's PEDISDRS (difficulty dressing or bathing) as a flag, by person."""
    import h5py

    with h5py.File(pins.check_dataset(), "r") as f:
        table = f["person/table"]
        ids = table["person_id"][:]
        flag = table["PEDISDRS"][:]
    if not np.array_equal(ids.astype(np.int64), person_ids):
        raise RuntimeError("the file's person order differs from the simulation's")
    return flag == 1


def screen_default_income(sim) -> np.ndarray:
    """The monthly gross unearned income the screen uses when none is reported.

    Computed on a branch, so the runs' own branches don't inherit it.
    """
    branch = sim.get_branch("income_default")
    values = arr(branch.calculate("medicaid_ltss_gross_unearned_income", pop.MONTH)).astype(np.float64)
    sim.branches.pop("income_default", None)
    return values


def single_precision_step(values) -> np.ndarray:
    """The most that storing each value in single precision can move it."""
    return 0.5 * np.spacing(np.abs(values).astype(np.float32)).astype(np.float64)


def to_the_cent(values) -> np.ndarray:
    """A stored amount as the screen reads it: the exact cent, if that's within single precision's step of it."""
    stored = values.astype(np.float64)
    cents = np.round(stored, 2)
    step = single_precision_step(stored)
    return np.where((step < 0.005) & (np.abs(stored - cents) <= step * 1.01), cents, stored)


def as_the_screen_adds(sim, name) -> np.ndarray:
    """A source in double precision, added up again from the stored amounts it is a sum of, as the
    screen's default does (medicaid_ltss_gross_unearned_income's _exact_annual_64)."""
    variable = sim.tax_benefit_system.variables[name]
    adds = getattr(variable, "adds", None)
    entered = pop.YEAR in {p.start.year for p in sim.get_holder(name).get_input_periods()}
    if entered or variable.get_formula(f"{pop.YEAR}-01-01") is not None or getattr(variable, "subtracts", None) or not isinstance(adds, (list, tuple)):
        return to_the_cent(arr(sim.calculate(name, pop.YEAR)))
    return sum(as_the_screen_adds(sim, part) for part in adds)


def default_against_gross(default, gross, sources, exact=None) -> dict:
    """What `pop.income_difference_explained` needs to tell whether losses explain
    every gap between the screen's default and SSI's gross income.

    The screen floors each source at zero before adding them up; SSI's gross
    income adds losses in. So the default must match the floored sources, and
    gross income the sources as they are, for every person: then the losses'
    own dollars are the whole difference. `default` is monthly; `gross` and
    `sources` are annual.

    "Match" means to within the rounding the engine itself does. It adds the
    stored sources up for gross income in single precision, one rounding for
    each source that isn't zero. For the default it adds in double precision,
    from the amounts `as_the_screen_adds` gives (`exact`), and rounds once, to
    store the answer.
    """
    exact = exact or {k: to_the_cent(v) for k, v in sources.items()}
    floored = sum(np.maximum(v, 0.0) for v in sources.values()) / 12
    size = sum(np.abs(v) for v in sources.values()) / 12
    off = np.abs(gross - sum(sources.values())) / 12
    off_share = np.divide(off, size, out=np.where(off > 0, np.inf, off), where=size > 0)
    gross_rounding = sum((v != 0).astype(float) for v in sources.values()) * single_precision_step(12 * size)
    rebuilt = sum(np.maximum(v, 0.0) for v in exact.values()) / 12
    default_rounding = single_precision_step(default) + 1e-9  # the last for double precision's own
    has_loss = np.any([v < 0 for v in sources.values()], axis=0)
    gap = np.abs(default - gross / 12)
    differs = gap > 0.01
    share = np.divide(gap, np.abs(default), out=np.where(gap > 0, np.inf, 0.0), where=default != 0)
    return {
        "records_that_differ": int(differs.sum()),
        "records_that_differ_without_a_loss": int(np.sum(differs & ~has_loss)),
        "largest_gap_without_a_loss": float(np.max(gap[~has_loss], initial=0.0)),
        "largest_share_among_those_without_a_loss": float(np.max(share[differs & ~has_loss], initial=0.0)),
        "largest_gap_from_floored_sources": float(np.max(np.abs(default - floored), initial=0.0)),
        "largest_gap_of_ssi_gross_from_its_sources": float(np.max(off, initial=0.0)),
        "largest_share_of_ssi_gross_from_its_sources": float(np.max(off_share, initial=0.0)),
        # Written so that an amount that isn't a number counts.
        "records_off_from_floored_sources_by_more_than_rounding": int(np.sum(~(np.abs(default - rebuilt) <= default_rounding))),
        "records_with_gross_off_by_more_than_rounding": int(np.sum(~(12 * off <= gross_rounding))),
        "records_with_a_missing_amount": int(np.sum(~np.isfinite(default + gross + size + rebuilt))),
        "records_with_a_loss_by_source": {k: int(np.sum(v < 0)) for k, v in sources.items() if np.any(v < 0)},
    }


def unearned_sources(sim) -> list[str]:
    """SSI's unearned sources and the ones it excludes, as ssi_gross_unearned_income reads them."""
    income = sim.tax_benefit_system.parameters(f"{pop.YEAR}-01-01").gov.ssa.ssi.income
    return list(dict.fromkeys([*income.sources.unearned, *income.exclusions.unearned_sources]))


def income_summary(monthly, weight) -> dict:
    """The weighted median and zero share, and whether both lie in check 4's bands."""
    median = weighted_median(monthly, weight)
    zero_share = float(np.sum(weight[monthly <= 0]) / np.sum(weight))
    return {
        "median": median,
        "zero_share": zero_share,
        "in_bands": INCOME_MEDIAN_BAND[0] <= median <= INCOME_MEDIAN_BAND[1] and zero_share < INCOME_ZERO_SHARE_MAX,
    }


def may_run(checks: dict) -> bool:
    """The rule's addition of 23 December 2026: go on only if the screen's own default is plausible."""
    return checks["counts_match_rule"] and checks["screen_default"]["in_bands"]


def input_checks(s, weight, care, sim) -> dict:
    target = s.target
    counts = {state: int(np.sum(target & (s.state == state))) for state in pop.STATES}
    care_count = int(np.sum(target & care))
    monthly = arr(sim.calculate("ssi_unearned_income", pop.YEAR))[target] / 12
    w = weight[target]
    # Check 4 as written reads ssi_unearned_income, which leaves out interest and
    # dividends since SSI's exclusion of them entered the model. The screen adds them back.
    written = income_summary(monthly, w)
    median, zero_share = written["median"], written["zero_share"]
    default = screen_default_income(sim)[target]
    gross = arr(sim.calculate("ssi_gross_unearned_income", pop.YEAR)).astype(np.float64)[target]
    sources = {v: arr(sim.calculate(v, pop.YEAR)).astype(np.float64)[target] for v in unearned_sources(sim)}
    result = {
        "target_records_by_state": counts,
        "self_care_records_pooled": care_count,
        "counts_match_rule": all(EXPECTED_TARGETS[0] <= c <= EXPECTED_TARGETS[1] for c in counts.values())
        and care_count == EXPECTED_SELF_CARE,
        "income_default_weighted_median_monthly_raw": median,
        "income_default_weighted_share_zero_raw": zero_share,
        "income_default_weighted_median_monthly": round(median, 2),
        "income_default_weighted_share_zero": round(zero_share, 4),
        "income_check_passes": written["in_bands"],
        "screen_default": income_summary(default, w),
        "ssi_gross": income_summary(gross / 12, w),
        "screen_default_against_ssi_gross": default_against_gross(
            default, gross, sources, {v: as_the_screen_adds(sim, v)[target] for v in sources}
        ),
    }
    return result


def set_inputs(branch, person_inputs: dict, unit_inputs: dict) -> None:
    for variable, values in {**person_inputs, **unit_inputs}.items():
        branch.set_input(variable, pop.MONTH, values)


def read_outputs(branch, applicant: np.ndarray) -> dict[str, np.ndarray]:
    out = {}
    for variable in pop.OUTPUT_VARIABLES:
        if variable == "medicaid_ltss_financial_pathway":
            values = arr(branch.calculate(variable, pop.MONTH, decode_enums=True)).astype(str)
        else:
            values = arr(branch.calculate(variable, pop.MONTH))
        out[variable] = values[applicant]
    return out


def resource_limits(sim) -> dict[str, float]:
    p = sim.tax_benefit_system.parameters(pop.MONTH)
    ltc = p.gov.hhs.medicaid.eligibility.long_term_care
    ssi = p.gov.ssa.ssi.eligibility.resources.limit
    return {
        "ssi_individual": float(ssi.individual),
        "ssi_couple": float(ssi.couple),
        "wa_individual": float(ltc.financial.wa.resources.individual),
    }


def screen_run(sim, s, resources, mode, pass_number, wa_name, limits, branch_name):
    """One run as a branch: (applicant mask, community-spouse flags, outputs, gaps)."""
    applicant = pop.applicants(s, mode, pass_number if mode == "alone" else 1)
    wa = pop.WA_VARIANTS[wa_name]
    person_inputs, unit_inputs = pop.screen_inputs(s, resources, applicant, mode, wa)
    branch = sim.get_branch(branch_name)
    set_inputs(branch, person_inputs, unit_inputs)
    out = read_outputs(branch, applicant)
    sim.branches.pop(branch_name, None)  # the parent keeps every branch until told otherwise
    del branch
    community = person_inputs["medicaid_ltss_has_community_spouse"][applicant]
    gap = pop.gaps(
        s.state[applicant],
        out["medicaid_ltss_assistance_unit_size"],
        out["medicaid_ltss_financial_pathway"],
        out["medicaid_ltss_countable_income"],
        out["medicaid_ltss_special_income_limit"],
        out["medicaid_ltss_countable_resources"],
        out["medicaid_ltss_community_spouse_countable_resources"],
        out["medicaid_ltss_csra"],
        community,
        wa,
        limits,
    )
    return applicant, community, out, gap


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pass", dest="pass_number", type=int, choices=[1, 2], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--checks-only",
        action="store_true",
        help="run the input checks, write <out>/input_checks.json and stop; computes no screen result",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    versions = pins.check_versions()
    dataset_path = pins.check_dataset()
    from policyengine_us import Microsimulation
    from policyengine_us.system import DEFAULT_DATASET, DEFAULT_DATASET_SHA256

    if DEFAULT_DATASET != pins.DATASET_URI or DEFAULT_DATASET_SHA256 != pins.DATASET_SHA256:
        raise RuntimeError("the package's default dataset isn't the pinned one")
    sim = Microsimulation(dataset=str(dataset_path))
    progress(f"pass {args.pass_number}: structure")
    s, weight = structure(sim)
    care = self_care(s.person_id)
    meta = {
        "pass": args.pass_number,
        "month": pop.MONTH,
        "versions": versions,
        "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
        "dataset_sha256_checked": pins.DATASET_SHA256,
        "dataset_cache_path_checked": str(dataset_path.name),
    }

    checks = input_checks(s, weight, care, sim)
    meta["input_checks"] = checks
    print(json.dumps(checks), flush=True)
    if args.checks_only:
        meta["memory_peak_gb"] = peak_gb()
        meta["finished_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        (args.out / "input_checks.json").write_text(json.dumps(meta, indent=2, sort_keys=True))
        return 0 if may_run(checks) else 3
    if not may_run(checks):
        meta["stopped"] = "input checks failed; no screen result computed"
        (args.out / f"pass{args.pass_number}.json").write_text(json.dumps(meta, indent=2))
        print(meta["stopped"], flush=True)
        return 3

    # Values every branch reads, computed once here so branches share them.
    model = {v: arr(sim.calculate(v, pop.YEAR)).astype(np.float64) for v in pop.INCOME_VARIABLES}
    status = {v: arr(sim.calculate(v, pop.YEAR)).astype(bool) for v in pop.STATUS_VARIABLES}

    limits = resource_limits(sim)
    meta["resource_limits"] = limits

    runs = [("alone", own, wa) for own in pop.OWNERSHIP for wa in pop.WA_VARIANTS]
    if args.pass_number == 1:
        runs += [("same_facility", own, "headline") for own in pop.OWNERSHIP]
    resources = {own: pop.assign_resources(s, own) for own in pop.OWNERSHIP}
    conservation = {}
    if not np.all(np.isfinite(s.assets)):
        raise RuntimeError("nonfinite input assets")
    for own, values in resources.items():
        if not np.all(np.isfinite(values)):
            raise RuntimeError(f"{own} assignment produced nonfinite resources")
        target_households = np.unique(s.household[s.target])
        totals = np.bincount(s.household, weights=s.assets)
        assigned = np.bincount(s.household, weights=values)
        conservation[own] = {
            "max_household_gap": float(np.max(np.abs(assigned - totals)[target_households], initial=0.0)),
            "negative_amounts": int(np.sum(values < 0)),
        }
        if conservation[own]["max_household_gap"] > 0.01 or conservation[own]["negative_amounts"]:
            raise RuntimeError(f"{own} assignment fails conservation: {conservation[own]}")
    meta["conservation"] = conservation

    saved = {
        "person_id": s.person_id,
        "age": s.age,
        "state": s.state,
        "assets": s.assets,
        "weight": weight,
        "self_care": care,
        **{f"model:{k}": v for k, v in model.items()},
        **{f"status:{k}": v for k, v in status.items()},
    }
    partner = pop.spouse(s)
    disagreements = {}
    for mode, own, wa_name in runs:
        name = f"{mode}:{own}:{wa_name}"
        applicant, community, out, gap = screen_run(
            sim, s, resources[own], mode, args.pass_number, wa_name, limits, name.replace(":", "_")
        )
        # With no home value, nobody can fail the home-equity test; a failure
        # means an input fails closed, as an ownership share above 1 does.
        home_failures = int(np.sum(~out["medicaid_ltss_home_equity_eligible"].astype(bool)))
        if home_failures:
            raise RuntimeError(f"{name}: {home_failures} applicants fail home equity with no home value")
        disagreements[name] = pop.gap_disagreements(
            out["medicaid_ltss_financial_pathway"],
            gap["income_gap"],
            out["is_medicaid_ltss_income_eligible"],
            gap["resource_gap"],
            out["medicaid_ltss_csra_resource_eligible"],
        )
        saved[f"{name}:index"] = np.flatnonzero(applicant)
        saved[f"{name}:community_spouse"] = community
        saved[f"{name}:has_partner"] = (partner >= 0)[applicant]
        for key, values in {**out, **gap}.items():
            saved[f"{name}:{key}"] = np.asarray(values)
        progress(f"{name}: {int(applicant.sum())} applicants; gap disagreements {disagreements[name]}")

    npz_path = args.out / f"pass{args.pass_number}.npz"
    np.savez_compressed(npz_path, **saved)
    meta["npz_sha256"] = hashlib.sha256(npz_path.read_bytes()).hexdigest()
    meta["runs"] = [":".join(r) for r in runs]
    meta["gap_disagreements"] = disagreements
    meta["memory_peak_gb"] = peak_gb()
    meta["seconds"] = round(time.time() - STARTED)
    meta["finished_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (args.out / f"pass{args.pass_number}.json").write_text(json.dumps(meta, indent=2, sort_keys=True))
    print(json.dumps({k: meta[k] for k in ("pass", "seconds", "memory_peak_gb", "conservation")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
