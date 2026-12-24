"""Check docs/brookings-ltss-summary.md against the results, sentence by sentence.

``statements`` writes every sentence and table that reports a result, headings
included, from the results files. The summary must hold each one once, word for
word, and what it says in words ("about four-fifths", "only the Texas
applicant") must be true of the results. A result with the wrong sign, a missing
or repeated row, a row that contradicts itself, or a scenario run with other
settings than its label stops the check.

docs/summary-reviewed-text.txt holds the rest of the summary, as people checked
it against the bills, ARC's report and the engine, with a marker where each
statement goes. The summary must match it word for word too, so no word can
change unseen. The check can't tell whether that text is true: whoever changes
it must check the source first. Its top lines name the engine and data file it
was checked against, and results from others are refused until it's checked again.

Usage: uv run python scripts/check_summary_figures.py [--results results] [--summary FILE]
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import math
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
REVIEWED_FILE = ROOT / "docs" / "summary-reviewed-text.txt"
STATE_NAMES = {"TX": "Texas", "DE": "Delaware", "WA": "Washington", "NJ": "New Jersey", "MS": "Mississippi", "DC": "the District of Columbia"}  # fmt: skip
SCREEN_STATES = ("TX", "DE", "WA")
MOOP_STATES = (*SCREEN_STATES, "NJ")
H, A = "hr4289", "arc_exempt_62"  # the two main cases
COLUMNS = [H, "arc_exempt_59", A, "arc_exempt_63", "arc_all_workers"]
CUTOFFS = {f"arc_exempt_{age}": age for age in range(59, 64)}
HR4289_RATES = {"employee": 0.003, "employer": 0.003, "self_employment": 0.006}
ARC_RATES = {"employee": 0.0085, "employer": 0.0085, "self_employment": 0.017}
SINGLES = ["single_modest", "single_250_300", "single_above_300", "single_resources_12k", "single_home_900k", "single_home_1250k"]  # fmt: skip
COUPLES = ["couple_spouse_63", "couple_spouse_58"]
FACILITY, LOW_COST = "couple_same_facility", "single_above_300_low_cost"
SIX_QUARTERS, FULL = "6/40 prorated", "full (ARC's $3,600)"
MID, HIGH, SNAP, HUD, BOTH = "itemizing_retiree_middle", "itemizing_retiree_high", "modest_retiree_snap_min", "modest_retiree_snap_hud_full", "couple_both_in_effect_arc"  # fmt: skip
LEVY_ONLY = "couple_financing_only_arc"
AGES = {"under 25", "25-34", "35-44", "45-54", "55-60", "61", "62-64", "65+"}
STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())
GROUPS = {"decile": {"negative income", *map(str, range(1, 11))}, "state": STATES, "head_age": AGES, "worker_age": AGES}


class ResultsError(Exception):
    """The results are incomplete, or contradict what the summary says about them."""


def need(holds: bool, problem: str) -> None:
    if not holds:
        raise ResultsError(problem)


def table(path: Path) -> list[dict]:
    with path.open() as handle:
        return list(csv.DictReader(handle))


def keyed(rows: list[dict], names: tuple[str, ...], expected: set, what: str) -> dict:
    """The rows by key, each expected key exactly once and no other."""
    found = [tuple(r[n] for n in names) for r in rows]
    need(len(found) == len(set(found)), f"{what} repeats a row")
    need(set(found) == expected, f"{what} lacks {sorted(expected - set(found))} and has {sorted(set(found) - expected)}")
    return dict(zip(found, rows, strict=True))


class Results:
    def __init__(self, folder: Path):
        fin, homes, moop = folder / "financing", folder / "households", folder / "moop_offsets"
        read = lambda path: json.loads(path.read_text())  # noqa: E731
        self.meta = {k: read(fin / k / "meta.json") for k in [H, *CUTOFFS, "arc_all_workers"]}
        self.home_meta, self.moop_meta = read(homes / "meta.json"), read(moop / "meta.json")
        self.check_settings()
        self.nation = {k: m["national"] for k, m in self.meta.items()}
        self.by = {}
        for name, groups in GROUPS.items():
            for k in (H, A):
                rows = table(fin / k / f"by_{name}.csv")
                first = next(iter(rows[0]))
                found = keyed(rows, (first,), {(g,) for g in groups}, f"{k}'s by_{name}.csv")
                self.by[name, k] = {g: {c: float(v) for c, v in r.items() if c != first and v} for (g,), r in found.items()}
                self.check_groups(k, name)
        people = {(c, st, "applicant") for c in [*SINGLES, *COUPLES, FACILITY] for st in SCREEN_STATES}
        people |= {(FACILITY, st, "spouse") for st in SCREEN_STATES} | {(LOW_COST, "WA", "applicant")}
        self.screen = keyed(table(homes / "screen.csv"), ("case", "state", "applicant"), people, "screen.csv")
        self.levies = keyed(table(homes / "levies.csv"), ("case", "state", "scenario"), {(c, st, k) for c, st, _ in people for k in (H, A)}, "levies.csv")
        benefits = {(*who, b) for who in people for b in (SIX_QUARTERS, FULL)}
        self.benefit = keyed(table(homes / "benefit_235h.csv"), ("case", "state", "applicant", "benefit"), benefits, "benefit_235h.csv")
        whole_cut = [r for r in table(moop / "moop_offsets.csv") if float(r["oop_offset_share"]) == 1]
        cases = {(c, st) for c in (MID, HIGH, SNAP, HUD, BOTH, LEVY_ONLY) for st in MOOP_STATES}
        self.moop = keyed(whole_cut, ("case", "state"), cases, "moop_offsets.csv")
        self.piece_b = read(folder / "population" / "validation.json")
        self.inputs = {**read(homes / "inputs.json"), **read(moop / "inputs.json")}
        self.check_screen_rows()
        self.check_moop_rows()
        self.check_levy_rows()

    def check_household(self, case: str, st: str) -> None:
        state = self.inputs[f"{case}:{st}"]["households"]["household"]["state_code"]
        need(state == {"2026": st}, f"{case}:{st} is a household in {state}")

    def check_screen_rows(self) -> None:
        """Each screen row's amounts, limits, gaps, tests and answer agree."""
        for (case, st, who), x in self.screen.items():
            self.check_household(case, st)
            here = f"{case} in {st}, {who}:"
            get = lambda name, x=x: float(x[name])  # noqa: E731
            limit = float(re.search(r"\$([\d,]+)", x["income_threshold"])[1].replace(",", ""))
            if x["pathway"] == "INSTITUTIONAL_MEDICALLY_NEEDY":
                need(limit == self.given(case, st, who, "medicaid_ltss_cost_of_care"), f"{here} another cost of care than its input")
            if case in (*SINGLES, LOW_COST):
                need(get("resources_tested") == self.given(case, st, who, "medicaid_ltss_individual_countable_resources"), f"{here} other resources than its input")
            # The text gives the limit in whole dollars.
            need(abs(limit - get("countable_income") - get("income_gap")) <= 0.5, f"{here} the income gap isn't the limit less the income")
            need(get("resource_gap") == get("resource_threshold") - get("resources_tested"), f"{here} the resource gap isn't the limit less the resources")
            free = true(x["equity_exception"]) or get("home_equity") == 0
            need((x["equity_gap"] == "") == free, f"{here} an equity gap where none applies, or none where one does")
            need(free or get("equity_gap") == get("equity_limit") - get("home_equity"), f"{here} the equity gap isn't the limit less the equity")
            for test, holds in {"income": get("income_gap") >= 0, "resource": get("resource_gap") >= 0, "equity": free or get("equity_gap") >= 0}.items():
                need(true(x[f"{test}_eligible"]) == holds, f"{here} doesn't pass or fail on its {test} as the gap says")
            need(true(x["passes"]) == all(true(x[f"{test}_eligible"]) for test in ("income", "resource", "equity")), f"{here} the answer isn't its three tests'")

    def check_moop_rows(self) -> None:
        """Each out-of-pocket row's changes are its levels', and the levy applies where the case says."""
        for (case, st), x in self.moop.items():
            self.check_household(case, st)
            here = f"{case} in {st}:"
            get = lambda name, x=x: float(x[name])  # noqa: E731
            levied = case in (BOTH, LEVY_ONLY)
            need(true(x["apply_arc_levy"]) == levied == (get("arc_surcharge") != 0), f"{here} the wrong levy")
            close = lambda a, b, what, here=here: need(abs(a - b) < 0.05, f"{here} {what}: {a:,.2f} and {b:,.2f}")  # noqa: E731
            close(get("snap_change"), get("ref_snap") - get("base_snap"), "SNAP's change isn't its levels'")
            close(get("hud_assistance_change"), get("ref_hud") - get("base_hud"), "housing assistance's change isn't its levels'")
            close(get("spm_moop_change"), -get("oop_savings"), "care costs' change isn't the saving")
            close(get("remaining_moop"), get("baseline_moop") - get("moop_reduction"), "care costs left aren't what the cut leaves")
            close(get("oop_savings"), get("moop_reduction"), "the saving isn't the cut")
            close(get("baseline_moop"), self.given(case, st, "applicant", "other_medical_expenses"), "care costs aren't the input")
            taxes_and_benefits = get("fed_income_tax_change") + get("state_income_tax_change") - get("snap_change") - get("hud_assistance_change")
            close(get("ref_tenant_rent") - get("base_tenant_rent"), -get("hud_assistance_change"), "rent's rise isn't the fall in housing assistance")
            close(get("spm_net_income_change"), get("oop_savings") + get("household_net_income_change"), "resources don't change by the saving and net income")
            if levied:
                wages = self.given(case, st, "spouse", "employment_income") + get("wage_change")
                close(get("arc_surcharge"), sum(ARC_RATES[p] for p in ("employee", "employer")) * wages, "the levy isn't its rate times wages")
                # The spouse's own Social Security and Medicare tax falls with wages; states' own payroll taxes add up to $10.
                kept = get("wage_change") * (1 - 0.0765) - ARC_RATES["employee"] * wages - taxes_and_benefits
                need(abs(get("household_net_income_change") - kept) < 15, f"{here} net income's change isn't its wages', levy's, taxes' and benefits'")
            else:  # with a levy, the changes from current law include the levy's own
                close(get("household_net_income_change"), -taxes_and_benefits, "net income's change isn't its taxes' and benefits'")
                close(get("household_net_income_change"), -get("incremental_moop_clawback"), "the loss isn't the fall in net income")
                for name in ("fed_income_tax", "state_income_tax", "snap", "hud_assistance"):
                    close(get(f"cut_{name}_change"), get(f"{name}_change"), f"two answers for {name}")

    def check_groups(self, k: str, name: str) -> None:
        """A breakdown adds up to its scenario's national levy, and divides whole levies and net costs by all workers."""
        rows = self.by[name, k].values()
        what = f"{k}'s by_{name}.csv"
        need(abs(sum(g["surcharge_total"] for g in rows) - self.nation[k]["surcharge_total"]) < 1, f"{what} doesn't add up to the national levy")
        for g in rows:
            need(math.isclose(g["surcharge_total"], sum(g[f"surcharge_{p}"] for p in HR4289_RATES), rel_tol=1e-9), f"{what} leaves out part of a levy")
            need(math.isclose(g["surcharge_per_worker"] * g["workers"], g["surcharge_total"], rel_tol=1e-9), f"{what} divides a levy by something else than its workers")
            if name != "worker_age":
                need(math.isclose(g["net_burden_per_worker"] * g["workers"], -g["g_net_income"], rel_tol=1e-9), f"{what} has a net cost that isn't its fall in net income")

    def check_settings(self) -> None:
        """Each scenario ran with the cutoff and rates its column names, all on one engine, data file and year."""
        for k, m in self.meta.items():
            need(m["scenario"] == k, f"{k}'s meta.json is for {m['scenario']}")
            need(m["exempt_age"] == CUTOFFS.get(k), f"{k} exempts workers from {m['exempt_age']}")
            need(m["rates"] == (HR4289_RATES if k == H else ARC_RATES), f"{k} ran at {m['rates']}")
            for name in ("dataset", "dataset_sha256_checked"):
                need(m[name] == self.meta[H][name], f"{k} and {H} differ on {name}")
        for k, m in {**self.meta, "households": self.home_meta, "moop_offsets": self.moop_meta}.items():
            for name in ("versions", "policyengine_us_commit"):
                need(m[name] == self.meta[H][name], f"{k} and {H} differ on {name}")
            need(m["year"] == 2026, f"{k} is for {m['year']}")
        need(self.home_meta["month"] == "2026-07", "the screen didn't run for July 2026")
        used = lambda *names: {k: {x: self.meta[k][x] for x in ("rates", "exempt_age")} for k in names}  # noqa: E731
        need(self.home_meta["levies"] == used(H, A), f"the households paid {self.home_meta['levies']}")
        need(self.moop_meta["levies"] == used(A), f"the couple paid {self.moop_meta['levies']}")

    def finished(self) -> str:
        """The day the last run finished, on the US East Coast."""
        piece_b = self.piece_b["checks"]["5_done_by_16_december"]  # the summary says why its results are left out
        last = max(m["finished_utc"] for m in (*self.meta.values(), self.home_meta, self.moop_meta, piece_b))
        day = datetime.fromisoformat(last).astimezone(ZoneInfo("America/New_York"))
        return f"{day.day} {day:%B %Y}"

    def check_levy_rows(self) -> None:
        """Each household levy is its rate times the wages of the members it covers, after the employer's cut."""
        for (case, st, k), x in self.levies.items():
            people = self.inputs[f"{case}:{st}"]["people"]
            cutoff = self.meta[k]["exempt_age"]
            covered = [who for who in people if cutoff is None or self.given(case, st, who, "age") < cutoff]
            wages = sum(self.given(case, st, who, "employment_income") for who in covered) + float(x["wage_change"])
            for part in ("employee", "employer"):
                gap = abs(float(x[f"surcharge_{part}"]) - self.meta[k]["rates"][part] * wages)
                need(gap < 0.01, f"{case} in {st}: the {part} levy under {k} isn't its rate times wages")
            need(float(x["surcharge_self_employment"]) == 0, f"{case} in {st}: a self-employment levy on wages")

    def given(self, case: str, st: str, who: str, name: str) -> float:
        """An input the household was built with."""
        return float(self.setting(case, st, who, name))

    def setting(self, case: str, st: str, who: str, name: str):
        """The same, for one that isn't a number."""
        ((period, value),) = self.inputs[f"{case}:{st}"]["people"][who][name].items()
        need(period in ("2026", "2026-07"), f"{case}:{st} gives {name} for {period}")
        return value

    def alone(self, case: str, st: str) -> bool:
        return list(self.inputs[f"{case}:{st}"]["people"]) == ["applicant"]


