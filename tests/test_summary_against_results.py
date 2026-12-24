"""The real summary against the committed results: a wrong word, heading, sign, row, setting or claim is caught.

The full rerun deletes results/ before it runs the tests, so these run in the workflow's check job and locally.
"""

import copy
import csv
import functools
import json
import re
import shutil
from pathlib import Path

import check_summary_figures as figures
import pytest

ROOT = Path(figures.__file__).resolve().parents[1]
RESULTS = ROOT / "results"
pytestmark = pytest.mark.skipif(not (RESULTS / "TABLES.md").exists(), reason="results/ was deleted for a rerun")
SUMMARY = (ROOT / "docs" / "brookings-ltss-summary.md").read_text()
A, H = figures.A, figures.H
MID, HIGH, SNAP, HUD, BOTH, LEVY_ONLY = (getattr(figures, n) for n in ("MID", "HIGH", "SNAP", "HUD", "BOTH", "LEVY_ONLY"))
SIX, FULL = figures.SIX_QUARTERS, figures.FULL


def problems(folder=RESULTS, text=SUMMARY) -> str:
    """Everything the check would report, as one text."""
    return "\n".join(line for lines in figures.problems(folder, text, figures.REVIEWED_FILE.read_text()).values() for line in lines)


def test_the_summary_matches_the_results():
    assert problems() == ""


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
        ("resources under the Supplemental Poverty Measure would rise", "resources under the Supplemental Poverty Measure would fall"),
        ("only the Texas applicant with", "only the Delaware applicant with"),
        ("too many people had no unearned income", "too few people had no unearned income"),
        ("fixed, every result stays the same", "fixed, not every result stays the same"),
        ("and none of our applicants has", "and each of our applicants has"),
        ("payments in these tests, so", "payments in some of these tests, so"),
        ("would deduct less for medical care", "would deduct more for medical care"),
        ("returns to its earlier level. The", "rises by half the levy. The"),
        ("rules for new admissions to every family", "rules for new admissions to no family"),
        ("ARC exempts older people", "ARC exempts younger people"),
    ],
)
def test_changed_words_and_headings_are_caught(old, new):
    assert SUMMARY.count(old) == 1
    assert problems(text=SUMMARY.replace(old, new))


@pytest.mark.parametrize(
    ("pattern", "new"),
    [
        (r"(would fail by \$[\d,]+)\.", r"\1 billion."),
        (r"(\$[\d,]+) per worker in the top decile", r"\1 per household in the top decile"),
        (r"\n\| 2 \| ([\d,]+) \|", r"\n| 11 | \1 |"),
        (r"six-fortieths of it, \$[\d,]+ \|", "six-fortieths of it, $1 |"),
        (r"\n\n(We ran the screen|We gave five constructed)", r"\n\1"),
        (r"\n(\| Disability test)", r" \1"),
        (r"\n## (Who would pay)\n", r"\n##\n\1\n"),
        (r"\n(## Who would pay)\n\n", r"\n\1\n"),
        (r"\n(## Who would pay)\n", r"\n    \1\n"),
        (r"\A# ", "    # "),
        (r"(\n\|-+)\|-+(\|-+\|-+\|\n\| Benefit age)", r"\1\2"),
    ],
)
def test_changed_figures_units_and_layout_are_caught(pattern, new):
    changed, count = re.subn(pattern, new, SUMMARY)
    assert count == 1 and changed != SUMMARY
    assert problems(text=changed)


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (r"\| Household \| Texas \| Delaware \| Washington \|\n(?:\|.*\n)+", r"\| Household \| Texas \| Delaware \| Washington \| New Jersey \|\n(?:\|.*\n)+"),
        (r"The retiree on SNAP without a voucher receives [^.]*\.", r"The retiree on SNAP without a voucher would use [^.]*\."),
    ],
)
def test_statements_that_start_alike_cant_trade_places(first, second):
    one, two = re.search(first, SUMMARY)[0], re.search(second, SUMMARY)[0]
    assert problems(text=SUMMARY.replace(one, "@").replace(two, one).replace("@", two))


