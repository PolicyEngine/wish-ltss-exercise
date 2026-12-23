"""A gap we work out must point the same way as the screen's own test."""

import pytest

from wish_ltss.households import check_gaps

ROW = {
    "case": "c",
    "state": "TX",
    "income_gap": 5.0,
    "income_eligible": True,
    "resource_gap": -5.0,
    "resource_eligible": False,
    "equity_gap": None,
    "equity_eligible": True,
}


def test_gaps_that_match_pass():
    check_gaps(ROW)
    check_gaps({**ROW, "equity_gap": 10.0})
    check_gaps({**ROW, "equity_gap": -10.0, "equity_eligible": False})
    check_gaps({**ROW, "income_gap": 0.0})


@pytest.mark.parametrize(
    "change",
    [
        {"income_gap": -5.0},
        {"income_eligible": False},
        {"resource_gap": 5.0},
        {"resource_eligible": True},
        {"equity_gap": -10.0},
        {"equity_gap": 10.0, "equity_eligible": False},
        {"equity_eligible": False},
    ],
)
def test_gaps_that_contradict_the_screen_are_refused(change):
    with pytest.raises(RuntimeError, match="c TX"):
        check_gaps({**ROW, **change})
