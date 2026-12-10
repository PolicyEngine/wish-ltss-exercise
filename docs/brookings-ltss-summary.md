# WISH Act financing, Medicaid financial eligibility and tax-benefit interactions

PolicyEngine, for Session 1 of the Workshop on Modeling the Effects of Changes to Long-Term Services and Supports, 11 February 2027

> Draft for discussion, not for circulation.

We used PolicyEngine US, an open-source microsimulation model of federal and state taxes and benefits, to trace the Well-Being Insurance for Seniors to be at Home (WISH) Act, H.R. 2082, through the tax and benefit system. We followed both of its sides: the workers who would pay for it and the older people who would draw on it. The results answer part of the workshop's first question, on eligibility, and part of its third, on payers. They show which applicants pass Medicaid's financial tests in three states, and how taxes and benefits change when WISH payments stand in for out-of-pocket spending. We also estimate who would bear a payroll levy that funds WISH.

We estimate that a 0.6% payroll levy, the rate in the 117th Congress's version of the bill, would raise $75.8 billion in 2026 and lower household net income by $61.1 billion, or 81% of the levy. Lower taxes and higher benefits on the reduced wages make up most of the difference. Household net income falls by the same 81% under the 1.70% rate that Actuarial Research Corporation (ARC), Oliver Wyman and GCG estimate would fund WISH.

Medicaid's financial rules sort the same applicant differently from state to state. For example, an 80-year-old in a nursing facility with $2,700 a month of Social Security and $1,500 in savings passes the financial screen in Texas and Washington and fails Delaware's income test. And when WISH payments replace out-of-pocket care spending, beneficiaries can deduct less medical spending in the income tax, SNAP and housing assistance. If WISH covers $12,000 a year of home care for a Texas renter on SNAP with a housing voucher, the renter loses $2,205 of SNAP and $3,060 of housing assistance, so their resources under the Supplemental Poverty Measure (SPM) rise by $6,735.

Two assumptions shape these results: how much of the employer's share of the levy reaches wages, and how much of a WISH payment replaces out-of-pocket spending rather than buying more care.

## The workshop's four questions

| Question | What these results cover | What we plan |
|--------------|--------------------------------------------------|------------------------------------|
| 1. Eligibility and take-up | Medicaid's monthly financial tests (income, resources, home equity and spousal allowances) for illustrative nursing-facility applicants in Texas, Delaware and Washington, with and without the WISH disregard. We set each applicant's care needs and don't model take-up or spend-down. | The same tests in more states, and take-up and spend-down over time |
| 2. Use and mix of care | Not modeled. Our examples set each household's care setting and costs. | When care needs begin, how long they last, and the mix of paid and unpaid care |
| 3. Payers | Our examples set what households spend out of pocket. WISH payments replace some of that spending, and the Medicaid screen shows who could qualify financially. | Payers month by month over each care episode |
| 4. Spillovers | Not yet for caregivers, other health costs or private insurance. We estimate spillovers to income and payroll taxes, ACA premium tax credits and means-tested benefits. | Caregivers' earnings, taxes, benefits and Social Security; private long-term care insurance |

## The model and data

PolicyEngine US computes federal income and payroll taxes, state income taxes, ACA premium tax credits, SNAP, housing assistance, SSI and SPM resources for each household. Since November 2026 it has also included a monthly financial screen for Medicaid long-term services and supports (LTSS). We use the Texas, Delaware and Washington rules in the release we pin, 2.154.3; release 2.201.4, published 10 December 2026, has financial rules for 30 states. The screen tests income, resources, home equity and spousal allowances. It doesn't test functional need, model spend-down across months, apply the five-year transfer look-back or compute patient liability, and it doesn't predict take-up. Each month stands alone.

For national figures, we run PolicyEngine's 2024 population file, built from the 2022 to 2024 Current Population Survey Annual Social and Economic Supplement, for 2026. The survey covers people living in households, so the file has no one in a nursing facility, and it records neither home values nor retirement-account balances. It also keeps each person's age from the survey year.