# Changes to the results for each claim that words make, one for each part of its test: each must have the claim
# reported as no longer true.
def put(table, keys, **values):
    """Set columns of the rows with these keys."""

    def change(r):
        rows = getattr(r, table)
        for key in keys:
            for name, value in values.items():
                assert rows[key][name] != value
                rows[key][name] = value

    return change


def everywhere(case, states=figures.MOOP_STATES):
    return [(case, st) for st in states]


def owe(k, **added):
    def change(r):
        for name, amount in added.items():
            r.nation[k][name] += amount

    return change


def group(name, k, key, **values):
    return lambda r: r.by[name, k][key].update(values)


def given(case_state, who, **values):
    def change(r):
        for name, value in values.items():
            r.inputs[case_state]["people"][who][name] = {"2026": value}

    return change


def house(value):
    def change(r):
        for st in figures.MOOP_STATES:
            r.inputs[f"{SNAP}:{st}"]["spm_units"]["spm_unit"]["receives_housing_assistance"]["2026"] = value

    return change


def together(**values):
    def change(r):
        for name, value in values.items():
            r.inputs[f"{figures.FACILITY}:TX"]["marital_units"]["couple"][name] = {"2026-07": value}

    return change


def pays(b, **values):
    return lambda r: [row.update(values) for key, row in r.benefit.items() if key[3] == b]


def several(*changes):
    return lambda r: [change(r) for change in changes]


