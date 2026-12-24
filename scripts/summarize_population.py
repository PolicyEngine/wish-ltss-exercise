"""Piece B: aggregate the two passes and apply the validation rule.

Reads ``<dir>/pass1.npz``, ``pass2.npz``, ``pass1.json``, ``pass2.json``,
``hand_checks.json`` and ``property_tests.xml`` (pytest's JUnit report), and
writes ``<dir>/summary.json``, ``<dir>/validation.json`` and
``<dir>/TABLES.md``. Every output is an aggregate. Any cell resting on fewer
than 50 unweighted records is marked and isn't cited.

The rule is ``docs/piece-b-validation-rule.md``: the five checks for
"validated", then the two for "close enough to support a claim" and
Washington's conditional rule.

Usage:
  uv run python scripts/summarize_population.py --dir results/population
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from wish_ltss import population as pop

STATES = ("TX", "DE", "WA")
OWNERSHIP = ("carrier", "pooled")
WA_VARIANTS = ("headline", "cost_6000", "cost_12000", "expenses_1000")
WA_COST_RANGE = ("cost_6000", "headline", "cost_12000")
WA_ASSUMPTION = {
    "headline": "$9,000 a month cost of care, $0 medical expenses",
    "cost_6000": "$6,000 a month cost of care, $0 medical expenses",
    "cost_12000": "$12,000 a month cost of care, $0 medical expenses",
    "expenses_1000": "$9,000 a month cost of care, $1,000 a month medical expenses",
}
MIN_RECORDS = 50
MAX_OWNERSHIP_GAP = 0.05
MAX_UNMODELED = 0.01
DEADLINE = "2026-12-16"
DEADLINE_UTC = datetime(2026, 12, 16, 23, 59, 59, 999999, tzinfo=timezone.utc)
EXPECTED_PASS_RUNS = {
    1: [f"alone:{own}:{wa}" for own in OWNERSHIP for wa in WA_VARIANTS]
    + [f"same_facility:{own}:headline" for own in OWNERSHIP],
    2: [f"alone:{own}:{wa}" for own in OWNERSHIP for wa in WA_VARIANTS],
}
EXPECTED_STATE_COUNTS = {"TX": 636, "DE": 558, "WA": 543}
EXPECTED_SELF_CARE = 93
INCOME_MEDIAN_BAND = (1_000.0, 4_000.0)
INCOME_ZERO_SHARE_MAX = 0.15
HAND_CHECK_CASES = 30
HAND_CHECKS_TOTAL = 60
HAND_CHECKS_PER_CELL = 10
INCOME = "is_medicaid_ltss_income_eligible"
RESOURCE = "medicaid_ltss_csra_resource_eligible"
BOTH = "is_medicaid_ltss_financial_threshold_eligible"
PATHWAY = "medicaid_ltss_financial_pathway"
HOME_EQUITY = "medicaid_ltss_home_equity_eligible"
TESTS = {"income": INCOME, "resource": RESOURCE, "both": BOTH}
REQUIRED_HAND_FIELDS = (PATHWAY, INCOME, RESOURCE, HOME_EQUITY, BOTH)
REQUIRED_PROPERTY_TESTS = (
    "test_carrier_keeps_each_persons_own_assets",
    "test_pooled_conserves_household_assets_and_reaches_only_older_units",
    "test_each_target_applies_exactly_once_across_the_two_passes",
    "test_same_facility_takes_both_spouses_only_when_both_are_targets",
    "test_screen_inputs_follow_the_rule",
    "test_spouse_is_symmetric_and_within_the_marital_unit",
    "test_a_couples_resource_test_is_no_harder_than_an_individuals",
    "test_one_persons_pass_never_gets_harder_as_resources_fall",
    "test_a_couples_pass_never_gets_harder_as_resources_fall",
)


def load_npz_checked(path: Path) -> tuple[dict[str, np.ndarray], str]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    with np.load(io.BytesIO(raw), allow_pickle=False) as zf:
        arrays = {k: zf[k] for k in zf.files}
    return arrays, digest


def weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    order = np.argsort(values, kind="stable")
    cumulative = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(cumulative, cumulative[-1] / 2)])


def weighted_quantiles(values, weights, qs=(0.25, 0.5, 0.75)):
    if values.size == 0 or not np.all(np.isfinite(values)):
        return [None for _ in qs]
    order = np.argsort(values, kind="stable")
    v, w = values[order], weights[order]
    cumulative = np.cumsum(w)
    if cumulative[-1] <= 0:
        return [None for _ in qs]
    return [float(v[np.searchsorted(cumulative, q * cumulative[-1])]) for q in qs]


def cell(flags, weights):
    """A weighted share with its unweighted record count."""
    n = int(flags.size)
    total = float(weights.sum())
    share = float(np.sum(weights[flags]) / total) if total > 0 else None
    return {"share": share, "records": n, "under_50": n < MIN_RECORDS}


class Run:
    """One run's applicants across both passes, with weights and groups."""

    def __init__(self, passes, mode, ownership, wa, excluded_indices: set[int] | None = None):
        name = f"{mode}:{ownership}:{wa}"
        numbers = (1, 2) if mode == "alone" else (1,)
        parts = {}
        for n in numbers:
            saved = passes[n]
            keys = [k for k in saved if k.startswith(name + ":")]
            for key in keys:
                parts.setdefault(key[len(name) + 1 :], []).append(saved[key])
        self.data = {k: np.concatenate(v) for k, v in parts.items()}
        if excluded_indices:
            keep = ~np.isin(self.data["index"], sorted(excluded_indices))
            self.data = {k: v[keep] for k, v in self.data.items()}
        base = passes[1]
        index = self.data["index"]
        self.weight = base["weight"][index].astype(np.float64)
        self.state = base["state"][index].astype(str)
        self.self_care = base["self_care"][index].astype(bool)

    def __getitem__(self, key):
        return self.data[key]