## The WISH Act and two financing designs

Representative Suozzi, with Representative Moolenaar, introduced H.R. 2082 on 11 March 2025. It adds a long-term care benefit to Title II of the Social Security Act. A person qualifies once they've reached Social Security's retirement age and earned six quarters of coverage from 2026 on. A licensed health care practitioner must also certify them as chronically ill under the tax code's definition (26 U.S.C. 7702B(c)(2)), with the condition expected to last at least a year or until death. Benefits start after a waiting period of 12 to 60 months, which rises with the person's average indexed monthly earnings. The Secretary of Health and Human Services sets the full benefit at an estimate of the national median cost of six hours a day of paid personal assistance, indexed to long-term care wages. People with 40 quarters of coverage get the full benefit, and others get one-fortieth of it per quarter. Under section 235(h), federal and federally funded programs may not count the payments as income or resources when they decide eligibility.

H.R. 2082 would appropriate $12 million a year in fiscal years 2026 to 2028 to set up the program and pay benefits, and it adds no tax. We model two financing designs:

- **H.R. 4289 (117th Congress), section 5:** 0.3% on employees and 0.3% on employers, on covered wages, and 0.6% on self-employment income, with no cap. The bill also reaches state and local employees hired before April 1986 and railroad workers; we approximate its base with the model's payroll tax bases. It would have excluded the benefits from gross income in a new section 86A of the tax code.
- **ARC, Oliver Wyman and GCG (26 June 2026):** a 1.70% rate on uncapped wages and self-employment income, which they estimate would fund benefits over a 75-year projection. They assume benefits start at 65, with a maximum of $3,600 a month in 2025 dollars, indexed to wage growth. People 61 or older at the program's start on 30 July 2025 neither pay nor receive benefits. ARC doesn't split the rate, so we apply 0.85% each to employees and employers and 1.70% to self-employment income.

## Who pays in 2026

We hold each employer's federal payroll cost per worker fixed. Employers therefore cut wages by their share of the levy, less the existing payroll taxes they save on the lower wages. With lower wages, workers owe less in existing payroll and income taxes, and some qualify for more benefits. Hours, employment and self-employment income stay where they are. ARC exempts people 61 or older on 30 July 2025, but the population file keeps each person's age from a 2022 to 2024 survey year. We therefore run the exemption at every survey-age cutoff from 59 and older to 63 and older, and the table shows both ends and the middle.

| 2026, change from current law, $ billions unless noted | H.R. 4289, 0.6% | ARC 1.70%, survey age 59+ exempt | ARC 1.70%, survey age 61+ exempt | ARC 1.70%, survey age 63+ exempt |
|--------------------------------|-----------------:|-----------------:|-----------------:|-----------------:|
| Workers subject to the levy, millions | 189.7 | 151.3 | 159.1 | 165.4 |
| Levy, including self-employment | 75.82 | 166.25 | 176.59 | 185.83 |
| Household net income | −61.09 | −134.41 | −142.74 | −150.18 |
| Wages | −33.21 | −73.36 | −77.95 | −81.99 |
| Employee and self-employment levy | −40.71 | −88.50 | −94.01 | −99.01 |
| Existing payroll taxes | +2.45 | +5.46 | +5.77 | +6.05 |
| Federal income tax | +7.98 | +16.79 | +17.96 | +19.06 |
| State and local income tax | +1.67 | +3.62 | +3.86 | +4.06 |
| Premium tax credits and benefits | +0.71 | +1.59 | +1.63 | +1.66 |
| Net burden per worker subject to the levy, $ | 322 | 888 | 897 | 908 |

