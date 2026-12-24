"""The piece B summarizer on made-up pass files: shares, coverage and the rule."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from wish_ltss import population as pop

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("summarize_population", ROOT / "scripts" / "summarize_population.py")
summ = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summ)

PATHWAYS = np.array(["SPECIAL_INCOME", "INSTITUTIONAL_MEDICALLY_NEEDY"])


def make_xml(tests=None, skipped=0, timestamp="2026-12-03T00:00:00Z", elapsed="0.500") -> str:
    tests = list(tests if tests is not None else summ.REQUIRED_PROPERTY_TESTS)
    cases = "".join(
        f'<testcase classname="tests.test_population" name="{name}" time="0.01">'
        + ("<skipped/>" if i < skipped else "")
        + "</testcase>"
        for i, name in enumerate(tests)
    )
    time_attr = f' time="{elapsed}"' if elapsed is not None else ""
    return (
        f'<testsuites><testsuite tests="{len(tests)}" failures="0" errors="0" '
        f'skipped="{skipped}"{time_attr} timestamp="{timestamp}">{cases}</testsuite></testsuites>'
    )


EXPLAINED = {
    "largest_gap_from_floored_sources": 0.005,
    "largest_share_among_those_without_a_loss": 1.5e-7,
    "largest_share_of_ssi_gross_from_its_sources": 1.5e-7,
    "records_off_from_floored_sources_by_more_than_rounding": 0,
    "records_with_gross_off_by_more_than_rounding": 0,
    "records_with_a_missing_amount": 0,
}


def made_up(
    tmp_path: Path,
    seed: int = 0,
    unmodeled: bool = False,
    pooled_shift: float = 0.0,
    gap_errors: int = 0,
    wa_shift_6000: float = 0.0,
):
    rng = np.random.default_rng(seed)
    # Build exact rule target counts per state and 93 self-care pooled.
    per_state = dict(summ.EXPECTED_STATE_COUNTS)
    ids, hh, mu, ages, states, assets, self_care = [], [], [], [], [], [], []
    pid = 1
    hid = 0
    uid = 0
    for st, count in per_state.items():
        created = 0
        while created < count:
            # Make households of 1 or 2 units, each unit 1 or 2 people aged 65+.
            n_units = 2 if (count - created >= 2) else 1
            for _ in range(n_units):
                if created >= count:
                    break
                size = 2 if (count - created >= 2 and rng.random() < 0.4) else 1
                for _ in range(size):
                    ids.append(pid)
                    pid += 3
                    hh.append(hid)
                    mu.append(uid)
                    ages.append(float(rng.integers(65, 92)))
                    states.append(st)
                    assets.append(float(rng.choice([0.0, 1_000.0, 50_000.0])))
                    self_care.append(False)
                    created += 1
                uid += 1
            hid += 1
    # Mark exactly 93 targets as self_care.
    sc_idx = rng.choice(len(ids), size=93, replace=False)
    for i in sc_idx:
        self_care[i] = True
    # Add one non-target CA household.
    ids.append(pid)
    hh.append(hid)
    mu.append(uid)
    ages.append(70.0)
    states.append("CA")
    assets.append(1_000.0)
    self_care.append(False)

    s = pop.Structure(
        person_id=np.array(ids, dtype=np.int64),
        household=np.array(hh, dtype=np.int64),
        marital_unit=np.array(mu, dtype=np.int64),
        age=np.array(ages, dtype=float),
        state=np.array(states),
        assets=np.array(assets, dtype=float),
    )
    s.check()
    n = s.person_id.size
    weight = rng.uniform(50, 500, n)
    unearned = np.where(rng.random(n) < 0.05, 0.0, 24_000.0)
    common = {
        "person_id": s.person_id,
        "age": s.age,
        "state": s.state,
        "assets": s.assets,
        "weight": weight,
        "self_care": np.array(self_care, dtype=bool),
        "model:ssi_unearned_income": unearned,
    }
    truth = {}
    for number in (1, 2):
        saved = dict(common)
        runs = [("alone", own, wa) for own in pop.OWNERSHIP for wa in pop.WA_VARIANTS]
        if number == 1:
            runs += [("same_facility", own, "headline") for own in pop.OWNERSHIP]
        for mode, own, wa in runs:
            applicant = pop.applicants(s, mode, number if mode == "alone" else 1)
            index = np.flatnonzero(applicant)
            k = index.size
            p_both = 0.5 + (pooled_shift if own == "pooled" else 0.0)
            if wa == "cost_6000":
                p_both = max(0.05, min(0.95, p_both + wa_shift_6000))
            name = f"{mode}:{own}:{wa}"
            both = rng.random(k) < p_both
            saved[f"{name}:index"] = index
            saved[f"{name}:{summ.PATHWAY}"] = np.where(
                unmodeled & (np.arange(k) % 10 == 0), "UNMODELED", PATHWAYS[rng.integers(0, 2, k)]
            )
            saved[f"{name}:{summ.INCOME}"] = both | (rng.random(k) < 0.3)
            saved[f"{name}:{summ.RESOURCE}"] = both | (rng.random(k) < 0.3)
            saved[f"{name}:{summ.BOTH}"] = both
            inc_el = saved[f"{name}:{summ.INCOME}"]
            res_el = saved[f"{name}:{summ.RESOURCE}"]
            inc_gap = np.where(inc_el, rng.uniform(10.0, 500.0, k), -rng.uniform(10.0, 500.0, k))
            res_gap = np.where(res_el, rng.uniform(100.0, 5_000.0, k), -rng.uniform(100.0, 5_000.0, k))
            if gap_errors and name == "alone:carrier:headline" and number == 1:
                # Flip sign on gap_errors modeled rows so recomputation matches manifest.
                modeled_rows = np.flatnonzero(saved[f"{name}:{summ.PATHWAY}"] != "UNMODELED")[:gap_errors]
                inc_gap[modeled_rows] = np.where(inc_el[modeled_rows], -50.0, 50.0)
            saved[f"{name}:income_gap"] = inc_gap
            saved[f"{name}:resource_gap"] = res_gap
            if mode == "same_facility":
                saved[f"{name}:medicaid_ltss_assistance_unit_size"] = np.where(
                    (s.state[index] == "TX") & (rng.random(k) < 0.5), 1, 2
                )
            truth.setdefault(name, {}).setdefault("index", []).append(index)
            truth[name].setdefault("both", []).append(both)
        npz_path = tmp_path / f"pass{number}.npz"
        np.savez_compressed(npz_path, **saved)
        npz_sha = hashlib.sha256(npz_path.read_bytes()).hexdigest()
        gap_map = {}
        for mode, own, wa in runs:
            rname = f"{mode}:{own}:{wa}"
            gap_map[rname] = pop.gap_disagreements(
                saved[f"{rname}:{summ.PATHWAY}"],
                saved[f"{rname}:income_gap"],
                saved[f"{rname}:{summ.INCOME}"],
                saved[f"{rname}:resource_gap"],
                saved[f"{rname}:{summ.RESOURCE}"],
            )
        (tmp_path / f"pass{number}.json").write_text(
            json.dumps(
                {
                    "npz_sha256": npz_sha,
                    "finished_utc": f"2026-12-03T00:00:0{number}Z",
                    "gap_disagreements": gap_map,
                    "input_checks": {
                        "counts_match_rule": True,
                        "income_check_passes": True,
                        "income_default_weighted_median_monthly": 2000.0,
                        "income_default_weighted_share_zero": 0.05,
                        "target_records_by_state": per_state,
                        "self_care_records_pooled": 93,
                        "screen_default_against_ssi_gross": EXPLAINED,
                    },
                }
            )
        )
    write_hand(tmp_path, all_match=True)
    (tmp_path / "property_tests.xml").write_text(make_xml())
    return s, weight, truth


def write_hand(tmp_path, all_match, mismatches=None, checks=60, cells=None):
    checked = {
        str(n): {
            "npz_sha256": hashlib.sha256((tmp_path / f"pass{n}.npz").read_bytes()).hexdigest(),
            "finished_utc": json.loads((tmp_path / f"pass{n}.json").read_text())["finished_utc"],
        }
        for n in (1, 2)
    }
    default_cells = {
        f"{st}:{own}": {"checks": 10, "all_match": 10 if all_match else 9}
        for st in summ.STATES
        for own in summ.OWNERSHIP
    }
    default_mismatches = {f: 0 for f in summ.REQUIRED_HAND_FIELDS}
    if mismatches:
        default_mismatches.update(mismatches)
    (tmp_path / "hand_checks.json").write_text(
        json.dumps(
            {
                "all_match": all_match,
                "cases": 30,
                "checks": checks,
                "unit_size_mismatches": 0,
                "max_countable_income_abs_gap": 0.0,
                "max_resource_abs_gap": 0.0,
                "max_snapshot_abs_gap": 0.0,
                "independent_age_matches_h5": True,
                "finished_utc": "2026-12-03T00:00:05Z",
                "mismatches_by_field": default_mismatches,
                "by_state_and_ownership": cells if cells is not None else default_cells,
                "passes_checked": checked,
            }
        )
    )


def run_main(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["summarize_population.py", "--dir", str(tmp_path)])
    code = summ.main()
    summary = json.loads((tmp_path / "summary.json").read_text())
    validation = json.loads((tmp_path / "validation.json").read_text())
    needed = [c["passes"] for name, c in validation["checks"].items() if name[0] in "01234"]
    assert len(needed) == 5
    assert validation["checks_0_to_4_pass"] == all(needed)
    assert code == (0 if all(needed) and validation["results_may_be_published"] else 1)
    return summary, validation


def test_shares_match_a_direct_weighted_mean(tmp_path, monkeypatch):
    s, weight, truth = made_up(tmp_path)
    summary, validation = run_main(tmp_path, monkeypatch)
    for own in pop.OWNERSHIP:
        t = truth[f"alone:{own}:headline"]
        index, both = np.concatenate(t["index"]), np.concatenate(t["both"])
        for state in pop.STATES:
            mask = s.state[index] == state
            expected = np.sum(weight[index][mask] * both[mask]) / np.sum(weight[index][mask])
            got = summary["headline"][own]["by_state"][state]["both"]
            assert got["share"] == pytest.approx(expected)
            assert got["records"] == int(mask.sum())
    assert validation["validated"]
    assert (tmp_path / "TABLES.md").read_text().startswith("# Piece B")


def test_unmodeled_over_one_percent_or_unexplained_fails_check_3(tmp_path, monkeypatch):
    made_up(tmp_path, unmodeled=True)
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["3_unmodeled_under_1pct"]["passes"]
    assert not validation["validated"]
    assert not validation["population_figures_may_be_cited"]
    assert validation["checks"]["4_income_default_plausible"]["screen_default_difference_explained"]
    assert not validation["results_may_be_published"]


def test_the_income_difference_is_explained_only_by_losses_and_rounding(tmp_path, monkeypatch):
    fine = EXPLAINED

    def explained(first, second):
        made_up(tmp_path, seed=3)  # seed 0's ownership gap is over 5 points, which alone blocks citation
        for number, report in ((1, first), (2, second)):
            path = tmp_path / f"pass{number}.json"
            meta = json.loads(path.read_text())
            meta["input_checks"]["screen_default_against_ssi_gross"] = report
            path.write_text(json.dumps(meta))
        _, validation = run_main(tmp_path, monkeypatch)
        answer = validation["checks"]["4_income_default_plausible"]["screen_default_difference_explained"]
        assert f"SSI's gross income: {'yes' if answer else 'no'}." in (tmp_path / "TABLES.md").read_text()
        assert validation["validated"]  # not one of the rule's checks
        assert validation["close_enough"]["ownership"]["passes"]
        assert validation["results_may_be_published"] == validation["population_figures_may_be_cited"] == answer
        return answer

    assert explained(fine, fine)
    assert not explained(fine, None)
    assert not explained({**fine, "largest_share_among_those_without_a_loss": 1e-6}, fine)
    assert not explained(fine, {**fine, "records_off_from_floored_sources_by_more_than_rounding": 1})
    assert not explained(fine, {**fine, "records_with_gross_off_by_more_than_rounding": 1})
    assert not explained(fine, {**fine, "largest_share_among_those_without_a_loss": float("nan")})
    assert not explained(fine, {**fine, "records_with_a_missing_amount": 1})
    assert not explained(fine, {k: v for k, v in fine.items() if k != "records_with_gross_off_by_more_than_rounding"})


def test_a_large_ownership_gap_blocks_citation_but_not_validation(tmp_path, monkeypatch):
    made_up(tmp_path, pooled_shift=0.3)
    _, validation = run_main(tmp_path, monkeypatch)
    assert validation["validated"]
    assert not validation["close_enough"]["ownership"]["passes"]
    assert not validation["population_figures_may_be_cited"]


def test_a_failed_hand_check_fails_validation(tmp_path, monkeypatch):
    made_up(tmp_path)
    write_hand(tmp_path, all_match=False, mismatches={summ.BOTH: 1})
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["validated"]


def test_incomplete_hand_checks_or_empty_state_counts_fail_validation(tmp_path, monkeypatch):
    made_up(tmp_path)
    write_hand(tmp_path, all_match=True, checks=20, cells={"TX:carrier": {"checks": 10, "all_match": 10}})
    meta = json.loads((tmp_path / "pass1.json").read_text())
    meta["input_checks"]["target_records_by_state"] = {}
    (tmp_path / "pass1.json").write_text(json.dumps(meta))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["0_target_counts_match_rule"]["passes"]
    assert not validation["checks"]["1_hand_checks_match"]["passes"]
    assert not validation["validated"]


def test_skipped_or_missing_property_tests_fail_check_2(tmp_path, monkeypatch):
    made_up(tmp_path)
    (tmp_path / "property_tests.xml").write_text(make_xml(skipped=1))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["2_property_tests_pass"]["passes"]
    assert not validation["validated"]

    (tmp_path / "property_tests.xml").write_text(make_xml(tests=["only_one_test"]))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["2_property_tests_pass"]["passes"]
    assert not validation["validated"]


def test_post_deadline_timestamp_fails_check_5(tmp_path, monkeypatch):
    made_up(tmp_path)
    (tmp_path / "property_tests.xml").write_text(make_xml(timestamp="2026-12-17T00:00:00Z"))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["5_done_by_16_december"]["passes"]
    assert not validation["validated"]
    assert validation["checks_0_to_4_pass"]


def test_washington_span_over_five_points_flags_conditional(tmp_path, monkeypatch):
    made_up(tmp_path, wa_shift_6000=-0.25)
    _, validation = run_main(tmp_path, monkeypatch)
    wa = validation["washington_cost_of_care"]["carrier:both"]
    assert wa["span_across_cost_range"] > 0.05
    assert wa["conditional_on_cost_of_care"]


def test_weighted_quantiles_on_equal_weights():
    values = np.arange(1, 101, dtype=float)
    assert summ.weighted_quantiles(values, np.ones(100)) == [25.0, 50.0, 75.0]


def test_hand_checks_of_other_passes_are_refused(tmp_path, monkeypatch):
    made_up(tmp_path)
    meta = json.loads((tmp_path / "pass2.json").read_text())
    meta["finished_utc"] = "2026-12-04T00:00:00Z"  # pass 2 reran after the hand checks
    (tmp_path / "pass2.json").write_text(json.dumps(meta))
    monkeypatch.setattr(sys, "argv", ["summarize_population.py", "--dir", str(tmp_path)])
    with pytest.raises(RuntimeError, match="different pass 2"):
        summ.main()
    assert not (tmp_path / "validation.json").exists()


def test_gaps_that_contradict_the_screen_are_withheld_everywhere(tmp_path, monkeypatch):
    made_up(tmp_path, gap_errors=3)
    summary, validation = run_main(tmp_path, monkeypatch)
    assert not validation["gap_figures"]["reported"]
    assert "Withheld" in (tmp_path / "TABLES.md").read_text()
    for state in summ.STATES:
        assert summary["headline"]["carrier"]["gap_quartiles"][state]["income_gap"] == [None, None, None]
        assert summary["headline"]["carrier"]["gap_quartiles"][state]["resource_gap"] == [None, None, None]


def test_typed_evidence_gate_rejects_missing_or_malformed_fields(tmp_path, monkeypatch):
    made_up(tmp_path)
    # 1. Missing unit_size_mismatches fails check 1.
    hand = json.loads((tmp_path / "hand_checks.json").read_text())
    del hand["unit_size_mismatches"]
    (tmp_path / "hand_checks.json").write_text(json.dumps(hand))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["1_hand_checks_match"]["passes"]
    assert not validation["validated"]

    # 2. String "false" for independent_age_matches_h5 fails check 1.
    write_hand(tmp_path, all_match=True)
    hand = json.loads((tmp_path / "hand_checks.json").read_text())
    hand["independent_age_matches_h5"] = "false"
    (tmp_path / "hand_checks.json").write_text(json.dumps(hand))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["1_hand_checks_match"]["passes"]

    # 3. Negative max gap fails check 1.
    write_hand(tmp_path, all_match=True)
    hand = json.loads((tmp_path / "hand_checks.json").read_text())
    hand["max_snapshot_abs_gap"] = -0.5
    (tmp_path / "hand_checks.json").write_text(json.dumps(hand))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["1_hand_checks_match"]["passes"]

    # 4. Timezone offset crossing into Dec 17 UTC fails check 5.
    write_hand(tmp_path, all_match=True)
    hand = json.loads((tmp_path / "hand_checks.json").read_text())
    hand["finished_utc"] = "2026-12-16T23:30:00-05:00"
    (tmp_path / "hand_checks.json").write_text(json.dumps(hand))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["5_done_by_16_december"]["passes"]

    # 5. Missing XML timestamp, naive XML timestamp, malformed +00:60 offset,
    # canceling negative suite failures, or missing XML duration is rejected.
    write_hand(tmp_path, all_match=True)
    canceling_xml = (
        '<testsuites>'
        '<testsuite tests="1" failures="1" errors="0" skipped="0" time="0.1" timestamp="2026-12-03T00:00:00Z">'
        '<testcase name="test_carrier_keeps_each_persons_own_assets"/></testsuite>'
        '<testsuite tests="8" failures="-1" errors="0" skipped="0" time="0.1" timestamp="2026-12-03T00:00:00Z">'
        + "".join(f'<testcase name="{n}"/>' for n in summ.REQUIRED_PROPERTY_TESTS[1:])
        + '</testsuite></testsuites>'
    )
    underscore_xml = (
        '<testsuite tests="9" failures="0_0" errors="0" skipped="0" time="0.1" timestamp="2026-12-03T00:00:00Z">'
        + "".join(f'<testcase name="{n}"/>' for n in summ.REQUIRED_PROPERTY_TESTS)
        + '</testsuite>'
    )
    for bad_xml in (
        make_xml(timestamp=""),
        make_xml(timestamp="2026-12-03T12:00:00"),
        make_xml(timestamp="2026-12-03T12:00:00+00:60"),
        make_xml(elapsed=None),
        canceling_xml,
        underscore_xml,
    ):
        (tmp_path / "property_tests.xml").write_text(bad_xml)
        _, validation = run_main(tmp_path, monkeypatch)
        assert not validation["checks"]["2_property_tests_pass"]["passes"]

    # 5b. Positive unmodeled reason count when unmodeled == 0 fails Check 3.
    (tmp_path / "property_tests.xml").write_text(make_xml())
    meta1 = json.loads((tmp_path / "pass1.json").read_text())
    meta1["unmodeled_reasons"] = {"carrier:TX": {"count": 5, "reason": "spurious"}}
    (tmp_path / "pass1.json").write_text(json.dumps(meta1))
    _, validation = run_main(tmp_path, monkeypatch)
    assert not validation["checks"]["3_unmodeled_under_1pct"]["passes"]
    del meta1["unmodeled_reasons"]
    (tmp_path / "pass1.json").write_text(json.dumps(meta1))

    # 6. Stale pass manifest npz_sha256 raises immediately.
    (tmp_path / "property_tests.xml").write_text(make_xml())
    meta = json.loads((tmp_path / "pass1.json").read_text())
    meta["npz_sha256"] = "0" * 64
    (tmp_path / "pass1.json").write_text(json.dumps(meta))
    monkeypatch.setattr(sys, "argv", ["summarize_population.py", "--dir", str(tmp_path)])
    with pytest.raises(RuntimeError, match="npz_sha256"):
        summ.main()