who = "applicant"
couples = [(c, st, who) for c in figures.COUPLES for st in ("TX", "DE")]
couples_wa = [(c, "WA", who) for c in figures.COUPLES]
modest = ("single_modest", "TX", who)
home_900k = "single_home_900k"
FALSE_CLAIMS = {
    "We estimate that employers, workers and the self-employed would pay": [owe("arc_exempt_60", surcharge_total=-160e9)],
    "about four-fifths of each levy": [owe("arc_exempt_60", group_net_income=50e9), owe("arc_exempt_60", group_net_income=-50e9)],
    "households would owe less in existing taxes": [
        owe(H, group_existing_payroll_taxes=-3.5e9, group_state_local_income_tax=3.5e9),
        owe(H, group_state_local_income_tax=-3.5e9, group_existing_payroll_taxes=3.5e9),
        owe(H, group_federal_income_tax=-9e9),
        owe(H, group_premium_tax_credit=-0.5e9, group_benefits=0.5e9),
        owe(H, group_benefits=-0.5e9, group_premium_tax_credit=0.5e9),
        owe(H, group_benefits=2e9),
        owe("arc_exempt_60", group_benefits=-3e9, group_premium_tax_credit=2e9),
    ],
    "| Total levy |": [owe(A, group_existing_payroll_taxes=-9e9, group_state_local_income_tax=9e9), owe(H, group_wages=40e9), owe("arc_exempt_60", group_wages=80e9)],
    "We simulate 2026 without advancing": [lambda r: r.meta["arc_exempt_60"]["bases"].update(share_people_age_differs_2024_2026=0.1)],
    "Because we don't advance ages": [lambda r: r.meta[A]["bases"].update(share_people_age_differs_2024_2026=0.1)],
    "levy included, returns to its earlier level": [owe("arc_exempt_61", employer_cost_gap=5e9), owe("arc_exempt_61", employer_cost_gap=-5e9)],
    "so ARC's levy on workers 65 and older comes to nothing": [
        group("worker_age", A, "62-64", surcharge_total=1e9),
        group("worker_age", A, "65+", surcharge_total=1e9),
        group("worker_age", A, "65+", liable_worker=1e6),
        group("worker_age", A, "61", surcharge_total=0.0),
    ],
    "Rows from wages to benefits sum": [owe(H, group_health_costs=1e9), owe(H, group_wages=-1.5e9)],
    "Employers cut wages by less than their share": [owe(H, group_wages=40e9), owe("arc_exempt_61", group_wages=90e9)],
    "We count that saving": [owe(H, group_benefits=1e9)],
    "about a tenth of each levy": [owe(H, group_federal_income_tax=8e9), owe(H, group_federal_income_tax=-4e9)],
    "but keep them in the count": [group("decile", A, "3", liable_workers=1e12), group("decile", A, "3", workers=1e12)],
    "through younger workers in those households": [group("head_age", A, "65+", surcharge_total=0.0)],
    "in the same places": [group("state", A, "UT", net_burden_per_worker=1.0), group("state", A, "UT", net_burden_per_worker=1e6)],
    "among our constructed cases, a single": [
        given("single_modest:TX", who, medicaid_ltss_setting="UNKNOWN"),
        given("single_modest:TX", who, social_security_retirement=0.0),
        lambda r: r.inputs["single_250_300:DE"]["people"].update(spouse={}),
    ],
    "The run failed an income check": [
        lambda r, name=name, value=value: r.piece_b["checks"]["4_income_default_plausible"].update({name: value})
        for name, value in {"passes": True, "income_default_weighted_share_zero_raw": 0.1, "income_default_weighted_median_monthly_raw": 500.0}.items()
    ],
    "two and a half times that rate": [
        put("screen", [modest], countable_income="1590.0"),
        put("screen", [(c, "DE", who) for c in figures.SINGLES], income_threshold="special income limit $2,600"),
    ],
    "has a qualified income trust": [given("single_modest:TX", who, medicaid_ltss_unearned_income_deposited_to_qit=100.0)],
    "unless the row says otherwise": [
        put("screen", [(home_900k, "TX", who)], resources_tested="1400.0"),
        put("screen", [(home_900k, "TX", who)], resource_gap="400.0"),
        several(
            *(given(f"{home_900k}:{st}", who, medicaid_ltss_reported_gross_unearned_income=1_700.0) for st in figures.SCREEN_STATES),
            put("screen", [(home_900k, "TX", who), (home_900k, "WA", who)], countable_income="1700.0"),
            put("screen", [(home_900k, "DE", who)], countable_income="1680.0"),
        ),
    ],
    "Couples with a spouse of 58 or 63": [
        put("screen", [("couple_spouse_58", "WA", who)], passes="False"),
        given("couple_spouse_58:TX", "spouse", age=57),
    ],
    "which all three states exempt": [
        put("screen", couples_wa, equity_exception="False"),
        put("screen", [("couple_spouse_58", "TX", who), ("couple_spouse_58", "DE", who)], equity_eligible="False"),
        put("screen", couples_wa, resources_tested="61000.0"),
        several(*(given(f"{c}:{st}", who, medicaid_ltss_couple_countable_resources_at_first_institutionalization=50_000.0) for c in figures.COUPLES for st in figures.SCREEN_STATES)),
    ],
    "Texas and Delaware let the spouse keep": [
        put("screen", couples, resource_gap="-25000.0"),
        put("screen", couples, csra="35000.0", resource_threshold="37000.0", resource_gap="-33000.0", resources_tested="70000.0"),
    ],
    "Washington sets a state minimum": [put("screen", couples_wa, resource_gap="14000.0"), put("screen", couples_wa, csra="70000.0")],
    "qualify as medically needy while": [
        given("single_above_300:WA", who, medicaid_ltss_cost_of_care=3_200.0),
        put("screen", [("single_above_300", "WA", who)], passes="False"),
    ],
    "they would fail by": [put("screen", [(figures.LOW_COST, "WA", who)], passes="True")],
    "on two individual budgets in Washington": [
        put("screen", [(figures.FACILITY, "WA", "spouse")], unit_size="2"),
        put("screen", [(figures.FACILITY, "TX", who)], passes="False"),
        given(f"{figures.FACILITY}:TX", "spouse", age=84),
        together(medicaid_ltss_spouses_months_in_same_institutional_facility=0),
        together(medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility=False),
    ],
    "and nothing for a 63-year-old": [put("levies", [("couple_spouse_63", st, A) for st in figures.SCREEN_STATES], surcharge_employee="100.0")],
    "every result stays the same under either levy": [put("levies", [("single_modest", "TX", H)], screen_unchanged="False")],
    "every result would hold with a benefit": [put("benefit", [(*modest, SIX)], passes_with_235h_disregard="False")],
    "every Washington applicant who now passes": [
        put("benefit", [(*modest, FULL)], passes_if_counted_as_income="True"),
        put("benefit", [("single_modest", "WA", who, FULL)], passes_if_counted_as_income="False"),
        put("benefit", [("single_modest", "WA", who, FULL)], pathway_if_counted_as_income="SPECIAL_INCOME"),
    ],
    "only the Texas applicant with": [
        put("benefit", [("single_modest", "DE", who, SIX)], passes_if_counted_as_income="False"),
        put("benefit", [("single_250_300", "TX", who, SIX)], passes_if_counted_as_income="True"),
        put("benefit", [("single_250_300", "WA", who, SIX)], pathway_if_counted_as_income="SPECIAL_INCOME"),
    ],
    "every unmarried applicant who now passes": [put("benefit", [(*modest, SIX)], passes_if_one_month_saved_counted_as_resource="True")],
    "The six-quarter benefit comes to": [several(pays(FULL, monthly_benefit="3700.0"), *(put("moop", everywhere(c), wish_annual=str(12 * 3_700.0)) for c in (MID, HIGH, HUD, BOTH)))],
    "would deduct less for medical care": [
        put("moop", [(HUD, "TX")], ref_fed_med_deduction="12000.0"),
        put("moop", [(BOTH, "TX")], base_itemizes="False"),
    ],
    "| Retiree, $104,000 income, itemizes |": [put("moop", [(HIGH, "NJ")], ref_itemizes="False")],
    "less in medical expenses and owe": [put("moop", [(MID, "TX")], ref_itemizes="False"), put("moop", [(MID, "TX")], base_itemizes="False")],
    "of their saving on care to higher income taxes": [
        put("moop", [(HIGH, "DE")], cut_state_income_tax_change="0.0"),
        lambda r: r.moop[HIGH, "TX"].update(cut_fed_income_tax_change="-1.0", cut_state_income_tax_change=str(float(r.moop[HIGH, "TX"]["incremental_moop_clawback"]) + 1)),
        lambda r: r.moop[SNAP, "WA"].update(cut_snap_change="1.0", cut_hud_assistance_change=str(-float(r.moop[SNAP, "WA"]["incremental_moop_clawback"]) - 1)),
        put("moop", [(HUD, "NJ")], ref_tenant_rent="1000.0"),
    ],
    "or by all it spends": [put("moop", [(MID, "TX")], moop_reduction="40000.0")],
    "The four retirees, each single": [lambda r: r.inputs[f"{MID}:TX"]["people"].update(spouse={}), given(f"{MID}:TX", who, age=77)],
    "The retiree on SNAP without a voucher receives": [house(True), put("moop", [(SNAP, "TX")], base_snap="0.0"), put("moop", [(BOTH, "TX")], base_snap="10.0")],
    "with or without the payment": [put("moop", everywhere(LEVY_ONLY), arc_surcharge="1600.0"), given(f"{BOTH}:TX", "spouse", age=57)],
    "loses its share of the cut only to income taxes": [
        put("moop", [(BOTH, "TX")], cut_fed_income_tax_change="100.0"),
        *(lambda r, name=name: r.moop[BOTH, "TX"].update({name: "-50.0", "cut_fed_income_tax_change": str(float(r.moop[BOTH, "TX"]["cut_fed_income_tax_change"]) - 50)}) for name in ("cut_snap_change", "cut_hud_assistance_change")),
    ],
    "New Jersey pays at least $95": [put("moop", [(SNAP, "NJ")], ref_snap="1200.0")],
    "Their share of rent would rise": [put("moop", [(HUD, "TX"), (HUD, "DE")], ref_tenant_rent="2000.0")],
    "to cover all out-of-pocket costs": [put("moop", [(HUD, "TX")], remaining_moop="100.0")],
}


