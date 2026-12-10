# WISH Act financing, Medicaid financial eligibility and tax-benefit interactions

PolicyEngine, for Session 1 of the Workshop on Modeling the Effects of Changes to Long-Term Services and Supports, 11 February 2027

> Draft for discussion, not for circulation.

PolicyEngine US is an open-source microsimulation model of federal and state taxes and benefits, and we're adding dynamic microsimulation to it. For this workshop, we traced the Well-Being Insurance for Seniors to be at Home (WISH) Act, H.R. 2082, through the tax and benefit system. We followed both of its sides: the workers who would pay for it and the older people who would draw on it. We built most of what follows by applying tax and benefit law to stated households and a national population file. Our results therefore bear mainly on the workshop's fourth question, on spillovers, and on part of its first, on eligibility.

We estimate that a 0.6% payroll levy, the rate in the 117th Congress's version of the bill, would raise $75.8 billion in 2026 and lower household net income by $61.1 billion. Lower income and payroll taxes and higher benefits on the reduced wages account for the difference, about a fifth of the levy. We estimate the same share under the 1.70% rate that Actuarial Research Corporation (ARC), Oliver Wyman and GCG solved for. States sort identical nursing-facility applicants differently under their Medicaid rules: an 80-year-old with $2,700 a month of Social Security qualifies in Texas and Washington and fails Delaware's income test. And when WISH payments replace out-of-pocket care spending, beneficiaries lose medical deductions in the income tax, SNAP and housing assistance. For example, a Texas renter on SNAP with a housing voucher who stops paying $12,000 a year for home care keeps $6,735 of it.

Our results depend most on three assumptions: how much of the employer's share of the levy reaches wages, how much of a WISH payment replaces spending rather than buying more care, and which member of a household owns its savings.

## The workshop's four questions

| Question | What these results cover | Where we're extending the model |
|---|---|---|
| 1. Eligibility and take-up | Monthly Medicaid long-term services and supports (LTSS) financial rules for stated households in Texas, Delaware and Washington: income, resources, home equity and spousal allowances, with and without the WISH disregard | The same screen in more states, and take-up and spend-down over time in the dynamic model |
| 2. Use and mix of care | Not modeled | Care-need onset, duration and setting in the dynamic model |
| 3. Payers | Who pays the WISH levy in 2026, and how lower out-of-pocket spending moves taxes and benefits | A month-by-month sequence of payers over each care episode |
| 4. Spillovers | Income and payroll taxes, ACA premium tax credits and means-tested benefits, as the levy lowers wages and as WISH lowers out-of-pocket spending | Family caregivers' earnings, taxes, benefits and Social Security accrual; private long-term care insurance |

## The model and data

PolicyEngine US computes federal income and payroll taxes, state income taxes, ACA premium tax credits, SNAP, housing assistance, SSI and the Supplemental Poverty Measure (SPM) for each household. Since November 2026 it has also included a monthly financial screen for Medicaid LTSS: the release we pin covers Texas, Delaware and Washington, and the current release covers 30 states. The screen tests income, resources, home equity and spousal allowances. It doesn't test functional need, model spend-down across months, apply the five-year transfer look-back or compute patient liability, and it doesn't predict take-up.

For national figures, we run PolicyEngine's 2024 population file, built from the 2022 to 2024 Current Population Survey Annual Social and Economic Supplement, for 2026. The survey covers people living in households, so the file has no one in a nursing facility, and it records neither home values nor retirement-account balances. It also keeps each person's age from the survey year.

## The WISH Act and two financing designs

Representatives Suozzi and Moolenaar introduced H.R. 2082 on 11 March 2025. It adds a long-term care benefit to Title II of the Social Security Act. A person qualifies at Social Security's retirement age once a licensed health care practitioner certifies them as chronically ill under the tax code's long-term care definition (26 U.S.C. 7702B(c)(2)), if they're expected to stay that way for at least a year or until death. Benefits start after a waiting period of 12 to 60 months that rises with lifetime earnings. Workers earn a prorated benefit with six quarters of coverage from 2026 on, and the full benefit with 40. The Secretary of Health and Human Services sets the full benefit at an estimate of the national median cost of six hours a day of paid personal assistance. Under section 235(h), federal and federally funded programs may not count the payments as income or resources when they decide eligibility.

