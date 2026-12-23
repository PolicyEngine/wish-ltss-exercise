"""Check every number in docs/brookings-ltss-summary.md against the results.

``figures`` writes each phrase that quotes a result from the results files, and
the summary must hold it word for word. docs/summary-facts.txt lists the phrases whose
numbers come from somewhere else (the bills, ARC's report, the inputs we chose,
section numbers), as checked by hand. A number that neither list covers fails,
so a new figure can't enter the summary unchecked. ``claims`` checks what the
summary says in words, such as "about four-fifths".

Usage: uv run python scripts/check_summary_figures.py [--results results] [--summary FILE]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE_NAMES = {"TX": "Texas", "DE": "Delaware", "WA": "Washington", "NJ": "New Jersey", "MS": "Mississippi", "DC": "the District of Columbia"}  # fmt: skip
H, A = "hr4289", "arc_exempt_62"  # the two main cases
COLUMNS = [H, "arc_exempt_59", A, "arc_exempt_63", "arc_all_workers"]


def table(path: Path) -> list[dict]:
    with path.open() as handle:
        return list(csv.DictReader(handle))


class Results:
    def __init__(self, folder: Path):
        fin = folder / "financing"
        self.meta = {k: json.loads((fin / k / "meta.json").read_text()) for k in [*COLUMNS, "arc_exempt_60", "arc_exempt_61"]}
        self.validation = json.loads((folder / "population" / "validation.json").read_text())
        self.nation = {k: m["national"] for k, m in self.meta.items()}
        self.by = {}
        for name in ("decile", "state", "head_age", "worker_age"):
            for k in (H, A):
                rows = table(fin / k / f"by_{name}.csv")
                first = next(iter(rows[0]))
                self.by[name, k] = {r[first]: {c: float(v) for c, v in r.items() if c != first and v} for r in rows}
        self.screen = {(r["case"], r["state"], r["applicant"]): r for r in table(folder / "households" / "screen.csv")}
        self.levies = {(r["case"], r["state"], r["scenario"]): r for r in table(folder / "households" / "levies.csv")}
        self.benefit = table(folder / "households" / "benefit_235h.csv")
        self.moop = {(r["case"], r["state"]): r for r in table(folder / "moop_offsets" / "moop_offsets.csv") if float(r["oop_offset_share"]) == 1}


def whole(x: float) -> str:
    return f"{x:,.0f}"


def signed(x: float) -> str:
    return f"{'−' if x < 0 else '+'}{abs(x):,.2f}"


def row(label: str, cells) -> str:
    return "| " + " | ".join([label, *cells]) + " |"


def offsets(n: dict) -> float:
    return 1 + n["group_net_income"] / n["surcharge_total"]


def figures(r: Results) -> list[str]:
    B = 1e9
    n = [r.nation[k] for k in COLUMNS]
    us, core = (r.meta[H]["versions"][p] for p in ("policyengine-us", "policyengine-core"))
    out = [
        f"from policyengine-us {us}",
        f"rules as of policyengine-us {us}",
        f"with policyengine-us {us} and policyengine-core {core}",
        f"would pay ${r.nation[H]['surcharge_total'] / B:.1f} billion in 2026 under H.R. 4289's levy",
        f"${r.nation['arc_exempt_59']['surcharge_total'] / B:.0f} billion to ${r.nation['arc_exempt_63']['surcharge_total'] / B:.0f} billion under ARC's rate",
        row("Total levy", [f"{x['surcharge_total'] / B:.2f}" for x in n]),
        row("Wages", [signed(x["group_wages"] / B) for x in n]),
        row("Worker and self-employment levy", [signed((x["group_employee_surcharge"] + x["group_self_employment_surcharge"]) / B) for x in n]),
        row("Lower federal income tax", [signed(x["group_federal_income_tax"] / B) for x in n]),
        row("Lower payroll and state and local income taxes", [signed((x["group_existing_payroll_taxes"] + x["group_state_local_income_tax"]) / B) for x in n]),
        row("Higher premium tax credit, SNAP and other benefits", [signed((x["group_premium_tax_credit"] + x["group_benefits"]) / B) for x in n]),
        row("Household net income", [signed(x["group_net_income"] / B) for x in n]),
        row("Employer saving on existing payroll taxes", [signed((x["surcharge_employer"] + x["group_wages"]) / B) for x in n]),
        row("Offsets as a share of the levy", [f"{offsets(x):.1%}" for x in n]),
    ]  # fmt: skip
    dec = {k: r.by["decile", k] for k in (H, A)}
    for d in map(str, range(1, 11)):
        out.append(row(d, [whole(dec[k][d][c]) for k in (H, A) for c in ("surcharge_per_worker", "net_burden_per_worker")]))
    age = {k: r.by["worker_age", k] for k in (H, A)}
    per = "surcharge_per_worker"
    out += [
        f"${whole(dec[H]['10'][per])} per worker in the top decile of household income, against ${whole(dec[H]['1'][per])} in the bottom decile",
        f"would average ${whole(age[H]['65+'][per])} per worker, employer half included",
        f"${whole(age[H]['45-54'][per])} a year for workers aged 45 to 54 under H.R. 4289 and ${whole(age[A]['45-54'][per])} under ARC's rate",
        f"headed by someone 65 or older would still bear ${whole(r.by['head_age', A]['65+']['net_burden_per_worker'])} per worker in net cost",
    ]
    state = {k: {s: v["net_burden_per_worker"] for s, v in r.by["state", k].items()} for k in (H, A)}
    low, high = min(state[H], key=state[H].get), max(state[H], key=state[H].get)
    out += [
        f"from ${whole(state[H][low])} in {STATE_NAMES.get(low, low)} to ${whole(state[H][high])} in {STATE_NAMES.get(high, high)} under H.R. 4289's levy",
        f"from ${whole(state[A][low])} to ${whole(state[A][high])} in the same places",
    ]

    def cell(case: str, st: str) -> str:
        x = r.screen[case, st, "applicant"]
        ok = x["passes"] == "True"
        if x["pathway"] == "INSTITUTIONAL_MEDICALLY_NEEDY":
            return "Passes as medically needy" if ok else "Fails as medically needy"
        gaps = {
            "resource": float(x["resource_gap"]),
            "equity": float(x["equity_gap"]) if x["equity_gap"] else None,
            "income": float(x["income_gap"]),
        }
        which = {"single_resources_12k": "resource", "single_home_900k": "equity", "single_home_1250k": "equity"}.get(
            case, "resource" if case.startswith("couple_spouse") else "income"
        )
        gap = gaps[which]
        if ok != (gap >= 0):
            raise RuntimeError(f"{case} in {st} doesn't pass or fail on its {which}")
        return f"{'Passes' if ok else 'Fails'}, ${whole(abs(gap))} {'under' if ok else 'over'}"

    for label, case in {
        "Single, $1,600 income": "single_modest",
        "Single, $2,700 income": "single_250_300",
        "Single, $3,300 income": "single_above_300",
        "Single, $12,000 saved": "single_resources_12k",
        "Single, $900,000 home": "single_home_900k",
        "Single, $1,250,000 home": "single_home_1250k",
        "Couple, spouse at home": "couple_spouse_63",
    }.items():
        out.append(row(label, [cell(case, st) for st in ("TX", "DE", "WA")]))

    limit = {st: re.search(r"\$[\d,]+", r.screen["single_modest", st, "applicant"]["income_threshold"])[0] for st in ("TX", "DE", "WA")}
    cap = {st: "$" + whole(float(r.screen["single_modest", st, "applicant"]["equity_limit"])) for st in ("TX", "DE", "WA")}
    tx, de, wa = (r.screen["couple_spouse_63", st, "applicant"] for st in ("TX", "DE", "WA"))
    dollars = lambda x, k: "$" + whole(abs(float(x[k])))  # noqa: E731
    out += [
        f"special income limit of {limit['TX']} a month",
        f"Delaware sets one of {limit['DE']}",
        f"cap a single applicant's resources at {dollars(r.screen['single_modest', 'TX', 'applicant'], 'resource_threshold')}",
        f"Texas and Delaware cap home equity at {cap['TX']}, and Washington at {cap['WA']}",
        f"let the spouse keep {dollars(tx, 'csra')}, the federal minimum allowance",
        f"exceeds that {dollars(tx, 'resource_threshold')} threshold by {dollars(tx, 'resource_gap')}",
        f"a state minimum of {dollars(wa, 'csra')} for the spouse",
        f"passes its {dollars(wa, 'resource_threshold')} threshold with {dollars(wa, 'resource_gap')} to spare",
        f"they would fail by {dollars(r.screen['single_above_300_low_cost', 'WA', 'applicant'], 'income_gap')}",
    ]
    levy = lambda case, k: sum(float(r.levies[case, "TX", k][f"surcharge_{p}"]) for p in ("employee", "employer", "self_employment"))  # noqa: E731
    out.append(f"comes to ${whole(levy('couple_spouse_58', H))} a year, and ARC's to ${whole(levy('couple_spouse_58', A))} for a 58-year-old spouse")

    homes = {
        "Retiree, $104,000 income, itemizes": "itemizing_retiree_middle",
        "Retiree, $196,000 income, itemizes": "itemizing_retiree_high",
        "Retiree on SNAP, $540 payment": "modest_retiree_snap_min",
        "Retiree on SNAP with a voucher, $3,600 payment": "modest_retiree_snap_hud_full",
        "Couple, spouse pays ARC's levy": "couple_both_in_effect_arc",
    }
    money = lambda case, st, k: abs(float(r.moop[case, st][k]))  # noqa: E731
    lost = {(c, st): 100 * money(c, st, "incremental_moop_clawback") / money(c, st, "oop_savings") for c in homes.values() for st in ("TX", "DE", "WA", "NJ")}
    out += [row(label, [f"{lost[c, st]:.1f}%" for st in ("TX", "DE", "WA", "NJ")]) for label, c in homes.items()]
    mid, snap, hud, couple = (homes[k] for k in list(homes) if "196,000" not in k)
    voucher = r.moop[hud, "TX"]
    out += [
        f"They would lose {min(lost.values()):.0f}% to {max(lost.values()):.0f}% of their saving on care",
        f"comes to ${whole(money(couple, 'TX', 'arc_surcharge'))} a year, both halves included",
        f"would deduct ${whole(money(mid, 'TX', 'base_fed_med_deduction') - money(mid, 'TX', 'ref_fed_med_deduction'))} less in medical expenses and owe ${whole(money(mid, 'TX', 'fed_income_tax_change'))} more federal income tax in Texas",
        f"cut out-of-pocket costs by ${whole(money(snap, 'TX', 'moop_reduction'))} a year, and SNAP would fall by ${whole(money(snap, 'TX', 'snap_change'))} in Texas and Delaware",
        f"would keep ${whole(money(snap, 'NJ', 'ref_snap'))} a year of SNAP there",
        f"would use ${whole(money(hud, 'TX', 'moop_reduction'))} of the ${whole(float(voucher['wish_annual']))} in payments",
        f"that retiree's SNAP would fall by ${whole(money(hud, 'TX', 'snap_change'))}",
        f"rise from ${whole(float(voucher['base_tenant_rent']))} to ${whole(float(voucher['ref_tenant_rent']))} a year",
        f"Counting only the ${whole(money(hud, 'TX', 'moop_reduction'))} of care costs",
        f"would rise by ${whole(money(hud, 'TX', 'spm_net_income_change'))}",
        f"the other ${whole(float(voucher['wish_annual']) - money(hud, 'TX', 'moop_reduction'))}",
    ]
    return out


def claims(r: Results) -> dict[str, bool]:
    """What the summary says in words about the results."""
    n = r.nation
    main = [n[k] for k in COLUMNS]
    passes = {k: v["passes"] == "True" for k, v in r.screen.items()}
    full = [b for b in r.benefit if b["benefit"].startswith("full")]
    part = [b for b in r.benefit if b["benefit"].startswith("6/40")]
    yes = lambda b, k: b[k] == "True"  # noqa: E731
    now = "passes_with_235h_disregard"
    counted = "passes_if_counted_as_income"
    newly = lambda rows: {(b["case"], b["state"]) for b in rows if yes(b, now) and not yes(b, counted)}  # noqa: E731
    needy = lambda rows: all(b["pathway_if_counted_as_income"] == "INSTITUTIONAL_MEDICALLY_NEEDY" for b in rows)  # noqa: E731
    wa_full = [b for b in full if b["state"] == "WA" and yes(b, now)]
    levies_62 = [r.nation[k]["surcharge_total"] for k in ("arc_exempt_59", "arc_exempt_60", "arc_exempt_61", A, "arc_exempt_63")]
    rows_sum = lambda x: sum(v for k, v in x.items() if k.startswith("group_") and k not in ("group_net_income", "group_unexplained", "group_abs_unexplained"))  # noqa: E731
    moop = r.moop
    ownership = r.validation["close_enough"]["ownership"]["gaps"].values()
    return {
        "the answer moves by over 5 points with who owns the assets": any(abs(g[k]) > 0.05 for g in ownership for k in ("resource", "both")),
        "the population screen passes checks 0 to 4": all(c["passes"] is True for k, c in r.validation["checks"].items() if k[0] in "01234"),
        "net income falls by about four-fifths of each levy": all(0.78 < -x["group_net_income"] / x["surcharge_total"] < 0.82 for x in main),
        "the fall in federal income tax is about a tenth of each levy": all(0.09 < x["group_federal_income_tax"] / x["surcharge_total"] < 0.115 for x in main),
        "the levy grows with the cutoff, so 59 and 63 are the ends": levies_62 == sorted(levies_62),
        "rows from wages to benefits sum to net income": all(abs(rows_sum(x) - x["group_net_income"]) < 5e6 for x in main),
        "health costs and other market income don't move": all(abs(x["group_health_costs"]) + abs(x["group_other_market_income"]) < 5e6 for x in main),
        "ARC's levy on workers 65 and older is nothing": r.by["worker_age", A]["65+"]["surcharge_total"] == 0,
        "ARC's lowest and highest states are H.R. 4289's": all(
            f(r.by["state", H], key=lambda s: r.by["state", H][s]["net_burden_per_worker"]) == f(r.by["state", A], key=lambda s: r.by["state", A][s]["net_burden_per_worker"])
            for f in (min, max)
        ),
        "Texas and Washington share an income limit": r.screen["single_modest", "TX", "applicant"]["income_threshold"] == r.screen["single_modest", "WA", "applicant"]["income_threshold"],
        "couples with a spouse of 58 or 63 get the same result": all(
            r.screen["couple_spouse_58", st, "applicant"][k] == r.screen["couple_spouse_63", st, "applicant"][k] for st in ("TX", "DE", "WA") for k in ("passes", "resource_gap", "resource_threshold")
        ),
        "Texas and Delaware give the couple the same allowance and equity cap": all(
            r.screen["couple_spouse_63", "TX", "applicant"][k] == r.screen["couple_spouse_63", "DE", "applicant"][k] for k in ("csra", "resource_threshold", "equity_limit")
        ),
        "every home the couple lives in is exempt": all(r.screen["couple_spouse_63", st, "applicant"]["equity_eligible"] == "True" for st in ("TX", "DE", "WA")),
        "both spouses in one facility pass everywhere": all(passes["couple_same_facility", st, who] for st in ("TX", "DE", "WA") for who in ("applicant", "spouse")),
        "that couple has one budget in Texas and Delaware and two in Washington": [r.screen["couple_same_facility", st, "applicant"]["unit_size"] for st in ("TX", "DE", "WA")] == ["2", "2", "1"],
        "no screen result changes under either levy": all(x["screen_unchanged"] == "True" for x in r.levies.values()),
        "ARC's levy on a 63-year-old spouse is nothing": all(float(r.levies["couple_spouse_63", "TX", A][f"surcharge_{p}"]) == 0 for p in ("employee", "employer")),
        "every result holds with a disregarded benefit": all(yes(b, now) == passes[b["case"], b["state"], b["applicant"]] for b in r.benefit),
        "counting $3,600 fails every Texas and Delaware applicant": all(not yes(b, counted) for b in full if b["state"] != "WA"),
        "counting $3,600 leaves every Washington applicant medically needy": all(yes(b, counted) for b in wa_full) and needy(wa_full),
        "counting $540 newly fails only Texas's $2,700 applicant": newly(part) == {("single_250_300", "TX")},
        "Washington's $2,700 applicant stays, as medically needy": all(yes(b, counted) and needy([b]) for b in part if (b["case"], b["state"]) == ("single_250_300", "WA")),
        "a saved $540 fails every unmarried applicant": all(not yes(b, "passes_if_one_month_saved_counted_as_resource") for b in part if b["case"].startswith("single")),
        "the SNAP retirees' figures are the same in Texas and Delaware": all(
            moop[c, "TX"][k] == moop[c, "DE"][k] for c in ("modest_retiree_snap_min", "modest_retiree_snap_hud_full") for k in ("snap_change", "base_tenant_rent", "ref_tenant_rent", "spm_net_income_change")
        ),
        "the couple loses only to income taxes": all(float(moop["couple_both_in_effect_arc", st][k]) == 0 for st in ("TX", "DE", "WA", "NJ") for k in ("snap_change", "hud_assistance_change")),
    }  # fmt: skip


# Numbers that don't come from the results: bill text, ARC's report, chosen inputs, dates and section numbers,
# one phrase to a line, as the reviewed summary of 3 December 2026 gives them. Check a source before changing one.
FACTS_FILE = ROOT / "docs" / "summary-facts.txt"


def squash(text: str) -> str:
    """One space between words, and tables without their padding."""
    return re.sub(r"\s+", " ", text)


def exactly(phrase: str) -> re.Pattern:
    """The phrase, not run together with a longer number: "$300" isn't in "$3,000" or "$300,000"."""
    return re.compile(r"(?<![\d.,])" * phrase[0].isdigit() + re.escape(phrase) + r"(?!\d|[.,]\d)" * phrase[-1].isdigit())


