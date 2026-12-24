"""Build results/TABLES.md from the scenario and household outputs.

Reads only the aggregate files the run scripts write. Scenarios other than
hr4289 missing from results/financing are left out of the tables and named at
the top. Without hr4289 the script stops.

Usage: uv run python scripts/build_tables.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

import direct_totals
import summarize_population
from wish_ltss import pins, population
from wish_ltss.scenarios import LEVIES

RESULTS = Path("results")
SCENARIOS = [
    "hr4289",
    "arc_exempt_59",
    "arc_exempt_60",
    "arc_exempt_61",
    "arc_exempt_62",
    "arc_exempt_63",
    "arc_all_workers",
]
DETAILED = ["hr4289", "arc_exempt_59", "arc_exempt_60", "arc_exempt_62"]
B = 1e9

# ARC/Oliver Wyman/GCG, Appendix B.1, tax contributions in $ billions.
# Rows reflect mid-year timing ("2025 represents July 31, 2025 through
# June 30, 2026", leaving 1-30 July unclear).
ARC_B1 = {2025: 184.0, 2026: 195.0}
ARC_CALENDAR_2026 = {
    "approximate half-year interpolation (0.5 * 2025 + 0.5 * 2026 rows)": (
        0.5 * ARC_B1[2025] + 0.5 * ARC_B1[2026]
    ),
    "approximate 7/12-5/12 interpolation (7/12 * 2025 + 5/12 * 2026 rows)": (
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
    "g_premium_tax_credit": "Premium tax credit (PTC)",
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


def check_sources(metas: dict[str, dict]) -> None:
    """Fail unless every result came from the pinned engine, data file and year.

    The page prints one engine and data line for everything on it.
    """
    expected = {
        "versions": {
            "policyengine-us": pins.POLICYENGINE_US_VERSION,
            "policyengine-core": pins.POLICYENGINE_CORE_VERSION,
        },
        "policyengine_us_commit": pins.POLICYENGINE_US_COMMIT,
        "year": pins.YEAR,
    }
    for name, meta in metas.items():
        wanted = dict(expected)
        if name in SCENARIOS:  # the household cases don't read the data file
            wanted["dataset_sha256_checked"] = pins.DATASET_SHA256
            if meta.get("slices", {}).get("striped") is not False:
                raise RuntimeError(f"{name} isn't an ordinary scenario run: its slices are {meta.get('slices')}")
        for key, value in wanted.items():
            if meta.get(key) != value:
                raise RuntimeError(f"{name} has {key} {meta.get(key)}, but the pin is {value}")


def check_package(report: dict) -> None:
    """Fail unless verify_pins.py found the installed engine and the pinned commit identical."""
    versions = {
        "policyengine-us": pins.POLICYENGINE_US_VERSION,
        "policyengine-core": pins.POLICYENGINE_CORE_VERSION,
    }
    if report["versions"] != versions or report["policyengine_us_commit"] != pins.POLICYENGINE_US_COMMIT:
        raise RuntimeError("results/pins.json covers other versions")
    if report["package_matches_commit"] is not True:
        raise RuntimeError("the installed engine doesn't match its pinned commit")


def check_scenarios(metas: dict[str, dict]) -> None:
    """Fail unless each run used the cutoff and rates its label promises."""
    for name, meta in metas.items():
        if (meta["scenario"], {key: meta[key] for key in ("rates", "exempt_age")}) != (name, LEVIES[name].settings):
            raise RuntimeError(f"{name} ran as {meta['scenario']}, exempting {meta['exempt_age']}, at {meta['rates']}")


def check_household_levies(households: dict, moop: dict) -> None:
    """Fail unless the household runs charged the levies the page names, in the screen's month."""
    for name, meta, levies in (("households", households, ("hr4289", "arc_exempt_62")), ("moop_offsets", moop, ("arc_exempt_62",))):
        if meta["levies"] != {k: LEVIES[k].settings for k in levies}:
            raise RuntimeError(f"{name} charged {meta['levies']}")
    if households["month"] != population.MONTH:
        raise RuntimeError(f"the household screen ran for {households['month']}")


def check_breakdowns(name: str, run: dict) -> None:
    """Fail unless each breakdown adds up to the scenario's national levy."""
    for key in ("decile", "state", "head_age", "worker_age"):
        gap = run[key]["surcharge_total"].sum() - run["meta"]["national"]["surcharge_total"]
        if not abs(gap) < 1:
            raise RuntimeError(f"{name}'s by_{key}.csv is ${gap:,.0f} off its national levy")


