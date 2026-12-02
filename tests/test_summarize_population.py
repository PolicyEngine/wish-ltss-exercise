"""The piece B summarizer on made-up pass files: shares, coverage and the rule."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from wish_ltss import population as pop

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("summarize_population", ROOT / "scripts" / "summarize_population.py")
summ = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summ)

PATHWAYS = np.array(["SPECIAL_INCOME", "INSTITUTIONAL_MEDICALLY_NEEDY"])


def made_up(
    tmp_path: Path, seed: int = 0, unmodeled: bool = False, pooled_shift: float = 0.0, gap_errors: int = 0
):
    rng = np.random.default_rng(seed)
    n_units = 600
    sizes = rng.integers(1, 3, n_units)
    unit = np.repeat(np.arange(n_units), sizes)
    n = unit.size
    household = unit // 2
    state = np.array(["TX", "DE", "WA", "CA"])[household % 4]
    s = pop.Structure(
        person_id=np.arange(n, dtype=np.int64) * 3 + 1,
        household=household,
        marital_unit=unit,
        age=rng.integers(55, 95, n).astype(float),
        state=state,
        assets=rng.choice([0.0, 1_000.0, 50_000.0], n),
    )
    s.check()
    weight = rng.uniform(50, 500, n)
    common = {
        "person_id": s.person_id,
        "age": s.age,
        "state": s.state,
        "assets": s.assets,
        "weight": weight,
        "self_care": rng.random(n) < 0.2,
    }
    truth = {}
    for number in (1, 2):
        saved = dict(common)
        runs = [("alone", own, wa) for own in pop.OWNERSHIP for wa in pop.WA_VARIANTS]
        if number == 1:
            runs += [("same_facility", own, "headline") for own in pop.OWNERSHIP]
        for mode, own, wa in runs:
            applicant = pop.applicants(s, mode, number if mode == "alone" else 1)
            index = np.flatnonzero(applicant)
            k = index.size
            p_both = 0.5 + (pooled_shift if own == "pooled" else 0.0)
            name = f"{mode}:{own}:{wa}"
            both = rng.random(k) < p_both
            saved[f"{name}:index"] = index
            saved[f"{name}:{summ.PATHWAY}"] = np.where(
                unmodeled & (np.arange(k) % 10 == 0), "UNMODELED", PATHWAYS[rng.integers(0, 2, k)]
            )
            saved[f"{name}:{summ.INCOME}"] = both | (rng.random(k) < 0.3)
            saved[f"{name}:{summ.RESOURCE}"] = both | (rng.random(k) < 0.3)
            saved[f"{name}:{summ.BOTH}"] = both
            saved[f"{name}:income_gap"] = rng.normal(0, 500, k)
            saved[f"{name}:resource_gap"] = rng.normal(0, 5_000, k)
            truth.setdefault(name, {}).setdefault("index", []).append(index)
            truth[name].setdefault("both", []).append(both)
        np.savez_compressed(tmp_path / f"pass{number}.npz", **saved)
        (tmp_path / f"pass{number}.json").write_text(
            json.dumps(
                {
                    "finished_utc": f"2026-12-03T00:00:0{number}Z",
                    "gap_disagreements": {"alone:carrier:headline": {"income": gap_errors, "resource": 0}},
                    "input_checks": {
                        "counts_match_rule": True,
                        "income_check_passes": True,
                        "income_default_weighted_median_monthly": 1800.0,
                        "income_default_weighted_share_zero": 0.05,
                        "target_records_by_state": {},
                        "self_care_records_pooled": 93,
                    },
                }
            )
        )
    write_hand(tmp_path, all_match=True)
    (tmp_path / "property_tests.xml").write_text(
        '<testsuites><testsuite tests="12" failures="0" errors="0" skipped="0"/></testsuites>'
    )
    return s, weight, truth


def write_hand(tmp_path, all_match, mismatches=None):
    checked = {
        str(n): {
            "npz_sha256": hashlib.sha256((tmp_path / f"pass{n}.npz").read_bytes()).hexdigest(),
            "finished_utc": json.loads((tmp_path / f"pass{n}.json").read_text())["finished_utc"],
        }
        for n in (1, 2)
    }
    (tmp_path / "hand_checks.json").write_text(
        json.dumps(
            {"all_match": all_match, "checks": 60, "mismatches_by_field": mismatches or {}, "passes_checked": checked}
        )
    )


def run_main(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["summarize_population.py", "--dir", str(tmp_path)])
    assert summ.main() == 0
    return (
        json.loads((tmp_path / "summary.json").read_text()),
        json.loads((tmp_path / "validation.json").read_text()),
    )


def test_shares_match_a_direct_weighted_mean(tmp_path, monkeypatch):
    s, weight, truth = made_up(tmp_path)
    summary, validation = run_main(tmp_path, monkeypatch)
    for own in pop.OWNERSHIP:
        t = truth[f"alone:{own}:headline"]
        index, both = np.concatenate(t["index"]), np.concatenate(t["both"])
        for state in pop.STATES:
            mask = s.state[index] == state
            expected = np.sum(weight[index][mask] * both[mask]) / np.sum(weight[index][mask])
            got = summary["headline"][own]["by_state"][state]["both"]
            assert got["share"] == pytest.approx(expected)
            assert got["records"] == int(mask.sum())
    assert validation["validated"]
    assert (tmp_path / "TABLES.md").read_text().startswith("# Piece B")


def test_unmodeled_over_one_percent_fails_check_3(tmp_path, monkeypatch):
    made_up(tmp_path, unmodeled=True)
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["3_unmodeled_under_1pct"]["passes"]
    assert not validation["validated"]
    assert not validation["population_figures_may_be_cited"]


def test_a_large_ownership_gap_blocks_citation_but_not_validation(tmp_path, monkeypatch):
    made_up(tmp_path, pooled_shift=0.3)
    _, validation = run_main(tmp_path, monkeypatch)
    assert validation["validated"]
    assert not validation["close_enough"]["ownership"]["passes"]
    assert not validation["population_figures_may_be_cited"]


def test_a_failed_hand_check_fails_validation(tmp_path, monkeypatch):
    made_up(tmp_path)
    write_hand(tmp_path, all_match=False, mismatches={summ.BOTH: 1})
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["validated"]


def test_weighted_quantiles_on_equal_weights():
    values = np.arange(1, 101, dtype=float)
    assert summ.weighted_quantiles(values, np.ones(100)) == [25.0, 50.0, 75.0]


def test_hand_checks_of_other_passes_are_refused(tmp_path, monkeypatch):
    made_up(tmp_path)
    meta = json.loads((tmp_path / "pass2.json").read_text())
    meta["finished_utc"] = "2026-12-04T00:00:00Z"  # pass 2 reran after the hand checks
    (tmp_path / "pass2.json").write_text(json.dumps(meta))
    monkeypatch.setattr(sys, "argv", ["summarize_population.py", "--dir", str(tmp_path)])
    with pytest.raises(RuntimeError, match="different pass 2"):
        summ.main()
    assert not (tmp_path / "validation.json").exists()


def test_gaps_that_contradict_the_screen_are_withheld(tmp_path, monkeypatch):
    made_up(tmp_path, gap_errors=3)
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["gap_figures"]["reported"]
    assert "Withheld" in (tmp_path / "TABLES.md").read_text()