@functools.cache
def loaded():
    return figures.Results(RESULTS)


def false_claims(change) -> list[str]:
    results = copy.deepcopy(loaded())
    change(results)
    return [s for s, holds in figures.statements(results).items() if holds is not None and not holds]


@pytest.mark.parametrize(("claim", "part"), [(claim, part) for claim, changes in FALSE_CLAIMS.items() for part in range(len(changes))])
def test_a_claim_the_results_no_longer_support_is_caught(claim, part):
    assert false_claims(lambda r: None) == []
    assert any(claim in s for s in false_claims(FALSE_CLAIMS[claim][part]))


def test_every_worded_claim_has_a_change_that_makes_it_false():
    claims = [s for s, holds in figures.statements(figures.Results(RESULTS)).items() if holds is not None]
    assert [s[:60] for s in claims if not any(claim in s for claim in FALSE_CLAIMS)] == []


def edited(tmp_path, name, change):
    """A copy of the results with one CSV's rows, or one JSON file, changed."""
    folder = tmp_path / "results"
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(RESULTS, folder, ignore=shutil.ignore_patterns("*.npz"))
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


MOOP = "moop_offsets/moop_offsets.csv"


def test_a_copy_of_the_results_with_no_change_passes(tmp_path):
    assert problems(edited(tmp_path, MOOP, lambda rows: rows)) == ""
    assert problems(edited(tmp_path, "households/meta.json", lambda meta: None)) == ""