Under H.R. 4289, lower taxes and higher benefits offset $12.82 billion of the $75.82 billion levy. Employers' savings on existing payroll taxes shrink the wage cut by another $1.91 billion, so household net income falls by 81% of the levy. Under ARC's rate, taxes and benefits offset 16.5% to 16.6% of the levy at every cutoff, and household net income again falls by about 81% of it.

The levy has no cap, so it rises with earnings. We estimate that net burden per worker rises from $86 in the lowest decile of household income to $913 in the highest under H.R. 4289. Under ARC with survey ages 61 and older exempt, it rises from $200 to $1,928, counting exempt workers in each decile. Across states, H.R. 4289's net burden per worker runs from $229 in Mississippi to $450 in the District of Columbia.

ARC's Appendix B.1 projects contributions of $184 billion for the program year from July 2025 and $195 billion for the year from July 2026, which weight to $188.6 billion to $189.5 billion for calendar 2026. Our levy estimates fall short of that by $2.8 billion to $23.3 billion across the cutoffs, and by $12.0 billion to $12.9 billion with survey ages 61 and older exempt. Four differences could account for the gap: survey-year ages, ARC's wage projections, the smaller wage base after employers pass on their share, and our approximation of the covered base.

## Medicaid financial eligibility in three states

We ran illustrative households through PolicyEngine US's monthly screen for July 2026. Each applicant has spent at least 30 days in a nursing facility and has no qualified income trust. Texas and Washington compare income with $2,982 a month, 300% of the SSI federal benefit rate. Delaware deducts $20 from income and compares the rest with $2,485, 250% of the rate. Texas and Delaware cap home equity at $752,000, the federal minimum, and Washington at $1,130,000, the federal maximum.

| July 2026 nursing-facility financial screen | Texas | Delaware | Washington |
|----------------------------------------|--------------------|--------------------|--------------------|
| Single, 80, $1,600 a month of Social Security, $1,500 of savings | Passes | Passes | Passes |
| Same, with $2,700 a month | Passes | Fails income test by $195 | Passes |
| Same, with $3,300 a month | Fails income test by $318 | Fails income test by $795 | Passes as medically needy, with care assumed to cost $9,000 a month |
| $1,600 a month, with $12,000 of savings | Fails resource test | Fails resource test | Fails resource test |
| $1,600 a month, owns a $900,000 home outright that nobody lives in | Fails home-equity test | Fails home-equity test | Passes |
| 70, $1,500 a month; spouse at home earning $48,000 a year; $60,000 of combined savings; $350,000 home | Fails resource test by $25,468 | Fails resource test by $25,468 | Passes |
| Couple, both 85, in the same facility for three months, $1,400 and $900 a month, $1,200 of savings each | Both pass | Both pass | Both pass |

Washington moves applicants above its income limit to a medically needy pathway that compares their income, net of medical expenses, with the cost of care. The $3,300 applicant passes when care costs $9,000 a month and fails at $3,000. For the couple with a spouse at home, all three states exempt the home. Texas and Delaware let this spouse keep $32,532 of savings, the federal minimum allowance, on top of the applicant's $2,000, while Washington lets them keep $72,529, so the couple's $60,000 passes only there. Texas and Delaware test the same-facility couple together, and Washington tests each spouse alone.

The tax side of WISH moves separately. These households carry 2026 ages, so ARC's exemption covers people 62 and older. A 58-year-old spouse earning $48,000 bears a combined ARC levy of $810, a 63-year-old spouse bears none, and neither changes the applicant's screen.

No one could draw a WISH benefit in 2026, because quarters of coverage start counting that year and nobody reaches six. We ran these households with two hypothetical monthly payments, ARC's $3,600 benchmark and six-fortieths of it, $540, holding their income, savings and care costs fixed. With section 235(h), no result changes. If states counted $3,600 a month as income, the $1,600 applicant would fail the income test in Texas and Delaware, and Washington would move them to its medically needy pathway, where they pass at $9,000 of care costs. Counted as income, even $540 a month would put the $2,700 applicant in Texas over the limit. And if the $1,500 applicant held one $540 payment for a month, the states would count $2,040 of savings, over the $2,000 limit in all three. Payments that cut medical spending could also change medically needy results and spend-down, which these fixed-input runs leave out.

