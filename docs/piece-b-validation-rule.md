# Piece B: validation rule, written before any results

Written 2026-11-29T12:06Z (from `date -u`), before any piece B code exists and before any population screen result has been computed or seen. It is committed in the same commit as the first A and C code, so the commit's timestamp and hash date it. Any later change to this rule goes in a new section below, dated, with the reason, and leaves this section as it is.

Piece B runs policyengine-us#9184's monthly Medicaid LTSS financial screen on everyone aged 65 or older in Texas, Delaware and Washington in the pinned population file, in July 2026, as a counterfactual: each person has been in a nursing facility for 30 or more days. It runs two asset-ownership scenarios: the file's carrier allocation as it is, and household assets pooled and split across the household's older marital units.

## Validated

Piece B validates only if all five hold.

1. **Hand checks match.** For 30 people aged 65 or older (10 per state, picked by a fixed rule written into the code before the first run), the screen is rerun through the household API from the same inputs. The pathway, the income test, the resource test, the home-equity test and the overall result must match the population run exactly for every one of the 30, in both ownership scenarios. Any mismatch fails this check until it is explained and fixed.
2. **The property tests pass.** These include: a couple's resource limit is at least an individual's, and passing never gets harder as resources fall. If the spousal rules or the onset snapshots make a case where passing does get harder as resources fall, the case is documented, counted in the population, and kept out of every claim. That alone doesn't fail this check.
3. **Nothing is unmodeled without a reason.** Every input the screen reads is set, so the headline run should return no one as unmodeled. Each unmodeled person is counted and explained. If more than 1% of the weighted 65+ population in any state is unmodeled, this check fails.
4. **The income default is plausible.** The screen's default monthly unearned income (one twelfth of annual SSI-counted unearned income) is checked for people 65 or older in the three states, on weights. The median must lie between $1,000 and $4,000 a month, and fewer than 15% may have zero. These bands rest on Social Security alone: most people 65 or older receive it, and the average retired-worker benefit is about $2,000 a month. Failing either band fails this check.
5. **It is done by 16 December 2026**, the fallback checkpoint for d3528.

## Close enough to support a claim

Population figures may appear in the written summary only if piece B validates and both of these hold.

1. **Ownership doesn't move the answer by more than 5 points.** For everyone 65 or older in each state, the weighted share passing the resource test, and the share passing both the income and resource tests, differ between the two ownership scenarios by at most 5 percentage points. The same holds for people with a self-care difficulty, pooled across the three states. Five points is about the sampling margin of a share near one half on 600 records, so a smaller difference changes no claim and a larger one does.
2. **Every cited figure rests on at least 50 unweighted records.** That allows states for everyone 65 or older (543 to 636 records each), and the self-care group only when pooled (93 records).

If the first fails, no population pass rate appears in the summary. It may say that the answer depends on who in the household owns the assets by more than 5 points, and the household examples carry the argument. Washington figures are always stated with their assumed monthly cost of care. If changing the cost of care across its stated range moves a Washington share by more than 5 points, that share is reported only as conditional on the assumption.

## Addendum, 2 December 2026: choices fixed before any piece B code

Written 2026-12-02T02:35Z (from `date -u`), before any piece B code exists and before any population screen result has been computed. The rule above stays as it is. Each choice below could move the ownership comparison, so each is fixed here, and any later change goes in a new dated section with its reason.

**Who and when.** July 2026. The target is every person of frame age 65 or older in a Texas, Delaware or Washington household of the pinned file. Before any pass rate is computed, the run reports unweighted target counts by state and the pooled count with a self-care difficulty (the file's `PEDISDRS` column equal to 1, read from the file because it isn't a model variable), and checks them against the 543 to 636 per state and 93 pooled that the claim rule cites. If they differ, it stops there until the difference is explained.