def positive(x, what: str) -> float:
    """The size of a result whose direction the summary states. Pass it negated if the summary says it falls."""
    need(math.isfinite(float(x)) and float(x) > 0, f"{what} goes the other way: {float(x):,.2f}")
    return float(x)


def one(values, what: str):
    found = set(values)
    need(len(found) == 1, f"{what} isn't one value: {sorted(map(str, found))}")
    return found.pop()


def true(x: str) -> bool:
    need(x in ("True", "False"), f"expected True or False, not {x!r}")
    return x == "True"


def whole(x: float) -> str:
    return f"{x:,.0f}"


def signed(x: float) -> str:
    return f"{'−' if x < 0 else '+'}{abs(x):,.2f}"


def names(states) -> str:
    listed = [STATE_NAMES[st] for st in states]
    return " and ".join(listed) if len(listed) < 3 else ", ".join(listed[:-1]) + " and " + listed[-1]


def grid(heading: list[str], rows: list[list[str]]) -> str:
    """A whole table, as ``squash`` leaves it."""
    line = lambda cells: "| " + " | ".join(cells) + " |"  # noqa: E731
    return "\n".join([line(heading), "|" + "---|" * len(heading), *map(line, rows)])


def offsets(n: dict) -> float:
    return 1 + n["group_net_income"] / n["surcharge_total"]