def check(text: str, wanted: list[str], facts: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Figures the text lacks, facts it no longer states, and numbers neither list covers."""
    text = squash(text)
    missing = [p for p in wanted if not exactly(squash(p)).search(text)]
    stale = [p for p in facts if not exactly(squash(p)).search(text)]
    for phrase in sorted({squash(p) for p in [*wanted, *facts]}, key=len, reverse=True):
        text = exactly(phrase).sub(re.sub(r"\d", "#", phrase).replace("\\", r"\\"), text)
    loose = [text[max(0, m.start() - 45) : m.end() + 30] for m in re.finditer(r"\d[\d,.]*", text)]
    return missing, stale, loose


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--summary", type=Path, default=ROOT / "docs" / "brookings-ltss-summary.md")
    args = parser.parse_args()
    results = Results(args.results)
    wanted = figures(results)
    facts = [line for line in FACTS_FILE.read_text().splitlines() if line and not line.startswith("#")]
    missing, stale, loose = check(args.summary.read_text(), wanted, facts)
    wrong = [claim for claim, holds in claims(results).items() if not holds]
    for title, lines in {
        "The summary should say": missing,
        "No longer true of the results": wrong,
        "Listed as a fact, but not in the summary": stale,
        "Numbers nothing covers": loose,
    }.items():
        if lines:
            print(f"{title} ({len(lines)}):", *[f"  {line}" for line in lines], sep="\n")
    ok = not (missing or stale or loose or wrong)
    print(f"{len(wanted)} figures, {len(claims(results))} claims, {len(facts)} facts: {'all check' if ok else 'NOT all check'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
