"""The tables refuse results from another engine, data file or run."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

from wish_ltss import pins

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_tables.py"
spec = importlib.util.spec_from_file_location("build_tables", SCRIPT)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def metas():
    stamp = {
        "versions": {
            "policyengine-us": pins.POLICYENGINE_US_VERSION,
            "policyengine-core": pins.POLICYENGINE_CORE_VERSION,
        },
        "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
        "year": pins.YEAR,
    }
    found = {name: copy.deepcopy(stamp) for name in (*build.SCENARIOS, "households", "moop_offsets")}
    for name in build.SCENARIOS:
        found[name]["dataset_sha256_checked"] = pins.DATASET_SHA256
        found[name]["slices"] = {"count": 10, "striped": False}
    return found


def test_results_on_the_pins_are_accepted():
    build.check_sources(metas())


@pytest.mark.parametrize("name", [*build.SCENARIOS, "households", "moop_offsets"])
@pytest.mark.parametrize("key", ["versions", "policyengine_us_commit", "year"])
def test_one_result_from_elsewhere_is_refused(name, key):
    found = metas()
    found[name][key] = {"policyengine-us": "2.154.3"} if key == "versions" else "other"
    with pytest.raises(RuntimeError, match=f"{name} has {key}"):
        build.check_sources(found)


@pytest.mark.parametrize("name", build.SCENARIOS)
def test_a_scenario_must_name_the_pinned_data(name):
    found = metas()
    del found[name]["dataset_sha256_checked"]
    with pytest.raises(RuntimeError, match=f"{name} has dataset"):
        build.check_sources(found)


@pytest.mark.parametrize("slices", [None, {}, {"count": 13, "striped": True}])
def test_a_run_made_only_to_check_the_slices_stays_out_of_the_tables(slices):
    found = metas()
    found["arc_exempt_61"]["slices"] = slices or {}
    with pytest.raises(RuntimeError, match="isn't an ordinary scenario run"):
        build.check_sources(found)


def test_the_installed_engine_must_match_the_pinned_commit():
    report = {
        "versions": metas()["hr4289"]["versions"],
        "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
        "package_matches_commit": True,
    }
    build.check_package(report)
    for change in ({"versions": {}}, {"policyengine_us_commit": "other"}):
        with pytest.raises(RuntimeError, match="other versions"):
            build.check_package({**report, **change})
    with pytest.raises(RuntimeError, match="doesn't match"):
        build.check_package({**report, "package_matches_commit": False})


def committed(*names):
    if not (SCRIPT.parents[1] / "results" / "TABLES.md").exists():
        pytest.skip("results/ was deleted for a rerun")
    return [json.loads((SCRIPT.parents[1] / "results" / name).read_text()) for name in names]


def test_the_second_route_is_compared_again():
    files = committed("financing/hr4289/meta.json", *(f"direct_totals/{f}.json" for f in ("baseline", "reform", "check")))
    build.check_second_route(*files)
    meta, baseline, reform, check = files
    for name in ("surcharge_total", "reform_income_tax"):
        moved = copy.deepcopy(meta)
        moved["national"][name] += 1e9
        with pytest.raises(RuntimeError, match="disagrees"):
            build.check_second_route(moved, baseline, reform, check)
    for other in ({**check, "finished_utc": {}}, {**check, "all_agree": False}):
        with pytest.raises(RuntimeError, match="isn't the comparison"):
            build.check_second_route(meta, baseline, reform, other)


@pytest.mark.parametrize(("key", "value"), [("exempt_age", 61), ("scenario", "hr4289"), ("rates", {"employee": 0.0085})])
def test_a_scenario_must_run_as_labeled(key, value):
    found = dict(zip(build.SCENARIOS, committed(*(f"financing/{name}/meta.json" for name in build.SCENARIOS)), strict=True))
    build.check_scenarios(found)
    found["arc_exempt_62"][key] = value
    with pytest.raises(RuntimeError, match="arc_exempt_62 ran as"):
        build.check_scenarios(found)


def test_piece_b_is_refused_unless_its_rule_lets_it_be_published():
    report = {
        "largest_gap_from_floored_sources": 0.005,
        "largest_share_among_those_without_a_loss": 1.5e-7,
        "largest_share_of_ssi_gross_from_its_sources": 1.5e-7,
        "records_with_a_missing_amount": 0,
    }
    stamp = {key: metas()["households"][key] for key in ("versions", "policyengine_us_commit")}
    good = {**stamp, "input_checks": {"screen_default_against_ssi_gross": report}}
    build.check_population([good, good], {"results_may_be_published": True})
    with pytest.raises(RuntimeError, match="validation.json says"):
        build.check_population([good, good], {"results_may_be_published": False})
    for bad in ({"input_checks": {}}, {"input_checks": {"screen_default_against_ssi_gross": {**report, "records_with_a_missing_amount": 1}}}):
        with pytest.raises(RuntimeError, match="don't explain"):
            build.check_population([good, {**good, **bad}], {"results_may_be_published": True})
    with pytest.raises(RuntimeError, match="population pass ran on"):
        build.check_population([{**good, "policyengine_us_commit": "other"}, good], {"results_may_be_published": True})