def statements(r: Results) -> dict[str, bool | None]:
    """Every sentence and table in the summary that reports a result, and whether its words are true of the results.

    None marks those that hold as written: their numbers and names come from the results, and ``need`` has checked
    the direction and coverage of each.
    """
    return {**financing(r), **eligibility(r), **out_of_pocket(r)}


def financing(r: Results) -> dict[str, bool | None]:
    B, n, main, every = 1e9, r.nation, [r.nation[k] for k in COLUMNS], list(r.nation.values())
    age = r.meta[A]["exempt_age"]
    us, core = (r.meta[H]["versions"][p] for p in ("policyengine-us", "policyengine-core"))
    file, revision = r.meta[H]["dataset"].rsplit("/", 1)[1].split("@")
    pct = lambda x, digits: f"{100 * x:.{digits}f}%"  # noqa: E731
    bill, arc = r.meta[H]["rates"], r.meta[A]["rates"]
    levies = [n[k]["surcharge_total"] for k in CUTOFFS]
    parts = lambda x: sum(v for k, v in x.items() if k.startswith("group_") and k not in ("group_net_income", "group_unexplained", "group_abs_unexplained"))  # noqa: E731
    saving = [positive(x["surcharge_employer"] + x["group_wages"], "the employer saving") for x in main]
    taxes = [x["group_existing_payroll_taxes"] + x["group_state_local_income_tax"] for x in main]
    benefits = [x["group_premium_tax_credit"] + x["group_benefits"] for x in main]
    eased = ("group_federal_income_tax", "group_existing_payroll_taxes", "group_state_local_income_tax", "group_premium_tax_credit", "group_benefits")
    less_owed = all(x[part] > 0 for x in every for part in eased)
    for x in every:
        positive(x["surcharge_employer"] + x["group_wages"], "the employer saving")
    ages_kept = all(m["bases"]["share_people_age_differs_2024_2026"] == 0 for m in r.meta.values())
    money = [[f"{x['surcharge_total'] / B:.2f}" for x in main]] + [
        [signed(v / B) for v in values]
        for values in (
            [x["group_wages"] for x in main],
            [x["group_employee_surcharge"] + x["group_self_employment_surcharge"] for x in main],
            [x["group_federal_income_tax"] for x in main],
            taxes,
            benefits,
            [x["group_net_income"] for x in main],
            saving,
        )
    ]
    labels = ["Total levy", "Wages", "Worker and self-employment levy", "Lower federal income tax", "Lower payroll and state and local income taxes", "Higher premium tax credit, SNAP and other benefits", "Household net income", "Employer saving on existing payroll taxes"]  # fmt: skip
    column = lambda k: "H.R. 4289" if k == H else "ARC, none exempt" if r.meta[k]["exempt_age"] is None else f"ARC, {r.meta[k]['exempt_age']}+"  # noqa: E731

    dec, workers, heads, states = ({k: r.by[name, k] for k in (H, A)} for name in ("decile", "worker_age", "head_age", "state"))
    levy, cost = "surcharge_per_worker", "net_burden_per_worker"
    ends = {k: (min(states[k], key=lambda s: states[k][s][cost]), max(states[k], key=lambda s: states[k][s][cost])) for k in (H, A)}
    low, high = (STATE_NAMES.get(s, s) for s in ends[H])
    dollars = lambda x: "$" + whole(positive(x, "a cost per worker"))  # noqa: E731
    return {
        f"Figures as of {r.finished()}, from policyengine-us {us}": None,
        f"We ran our estimates with policyengine-us {us} and policyengine-core {core}, and the national runs on `{file}`, revision `{revision}`.": None,
        f"workers and employers would each have paid {pct(one([bill['employee'], bill['employer']], 'the halves'), 1)} of covered wages, with no wage cap, and the self-employed {pct(bill['self_employment'], 1)} of self-employment income.": None,
        f"so we charge each {pct(one([arc['employee'], arc['employer']], 'the halves'), 2)} and the self-employed {pct(arc['self_employment'], 2)}.": None,
        f"We estimate that employers, workers and the self-employed would pay ${n[H]['surcharge_total'] / B:.1f} billion in 2026 under H.R. 4289's levy, and ${levies[0] / B:.0f} billion to ${levies[-1] / B:.0f} billion under ARC's rate, depending on the age cutoff we use for ARC's exemption.": levies == sorted(levies),
        "If employers cut wages to hold their federal payroll costs fixed, as we assume, household net income would fall by about four-fifths of each levy.": all(0.78 < -x["group_net_income"] / x["surcharge_total"] < 0.82 for x in n.values()),
        "Employers would save on existing payroll taxes as they cut wages, and households would owe less in existing taxes and receive slightly more in benefits.": less_owed
        and all(x["group_premium_tax_credit"] + x["group_benefits"] < 0.02 * x["surcharge_total"] for x in every),
        "We simulate 2026 without advancing anyone's age,": ages_kept,
        "In our runs, employers cut wages until their total federal payroll cost, levy included, returns to its earlier level.": all(abs(x["employer_cost_gap"]) < 1e6 for x in n.values()),
        "Because we don't advance ages from 2024 to 2026,": ages_kept,
        f"We estimate that H.R. 4289's levy would average {dollars(dec[H]['10'][levy])} per worker in the top decile of household income, against {dollars(dec[H]['1'][levy])} in the bottom decile.": None,
        f"In our main ARC case we exempt workers {age} and older, so ARC's levy on workers 65 and older comes to nothing.": age == 62
        and all(workers[A][band]["surcharge_total"] == workers[A][band]["liable_worker"] == 0 for band in ("62-64", "65+"))
        and workers[A]["61"]["surcharge_total"] > 0,
        f"H.R. 4289's levy on them would average {dollars(workers[H]['65+'][levy])} per worker, employer half included.": None,
        "We ran all five cutoffs and show three below.": None,
        f"For a single main case we exempt workers {age} and older, the lower of the two year-end 2026 cutoffs and the one in our household examples.": None,
        grid(["$ billions, 2026", *map(column, COLUMNS)], [[label, *cells] for label, cells in zip(labels, money, strict=True)] + [["Offsets as a share of the levy", *(f"{offsets(x):.1%}" for x in main)]]): less_owed and all(x["group_wages"] < 0 for x in every),
        "Rows from wages to benefits sum to the change in household net income, up to rounding.": all(
            abs(parts(x) - x["group_net_income"]) < 5e6 and abs(x["group_health_costs"]) + abs(x["group_other_market_income"]) < 5e6 for x in every
        ),
        "Employers cut wages by less than their share of the levy, since they save on existing payroll taxes as wages fall.": all(0 < -x["group_wages"] < x["surcharge_employer"] for x in every),
        "We count that saving, with households' lower taxes and higher benefits, in the offsets.": all(
            abs(gain + sum(x[part] for part in eased) - x["surcharge_total"] - x["group_net_income"]) < 5e6 for x, gain in zip(main, saving, strict=True)
        ),
        "The fall in federal income tax alone equals about a tenth of each levy.": all(0.09 < x["group_federal_income_tax"] / x["surcharge_total"] < 0.115 for x in every),
        grid(
            ["Income decile", "H.R. 4289 levy", "H.R. 4289 net cost", "ARC levy", "ARC net cost"],
            [[d, *(whole(positive(dec[k][d][c], f"decile {d}'s {c}")) for k in (H, A) for c in (levy, cost))] for d in map(str, range(1, 11))],
        ): None,
        "For each decile, we divide its whole levy, employer half included, and its fall in household net income by all its workers.": None,
        "We group households with negative income separately and leave them out.": None,
        f"In the ARC columns, we exempt workers {age} and older but keep them in the count.": all(dec[A][d]["workers"] == dec[H][d]["workers"] > dec[A][d]["liable_workers"] for d in dec[A]),
        f"by each worker's age in the population file, we estimate that the levy would average {dollars(workers[H]['45-54'][levy])} a year for workers aged 45 to 54 under H.R. 4289 and {dollars(workers[A]['45-54'][levy])} under ARC's rate.": None,
        f"With the {age} cutoff, we estimate that households headed by someone 65 or older would still bear {dollars(heads[A]['65+'][cost])} per worker in net cost under ARC's rate, through younger workers in those households.": heads[A]["65+"]["surcharge_total"] > 0,
        f"By state, we estimate that net cost per worker would run from {dollars(states[H][ends[H][0]][cost])} in {low} to {dollars(states[H][ends[H][1]][cost])} in {high} under H.R. 4289's levy.": None,
        f"Under ARC's rate, it would run from {dollars(states[A][ends[A][0]][cost])} to {dollars(states[A][ends[A][1]][cost])} in the same places.": ends[A] == ends[H],
    }  # fmt: skip


