"""The tables refuse results from another engine, data file or run."""

import copy
import importlib.util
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


def test_the_second_route_must_cover_this_run_and_agree():
    meta = {"finished_utc": "t1"}
    check = {"finished_utc": {"run_financing": "t1"}, "all_agree": True}
    build.check_second_route(meta, check)
    with pytest.raises(RuntimeError, match="another hr4289 run"):
        build.check_second_route({"finished_utc": "t2"}, check)
    with pytest.raises(RuntimeError, match="disagrees"):
        build.check_second_route(meta, {**check, "all_agree": False})