**Headline counterfactual: one applicant at a time.** Each target person is the applicant exactly once. The applicant's setting is `INSTITUTIONAL`, their stay began in May 2026 (as in piece C), there is no waiver, and it is an initial determination. The applicant's spouse, meaning the other member of their marital unit, of any age, stays at home. The spouse's setting is `UNKNOWN`, and the applicant has a community spouse whose countable resources are the spouse's own assigned resources. Where both spouses are targets, the run makes two passes, each in its own process: pass 1 makes the member with the lower `person_id` the applicant, and pass 2 the other. Nobody else in the household is evaluated. The assistance unit outside Delaware is 1. The couple snapshots (resources at first institutionalization, and Washington's at the most recent institutionalization) are the applicant's assigned resources plus the spouse's, today. Washington's most recent institutionalization began in May 2026. Home market value is 0, because the file has none, and the home is marked as occupied by the spouse when there is one. Trusts and qualified income trusts: none.

**Sensitivity: the same facility.** For marital units where both spouses are targets, both are `INSTITUTIONAL` in the same facility for 3 months (as in piece C). The Texas unit is 2, Delaware derives its own, and Washington uses two individual budgets, the only form the screen models there. It is reported beside the headline and is not part of the validation checks.

**Ownership.** A person's resources are `bank_account_assets + stock_assets + bond_assets` for 2026, as the model gives them. Retirement accounts and home equity are zero, and the summary says so.
- **Carrier:** each person keeps their own.
- **Pooled:** each household's total over all its members is split equally across the household's marital units that contain a target, and within each such unit equally across its members. Members of other units get 0. Two tests must hold. In every household with a target, the pooled amounts sum to the household's total. In both scenarios, no amount is negative.

**Income.** The screen's defaults: reported gross unearned and earned income, interest and dividends all left at −1, so the screen uses one twelfth of the annual amounts the model calculates. Check 4 of the rule runs on the targets, on weights, before any pass rate.

**Washington's medically needy route.** The headline cost of care is $9,000 a month, with runs at $6,000 and $12,000, which is the range the claim rule refers to. Medically needy expenses are $0 a month in the headline, with a run at $1,000. No figure is sourced; each Washington result states the assumption it rests on. Piece C's $3,000 case is an illustration and isn't part of this range.

**The 30 hand checks.** In each state, sort the targets by `person_id` and take the 10 at positions `round(i * (n - 1) / 9)` for `i = 0, …, 9`, each in the headline pass where they are the applicant, in both ownership scenarios. Separate code rebuilds each case as a household API situation. It takes the household's members, marital units and state from the file's ID columns, and each member's age and 2026 asset and annual SSI-counted income values from the model. It recomputes the assignment itself: who is applicant and spouse, the pooled shares, and the snapshots. The case's monthly income is given as reported unearned and earned income equal to one twelfth of those annual amounts. Income comes from the model because it is a model calculation, not adapter logic. The check compares the pathway, the income, resource and home-equity tests, and the overall result. It prints match flags and aggregates only.

**Outputs.** Aggregates only. Weighted shares passing the income test, the resource test and both, by state and pathway, and for self-care pooled. Weighted quartiles of the gap to each threshold. The unmodeled count. The difference between the ownership scenarios. Any cell resting on fewer than 50 unweighted records is marked and isn't cited.

## Addendum, 3 December 2026: clarifications after independent review

Written 2026-12-03T15:00Z, without changing any pass/fail criterion or threshold above.

1. **Texas same-facility fallback (G-6120).** In the same-facility sensitivity, `medicaid_ltss_non_delaware_assistance_unit_size` is supplied as `2` for Texas couples, and the pinned screen (`medicaid_ltss_assistance_unit_size`) falls back to `1` (individual budgets) whenever the couple fails either its couple income or couple resource limit. Outputs count and report the share of Texas same-facility applicants routed to individual budgets.
2. **Untouched screen defaults.** All 24 formula-free screen inputs not explicitly set in the addendum of 2 December keep their screen defaults: no qualified income trusts, deposits, or opening dates; no impairment-related work expenses (including the eight formula-backed `medicaid_ltss_irwe_*` transaction inputs); no reported needs-based, state public-assistance, or SSI cash income (`ssi_unearned_income` already excludes SSI payments); no community-spouse shelter expenses; zero unrepresented-spouse countable resources (`non_delaware_community_spouse_countable_resources`) and `False` for `received_disability_payments_before_age_65`; zero countable interest and dividends in Texas; Delaware's post-six-month election left `NOT_SUPPLIED` (irrelevant at 3 months); and Washington's pre-October 1989 ownership fields left at `-1` (irrelevant for the May 2026 onset).
3. **Evidence gate.** The validation verdict checks the complete evidence directly (all 30 cases / 60 hand checks and all 6 state-ownership cells, named property tests with zero skips, unrounded income-default checks across passes, explicit reasons for any unmodeled records, and timestamps for all required steps).

## Addendum, 20 December 2026: rerun on policyengine-us 2.239.12

Written 2026-12-20T14:26Z (from `date -u`), before the rerun computes any piece B result. We rerun piece B, unchanged, on policyengine-us 2.239.12 and policyengine-core 3.49.31, so that every result in the repository comes from one engine. Every check above and the close-enough rule apply as written.

Check 5 set a deadline of 16 December 2026, and the 3 December run met it: its last step finished at 2026-12-03T20:31:10Z. A rerun after that date can't meet it, so the rerun's `validation.json` reports check 5 as failed and `validated` as false. Checks 0 to 4 cover whether the run is right, and the rerun must pass all of them. The written summary says that dividing assets among household members moves the screen's answer by more than 5 points, as the close-enough rule allows when its first check fails. After the rerun, the summary keeps that sentence only if the rerun passes checks 0 to 4 and its ownership comparison still exceeds 5 points. No population pass rate appears in the summary either way.

Added 2026-12-20T14:46Z (from `date -u`), still before the rerun computes any piece B result. policyengine-us 2.239.12 applies SSI's exclusion of interest and dividends from July 2004 (20 CFR 416.1124(c)(22)), so `ssi_unearned_income` no longer includes them. The hand checks (check 1) reported each person's gross unearned income as one twelfth of `ssi_unearned_income`. On 2.154.3 that equaled the screen's own gross unearned income; on 2.239.12 it leaves out interest and dividends. The hand checks now report one twelfth of `ssi_gross_unearned_income`, which adds them back. The screen inputs and the population run are unchanged, and check 4 still reads `ssi_unearned_income`, as its text says. The repository's test that compares branch answers with one-case runs failed on a Delaware applicant with $600 a year of interest before this change and passes after it.

## Addendum, 23 December 2026: rerun on policyengine-us 2.247.2

Written 2026-12-23T13:37Z (from `date -u`), before the rerun computes any piece B result. The rerun now uses policyengine-us 2.247.2 and policyengine-core 3.49.41 instead of the versions the 20 December addendum names. 2.239.12 needed about 50 GB of memory for a little over half the population file, and later releases need about 16 GB for the same households. The rerun runs on GitHub's machines (`.github/workflows/rerun.yml`). Everything else in the 20 December addendum stands: the checks, the close-enough rule and the condition for keeping the summary's sentence.

No file under the screen's own folder in policyengine-us (`variables` and `parameters`, `gov/hhs/medicaid/eligibility/long_term_care`) differs between the two versions. Other files the run can reach do differ, including some of SSI's rules for counting a spouse's or parent's income. The screen inputs this rule fixes are unchanged.
