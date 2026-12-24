"""The saved current-law arrays: they round-trip, and tampering is caught."""

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_financing.py"
spec = importlib.util.spec_from_file_location("run_financing", SCRIPT)
run_financing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_financing)

VERSIONS = {"policyengine-us": "x", "policyengine-core": "y"}


def write_baseline(directory: Path, arrays: dict) -> dict:
    path = directory / run_financing.BASELINE_ARRAYS
    np.savez_compressed(path, **arrays)
    meta = {
        "versions": VERSIONS,
        "dataset_sha256_checked": run_financing.pins.DATASET_SHA256,
        "year": run_financing.YEAR,
        "arrays_file": run_financing.BASELINE_ARRAYS,
        "arrays_sha256": run_financing.sha256(path),
        "national": {},
    }
    (directory / run_financing.BASELINE_META).write_text(json.dumps(meta))
    return meta


def sample_arrays():
    return {
        "person_id": np.array([10, 11, 12]),
        "age": np.array([30.0, 61.0, 62.0], dtype=np.float32),
        "state": np.array(["TX", "DE", "WA"]),
        "decile": np.array([1, -1, 10]),
        run_financing.LEAF_PREFIX + "market:employment_income": np.array([1.5, 2.5]),
        run_financing.LEAF_PREFIX + "tax:income_tax": np.array([0.25, -3.0], dtype=np.float32),
    }


def test_round_trip_keeps_values_dtypes_and_leaf_keys(tmp_path):
    arrays = sample_arrays()
    write_baseline(tmp_path, arrays)
    saved, leaves, _ = run_financing.load_baseline(tmp_path, VERSIONS)
    assert set(leaves) == {"market:employment_income", "tax:income_tax"}
    assert set(saved) == {"person_id", "age", "state", "decile"}
    for key, value in saved.items():
        assert value.dtype == arrays[key].dtype
        np.testing.assert_array_equal(value, arrays[key])
    for key, value in leaves.items():
        original = arrays[run_financing.LEAF_PREFIX + key]
        assert value.dtype == original.dtype
        np.testing.assert_array_equal(value, original)


def test_changed_arrays_file_is_refused(tmp_path):
    write_baseline(tmp_path, sample_arrays())
    other = sample_arrays()
    other["age"] = other["age"] + 1
    np.savez_compressed(tmp_path / run_financing.BASELINE_ARRAYS, **other)
    with pytest.raises(RuntimeError, match="hash"):
        run_financing.load_baseline(tmp_path, VERSIONS)


def test_other_versions_are_refused(tmp_path):
    write_baseline(tmp_path, sample_arrays())
    with pytest.raises(RuntimeError, match="baseline ran on"):
        run_financing.load_baseline(tmp_path, {**VERSIONS, "policyengine-us": "z"})


def test_same_accepts_float32_noise_and_refuses_real_gaps():
    checks = {}
    saved = np.array([250_000.0, 0.0], dtype=np.float32)
    run_financing.same("w", saved.astype(np.float64) + [0.01, 0.0], saved, checks)
    assert checks["w"] <= 0.02
    with pytest.raises(RuntimeError, match="differs"):
        run_financing.same("w", saved.astype(np.float64) + [1.0, 0.0], saved, checks)
    with pytest.raises(RuntimeError, match="shape"):
        run_financing.same("w", saved[:1], saved, checks)
    with pytest.raises(RuntimeError, match="differs"):
        run_financing.same("s", np.array(["TX"]), np.array(["DE"]), checks)