def check_second_route(meta: dict, baseline: dict, reform: dict, check: dict) -> None:
    """Fail unless direct_totals.py's two sides agree with this very run, compared again here."""
    again = direct_totals.compare(meta, baseline, reform)
    if again["all_agree"] is not True:
        raise RuntimeError("the second route disagrees with hr4289's totals")
    if check != again:
        raise RuntimeError("results/direct_totals/check.json isn't the comparison of these three files")


def check_population(passes: list[dict], hand: dict, tests: dict, validation: dict) -> None:
    """Fail unless piece B's files come from one run on the pins and its rule lets the results be published.

    The income condition is worked out again from both passes, and the hand checks' and tests' own files
    must give the answers validation.json has. ``tests`` is property_tests.xml as summarize_population.py reads it.
    """
    checks = validation["checks"]
    times = checks["5_done_by_16_december"]["all_timestamps"]
    if hand["finished_utc"] != times["hand_checks"]:
        raise RuntimeError("validation.json covers another run than hand_checks.json")
    if hand["all_match"] is not True:
        raise RuntimeError("a hand check in hand_checks.json doesn't match")
    if tests != checks["2_property_tests_pass"]:
        raise RuntimeError("validation.json covers another run than property_tests.xml")
    for number, meta in enumerate(passes, 1):
        if meta["pass"] != number or meta["dataset_sha256_checked"] != pins.DATASET_SHA256:
            raise RuntimeError(f"pass{number}.json holds pass {meta['pass']} on data file {meta['dataset_sha256_checked']}")
        report = meta["input_checks"].get("screen_default_against_ssi_gross")
        same = (
            times[f"pass{number}"] == meta["finished_utc"]
            and checks["4_income_default_plausible"]["screen_default_against_ssi_gross_by_pass"][str(number)] == report
        )
        if not same:
            raise RuntimeError(f"validation.json covers another run than pass{number}.json")
        checked = hand["passes_checked"][str(number)]
        if (checked["finished_utc"], checked["npz_sha256"]) != (meta["finished_utc"], meta["npz_sha256"]):
            raise RuntimeError(f"hand_checks.json covers another run than pass{number}.json")
        if meta["month"] != population.MONTH:
            raise RuntimeError(f"pass{number}.json is for {meta['month']}")
        found = (meta["versions"], meta["policyengine_us_commit"])
        wanted = {"policyengine-us": pins.POLICYENGINE_US_VERSION, "policyengine-core": pins.POLICYENGINE_CORE_VERSION}
        if found != (wanted, pins.POLICYENGINE_US_COMMIT):
            raise RuntimeError(f"a population pass ran on {found}")
        if not population.income_difference_explained(report):
            raise RuntimeError("losses and rounding don't explain the screen's default income, so piece B can't be published")
    needed = {name[0]: check["passes"] for name, check in checks.items() if name[0] in "0123"}
    if needed != dict.fromkeys("0123", True):
        raise RuntimeError(f"piece B needs checks 0 to 3 to pass before it can be published: {needed}")
    if validation["results_may_be_published"] is not True:
        raise RuntimeError("validation.json says piece B can't be published")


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
        ["Exempt from frame age"]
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
        "not as its own term. \"Workers\" counts people with positive baseline "
        "`payroll_tax_gross_wages` or `taxable_self_employment_income`. H.R. 4289 is modeled "
        "as an approximation over PolicyEngine's frame wages and self-employment income "
        "(without separating pre-1986 state and local employees brought in because H.R. 4289 "
        "§5(a)(4)(C) makes the §3121(u)(2)(C) continuing-employment exception inapplicable, "
        "or railroad compensation under §§3201–3221), distinct from H.R. 2082's §4(b) "
        "Treasury appropriations. ARC's 0.85%/0.85% split and self-employment net-earnings "
        "treatment are modeling assumptions.\n\n"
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
        "People with positive baseline `payroll_tax_gross_wages` or "
        "`taxable_self_employment_income`, grouped by their own frame age so the "
        "exemption appears cleanly. Unlike the household-head age tables above (which carry "
        "household-level net burden and tax/benefit offsets), this table reports each "
        "worker's own surcharge and the wage pass-through of the employer half.\n\n"
        + table(headers, rows)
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
    fed_gap = -n["change_income_tax"] - federal_leaves
    return (
        "## The residual in household net income (H.R. 4289)\n\n"
        f"Wages, the two Medicare taxes and federal income tax leave about ${abs(residual) / B:.1f} billion "
        "of the change in household net income unexplained. "
        "The run below walks household net income to its leaves and lists every other "
        f"leaf's change; all {len(rest)} non-excluded leaves are in `results/financing/hr4289/leaves.csv`.\n\n"
        + lead
        + "\n\nThe residual, leaf by leaf (household net income sign: positive comes back "
        "to households):\n\n"
        + table(["Leaf", "$B"], rows)
        + f"\n\nThe residual (${residual:,.0f}) less the sum of these leaves (${rest.sum():,.0f}) "
        f"is ${check:,.0f} ({billions(check)} billion dollars): specifically, "
        f"`group_unexplained` (${n['group_unexplained']:,.0f}) minus the "
        f"${fed_gap:,.0f} rounding difference between `income_tax` and the federal income-tax "
        "leaves (`income_tax_before_refundable_credits`, `flat_tax`, and "
        "`income_tax_refundable_credits_in_force`).\n"
    )