Under H.R. 2082, Congress appropriates $12 million a year in fiscal years 2026 to 2028 to set up the program and pay benefits, and adds no tax. We model two financing designs:

- **H.R. 4289 (117th Congress), section 5:** 0.3% on employees and 0.3% on employers, on all wages, and 0.6% on self-employment income, with no cap.
- **ARC, Oliver Wyman and GCG (26 June 2026):** the 1.70% rate on earnings that they estimate would fund a benefit of $3,600 a month, in 2025 dollars, over a 75-year projection. Their projection excludes people 61 or older at the program's start on 30 July 2025 from both taxes and benefits. They don't split the rate between employers and workers, so we split it evenly.

## Who pays in 2026

We assume employers hold their federal payroll cost for each worker fixed, so they pass their half of the levy to workers as lower wages. With lower wages, employers and workers both owe less of the existing payroll taxes, and workers owe less income tax and qualify for more benefits. Hours, employment and self-employment income stay where they are. Because the population file keeps survey-year ages, we run ARC's exemption at every cutoff from 59 and older to 63 and older; the table shows the two ends and ARC's nominal 61.

| 2026, $ billions unless noted | H.R. 4289, 0.6% | ARC 1.70%, exempt 59+ | ARC 1.70%, exempt 61+ | ARC 1.70%, exempt 63+ |
|---|---:|---:|---:|---:|
| Workers who pay, millions | 189.7 | 151.3 | 159.1 | 165.4 |
| Levy | 75.82 | 166.25 | 176.59 | 185.83 |
| Change in household net income | −61.09 | −134.41 | −142.74 | −150.18 |
| Lower wages | −33.21 | −73.36 | −77.95 | −81.99 |
| Employee and self-employment levy | −40.71 | −88.50 | −94.01 | −99.01 |
| Lower existing payroll taxes | +2.45 | +5.46 | +5.77 | +6.05 |
| Lower federal income tax | +7.98 | +16.79 | +17.96 | +19.06 |
| Lower state and local income tax | +1.67 | +3.62 | +3.86 | +4.06 |
| Higher premium tax credits and benefits | +0.71 | +1.59 | +1.63 | +1.66 |
| Net burden per worker who pays, $ | 322 | 888 | 897 | 908 |

Under H.R. 4289, households get $12.82 billion of the $75.82 billion levy back through lower taxes and higher benefits. Because employers also owe less existing payroll tax on the lower wages, they cut wages $1.91 billion less than the employer levy. Household net income therefore falls by 81% of the levy. Under ARC's rate, households get back 16.5% to 16.6% of the levy at every cutoff, and their net income again falls by about 81% of it.

The levy has no cap, so the burden rises with income. Under H.R. 4289, we estimate that net burden per worker rises from $86 in the bottom tenth of households by income to $913 in the top tenth. Under ARC with the 61+ exemption, it rises from $200 to $1,928, counting exempt workers in each tenth. Across states, H.R. 4289's net burden per worker runs from $229 in Mississippi to $450 in the District of Columbia.

ARC's Appendix B.1 projects $184 billion of contributions for the year from July 2025 and $195 billion for the year from July 2026, or about $189 billion for calendar 2026. Our levy estimates fall short of that by $2.8 billion to $23.3 billion across the cutoffs, and by $12.0 billion to $12.9 billion at 61 and older. We haven't yet divided that gap among four candidates: survey-year ages, ARC's wage projections from the Social Security Trustees, our even split between employers and workers, and coverage of public-sector and railroad employees.

## Medicaid financial eligibility in three states

We ran stated households through PolicyEngine US's monthly screen for July 2026, each with an applicant who has spent at least 30 days in a nursing facility. Texas and Washington set the special income limit at 300% of the SSI benefit rate, $2,982 a month, and Delaware sets it at 250%, $2,485, after a $20 disregard. Texas and Delaware cap home equity at $752,000, the federal minimum, and Washington at $1,130,000, the federal maximum.