def test_untouched_households_pass_on_noise_and_fail_on_a_real_change():
    base = {"market:employment_income": np.array([50_000.0, 0.0, 10.0]),
            "tax:income_tax": np.array([4_000.0, 0.0, 0.0])}
    noisy = {k: v + np.array([0.004, 0.0, 0.0]) for k, v in base.items()}
    untouched = np.array([True, True, False])
    weights = np.array([2.0, 3.0, 5.0])
    result = run_financing.untouched_households(noisy, base, untouched, weights)
    assert result["leaves_failing"] == []
    assert result["households"] == 2 and result["weighted_households"] == 5.0
    assert result["max_abs_leaf_gap"] <= 0.005
    moved = {**base, "tax:income_tax": np.array([4_000.0, 5.0, 900.0])}
    result = run_financing.untouched_households(moved, base, untouched, weights)
    assert result["leaves_failing"] == ["tax:income_tax"]
    # A change in a household the levy touches isn't counted.
    touched_only = {**base, "tax:income_tax": np.array([4_000.0, 0.0, 900.0])}
    assert run_financing.untouched_households(touched_only, base, untouched, weights)["leaves_failing"] == []
    # A $0.30 gap on a $50,000 leaf exceeds float32 spacing and must fail.
    sub_ppm = {**base, "market:employment_income": np.array([50_000.30, 0.0, 10.0])}
    assert run_financing.untouched_households(sub_ppm, base, untouched, weights)["leaves_failing"] == [
        "market:employment_income"
    ]


def national(**changes):
    """An employer levy of $30 billion that comes wholly out of wages."""
    return {
        "pass_through_variable": -30e9,
        "change_employment_income": -30e9,
        "change_employer_social_security_tax": -1e9,
        "change_employer_medicare_tax": 31e9,
        "change_employer_federal_unemployment_tax": 0.0,
    } | changes


@pytest.mark.parametrize(
    "totals",
    [national(), national(change_employer_medicare_tax=-1e9, reform_wish_employer_levy=32e9)],
    ids=["levy inside the Medicare tax", "levy kept apart"],
)
def test_fixed_employer_cost_passes(totals):
    totals["employer_cost_gap"] = run_financing.employer_cost_gap(totals)
    assert totals["employer_cost_gap"] == 0
    run_financing.check_employer_cost(totals)


@pytest.mark.parametrize(
    "part",
    [
        "change_employment_income",
        "change_employer_social_security_tax",
        "change_employer_medicare_tax",
        "change_employer_federal_unemployment_tax",
        "reform_wish_employer_levy",
    ],
)
@pytest.mark.parametrize("size", [2e6, -2e6])
def test_employer_cost_that_moves_is_refused(part, size):
    totals = national()
    totals[part] = totals.get(part, 0.0) + size
    totals["employer_cost_gap"] = run_financing.employer_cost_gap(totals)
    with pytest.raises(RuntimeError, match="employer cost moved"):
        run_financing.check_employer_cost(totals)


@pytest.mark.parametrize("wage_change", [0.0, 5.0, float("nan")])
def test_a_levy_that_doesnt_reach_wages_is_refused(wage_change):
    totals = national(pass_through_variable=wage_change)
    totals["employer_cost_gap"] = 0.0
    with pytest.raises(RuntimeError, match="didn't lower wages"):
        run_financing.check_employer_cost(totals)


def test_ages_that_move_are_refused():
    age = np.array([30.0, 61.0])
    run_financing.check_ages(age, age.copy())
    with pytest.raises(RuntimeError, match="ages differ"):
        run_financing.check_ages(age, np.array([30.0, 60.0]))


@pytest.mark.parametrize("script", ["run_financing", "run_population_screen"])
@pytest.mark.parametrize("platform, reported", [("darwin", 3_000_000_000), ("linux", 2_929_688)])
def test_peak_memory_reads_each_systems_unit(script, platform, reported, monkeypatch):
    path = SCRIPT.with_name(f"{script}.py")
    spec = importlib.util.spec_from_file_location(f"{script}_peak", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module.sys, "platform", platform)
    usage = type("Usage", (), {"ru_maxrss": reported})()
    monkeypatch.setattr(module.resource, "getrusage", lambda who: usage)
    assert module.peak_gb() == 3.0