def flip(cases, column):
    def change(rows):
        found = [r for r in rows if r["case"] in cases]
        assert found and all(float(r[column]) for r in found)
        for r in found:
            r[column] = str(-float(r[column]))
        return rows

    return change


@pytest.mark.parametrize(
    ("case", "column"),
    [
        (BOTH, "incremental_moop_clawback"),
    ],
)
def test_an_effect_that_changes_direction_is_caught(tmp_path, case, column):
    assert "goes the other way" in problems(edited(tmp_path, MOOP, flip([case], column)))


@pytest.mark.parametrize(
    ("cases", "column", "report"),
    [
        (["single_modest"], "income_gap", "the income gap isn't the limit less the income"),
        (figures.COUPLES, "resource_gap", "the resource gap isn't the limit less the resources"),
        (["single_home_900k"], "equity_gap", "the equity gap isn't the limit less the equity"),
    ],
)
def test_a_screen_gap_that_changes_sign_is_caught(tmp_path, cases, column, report):
    assert report in problems(edited(tmp_path, "households/screen.csv", flip(cases, column)))


@pytest.mark.parametrize("name", ["households/screen.csv", "households/levies.csv", "households/benefit_235h.csv", "financing/hr4289/by_decile.csv", MOOP])
def test_a_missing_or_repeated_row_is_caught(tmp_path, name):
    assert "lacks" in problems(edited(tmp_path, name, lambda rows: rows[1:]))
    assert "repeats a row" in problems(edited(tmp_path, name, lambda rows: [*rows, rows[0]]))


def test_missing_full_benefits_and_a_wrong_state_are_caught(tmp_path):
    assert "lacks" in problems(edited(tmp_path, "households/benefit_235h.csv", lambda rows: [r for r in rows if not r["benefit"].startswith("full")]))
    swapped = edited(tmp_path, "financing/arc_exempt_62/by_state.csv", lambda rows: [{**r, "state": r["state"].replace("MT", "PR")} for r in rows])
    assert "lacks [('MT',)] and has [('PR',)]" in problems(swapped)