def eligibility(r: Results) -> dict[str, bool | None]:
    singles = {k: v for k, v in r.screen.items() if k[0] in SINGLES}
    now = {k: true(v["passes"]) for k, v in r.screen.items()}
    at = lambda case, st="TX": r.screen[case, st, "applicant"]  # noqa: E731
    number = lambda text: float(re.search(r"\$([\d,]+)", text)[1].replace(",", ""))  # noqa: E731
    income = {c: one([r.given(c, st, "applicant", "medicaid_ltss_reported_gross_unearned_income") for st in SCREEN_STATES], f"{c}'s income") for c in [*SINGLES, *COUPLES]}
    in_facility = all(
        r.setting(*k, "medicaid_ltss_setting") == "INSTITUTIONAL" and r.given(*k, "social_security_retirement") == 12 * r.given(*k, "medicaid_ltss_reported_gross_unearned_income")
        for k in r.screen
    )
    limit = {st: one([number(v["income_threshold"]) for v in singles.values() if v["state"] == st and v["pathway"] == "SPECIAL_INCOME"], f"{st}'s income limit") for st in SCREEN_STATES}  # fmt: skip
    cap = {st: one([float(v["equity_limit"]) for v in r.screen.values() if v["state"] == st], f"{st}'s equity limit") for st in SCREEN_STATES}
    room = one([float(v["resource_threshold"]) for v in [*singles.values(), at(LOW_COST, "WA")]], "a single applicant's resource limit")
    saved = float(at("single_modest")["resources_tested"])
    plain = [v for k, v in singles.items() if k[0] != "single_resources_12k"]
    ignored = one([income[c] - float(at(c, "DE")["countable_income"]) for c in income], "Delaware's disregard")
    age = one([r.given(c, st, "applicant", "age") for c in SINGLES for st in SCREEN_STATES], "the single applicants' age")

    def cell(case: str, st: str) -> str:
        x, ok = at(case, st), now[case, st, "applicant"]
        if x["pathway"] == "INSTITUTIONAL_MEDICALLY_NEEDY":
            return "Passes as medically needy" if ok else "Fails as medically needy"
        which = {"single_resources_12k": "resource", "single_home_900k": "equity", "single_home_1250k": "equity"}.get(case, "resource" if case in COUPLES else "income")
        gap = float(x[f"{which}_gap"])
        need(all(true(x[f"{other}_eligible"]) for other in ("income", "resource", "equity") if other != which), f"{case} in {st} fails another test than its {which}")
        return f"{'Passes' if ok else 'Fails'}, ${whole(abs(gap))} {'under' if ok else 'over'}"

    homes = {c: one([float(at(c, st)["home_equity"]) for st in SCREEN_STATES], f"{c}'s home") for c in ("single_home_900k", "single_home_1250k")}
    rows = {f"Single, ${whole(income[c])} income": c for c in ("single_modest", "single_250_300", "single_above_300")}
    rows |= {f"Single, ${whole(one([float(at('single_resources_12k', st)['resources_tested']) for st in SCREEN_STATES], 'the savings'))} saved": "single_resources_12k"}
    rows |= {f"Single, ${whole(equity)} home": c for c, equity in homes.items()} | {"Couple, spouse at home": "couple_spouse_63"}

    couple = lambda st, k: one([float(at(c, st)[k]) for c in COUPLES], f"the couples' {k} in {st}")  # noqa: E731
    from_couples = lambda who, name: one([r.given(c, st, who, name) for c in COUPLES for st in SCREEN_STATES], f"the couples' {name}")  # noqa: E731
    held, wages = couple("TX", "resources_tested"), from_couples("spouse", "employment_income")
    share, wa_share = one([couple(st, "csra") for st in ("TX", "DE")], "the federal minimum allowance"), couple("WA", "csra")
    top, wa_top = one([couple(st, "resource_threshold") for st in ("TX", "DE")], "the couples' threshold"), couple("WA", "resource_threshold")
    over = positive(-one([couple(st, "resource_gap") for st in ("TX", "DE")], "the couples' gap"), "the couples' excess")
    spare = positive(couple("WA", "resource_gap"), "Washington's room")
    home = from_couples("applicant", "medicaid_ltss_home_market_value")
    care = {c: r.given(c, "WA", "applicant", "medicaid_ltss_cost_of_care") for c in ("single_above_300", LOW_COST)}
    short = positive(-float(at(LOW_COST, "WA")["income_gap"]), "the low-cost applicant's shortfall")
    both = [(FACILITY, st, who) for st in SCREEN_STATES for who in ("applicant", "spouse")]
    levy = {(c, k): one([sum(float(r.levies[c, st, k][f"surcharge_{p}"]) for p in HR4289_RATES) for st in SCREEN_STATES], f"{c}'s levy") for c in COUPLES for k in (H, A)}  # fmt: skip

    couple_unit = [r.inputs[f"{FACILITY}:{st}"]["marital_units"]["couple"] for st in SCREEN_STATES]
    together = all(
        u["medicaid_ltss_spouses_requesting_or_receiving_institutional_services_in_same_facility"]["2026-07"] is True and u["medicaid_ltss_spouses_months_in_same_institutional_facility"]["2026-07"] > 0
        for u in couple_unit
    )
    income_check = r.piece_b["checks"]["4_income_default_plausible"]
    amount = {b: one([float(v["monthly_benefit"]) for k, v in r.benefit.items() if k[3] == b], f"the {b} benefit") for b in (SIX_QUARTERS, FULL)}
    counted = {k: true(v["passes_if_counted_as_income"]) for k, v in r.benefit.items()}
    as_needy = {k: v["pathway_if_counted_as_income"] == "INSTITUTIONAL_MEDICALLY_NEEDY" for k, v in r.benefit.items()}
    passing = [k for k, ok in now.items() if ok]
    small, big = f"${whole(amount[SIX_QUARTERS])}", f"${whole(amount[FULL])}"
    middle = {st: now["single_250_300", st, "applicant"] for st in SCREEN_STATES}
    mid = f"${whole(income['single_250_300'])}"
    return {
        f"among our constructed cases, a single {whole(age)}-year-old in a nursing facility with {mid} a month of Social Security passes in {names(s for s in SCREEN_STATES if middle[s])} and fails in {names(s for s in SCREEN_STATES if not middle[s])}.": in_facility
        and all(r.alone(c, st) for c in (*SINGLES, LOW_COST) for st in SCREEN_STATES if (c, st, "applicant") in r.screen),
        "The run failed an income check we had set in advance: too many people had no unearned income, such as Social Security or a pension, once interest and dividends were set aside.": income_check["passes"] is False
        and income_check["income_default_weighted_share_zero_raw"] >= 0.15
        and 1_000 <= income_check["income_default_weighted_median_monthly_raw"] <= 4_000,
        f"So we report results for {['eight', 'nine', 'ten'][len({c for c, _, _ in r.screen} - {LOW_COST}) - 8]} constructed household types for July 2026,": None,
        f"For a single applicant, {names(s for s in SCREEN_STATES if limit[s] == limit['TX'])} set a special income limit of ${whole(limit['TX'])} a month, three times the SSI federal benefit rate.": None,
        f"Delaware sets one of ${whole(limit['DE'])}, two and a half times that rate, and disregards ${whole(ignored)} of income first.": abs(limit["TX"] / 3 - limit["DE"] / 2.5) < 0.5 and all(income[c] == float(at(c, st)["countable_income"]) for c in income for st in ("TX", "WA")),
        f"All three states cap a single applicant's resources at ${whole(room)},": None,
        "and none of our applicants has a qualified income trust.": not any("qit" in name or "trust" in name for k in r.screen for name in r.inputs[f"{k[0]}:{k[1]}"]["people"][k[2]]),
        f"Texas and Delaware cap home equity at ${whole(one([cap['TX'], cap['DE']], 'the lower equity limit'))}, and Washington at ${whole(cap['WA'])}.": None,
        grid(["Household", *(STATE_NAMES[st] for st in SCREEN_STATES)], [[label, *(cell(c, st) for st in SCREEN_STATES)] for label, c in rows.items()]): None,
        f"Single applicants, all {whole(age)}, have ${whole(income['single_modest'])} a month of Social Security and ${whole(saved)} saved, ${whole(positive(room - saved, 'the room under the limit'))} under the resource limit, unless the row says otherwise.": all(float(v["resources_tested"]) == saved and float(v["resource_gap"]) == room - saved for v in plain)
        and all(income[c] == income["single_modest"] for c in SINGLES if c not in ("single_250_300", "single_above_300")),
        "Couples with a spouse of 58 or 63 get the same result, so one row covers both types.": all(at("couple_spouse_58", st)[k] == at("couple_spouse_63", st)[k] for st in SCREEN_STATES for k in ("passes", "resource_gap", "resource_threshold"))
        and all(r.given(f"couple_spouse_{a}", st, "spouse", "age") == a for a in (58, 63) for st in SCREEN_STATES),
        f"In those couples, the {whole(from_couples('applicant', 'age'))}-year-old applicant has ${whole(one([income[c] for c in COUPLES], 'the income'))} a month and the spouse earns ${whole(wages)} a year.": None,
        f"The couple holds ${whole(held)}, as it did when care began, and the spouse lives in their ${whole(home)} home, which all three states exempt.": from_couples("applicant", "medicaid_ltss_couple_countable_resources_at_first_institutionalization") == held
        and all(couple(st, "resources_tested") == held and true(at(c, st)["equity_exception"]) and true(at(c, st)["equity_eligible"]) for c in COUPLES for st in SCREEN_STATES),
        f"Texas and Delaware let the spouse keep ${whole(share)}, the federal minimum allowance, and the applicant ${whole(top - share)}, so the couple's ${whole(held)} exceeds that ${whole(top)} threshold by ${whole(over)}.": held - top == over
        and share > held / 2,  # else the allowance is half of what they hold, not the minimum
        f"Washington sets a state minimum of ${whole(wa_share)} for the spouse, so the same couple passes its ${whole(wa_top)} threshold with ${whole(spare)} to spare.": wa_top - held == spare and wa_top - wa_share == top - share,
        f"Washington also lets the ${whole(income['single_above_300'])} applicant qualify as medically needy while their cost of care, which we set at ${whole(care['single_above_300'])} a month, exceeds that income.": now["single_above_300", "WA", "applicant"] and care["single_above_300"] > income["single_above_300"],
        f"At a cost of ${whole(care[LOW_COST])} a month, they would fail by ${whole(short)}.": not now[LOW_COST, "WA", "applicant"],
        "In our ninth type, two 85-year-old spouses in the same facility both pass in all three states, on one joint budget in Texas and Delaware and on two individual budgets in Washington.": together
        and all(now[k] and r.given(*k, "age") == 85 for k in both)
        and [r.screen[k]["unit_size"] for k in both] == ["2", "2", "2", "2", "1", "1"],
        f"Counting both halves, H.R. 4289's levy on a spouse who would otherwise earn ${whole(wages)} comes to ${whole(one([levy[c, H] for c in COUPLES], 'the levy'))} a year, and ARC's to ${whole(levy['couple_spouse_58', A])} for a 58-year-old spouse and nothing for a 63-year-old.": levy["couple_spouse_63", A] == 0,
        "every result stays the same under either levy, because the spouse's wages fall outside the applicant's income test.": all(true(v["screen_unchanged"]) for v in r.levies.values()),
        "so with other inputs fixed, every result would hold with a benefit.": all(true(v["passes_with_235h_disregard"]) == now[k[:3]] for k, v in r.benefit.items()),
        f"If a state counted ARC's {big} a month to each applicant as income, every Texas and Delaware applicant who now passes would fail, while every Washington applicant who now passes would keep passing, as medically needy.": all(counted[*k, FULL] == (k[1] == "WA") and (k[1] != "WA" or as_needy[*k, FULL]) for k in passing),
        f"ARC's {big}, and six-fortieths of it, {small}": None,
        f"We keep the illustrative benefits, ARC's {big} and six-fortieths of it, in 2025 dollars.": None,
        f"ARC's rate at cutoffs {min(CUTOFFS.values())} to {max(CUTOFFS.values())}": None,
        f"The six-quarter benefit comes to six-fortieths of {big}, or {small} a month.": amount[FULL] * 6 / 40 == amount[SIX_QUARTERS],
        f"If a state counted it as income, only the Texas applicant with {mid} would newly fail, and the Washington applicant with {mid} would keep passing, as medically needy.": [k for k in passing if not counted[*k, SIX_QUARTERS]] == [("single_250_300", "TX", "applicant")]
        and as_needy["single_250_300", "WA", "applicant", SIX_QUARTERS],
        f"If a state counted one month's saved {small} as a resource, every unmarried applicant who now passes would fail, since ${whole(saved)} plus {small} exceeds the ${whole(room)} limit.": saved + amount[SIX_QUARTERS] > room
        and not any(true(r.benefit[*k, SIX_QUARTERS]["passes_if_one_month_saved_counted_as_resource"]) for k in passing if k[0].startswith("single")),
    }  # fmt: skip


