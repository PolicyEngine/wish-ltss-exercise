# WISH Act financing and Medicaid LTSS household examples

Pieces A and C of the Brookings LTSS workshop exercise (11 February 2027), built on PolicyEngine US, an open-source microsimulation model of US taxes and benefits.

- **A, financing.** Who would pay the WISH Act's payroll levy in 2026 under two financing designs, by baseline income decile, age and state: the surcharge itself, the net burden after the employer half passes through to wages, and the federal income tax and benefit offsets.
- **C, household examples.** Households in Texas, Delaware and Washington run through PolicyEngine US's monthly Medicaid long-term services and supports (LTSS) financial screen, with every input stated: whether each passes, how far each is from each threshold, what each pays under A, and what a hypothetical WISH benefit would change with and without the §235(h) disregard.

- **B, the population screen.** Everyone 65 or older in the three states' households of the population file, each run through the same screen as if they had entered a nursing facility, under two assumptions about who in the household owns the assets. It is checked against a validation rule written before any of its code.

Results for A and C are in [results/TABLES.md](results/TABLES.md), built from the CSV and JSON files beside it. Piece B's are in [results/population/TABLES.md](results/population/TABLES.md). B validates under its rule, but who in the household owns the assets moves the self-care group's pass rates by 13.5 points, more than the rule's 5, so none of B's population pass rates may be cited ([validation.json](results/population/validation.json)).

## Pins

| What | Pin | Checked by |
|---|---|---|
| policyengine-us | 2.154.3 from PyPI, whose tree matches upstream commit `fa8c98f4cf677f8c560dad449626fa72167ef33e` | `scripts/verify_pins.py` compares every installed file with `git archive` of that commit; `results/pins.json` |
| policyengine-core | 3.38.0 | `importlib.metadata`, in every run |
| Population file | `hf://datasets/policyengine/populace-us/populace_us_2024.h5@populace-us-2024-spm-20260909`, SHA-256 `6496cc4393d4d3c6574f76eca231de5898c803b9067645591fd5c4d3e65aee84` | Every financing run hashes the cached file's bytes and checks that the package's default dataset is this one |
| Python | 3.13, locked by `uv.lock` | |

## Running it

```bash
uv sync
uv run python scripts/verify_pins.py
uv run pytest
uv run python scripts/run_financing.py --side baseline --out results/financing/baseline
for s in hr4289 arc arc_exempt_61 arc_all_workers; do
  uv run python scripts/run_financing.py --scenario $s --baseline-from results/financing/baseline --out results/financing/$s
done
uv run python scripts/run_households.py --out results/households
uv run python scripts/build_tables.py
```

Each financing run loads the full population file and reads it from the local Hugging Face cache with `HF_HUB_OFFLINE=1`. One process holding both current law's and a reform's household-net-income trees passed 20 GB of memory, even after dropping current law's computed arrays, so current law runs once in its own process. It saves the arrays the scenario runs need, by person and household, to `results/financing/baseline/baseline.npz` (not committed; its SHA-256 is in `baseline.json`). Each scenario then runs in a second process. That process checks the saved file's hash and versions, and checks that its people, households, weights and ages, and its own baseline branch's wages, match the saved arrays, before it computes the reform. After the reform, every household where nobody pays any part of the levy and nobody's wages move must show no change in any leaf of household net income, up to float32 noise; a gap would mean the two processes' current law differ, or the levy reaches someone it shouldn't. `meta.json` records each process's peak memory and the largest gap in each of these checks. The tables take scenario labels from `src/wish_ltss/scenarios.py`; each `meta.json` keeps the label its run had.

## Methods: financing (piece A)

### Scenarios

