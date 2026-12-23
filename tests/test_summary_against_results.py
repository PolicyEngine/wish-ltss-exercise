"""The real summary against the committed results: a wrong word, heading, sign, row or setting is caught.

The full rerun deletes results/ before it runs the tests, so these run in the workflow's check job and locally.
"""

import csv
import json
import re
import shutil
from pathlib import Path

import check_summary_figures as figures
import pytest

ROOT = Path(figures.__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / "results" / "TABLES.md").exists(), reason="results/ was deleted for a rerun")
SUMMARY = (ROOT / "docs" / "brookings-ltss-summary.md").read_text()
REAL_FACTS = [x for x in figures.FACTS_FILE.read_text().splitlines() if x and x[0] != "#"]


def problems(folder=ROOT / "results", text=SUMMARY) -> list[str]:
    """Everything the check would report."""
    try:
        said = figures.statements(figures.Results(folder))
    except (figures.ResultsError, KeyError, ValueError) as problem:
        return [repr(problem)]
    return [x for found in figures.check(text, list(said), REAL_FACTS) for x in found] + [x for x, holds in said.items() if not holds]


def test_the_summary_matches_the_results():
    assert problems() == []


def test_every_digit_of_the_summary_is_covered():
    said = [*figures.statements(figures.Results(ROOT / "results")), *REAL_FACTS]
    text = figures.squash(SUMMARY)
    spans = [m.span() for p in said for m in figures.exactly(figures.squash(p)).finditer(text)]
    assert [text[max(0, i - 20) : i + 20] for i, c in enumerate(text) if c.isdigit() and not any(a <= i < b for a, b in spans)] == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("about four-fifths of", "about one-fifth of"),
        ("equals about a tenth of", "equals about half of"),
        ("| ARC levy | ARC net cost |", "| ARC net cost | ARC levy |"),
        ("| ARC, 59+ | ARC, 62+ |", "| ARC, 62+ | ARC, 59+ |"),
        ("| Household | Texas | Delaware | Washington |\n", "| Household | Delaware | Texas | Washington |\n"),
        ("| Household | Texas | Delaware | Washington | New Jersey |", "| Household | Texas | Delaware | New Jersey | Washington |"),
        ("passes in Texas and Washington and fails in Delaware", "passes in Texas and Delaware and fails in Washington"),
        ("H.R. 4289's levy on them", "H.R. 2082's levy on them"),
        ("fail by $300.", "fail by $300 billion."),
        ("$1,167 per worker in the top decile", "$1,167 per household in the top decile"),
        ("resources under the Supplemental Poverty Measure would rise", "resources under the Supplemental Poverty Measure would fall"),
        ("only the Texas applicant with", "only the Delaware applicant with"),
        ("too many people had no unearned income", "too few people had no unearned income"),
        ("| 2 | 170 |", "| 11 | 170 |"),
    ],
)
def test_changed_words_and_headings_are_caught(old, new):
    assert SUMMARY.count(old) == 1
    assert problems(text=SUMMARY.replace(old, new))


def edited(tmp_path, name, change):
    """A copy of the results with one CSV's rows, or one JSON file, changed."""
    folder = tmp_path / "results"
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(ROOT / "results", folder, ignore=shutil.ignore_patterns("*.npz"))
    path = folder / name
    if name.endswith(".json"):
        data = json.loads(path.read_text())
        change(data)
        path.write_text(json.dumps(data))
        return folder
    with path.open() as handle:
        rows = list(csv.DictReader(handle))
    columns = list(rows[0])
    rows = change(rows)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, columns)
        writer.writeheader()
        writer.writerows(rows)
    return folder


def flip(pick, column):
    def change(rows):
        found = [r for r in rows if pick(r)]
        assert found and all(float(r[column]) for r in found)
        for r in found:
            r[column] = str(-float(r[column]))
        return rows

    return change


MOOP = "moop_offsets/moop_offsets.csv"


@pytest.mark.parametrize(
    ("case", "column"),
    [
        ("itemizing_retiree_middle", "fed_income_tax_change"),
        ("itemizing_retiree_middle", "incremental_moop_clawback"),
        ("itemizing_retiree_high", "fed_income_tax_change"),
        ("modest_retiree_snap_min", "snap_change"),
        ("modest_retiree_snap_min", "moop_reduction"),
        ("modest_retiree_snap_hud_full", "snap_change"),
        ("modest_retiree_snap_hud_full", "spm_net_income_change"),
        ("couple_both_in_effect_arc", "arc_surcharge"),
        ("couple_both_in_effect_arc", "oop_savings"),
    ],
)
def test_an_effect_that_changes_direction_is_caught(tmp_path, case, column):
    assert problems(edited(tmp_path, MOOP, flip(lambda r: r["case"] == case, column)))