## Taxes and benefits when out-of-pocket spending falls

When households use WISH payments in place of their own money for care, they can deduct less medical spending in the income tax, SNAP and housing assistance. We ran five households in a future steady state under 2026 rules, with ARC's $3,600 a month ($43,200 a year) or $540 a month ($6,480 a year). Each household uses either all or half of the payment in place of out-of-pocket spending, up to what it spends. Section 235(h) bars counting WISH when agencies decide eligibility; we also leave the payments out when we compute SNAP and housing benefit amounts, which the bill doesn't address. We leave them out of federal taxable income as well, since H.R. 2082 is silent on their tax treatment. The table shows annual results when the whole payment replaces spending, in three states: Texas, which has no income tax; New Jersey, whose income tax has its own medical deduction; and Washington, where the SNAP households start with larger benefits.

| Household, annual | State | Out-of-pocket cut, $ | Higher taxes or lower benefits, $ | Share of the cut | Change in SPM resources, $ |
|------------------------------|------------|----------:|---------------------|----------:|-------------:|
| Retiree, $160,000 pension and $36,000 Social Security, $108,000 of nursing-facility costs, itemizes | Texas | 43,200 | Federal income tax 10,042 | 23% | +33,158 |
| Same | New Jersey | 43,200 | Federal 9,866; state 2,514 | 29% | +30,820 |
| Retiree, $80,000 pension and $24,000 Social Security, $72,000 of costs, itemizes | Texas | 43,200 | Federal income tax 7,271 | 17% | +35,929 |
| Retiree on SNAP, $18,000 Social Security, $12,000 of home care, $540 a month of WISH | Texas / Washington / New Jersey | 6,480 | SNAP 1,944 / 2,820 / 1,290 | 30% / 44% / 20% | +4,536 / +3,660 / +5,190 |
| Renter on SNAP with a housing voucher, $18,000 Social Security, $18,000 gross rent, $12,000 of home care, $3,600 a month of WISH | Texas / Washington / New Jersey | 12,000 | Housing 3,060; SNAP 2,205 / 3,309 / 1,356 | 44% / 53% / 37% | +6,735 / +5,631 / +7,584 |
| Couple paying ARC's levy: beneficiary, 72, $18,000 Social Security and $72,000 of care costs; spouse, 58, earning $90,000 | Texas / New Jersey | 43,200 | Income taxes 4,062 / 5,154 | 9% / 12% | +39,138 / +38,046 |

Census subtracts out-of-pocket medical spending when it measures SPM resources, so a cut in spending raises them. We count each payment only through the spending it replaces; for the voucher household, we leave the other $31,200 of its $43,200 payment out of the calculation. For the couple, we hold ARC's levy in place in both runs: the spouse's wages fall $705, and the combined employer and employee levy comes to $1,518. With no care costs at all, the levy alone would lower this couple's SPM resources by $1,326 in Texas and $1,283 in New Jersey.

Itemizers can deduct medical spending above 7.5% of adjusted gross income from federal taxable income, and New Jersey lets them deduct spending above 2% of state gross income. When WISH replaces half as much, $21,600, the higher-income retiree's federal income tax rises $4,858 in Texas, and federal and state income taxes rise $5,945 in New Jersey, close to the shares in the table.

Lower-income households lose SNAP and housing assistance. SNAP lets older and disabled people deduct medical spending above $35 a month, so ending $12,000 a year of home-care spending removes $11,580 of deductions. Housing agencies deduct medical spending above 10% of income, the threshold the Housing Opportunity Through Modernization Act set; we treat every family as a new admission, without the phase-in relief for families who already claim the deduction. The voucher holder's assistance falls by $3,060, and their rent rises from $2,175 to $5,235 a year. Across the three states, the household loses 37% to 53% of the cut in SNAP and housing assistance, and New Jersey's $95 monthly minimum SNAP allotment holds its loss lowest.

