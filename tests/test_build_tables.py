"""The tables refuse results from another engine, data file or run."""

import copy
import importlib.util
import json
import shutil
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


def committed(*names, parse=True):
    if not (SCRIPT.parents[1] / "results" / "TABLES.md").exists():
        pytest.skip("results/ was deleted for a rerun")
    texts = [(SCRIPT.parents[1] / "results" / name).read_text() for name in names]
    return [json.loads(text) for text in texts] if parse else texts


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


def piece_b():
    report = {
        "largest_share_among_those_without_a_loss": 1.5e-7,
        "records_off_from_floored_sources_by_more_than_rounding": 0,
        "records_with_gross_off_by_more_than_rounding": 0,
        "records_with_a_missing_amount": 0,
    }
    stamp = {key: metas()["households"][key] for key in ("versions", "policyengine_us_commit")}
    stamp |= {"month": "2026-07", "dataset_sha256_checked": pins.DATASET_SHA256}
    passes = [{**stamp, "pass": n, "finished_utc": f"t{n}", "npz_sha256": f"h{n}", "input_checks": {"screen_default_against_ssi_gross": dict(report)}} for n in (1, 2)]
    hand = {"finished_utc": "t3", "all_match": True, "passes_checked": {str(n): {"finished_utc": f"t{n}", "npz_sha256": f"h{n}"} for n in (1, 2)}}
    checks = {f"{n}_check": {"passes": True} for n in (0, 1, 3)} | {"2_property_tests_pass": {"tests": 93, "passes": True}}
    checks["4_income_default_plausible"] = {"passes": False, "screen_default_against_ssi_gross_by_pass": {"1": dict(report), "2": dict(report)}}
    checks["5_done_by_16_december"] = {"passes": False, "all_timestamps": {"pass1": "t1", "pass2": "t2", "hand_checks": "t3"}}
    return passes, hand, {"tests": 93, "passes": True}, {"results_may_be_published": True, "checks": checks}


def set_income(found, **values):
    """The same income measures in pass 2 and in validation.json."""
    found[0][1]["input_checks"]["screen_default_against_ssi_gross"].update(values)
    found[3]["checks"]["4_income_default_plausible"]["screen_default_against_ssi_gross_by_pass"]["2"].update(values)


@pytest.mark.parametrize(
    ("change", "report"),
    [
        (lambda f: f[3].update(results_may_be_published=False), "validation.json says"),
        *((lambda f, n=n: f[3]["checks"][f"{n}_check"].update(passes=False), "needs checks 0 to 3") for n in (0, 1, 3)),
        (lambda f: [t.update(passes=False) for t in (f[2], f[3]["checks"]["2_property_tests_pass"])], "needs checks 0 to 3"),
        (lambda f: f[3]["checks"].pop("1_check"), "needs checks 0 to 3"),
        (lambda f: f[2].update(tests=92), "another run than property_tests.xml"),
        (lambda f: f[1].update(all_match=False), "a hand check"),
        (lambda f: set_income(f, records_with_a_missing_amount=1), "don't explain"),
        (lambda f: set_income(f, records_with_gross_off_by_more_than_rounding=1), "don't explain"),
        (lambda f: f[0][1]["input_checks"]["screen_default_against_ssi_gross"].update(records_with_a_missing_amount=1), "another run than pass2.json"),
        (lambda f: f[0][1].update(finished_utc="t9"), "validation.json covers another run than pass2.json"),
        (lambda f: f[0][1].update(npz_sha256="h9"), "hand_checks.json covers another run than pass2.json"),
        (lambda f: f[1].update(finished_utc="t9"), "another run than hand_checks.json"),
        (lambda f: f[0][1].update(month="2026-08"), "pass2.json is for 2026-08"),
        (lambda f: f[0][1].update({"pass": 1}), "pass2.json holds pass 1"),
        (lambda f: f[0][0].update(dataset_sha256_checked="other"), "on data file other"),
        (lambda f: f[0][0].update(policyengine_us_commit="other"), "population pass ran on"),
    ],
)
def test_piece_b_is_refused_unless_its_files_agree_and_its_rule_lets_it_be_published(change, report):
    build.check_population(*piece_b())
    found = piece_b()
    change(found)
    with pytest.raises(RuntimeError, match=report):
        build.check_population(*found)


def change_json(name, change):
    def edit(folder):
        data = json.loads((folder / name).read_text())
        change(data)
        (folder / name).write_text(json.dumps(data))

    return edit


@pytest.mark.parametrize(
    ("edit", "report"),
    [
        (lambda folder: None, None),
        (change_json("households/meta.json", lambda m: m.update(year=2027)), "households has year"),
        (change_json("pins.json", lambda m: m.update(package_matches_commit=False)), "doesn't match its pinned commit"),
        (change_json("financing/arc_exempt_62/meta.json", lambda m: m.update(exempt_age=61)), "arc_exempt_62 ran as"),
        (change_json("direct_totals/check.json", lambda m: m.update(all_agree=False)), "isn't the comparison"),
        (change_json("population/validation.json", lambda m: m.update(results_may_be_published=False)), "validation.json says"),
        (change_json("population/validation.json", lambda m: m["checks"]["0_target_counts_match_rule"].update(passes=False)), "needs checks 0 to 3"),
        (change_json("population/pass2.json", lambda m: m.update(month="2026-08")), "pass2.json is for 2026-08"),
        (lambda f: (f / "population/property_tests.xml").write_text("<testsuites/>"), "another run than property_tests.xml"),
        (change_json("households/meta.json", lambda m: m["levies"]["arc_exempt_62"]["rates"].update(employee=0.01)), "households charged"),
        (change_json("moop_offsets/meta.json", lambda m: m.update(levies={})), "moop_offsets charged"),
        (change_json("households/meta.json", lambda m: m.update(month="2026-08")), "the household screen ran for 2026-08"),
        (lambda f: shutil.copy(f / "financing/arc_exempt_61/by_decile.csv", f / "financing/arc_exempt_62"), "arc_exempt_62's by_decile.csv"),
        (lambda f: (f / "financing/hr4289/meta.json").unlink(), "H.R. 4289's results are missing"),
    ],
)
def test_the_command_makes_each_check(tmp_path, monkeypatch, edit, report):
    """TABLES.md is written only if every check passes, so a check that main() stopped making would show here."""
    committed("TABLES.md", parse=False)
    folder = tmp_path / "results"
    shutil.copytree(SCRIPT.parents[1] / "results", folder, ignore=shutil.ignore_patterns("*.npz"))
    before = (folder / "TABLES.md").read_text()
    (folder / "TABLES.md").unlink()
    edit(folder)
    monkeypatch.setattr(build, "RESULTS", folder)
    if report is None:
        assert build.main() == 0
        assert (folder / "TABLES.md").read_text() == before
        return
    with pytest.raises(RuntimeError, match=report):
        build.main()
    assert not (folder / "TABLES.md").exists()