@pytest.mark.parametrize(
    ("name", "column", "report"),
    [
        ("worker_age", "surcharge_per_worker", "divides a levy"),
        ("worker_age", "surcharge_total", "doesn't add up"),
        ("state", "surcharge_employer", "leaves out part"),
        ("head_age", "net_burden_per_worker", "isn't its fall in net income"),
    ],
)
def test_a_breakdown_that_isnt_the_whole_levy_over_all_workers_is_caught(tmp_path, name, column, report):
    def change(rows):
        rows[-1][column] = str(float(rows[-1][column]) / 2 + 5)
        return rows

    assert report in problems(edited(tmp_path, f"financing/hr4289/by_{name}.csv", change))


def test_a_breakdown_from_another_scenario_is_caught(tmp_path):
    folder = edited(tmp_path, MOOP, lambda rows: rows)
    shutil.copy(folder / "financing/arc_exempt_61/by_decile.csv", folder / "financing/arc_exempt_62/by_decile.csv")
    assert "arc_exempt_62's by_decile.csv doesn't add up" in problems(folder)


@pytest.mark.parametrize(
    ("state", "case", "column", "value", "report"),
    [
        ("DE", "single_modest", "resource_threshold", "2200.0", "the resource gap isn't the limit less the resources"),
        ("DE", "single_modest", "resource_gap", "700.0", "the resource gap isn't the limit less the resources"),
        ("DE", "single_modest", "equity_limit", "900000", "DE's equity limit isn't one value"),
        ("TX", "couple_spouse_58", "csra", "30000.0", "the couples' csra in TX isn't one value"),
    ],
)
def test_a_resource_amount_the_prose_covers_is_caught(tmp_path, state, case, column, value, report):
    def change(rows):
        found = [r for r in rows if (r["state"], r["case"]) == (state, case)]
        assert found and all(r[column] != value for r in found)
        for r in found:
            r[column] = value
        return rows

    assert report in problems(edited(tmp_path, "households/screen.csv", change))


def test_a_limit_that_differs_by_state_is_caught(tmp_path):
    def change(rows):
        for r in rows:
            if (r["state"], r["case"]) == ("DE", "single_modest"):
                r.update(resource_threshold="2200.0", resource_gap="700.0")
        return rows

    assert "a single applicant's resource limit isn't one value" in problems(edited(tmp_path, "households/screen.csv", change))


