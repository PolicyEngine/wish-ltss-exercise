"""The summary check's text matching, on a short made-up summary. test_summary_against_results.py tests the real one."""

import check_summary_figures as figures
import pytest

TEXT = "In 2026 the levy raises $75.8 billion.\nThe\nmost is $1,165 per worker.\n\n| Total  |   75.82 | −33.21 |\n"
WANTED = ["raises $75.8 billion", "most is $1,165 per worker", "| Total | 75.82 | −33.21 |"]
REVIEWED = "In 2026 the levy [raises $# billion …].\n\nThe [most is $# per worker …]. [| Total | # | −# …]\n"


def test_a_true_summary_passes_however_its_lines_break():
    assert figures.check(TEXT, WANTED, REVIEWED) == ([], [])
    assert figures.check(TEXT.replace("the levy", "the\nlevy"), WANTED, REVIEWED) == ([], [])


@pytest.mark.parametrize("at", [i for i, c in enumerate(TEXT) if not c.isspace()])
def test_every_changed_or_dropped_character_is_caught(at):
    other = str((int(TEXT[at]) + 1) % 10) if TEXT[at].isdigit() else "x"
    for new in (other, ""):
        assert any(figures.check(TEXT[:at] + new + TEXT[at + 1 :], WANTED, REVIEWED))


def test_words_put_around_a_statement_are_caught():
    for changed in (TEXT.replace("levy raises", "levy hardly raises"), TEXT.replace("per worker.", "per worker in some states."), TEXT + "And 12 more."):
        missing, changes = figures.check(changed, WANTED, REVIEWED)
        assert not missing and changes


def test_a_repeated_or_moved_statement_is_caught():
    assert figures.check(TEXT + "It raises $75.8 billion.", WANTED, REVIEWED)[0] == [WANTED[0]]
    swapped = TEXT.replace(WANTED[0], "@").replace(WANTED[1], WANTED[0]).replace("@", WANTED[1]).replace("The\nmost is $1,165 per worker", "The\nraises $75.8 billion")
    assert figures.check(swapped, WANTED, REVIEWED)[1]


@pytest.mark.parametrize("text", ["fail by $3,000", "fail by $300,000", "fail by $300.50", "fail by $3001"])
def test_a_figure_isnt_found_inside_a_longer_number(text):
    assert figures.check(text, ["fail by $300"], "[fail by $# …]")[0] == ["fail by $300"]


@pytest.mark.parametrize("tail", [".", ", then", " a"])
def test_a_figure_may_end_a_clause(tail):
    assert figures.check("fail by $300" + tail, ["fail by $300"], "[fail by $# …]" + tail) == ([], [])