def out_of_pocket(r: Results) -> dict[str, bool | None]:
    def rise(case: str, st: str, name: str) -> float:
        return positive(r.moop[case, st][name], f"{case}'s {name} in {st}")

    def fall(case: str, st: str, name: str) -> float:
        return positive(-float(r.moop[case, st][name]), f"the fall in {case}'s {name} in {st}")

    southern = lambda f, case, name: "$" + whole(one([f(case, st, name) for st in ("TX", "DE")], f"{case}'s {name}"))  # noqa: E731
    alike = lambda f, case, name: one([f(case, st, name) for st in MOOP_STATES], f"{case}'s {name}")  # noqa: E731
    value = lambda case, st, name: float(r.moop[case, st][name])  # noqa: E731
    payment = {c: alike(rise, c, "wish_annual") / 12 for c in (MID, HIGH, SNAP, HUD, BOTH)}
    income = {c: one([sum(r.given(c, st, "applicant", k) for k in ("social_security_retirement", "taxable_private_pension_income")) for st in MOOP_STATES], f"{c}'s income") for c in (MID, HIGH)}  # fmt: skip
    paid = {SIX_QUARTERS: payment[SNAP], FULL: one([payment[c] for c in (MID, HIGH, HUD, BOTH)], "the full payment")}
    need(all(float(v["monthly_benefit"]) == paid[k[3]] for k, v in r.benefit.items()), "the household runs and the out-of-pocket runs use other benefits")
    small, big = (f"${whole(paid[b])}" for b in (SIX_QUARTERS, FULL))
    itemizes = lambda c, when: all(true(r.moop[c, st][f"{when}_itemizes"]) for st in MOOP_STATES)  # noqa: E731
    itemize = all(itemizes(c, when) for c in (MID, HIGH) for when in ("base", "ref"))
    labels = {
        f"Retiree, ${whole(income[MID])} income, itemizes": MID,
        f"Retiree, ${whole(income[HIGH])} income, itemizes": HIGH,
        f"Retiree on SNAP, {small} payment": SNAP,
        f"Retiree on SNAP with a voucher, {big} payment": HUD,
        "Couple, spouse pays ARC's levy": BOTH,
    }
    lost = {(c, st): 100 * rise(c, st, "incremental_moop_clawback") / rise(c, st, "oop_savings") for c in labels.values() for st in MOOP_STATES}
    covered = alike(rise, HUD, "moop_reduction")
    # Each family's loss, with any levy in force on both sides, is these four changes and nothing else.
    explained = {
        (c, st): abs(value(c, st, "cut_fed_income_tax_change") + value(c, st, "cut_state_income_tax_change") - value(c, st, "cut_snap_change") - value(c, st, "cut_hud_assistance_change") - value(c, st, "incremental_moop_clawback")) < 1
        for c in labels.values()
        for st in MOOP_STATES
    }
    housed = {c: one([r.inputs[f"{c}:{st}"]["spm_units"]["spm_unit"]["receives_housing_assistance"]["2026"] for st in MOOP_STATES], f"{c}'s voucher") for c in labels.values()}
    yearly = 12 * payment[HUD]
    wages = one([r.given(BOTH, st, "spouse", "employment_income") for st in MOOP_STATES], "the spouse's wages")
    ages = {r.given(c, st, "applicant", "age") for c in (MID, HIGH, SNAP, HUD) for st in MOOP_STATES}
    deducted = rise(MID, "TX", "base_fed_med_deduction") - rise(MID, "TX", "ref_fed_med_deduction")
    return {
        "Families who use it to cut out-of-pocket care spending would deduct less for medical care.": all(itemizes(c, "base") for c in (MID, HIGH, BOTH))
        and all(value(c, st, "ref_fed_med_deduction") < value(c, st, "base_fed_med_deduction") for c in labels.values() for st in MOOP_STATES),
        f"They would lose {min(lost.values()):.0f}% to {max(lost.values()):.0f}% of their saving on care to higher income taxes, lower SNAP food benefits and higher rent in assisted housing.": all(explained.values())
        and all(
            value(c, st, "cut_fed_income_tax_change") > 0 for c in (MID, HIGH, BOTH) for st in MOOP_STATES
        )
        and all(value(c, st, "cut_snap_change") < 0 for c in (SNAP, HUD) for st in MOOP_STATES)
        and all(value(HUD, st, "ref_tenant_rent") > value(HUD, st, "base_tenant_rent") for st in MOOP_STATES),
        "Each family cuts its unreimbursed care spending by the full payment, or by all it spends if that's less.": all(
            math.isclose(value(c, st, "moop_reduction"), min(value(c, st, "wish_annual"), value(c, st, "baseline_moop")), abs_tol=0.01) for c in labels.values() for st in MOOP_STATES
        ),
        grid(["Household", *(STATE_NAMES[st] for st in MOOP_STATES)], [[label, *(f"{lost[c, st]:.1f}%" for st in MOOP_STATES)] for label, c in labels.items()]): itemize,
        "The four retirees, each single and 78, live in separate households.": ages == {78.0} and all(r.alone(c, st) for c in (MID, HIGH, SNAP, HUD) for st in MOOP_STATES),
        f"The retiree on SNAP without a voucher receives a {small} monthly payment, and the other three {big}.": all(there == (c == HUD) for c, there in housed.items())
        and all((value(c, st, "base_snap") > 0) == (c in (SNAP, HUD)) for c in labels.values() for st in MOOP_STATES),
        f"In the couple, ARC's levy on a 58-year-old spouse who would earn ${whole(wages)} before the levy comes to ${whole(alike(rise, BOTH, 'arc_surcharge'))} a year, both halves included, with or without the payment.": alike(rise, LEVY_ONLY, "arc_surcharge") == alike(rise, BOTH, "arc_surcharge")
        and all(r.given(BOTH, st, "spouse", "age") == 58 for st in MOOP_STATES),
        "The couple loses its share of the cut only to income taxes.": all(
            explained[BOTH, st] and value(BOTH, st, k) == 0 for st in MOOP_STATES for k in ("cut_snap_change", "cut_hud_assistance_change")
        ),
        f"the itemizing retiree with ${whole(income[MID])} would deduct ${whole(positive(deducted, 'the fall in the deduction'))} less in medical expenses and owe ${whole(rise(MID, 'TX', 'cut_fed_income_tax_change'))} more federal income tax in Texas.": itemize,
        f"The retiree on SNAP without a voucher would use the {small} payment to cut out-of-pocket costs by ${whole(alike(rise, SNAP, 'moop_reduction'))} a year, and SNAP would fall by {southern(fall, SNAP, 'snap_change')} in Texas and Delaware.": None,
        f"New Jersey pays at least $95 a month, so that household would keep ${whole(rise(SNAP, 'NJ', 'ref_snap'))} a year of SNAP there.": rise(SNAP, "NJ", "ref_snap") == 12 * 95,
        f"The retiree with a housing voucher and {big} a month would use ${whole(covered)} of the ${whole(yearly)} in payments to cover all out-of-pocket costs.": all(value(HUD, st, "remaining_moop") == 0 for st in MOOP_STATES),
        f"In Texas and Delaware, that retiree's SNAP would fall by {southern(fall, HUD, 'snap_change')}.": None,
        f"Their share of rent would rise from {southern(rise, HUD, 'base_tenant_rent')} to {southern(rise, HUD, 'ref_tenant_rent')} a year,": value(HUD, "TX", "ref_tenant_rent") > value(HUD, "TX", "base_tenant_rent"),
        f"Counting only the ${whole(covered)} of care costs the payments cover, resources under the Supplemental Poverty Measure would rise by {southern(rise, HUD, 'spm_net_income_change')}.": None,
        f"We don't model what the household does with the other ${whole(positive(yearly - covered, 'the rest of the payments'))}.": None,
    }  # fmt: skip