@pytest.mark.parametrize(
    ("file", "case", "state", "values", "report"),
    [
        ("households/screen.csv", "single_resources_12k", "WA", {"resources_tested": "500.0"}, "other resources than its input"),
        ("households/screen.csv", "single_above_300", "WA", {"income_gap": "-5700.0", "income_eligible": "False"}, "the income gap isn't the limit less the income"),
        ("households/screen.csv", figures.LOW_COST, "WA", {"countable_income": "4500.0"}, "the income gap isn't the limit less the income"),
        ("households/screen.csv", figures.LOW_COST, "WA", {"income_threshold": "cost of care $2,000 (assumed)", "income_gap": "-1300.0"}, "another cost of care than its input"),
        ("households/screen.csv", "single_modest", "TX", {"income_eligible": "False"}, "doesn't pass or fail on its income"),
        ("households/screen.csv", "single_home_900k", "TX", {"equity_gap": ""}, "none where one does"),
        ("households/screen.csv", "single_modest", "TX", {"passes": "False"}, "the answer isn't its three tests'"),
        (MOOP, SNAP, "TX", {"ref_snap": "5000.0"}, "SNAP's change isn't its levels'"),
        (MOOP, SNAP, "TX", {"ref_snap": "5000.0", "snap_change": "2570.0"}, "net income's change isn't its taxes' and benefits'"),
        (MOOP, HUD, "DE", {"ref_hud": "0.0"}, "housing assistance's change isn't its levels'"),
        (MOOP, MID, "NJ", {"state_income_tax_change": "-10000.0"}, "net income's change isn't its taxes' and benefits'"),
        (MOOP, MID, "TX", {"incremental_moop_clawback": "-7270.66"}, "the loss isn't the fall in net income"),
        (MOOP, MID, "TX", {"cut_fed_income_tax_change": "1.0"}, "two answers for fed_income_tax"),
        (MOOP, SNAP, "WA", {"moop_reduction": "100.0"}, "care costs left aren't what the cut leaves"),
        (MOOP, HUD, "TX", {"oop_savings": "100.0", "spm_moop_change": "-100.0"}, "the saving isn't the cut"),
        (MOOP, HIGH, "TX", {"baseline_moop": "50000.0", "remaining_moop": "6800.0"}, "care costs aren't the input"),
        (MOOP, BOTH, "TX", {"apply_arc_levy": "False"}, "the wrong levy"),
        (MOOP, MID, "TX", {"arc_surcharge": "10.0"}, "the wrong levy"),
        (MOOP, BOTH, "TX", {"fed_income_tax_change": "-3970.97"}, "net income's change isn't its wages', levy's, taxes' and benefits'"),
        (MOOP, BOTH, "TX", {"spm_moop_change": "43200.0"}, "care costs' change isn't the saving"),
        (MOOP, BOTH, "TX", {"arc_surcharge": "1600.0"}, "the levy isn't its rate times wages"),
        (MOOP, HUD, "TX", {"spm_net_income_change": "9000.0"}, "resources don't change by the saving and net income"),
        (MOOP, HUD, "TX", {"ref_tenant_rent": "6000.0"}, "rent's rise isn't the fall in housing assistance"),
    ],
)
def test_a_row_that_contradicts_itself_is_caught(tmp_path, file, case, state, values, report):
    def change(rows):
        found = [r for r in rows if (r["case"], r["state"]) == (case, state) and float(r.get("oop_offset_share", 1)) == 1]
        assert len(found) == 1 and all(found[0][k] != v for k, v in values.items())
        found[0].update(values)
        return rows

    assert report in problems(edited(tmp_path, file, change))


def test_a_levy_that_isnt_its_rate_times_wages_is_caught(tmp_path):
    def change(part):
        def raise_it(rows):
            for r in rows:
                if (r["case"], r["scenario"]) == ("couple_spouse_58", A):
                    r[f"surcharge_{part}"] = "500.0"
            return rows

        return raise_it

    for part in ("employee", "employer"):
        assert f"the {part} levy under {A} isn't its rate times wages" in problems(edited(tmp_path, "households/levies.csv", change(part)))
    assert "a self-employment levy on wages" in problems(edited(tmp_path, "households/levies.csv", change("self_employment")))


@pytest.mark.parametrize(("file", "case"), [("households", "single_250_300:DE"), ("moop_offsets", f"{MID}:NJ")])
def test_a_household_in_another_state_or_year_is_caught(tmp_path, file, case):
    def move(inputs):
        inputs[case]["households"]["household"]["state_code"] = {"2026": "TX"}

    def poorer(inputs):
        inputs["single_resources_12k:WA"]["people"][who]["medicaid_ltss_individual_countable_resources"] = {"2026-07": 500.0}

    def later(inputs):
        inputs[case]["people"][who]["age"] = {"2027": 80}

    assert f"{case} is a household in" in problems(edited(tmp_path, f"{file}/inputs.json", move))
    if file == "households":
        assert "other resources than its input" in problems(edited(tmp_path, f"{file}/inputs.json", poorer))
    assert f"{case} gives age for 2027" in problems(edited(tmp_path, f"{file}/inputs.json", later))


OTHER_ENGINE = {"policyengine-us": "2.154.3", "policyengine-core": "3.49.41"}


