# WISH Act financing and Medicaid LTSS household examples

Pieces A, B, and C of the Brookings LTSS workshop exercise (11 February 2027), built on PolicyEngine US, an open-source microsimulation model of US taxes and benefits.

- **A, financing.** Who would pay the WISH Act's payroll levy in 2026 under H.R. 4289 and ARC financing designs, by baseline income decile, age and state: the surcharge itself, the net burden after the employer half passes through to wages, and the federal income tax, state tax and benefit offsets.
- **B, the population screen.** Everyone frame age 65 or older in the three states' households of the population file, each run through the same screen as if they had entered a nursing facility, under two assumptions about who in the household owns the assets. Checked against a validation rule frozen on 29 November 2026 with addenda on 2, 3, 20 and 23 December 2026.
- **C, household examples.** Households in Texas, Delaware and Washington run through PolicyEngine US's monthly Medicaid long-term services and supports (LTSS) financial screen, with every input stated: whether each passes, how far each is from each threshold, what each pays under A, and what a hypothetical WISH benefit would change with and without the §235(h) disregard.
- **D, steady-state beneficiary MOOP-reduction & dual-side interactions.** Constructed 2026 household cases across `TX`, `DE`, `WA`, and `NJ` (a 2% state medical-deduction floor state) showing how reducing unreimbursed LTC out-of-pocket spending (`other_medical_expenses`) by a WISH payment feeds back into federal `§213` and state itemized medical deductions, SNAP excess medical deductions, HUD/Section 8 housing assistance, and SPM net income—both standalone and simultaneously alongside ARC's 1.70% payroll levy for a working-spouse couple.

Results for A and C are in [results/TABLES.md](results/TABLES.md), built from the CSV and JSON files beside it. Piece B's are in [results/population/TABLES.md](results/population/TABLES.md). None of B's population pass rates may be cited externally (`population_figures_may_be_cited: false` in [validation.json](results/population/validation.json)), for two reasons, either of which is enough. First, who in the household owns the assets moves the pooled self-care group's pass rates by 13.5 points, over the rule's five-point limit. Second, this run isn't validated. It fails check 4, because 17.1% of the weighted target has no `ssi_unearned_income`, against a 15% limit, now that the model applies SSI's exclusion of interest and dividends. It fails check 5 because it ran after 16 December. The 3 December run on policyengine-us 2.154.3 passed all five checks and exceeded only the five-point limit. The rule's December addenda give the details.

## Pins

| What | Pin | Checked by |
|---|---|---|
| policyengine-us | 2.247.2 from PyPI, whose tree matches upstream commit `6c372787ed2dd34513243f0b980e05f297a4c5ff` | `scripts/verify_pins.py` compares every installed file with `git archive` of that commit, after dropping the paths upstream's wheel build excludes (`policyengine_us/tests`, read from that commit's `pyproject.toml`); `results/pins.json` |
| policyengine-core | 3.49.41 | `importlib.metadata`, in every run |
| Population file | `hf://datasets/policyengine/populace-us/populace_us_2024.h5@populace-us-2024-spm-20260909`, SHA-256 `6496cc4393d4d3c6574f76eca231de5898c803b9067645591fd5c4d3e65aee84` | Every financing run hashes the cached file's bytes and checks that the package's default dataset is this one |
| Python | 3.13, locked by `uv.lock` | |

## Running it

```bash
uv sync
uv run python scripts/verify_pins.py
uv run pytest
uv run python scripts/run_financing.py --side baseline --out results/financing/baseline
for s in hr4289 arc_exempt_59 arc_exempt_60 arc_exempt_61 arc_exempt_62 arc_exempt_63 arc_all_workers; do
  uv run python scripts/run_financing.py --scenario $s --baseline-from results/financing/baseline --out results/financing/$s
done
uv run python scripts/direct_totals.py --side baseline --out results/direct_totals
uv run python scripts/direct_totals.py --side reform --out results/direct_totals
uv run python scripts/direct_totals.py --check results/financing/hr4289/meta.json --out results/direct_totals
uv run python scripts/run_households.py --out results/households
uv run python scripts/run_moop_offsets.py --out results/moop_offsets
# Piece B. The last step exits with an error, because check 4 of its rule fails, but writes its files.
mkdir -p results/population
uv run pytest tests/test_population.py tests/test_population_branches.py tests/test_screen.py tests/test_summarize_population.py --junitxml=results/population/property_tests.xml
uv run python scripts/run_population_screen.py --pass 1 --out results/population
uv run python scripts/run_population_screen.py --pass 2 --out results/population
uv run python scripts/hand_check.py --dir results/population
uv run python scripts/summarize_population.py --dir results/population
# Last, since both read everything above.
uv run python scripts/build_tables.py
uv run python scripts/check_summary_figures.py
```