| Applicant in a nursing facility, July 2026 | Texas | Delaware | Washington |
|---|---|---|---|
| Single, 80, $1,600 a month of Social Security, $1,500 of savings | Qualifies | Qualifies | Qualifies |
| Same, with $2,700 a month | Qualifies | Fails income test by $195 | Qualifies |
| Same, with $3,300 a month | Fails income test by $318 | Fails income test by $795 | Qualifies as medically needy at $9,000 a month of care costs |
| $1,600 a month, with $12,000 of savings | Fails resource test | Fails resource test | Fails resource test |
| $1,600 a month, owns a $900,000 home | Fails home-equity test | Fails home-equity test | Qualifies |
| 70, spouse at home earning $48,000, $60,000 of savings, $350,000 home | Fails resource test by $25,468 | Fails resource test by $25,468 | Qualifies |
| Couple, both 85, in the same facility for three months | Both qualify | Both qualify | Both qualify |

Washington moves applicants above its income limit to a medically needy pathway that compares income with the cost of care: the $3,300 applicant qualifies at $9,000 a month and fails at $3,000. For the couple with a spouse at home, all three states exempt the home. Texas and Delaware let the spouse keep $32,532 of savings, the federal minimum allowance, on top of the applicant's $2,000, while Washington lets the spouse keep $72,529, so $60,000 passes only there.

No one could draw a WISH benefit in 2026, since quarters of coverage start counting that year, so we ran these households with hypothetical payments of ARC's $3,600 a month and the six-quarter minimum of $540. With section 235(h) in place, every result stays as it was. If states counted $3,600 a month as income, the $1,600 applicant would fail the income test in Texas and Delaware, and Washington would move them to its medically needy pathway, where they qualify at $9,000 of care costs. Counted as income, even the $540 minimum would put the $2,700 applicant in Texas over the limit. And if the $1,500 applicant held one $540 payment for a month, the states would count $2,040 of savings, over the $2,000 limit in all three.

## What beneficiaries lose when out-of-pocket spending falls

When households use WISH payments in place of their own money for care, they can deduct less medical spending in the income tax, SNAP and housing assistance. We ran six households in a future steady state under 2026 rules. In each, the household uses either all or half of the payment in place of out-of-pocket spending, up to what it spends. We assume agencies leave WISH payments out of SNAP and housing income, as section 235(h) requires for eligibility. We also leave the payments out of federal taxable income, since H.R. 2082 doesn't say whether the income tax applies to them under section 86, as it does to other Title II benefits. The table shows full replacement in three states: Texas, which has no income tax; New Jersey, whose income tax has its own medical deduction; and Washington, where the SNAP households start with larger benefits.

| Household | State | Out-of-pocket cut, $ | Tax and benefit changes, $ | Share of the cut | Change in SPM resources, $ |
|---|---|---:|---|---:|---:|
| Retiree, $160,000 pension and $36,000 Social Security, $108,000 of nursing-facility costs, itemizes | Texas | 43,200 | Federal income tax +10,042 | 23% | +33,158 |
| Same | New Jersey | 43,200 | Federal +9,866; state +2,514 | 29% | +30,820 |
| Retiree, $80,000 pension and $24,000 Social Security, $72,000 of costs, itemizes | Texas | 43,200 | Federal +7,271 | 17% | +35,929 |
| Retiree on SNAP, $18,000 Social Security, $12,000 of home care, $540 minimum benefit | Texas / Washington / New Jersey | 6,480 | SNAP −1,944 / −2,820 / −1,290 | 30% / 44% / 20% | +4,536 / +3,660 / +5,190 |
| Renter on SNAP with a housing voucher, $18,000 Social Security, $12,000 of home care, full benefit | Texas / Washington / New Jersey | 12,000 | Housing −3,060; SNAP −2,205 / −3,309 / −1,356 | 44% / 53% / 37% | +6,735 / +5,631 / +7,584 |
| Couple: beneficiary, 72, with $72,000 of care costs; spouse, 58, earning $90,000 and paying ARC's levy | Texas / New Jersey | 43,200 | Levy 1,518; federal +3,971 / +4,287; state 0 / +772 | 9% / 12% | +37,819 / +36,734 |
| Same couple with no care costs and no benefit | Texas / New Jersey | 0 | Levy 1,518; federal −85 / −85; state 0 / −40 | | −1,326 / −1,283 |

Census subtracts out-of-pocket medical spending when it measures SPM resources, so a cut in spending raises them. We count each payment only through the spending it replaces; for the voucher household, we leave the other $31,200 of its $43,200 payment out of the calculation. For the couple, we compute the share of the cut with the levy held fixed.