def shares(run, mask):
    w = run.weight[mask]
    return {label: cell(run[v][mask].astype(bool), w) for label, v in TESTS.items()}


def summarize_run(run, *, include_tx_fallback: bool = False, suppress_gaps: bool = False):
    out = {"by_state": {}, "by_state_and_pathway": {}, "gap_quartiles": {}}
    for state in STATES:
        mask = run.state == state
        out["by_state"][state] = shares(run, mask)
        out["by_state"][state]["unmodeled"] = cell(run[PATHWAY][mask] == "UNMODELED", run.weight[mask])
        out["by_state"][state]["unmodeled_records"] = int(np.sum(mask & (run[PATHWAY] == "UNMODELED")))
        for pathway in np.unique(run[PATHWAY][mask]):
            sub = mask & (run[PATHWAY] == pathway)
            out["by_state_and_pathway"][f"{state}:{pathway}"] = {
                "share_of_state": cell(run[PATHWAY][mask] == pathway, run.weight[mask]),
                **shares(run, sub),
            }
        modeled = mask & (run[PATHWAY] != "UNMODELED")
        out["gap_quartiles"][state] = {
            gap: (
                [None, None, None]
                if suppress_gaps
                else weighted_quantiles(run[gap][modeled].astype(np.float64), run.weight[modeled])
            )
            for gap in ("income_gap", "resource_gap")
        }
    out["self_care_pooled"] = shares(run, run.self_care)
    out["all_three_states"] = shares(run, np.ones(run.weight.size, dtype=bool))
    if include_tx_fallback:
        tx_mask = run.state == "TX"
        out["texas_fallback"] = cell(
            run["medicaid_ltss_assistance_unit_size"][tx_mask] == 1, run.weight[tx_mask]
        )
    return out


ISO_TZ_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$"
)


