"""The comparison of two runs: equal runs pass, and any moved, missing or doubled number fails."""

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "same_results.py"
spec = importlib.util.spec_from_file_location("same_results", SCRIPT)
same = importlib.util.module_from_spec(spec)
spec.loader.exec_module(same)


@pytest.fixture
def runs(tmp_path):
    a = tmp_path / "a"
    a.mkdir()
    meta = {
        "scenario": "s", "versions": {"x": "1"}, "policyengine_us_commit": "c", "dataset_sha256_checked": "d",
        "year": 2026, "national": {"surcharge_total": 7e10, "group_unexplained": 200.0}, "bases": {"mean_age_2026": 40.5},
    }  # fmt: skip
    (a / "meta.json").write_text(json.dumps(meta))
    for table in same.TABLES:
        (a / f"{table}.csv").write_text("key,total,surcharge_per_worker\nTX,5e9,400.0\nDE,2e8,\n")
    shutil.copytree(a, tmp_path / "b")
    return a, tmp_path / "b"


def edit(folder, table, old, new):
    text = (folder / f"{table}.csv").read_text()
    assert old in text
    (folder / f"{table}.csv").write_text(text.replace(old, new))


def test_equal_runs_and_rounding_pass(runs):
    a, b = runs
    assert same.differences(a, b) == (3 + 4 * len(same.TABLES), [])
    edit(b, "by_state", "5e9", "5000000900")
    edit(b, "by_state", "400.0", "400.009")
    assert same.differences(a, b)[1] == []


@pytest.mark.parametrize("table", same.TABLES)
@pytest.mark.parametrize("old, new", [("5e9", "5000006000"), ("400.0", "400.02"), ("2e8,", "2e8,1"), ("2e8", ""), ("DE", "WA")])
def test_any_moved_or_missing_cell_fails(runs, table, old, new):
    edit(runs[1], table, old, new)
    assert same.differences(*runs)[1]


@pytest.mark.parametrize("part, key, value", [("national", "surcharge_total", 7.00001e10), ("bases", "mean_age_2026", 40.51), ("national", "group_unexplained", 2e6)])
def test_any_moved_total_fails(runs, part, key, value):
    meta = json.loads((runs[1] / "meta.json").read_text())
    meta[part][key] = value
    (runs[1] / "meta.json").write_text(json.dumps(meta))
    assert [row[0] for row in same.differences(*runs)[1]] == [f"{part}/{key}"]


def test_other_runs_doubled_rows_and_missing_tables_are_errors(runs):
    a, b = runs
    edit(b, "leaves", "DE", "TX")
    with pytest.raises(RuntimeError, match="twice"):
        same.differences(a, b)
    (b / "leaves.csv").unlink()
    with pytest.raises(FileNotFoundError):
        same.differences(a, b)
    meta = json.loads((b / "meta.json").read_text()) | {"scenario": "t"}
    (b / "meta.json").write_text(json.dumps(meta))
    shutil.copy(a / "leaves.csv", b / "leaves.csv")
    with pytest.raises(RuntimeError, match="scenario"):
        same.differences(a, b)