| Scenario | Employee | Employer | Self-employment | Exempt | Source |
|---|---:|---:|---:|---|---|
| `hr4289` | +0.30% | +0.30% | +0.60% | nobody | H.R. 4289 (117th Congress) §5: new §§3101(c), 3111(c) and 1401(c) |
| `arc` (headline) | +0.85% | +0.85% | +1.70% | frame age 62 and older | ARC/Oliver Wyman/GCG (26 June 2026): a 1.70% contribution rate on uncapped wages or self-employment income, with people "older than age 60 at the start of the program" neither paying nor receiving benefits |
| `arc_exempt_61` | +0.85% | +0.85% | +1.70% | frame age 61 and older | Sensitivity |
| `arc_all_workers` | +0.85% | +0.85% | +1.70% | nobody | Illustrative only: ARC's rate without its exemption |

ARC gives no employer-employee split, so the ARC scenarios split it evenly, as H.R. 4289 does.

**H.R. 4289** is a parameter reform: it raises the employee and employer Medicare rates by 0.3 points and the self-employment Medicare rate by 0.6 points. The bill's levy has the Medicare hospital insurance tax's reach: wages as defined in §3121(a), federal, state and local employment through §3121(u), railroad compensation through §§3201, 3211 and 3221, and the deduction for half of self-employment tax through §1402(a)(12). The model's Medicare base, `payroll_tax_gross_wages`, is all employment income less pre-tax FICA deductions, with no separate railroad or public-sector treatment, so the levy reaches every wage in the frame. H.R. 4289's levy isn't sized to fund H.R. 2082's benefits.

**ARC** can't be a parameter reform, because a rate parameter can't vary by age. `src/wish_ltss/scenarios.py` builds a structural reform that leaves current-law Medicare rates alone and adds the levy for people under the exemption age, in the employee Medicare tax, the self-employment Medicare tax and the §1402(a)(12) deduction. The employer half is a separate variable, `wish_employer_levy`, and it enters the employer-incidence calculation as one more uncapped employer tax, so it passes through to the liable worker's wages only. A test checks that this structural reform matches the parameter reform exactly when nobody is exempt.

**The age cutoff.** ARC's projection starts on 30 July 2025 (§3), and its appendix labels each row's year as running from 31 July to the next 30 June ("2025 represents July 31, 2025 through June 30, 2026"). That leaves open how a row splits across calendar years, so the bridge shows calendar 2026 both ways: half of each row ($189.5 billion), or seven twelfths of the 2025 row and five twelfths of the 2026 row ($188.6 billion). The model defines a person's birth year as the year less their age, so frame age 62 in 2026 means born in 1964. Everyone born in 1965 or later (frame age 61 or younger in 2026) was 60 or younger at the start and pays. Everyone born in 1963 or earlier (63 or older) was older than 60 and is exempt. Of those born in 1964 (62), the roughly seven-twelfths born on or before 30 July were older than 60. So the headline exempts frame age 62 and older, which also exempts the five-twelfths of 62-year-olds who would pay. `arc_exempt_61` is a sensitivity that also exempts 61-year-olds. The tables give the static surcharge for cutoffs from 60 to 64, from baseline bases by single year of age, so the 1964 cohort's share can be read off.

### Incidence

The model's employer-incidence module holds each employer's federal payroll cost fixed: wages plus employer Social Security, Medicare and federal unemployment tax. When the employer rate rises, wages fall until that cost is back where it was. The default `employee_share` of 1 puts the whole change on workers' wages, following the Joint Committee on Taxation's convention; JCT splits the change between wages and nontaxable compensation, while the model puts it all on wages. A test checks that employer cost is unchanged for every worker under each scenario. The lower wages then reduce income tax, existing payroll taxes and state tax, and raise some benefits; the tables report each of these.

### Measures

- **Surcharge**: the new levy alone, at its rate on the reform's base (wages after pass-through, and taxable self-employment income), split into employee, employer and self-employment parts.
- **Net burden**: the fall in household net income. It equals the wage pass-through plus the employee and self-employment surcharges, less the offsets: existing payroll taxes on the lower wages, federal income tax (after refundable credits), the premium tax credit, state and local income tax, and benefits. `src/wish_ltss/decompose.py` walks household net income to its leaves, and each run fails if the leaves leave more than $1 million unexplained.
- **Per worker**: totals divided by the weighted count of people with wages or self-employment income in the group. "Per liable worker" divides by workers below the exemption age.
- **Groups**: households are ranked into deciles by baseline (current-law) household income in every scenario, using the model's `household_income_decile`; households with negative income form their own group. Age bands use the household head's age for household tables and the worker's own age for the worker table. States are the household's state.