def squash(text: str) -> str:
    """One space between words, tables without their padding, and marks where a paragraph (¶¶), table row or list item (¶) starts, a line is indented (¶>) or a heading runs on."""
    text = re.sub(r"(?m)^(#.*)\n(?!\s*\n)", r"\1 ¶ ", re.sub(r"(?m)^[ \t]+(?=\S)", "¶> ", text).strip())  # a heading's end, an indent
    text = re.sub(r"(?m)^\|(\s*:?-{3,}:?\s*\|)+$", lambda m: "|" + "---|" * (m[0].count("|") - 1), text)
    return re.sub(r"\s+", " ", re.sub(r"\n(?=\||\d\. )", " ¶ ", re.sub(r"\n\s*\n", " ¶¶ ", text)))


def exactly(phrase: str) -> re.Pattern:
    """The phrase, not run together with a longer number: "$300" isn't in "$3,000" or "$300,000"."""
    return re.compile(r"(?<![\d.,])" * phrase[0].isdigit() + re.escape(phrase) + r"(?!\d|[.,]\d)" * phrase[-1].isdigit())


def marker(statement: str) -> str:
    """What stands for a statement in the reviewed text: its first words, without their numbers."""
    return "[" + re.sub(r"[\d,.]*\d", "#", " ".join(statement.split(" ¶ ")[0].split(" ")[:10])) + " …]"