`scripts/direct_totals.py` works out H.R. 4289's national totals a second way, and `scripts/build_tables.py` compares them again. It stops unless the two agree to $0.01 billion, every result came from the pinned versions, every scenario used the cutoff and rates in its label, every breakdown adds up to its scenario's levy, and piece B's rule lets its results be published. A scenario other than H.R. 4289 with no results is left out and named at the top. `scripts/check_summary_figures.py` then writes every sentence and table of [the summary](docs/brookings-ltss-summary.md) that reports a result from the results files, and stops unless the summary holds each one word for word. The rest of the summary must match `docs/summary-reviewed-text.txt`, the text people checked against its sources, on the engine and data file its top lines name. The script proves that the summary agrees with the results files, that the household and out-of-pocket results agree with their inputs and their own arithmetic, that the breakdowns add up, and that the runs used the settings the summary gives. It can't tell whether the engine is right or whether the reviewed text is true; the pins, the engine tests and people's reading cover those. Pushing a branch named `rerun/<anything>` runs everything here, piece B's steps included, except `build_tables.py` and `check_summary_figures.py`, on GitHub's machines (`.github/workflows/rerun.yml`), with swap added for the heavy jobs. Current law runs over every household at once. Each reform runs in slices of whole households (`src/wish_ltss/slices.py`), because a reform over everyone at once needs 45 GB or more; `tests/test_slices.py` checks that a sample gives the same answers either way. A name starting `rerun/trial` runs the household cases, the tests, H.R. 4289 and one ARC scenario split two ways, which must agree (`scripts/same_results.py`). A name starting `rerun/check` runs only the tests of the slices and of the scripts that use them, the tables, the summary, and piece B's inputs and summarizer, and one starting `rerun/population` runs only piece B's steps.

Each financing run reads the full population file from the local Hugging Face cache with `HF_HUB_OFFLINE=1`. Current law runs over every household in its own process, which peaked at 15.1 GB of memory. The commands above run it once. On GitHub each scenario's job runs its own, and every scenario's `meta.json` records the same hash for the saved arrays. The current-law process saves the arrays the scenario runs need, by person and household, to `results/financing/baseline/baseline.npz` (not committed; its SHA-256 is in `baseline.json`). Each scenario then runs in a second process, in 10 slices of whole households, which peaked at 7.2 GB. That process checks the saved file's hash and versions. In each slice, the reform and its current-law branch must hold the same people and households in the same order, and both must put each person in the household the saved arrays record. Integer IDs, head flags and states must match the saved arrays exactly, and weights, ages and incomes must match them to a cent or one part in a million. The slices must cover every saved row exactly once. Deciles and affected households' current-law income leaves come from the saved arrays. For households the levy doesn't touch, every leaf of household net income must equal the saved one, up to single-precision rounding plus a cent. `meta.json` records each process's peak memory and the largest gap in each of these checks. The tables take scenario labels from `src/wish_ltss/scenarios.py`; each `meta.json` keeps the label its run had.

## Methods: financing (piece A)

### Scenarios

