"""Check docs/brookings-ltss-summary.md against the results, sentence by sentence.

``statements`` writes every sentence and table that reports a result, headings
included, from the results files. The summary must hold each one word for word,
and what it says in words ("about four-fifths", "only the Texas applicant")
must be true of the results. A result with the wrong sign, a missing or repeated
row, or a scenario run with other settings than its label stops the check.

docs/summary-facts.txt lists the phrases whose numbers come from somewhere else
(the bills, ARC's report, section numbers), as checked by hand. A number that
neither list covers fails, so a new figure can't enter the summary unchecked.
The check can't tell whether a sentence without a result in it is true.

Usage: uv run python scripts/check_summary_figures.py [--results results] [--summary FILE]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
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
GROUPS = {"decile": {"negative income", *map(str, range(1, 11))}, "head_age": AGES, "worker_age": AGES}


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
        for name in ("decile", "state", "head_age", "worker_age"):
            for k in (H, A):
                rows = table(fin / k / f"by_{name}.csv")
                first = next(iter(rows[0]))
                groups = GROUPS.get(name, {r[first] for r in rows})
                need(len(groups) == (51 if name == "state" else len(groups)), f"{k}'s states aren't the 50 and DC")
                found = keyed(rows, (first,), {(g,) for g in groups}, f"{k}'s by_{name}.csv")
                self.by[name, k] = {g: {c: float(v) for c, v in r.items() if c != first and v} for (g,), r in found.items()}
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

    def given(self, case: str, st: str, who: str, name: str) -> float:
        """An input the household was built with."""
        (value,) = self.inputs[f"{case}:{st}"]["people"][who][name].values()
        return float(value)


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
    return "\n".join([line(heading), "|---|", *map(line, rows)])


def offsets(n: dict) -> float:
    return 1 + n["group_net_income"] / n["surcharge_total"]


def statements(r: Results) -> dict[str, bool]:
    """Every sentence and table in the summary that reports a result, and whether its words are true of the results."""
    return {**financing(r), **eligibility(r), **out_of_pocket(r)}


def financing(r: Results) -> dict[str, bool]:
    B, n, main = 1e9, r.nation, [r.nation[k] for k in COLUMNS]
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
        f"Figures as of 23 December 2026, from policyengine-us {us}": True,
        f"We ran our estimates with policyengine-us {us} and policyengine-core {core}, and the national runs on `{file}`, revision `{revision}`.": True,
        f"workers and employers would each have paid {pct(one([bill['employee'], bill['employer']], 'the halves'), 1)} of covered wages, with no wage cap, and the self-employed {pct(bill['self_employment'], 1)} of self-employment income.": True,
        f"so we charge each {pct(one([arc['employee'], arc['employer']], 'the halves'), 2)} and the self-employed {pct(arc['self_employment'], 2)}.": True,
        f"We estimate that employers, workers and the self-employed would pay ${n[H]['surcharge_total'] / B:.1f} billion in 2026 under H.R. 4289's levy, and ${levies[0] / B:.0f} billion to ${levies[-1] / B:.0f} billion under ARC's rate, depending on the age cutoff we use for ARC's exemption.": levies == sorted(levies),
        "If employers cut wages to hold their federal payroll costs fixed, as we assume, household net income would fall by about four-fifths of each levy.": all(0.78 < -x["group_net_income"] / x["surcharge_total"] < 0.82 for x in n.values()),
        "Employers would save on existing payroll taxes as they cut wages, and households would owe less in existing taxes and receive slightly more in benefits.": all(
            x["group_federal_income_tax"] > 0 and t > 0 and 0 < b < 0.02 * x["surcharge_total"] for x, t, b in zip(main, taxes, benefits, strict=True)
        ),
        f"We estimate that H.R. 4289's levy would average {dollars(dec[H]['10'][levy])} per worker in the top decile of household income, against {dollars(dec[H]['1'][levy])} in the bottom decile.": True,
        f"In our main ARC case we exempt workers {age} and older, so ARC's levy on workers 65 and older comes to nothing.": age <= 65 and workers[A]["65+"]["surcharge_total"] == 0,
        f"H.R. 4289's levy on them would average {dollars(workers[H]['65+'][levy])} per worker, employer half included.": True,
        "We ran all five cutoffs and show three below.": [r.meta[k]["exempt_age"] for k in COLUMNS] == [None, 59, 62, 63, None],
        f"For a single main case we exempt workers {age} and older, the lower of the two year-end 2026 cutoffs and the one in our household examples.": True,
        grid(["$ billions, 2026", *map(column, COLUMNS)], [[label, *cells] for label, cells in zip(labels, money, strict=True)] + [["Offsets as a share of the levy", *(f"{offsets(x):.1%}" for x in main)]]): all(
            x["group_wages"] < 0 and t > 0 and b > 0 and x["group_federal_income_tax"] > 0 for x, t, b in zip(main, taxes, benefits, strict=True)
        ),
        "Rows from wages to benefits sum to the change in household net income, up to rounding.": all(
            abs(parts(x) - x["group_net_income"]) < 5e6 and abs(x["group_health_costs"]) + abs(x["group_other_market_income"]) < 5e6 for x in main
        ),
        "Employers cut wages by less than their share of the levy, since they save on existing payroll taxes as wages fall.": all(0 < -x["group_wages"] < x["surcharge_employer"] for x in main),
        "The fall in federal income tax alone equals about a tenth of each levy.": all(0.09 < x["group_federal_income_tax"] / x["surcharge_total"] < 0.115 for x in main),
        grid(
            ["Income decile", "H.R. 4289 levy", "H.R. 4289 net cost", "ARC levy", "ARC net cost"],
            [[d, *(whole(positive(dec[k][d][c], f"decile {d}'s {c}")) for k in (H, A) for c in (levy, cost))] for d in map(str, range(1, 11))],
        ): True,
        "For each decile, we divide its whole levy, employer half included, and its fall in household net income by all its workers.": all(
            math.isclose(g[levy], sum(g[f"surcharge_{p}"] for p in bill) / g["workers"], rel_tol=1e-9) and math.isclose(g[cost], -g["g_net_income"] / g["workers"], rel_tol=1e-9) for k in (H, A) for g in dec[k].values()
        ),
        f"In the ARC columns, we exempt workers {age} and older but keep them in the count.": all(dec[A][d]["workers"] == dec[H][d]["workers"] > dec[A][d]["liable_workers"] for d in dec[A]),
        f"by each worker's age in the population file, we estimate that the levy would average {dollars(workers[H]['45-54'][levy])} a year for workers aged 45 to 54 under H.R. 4289 and {dollars(workers[A]['45-54'][levy])} under ARC's rate.": True,
        f"With the {age} cutoff, we estimate that households headed by someone 65 or older would still bear {dollars(heads[A]['65+'][cost])} per worker in net cost under ARC's rate, through younger workers in those households.": heads[A]["65+"]["surcharge_total"] > 0,
        f"By state, we estimate that net cost per worker would run from {dollars(states[H][ends[H][0]][cost])} in {low} to {dollars(states[H][ends[H][1]][cost])} in {high} under H.R. 4289's levy.": True,
        f"Under ARC's rate, it would run from {dollars(states[A][ends[A][0]][cost])} to {dollars(states[A][ends[A][1]][cost])} in the same places.": ends[A] == ends[H],
    }  # fmt: skip


def eligibility(r: Results) -> dict[str, bool]:
    singles = {k: v for k, v in r.screen.items() if k[0] in SINGLES}
    now = {k: true(v["passes"]) for k, v in r.screen.items()}
    at = lambda case, st="TX": r.screen[case, st, "applicant"]  # noqa: E731
    number = lambda text: float(re.search(r"\$([\d,]+)", text)[1].replace(",", ""))  # noqa: E731
    income = {c: r.given(c, "TX", "applicant", "medicaid_ltss_reported_gross_unearned_income") for c in [*SINGLES, *COUPLES]}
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
        need(ok == (gap >= 0), f"{case} in {st} doesn't pass or fail on its {which}")
        need(all(true(x[f"{other}_eligible"]) for other in ("income", "resource", "equity") if other != which), f"{case} in {st} fails another test than its {which}")
        return f"{'Passes' if ok else 'Fails'}, ${whole(abs(gap))} {'under' if ok else 'over'}"

    homes = {c: one([float(at(c, st)["home_equity"]) for st in SCREEN_STATES], f"{c}'s home") for c in ("single_home_900k", "single_home_1250k")}
    rows = {f"Single, ${whole(income[c])} income": c for c in ("single_modest", "single_250_300", "single_above_300")}
    rows |= {f"Single, ${whole(float(at('single_resources_12k')['resources_tested']))} saved": "single_resources_12k"}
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

    income_check = r.piece_b["checks"]["4_income_default_plausible"]
    amount = {b: one([float(v["monthly_benefit"]) for k, v in r.benefit.items() if k[3] == b], f"the {b} benefit") for b in (SIX_QUARTERS, FULL)}
    counted = {k: true(v["passes_if_counted_as_income"]) for k, v in r.benefit.items()}
    as_needy = {k: v["pathway_if_counted_as_income"] == "INSTITUTIONAL_MEDICALLY_NEEDY" for k, v in r.benefit.items()}
    passing = [k for k, ok in now.items() if ok]
    small, big = f"${whole(amount[SIX_QUARTERS])}", f"${whole(amount[FULL])}"
    middle = {st: now["single_250_300", st, "applicant"] for st in SCREEN_STATES}
    mid = f"${whole(income['single_250_300'])}"
    return {
        f"among our constructed cases, a single {whole(age)}-year-old in a nursing facility with {mid} a month of Social Security passes in {names(s for s in SCREEN_STATES if middle[s])} and fails in {names(s for s in SCREEN_STATES if not middle[s])}.": True,
        "The run failed an income check we had set in advance: too many people had no unearned income, such as Social Security or a pension, once interest and dividends were set aside.": income_check["passes"] is False
        and income_check["income_default_weighted_share_zero_raw"] >= 0.15
        and 1_000 <= income_check["income_default_weighted_median_monthly_raw"] <= 4_000,
        "So we report results for nine constructed household types for July 2026,": len({c for c, _, _ in r.screen} - {LOW_COST}) == 9,
        f"For a single applicant, {names(s for s in SCREEN_STATES if limit[s] == limit['TX'])} set a special income limit of ${whole(limit['TX'])} a month, three times the SSI federal benefit rate.": True,
        f"Delaware sets one of ${whole(limit['DE'])}, two and a half times that rate, and disregards ${whole(ignored)} of income first.": abs(limit["TX"] / 3 - limit["DE"] / 2.5) < 0.5 and all(income[c] == float(at(c, st)["countable_income"]) for c in income for st in ("TX", "WA")),
        f"All three states cap a single applicant's resources at ${whole(room)},": True,
        f"Texas and Delaware cap home equity at ${whole(one([cap['TX'], cap['DE']], 'the lower equity limit'))}, and Washington at ${whole(cap['WA'])}.": True,
        grid(["Household", *(STATE_NAMES[st] for st in SCREEN_STATES)], [[label, *(cell(c, st) for st in SCREEN_STATES)] for label, c in rows.items()]): True,
        f"Single applicants, all {whole(age)}, have ${whole(income['single_modest'])} a month of Social Security and ${whole(saved)} saved, ${whole(positive(room - saved, 'the room under the limit'))} under the resource limit, unless the row says otherwise.": all(float(v["resources_tested"]) == saved and float(v["resource_gap"]) == room - saved for v in plain)
        and all(income[c] == income["single_modest"] for c in SINGLES if c not in ("single_250_300", "single_above_300")),
        "Couples with a spouse of 58 or 63 get the same result, so one row covers both types.": all(at("couple_spouse_58", st)[k] == at("couple_spouse_63", st)[k] for st in SCREEN_STATES for k in ("passes", "resource_gap", "resource_threshold"))
        and all(r.given(f"couple_spouse_{a}", st, "spouse", "age") == a for a in (58, 63) for st in SCREEN_STATES),
        f"In those couples, the {whole(from_couples('applicant', 'age'))}-year-old applicant has ${whole(one([income[c] for c in COUPLES], 'the income'))} a month and the spouse earns ${whole(wages)} a year.": True,
        f"The couple holds ${whole(held)}, as it did when care began, and the spouse lives in their ${whole(home)} home, which all three states exempt.": from_couples("applicant", "medicaid_ltss_couple_countable_resources_at_first_institutionalization") == held
        and all(couple(st, "resources_tested") == held and true(at(c, st)["equity_exception"]) and true(at(c, st)["equity_eligible"]) for c in COUPLES for st in SCREEN_STATES),
        f"Texas and Delaware let the spouse keep ${whole(share)}, the federal minimum allowance, and the applicant ${whole(top - share)}, so the couple's ${whole(held)} exceeds that ${whole(top)} threshold by ${whole(over)}.": held - top == over,
        f"Washington sets a state minimum of ${whole(wa_share)} for the spouse, so the same couple passes its ${whole(wa_top)} threshold with ${whole(spare)} to spare.": wa_top - held == spare and wa_top - wa_share == top - share,
        f"Washington also lets the ${whole(income['single_above_300'])} applicant qualify as medically needy while their cost of care, which we set at ${whole(care['single_above_300'])} a month, exceeds that income.": now["single_above_300", "WA", "applicant"] and care["single_above_300"] > income["single_above_300"],
        f"At a cost of ${whole(care[LOW_COST])} a month, they would fail by ${whole(short)}.": not now[LOW_COST, "WA", "applicant"],
        "In our ninth type, two 85-year-old spouses in the same facility both pass in all three states, on one joint budget in Texas and Delaware and on two individual budgets in Washington.": all(now[k] and r.given(*k, "age") == 85 for k in both)
        and [r.screen[k]["unit_size"] for k in both] == ["2", "2", "2", "2", "1", "1"],
        f"Counting both halves, H.R. 4289's levy on a spouse who would otherwise earn ${whole(wages)} comes to ${whole(one([levy[c, H] for c in COUPLES], 'the levy'))} a year, and ARC's to ${whole(levy['couple_spouse_58', A])} for a 58-year-old spouse and nothing for a 63-year-old.": levy["couple_spouse_63", A] == 0,
        "every result stays the same under either levy, because the spouse's wages fall outside the applicant's income test.": all(true(v["screen_unchanged"]) for v in r.levies.values()),
        "so with other inputs fixed, every result would hold with a benefit.": all(true(v["passes_with_235h_disregard"]) == now[k[:3]] for k, v in r.benefit.items()),
        f"If a state counted ARC's {big} a month to each applicant as income, every Texas and Delaware applicant who now passes would fail, while every Washington applicant who now passes would keep passing, as medically needy.": all(counted[*k, FULL] == (k[1] == "WA") and (k[1] != "WA" or as_needy[*k, FULL]) for k in passing),
        f"The six-quarter benefit comes to six-fortieths of {big}, or {small} a month.": amount[FULL] * 6 / 40 == amount[SIX_QUARTERS],
        f"If a state counted it as income, only the Texas applicant with {mid} would newly fail, and the Washington applicant with {mid} would keep passing, as medically needy.": [k for k in passing if not counted[*k, SIX_QUARTERS]] == [("single_250_300", "TX", "applicant")]
        and as_needy["single_250_300", "WA", "applicant", SIX_QUARTERS],
        f"If a state counted one month's saved {small} as a resource, every unmarried applicant who now passes would fail, since ${whole(saved)} plus {small} exceeds the ${whole(room)} limit.": saved + amount[SIX_QUARTERS] > room
        and not any(true(r.benefit[*k, SIX_QUARTERS]["passes_if_one_month_saved_counted_as_resource"]) for k in passing if k[0].startswith("single")),
    }  # fmt: skip


def out_of_pocket(r: Results) -> dict[str, bool]:
    def rise(case: str, st: str, name: str) -> float:
        return positive(r.moop[case, st][name], f"{case}'s {name} in {st}")

    def fall(case: str, st: str, name: str) -> float:
        return positive(-float(r.moop[case, st][name]), f"the fall in {case}'s {name} in {st}")

    southern = lambda f, case, name: "$" + whole(one([f(case, st, name) for st in ("TX", "DE")], f"{case}'s {name}"))  # noqa: E731
    alike = lambda f, case, name: one([f(case, st, name) for st in MOOP_STATES], f"{case}'s {name}")  # noqa: E731
    value = lambda case, st, name: float(r.moop[case, st][name])  # noqa: E731
    payment = {c: alike(rise, c, "wish_annual") / 12 for c in (MID, HIGH, SNAP, HUD, BOTH)}
    income = {c: one([sum(r.given(c, st, "applicant", k) for k in ("social_security_retirement", "taxable_private_pension_income")) for st in MOOP_STATES], f"{c}'s income") for c in (MID, HIGH)}  # fmt: skip
    small, big = (f"${whole(x)}" for x in (payment[SNAP], one([payment[c] for c in (MID, HIGH, HUD, BOTH)], "the full payment")))
    labels = {
        f"Retiree, ${whole(income[MID])} income, itemizes": MID,
        f"Retiree, ${whole(income[HIGH])} income, itemizes": HIGH,
        f"Retiree on SNAP, {small} payment": SNAP,
        f"Retiree on SNAP with a voucher, {big} payment": HUD,
        "Couple, spouse pays ARC's levy": BOTH,
    }
    lost = {(c, st): 100 * rise(c, st, "incremental_moop_clawback") / rise(c, st, "oop_savings") for c in labels.values() for st in MOOP_STATES}
    covered = alike(rise, HUD, "moop_reduction")
    yearly = 12 * payment[HUD]
    wages = one([r.given(BOTH, st, "spouse", "employment_income") for st in MOOP_STATES], "the spouse's wages")
    ages = {r.given(c, st, "applicant", "age") for c in (MID, HIGH, SNAP, HUD) for st in MOOP_STATES}
    deducted = rise(MID, "TX", "base_fed_med_deduction") - rise(MID, "TX", "ref_fed_med_deduction")
    return {
        f"They would lose {min(lost.values()):.0f}% to {max(lost.values()):.0f}% of their saving on care to higher income taxes, lower SNAP food benefits and higher rent in assisted housing.": all(
            value(c, st, "fed_income_tax_change") > 0 for c in (MID, HIGH, BOTH) for st in MOOP_STATES
        )
        and all(value(c, st, "snap_change") < 0 for c in (SNAP, HUD) for st in MOOP_STATES)
        and all(value(HUD, st, "ref_tenant_rent") > value(HUD, st, "base_tenant_rent") for st in MOOP_STATES),
        "Each family cuts its unreimbursed care spending by the full payment, or by all it spends if that's less.": all(
            math.isclose(value(c, st, "moop_reduction"), min(value(c, st, "wish_annual"), value(c, st, "baseline_moop")), abs_tol=0.01) for c in labels.values() for st in MOOP_STATES
        ),
        grid(["Household", *(STATE_NAMES[st] for st in MOOP_STATES)], [[label, *(f"{lost[c, st]:.1f}%" for st in MOOP_STATES)] for label, c in labels.items()]): True,
        "The four retirees, each single and 78, live in separate households.": ages == {78.0},
        f"The retiree on SNAP without a voucher receives a {small} monthly payment, and the other three {big}.": True,
        f"In the couple, ARC's levy on a 58-year-old spouse who would earn ${whole(wages)} before the levy comes to ${whole(alike(rise, BOTH, 'arc_surcharge'))} a year, both halves included, with or without the payment.": alike(rise, LEVY_ONLY, "arc_surcharge") == alike(rise, BOTH, "arc_surcharge")
        and all(r.given(BOTH, st, "spouse", "age") == 58 for st in MOOP_STATES),
        "The couple loses its share of the cut only to income taxes.": all(value(BOTH, st, k) == 0 for st in MOOP_STATES for k in ("snap_change", "hud_assistance_change")),
        f"the itemizing retiree with ${whole(income[MID])} would deduct ${whole(positive(deducted, 'the fall in the deduction'))} less in medical expenses and owe ${whole(rise(MID, 'TX', 'fed_income_tax_change'))} more federal income tax in Texas.": True,
        f"The retiree on SNAP without a voucher would use the {small} payment to cut out-of-pocket costs by ${whole(alike(rise, SNAP, 'moop_reduction'))} a year, and SNAP would fall by {southern(fall, SNAP, 'snap_change')} in Texas and Delaware.": True,
        f"New Jersey pays at least $95 a month, so that household would keep ${whole(rise(SNAP, 'NJ', 'ref_snap'))} a year of SNAP there.": rise(SNAP, "NJ", "ref_snap") == 12 * 95,
        f"The retiree with a housing voucher and {big} a month would use ${whole(covered)} of the ${whole(yearly)} in payments to cover all out-of-pocket costs.": all(value(HUD, st, "remaining_moop") == 0 for st in MOOP_STATES),
        f"In Texas and Delaware, that retiree's SNAP would fall by {southern(fall, HUD, 'snap_change')}.": True,
        f"Their share of rent would rise from {southern(rise, HUD, 'base_tenant_rent')} to {southern(rise, HUD, 'ref_tenant_rent')} a year,": value(HUD, "TX", "ref_tenant_rent") > value(HUD, "TX", "base_tenant_rent"),
        f"Counting only the ${whole(covered)} of care costs the payments cover, resources under the Supplemental Poverty Measure would rise by {southern(rise, HUD, 'spm_net_income_change')}.": True,
        f"We don't model what the household does with the other ${whole(positive(yearly - covered, 'the rest of the payments'))}.": True,
    }  # fmt: skip


# Numbers that don't come from the results: bill text, ARC's report, chosen inputs, dates and section numbers,
# one phrase to a line, as the reviewed summary of 3 December 2026 gives them. Check a source before changing one.
FACTS_FILE = ROOT / "docs" / "summary-facts.txt"


def squash(text: str) -> str:
    """One space between words, and tables without their padding or their rulers' dashes."""
    return re.sub(r"\s+", " ", re.sub(r"(?m)^\|[\s:|-]+\|$", "|---|", text))


