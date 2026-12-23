"""The second route's comparison: agreement passes; a gap, a missing side or mixed versions doesn't."""

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "direct_totals.py"
spec = importlib.util.spec_from_file_location("direct_totals", SCRIPT)
direct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(direct)

SHARED = {
    "versions": {"policyengine-us": "x", "policyengine-core": "y"},
    "policyengine_us_commit": "c",
    "dataset_sha256_checked": "d",
    "year": 2026,
}


def files():
    base = {v: 1e9 * (i + 1) for i, v in enumerate(direct.VARIABLES)}
    new = {v: 1e9 * (i + 2) for i, v in enumerate(direct.VARIABLES)}
    national = {f"baseline_{v}": x for v, x in base.items()} | {f"reform_{v}": x for v, x in new.items()}
    national["pass_through_variable"] = -3e9
    national["surcharge_employee"] = 0.3 / 1.75 * new["employee_medicare_tax"]
    national["surcharge_employer"] = 0.3 / 1.75 * new["employer_medicare_tax"]
    national["surcharge_self_employment"] = 0.6 / 3.5 * new["self_employment_medicare_tax"]
    national["surcharge_total"] = sum(national[name] for name in direct.LEVY_SHARES)
    stamped = lambda when: {"finished_utc": when, **copy.deepcopy(SHARED)}  # noqa: E731
    return (
        {"scenario": "hr4289", "slices": {"count": 10, "striped": False}, "national": national, **stamped("t1")},
        {"side": "baseline", "slices": direct.SLICES, "totals": base, **stamped("t2")},
        {"side": "reform", "slices": direct.SLICES, "totals": {**new, direct.WAGE_CHANGE: -3e9}, **stamped("t3")},
    )


def test_equal_totals_agree_and_every_total_is_compared():
    result = direct.compare(*files())
    assert result["all_agree"]
    assert len(result["totals"]) == 2 * len(direct.VARIABLES) + 1 + 4
    assert result["finished_utc"] == {"run_financing": "t1", "direct_baseline": "t2", "direct_reform": "t3"}
    assert {key: result[key] for key in SHARED} == SHARED


@pytest.mark.parametrize("name", [*direct.LEVY_SHARES, "surcharge_total"])
def test_a_gap_in_the_levy_itself_fails(name):
    inputs = files()
    inputs[0]["national"][name] += 0.02e9
    assert not direct.compare(*inputs)["all_agree"]


def run_check(folder, monkeypatch, meta, base, new):
    (folder / "meta.json").write_text(json.dumps(meta))
    (folder / "baseline.json").write_text(json.dumps(base))
    if new is not None:
        (folder / "reform.json").write_text(json.dumps(new))
    monkeypatch.setattr(
        sys, "argv", ["direct_totals.py", "--check", str(folder / "meta.json"), "--out", str(folder)]
    )
    return direct.main()


def test_the_exit_code_follows_the_comparison(tmp_path, monkeypatch):
    meta, base, new = files()
    assert run_check(tmp_path, monkeypatch, meta, base, new) == 0
    assert json.loads((tmp_path / "check.json").read_text())["all_agree"]
    new["totals"]["income_tax"] += 0.02e9
    assert run_check(tmp_path, monkeypatch, meta, base, new) == 1
    assert not json.loads((tmp_path / "check.json").read_text())["all_agree"]


def test_a_missing_side_is_an_error(tmp_path, monkeypatch):
    meta, base, _ = files()
    with pytest.raises(FileNotFoundError):
        run_check(tmp_path, monkeypatch, meta, base, None)


@pytest.mark.parametrize("side", [1, 2])
@pytest.mark.parametrize("variable", direct.VARIABLES)
def test_a_gap_in_any_total_fails(side, variable):
    inputs = files()
    inputs[side]["totals"][variable] += 0.02e9
    assert not direct.compare(*inputs)["all_agree"]


def test_a_gap_in_the_wage_change_fails():
    inputs = files()
    inputs[2]["totals"][direct.WAGE_CHANGE] -= 0.02e9
    assert not direct.compare(*inputs)["all_agree"]


@pytest.mark.parametrize("key", list(SHARED))
@pytest.mark.parametrize("which", [0, 1, 2])
def test_files_from_different_runs_are_refused(key, which):
    inputs = files()
    inputs[which][key] = "other"
    with pytest.raises(RuntimeError, match=key):
        direct.compare(*inputs)


def test_the_same_split_on_both_routes_is_refused():
    meta, base, new = files()
    meta["slices"]["count"] = direct.SLICES
    with pytest.raises(RuntimeError, match="split"):
        direct.compare(meta, base, new)
    meta, base, new = files()
    new["slices"] = 10
    with pytest.raises(RuntimeError, match="split"):
        direct.compare(meta, base, new)


def test_swapped_sides_and_other_scenarios_are_refused():
    meta, base, new = files()
    with pytest.raises(RuntimeError, match="wrong files"):
        direct.compare(meta, new, base)
    with pytest.raises(RuntimeError, match="wrong files"):
        direct.compare({**meta, "scenario": "arc_all_workers"}, base, new)


def test_the_rates_are_current_law_plus_the_bills():
    from wish_ltss import scenarios

    levy = scenarios.HR4289
    assert direct.RATES == pytest.approx(
        {
            "gov.irs.payroll.medicare.rate.employee": scenarios.MEDICARE_EMPLOYEE + levy.employee,
            "gov.irs.payroll.medicare.rate.employer": scenarios.MEDICARE_EMPLOYER + levy.employer,
            "gov.irs.self_employment.rate.medicare": scenarios.MEDICARE_SELF_EMPLOYMENT + levy.self_employment,
        }
    )