| Scenario | Employee | Employer | Self-employment | Exempt | Source / Role |
|---|---:|---:|---:|---|---|
| `hr4289` | +0.30% | +0.30% | +0.60% | nobody | H.R. 4289 (117th Congress) §5: new §§3101(c), 3111(c) and 1401(c) |
| `arc_exempt_59` | +0.85% | +0.85% | +1.70% | frame age 59 and older | Fixed frame-age sensitivity (lower bound under exact 1 July 2024 individual ages for ARC's 30 July 2025 61+ start) |
| `arc_exempt_60` | +0.85% | +0.85% | +1.70% | frame age 60 and older | Fixed frame-age sensitivity (upper bound under 1 July 2024 ages; lower bound under year-end 2024 convention) |
| `arc_exempt_61` | +0.85% | +0.85% | +1.70% | frame age 61 and older | Fixed frame-age sensitivity (upper bound under year-end 2024 convention) |
| `arc_exempt_62` | +0.85% | +0.85% | +1.70% | frame age 62 and older | Fixed frame-age sensitivity (lower bound under year-end 2026 convention; also used for July 2026 constructed households in C) |
| `arc_exempt_63` | +0.85% | +0.85% | +1.70% | frame age 63 and older | Fixed frame-age sensitivity (upper bound under year-end 2026 convention) |
| `arc_all_workers` | +0.85% | +0.85% | +1.70% | nobody | Structural equivalence check / sensitivity: ARC's rate without its exemption |

ARC gives no employer-employee split, so the ARC scenarios split it evenly, as H.R. 4289 does.

**H.R. 4289** is a parameter reform: it raises the employee and employer Medicare rates by 0.3 points and the self-employment Medicare rate by 0.6 points. The bill's levy follows the Medicare hospital insurance (HI) tax base under §§3121(a) and 1402(a)(12), **except that H.R. 4289 §5(a)(4)(C) makes the §3121(u)(2)(C) continuing-employment exception inapplicable to the new levy**, thereby reaching certain pre-1986 state and local government employees who are otherwise grandfathered out of ordinary HI, and adds matching Railroad Retirement contribution rates under §§3201, 3211, and 3221 (distinct from H.R. 2082 §4(b)'s Treasury appropriation). PolicyEngine US's Medicare base (`payroll_tax_gross_wages`) applies to all employment income less pre-tax FICA deductions without separating uncovered state/local hires or railroad workers, so the modeled levy approximates the statutory base across all frame wages. H.R. 4289's levy isn't sized to fund H.R. 2082's benefits.

**ARC** cannot be modeled as a parameter reform alone because rate parameters do not vary by age. `src/wish_ltss/scenarios.py` builds a structural reform that leaves current-law Medicare rates untouched and adds the age-gated levy in `employee_medicare_tax`, `self_employment_medicare_tax`, and `taxable_self_employment_income` (§1402(a)(12)), plus `wish_employer_levy` entering employer payroll cost (`employer_federal_payroll_cost`). Because the current-law Medicare rate parameters stay unchanged, code that reads them directly doesn't see ARC's levy. At `6c372787`, besides the variables the reform replaces, that code is: `employer_medicare_tax` and `employer_total_medicare_tax`, which read `gov.irs.payroll.medicare.rate.*` and stay unchanged while `wish_employer_levy` carries the new employer charge into employer cost; the two Pell Grant payroll-tax allowances, which feed neither household nor SPM-unit benefits; and five readers of `gov.irs.self_employment.rate.medicare`: `tools/social_security/owners_draw.py`, `s770_active_business_income` (a contributed reform, off by default), the Medicaid LTSS screen's self-employment netting factor (`medicaid_ltss_gross_earned_income` and `medicaid_ltss_individual_countable_income`), and Oklahoma's prior-year EITC earned income, which reads 2025 rates. None changes a result reported here: the household applicants have no self-employment income, and piece B runs current law. A test verifies that `arc_all_workers` reproduces a uniform parameter-reform increase on the ten tested outputs.

**The age cutoff and frame age reference.** Inspection of `populace_us_2024.h5` (`_time_period: 2024`, CPS ASEC `source_year` 2022–2024, `person/age == A_AGE`, empty embedded calibration summary) shows that `age` in PolicyEngine US has no uprating or aging formula and stays fixed from 2024 into 2026 (`share_people_age_differs_2024_2026 == 0.0`). Even with weights calibrated to CY 2024 Census PEP age totals, individual age dates and earnings by birth cohort remain unresolved. Because someone born 15 July 1964 was 59 on 1 July 2024 and 61 at ARC's 30 July 2025 start, exact 1 July 2024 individual ages would require **59+/60+**, a year-end 2024 convention corresponds to **60+/61+**, and a year-end 2026 convention corresponds to **62+/63+**. All five ARC exempt cutoffs (`arc_exempt_59` through `arc_exempt_63`) are therefore presented in parallel as **fixed frame-age sensitivities**, alongside the ARC Appendix B.1 calendar-2026 interpolations (~$189.5B midpoint and ~$188.6B 7/12–5/12 split of ARC's July–June rows, vs $195B in ARC's 2026 fiscal-year row).