def _bridge_for(run, cohort_label: str) -> list[list[str]]:
    b = run["meta"]["bases"]
    n = run["meta"]["national"]
    static_all = ARC_RATE * (b["wages_all"] + b["se_all"])
    exempt = ARC_RATE * ((b["wages_all"] - b["wages_liable"]) + (b["se_all"] - b["se_liable"]))
    static_liable = static_all - exempt
    wage_adj = ARC_RATE * (b["wages_reform_liable"] - b["wages_liable"])
    se_adj = ARC_RATE * (b["se_reform_liable"] - b["se_liable"])
    modeled = n["surcharge_total"]
    rows = [
        ["1.70% on every worker's static base, before wages move", billions(static_all)],
        [f"less exempt cohort ({cohort_label})", billions(-exempt)],
        ["= 1.70% on liable workers' static base", billions(static_liable)],
        ["less wage-base reduction after employer pass-through", billions(wage_adj)],
        ["less self-employment net-earnings adjustment", billions(se_adj)],
        [f"**= modeled surcharge ({run['meta']['scenario']})**", f"**{billions(modeled)}**"],
    ]
    for how, value in ARC_CALENDAR_2026.items():
        rows.append([f"Model less ARC B.1 {how.split(' (')[0]} (${value:,.1f}B)", f"{modeled / B - value:,.2f}"])
    rows.append([f"Model less ARC B.1 2026 row (${ARC_B1[2026]:,.1f}B)", f"{modeled / B - ARC_B1[2026]:,.2f}"])
    return rows


