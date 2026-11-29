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