### Incidence

The model's employer-incidence module holds each employer's federal payroll cost fixed: wages plus employer Social Security, Medicare, federal unemployment tax, and (in ARC) `wish_employer_levy`, excluding state and local payroll taxes. When the employer rate rises, wages fall until that federal cost is back where it was (`employee_share = 1`, following JCT's total-compensation pass-through benchmark without shifting into non-taxable fringe benefits). A unit test (`tests/test_scenarios.py`) verifies fixed employer cost across seven synthetic workers in three scenarios, and national employer cost closes within $40,000 across the population runs. The lower wages reduce income tax, existing payroll taxes, and state tax, and raise `household_benefits`, though downstream benefit rules that read pre-incidence inputs would not capture that offset; `results/TABLES.md` decomposes every household-net-income leaf with zero groups exceeding `$1 million` unexplained.

### Measures

- **Surcharge**: the new levy alone, at its rate on the reform's base (wages after pass-through, and taxable self-employment income), split into employee, employer and self-employment parts.
- **Net burden**: the fall in household net income. It equals the wage pass-through plus the employee and self-employment surcharges, less the offsets: existing payroll taxes on the lower wages, federal income tax (after refundable credits), the premium tax credit, state and local income tax, and benefits. `src/wish_ltss/decompose.py` walks household net income to its leaves, and each run fails if the leaves leave more than $1 million unexplained overall or in any reported group.
- **Per worker**: totals divided by the weighted count of people with wages or self-employment income in the group. "Per liable worker" divides by workers below the exemption age.
- **Groups**: households are ranked into deciles by baseline (current-law) household income in every scenario, using the model's `household_income_decile`; households with negative income form their own group. Age bands use the household head's age for household tables and the worker's own age for the worker table. States are the household's state.

### The residual and the ARC reconciliation

`results/TABLES.md` decomposes the entire household-net-income tree to its leaves (`src/wish_ltss/decompose.py`) rather than leaving a multi-billion residual, and prints full bridges for every modeled ARC exempt cutoff (`arc_exempt_59` through `arc_exempt_63`), separating the static exempt-cohort reduction, wage-base pass-through adjustment, and self-employment net-earnings adjustment versus ARC Appendix B.1's July–June rows and approximate calendar-2026 interpolations. Any remaining difference is labeled unexplained.

## Methods: household examples (piece C)

`src/wish_ltss/households.py` defines nine household types, each run in Texas, Delaware and Washington for July 2026, plus a Washington case with a low cost of care:

- single people at 80 with Social Security below 250% of the SSI federal benefit rate, between 250% and 300%, and above 300%;
- a single person with $12,000 of countable resources;
- single people who own a $900,000 or a $1,250,000 home outright, which falls between and above the states' home-equity limits ($752,000 in Texas and Delaware, $1,130,000 in Washington, for 2026);
- couples in which a 70-year-old applicant is in a facility and the community spouse, 63 or 58, earns $48,000 and lives in their $350,000 marital home (with each spouse holding a 50% ownership share so combined marital-unit equity is $350,000 under Delaware DSSM 20320.7.C; 63 is exempt and 58 pays under ARC for July 2026 constructed ages); and
- a couple, both 85, in the same facility for three months.

The main screen inputs are set explicitly (`results/households/inputs.json`): the setting (`INSTITUTIONAL`), no waiver, monthly earned and unearned income, countable resources, home value, encumbrances and ownership share, whether a spouse or child lives in the home, hardship waiver, community spouse, initial determination, assistance-unit size, onset countable-resource snapshots for CSRA, stay start month, and Washington's cost of care ($9,000/month default, $3,000 low-cost variant) and medical expenses. Remaining formula-free inputs (such as QIT deposits/opening dates, interest/dividends, needs-based income, SSI cash income, and IRWE) stay at their documented zero/default settings. PolicyEngine US models Washington with one-person units only, so the Washington same-facility couple has two individual budgets; community-spouse earnings do not enter the applicant's LTC monthly income test directly except through household/financing calculations.

For each case the tables give the pathway, countable income against its threshold, resources tested against their threshold (with the community spouse resource allowance for couples), home equity against its limit, and whether the case passes; what the household pays in 2026 under H.R. 4289 and ARC (constructed July 2026 ages -> `arc_exempt_62`); and whether the fixed-input financial screen changes. Because `households.py` holds all non-tax/non-payroll screen inputs fixed rather than re-solving dynamic spend-down or LTC care bills, "Screen unchanged" means the static monthly eligibility screen does not flip when payroll levy changes net cash flow.

**The §235(h) disregard.** Benefit cases are hypothetical: no one can be paid before vesting, and H.R. 2082 sets no dollar amount. For applicants of benefit age, the tables use ARC's modeled full benefit ($3,600/month, cited in 2025 dollars without 2026 inflation adjustment) and its six-quarter proration ($540/month). Under the disregard, `run_households.py` sets the disregard column equal to baseline eligibility by construction, while `tests/test_screen.py` tests positive benefit payments routed through the counted-as-income and saved-as-resource comparators. The tables then show what counting the benefit would change on fixed inputs: as monthly income, or as one month's benefit saved and counted as a resource. Potential federal taxation of benefits under IRC §86 is excluded pending confirmation of statutory treatment.

## Methods: the population screen (piece B)

Every choice is fixed in [docs/piece-b-validation-rule.md](docs/piece-b-validation-rule.md): the rule of 29 November 2026 and its addenda of 2, 3, 20 and 23 December 2026. In short:

- **Who and when.** July 2026; everyone of frame age 65 or older in a Texas, Delaware or Washington household. The run first checks the unweighted counts by state, and the pooled count with a self-care difficulty, against the rule's figures, and stops if they differ.
- **The counterfactual.** Each target applies once, as a nursing-facility resident whose stay began in May 2026, with no waiver, at an initial determination, and with any spouse at home. Where both spouses are targets, a second pass in its own process makes the other spouse the applicant. A same-facility sensitivity puts both spouses in the same facility for three months (for Texas, `medicaid_ltss_non_delaware_assistance_unit_size` is set to `2`, and `medicaid_ltss_assistance_unit_size` falls back to `1` — individual budgets — under `G-6120` whenever the couple fails either the couple income or couple resource limit).
- **Resources.** Bank, stock and bond assets for 2026, as the model gives them; retirement accounts and home equity count as zero, because the file has neither. Under *carrier* each person keeps their own; under *pooled* each household's total is split equally across its marital units that contain a target, then equally within each unit.
- **Income.** The screen's defaults, one twelfth of each person's annual amounts before SSI exclusions and deeming. Unearned income is the sources behind `ssi_gross_unearned_income`, which leaves out `ssi` payments and counts interest and dividends, with each source counted as no less than zero. Earned income is SSI's earned sources less the pay that payroll tax leaves out, such as pretax health premiums and payroll contributions to a health savings account. The hand checks enter one twelfth of `ssi_earned_income` instead, which takes off only pretax health premiums, so the two would differ for someone with other pretax contributions. They also enter one twelfth of `ssi_gross_unearned_income`, or zero if that's negative, which subtracts losses, so the two would differ for someone with a rental loss. The 30 cases' countable income matches the run's. Before any pass rate, each run holds this default to check 4's bands (a median of $1,000 to $4,000 a month and under 15% at zero) and stops if it falls outside. Check 4 itself reads `ssi_unearned_income`, which leaves out interest and dividends, and it fails on this engine.
- **Washington.** The medically needy route needs a monthly cost of care (`medicaid_ltss_cost_of_care`) and medical expenses (`medicaid_ltss_medically_needy_expenses`, gated solely to Washington applicants). The headline assumes $9,000 and $0; runs at $6,000, $12,000, and $1,000 of expenses show how much the answer depends on them.
- **Inputs left at their defaults.** Every other formula-free screen input keeps the model's default. [tests/data/screen_inputs_at_default.txt](tests/data/screen_inputs_at_default.txt) lists them, leaving out other states' own inputs, and a test fails if the pinned version's list differs. The main ones here:
  - no qualified income trust, deposits or opening date;
  - no impairment-related work expenses;
  - no needs-based or state public-assistance income;
  - no community spouse shelter expenses (they enter post-eligibility only);
  - SSI payments aren't counted as income, since `ssi_gross_unearned_income` already leaves them out;
  - no long-term care insurance income or VA Aid and Attendance income is reported separately;
  - Texas treats interest and dividends as arising from countable resources (zero additional countable interest/dividends);
  - Delaware's post-six-month budget election is left `NOT_SUPPLIED` (irrelevant at three months);
  - Washington's sole and joint ownership inputs are left `-1` (relevant only to stays before October 1989);
  - unrepresented-spouse countable resources (`non_delaware_community_spouse_countable_resources`) and pre-65 disability-payment flags (`received_disability_payments_before_age_65`) remain zero/false, and the eight formula-backed `medicaid_ltss_irwe_*` transaction inputs remain empty.

`scripts/run_population_screen.py` runs one pass, with each ownership scenario and Washington variant as a branch of one simulation. `scripts/hand_check.py` rebuilds 30 sampled cases (10 per state) as one-case household runs, using a fresh `Microsimulation` instance on the H5 dataset to independently recompute ages, the three liquid-asset components (bank, stock, bond), incomes, assistance-unit size, resolved resources, CSRA, and onset snapshots before comparing all 60 two-pass checks. `scripts/summarize_population.py` turns the two passes into aggregates, validates `hand_checks.json`, `property_tests.xml` (`skipped == 0`, required test names, strict XML-to-pass timestamps), and all rules in [docs/piece-b-validation-rule.md](docs/piece-b-validation-rule.md), and writes `summary.json`, `validation.json`, and `TABLES.md`. Record-level arrays stay out of git.

"Running it" above gives the commands, in order.

## Limits

- **Static except for wages.** Beyond the employer half passing through to wages, nobody changes behavior: hours, earnings, the split between wages and other compensation, and self-employment all stay put.
- **Frame ages are unadvanced 2022–2024 CPS ages (fixed frame-age sensitivities).** `populace_us_2024.h5` has nominal period 2024 (`person/age == A_AGE`) and `age` has no uprating or aging formula in PolicyEngine US (`share_people_age_differs_2024_2026 == 0.0`), leaving individual age reference dates and earnings by birth cohort unresolved. All five ARC exempt cutoffs (`arc_exempt_59` through `arc_exempt_63`) are reported in parallel as fixed frame-age sensitivities (`59+/60+` for exact 1 July 2024 individual ages, `60+/61+` for year-end 2024, and `62+/63+` for year-end 2026).
- **The frame's universe.** The population file represents the household population. It has no one in nursing facilities, no home values and no retirement-account balances. So piece C runs the Medicaid screen on stated household examples, and piece B runs the population only as a counterfactual, with home equity and retirement accounts at zero.
- **Coverage.** The levy reaches every wage and every dollar of taxable self-employment income in the frame. H.R. 4289 §5(a)(4)(C) makes the §3121(u)(2)(C) continuing-employment exception inapplicable (reaching certain pre-1986 state and local employees otherwise excluded from ordinary HI) and adds Railroad Retirement rates under §§3201, 3211, and 3221, so any difference between the frame's `payroll_tax_gross_wages` and that statutory base carries straight into the levy.
- **The screen is financial only.** In the three states used here, PolicyEngine US's monthly screen (policyengine-us#9184) covers Texas and Delaware institutional pathways and Washington's institutional and three HCBS waiver pathways. It doesn't model functional eligibility, take-up, spend-down over time, the 60-month transfer look-back, patient liability, enrollment or benefit values. Each month stands alone.
- **The benefit is hypothetical**, and its amount is ARC's modeled figure (in 2025 dollars), not H.R. 2082's. Benefit taxation under §86 is left out.
- **Verification status.** All unit and property tests pass against the pinned package and dataset.