def parse_utc_timestamp(
    value: object, elapsed_seconds: float = 0.0, *, allow_naive: bool = False
) -> datetime | None:
    """Strictly parse an ISO-8601 timestamp and convert completion time to UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    s = value.strip()
    if not allow_naive and not ISO_TZ_RE.match(s):
        return None
    if "T" not in s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        if not allow_naive:
            return None
        dt = dt.replace(tzinfo=datetime.now().astimezone().tzinfo)
    if not math.isfinite(elapsed_seconds) or elapsed_seconds < 0:
        return None
    return (dt + timedelta(seconds=elapsed_seconds)).astimezone(timezone.utc)


def junit(path: Path) -> dict:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    attrs_complete = bool(suites) and all(
        all(s.get(k) is not None for k in ("tests", "failures", "errors", "skipped", "time", "timestamp"))
        for s in suites
    )
    suite_nonneg = False
    if attrs_complete:
        per_suite = []
        suite_nonneg = True
        for s in suites:
            row = {}
            for k in ("tests", "failures", "errors", "skipped"):
                raw = s.get(k, "")
                if not raw.isascii() or not raw.isdigit():
                    suite_nonneg = False
                    break
                row[k] = int(raw)
            if not suite_nonneg:
                per_suite = []
                break
            per_suite.append(row)
    else:
        per_suite = []
    totals = {
        k: sum(row[k] for row in per_suite) if suite_nonneg else -1
        for k in ("tests", "failures", "errors", "skipped")
    }
    cases = list(root.iter("testcase"))
    suite_counts_match = suite_nonneg and all(
        len(s.findall("testcase")) == row["tests"]
        for s, row in zip(suites, per_suite)
    )
    passed_names: set[str] = set()
    failed_or_skipped: list[str] = []
    unnamed_cases = 0
    for tc in cases:
        raw_name = (tc.get("name") or "").strip()
        if not raw_name:
            unnamed_cases += 1
        base_name = raw_name.split("[", 1)[0]
        bad = any(tc.find(tag) is not None for tag in ("failure", "error", "skipped"))
        if bad:
            failed_or_skipped.append(raw_name or "<unnamed>")
        elif base_name:
            passed_names.add(base_name)
    missing_required = [name for name in REQUIRED_PROPERTY_TESTS if name not in passed_names]
    completion_times: list[datetime] = []
    timestamps_valid = attrs_complete
    for s in suites:
        raw_ts = s.get("timestamp")
        raw_time = s.get("time")
        if raw_time is None:
            timestamps_valid = False
            break
        try:
            elapsed = float(raw_time)
        except ValueError:
            timestamps_valid = False
            break
        parsed = parse_utc_timestamp(raw_ts, elapsed_seconds=elapsed, allow_naive=False)
        if parsed is None:
            timestamps_valid = False
            break
        completion_times.append(parsed)
    latest_dt = max(completion_times) if (timestamps_valid and completion_times) else None
    latest_ts = latest_dt.strftime("%Y-%m-%dT%H:%M:%SZ") if latest_dt is not None else ""
    named_cases = len(cases) - unnamed_cases
    totals["named_testcases"] = named_cases
    totals["unnamed_testcases"] = unnamed_cases
    totals["suite_counts_match"] = suite_counts_match
    totals["missing_required_tests"] = missing_required
    totals["failed_or_skipped_cases"] = failed_or_skipped
    totals["timestamp_utc"] = latest_ts
    totals["passes"] = (
        attrs_complete
        and suite_counts_match
        and totals["tests"] > 0
        and len(cases) == totals["tests"]
        and unnamed_cases == 0
        and named_cases == totals["tests"]
        and totals["failures"] == 0
        and totals["errors"] == 0
        and totals["skipped"] == 0
        and not missing_required
        and not failed_or_skipped
        and latest_dt is not None
    )
    return totals


def pct(share):
    return "n/a" if share is None else f"{100 * share:.1f}%"


def render(summary, validation) -> str:
    lines = [
        "# Piece B: the 65+ population through the Medicaid LTSS screen",
        "",
        "`scripts/summarize_population.py` builds these tables from both passes. "
        "The screen runs for July 2026 on every person of unadvanced 2024 frame age 65 or older in Texas, "
        "Delaware, and Washington households of the pinned population file, modeling each "
        "person as a nursing-facility applicant with any spouse at home. Shares use person "
        "weights; `Records` gives unweighted record counts, and any cell marked `†` rests on "
        "fewer than 50 unweighted records and is withheld from claims. Self-care difficulty "
        "means CPS `PEDISDRS == 1` (difficulty dressing or bathing). \"Both\" reports the "
        "composite Medicaid long-term services and supports (LTSS) financial screen; everyone "
        "passes the home-equity test because the file holds no home values, so home-equity gaps "
        "are omitted. Retirement accounts also count as zero. Washington headline figures assume "
        + WA_ASSUMPTION["headline"]
        + ".",
        "",
        f"**Validated: {'yes' if validation['validated'] else 'no'}.** "
        f"**Population figures may be cited: {'yes' if validation['population_figures_may_be_cited'] else 'no'}.** "
        f"**Results may be published: {'yes' if validation['results_may_be_published'] else 'no'}.** "
        "See `validation.json`. **Losses and rounding explain the gap between the screen's default "
        "income and SSI's gross income: "
        f"{'yes' if validation['checks']['4_income_default_plausible']['screen_default_difference_explained'] else 'no'}.**",
        "",
        "## Shares passing, by state and ownership scenario",
        "",
        "| State | Ownership | Records | Income test | Resource test | Both | Unmodeled (records) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]

    def mark(c):
        return pct(c["share"]) + (" †" if c["under_50"] else "")

    for state in STATES:
        for own in OWNERSHIP:
            s = summary["headline"][own]["by_state"][state]
            u_count = validation["checks"]["3_unmodeled_under_1pct"]["by_ownership_and_state"][
                f"{own}:{state}"
            ]["unmodeled_records"]
            wa_cond_inc = (
                " (conditional on cost)"
                if state == "WA" and validation["washington_cost_of_care"][f"{own}:income"]["conditional_on_cost_of_care"]
                else ""
            )
            wa_cond_both = (
                " (conditional on cost)"
                if state == "WA" and validation["washington_cost_of_care"][f"{own}:both"]["conditional_on_cost_of_care"]
                else ""
            )
            lines.append(
                f"| {state} | {own} | {s['both']['records']} | {mark(s['income'])}{wa_cond_inc} | {mark(s['resource'])} | {mark(s['both'])}{wa_cond_both} | {mark(s['unmodeled'])} ({u_count}) |"
            )
    for own in OWNERSHIP:
        s = summary["headline"][own]["self_care_pooled"]
        lines.append(
            f"| Self-care, pooled | {own} | {s['both']['records']} | {mark(s['income'])} | {mark(s['resource'])} | {mark(s['both'])} | |"
        )
    lines += [
        "",
        "## Shares passing, by state and pathway (headline)",
        "",
        "| State | Pathway | Ownership | Records | Share of state | Income test | Resource test | Both |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for own in OWNERSHIP:
        for key, s in sorted(summary["headline"][own]["by_state_and_pathway"].items()):
            state, pathway = key.split(":", 1)
            mn_cond_inc = (
                " (conditional on cost)"
                if state == "WA"
                and pathway == "INSTITUTIONAL_MEDICALLY_NEEDY"
                and validation["washington_cost_of_care"].get(
                    f"{own}:medically_needy:income",
                    validation["washington_cost_of_care"][f"{own}:income"],
                )["conditional_on_cost_of_care"]
                else ""
            )
            mn_cond_both = (
                " (conditional on cost)"
                if state == "WA"
                and pathway == "INSTITUTIONAL_MEDICALLY_NEEDY"
                and validation["washington_cost_of_care"].get(
                    f"{own}:medically_needy:both",
                    validation["washington_cost_of_care"][f"{own}:both"],
                )["conditional_on_cost_of_care"]
                else ""
            )
            lines.append(
                f"| {state} | {pathway} | {own} | {s['both']['records']} | {mark(s['share_of_state'])} | {mark(s['income'])}{mn_cond_inc} | {mark(s['resource'])} | {mark(s['both'])}{mn_cond_both} |"
            )
    lines += [
        "",
        "## Ownership difference (pooled minus carrier, percentage points)",
        "",
        "| Group | Resource test | Both | Within 5 points |",
        "|---|---:|---:|---|",
    ]
    for group, gaps in validation["close_enough"]["ownership"]["gaps"].items():
        label = "Self-care, pooled" if group == "self_care_pooled" else group
        lines.append(
            f"| {label} | {100 * gaps['resource']:+.1f} | {100 * gaps['both']:+.1f} | {'yes' if gaps['within'] else 'no'} |"
        )
    lines += [
        "",
        "## Washington across its assumed cost of care (headline ownership: carrier)",
        "",
        "| Assumption | Income test | Both |",
        "|---|---:|---:|",
    ]
    for wa in WA_VARIANTS:
        s = summary["washington"]["carrier"][wa]
        lines.append(f"| {WA_ASSUMPTION[wa]} | {mark(s['income'])} | {mark(s['both'])} |")
    lines += [
        "",
        "## Gap to each threshold, weighted quartiles (headline, carrier)",
        "",
        "Threshold less value, $ a month for income and $ for resources; negative means the test fails. Modeled cases only.",
        "",
        "| State | Income gap (25th, median, 75th) | Resource gap (25th, median, 75th) |",
        "|---|---|---|",
    ]
    if validation["gap_figures"]["reported"]:
        for state in STATES:
            q = summary["headline"]["carrier"]["gap_quartiles"][state]
            st = summary["headline"]["carrier"]["by_state"][state]
            unmodeled_n = (
                st["unmodeled_records"]
                if "unmodeled_records" in st
                else round(st["unmodeled"]["share"] * st["unmodeled"]["records"])
            )
            modeled_n = st["both"]["records"] - unmodeled_n
            u50 = " †" if modeled_n < MIN_RECORDS else ""
            fmt = lambda xs: ", ".join("n/a" if x is None else f"{round(x) + 0:,}" for x in xs) + u50
            lines.append(f"| {state} | {fmt(q['income_gap'])} | {fmt(q['resource_gap'])} |")
    else:
        lines.append(
            "| Withheld | A gap's sign contradicts the screen's own test or is nonfinite in some run; see `validation.json` | |"
        )
    same_sc_records = summary["same_facility"]["carrier"]["self_care_pooled"]["both"]["records"]
    lines += [
        "",
        "## Sensitivity: both spouses in the same facility",
        "",
        "Couples where both spouses are unadvanced 2024 frame age 65 or older. Texas receives unit size 2 as input and falls back to individual budgets (unit 1) under G-6120 when the couple exceeds either couple limit; Delaware derives its own unit; Washington budgets each spouse individually. These cells are not part of the validation checks."
        + (
            f" Pooled same-facility self-care cells ({same_sc_records} records each, under 50) are flagged in `validation.json` and omitted from the table below."
            if same_sc_records < MIN_RECORDS
            else ""
        ),
        "",
        "| State | Ownership | Records | Resource test | Both |",
        "|---|---|---:|---:|---:|",
    ]
    for own in OWNERSHIP:
        for state in STATES:
            s = summary["same_facility"][own]["by_state"][state]
            lines.append(f"| {state} | {own} | {s['both']['records']} | {mark(s['resource'])} | {mark(s['both'])} |")
    tx_fb = {
        own: summary["same_facility"][own].get("texas_fallback")
        for own in OWNERSHIP
    }
    if all(tx_fb.values()):
        lines += [
            "",
            f"Texas G-6120 fallback to individual budgets (unit 1): {mark(tx_fb['carrier'])} weighted ({tx_fb['carrier']['records']} records evaluated) under carrier, {mark(tx_fb['pooled'])} under pooled.",
        ]
    return "\n".join(lines) + "\n"


def _is_nonneg_gap(value: object, bound: float = 0.01) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and 0.0 <= float(value) <= bound
    )


def check_hand_checks(hand: dict, pass_hashes: dict[int, str], metas: dict[int, dict]) -> dict:
    for n in (1, 2):
        checked = hand.get("passes_checked", {}).get(str(n))
        expected = {"npz_sha256": pass_hashes[n], "finished_utc": metas[n]["finished_utc"]}
        if checked != expected:
            raise RuntimeError(f"hand_checks.json checked a different pass {n}; rerun the hand checks")
    cells = hand.get("by_state_and_ownership")
    expected_cells = {f"{s}:{o}" for s in STATES for o in OWNERSHIP}
    cells_ok = isinstance(cells, dict) and set(cells) == expected_cells and all(
        isinstance(cells[c], dict)
        and type(cells[c].get("checks")) is int
        and type(cells[c].get("all_match")) is int
        and cells[c]["checks"] == HAND_CHECKS_PER_CELL
        and cells[c]["all_match"] == HAND_CHECKS_PER_CELL
        for c in expected_cells
    )
    mismatches = hand.get("mismatches_by_field")
    fields_ok = isinstance(mismatches, dict) and set(mismatches) == set(REQUIRED_HAND_FIELDS) and all(
        type(v) is int and v == 0 for v in mismatches.values()
    )
    unit_val = hand.get("unit_size_mismatches")
    unit_ok = type(unit_val) is int and unit_val == 0
    income_gap_ok = _is_nonneg_gap(hand.get("max_countable_income_abs_gap"))
    resource_gap_ok = _is_nonneg_gap(hand.get("max_resource_abs_gap"))
    snapshot_gap_ok = _is_nonneg_gap(hand.get("max_snapshot_abs_gap"))
    all_match_ok = type(hand.get("all_match")) is bool and hand["all_match"] is True
    age_match_ok = (
        type(hand.get("independent_age_matches_h5")) is bool
        and hand["independent_age_matches_h5"] is True
    )
    cases_ok = type(hand.get("cases")) is int and hand["cases"] == HAND_CHECK_CASES
    checks_ok = type(hand.get("checks")) is int and hand["checks"] == HAND_CHECKS_TOTAL
    finished_dt = parse_utc_timestamp(hand.get("finished_utc"))
    passes = (
        all_match_ok
        and cases_ok
        and checks_ok
        and cells_ok
        and fields_ok
        and unit_ok
        and income_gap_ok
        and resource_gap_ok
        and snapshot_gap_ok
        and age_match_ok
        and finished_dt is not None
    )
    return {
        "passes": passes,
        "cases": hand.get("cases"),
        "checks": hand.get("checks"),
        "mismatches_by_field": mismatches if isinstance(mismatches, dict) else {},
        "cells_complete": cells_ok,
        "unit_size_mismatches": unit_val,
        "finished_utc": hand.get("finished_utc"),
    }


def _recompute_pass_disagreements(saved: dict[str, np.ndarray], run_names: list[str]) -> dict[str, dict[str, int]]:
    recomputed = {}
    for name in run_names:
        recomputed[name] = pop.gap_disagreements(
            saved[f"{name}:{PATHWAY}"],
            saved[f"{name}:income_gap"],
            saved[f"{name}:{INCOME}"],
            saved[f"{name}:resource_gap"],
            saved[f"{name}:{RESOURCE}"],
        )
    return recomputed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args()
    d = args.dir
    for name in ("summary.json", "validation.json", "TABLES.md"):
        (d / name).unlink(missing_ok=True)  # never leave an earlier attempt's result in place
    passes, pass_hashes, metas = {}, {}, {}
    for n in (1, 2):
        passes[n], pass_hashes[n] = load_npz_checked(d / f"pass{n}.npz")
        metas[n] = json.loads((d / f"pass{n}.json").read_text())
        if metas[n].get("npz_sha256") != pass_hashes[n]:
            raise RuntimeError(f"pass{n}.json npz_sha256 does not match pass{n}.npz bytes")
    for key in ("person_id", "age", "assets", "weight", "state", "self_care", "model:ssi_unearned_income"):
        if key in passes[1] and key in passes[2]:
            if passes[1][key].dtype.kind == "f":
                if not np.allclose(passes[1][key], passes[2][key]):
                    raise RuntimeError(f"the passes disagree on {key}")
            elif not np.array_equal(passes[1][key], passes[2][key]):
                raise RuntimeError(f"the passes disagree on {key}")

    base = passes[1]
    target = (base["age"] >= 65) & np.isin(base["state"].astype(str), STATES)
    target_counts = {state: int(np.sum(target & (base["state"].astype(str) == state))) for state in STATES}
    self_care_count = int(np.sum(target & base["self_care"].astype(bool)))

    # Monotonicity exceptions documented by pass metadata (excluded from claims).
    excluded_indices: set[int] = set()
    for n in (1, 2):
        excluded_indices.update(int(x) for x in metas[n].get("monotonicity_exception_indices", []))

    # Verify manifest gap_disagreements covers every expected run AND matches
    # recomputed disagreements from the saved pass arrays.
    disagreements = {}
    for n in (1, 2):
        expected_runs = EXPECTED_PASS_RUNS[n]
        manifest_disag = metas[n].get("gap_disagreements")
        if not isinstance(manifest_disag, dict) or set(manifest_disag) != set(expected_runs):
            raise RuntimeError(f"pass {n} gap_disagreements missing required runs")
        recomputed = _recompute_pass_disagreements(passes[n], expected_runs)
        for run_name in expected_runs:
            m_counts = manifest_disag[run_name]
            r_counts = recomputed[run_name]
            if m_counts != r_counts:
                disagreements[f"pass{n}:{run_name}"] = {
                    "manifest": m_counts,
                    "recomputed": r_counts,
                    "manifest_mismatch": True,
                }
            elif any(r_counts.values()):
                disagreements[f"pass{n}:{run_name}"] = r_counts
    suppress_gaps = bool(disagreements)

    summary = {"headline": {}, "washington": {}, "same_facility": {}}
    runs = {}
    full_runs = {}
    for own in OWNERSHIP:
        full_runs[own] = Run(passes, "alone", own, "headline", excluded_indices=None)
        runs[own] = Run(passes, "alone", own, "headline", excluded_indices=excluded_indices)
        summary["headline"][own] = summarize_run(runs[own], suppress_gaps=suppress_gaps)
        summary["washington"][own] = {}
        for wa in WA_VARIANTS:
            run = runs[own] if wa == "headline" else Run(
                passes, "alone", own, wa, excluded_indices=excluded_indices
            )
            summary["washington"][own][wa] = shares(run, run.state == "WA")
        summary["same_facility"][own] = summarize_run(
            Run(passes, "same_facility", own, "headline", excluded_indices=excluded_indices),
            include_tx_fallback=True,
            suppress_gaps=suppress_gaps,
        )

    # Full headline passes must cover every target once each (even if a target
    # is listed as a monotonicity exception for claim figures), so an omitted
    # target cannot hide an unmodeled record in Check 3.
    all_target_indices = np.flatnonzero(target)
    for own in OWNERSHIP:
        if not np.array_equal(np.sort(full_runs[own]["index"]), all_target_indices):
            raise RuntimeError(f"{own}: full passes do not cover every target once each")
    expected_indices = all_target_indices
    if excluded_indices:
        expected_indices = expected_indices[~np.isin(expected_indices, sorted(excluded_indices))]
    for own in OWNERSHIP:
        applied = np.sort(runs[own]["index"])
        if not np.array_equal(applied, expected_indices):
            raise RuntimeError(f"{own}: applicants across the passes aren't the targets, once each")

    hand = json.loads((d / "hand_checks.json").read_text())
    hand_check = check_hand_checks(hand, pass_hashes, metas)
    tests = junit(d / "property_tests.xml")

    # Check 3 uses the FULL headline target population (unexcluded) and checks
    # exact per-pass reason count coverage with string reasons.
    unmodeled_by = {}
    for own in OWNERSHIP:
        for state in STATES:
            full_mask = full_runs[own].state == state
            cell_u = cell(full_runs[own][PATHWAY][full_mask] == "UNMODELED", full_runs[own].weight[full_mask])
            unmodeled_count = int(
                np.sum((full_runs[own].state == state) & (full_runs[own][PATHWAY] == "UNMODELED"))
            )
            pass_coverage = {}
            all_passes_explained = True
            for n in (1, 2):
                rname = f"alone:{own}:headline"
                idx_n = passes[n][f"{rname}:index"]
                st_n = passes[1]["state"][idx_n].astype(str)
                pw_n = passes[n][f"{rname}:{PATHWAY}"].astype(str)
                u_n = int(np.sum((st_n == state) & (pw_n == "UNMODELED")))
                reason_entry = metas[n].get("unmodeled_reasons", {}).get(f"{own}:{state}")
                covered = 0
                if reason_entry is None or reason_entry == [] or reason_entry == {}:
                    covered = 0
                elif (
                    isinstance(reason_entry, dict)
                    and type(reason_entry.get("count")) is int
                    and reason_entry["count"] > 0
                    and isinstance(reason_entry.get("reason"), str)
                    and bool(reason_entry["reason"].strip())
                ):
                    covered = reason_entry["count"]
                elif isinstance(reason_entry, list):
                    valid_items = [
                        e["count"]
                        for e in reason_entry
                        if isinstance(e, dict)
                        and type(e.get("count")) is int
                        and e["count"] > 0
                        and isinstance(e.get("reason"), str)
                        and bool(e["reason"].strip())
                    ]
                    covered = sum(valid_items) if len(valid_items) == len(reason_entry) else -1
                else:
                    covered = -1
                explained_n = (u_n == 0 and covered == 0) or (u_n > 0 and covered == u_n)
                all_passes_explained = all_passes_explained and explained_n
                pass_coverage[f"pass{n}"] = {"unmodeled_records": u_n, "explained_records": covered, "explained": explained_n}
            unmodeled_by[f"{own}:{state}"] = {
                **cell_u,
                "unmodeled_records": unmodeled_count,
                "by_pass": pass_coverage,
                "explained": all_passes_explained,
            }

    # Check 0: verify unrounded counts directly from arrays and both pass manifests.
    counts_in_meta_ok = all(
        set(metas[n]["input_checks"].get("target_records_by_state", {})) == set(STATES)
        and metas[n]["input_checks"]["target_records_by_state"] == target_counts
        and metas[n]["input_checks"].get("self_care_records_pooled") == self_care_count
        for n in (1, 2)
    )
    counts_ok = (
        counts_in_meta_ok
        and target_counts == EXPECTED_STATE_COUNTS
        and self_care_count == EXPECTED_SELF_CARE
    )

    # Check 4: compute unrounded weighted median & zero share directly from pass arrays.
    monthly_unearned = base["model:ssi_unearned_income"][target] / 12.0
    w_target = base["weight"][target].astype(np.float64)
    raw_median = weighted_median(monthly_unearned, w_target)
    raw_zero_share = float(np.sum(w_target[monthly_unearned <= 0]) / np.sum(w_target))
    income_ok = (
        INCOME_MEDIAN_BAND[0] <= raw_median <= INCOME_MEDIAN_BAND[1]
        and raw_zero_share < INCOME_ZERO_SHARE_MAX
        and type(metas[1]["input_checks"].get("income_check_passes")) is bool
        and metas[1]["input_checks"]["income_check_passes"] is True
        and type(metas[2]["input_checks"].get("income_check_passes")) is bool
        and metas[2]["input_checks"]["income_check_passes"] is True
    )

    # Not a check: whether losses and rounding explain why the screen's default income
    # differs from SSI's gross income (the rule's last addition of 23 December 2026).
    differences = {str(n): metas[n]["input_checks"].get("screen_default_against_ssi_gross") for n in (1, 2)}
    difference_explained = all(pop.income_difference_explained(d) for d in differences.values())

    # Check 5: strict parsed UTC completion times for all four required activities (no fallbacks).
    raw_timestamps = {
        "pass1": metas[1].get("finished_utc"),
        "pass2": metas[2].get("finished_utc"),
        "hand_checks": hand.get("finished_utc"),
        "property_tests": tests.get("timestamp_utc"),
    }
    parsed_timestamps = {k: parse_utc_timestamp(v) for k, v in raw_timestamps.items()}
    all_parsed = all(dt is not None for dt in parsed_timestamps.values())
    deadline_ok = all_parsed and all(dt <= DEADLINE_UTC for dt in parsed_timestamps.values() if dt is not None)
    finished = (
        max(dt for dt in parsed_timestamps.values() if dt is not None).strftime("%Y-%m-%dT%H:%M:%SZ")
        if all_parsed
        else ""
    )
    timestamps = {
        k: (dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt is not None else None)
        for k, dt in parsed_timestamps.items()
    }

    checks = {
        "0_target_counts_match_rule": {
            "passes": counts_ok,
            "target_records_by_state": target_counts,
            "self_care_records_pooled": self_care_count,
        },
        "1_hand_checks_match": hand_check,
        "2_property_tests_pass": tests,
        "3_unmodeled_under_1pct": {
            "passes": all(
                c["share"] is not None and c["share"] <= MAX_UNMODELED and c["explained"]
                for c in unmodeled_by.values()
            ),
            "by_ownership_and_state": unmodeled_by,
        },
        "4_income_default_plausible": {
            "passes": income_ok,
            "income_default_weighted_median_monthly_raw": raw_median,
            "income_default_weighted_share_zero_raw": raw_zero_share,
            "income_default_weighted_median_monthly": round(raw_median, 2),
            "income_default_weighted_share_zero": round(raw_zero_share, 4),
            # Reported beside the check, not part of it (the rule's addition of 23 December 2026).
            "screen_default_by_pass": {str(n): metas[n]["input_checks"].get("screen_default") for n in (1, 2)},
            "screen_default_difference_explained": difference_explained,
            "screen_default_against_ssi_gross_by_pass": differences,
        },
        "5_done_by_16_december": {
            "passes": deadline_ok,
            "finished_utc": finished,
            "all_timestamps": timestamps,
        },
    }
    validated = all(c["passes"] for c in checks.values())
    # Check 5's deadline has passed, so a rerun is judged on checks 0 to 4
    # (the rule's addendum of 20 December 2026).
    rerun_ok = all(c["passes"] for name, c in checks.items() if name != "5_done_by_16_december")

    gaps = {}
    for group in (*STATES, "self_care_pooled"):
        pick = (lambda s: s["self_care_pooled"]) if group == "self_care_pooled" else (lambda s, g=group: s["by_state"][g])
        carrier, pooled = pick(summary["headline"]["carrier"]), pick(summary["headline"]["pooled"])
        g = {t: pooled[t]["share"] - carrier[t]["share"] for t in ("resource", "both")}
        enough_records = all(
            not carrier[t]["under_50"] and not pooled[t]["under_50"] for t in ("resource", "both")
        )
        g["within"] = enough_records and all(abs(g[t]) <= MAX_OWNERSHIP_GAP for t in ("resource", "both"))
        gaps[group] = g
    ownership_ok = all(g["within"] for g in gaps.values())

    cells_under_50 = sorted(
        {
            f"headline:{own}:{key}"
            for own in OWNERSHIP
            for key, c in summary["headline"][own]["by_state_and_pathway"].items()
            if c["both"]["under_50"]
        }
        | {
            f"headline:{own}:self_care_pooled"
            for own in OWNERSHIP
            if summary["headline"][own]["self_care_pooled"]["both"]["under_50"]
        }
        | {
            f"same_facility:{own}:self_care_pooled"
            for own in OWNERSHIP
            if summary["same_facility"][own]["self_care_pooled"]["both"]["under_50"]
        }
        | {
            f"same_facility:{own}:{key}"
            for own in OWNERSHIP
            for key, c in summary["same_facility"][own]["by_state_and_pathway"].items()
            if c["both"]["under_50"]
        }
    )

    washington = {}
    wa_mn_by_variant: dict[tuple[str, str], dict] = {}
    for own in OWNERSHIP:
        for wa in WA_VARIANTS:
            run = runs[own] if wa == "headline" else Run(
                passes, "alone", own, wa, excluded_indices=excluded_indices
            )
            wa_mn_mask = (run.state == "WA") & (run[PATHWAY] == "INSTITUTIONAL_MEDICALLY_NEEDY")
            wa_mn_by_variant[(own, wa)] = shares(run, wa_mn_mask)
        for t in TESTS:
            head = summary["washington"][own]["headline"][t]["share"]
            range_shares = [summary["washington"][own][wa][t]["share"] for wa in WA_COST_RANGE]
            span = max(range_shares) - min(range_shares)
            moves = {
                wa: summary["washington"][own][wa][t]["share"] - head for wa in ("cost_6000", "cost_12000")
            }
            washington[f"{own}:{t}"] = {
                "moves_across_cost_range": moves,
                "span_across_cost_range": span,
                "conditional_on_cost_of_care": span > MAX_OWNERSHIP_GAP,
            }
            mn_head = wa_mn_by_variant[(own, "headline")][t]["share"]
            mn_range = [
                wa_mn_by_variant[(own, wa)][t]["share"]
                for wa in WA_COST_RANGE
                if wa_mn_by_variant[(own, wa)][t]["share"] is not None
            ]
            mn_span = (max(mn_range) - min(mn_range)) if mn_range else 0.0
            washington[f"{own}:medically_needy:{t}"] = {
                "moves_across_cost_range": {
                    wa: (
                        wa_mn_by_variant[(own, wa)][t]["share"] - mn_head
                        if wa_mn_by_variant[(own, wa)][t]["share"] is not None and mn_head is not None
                        else None
                    )
                    for wa in ("cost_6000", "cost_12000")
                },
                "span_across_cost_range": mn_span,
                "conditional_on_cost_of_care": mn_span > MAX_OWNERSHIP_GAP,
            }
    validation = {
        "rule": "docs/piece-b-validation-rule.md",
        "checks": checks,
        "monotonicity_exceptions_excluded": len(excluded_indices),
        "validated": validated,
        "checks_0_to_4_pass": rerun_ok,
        "close_enough": {
            "ownership": {"passes": ownership_ok, "gaps": gaps},
            "cells_under_50_records": cells_under_50,
        },
        "washington_cost_of_care": washington,
        "gap_figures": {
            "reported": not disagreements,
            "runs_where_a_gap_contradicts_the_screen": disagreements,
        },
        # The rule's additions of 23 December 2026: no piece B result from this engine
        # is published unless losses and rounding explain the income difference and
        # checks 0 to 3 pass. Check 4 is the one those additions excuse.
        "results_may_be_published": difference_explained and all(c["passes"] for name, c in checks.items() if name[0] in "0123"),
        "population_figures_may_be_cited": validated and ownership_ok and difference_explained,
        "written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    summary["validated"] = validation["validated"]
    summary["population_figures_may_be_cited"] = validation["population_figures_may_be_cited"]
    (d / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True))
    (d / "validation.json").write_text(json.dumps(validation, indent=2, sort_keys=True))
    (d / "TABLES.md").write_text(render(summary, validation))
    print(json.dumps({k: validation[k] for k in ("validated", "results_may_be_published", "population_figures_may_be_cited")}))
    print(json.dumps({k: v["passes"] for k, v in checks.items()}))
    return 0 if rerun_ok and difference_explained else 1


if __name__ == "__main__":
    sys.exit(main())