def skeleton(text: str, wanted: list[str]) -> tuple[str, list[str]]:
    """The text with each statement cut down to its marker, and the statements that aren't in it exactly once."""
    text, spans, missing = squash(text), [], []
    marks = [marker(s) for s in map(squash, wanted)]
    if len(set(marks)) < len(marks):
        raise ResultsError(f"two statements start alike, so they could trade places: {[m for m in marks if marks.count(m) > 1]}")
    for statement in map(squash, wanted):
        found = [m.span() for m in exactly(statement).finditer(text)]
        if len(found) != 1 or any(a < found[0][1] and found[0][0] < b for a, b, _ in spans):
            missing.append(statement)
        else:
            spans.append((*found[0], statement))
    parts, last = [], 0
    for a, b, statement in sorted(spans):
        parts += [text[last:a], marker(statement)]
        last = b
    return "".join([*parts, text[last:]]), missing


def lines_of(text: str) -> list[str]:
    """A squashed text, a sentence to a line."""
    return re.split(r"(?<=[a-z0-9%)…\]][.:?\]]) (?=[A-Z\[])| (?=¶+ )", squash(text))


def check(text: str, wanted: list[str], reviewed: str) -> tuple[list[str], list[str]]:
    """Statements the text doesn't hold exactly once, and where the rest differs from the reviewed text."""
    rest, missing = skeleton(text, wanted)
    if rest == squash(reviewed):
        return missing, []
    changes = difflib.unified_diff(lines_of(reviewed), lines_of(rest), n=0, lineterm="")
    return missing, [c for c in changes if not c.startswith(("---", "+++", "@@"))] or ["the text's spacing or line order"]


