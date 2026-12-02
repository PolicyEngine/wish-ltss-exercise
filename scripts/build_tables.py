"""Build results/TABLES.md from the scenario and household outputs.

Reads only the aggregate files the run scripts write. Scenarios missing
from results/financing are left out of the tables and named at the top.

Usage: uv run python scripts/build_tables.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from wish_ltss.scenarios import LEVIES

RESULTS = Path("results")
SCENARIOS = ["hr4289", "arc", "arc_exempt_61", "arc_all_workers"]
DETAILED = ["hr4289", "arc"]
B = 1e9

# ARC/Oliver Wyman/GCG, Appendix B.1, tax contributions in $ billions.
# Rows are program years starting 31 July: "2025" runs to 30 June 2026.
ARC_B1 = {2025: 184.0, 2026: 195.0}
# ARC's appendix says a row's year "represents July 31, 2025 through June 30,
# 2026" (for 2025), which doesn't fix how a row splits across calendar years.
# Read as July-to-June years, calendar 2026 is half of each row; read as years
# starting 31 July, it is seven twelfths of the 2025 row and five of the 2026 row.
ARC_CALENDAR_2026 = {
    "half of each row (rows as July-to-June years)": 0.5 * ARC_B1[2025] + 0.5 * ARC_B1[2026],
    "7/12 of the 2025 row and 5/12 of the 2026 row (rows as years from 31 July)": (
        7 / 12 * ARC_B1[2025] + 5 / 12 * ARC_B1[2026]
    ),
}
ARC_RATE = 0.017

GROUP_LABELS = {
    "g_wages": "Wages (pass-through)",
    "g_employee_surcharge": "Employee surcharge",
    "g_self_employment_surcharge": "Self-employment surcharge",
    "g_existing_payroll_taxes": "Existing payroll taxes",
    "g_federal_income_tax": "Federal income tax",
    "g_premium_tax_credit": "Premium tax credit",
    "g_state_local_income_tax": "State and local income tax",
    "g_other_market_income": "Other market income",
    "g_benefits": "Benefits",
    "g_health_costs": "Health costs",
    "g_unexplained": "Unexplained",
}


def table(headers, rows, align=None) -> str:
    align = align or ["l"] + ["r"] * (len(headers) - 1)
    marks = {"l": "---", "r": "---:"}
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(marks[a] for a in align) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def billions(x) -> str:
    return f"{x / B:,.2f}"


def dollars(x) -> str:
    return "–" if pd.isna(x) else f"{x:,.0f}"


def millions(x) -> str:
    return f"{x / 1e6:,.1f}"


def load(name):
    folder = RESULTS / "financing" / name
    if not (folder / "meta.json").exists():
        return None
    read = lambda f: pd.read_csv(folder / f, index_col=0)  # noqa: E731
    return {
        "meta": json.loads((folder / "meta.json").read_text()),
        "decile": read("by_decile.csv"),
        "state": read("by_state.csv"),
        "head_age": read("by_head_age.csv"),
        "worker_age": read("by_worker_age.csv"),
        "leaves": pd.read_csv(folder / "leaves.csv", index_col=0)["change"],
        "single_age": read("bases_by_single_age.csv"),
    }


DECILE_ORDER = ["negative income"] + [str(d) for d in range(1, 11)]
AGE_ORDER = ["under 25", "25-34", "35-44", "45-54", "55-60", "61", "62-64", "65+"]


def ordered(frame, order):
    frame = frame.copy()
    frame.index = frame.index.astype(str)
    return frame.reindex([k for k in order if k in frame.index])


def national_section(runs) -> str:
    names = list(runs)
    n = {k: runs[k]["meta"]["national"] for k in names}
    rows = [
        ["Rates (employee / employer / self-employment)"]
        + [
            "{employee:.2%} / {employer:.2%} / {self_employment:.2%}".format(**runs[k]["meta"]["rates"])
            for k in names
        ],
        ["Exempt from age"]
        + [str(runs[k]["meta"]["exempt_age"] or "nobody") for k in names],
        ["**Surcharge, $B**"] + [""] * len(names),
        ["  Employee"] + [billions(n[k]["surcharge_employee"]) for k in names],
        ["  Employer"] + [billions(n[k]["surcharge_employer"]) for k in names],
        ["  Self-employment"] + [billions(n[k]["surcharge_self_employment"]) for k in names],
        ["  Total"] + [billions(n[k]["surcharge_total"]) for k in names],
        ["**Household net income, change, $B**"] + [billions(n[k]["group_net_income"]) for k in names],
    ]
    for key, label in GROUP_LABELS.items():
        rows.append([f"  {label}"] + [billions(n[k][f"group_{key[2:]}"]) for k in names])
    rows += [
        ["Workers, millions"] + [millions(n[k]["workers"]) for k in names],
        ["Liable workers, millions"] + [millions(n[k]["liable_workers"]) for k in names],
        ["Surcharge per worker, $"] + [dollars(n[k]["surcharge_total"] / n[k]["workers"]) for k in names],
        ["Net burden per worker, $"]
        + [dollars(-n[k]["group_net_income"] / n[k]["workers"]) for k in names],
        ["Surcharge per liable worker, $"]
        + [dollars(n[k]["surcharge_total"] / n[k]["liable_workers"]) for k in names],
    ]
    return (
        "## National totals, 2026\n\n"
        "Household net income terms are signed as they move net income: a negative "
        "number lowers it. Net burden is the fall in household net income. The employer "
        "surcharge reaches households through wages, so it appears in the wages line, "
        "not as its own term.\n\n"
        + table(["", *[LEVIES[k].label for k in names]], rows)
    )


def breakdown_detail(run, key, order, title) -> str:
    frame = ordered(run[key], order)
    headers = [
        title,
        "Households (m)",
        "Surcharge $B",
        "Wages $B",
        "Employee surcharge $B",
        "Self-emp. surcharge $B",
        "Existing payroll $B",
        "Federal income tax $B",
        "PTC $B",
        "State/local $B",
        "Benefits $B",
        "Other $B",
        "Net burden $B",
        "Surcharge / worker $",
        "Net burden / worker $",
        "Net burden / household $",
    ]
    rows = []
    for index, r in frame.iterrows():
        other = r["g_other_market_income"] + r["g_health_costs"] + r["g_unexplained"]
        rows.append(
            [
                index,
                millions(r["households"]),
                billions(r["surcharge_total"]),
                billions(r["g_wages"]),
                billions(r["g_employee_surcharge"]),
                billions(r["g_self_employment_surcharge"]),
                billions(r["g_existing_payroll_taxes"]),
                billions(r["g_federal_income_tax"]),
                billions(r["g_premium_tax_credit"]),
                billions(r["g_state_local_income_tax"]),
                billions(r["g_benefits"]),
                billions(other),
                billions(r["net_burden"]),
                dollars(r["surcharge_per_worker"]),
                dollars(r["net_burden_per_worker"]),
                dollars(r["net_burden_per_household"]),
            ]
        )
    return table(headers, rows)


def breakdown_side_by_side(runs, key, order, title) -> str:
    names = list(runs)
    frames = {k: ordered(runs[k][key], order) for k in names}
    index = frames[names[0]].index
    headers = [title]
    for k in names:
        headers += [f"{k}: surcharge / worker $", f"{k}: net burden / worker $"]
    rows = []
    for i in index:
        row = [i]
        for k in names:
            r = frames[k].loc[i]
            row += [dollars(r["surcharge_per_worker"]), dollars(r["net_burden_per_worker"])]
        rows.append(row)
    return table(headers, rows)


def worker_age_section(runs) -> str:
    names = list(runs)
    frames = {k: ordered(runs[k]["worker_age"], AGE_ORDER) for k in names}
    headers = ["Worker's age", "Workers (m)"]
    for k in names:
        headers += [f"{k}: surcharge $B", f"{k}: per worker $", f"{k}: wage change / worker $"]
    rows = []
    for i in frames[names[0]].index:
        row = [i, millions(frames[names[0]].loc[i, "workers"])]
        for k in names:
            r = frames[k].loc[i]
            row += [
                billions(r["surcharge_total"]),
                dollars(r["surcharge_per_worker"]),
                dollars(r["wage_change_per_worker"]),
            ]
        rows.append(row)
    return (
        "### By the worker's own age\n\n"
        "People with wages or self-employment income, by their own age, so the "
        "exemption shows where it falls. The wage change is the pass-through of the "
        "employer half.\n\n" + table(headers, rows)
    )


RESIDUAL_EXCLUDED = {
    "market:employment_income",
    "tax:employee_medicare_tax",
    "tax:self_employment_medicare_tax",
    "tax:income_tax_before_refundable_credits",
    "tax:flat_tax",
    "refundable:income_tax_refundable_credits_in_force",
    "net_income",
}


def residual_section(run) -> str:
    n = run["meta"]["national"]
    leaves = run["leaves"]
    named = (
        n["change_employment_income"]
        - n["change_employee_medicare_tax"]
        - n["change_self_employment_medicare_tax"]
        - n["change_income_tax"]
    )
    residual = n["change_household_net_income"] - named
    rest = leaves[[k for k in leaves.index if k not in RESIDUAL_EXCLUDED]]
    big = rest[rest.abs() >= 0.01 * B].sort_values(key=lambda s: -s.abs())
    small = rest.drop(big.index).sum()
    rows = [[name, billions(value)] for name, value in big.items()]
    rows.append([f"{len(rest) - len(big)} other leaves, each under $0.01B", billions(small)])
    rows.append(["**Sum of these leaves**", f"**{billions(rest.sum())}**"])
    # Leaves are already signed as they move household net income (a tax cut
    # is positive), so the federal leaves add as they are.
    federal_leaves = (
        leaves.get("tax:income_tax_before_refundable_credits", 0)
        + leaves.get("tax:flat_tax", 0)
        + leaves.get("refundable:income_tax_refundable_credits_in_force", 0)
    )
    lead = table(
        ["Term", "$B"],
        [
            ["Household net income", billions(n["change_household_net_income"])],
            ["Employment income (wage pass-through)", billions(n["change_employment_income"])],
            ["less employee Medicare tax", billions(-n["change_employee_medicare_tax"])],
            ["less self-employment Medicare tax", billions(-n["change_self_employment_medicare_tax"])],
            ["less federal income tax (`income_tax`)", billions(-n["change_income_tax"])],
            ["**Residual**", f"**{billions(residual)}**"],
        ],
    )
    check = residual - rest.sum()
    return (
        "## The residual in household net income (H.R. 4289)\n\n"
        "The 28 November smoke test left about $4.3 billion of the change in household "
        "net income unexplained by wages, the two Medicare taxes and federal income tax. "
        "The run below walks household net income to its leaves and lists every other "
        "leaf's change.\n\n"
        + lead
        + "\n\nThe residual, leaf by leaf (household net income sign: positive comes back "
        "to households):\n\n"
        + table(["Leaf", "$B"], rows)
        + f"\n\nThe residual less the sum of these leaves is {billions(check)} billion "
        "dollars. A nonzero value would come from federal income tax, where `income_tax` "
        "and the leaves household net income uses for it (income tax before refundable "
        "credits, flat tax and refundable credits) could differ; here they differ by "
        f"{billions(-n['change_income_tax'] - federal_leaves)} billion dollars.\n"
    )


def bridge_section(runs) -> str:
    arc = runs.get("arc")
    if arc is None:
        return ""
    b = arc["meta"]["bases"]
    n = arc["meta"]["national"]
    static_all = ARC_RATE * (b["wages_all"] + b["se_all"])
    exempt = ARC_RATE * ((b["wages_all"] - b["wages_liable"]) + (b["se_all"] - b["se_liable"]))
    static_liable = static_all - exempt
    modeled = n["surcharge_total"]
    pass_through = modeled - static_liable
    rows = [
        ["1.70% on every worker's wages and taxable self-employment income, before wages move", billions(static_all)],
        [f"less the exempt cohort (frame age {arc['meta']['exempt_age']} and older)", billions(-exempt)],
        ["= 1.70% on the liable workers' static base", billions(static_liable)],
        ["less the smaller base after the employer half passes through to wages", billions(pass_through)],
        ["**= modeled ARC surcharge, calendar 2026**", f"**{billions(modeled)}**"],
    ]
    for how, value in ARC_CALENDAR_2026.items():
        rows.append([f"ARC B.1, calendar 2026: {how}", f"{value:,.1f}"])
    rows.append(["ARC B.1, 2026 row (31 July 2026 to 30 June 2027, as ARC labels it)", f"{ARC_B1[2026]:,.1f}"])
    for how, value in ARC_CALENDAR_2026.items():
        rows.append([f"**Model less ARC's calendar 2026: {how.split(' (')[0]}**", f"**{modeled / B - value:,.2f}**"])
    rows.append(["Model less ARC's 2026 row", f"{modeled / B - ARC_B1[2026]:,.2f}"])
    if "arc_all_workers" in runs:
        rows.append(
            [
                "Check: the all-worker run's surcharge (illustrative)",
                billions(runs["arc_all_workers"]["meta"]["national"]["surcharge_total"]),
            ]
        )
    single = arc["single_age"]
    single.index = single.index.astype(int)
    base = single["wages"] + single["taxable_self_employment_income"]
    cut_rows = []
    for cutoff in (60, 61, 62, 63, 64):
        liable = base[base.index < cutoff].sum()
        cut_rows.append([f"{cutoff} and older", billions(ARC_RATE * liable), billions(ARC_RATE * base[base.index >= cutoff].sum())])
    return (
        "## Reconciling ARC's base\n\n"
        "ARC's contribution line is the new levy alone, so the comparison is with the "
        "surcharge. ARC labels a row's year as running from 31 July to the next 30 June "
        "(\"2025 represents July 31, 2025 through June 30, 2026\"), which leaves open how a "
        "row splits across calendar years, so calendar 2026 is shown both ways. ARC exempts "
        "people older than 60 at the start "
        "(30 July 2025); in 2026 that cohort is about 62 and older, which is the headline "
        "cutoff here. The model doesn't advance the frame's ages from 2024 (no one's age "
        "differs between the two years), so the frame's ages stand in for 2026 ages (see "
        "the README).\n\n"
        + table(["Step", "$B"], rows)
        + "\n\nStatic surcharge (1.70% before wages move) by exemption cutoff, from the "
        "baseline bases by single year of frame age:\n\n"
        + table(["Exempt", "Static surcharge on the rest $B", "Exempt cohort's base × 1.70% $B"], cut_rows)
        + "\n\nWhatever gap remains after these steps is not explained here. Candidates: "
        "ARC's wage projection and covered-earnings definition, coverage the model may "
        "treat differently (public-sector, railroad and §1402 earnings), and the frame's "
        "wage totals.\n"
    )


def households_section() -> str:
    folder = RESULTS / "households"
    if not (folder / "screen.csv").exists():
        return ""
    screen = pd.read_csv(folder / "screen.csv")
    levies = pd.read_csv(folder / "levies.csv")
    benefit = pd.read_csv(folder / "benefit_235h.csv")
    out = ["## Household examples, July 2026\n"]
    out.append(
        "Every case is a counterfactual: the applicant has been in a nursing facility for "
        "30 or more consecutive days (`INSTITUTIONAL`). Every input is in "
        "`results/households/inputs.json`. Gaps are threshold less value: negative fails.\n"
    )
    for state in ("TX", "DE", "WA"):
        rows = []
        for _, r in screen[screen.state == state].iterrows():
            rows.append(
                [
                    r["case"],
                    r["applicant"],
                    r["pathway"],
                    int(r["unit_size"]),
                    dollars(r["countable_income"]),
                    r["income_threshold"],
                    dollars(r["income_gap"]),
                    dollars(r["resources_tested"]),
                    dollars(r["resource_threshold"]),
                    dollars(r["resource_gap"]),
                    dollars(r["home_equity"]),
                    dollars(r["equity_limit"]),
                    "exempt (spouse at home)" if r["equity_exception"] else dollars(r["equity_gap"]),
                    "**yes**" if r["passes"] else "no",
                ]
            )
        out.append(f"### {state}\n")
        out.append(
            table(
                [
                    "Case",
                    "Applicant",
                    "Pathway",
                    "Unit",
                    "Income $/mo",
                    "Income threshold",
                    "Income gap $",
                    "Resources tested $",
                    "Resource threshold $",
                    "Resource gap $",
                    "Home equity $",
                    "Equity limit $",
                    "Equity gap $",
                    "Passes",
                ],
                rows,
            )
            + "\n"
        )
    rows = []
    for _, r in levies.iterrows():
        surcharge = r["surcharge_employee"] + r["surcharge_employer"] + r["surcharge_self_employment"]
        rows.append(
            [
                r["case"],
                r["state"],
                r["scenario"],
                r["earners"],
                dollars(surcharge),
                dollars(r["wage_change"]),
                dollars(r["federal_income_tax_change"]),
                dollars(r["household_net_income_change"]),
                "yes" if r["screen_unchanged"] else "**no**",
            ]
        )
    out.append("### What each household pays in 2026\n")
    out.append(
        "Annual 2026 dollars, with the employer half passed through to wages. Households "
        "with no earner pay nothing.\n\n"
        + table(
            [
                "Case",
                "State",
                "Scenario",
                "Earners",
                "Surcharge $",
                "Wage change $",
                "Federal income tax change $",
                "Net income change $",
                "Screen unchanged",
            ],
            rows,
        )
        + "\n"
    )
    rows = []
    for _, r in benefit.iterrows():
        rows.append(
            [
                r["case"],
                r["state"],
                r["applicant"],
                r["benefit"],
                dollars(r["monthly_benefit"]),
                "yes" if r["passes_with_235h_disregard"] else "no",
                "yes" if r["passes_if_counted_as_income"] else "no",
                r["pathway_if_counted_as_income"],
                "yes" if r["passes_if_one_month_saved_counted_as_resource"] else "no",
            ]
        )
    out.append("### Hypothetical WISH benefit and the §235(h) disregard\n")
    out.append(
        "Hypothetical: no one can be paid before vesting. Section 235(h) disregards the "
        "benefit for Medicaid eligibility, so with the disregard the screen reads the same "
        "inputs as without a benefit. The other columns show what counting it would do. "
        "Benefit taxation is left out.\n\n"
        + table(
            [
                "Case",
                "State",
                "Applicant",
                "Benefit",
                "$/mo",
                "Passes with disregard",
                "Passes if counted as income",
                "Pathway if counted as income",
                "Passes if a month saved counts as a resource",
            ],
            rows,
        )
        + "\n"
    )
    return "\n".join(out)


def main() -> int:
    runs = {k: v for k in SCENARIOS if (v := load(k)) is not None}
    missing = [k for k in SCENARIOS if k not in runs]
    parts = ["# Results\n"]
    if runs:
        first = next(iter(runs.values()))["meta"]
        parts.append(
            f"policyengine-us {first['versions']['policyengine-us']} "
            f"(commit `{first['policyengine_us_commit'][:8]}`), policyengine-core "
            f"{first['versions']['policyengine-core']}, dataset `{first['dataset']}` "
            f"(SHA-256 `{first['dataset_sha256_checked'][:8]}…`), year {first['year']}. "
            "Weighted aggregates only. Built by `scripts/build_tables.py`.\n"
        )
    if missing:
        parts.append(f"Not yet run: {', '.join(missing)}.\n")
    if runs:
        parts.append(national_section(runs))
        for key, order, title, heading in (
            ("decile", DECILE_ORDER, "Baseline income decile", "By baseline household income decile"),
            ("head_age", AGE_ORDER, "Head's age", "By the household head's age"),
            ("state", None, "State", "By state"),
        ):
            parts.append(f"\n## {heading}\n")
            if key == "decile":
                parts.append(
                    "Households are ranked by baseline (current-law) income in every scenario, "
                    "so the deciles hold the same households throughout.\n"
                )
            some = next(iter(runs.values()))[key]
            order = order or sorted(some.index.astype(str))
            parts.append(breakdown_side_by_side(runs, key, order, title) + "\n")
            for name in DETAILED:
                if name in runs:
                    parts.append(f"\n### {LEVIES[name].label}: offsets\n")
                    parts.append(breakdown_detail(runs[name], key, order, title) + "\n")
        parts.append("\n" + worker_age_section(runs) + "\n")
        if "hr4289" in runs:
            parts.append("\n" + residual_section(runs["hr4289"]))
        parts.append("\n" + bridge_section(runs))
    parts.append("\n" + households_section())
    (RESULTS / "TABLES.md").write_text("\n".join(parts))
    print(f"wrote {RESULTS / 'TABLES.md'}; scenarios {list(runs)}; missing {missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