@pytest.mark.parametrize("column", ["income_gap", "resource_gap", "equity_gap"])
def test_a_screen_gap_that_changes_sign_is_caught(tmp_path, column):
    case = {"income_gap": "single_modest", "resource_gap": "couple_spouse_63", "equity_gap": "single_home_900k"}[column]
    assert problems(edited(tmp_path, "households/screen.csv", flip(lambda r: r["case"] == case, column)))


@pytest.mark.parametrize("name", ["screen", "levies", "benefit_235h"])
def test_a_missing_or_repeated_household_row_is_caught(tmp_path, name):
    file = f"households/{name}.csv"
    for change in (lambda rows: rows[1:], lambda rows: rows[:-1], lambda rows: [*rows, rows[0]]):
        assert problems(edited(tmp_path, file, change))


def test_missing_full_benefit_rows_or_groups_are_caught(tmp_path):
    assert problems(edited(tmp_path, "households/benefit_235h.csv", lambda rows: [r for r in rows if not r["benefit"].startswith("full")]))
    assert problems(edited(tmp_path, MOOP, lambda rows: rows[1:]))
    assert problems(edited(tmp_path, "financing/arc_exempt_62/by_state.csv", lambda rows: [r for r in rows if r["state"] != "MT"]))
    assert problems(edited(tmp_path, "financing/hr4289/by_decile.csv", lambda rows: rows[1:]))


@pytest.mark.parametrize(
    ("state", "case", "column", "value"),
    [
        ("DE", "single_modest", "resource_threshold", "2200.0"),
        ("DE", "single_modest", "resource_gap", "700.0"),
        ("DE", "single_modest", "equity_limit", "900000"),
        ("WA", "couple_same_facility", "unit_size", "2"),
        ("TX", "couple_spouse_58", "csra", "30000.0"),
    ],
)
def test_a_resource_amount_the_prose_covers_is_caught(tmp_path, state, case, column, value):
    def change(rows):
        found = [r for r in rows if (r["state"], r["case"]) == (state, case)]
        assert found and all(r[column] != value for r in found)
        for r in found:
            r[column] = value
        return rows

    assert problems(edited(tmp_path, "households/screen.csv", change))


@pytest.mark.parametrize(
    ("scenario", "name", "value"),
    [
        ("arc_exempt_62", "exempt_age", 61),
        ("arc_exempt_60", "exempt_age", None),
        ("arc_all_workers", "exempt_age", 65),
        ("hr4289", "rates", {"employee": 0.003, "employer": 0.004, "self_employment": 0.006}),
        ("arc_exempt_59", "year", 2027),
        ("arc_exempt_63", "dataset_sha256_checked", "other"),
        ("arc_exempt_61", "versions", {"policyengine-us": "2.154.3", "policyengine-core": "3.49.41"}),
        ("arc_exempt_59", "scenario", "arc_exempt_62"),
    ],
)
def test_a_scenario_run_with_other_settings_is_caught(tmp_path, scenario, name, value):
    def change(meta):
        assert meta[name] != value
        meta[name] = value

    assert problems(edited(tmp_path, f"financing/{scenario}/meta.json", change))


def test_a_population_run_that_passes_the_income_check_is_caught(tmp_path):
    def change(validation):
        validation["checks"]["4_income_default_plausible"]["passes"] = True

    assert problems(edited(tmp_path, "population/validation.json", change))


def test_the_command_reports_a_failure(tmp_path, monkeypatch, capsys):
    wrong = tmp_path / "summary.md"
    wrong.write_text(re.sub("four-fifths", "one-fifth", SUMMARY))
    for summary, code in ((ROOT / "docs" / "brookings-ltss-summary.md", 0), (wrong, 1)):
        monkeypatch.setattr("sys.argv", ["check", "--results", str(ROOT / "results"), "--summary", str(summary)])
        assert figures.main() == code
    monkeypatch.setattr("sys.argv", ["check", "--results", str(edited(tmp_path, MOOP, lambda rows: rows[1:]))])
    assert figures.main() == 1
    assert "NOT checked" in capsys.readouterr().out
