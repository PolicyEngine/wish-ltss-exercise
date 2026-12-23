"""The summary check: a moved, missing, stale or uncovered number is caught."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_summary_figures.py"
spec = importlib.util.spec_from_file_location("check_summary_figures", SCRIPT)
figures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(figures)

TEXT = "In 2026 the levy raises $75.8 billion.\nThe\nmost is $1,165 per worker.\n\n| Total  |   75.82 | −33.21 |\n"
WANTED = ["raises $75.8 billion", "most is $1,165 per worker", "| Total | 75.82 | −33.21 |"]
FACTS = ["In 2026"]


def test_a_true_summary_passes():
    assert figures.check(TEXT, WANTED, FACTS) == ([], [], [])


@pytest.mark.parametrize("at", [i for i, c in enumerate(TEXT) if c.isdigit()])
def test_every_changed_digit_is_caught(at):
    changed = TEXT[:at] + str((int(TEXT[at]) + 1) % 10) + TEXT[at + 1 :]
    assert any(figures.check(changed, WANTED, FACTS))


def test_a_changed_sign_a_new_number_and_a_dropped_fact_are_caught():
    assert figures.check(TEXT.replace("−", "+"), WANTED, FACTS)[0] == [WANTED[2]]
    assert len(figures.check(TEXT + "And 12 more.", WANTED, FACTS)[2]) == 1
    assert figures.check(TEXT, WANTED, [*FACTS, "since 1986"])[1] == ["since 1986"]


@pytest.mark.parametrize("text", ["fail by $3,000", "fail by $300,000", "fail by $300.50", "fail by $3001"])
def test_a_figure_isnt_found_inside_a_longer_number(text):
    assert figures.check(text, ["fail by $300"], [])[0] == ["fail by $300"]


@pytest.mark.parametrize("text", ["fail by $300.", "fail by $300, then", "fail by $300 a"])
def test_a_figure_may_end_a_clause(text):
    assert figures.check(text, ["fail by $300"], []) == ([], [], [])