## Assumptions and evidence that would help

Once we set a household's circumstances, tax and benefit law determines most of the figures above. Three modeling choices go beyond the law.

| Assumption | How it enters | Evidence that would help |
|----------------------|-------------------------------------------|-----------------------------------|
| Employer pass-through | We hold employers' federal payroll cost per worker fixed, so wages fall by nearly the full employer levy: $33 billion to $82 billion across the designs and cutoffs. With less pass-through, wages fall less, and so do the tax and benefit offsets. | How uncapped payroll levies divide among wages, other compensation and employers, including for older workers near an age cutoff |
| How much of a WISH payment replaces out-of-pocket spending | We run all and half of each payment, up to what the household spends, and leave the rest out. | Causal estimates of how cash LTSS benefits divide among out-of-pocket spending, unpaid care and additional paid care |
| Which household member owns its savings | The population file records a household's bank, stock and bond assets on one person. We screened everyone 65 or older in the three states as if each had entered a nursing facility. Spreading those assets across household members moved pass rates among people with a self-care difficulty by more than 5 percentage points, so we report illustrative households instead. | Ways to attribute assets to individual spouses, and to add home equity and retirement accounts to survey-based files |

## How we plan to answer questions 2 to 4

Under H.R. 2082, vesting, the waiting period and the benefit all depend on Social Security earnings records. Those records give quarters of coverage from 2026, and where a person's average indexed monthly earnings fall among people 62 or older whose Social Security benefit is first computed that year. We plan to use an open-source dynamic microsimulation model that simulates those earnings histories, so it can apply the rules directly. We would add four things:

1. We would estimate when care needs begin, how severe they become (two or more limitations in activities of daily living, or severe cognitive impairment) and how long they last, by age, sex, marital history, earnings and prior disability. We would draw these from longitudinal surveys of older adults and calibrate them to published prevalence.
2. We would estimate the setting and mix of care, including combinations of unpaid family care, paid home care, residential care and nursing facilities, and unmet need. These would depend on family structure, wealth and each state's home and community-based services. We would also estimate when eligible people apply for WISH and how long certification takes.
3. We would track payers month by month: Medicare's skilled-nursing coverage after a hospital stay, then private insurance, household spending and Medicaid during the WISH waiting period. Once WISH payments begin, we would estimate how they change household spending and other payers' costs, with PolicyEngine's state screens deciding Medicaid eligibility each month and patient liability added to them.
4. We would link each person who needs care to spouses and adult children in the same simulation, so that changes in unpaid care hours move caregivers' earnings, taxes, benefits and future Social Security benefits.

Evidence on three questions would help this work: take-up among financially eligible older people, and how spend-down and asset transfers respond to a public catastrophic benefit; demand for one- to five-year private policies that cover WISH's waiting period; and how spouses' and adult children's work responds to a parent's care needs and to paid-care benefits.

## Reproducing the results

The code, inputs, tests and tables are at https://github.com/PolicyEngine/wish-ltss-exercise. The README lists the commands, and `results/` holds the tables and the files behind them. We ran `policyengine-us` 2.154.3 and `policyengine-core` 3.38.0 on `populace_us_2024.h5` at revision `populace-us-2024-spm-20260909`. The bill texts are [H.R. 2082](https://www.congress.gov/bill/119th-congress/house-bill/2082/text) (119th Congress) and [H.R. 4289](https://www.congress.gov/bill/117th-congress/house-bill/4289/text) (117th Congress). We cite Exhibit 1.1 and Appendix B.1 of ARC, Oliver Wyman and GCG's actuarial report, *Analysis of the Well-Being Insurance for Seniors to be at Home ("WISH") Act*, 26 June 2026.