def bridge_section(runs) -> str:
    primary = runs.get("arc_exempt_60") or runs.get("arc_exempt_59") or runs.get("arc_exempt_62")
    if primary is None:
        return ""
    lines = [
        "## Reconciling ARC's base\n\n"
        "ARC's contribution line is the new levy alone, so the comparison is with the "
        "surcharge. ARC's projection begins 30 July 2025 and exempts people 61 or older at "
        "the start (§3, i.e., born on or before 30 July 1964). In the pinned dataset "
        "(`populace_us_2024.h5`), nominal period is 2024 and stored `age` equals CPS `A_AGE` "
        "from 2022–2024 source records carried forward unchanged into 2026 "
        "(`share_people_age_differs_2024_2026 = 0`), leaving individual age reference dates "
        "and earnings by birth cohort unresolved. Accordingly, all five ARC exempt runs are "
        "reported in parallel as **fixed frame-age sensitivities**: exact 1 July 2024 "
        "individual ages would require **59+/60+** (someone born 15 July 1964 was 59 on "
        "1 July 2024 and 61 on 30 July 2025), **60+/61+** corresponds to a year-end 2024 "
        "convention, and **62+/63+** corresponds to a year-end 2026 convention.\n\n"
        "ARC Appendix B.1 reports program-year contributions of $184B (2025 row) and $195B "
        "(2026 row), noting \"2025 represents July 31, 2025 through June 30, 2026\" (which "
        "leaves 1–30 July ambiguous). Interpolations for calendar 2026 are approximate "
        "($189.5B at 0.5/0.5; $188.6B at 7/12 and 5/12).\n"
    ]
    for key, heading, cohort in (
        ("arc_exempt_59", "Fixed frame-age sensitivity: frame age 59+ exempt (`arc_exempt_59`)", "frame age 59+"),
        ("arc_exempt_60", "Fixed frame-age sensitivity: frame age 60+ exempt (`arc_exempt_60`)", "frame age 60+"),
        ("arc_exempt_61", "Fixed frame-age sensitivity: frame age 61+ exempt (`arc_exempt_61`)", "frame age 61+"),
        ("arc_exempt_62", "Fixed frame-age sensitivity: frame age 62+ exempt (`arc_exempt_62`)", "frame age 62+"),
        ("arc_exempt_63", "Fixed frame-age sensitivity: frame age 63+ exempt (`arc_exempt_63`)", "frame age 63+"),
    ):
        if key in runs:
            lines.append(f"### {heading}\n")
            lines.append(table(["Step", "$B"], _bridge_for(runs[key], cohort)) + "\n")
    if "arc_all_workers" in runs:
        all_w = runs["arc_all_workers"]["meta"]["national"]["surcharge_total"]
        lines.append(f"Illustrative all-worker surcharge (nobody exempt): **${billions(all_w)}B**.\n")

    single = primary["single_age"]
    single.index = single.index.astype(int)
    base = single["wages"] + single["taxable_self_employment_income"]
    cut_rows = []
    for cutoff in (59, 60, 61, 62, 63, 64):
        liable = base[base.index < cutoff].sum()
        cut_rows.append(
            [
                f"{cutoff} and older",
                billions(ARC_RATE * liable),
                billions(ARC_RATE * base[base.index >= cutoff].sum()),
            ]
        )
    lines.append(
        "Static surcharge (1.70% before wages move) by exemption cutoff, from baseline "
        "bases by single year of frame age:\n\n"
        + table(["Exempt", "Static surcharge on the rest $B", "Exempt cohort's base × 1.70% $B"], cut_rows)
        + "\n\nThe remaining gaps between modeled surcharges and ARC's Appendix B.1 rows "
        "are unexplained here. Candidate sources: unadvanced frame ages from 2024 to 2026 "
        "and unresolved birth-cohort earnings dates, ARC's OASDI Trustees Report wage "
        "projection and covered-earnings definition, the modeled 0.85%/0.85% split and "
        "self-employment treatment, and public-sector / railroad / §1402 coverage differences.\n"
    )
    return "\n".join(lines)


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
        "30 or more consecutive days (`INSTITUTIONAL`). Supplied inputs are recorded in "
        "`results/households/inputs.json`; QIT deposits/opening dates, interest/dividends, "
        "needs-based income, SSI cash income, and IRWE remain at their zero/default screen "
        "settings (see `README.md`). Pathways: `SPECIAL_INCOME` (300% of SSI in TX/WA; 250% "
        "with $20 disregard in DE) and `INSTITUTIONAL_MEDICALLY_NEEDY` (WA only, income less "
        "medical expenses vs assumed cost of care). Gaps are threshold less value: negative fails.\n"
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
        "Annual 2026 dollars, with the employer half passed through to wages. Constructed "
        "July 2026 households carry 2026 ages, so ARC's 61+ at 30 July 2025 exempts 62+ "
        "(the 63-year-old community spouse pays $0; the 58-year-old spouse pays). Households "
        "with no earner pay nothing. `Screen unchanged` is a fixed-input check: monthly "
        "earned income in July 2026 is passed explicitly as `wages_annual / 12` (unaffected by "
        "annual wage pass-through), and only community spouses earn wages, which fall outside "
        "the applicant's separate income budget.\n\n"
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
        "Hypothetical: H.R. 2082 sets retirement age (§235(a)(1), 67 for cohorts turning 62 "
        "after 2021) and requires at least six quarters of coverage from 2026 (§235(c)), so "
        "no one can be paid before vesting. Amounts use ARC's modeled $3,600/month full "
        "benefit (ARC Exhibit 1.1, 2025 dollars, unadjusted) and its 6/40 prorated minimum "
        "($540/month). Under §235(h), the benefit is excluded from income and resources, so "
        "inputs match the no-benefit baseline. The counted-as-income and saved-as-resource "
        "columns are separate one-month sensitivities; in `couple_same_facility`, both "
        "applicants receive the payment ($540 each, adding $1,080 combined if saved). Benefit "
        "taxation is omitted.\n\n"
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


