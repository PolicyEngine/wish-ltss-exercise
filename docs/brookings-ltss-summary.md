# WISH Act Financing Incidence, Medicaid LTSS Financial Eligibility, and Tax-Benefit Interactions on a Unified Microsimulation Frame

**Prepared for:** Brookings Institution / CBO Workshop on Modeling Long-Term Services and Supports (11 February 2027) — Session 1 (Batch 1 Discussant Materials)  
**Author:** PolicyEngine  
**Cleared Aggregate Tables:** [results/TABLES.md](https://github.com/PolicyEngine/wish-ltss-exercise/blob/main/results/TABLES.md) and [results/moop_offsets/moop_offsets.csv](https://github.com/PolicyEngine/wish-ltss-exercise/blob/main/results/moop_offsets/moop_offsets.csv)  
**Model Pin:** `policyengine-us` 2.154.3 (commit `fa8c98f4`), `policyengine-core` 3.38.0, `populace_us_2024.h5@populace-us-2024-spm-20260909` (SHA-256 `6496cc43…`)

---

## 1. Plain-Language Summary

Federal catastrophic long-term services and supports (LTSS) insurance proposals such as the Well-Being Insurance for Seniors to be at Home (WISH) Act interact with federal and state taxes, means-tested benefits, and state Medicaid rules for both taxpayers and beneficiaries. When employers pass payroll taxes into wages, workers' federal and state income taxes and existing payroll taxes fall while Affordable Care Act (ACA) premium tax credits and means-tested transfers rise. Once benefits vest and pay out, beneficiaries whose unreimbursed long-term care out-of-pocket expenses (MOOP) fall lose part of their federal and state medical expense deductions, Supplemental Nutrition Assistance Program (SNAP) excess medical deductions, and federal housing subsidies, while encountering sharply different state Medicaid financial screens.

Using PolicyEngine US, an open-source tax-and-benefit microsimulation model, we estimate 2026 distributional financing incidence under two named WISH payroll-levy benchmarks, evaluate monthly institutional Medicaid LTSS financial eligibility and H.R. 2082's §235(h) disregard across constructed households in Texas, Delaware, and Washington, and measure steady-state cross-program tax and transfer offsets when WISH payments reduce qualifying out-of-pocket medical spending across Texas, Delaware, Washington, and New Jersey.

- **State Medicaid LTSS financial eligibility:** Identical nursing-facility applicants face divergent financial screens across states. A single 80-year-old renter receiving $2,700 per month in Social Security passes in Texas and Washington (300% of SSI, $2,982) and fails in Delaware (250% of SSI, $2,485 after a $20 disregard). At $3,300 per month, Texas and Delaware fail without a Qualified Income Trust, whereas Washington qualifies the applicant under its institutional medically needy pathway when monthly care costs reach $9,000. A single homeowner with $900,000 in home equity fails in Texas and Delaware ($752,000 limit) and passes in Washington ($1,130,000 limit). Under proposed H.R. 2082 §235(h), WISH benefits count as neither income nor resources for Medicaid; without that disregard, retaining one month of a $540 prorated minimum benefit pushes single applicants with $1,500 in savings past the $2,000 resource cap across all three states.
- **Financing incidence (2026):** H.R. 2082 (119th Congress) sets no dedicated payroll tax rate. Modeling the 117th Congress predecessor levy (H.R. 4289 §5: 0.30% employee, 0.30% employer, 0.60% self-employment on all workers), we estimate a **$75.82 billion** gross surcharge in 2026 ($400 per worker) and a **$61.09 billion** fall in household net income ($322 per worker) after employer wage pass-through, $1.91 billion in employer payroll-tax savings on lower wages, and $12.82 billion in direct household tax and transfer offsets. Modeling Actuarial Research Corporation (ARC), Oliver Wyman, and GCG's solved 1.70% rate (split 0.85%/0.85% as a modeling assumption) across five fixed frame-age exemption cutoffs (59+ through 63+), we estimate gross surcharges from **$166.25 billion to $185.83 billion** and net household income falls from **$134.41 billion to $150.18 billion**. Across every scenario, direct household tax and transfer offsets absorb **16.5% to 16.9%** of the gross surcharge, and employer payroll-tax savings on lower wages account for the remainder of the roughly 19% gross-to-net gap.
- **Steady-state beneficiary MOOP offsets:** We evaluate future steady-state households under 2026 rules using ARC's unindexed $3,600/month ($43,200/year, 2025 dollars) benchmark input—omitting IRC §86 benefit taxation, applying PolicyEngine US's 10% HOTMA HUD medical floor without phase-in relief, excluding WISH cash from SNAP and HUD countable income under proposed §235(h) and federal income rules, and leaving any WISH balance above the MOOP cut unmodeled—and find that reducing unreimbursed care costs triggers large automatic clawbacks. For a high-income itemizing retiree paying $108,000 annually in nursing-facility costs, replacing $43,200 of qualifying out-of-pocket expenses under IRC §213's 7.5% AGI floor raises federal income tax by **$9,838 to $10,042** across the four states, plus **$2,514** in New Jersey state income tax under New Jersey's 2% gross-income medical floor (28.7% combined clawback). For a modest-income older renter receiving SNAP and a federal housing voucher ($18,000 gross rent), eliminating $12,000 in annual home-care MOOP (leaving the remaining $31,200 of the $43,200 WISH benefit unmodeled) cuts housing assistance by **$3,060** and cuts SNAP by **$1,356 to $3,309** across the four states—clawing back **36.8% to 53.1%** of the out-of-pocket savings while raising modeled Supplemental Poverty Measure (SPM) net income (which counts capped housing assistance) by $5,631 to $7,584.
- **Empirical priorities for academics:** Our exercise pins down statutory federal and state tax-benefit mechanics while isolating live behavioral assumptions—employer payroll-tax pass-through and the share of WISH dollars that displace out-of-pocket spending rather than expanding care volume—and maps how PolicyEngine's open-source dynamic microsimulation panel will extend to care episodes, payer waterfalls, and caregiver spillovers.

---

## 2. The Model

PolicyEngine builds open-source software that computes federal and state tax liabilities, benefit eligibility, and household net income on one unified microsimulation frame.

**Static tax-benefit engine (`policyengine-us`).** PolicyEngine US encodes federal individual income tax (including IRC §213 itemized medical deductions and Social Security benefit taxation), federal payroll taxes (OASDI, Medicare HI, Additional Medicare, FUTA, and self-employment taxes with §§1402(a)(12) and 164(f) deductions), state income taxes nationwide (including separate state medical-deduction floors such as New Jersey's 2% gross-income floor), ACA premium tax credits, SNAP (including the elderly/disabled excess medical deduction under 7 CFR 273.9(d)(3)), HUD housing assistance (24 CFR 5.609 and 5.611), SSI, and SPM disposable resources. In November 2026 (`policyengine-us#9184`), PolicyEngine US added an opt-in monthly Medicaid LTSS financial eligibility screen for Texas, Delaware, and Washington covering institutional pathways, spousal impoverishment rules, home-equity caps, and Washington's institutional medically needy and three Home and Community-Based Services (HCBS) waiver pathways. Expanding the institutional financial screen across the remaining states and the District of Columbia is a workshop target for February 11, 2027.

**Population frame.** National financing estimates run on PolicyEngine US's pinned 2024 microdata file (`populace_us_2024.h5`), which pools 2022–2024 Current Population Survey Annual Social and Economic Supplement (CPS ASEC) records covering 166,321 people in 57,240 households, calibrated to IRS and Census targets and uprated to 2026. The CPS covers the civilian noninstitutional population: it excludes current nursing-facility residents and carries neither home values nor retirement-account balances.

**Open-source dynamic microsimulation (`microcosm-dynamics`).** PolicyEngine is also developing an open-source person-period dynamic microsimulation model anchored on Panel Study of Income Dynamics (PSID) histories and Social Security Administration demographic and earnings benchmarks. Its demographic and Social Security core—earnings trajectories, marriage, divorce, fertility, differential mortality, claiming, statutory OASDI worker/auxiliary/survivor formulas, and a case-by-case test oracle built from SSA's public `ANYPIA` C++ calculator—runs today; care-need transitions, dynamic LTSS spend-down, and caregiver spillovers are designed for post-workshop development (Section 7).

---

## 3. The Policy and Two Named Financing Scenarios

### H.R. 2082 (119th Congress)

Representative Tom Suozzi introduced the WISH Act, H.R. 2082, on 11 March 2025. The bill creates a federal catastrophic long-term care insurance benefit under Title II of the Social Security Act (new §235):

- **Eligibility and vesting:** Claimants must reach Social Security retirement age (§235(a)(1), referencing §216(l)(1): age 67 for cohorts reaching 62 after 2021), earn at least **6 quarters of coverage** from 2026 onward (§235(c)), and hold a licensed practitioner's certification of chronic illness under 26 U.S.C. §7702B(c)(2) (inability to perform at least two of six activities of daily living without substantial assistance for at least 90 days, or severe cognitive impairment) expected to last at least one year or until death (§235(d)). Full benefits require 40 quarters of coverage and prorate linearly down to 6/40.
- **Income-scaled waiting period:** Claimants must complete a waiting period of **12 to 60 months**—12 months plus one month for each 1.25 percentiles of WISH-specific average indexed monthly earnings (AIME) above the 40th percentile. *(Drafting note: new §235(e)(1)(A) cites a table in "subsection (f)", whereas the waiting-period table appears in subsection (e)(2) and subsection (f) addresses care information.)*
- **Means-tested program disregard (§235(h)):** Proposed §235(h) excludes WISH benefit payments from income and resources "for any month" in determining eligibility for any federal program or federally assisted state or local program (including Medicaid, SSI, SNAP, and HUD programs).
- **Open statutory items:** H.R. 2082 amends no Internal Revenue Code tax section; §4(b) appropriates $12 million annually in FY2026–2028 for initial establishment and payment of benefits during those fiscal years, plus $50 million for public education. H.R. 2082 also omits the gross-income exclusion (proposed §86A) from the 117th Congress bill, leaving potential IRC §86 taxation of Title II WISH benefits unresolved. Every estimate below omits benefit taxation under §86.

### Named Financing Scenarios

Because H.R. 2082 sets no dedicated payroll tax, we model two named external financing designs:

1. **H.R. 4289 §5 (117th Congress):** Imposes **+0.30% employee, +0.30% employer, and +0.60% self-employment** surcharges on uncapped wages and taxable self-employment income for all workers (new IRC §§3101(c), 3111(c), and 1401(c), with conforming §1402(a)(12) self-employment net-earnings treatment and Railroad Retirement §§3201/3211/3221 coordination). H.R. 4289 §5(a)(4)(C) makes the §3121(u)(2)(C) continuing-employment exception inapplicable to the new levy, reaching certain pre-1986 state and local government employees excluded from ordinary Medicare HI. PolicyEngine US applies the surcharge across all frame wages (`payroll_tax_gross_wages`) and taxable self-employment income as an approximation. H.R. 4289's 0.60% combined rate is not sized to fund H.R. 2082's benefits.
2. **ARC / Oliver Wyman / GCG (26 June 2026):** Solves actuarially for a 75-year level contribution rate of **1.70%** on uncapped covered wages and self-employment income, **exempting individuals aged 61 or older at the 30 July 2025 program start** (born on or before 30 July 1964) from both taxes and benefits, to fund a $3,600/month indexed benefit from age 65. Because ARC specifies no employer-employee split, we model an even **0.85% employee / 0.85% employer** split alongside §1402(a)(12) self-employment net-earnings treatment as modeling assumptions.

---

## 4. Who Would Pay in 2026 (Piece A)

### Employer Incidence and Full Tax-Benefit Decomposition

PolicyEngine US's employer payroll-tax incidence module holds each employer's total federal payroll cost fixed (wages plus employer Social Security, Medicare, FUTA, and the employer WISH levy, excluding state payroll taxes), passing 100% of the employer levy into lower gross W-2 wages (`employee_share = 1`, following JCT's fixed-compensation convention in JCX-89-16 without shifting into nontaxable fringe benefits). Lower gross wages reduce existing employee and employer payroll taxes, federal income tax, and state and local income taxes, and raise ACA premium tax credits and means-tested benefits (SNAP, school meals, WIC, SSI). Self-employed workers independently deduct half of their added self-employment levy under IRC §§1402(a)(12) and 164(f).

Because `populace_us_2024.h5` stores unadvanced 2022–2024 CPS `A_AGE` carried forward unchanged into 2026 (`share_people_age_differs_2024_2026 = 0`), individual birth dates and cohort earnings remain unresolved. Someone born 15 July 1964 was 59 on 1 July 2024 and 61 on 30 July 2025: exact 1 July 2024 individual ages correspond to **59+/60+**, a year-end 2024 convention corresponds to **60+/61+**, and a year-end 2026 convention corresponds to **62+/63+**. We report all five ARC cutoffs in parallel as fixed frame-age sensitivities alongside an illustrative all-worker 1.70% run.

### National Totals and Tax-Benefit Offsets (2026, $ Billions)

| Measure | H.R. 4289 (0.6%, all) | ARC 1.70% (59+) | ARC 1.70% (60+) | ARC 1.70% (61+) | ARC 1.70% (62+) | ARC 1.70% (63+) | ARC 1.70% (all) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Liable workers (millions, of 189.7M) | 189.7 | 151.3 | 154.8 | 159.1 | 162.5 | 165.4 | 189.7 |
| **Gross surcharge ($B)** | **75.82** | **166.25** | **171.64** | **176.59** | **182.00** | **185.83** | **213.70** |
| — Employee / Employer / SE ($B) | 35.11 / 35.11 / 5.59 | 77.75 / 77.75 / 10.75 | 80.33 / 80.33 / 10.98 | 82.58 / 82.58 / 11.43 | 85.18 / 85.18 / 11.65 | 86.82 / 86.82 / 12.20 | 98.98 / 98.98 / 15.75 |
| **Household net income change ($B)** | **−61.09** | **−134.41** | **−138.73** | **−142.74** | **−147.07** | **−150.18** | **−172.49** |
| — Wages (employer pass-through) | −33.21 | −73.36 | −75.83 | −77.95 | −80.44 | −81.99 | −93.61 |
| — Employee + SE surcharges | −40.71 | −88.50 | −91.31 | −94.01 | −96.82 | −99.01 | −114.72 |
| — Federal income tax offset | +7.98 | +16.79 | +17.45 | +17.96 | +18.63 | +19.06 | +22.48 |
| — Existing payroll tax offset | +2.45 | +5.46 | +5.61 | +5.77 | +5.92 | +6.05 | +6.92 |
| — State & local income tax offset | +1.67 | +3.62 | +3.74 | +3.86 | +4.00 | +4.06 | +4.72 |
| — ACA PTC + means-tested benefits | +0.71 | +1.59 | +1.60 | +1.63 | +1.65 | +1.66 | +1.72 |
| Surcharge / worker ($) | 400 | 876 | 905 | 931 | 959 | 979 | 1,126 |
| **Net burden / worker ($)** | **322** | **708** | **731** | **752** | **775** | **791** | **909** |

Across all seven runs, the 62-leaf household net-income decomposition reconciles within $1 million in weighted absolute residuals nationwide ($595k–$743k across 124.6 million weighted households). Under H.R. 4289, direct household tax and transfer offsets total **$12.82 billion** (16.9% of the gross surcharge) and employer OASDI/HI/FUTA savings on lower wages total **$1.91 billion** (2.5%), together trimming net household burden by 19.4%. Across the five fixed-age ARC runs (`59+` through `63+`), direct household tax and transfer offsets absorb **16.5% to 16.6%** of the gross surcharge ($27.45 billion at `59+`, $28.41 billion at `60+`, $30.82 billion at `63+`), with employer payroll-tax savings accounting for the rest of the 19.2% gross-to-net gap (rising to 16.8% direct offsets and a 19.3% gross-to-net gap in the illustrative all-worker 1.70% run).

### Distributional Incidence by Income Decile, Age, and State

- **Baseline household income decile:** Ranking households on current-law income, we estimate net burden per worker rises from **$86** in decile 1 ($85 per household) to **$913** in decile 10 ($1,706 per household) under H.R. 4289, and from **$192** in decile 1 to **$1,878** in decile 10 under ARC `60+` ($187 to $1,785 under `59+`; $207 to $2,025 under `62+`). Higher-income workers pay larger dollar amounts because the levy is uncapped, while receiving larger income-tax offsets from higher marginal brackets; lower-income deciles receive a larger share of their offsets through SNAP, WIC, SSI, and ACA premium tax credits.
- **Age incidence:** Under H.R. 4289, workers aged 62–64 average **$542** in surcharges and workers 65+ average **$361** (by the worker's own frame age; grouped by household-head age, workers in households headed by someone aged 62–64 average $477 in surcharges and $385 in net burden, and workers in 65+-headed households average $338 and $272). Under ARC, exempting older cohorts concentrates liability on younger workers: liable workers average **$1,099 to $1,123**, while 65+-headed households still bear small positive net burdens ($203–$217 per worker under `60+`–`62+`) when a younger working spouse or adult child lives in the household.
- **State variation:** For example, under H.R. 4289, net burden per worker ranges from **$305** in Delaware and **$308** in Texas to **$378** in California, **$380** in New Jersey, and **$397** in Washington, reflecting higher state earnings bases and whether the state levies an income tax that offsets wage cuts.
- **Reconciliation with ARC Appendix B.1:** ARC Appendix B.1 reports program-year tax contributions of $184 billion (2025 row: July 2025–June 2026) and $195 billion (2026 row: July 2026–June 2027), corresponding to approximate calendar-2026 interpolations of **$188.6 billion to $189.5 billion**. Our modeled ARC surcharges ($166.25B at `59+` through $185.83B at `63+`, after **$1.25 billion to $1.39 billion** of wage-base pass-through shrinkage and $0.10B–$0.11B of self-employment net-earnings adjustment) trail those interpolations by $2.8 billion to $23.3 billion. Candidate explanations include unadvanced frame ages and birth-cohort earnings dates, OASDI Trustees wage-base projections versus CPS/IRS-calibrated wages, our 0.85%/0.85% employer pass-through assumption, and public-sector/railroad coverage differences.

---

## 5. State Medicaid LTSS Financial Eligibility and §235(h) (Pieces C & B)

### Three-State Household Comparisons (July 2026)

To compare state institutional Medicaid rules on identical applicants apart from microdata wealth imputation, we evaluate ten constructed nursing-facility (30+ consecutive days) household archetypes in Texas, Delaware, and Washington for July 2026 (`results/households/screen.csv`). Main screen inputs are set explicitly (`results/households/inputs.json`), leaving Qualified Income Trusts, SSI cash income, and impairment-related work expenses at zero.

| Constructed Household (July 2026) | Texas (TX) | Delaware (DE) | Washington (WA) | Statutory Driver |
|---|---|---|---|---|
| Single 80yo renter, $1,600/mo SS, $1,500 bank | **Passes** | **Passes** | **Passes** | Below every state's income and $2,000 asset limits |
| Single 80yo renter, **$2,700/mo SS**, $1,500 bank | **Passes** (+$282/mo) | **Fails** (−$195/mo) | **Passes** (+$282/mo) | TX and WA set 300% SSI ($2,982); DE sets 250% SSI ($2,485 after $20 disregard) |
| Single 80yo renter, **$3,300/mo SS**, $1,500 bank | **Fails** (−$318/mo) | **Fails** (−$795/mo) | **Passes** (Medically Needy) | WA routes >300% SSI into Medically Needy ($9,000/mo assumed NF cost; fails at $3,000/mo) |
| Single 80yo homeowner, **$900k equity**, $1,600/mo SS | **Fails** (−$148k) | **Fails** (−$148k) | **Passes** (+$230k) | TX and DE set $752,000 federal minimum equity cap; WA sets $1,130,000 maximum |
| Married couple: 70yo in facility + **working spouse at home** ($48k wages, $60k combined bank, $350k home) | **Fails** (−$25,468 resources) | **Fails** (−$25,468 resources; $350k combined home exempt) | **Passes** (+$14,529 resources) | Resident spouse exempts home equity in all 3 states; WA's $72,529 CSRA floor (+ $2,000 = $74,529) covers $60k, whereas TX and DE's $32,532 floor (+ $2,000 = $34,532) does not |
| Married couple, both 85, same facility 3 months ($2,300/mo combined, $2,400 bank) | **Passes** (unit 2) | **Passes** (unit 2) | **Passes** (two unit-1 budgets) | TX tests couple budget ($3,000 asset cap) with G-6120 fallback to individual $2,000 budgets |

For the married couple with a working community spouse (constructed July 2026 ages, where ARC exempts 62+), a **63-year-old spouse pays $0** under ARC (`−$232` to `−$240` net burden under H.R. 4289), whereas a **58-year-old spouse bears `−$655` to `−$677` net burden** under ARC ($810 combined employer/employee surcharge, `−$376` wage cut, `−$38` federal tax offset).

### Hypothetical WISH Benefits and the §235(h) Disregard

No one vests for WISH benefits in 2026 because H.R. 2082 §235(c) counts quarters of coverage starting in 2026. Evaluating hypothetical steady-state payments of $540/month (6/40 prorated minimum) and $3,600/month (ARC unindexed 2025-dollar benchmark) on fixed 2026 inputs shows the mechanics of proposed §235(h):

- **With §235(h):** WISH payments enter neither countable income nor countable resources, leaving every Medicaid financial determination unchanged.
- **Without §235(h) (counted as monthly income):** Counting $3,600/month disqualifies modest-income Special Income applicants ($1,600/month Social Security) in Texas and Delaware; Washington routes them to `INSTITUTIONAL_MEDICALLY_NEEDY`, where they still pass when facility costs ($9,000/month) exceed combined income.
- **Without §235(h) (one month retained as a resource):** Retaining one month of the **$540 minimum payment** lifts a single applicant's liquid resources from $1,500 to $2,040, breaching the $2,000 resource limit and disqualifying single applicants across all three states.

### Population Wealth-Attribution Sensitivity (Why Population Pass Rates Are Withheld)

Before reporting population-level Medicaid LTSS pass rates across Texas, Delaware, and Washington (1,737 unweighted records aged 65+, including 93 pooled records with CPS self-care difficulty `PEDISDRS == 1`), we pre-registered a validation and stability threshold (`docs/piece-b-validation-rule.md`). On PolicyEngine's current blended wealth imputation (`PolicyEngine/microcosm#1215`), each household's liquid assets (`bank_account_assets`, `stock_assets`, `bond_assets`) sit on one carrier person rather than individual spouses or members. Comparing *carrier* ownership against *pooled* ownership (splitting household liquid assets equally across older marital units and spouses) shifted pass shares among the pooled self-care group by **more than 5 percentage points**, breaching our pre-registered threshold. Because the CPS frame also omits nursing-facility residents, home values, and retirement balances, we withhold population Medicaid pass rates from this summary until person-level wealth attribution lands (`microcosm#1215`) and ground Question 1 in stated household cases.

---

## 6. Steady-State Beneficiary MOOP-Reduction and Dual-Side Interactions (Piece D)

When WISH payments replace qualifying unreimbursed long-term care out-of-pocket expenses (MOOP) in a future steady state, beneficiaries lose part of their medical deductions across federal and state taxes and means-tested transfers. We evaluate six constructed steady-state household archetypes under 2026 rules across **Texas, Delaware, Washington, and New Jersey**—adding New Jersey for its separate 2% gross-income medical-deduction floor (`nj_medical_expense_deduction`) alongside IRC §213's 7.5% federal AGI floor. Because the share of WISH dollars that displaces out-of-pocket spending versus buying additional paid care is an open empirical parameter, we test **100%** and **50%** out-of-pocket offset shares using ARC's unindexed $3,600/month ($43,200/year, 2025 dollars) benchmark and its $540/month ($6,480/year) minimum.

**Statutory and accounting scope:** Eligibility disregards follow proposed H.R. 2082 §235(h); award amounts follow SNAP (7 CFR 273.9) and HUD (24 CFR 5.609 and 5.611) income and deduction rules, excluding WISH cash from SNAP and HUD countable income, applying PolicyEngine US's 10% HOTMA HUD medical floor without phase-in transition relief, and computing dynamic tenant-paid rent (`pre_subsidy_rent − housing_assistance`) for SNAP's shelter deduction. Federal itemized deductions apply IRC §213's 7.5% AGI floor to qualifying unreimbursed care; potential IRC §86 federal taxation of WISH benefits is omitted. In pinned `policyengine-us 2.154.3`, `de_itemized_deductions_unit` omits `medical_expense_deduction`, so Delaware state tax does not respond on itemizers. Modeled SPM net income counts capped housing assistance and leaves the disposition of WISH dollars above the MOOP cut ($31,200 in the voucher case) unmodeled.

### Selected 100% OOP-Offset Results (2026 Rules; Full 40-Row Table in `results/TABLES.md`)

| Household Archetype | State | MOOP Cut ($) | ARC Levy ($) | Fed Tax Δ ($) | State Tax Δ ($) | SNAP Δ ($) | HUD Δ ($) | Incremental Clawback (% MOOP) | Modeled SPM Net Δ ($) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Itemizing retiree, middle** ($80k pension + $24k SS, $72k MOOP, $43.2k WISH) | TX / NJ | 43,200 | – | +7,271 / +6,945 | 0 / 0* | 0 | 0 | 16.8% / 16.1% | +35,929 / +36,255 |
| **Itemizing retiree, high** ($160k pension + $36k SS, $108k MOOP, $43.2k WISH) | TX / NJ | 43,200 | – | +10,042 / +9,866 | 0 / **+2,514** | 0 | 0 | **23.2% / 28.7%** | +33,158 / +30,820 |
| **Modest retiree, SNAP** ($18k SS, $12k MOOP, $6,480 min WISH) | TX / NJ | 6,480 | – | 0 | 0 | **−1,944 / −1,290** | 0 | **30.0% / 19.9%** | +4,536 / +5,190 |
| **Modest retiree, SNAP + HUD voucher** ($18k SS, $12k MOOP, $18k gross rent, $43.2k WISH†) | TX / WA / NJ | 12,000 | – | 0 | 0 | **−2,205 / −3,309 / −1,356** | **−3,060** | **43.9% / 53.1% / 36.8%** | +6,735 / +5,631 / +7,584 |
| **Couple, ARC levy + WISH beneficiary** (72yo $18k SS, $72k MOOP, $43.2k WISH + 58yo $90k wages) | TX / NJ | 43,200 | 1,518‡ | +3,971 / +4,287 | 0 / **+772** | 0 | 0 | **9.4% / 11.9%** | **+37,819 / +36,734** |
| **Comparator couple, ARC levy only** (72yo $18k SS, $0 MOOP, $0 WISH + 58yo $90k wages) | TX / NJ | 0 | 1,518‡ | −85 / −85 | 0 / −40 | 0 | 0 | – | **−1,326 / −1,283** |

*\*For the middle-income single retiree in New Jersey, the $75,000 single-filer pension exclusion leaves $5,000 of taxable pension, below New Jersey's $10,000 filing threshold; the high-income single retiree ($160k pension) exceeds the exclusion cap and pays +$2,514 in New Jersey tax. †Leaves the remaining $31,200 of the $43,200 WISH benefit unmodeled. ‡Combined employer and employee ARC 1.70% surcharge on the 58-year-old spouse's $90,000 wages; incremental clawback holds the ARC levy fixed.*

- **Federal and state §213 tax clawbacks:** Across all four states, itemizing retirees face clawbacks of **15.8% to 28.7%** at 100% OOP offset (**12.0% to 28.7%** across both 100% and 50% offsets). For the high-income retiree in New Jersey, replacing $43,200 of qualifying nursing-facility expenses raises combined federal and state income tax by **$12,380** (28.7% clawback). At a 50% OOP offset ($21,600 MOOP cut), New Jersey's combined clawback drops to **$5,945** (27.5%).
- **SNAP and HUD voucher clawbacks:** For the modest-income voucher renter, eliminating $12,000 of home-care MOOP raises HUD adjusted income, cutting annual housing assistance by **$3,060** (from $15,825 to $12,765) and raising tenant-paid rent from **$2,175 to $5,235**. Removing $12,000 in medical expenses eliminates an **$11,580** SNAP excess medical deduction ($12,000 less twelve $35 monthly disregards); although higher tenant rent raises allowable shelter expense, 50% of higher net income before the shelter deduction rises faster, reducing the actual SNAP excess shelter deduction in all four states. Annual SNAP awards fall from $2,496 to $291 (**−$2,205**) in Texas and Delaware, from $3,600 to $291 (**−$3,309**) in Washington, and from $2,496 to $1,140 (**−$1,356**) in New Jersey, where New Jersey's $95/month minimum-allotment supplement limits the drop. Combined SNAP and HUD clawbacks reach **36.8% to 53.1%** of the $12,000 MOOP cut.
- **Dual-side winners and losers under ARC:** When we compare a working-spouse couple with $90,000 in wages in New Jersey under ARC's 1.70% levy ($1,518 combined employer and employee surcharge), a non-beneficiary comparator starting with $0 MOOP loses **$1,283** in SPM net income (after $124 in lower federal and state income taxes from wage pass-through). A beneficiary couple starting with $72,000 in care MOOP and receiving $43,200 in WISH gains **+$36,734** in SPM net income—after paying the $1,518 ARC levy and **$5,059** in joint federal and New Jersey income-tax increases relative to current law. Holding the ARC levy fixed, the matched MOOP-only tax clawback is **$5,154 (11.93%)** at full offset and **$2,948 (13.65%)** at half offset.

---

## 7. Answers to Brookings' Four Set Questions & Dynamic Roadmap (Questions 2–4)

| Workshop Question | Modeled Today (Batch 1) | Workshop Target (Feb 11, 2027) | Dynamic Microsimulation Design (Post-Workshop) |
|---|---|---|---|
| **1. Eligibility & take-up** | Monthly institutional Medicaid LTSS financial rules in **TX, DE, WA** + §235(h) on stated households | **All 50 states + DC** institutional financial rules + household MOOP and Medically Needy interactions *(+ cross-sectional sensitivity if `microcosm#1215` lands)* | Functional/ADL triggers, multi-month asset spend-down, 60-month transfer look-back, and empirical Medicaid and WISH take-up |
| **2. Use & mix of care** | Not yet modeled | Design specification and empirical parameter priorities | HRS/NHATS-estimated ADL and cognitive onset, duration, mortality, and care-setting transitions (unpaid family, paid home, residential, nursing facility) |
| **3. Payers** | National WISH financing (`H.R. 4289` and `ARC`) + static household MOOP offsets | Financing + household MOOP offsets across expanded states + OASDI-linked monthly waterfall design | Monthly episode waterfall: Medicare post-acute → private wraparound / OOP during waiting period → WISH (from panel QCs and AIME) → remaining LTCI/OOP → state Medicaid net of patient liability |
| **4. Spillovers** | **Mechanical tax-benefit spillovers on payroll financing and household MOOP cuts:** $12.8B–$30.8B direct financing offsets + §213, NJ 2%, SNAP, HUD, and SPM offsets | Same across expanded state screens + explicit empirical elasticity map for discussants | Linked spouse and adult-child caregiver labor-supply responses feeding directly into caregivers' own Social Security accrual, taxes, and transfers, plus private LTCI crowd-out/crowd-in |

### Designing Questions 2–4 on `microcosm-dynamics`

Because H.R. 2082 derives WISH vesting (6–40 quarters of coverage from 2026), waiting periods (12–60 months by AIME percentile), and prorated benefit amounts from Social Security earnings histories, `microcosm-dynamics` integrates naturally with WISH rules:

1. **Care-need transitions (2–3 months, local-only HRS/NHATS workflow):** Estimate onset, severity (2+ ADLs and cognitive impairment), duration, and mortality hazards conditional on age, sex, marital history, earnings history, and prior disability, calibrated to published LTSS prevalence. Existing PSID work-limitation hazards do not substitute for ADL need.
2. **Care setting and WISH filing:** Model annual care setting (unpaid family only, paid home, mixed, residential, nursing facility, unmet need) as a function of family structure (using the panel's marriage and fertility histories), wealth, and state HCBS availability, alongside explicit WISH application and practitioner-certification take-up lags.
3. **OASDI-linked monthly payer waterfall (3–6 months):** For each episode month, apply Medicare skilled-nursing coverage (up to 100 eligible days per benefit period following a qualifying inpatient hospital stay); during the individual's AIME-derived 12–60 month waiting period, apply private wraparound LTCI, out-of-pocket income and asset spend-down, and Medicaid where state rules pass; after the waiting period, pay the QC-prorated WISH benefit before remaining private LTCI, out-of-pocket spend-down, and Medicaid (evaluated monthly by PolicyEngine's 50-state screens net of patient liability and concurrent payers such as VA and WA Cares).
4. **Linked caregiver and LTCI spillovers (3 months):** Link impaired adults to spousal and adult-child caregivers on the same person-period panel so changes in informal care hours alter caregivers' earnings, payroll and income taxes, SNAP/ACA eligibility, and future Social Security PIA accrual automatically, alongside private LTCI crowd-out or front-end wraparound crowd-in.

---

## 8. Empirical Uncertainty Map for Academic Discussants

Table 8 separates the behavioral assumptions currently active in our static runs from the empirical parameters needed for the dynamic LTSS build.

| Parameter / Gap | Active Today? | How It Moves Results | Academic Evidence That Would Reduce Uncertainty |
|---|---|---|---|
| **Employer payroll-tax pass-through (`employee_share`) & labor supply** | **Yes (live)** | Whether employers pass payroll levies into W-2 wages (vs. zero pass-through or nontaxable fringe offsets) governs most of the $12.8B–$30.8B direct W-2 tax-benefit offset; zero hours/retirement elasticity is assumed around ARC's age-61 cutoff | Empirical incidence of uncapped Medicare-style payroll surcharges on wages versus fringe benefits, and older-worker retirement responses to cohort-notched payroll exemptions |
| **OOP crowd-out vs. new paid care ("woodwork") share of WISH benefits** | **Yes (live in Piece D)** | Reducing OOP offset from 100% to 50% cuts the NJ high-retiree §213/state tax clawback from $12,380 to $5,945; care-volume expansion and Medicaid medically needy / spend-down responses to lower MOOP remain open | Causal estimates of how cash LTSS benefits split across replacing out-of-pocket spending, replacing unpaid family care, and expanding paid care volume |
| **Intra-household wealth attribution & missing wealth items** | **Yes (gated Piece B)** | Switching carrier vs. pooled spousal liquid-asset ownership shifts 3-state self-care Medicaid pass rates by more than 5 percentage points; CPS omits home equity, retirement balances, and nursing-home residents | Imputation or HRS/SCF linkage methods for person-level spousal asset ownership and housing equity among 65+ households |
| **Medicaid LTSS take-up, dynamic spend-down & asset sheltering** | Dynamic design | Governs CBO's primary Medicaid fiscal offset | Empirical Medicaid LTSS take-up rates among financially eligible seniors and asset-transfer / spend-down responses to catastrophic backstop insurance |
| **Private LTCI crowd-out vs. front-end wraparound crowd-in** | Dynamic design | Determines whether private insurers cover WISH's 12–60 month waiting period or shrink further | Demand elasticity for finite-duration (1–5 year) private wraparound LTCI paired with a federal catastrophic tail |
| **Informal caregiver labor supply & long-tail ADL durations** | Dynamic design | Drives Question 4 caregiver earnings/OASDI spillovers and 75-year trust-fund tail costs beyond year 5 | Linked parent-child caregiving labor-supply elasticities (intensive and extensive margins) and post-2020 cohort dementia/ADL tail-duration hazards |

---

## 9. Comparison of Assumptions Across Session 1 WISH Analyses

| Dimension | Morningstar (*WISH Granted*, Aug 2025) | ARC / Oliver Wyman / GCG (26 Jun 2026) | PolicyEngine (`wish-ltss-exercise`, Dec 2026) |
|---|---|---|---|
| **Primary objective** | Household retirement wealth adequacy | 75-year actuarial solvency & funding rate | Unified federal/state tax-benefit incidence & eligibility interactions |
| **Financing modeled** | Financing omitted (notes prior 0.6% rate) | Solved **1.70%** uncapped rate; **61+ at 30 Jul 2025 start exempt**; no employer/employee split specified | Both **H.R. 4289 (0.3%+0.3% / 0.6% SE, all)** and **ARC (0.85%+0.85% / 1.70% SE across 59+..63+)** |
| **Benefit benchmark** | $4,000/mo indexed to LTSS costs | $3,600/mo (2025$), age 65 start, 6–40 QC proration | Evaluates ARC's unindexed $3,600/mo full & $540/mo minimum (2025$) on static screens & MOOP offsets under 2026 rules |
| **Tax & transfer offsets** | Proprietary retirement simulator (no federal/state budget offsets) | Aggregate OASDI-style wage base | Full federal/state income tax (§213, NJ 2%), OASDI/HI, ACA PTC, SNAP, HUD, SSI, SPM |
| **Medicaid baseline** | Counts net home equity in spend-down; 50% CSRA; 300% SSI HCBS; no unpaid care | Reductions in Medicaid LTSS beneficiary counts attributable to lower asset spend-down (3%/8%/6%/1% by lifetime income after 2060) | Statutory monthly institutional screens in TX, DE, WA (50-state + DC expansion targeted for Feb 11) |
| **Primary data** | HRS health-state transitions + Morningstar retirement model | RAND HRS, NHIS, NHATS, OASDI Trustees projections | Pooled CPS ASEC 2022–2024 calibrated to IRS/Census (`populace_us_2024.h5`); PSID/SSA dynamic core in progress |

---

## 10. Limits and Reproducibility Appendix

### Key Limits
- **Static labor supply and 2026 financing horizon:** Piece A models 2026 financing incidence alone (`Health costs = $0.00B` because no cohort vests under §235(c) in 2026) and holds hours, earnings before employer pass-through, and self-employment fixed.
- **Frame age reference:** `populace_us_2024.h5` carries unadvanced 2022–2024 CPS `A_AGE` into 2026, so ARC's exemption is presented across five parallel fixed frame-age sensitivities (`59+` through `63+`).
- **Household universe and financial-only screens:** The CPS file omits nursing-facility residents, home values, and retirement balances. We withhold population Medicaid pass rates from this summary because carrier-versus-pooled spousal asset attribution shifts pooled self-care pass shares by more than 5 percentage points (`microcosm#1215`). The Medicaid screen models monthly financial eligibility only (no functional/ADL criteria, dynamic spend-down, 60-month look-back, patient liability, or take-up).
- **Omitted benefit taxation and state tax gap:** Federal taxation of WISH benefits under IRC §86 is omitted pending statutory confirmation. At pinned `policyengine-us 2.154.3`, `de_itemized_deductions_unit` omits `medical_expense_deduction`.

### Reproducing Every Number
All source code, tests, inputs, and cleared aggregate tables live in https://github.com/PolicyEngine/wish-ltss-exercise (see [README.md](https://github.com/PolicyEngine/wish-ltss-exercise/blob/main/README.md) for the full runnable command sequence with all flags, and [results/TABLES.md](https://github.com/PolicyEngine/wish-ltss-exercise/blob/main/results/TABLES.md) for the complete tables).

- **Packages:** `policyengine-us==2.154.3` (verified byte-identical across 22,516 files to upstream commit `fa8c98f4cf677f8c560dad449626fa72167ef33e`), `policyengine-core==3.38.0`, Python 3.13 (`uv.lock`).
- **Dataset:** `hf://datasets/policyengine/populace-us/populace_us_2024.h5@populace-us-2024-spm-20260909`, SHA-256 `6496cc4393d4d3c6574f76eca231de5898c803b9067645591fd5c4d3e65aee84`.
- **Primary statutory and report sources:** H.R. 2082 (119th Cong., GovInfo SHA-256 `f92844c4…`), H.R. 4289 (117th Cong., GovInfo SHA-256 `d274facb…`), ARC/Oliver Wyman/GCG (26 June 2026, SHA-256 `95b9b986…`), Morningstar *WISH Granted* (August 2025, SHA-256 `0da6b68a…`).