Itemizers can deduct medical spending above 7.5% of adjusted gross income from federal taxable income. Replacing $43,200 of nursing-facility costs raises the higher-income retiree's federal income tax by $10,042 in Texas, 23% of the cut. New Jersey lets them deduct spending above 2% of gross income, so the same cut adds $2,514 of state tax there. At half replacement, the Texas figure falls to $4,858 and New Jersey's combined figure to $5,945, close to the same shares.

Lower-income households lose SNAP and housing assistance the same way. Under SNAP, older people deduct medical spending above $35 a month, so a household that stops spending $12,000 a year on home care loses an $11,580 deduction. Housing agencies deduct medical spending above 10% of income, the threshold the Housing Opportunity Through Modernization Act set; we apply it without the phase-in relief some existing tenants get. The voucher holder's assistance falls by $3,060, and their rent rises from $2,175 to $5,235 a year. Across the three states, the household loses 37% to 53% of the cut in SNAP and housing assistance, and New Jersey, which guarantees $95 a month of SNAP, shows the smallest loss.

## What we pin down and where research would help

Most of the figures above follow from tax and benefit law once we set a household's circumstances. We make behavioral assumptions in three places today, and the dynamic model adds three more.

| Assumption | How it enters | Evidence that would help |
|---|---|---|
| Employer pass-through | We pass all of the employer's half to workers through wages. With less pass-through, wages fall by less than the $33 billion to $82 billion we estimate, and so do the tax and benefit changes that follow. | How uncapped payroll levies divide among wages, other compensation and employers, including for older workers near an age cutoff |
| How much of a WISH payment replaces out-of-pocket spending | We run full and half replacement and leave the rest of each payment out of the calculation. | Causal estimates of how cash LTSS benefits divide among out-of-pocket spending, unpaid care and additional paid care |
| Which household member owns its savings | The population file records a household's bank, stock and bond assets on one person. We ran everyone 65 or older in the three states through the screen as if each had entered a nursing facility. When we spread those assets evenly across the household's couples and single people with someone 65 or older, and then between spouses, pass rates among people with a self-care difficulty moved by more than 5 percentage points, so we report household cases here. | Ways to attribute assets to individual spouses, and to add home equity and retirement accounts to survey-based files |
| Medicaid take-up and spend-down | Dynamic model | Take-up among financially eligible older people, and how spend-down and asset transfers respond to a public catastrophic benefit |
| Private long-term care insurance | Dynamic model | Demand for one- to five-year policies that cover WISH's waiting period |
| Family caregivers | Dynamic model | How spouses' and adult children's work responds to a parent's care needs and to paid-care benefits |

## Extending to questions 2 and 3

Under H.R. 2082, vesting, the waiting period and the benefit all depend on Social Security earnings records: quarters of coverage from 2026, and an earnings percentile among people turning 62. A dynamic model that simulates those histories can apply the rules directly. Our design adds four pieces:

1. **Care need.** Onset, severity (two or more limitations in activities of daily living, or severe cognitive impairment), duration and death, by age, sex, marital history, earnings and prior disability, estimated from longitudinal surveys of older adults and calibrated to published prevalence.
2. **Care setting.** Unpaid family care, paid home care, residential care, a nursing facility or unmet need, by family structure, wealth and each state's home and community-based services, along with lags in WISH applications and certification.
3. **Payers, month by month.** Medicare's skilled-nursing days after a qualifying hospital stay; out-of-pocket spending, private insurance and Medicaid during the WISH waiting period; then the prorated WISH benefit ahead of remaining private insurance, out-of-pocket spending and Medicaid, with PolicyEngine's state screens deciding Medicaid each month.
4. **Caregivers.** Links from each person needing care to spouses and adult children in the same simulation, so that changes in unpaid care hours move caregivers' earnings, taxes, benefits and future Social Security benefits.

## Reproducing the results

The code, inputs, tests and full tables are at https://github.com/PolicyEngine/wish-ltss-exercise, whose README lists the commands and whose `results/TABLES.md` holds every figure above. We ran `policyengine-us` 2.154.3 and `policyengine-core` 3.38.0 on `populace_us_2024.h5` at revision `populace-us-2024-spm-20260909`. Bill texts: [H.R. 2082](https://www.congress.gov/bill/119th-congress/house-bill/2082/text) (119th Congress) and [H.R. 4289](https://www.congress.gov/bill/117th-congress/house-bill/4289/text) (117th Congress). We use ARC, Oliver Wyman and GCG's analysis of 26 June 2026.