def moop_offsets_section() -> str:
    folder = RESULTS / "moop_offsets"
    if not (folder / "moop_offsets.csv").exists():
        return ""
    df = pd.read_csv(folder / "moop_offsets.csv")
    out = ["## Steady-state beneficiary MOOP-reduction & dual-side interactions (Piece D, 2026)\n"]
    out.append(
        "Constructed steady-state household examples showing cross-program tax and benefit "
        "feedbacks when a hypothetical WISH payment ($3,600/mo = $43,200/yr full; $540/mo = "
        "$6,480/yr 6/40 minimum) reduces qualifying unreimbursed out-of-pocket medical/LTC "
        "expenses (`other_medical_expenses`) by either 100% or 50% of the benefit (capped at "
        "baseline MOOP). Eligibility disregards reflect proposed H.R. 2082 §235(h); award "
        "amounts reflect SNAP (7 CFR 273.9) and HUD (24 CFR 5.609/5.611) income and deduction "
        "rules—including PolicyEngine US's 10% HOTMA HUD medical-expense floor (omitting "
        "phase-in transition relief) and dynamic tenant-paid rent (`pre_subsidy_rent` less "
        "`housing_assistance`) feeding SNAP's shelter deduction. Federal itemized deductions "
        "apply IRC §213's 7.5% AGI floor; potential IRC §86 federal taxation of WISH cash "
        "benefits is omitted. `NJ` is included alongside `TX`, `DE`, and `WA` for its separate "
        "2% gross-income medical-deduction floor (in `itemizing_retiree_middle`, NJ's $75,000 "
        "single-filer pension exclusion leaves $5,000 of taxable pension, below NJ's $10,000 "
        "filing threshold, while `itemizing_retiree_high` and the working-spouse couple show "
        "large NJ state tax clawbacks; Delaware's itemized deductions include medical expenses "
        "above the federal AGI floor, through `medical_expense_deduction`). `Clawback % MOOP` "
        "measures the incremental tax/transfer clawback of the MOOP cut holding any ARC levy "
        "fixed; `SPM net Δ $` reports modeled SPM resource changes counting capped housing "
        "assistance and leaves the disposition of WISH dollars above the MOOP cut ($31,200 in "
        "the voucher case) unmodeled.\n"
    )
    rows = []
    for _, r in df.iterrows():
        rows.append(
            [
                r["case"],
                r["state"],
                f"{int(round(100 * r['oop_offset_share']))}%",
                dollars(r["moop_reduction"]),
                dollars(r["arc_surcharge"]) if r["apply_arc_levy"] else "–",
                dollars(r["fed_income_tax_change"]),
                dollars(r["state_income_tax_change"]),
                dollars(r["snap_change"]),
                dollars(r["hud_assistance_change"]),
                f"{r['tax_benefit_clawback_pct_of_moop']:.1f}%" if r["moop_reduction"] > 0 else "–",
                dollars(r["spm_net_income_change"]),
            ]
        )
    out.append(
        table(
            [
                "Case",
                "State",
                "OOP offset",
                "MOOP cut $",
                "ARC levy $",
                "Fed tax Δ $",
                "State tax Δ $",
                "SNAP Δ $",
                "HUD Δ $",
                "Clawback % MOOP",
                "SPM net Δ $",
            ],
            rows,
        )
        + "\n"
    )
    return "\n".join(out)


def main() -> int:
    runs = {k: v for k in SCENARIOS if (v := load(k)) is not None}
    missing = [k for k in SCENARIOS if k not in runs]
    metas = {name: run["meta"] for name, run in runs.items()}
    for folder in ("households", "moop_offsets"):
        metas[folder] = json.loads((RESULTS / folder / "meta.json").read_text())
    check_sources(metas)
    check_package(json.loads((RESULTS / "pins.json").read_text()))
    if "hr4289" not in runs:
        raise RuntimeError("H.R. 4289's results are missing, so the two routes can't be compared")
    direct = [json.loads((RESULTS / "direct_totals" / f"{f}.json").read_text()) for f in ("baseline", "reform", "check")]
    check_second_route(runs["hr4289"]["meta"], *direct)
    check_scenarios({name: run["meta"] for name, run in runs.items()})
    for name, run in runs.items():
        check_breakdowns(name, run)
    piece_b = {f: json.loads((RESULTS / "population" / f"{f}.json").read_text()) for f in ("pass1", "pass2", "hand_checks", "validation")}
    tests = summarize_population.junit(RESULTS / "population" / "property_tests.xml")
    check_population([piece_b["pass1"], piece_b["pass2"]], piece_b["hand_checks"], tests, piece_b["validation"])
    check_household_levies(metas["households"], metas["moop_offsets"])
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
    moop_md = moop_offsets_section()
    if moop_md:
        parts.append("\n" + moop_md)
    (RESULTS / "TABLES.md").write_text("\n".join(parts))
    print(f"wrote {RESULTS / 'TABLES.md'}; scenarios {list(runs)}; missing {missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