def problems(results: Path, summary: str, reviewed: str) -> dict[str, list[str]]:
    """Everything wrong with the summary, by kind. ``reviewed`` is the whole reviewed file."""
    note, reviewed = reviewed.split("\n\n", 1)
    try:
        found = Results(results)
        for name in ("policyengine_us_commit", "dataset_sha256_checked"):
            need(found.meta[H][name] in note, f"docs/summary-reviewed-text.txt was checked against another {name} than {found.meta[H][name]}")
        said = statements(found)
    except (ResultsError, KeyError, ValueError) as problem:
        return {"NOT checked: the results are incomplete or contradict the summary": [repr(problem)]}
    missing, changed = check(summary, list(said), reviewed)
    found = {
        "The summary should say, once": missing,
        "No longer true of the results": [s for s, holds in said.items() if holds is not None and not holds],
        "Differs from the reviewed text (- reviewed, + summary)": changed,
    }
    return {kind: lines for kind, lines in found.items() if lines}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--summary", type=Path, default=ROOT / "docs" / "brookings-ltss-summary.md")
    args = parser.parse_args()
    found = problems(args.results, args.summary.read_text(), REVIEWED_FILE.read_text())
    for kind, lines in found.items():
        print(f"{kind} ({len(lines)}):", *[f"  {line}" for line in lines], sep="\n")
    print("The summary does NOT match." if found else "The summary matches the results and the reviewed text.")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