@pytest.mark.parametrize(
    ("file", "name", "value", "report"),
    [
        ("financing/arc_exempt_62", "exempt_age", 61, "exempts workers from 61"),
        ("financing/arc_exempt_60", "exempt_age", None, "exempts workers from None"),
        ("financing/arc_all_workers", "exempt_age", 65, "exempts workers from 65"),
        ("financing/hr4289", "rates", {"employee": 0.003, "employer": 0.004, "self_employment": 0.006}, "ran at"),
        ("financing/arc_exempt_59", "year", 2027, "is for 2027"),
        ("financing/arc_exempt_63", "dataset_sha256_checked", "other", "differ on dataset_sha256_checked"),
        ("financing/arc_exempt_61", "versions", OTHER_ENGINE, "differ on versions"),
        ("financing/arc_exempt_59", "scenario", "arc_exempt_62", "is for arc_exempt_62"),
        ("financing/arc_exempt_63", "finished_utc", "2027-01-15T12:00:00Z", "Figures as of 15 January 2027"),
        ("households", "versions", OTHER_ENGINE, "households and hr4289 differ on versions"),
        ("households", "month", "2026-08", "the screen didn't run for July 2026"),
        ("households", "levies", {}, "the households paid"),
        ("moop_offsets", "versions", OTHER_ENGINE, "moop_offsets and hr4289 differ on versions"),
        ("moop_offsets", "policyengine_us_commit", "other", "differ on policyengine_us_commit"),
        ("moop_offsets", "levies", {}, "the couple paid"),
    ],
)
def test_a_run_with_other_settings_is_caught(tmp_path, file, name, value, report):
    def change(meta):
        assert meta[name] != value
        meta[name] = value

    assert report in problems(edited(tmp_path, f"{file}/meta.json", change))


def test_the_date_covers_the_population_run(tmp_path):
    def change(validation):
        validation["checks"]["5_done_by_16_december"]["finished_utc"] = "2027-01-15T12:00:00Z"

    assert "Figures as of 15 January 2027" in problems(edited(tmp_path, "population/validation.json", change))


def test_the_two_household_runs_must_use_the_same_benefits(tmp_path):
    other = edited(tmp_path, "households/benefit_235h.csv", lambda rows: [{**r, "monthly_benefit": r["monthly_benefit"].replace("540", "600")} for r in rows])
    assert "use other benefits" in problems(other)


@pytest.mark.parametrize("name", ["policyengine_us_commit", "dataset_sha256_checked"])
def test_the_reviewed_text_must_be_checked_again_for_another_engine_or_data_file(name):
    value = json.loads((RESULTS / "financing" / H / "meta.json").read_text())[name]
    reviewed = figures.REVIEWED_FILE.read_text().replace(value, "another")
    assert f"checked against another {name}" in str(figures.problems(RESULTS, SUMMARY, reviewed))


def test_the_command_fails_on_each_kind_of_problem(tmp_path, monkeypatch, capsys):
    def run(results=RESULTS, text=SUMMARY):
        summary = tmp_path / "summary.md"
        summary.write_text(text)
        monkeypatch.setattr("sys.argv", ["check", "--results", str(results), "--summary", str(summary)])
        return figures.main(), capsys.readouterr().out

    code, out = run()
    assert code == 0 and "The summary matches" in out
    code, out = run(text=SUMMARY.replace("four-fifths", "one-fifth"))
    assert code == 1 and "The summary should say, once (1)" in out
    code, out = run(text=SUMMARY + "\nAnd 12 more.\n")
    assert code == 1 and "The summary should say" not in out and "+¶¶ And 12 more." in out
    code, out = run(results=edited(tmp_path, "population/validation.json", pass_income_check))
    assert code == 1 and "No longer true of the results (1)" in out and "Differs" not in out
    code, out = run(results=edited(tmp_path, MOOP, lambda rows: rows[1:]))
    assert code == 1 and "NOT checked" in out


def pass_income_check(validation):
    validation["checks"]["4_income_default_plausible"]["passes"] = True