### The residual and the ARC reconciliation

The 28 November smoke test left about $4.3 billion of H.R. 4289's change in household net income unexplained by wages, the two Medicare taxes and federal income tax. `results/TABLES.md` lists every other leaf's change. It also reconciles the ARC scenario's surcharge with ARC's Appendix B.1 contributions: from 1.70% on every worker's static base, less the exempt cohort, less the smaller base after pass-through, to the modeled figure, compared with ARC's calendar-2026 figure ($189.5 or $188.6 billion, depending on how its rows split across calendar years) and its 2026 row ($195 billion). Any remaining gap is labeled unexplained.

## Methods: household examples (piece C)

`src/wish_ltss/households.py` defines nine household types, each run in Texas, Delaware and Washington for July 2026, plus a Washington case with a low cost of care:

- single people at 80 with Social Security below 250% of the SSI federal benefit rate, between 250% and 300%, and above 300%;
- a single person with $12,000 of countable resources;
- single people who own a $900,000 or a $1,250,000 home outright, which falls between and above the states' home-equity limits ($752,000 in Texas and Delaware, $1,130,000 in Washington, for 2026);
- couples in which a 70-year-old applicant is in a facility and the community spouse, 63 or 58, earns $48,000 and lives in their $350,000 home (63 is in ARC's exempt cohort, 58 isn't); and
- a couple, both 85, in the same facility for three months.

Every input the screen reads is set: the setting (`INSTITUTIONAL`, at least 30 consecutive days in a nursing facility), no waiver, monthly earned and unearned income, countable resources, home value, encumbrances and ownership share, whether a spouse or child lives in the home, the hardship waiver, the community spouse, an initial determination, the assistance-unit size, the couple's resources at the start of the stay (the snapshots the community spouse resource allowance uses), the stay's start month, and Washington's cost of care and medical expenses. `results/households/inputs.json` records them for every case. Washington's medically needy route compares income less medical expenses with the cost of care; with no sourced Washington rate, the cases assume $9,000 a month, and one case uses $3,000. The screen models Washington with one-person units only, so the Washington same-facility couple is two individual budgets.

For each case the tables give the pathway, countable income against its threshold, resources tested against their threshold (with the community spouse resource allowance for couples), home equity against its limit, and whether the case passes; what the household pays in 2026 under H.R. 4289 and ARC; and whether the screen's answer changes.

**The §235(h) disregard.** Benefit cases are hypothetical: no one can be paid before vesting, and H.R. 2082 sets no dollar amount. For applicants of benefit age, the tables use ARC's modeled full benefit ($3,600 a month) and its six-quarter proration ($540). Under the disregard, the benefit enters none of the screen's inputs, so the result equals the no-benefit case; a test checks that. The tables then show what counting the benefit would change: as monthly income, or as one month's benefit saved and counted as a resource. Effects of taxing the benefit are left out until the reading of §86 is confirmed.

## Methods: the population screen (piece B)

Every choice is fixed in [docs/piece-b-validation-rule.md](docs/piece-b-validation-rule.md), written before any piece B code: the rule of 29 November and the addendum of 2 December. In short:

- **Who and when.** July 2026; everyone of frame age 65 or older in a Texas, Delaware or Washington household. The run first checks the unweighted counts by state, and the pooled count with a self-care difficulty, against the rule's figures, and stops if they differ.
- **The counterfactual.** Each target applies once, as a nursing-facility resident whose stay began in May 2026, with no waiver, at an initial determination, and with any spouse at home. Where both spouses are targets, a second pass in its own process makes the other spouse the applicant. A sensitivity puts both spouses in the same facility.
- **Resources.** Bank, stock and bond assets for 2026, as the model gives them; retirement accounts and home equity count as zero, because the file has neither. Under *carrier* each person keeps their own; under *pooled* each household's total is split equally across its marital units that contain a target, then equally within each unit.
- **Income.** The screen's defaults: one twelfth of each person's annual SSI-counted income, which the rule's check 4 tests for plausibility before any pass rate.
- **Washington.** The medically needy route needs a monthly cost of care and medical expenses that no source gives here. The headline assumes $9,000 and $0; runs at $6,000, $12,000, and $1,000 of expenses show how much the answer depends on them.
- **Inputs left at their defaults.** Every screen input either is set or defaults to "none" or the standard treatment, and B relies on those defaults:
  - no qualified income trust, deposits or opening date;
  - no impairment-related work expenses;
  - no needs-based or state public-assistance income;
  - no community spouse shelter expenses (they enter only after eligibility);
  - SSI payments aren't counted as income, since the annual-source default already leaves them out;
  - Texas treats interest and dividends as arising from countable resources;
  - Delaware's post-six-month budget election isn't supplied;
  - Washington's sole and joint ownership inputs are left unreported; they apply only to stays that began before October 1989.

`scripts/run_population_screen.py` runs one pass, with each ownership scenario and Washington variant as a branch of one simulation. `scripts/hand_check.py` rebuilds 30 sampled cases (10 per state) as one-case household runs, with code that works out the targets, the sample, the applicant, the spouse, the pooled shares and the snapshots for itself, and compares every answer. `scripts/summarize_population.py` turns the two passes into aggregates, applies the rule, and writes `summary.json`, `validation.json` and `TABLES.md`. Record-level arrays stay out of git.

```bash
mkdir -p results/population
uv run pytest tests/test_population.py tests/test_population_branches.py tests/test_screen.py tests/test_summarize_population.py --junitxml=results/population/property_tests.xml
uv run python scripts/run_population_screen.py --pass 1 --out results/population
uv run python scripts/run_population_screen.py --pass 2 --out results/population
uv run python scripts/hand_check.py --dir results/population
uv run python scripts/summarize_population.py --dir results/population
```

## Limits

- **Static except for wages.** Beyond the employer half passing through to wages, nobody changes behavior: hours, earnings, the split between wages and other compensation, and self-employment all stay put.
- **Frame ages aren't advanced.** The population file's base year is 2024, and the model's `age` has no formula, so 2026 runs use the frame's ages. The tables treat them as 2026 ages; if the frame's ages were survey-year ages, the true cohort would sit about two frame years lower, and the 60 and 61 rows of the cutoff table show what that would mean. `results/financing/*/meta.json` records the share of people whose age differs between 2024 and 2026: it is 0 in every run, so every person has the same age in both years.
- **The frame's universe.** The population file represents the household population. It has no one in nursing facilities, no home values and no retirement-account balances. So piece C runs the Medicaid screen on stated household examples, and piece B runs the population only as a counterfactual, with home equity and retirement accounts at zero.
- **Coverage.** The levy reaches every wage and every dollar of taxable self-employment income in the frame. The bill reaches the same base as Medicare's hospital insurance tax, but the frame doesn't identify railroad or public-sector employment, so any difference between the frame's wages and the Medicare base carries straight into the levy.
- **The screen is financial only.** PolicyEngine US's monthly screen (policyengine-us#9184) covers Texas and Delaware institutional pathways and Washington's institutional and three HCBS waiver pathways. It doesn't model functional eligibility, take-up, spend-down over time, the 60-month transfer look-back, patient liability, enrollment or benefit values. Each month stands alone.
- **The benefit is hypothetical**, and its amount is ARC's modeled figure, not the bill's. Benefit taxation is left out.
- **Nobody has reviewed these results yet** beyond the review recorded in the workshop folder's notes.