def exactly(phrase: str) -> re.Pattern:
    """The phrase, not run together with a longer number: "$300" isn't in "$3,000" or "$300,000"."""
    return re.compile(r"(?<![\d.,])" * phrase[0].isdigit() + re.escape(phrase) + r"(?!\d|[.,]\d)" * phrase[-1].isdigit())


def uncovered(text: str, phrases: list[str]) -> list[str]:
    """Numbers in squashed text that lie in none of the phrases, each with a few words around it."""
    spans = [m.span() for p in phrases for m in exactly(squash(p)).finditer(text)]
    numbers = [m for m in re.finditer(r"\d[\d,.]*", text) if not any(a <= m.start() < b for a, b in spans)]
    return [text[max(0, m.start() - 45) : m.end() + 30] for m in numbers]


def check(text: str, wanted: list[str], facts: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Statements the text lacks, facts it no longer states, and numbers neither list covers."""
    text = squash(text)
    missing = [p for p in wanted if not exactly(squash(p)).search(text)]
    stale = [p for p in facts if not exactly(squash(p)).search(text)]
    return missing, stale, uncovered(text, [*wanted, *facts])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--summary", type=Path, default=ROOT / "docs" / "brookings-ltss-summary.md")
    args = parser.parse_args()
    try:
        said = statements(Results(args.results))
    except (ResultsError, KeyError, ValueError) as problem:
        print(f"NOT checked. The results are incomplete or contradict the summary: {problem!r}")
        return 1
    facts = [line for line in FACTS_FILE.read_text().splitlines() if line and not line.startswith("#")]
    missing, stale, loose = check(args.summary.read_text(), list(said), facts)
    wrong = [sentence for sentence, holds in said.items() if not holds]
    for title, lines in {
        "The summary should say": missing,
        "No longer true of the results": wrong,
        "Listed as a fact, but not in the summary": stale,
        "Numbers nothing covers": loose,
    }.items():
        if lines:
            print(f"{title} ({len(lines)}):", *[f"  {line}" for line in lines], sep="\n")
    ok = not (missing or stale or loose or wrong)
    print(f"{len(said)} statements, {len(facts)} facts: {'all check' if ok else 'NOT all check'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
