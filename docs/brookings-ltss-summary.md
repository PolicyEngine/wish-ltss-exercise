# WISH Act financing, Medicaid financial eligibility and tax-benefit interactions

PolicyEngine, for Session 1 of the Workshop on Modeling the Effects of Changes to Long-Term Services and Supports, 11 February 2027

> Draft for discussion, not for circulation.

We use PolicyEngine US, an open-source microsimulation model of federal and state taxes and benefits, to analyze the Well-Being Insurance for Seniors to be at Home (WISH) Act, H.R. 2082. We estimate who would bear two ways of financing WISH and how hypothetical WISH payments would change older households' taxes and benefits, and we test whether illustrative nursing-facility applicants pass three states' Medicaid financial tests. We address part of the workshop's first question, on eligibility, and part of its third, on payers.

We estimate that a 0.6% payroll levy, the rate in the 117th Congress's version of the bill, would raise $75.8 billion in 2026 and lower household net income by $61.1 billion, or 81% of the levy. In aggregate, households owe less in existing taxes and receive more benefits, which covers most of the difference. Household net income falls by the same 81% under the 1.70% rate that Actuarial Research Corporation (ARC), Oliver Wyman and GCG estimate would fund WISH with a maximum benefit of $3,600 a month.

States treat the same Medicaid applicant differently. For example, an 80-year-old in a nursing facility with $2,700 a month of Social Security and $1,500 in savings passes the financial screen in Texas and Washington and fails Delaware's income test.

When WISH payments replace out-of-pocket care spending, beneficiaries can deduct less medical spending in the income tax, SNAP and housing assistance. If WISH covers $12,000 a year of home care for a Texas renter on SNAP with a housing voucher, the renter loses $2,205 of SNAP and $3,060 of housing assistance. Net of those losses, their resources under the Supplemental Poverty Measure (SPM) rise by $6,735.

Our results depend on two assumptions: how much of the employer's share of the levy reaches wages, and how much of a WISH payment replaces out-of-pocket spending.

## The workshop's four questions

| Question | What these results cover | What we plan to model next |
|--------------|--------------------------------------------------|------------------------------------|
| 1. Eligibility and take-up | Medicaid's financial tests for illustrative nursing-facility applicants in Texas, Delaware and Washington, with and without the WISH disregard. We set each applicant's care needs and don't model take-up or spend-down. | The same tests in more states, and take-up and spend-down over time |
| 2. Use and mix of care | We set each household's care needs, setting and costs. | When care needs begin, how long they last, and the mix of paid and unpaid care |
| 3. Payers | We set what households spend out of pocket and how much of it they pay with WISH instead. The Medicaid screen shows who could qualify financially. | Payers month by month over each care episode |
| 4. Spillovers | We estimate changes in income and payroll taxes, ACA premium tax credits and means-tested benefits. We don't yet estimate effects on unpaid caregivers, non-LTSS health care costs or private long-term care insurance. | Caregivers' earnings, taxes, benefits and Social Security; private long-term care insurance |

## The model and data

PolicyEngine US computes federal income and payroll taxes, state income taxes, ACA premium tax credits, SNAP, housing assistance, SSI and SPM resources for each household. It also includes a monthly financial screen for Medicaid long-term services and supports (LTSS), which tests income, resources, home equity and spousal allowances. The screen doesn't test functional need, model spend-down across months, apply the five-year transfer look-back or compute patient liability, and it doesn't predict take-up. We use its Texas, Delaware and Washington rules in the release we pin, 2.154.3; release 2.201.4 has LTSS financial parameters for 30 states.

For national figures in 2026, we run PolicyEngine's 2024 population file, which we built from the 2022 to 2024 Current Population Survey Annual Social and Economic Supplement. The survey covers people living in households, so the file has no one in a nursing facility, and it records neither home values nor retirement-account balances.

## The WISH Act and two financing designs

Representative Suozzi, with Representative Moolenaar, introduced H.R. 2082 on 11 March 2025. It would add a long-term care benefit to Title II of the Social Security Act. To qualify, a person would have to reach Social Security's retirement age and apply after earning six quarters of coverage from 2026 on. When they apply, they would have to be chronically ill as the tax code defines it (26 U.S.C. 7702B(c)(2)), which takes a licensed health care practitioner's certification. Their illness would need an expected duration of at least a year or until death, and they would need to have had it throughout a waiting period before applying. The waiting period runs 12 months for people whose average indexed monthly earnings for long-term care, which the bill bases on earnings from 2026 on, rank at or below the 40th percentile in a yearly Social Security Administration table. It grows by a month for each 1.25-percentile step above that, up to 60 months. The Secretary of Health and Human Services, in consultation with the Department of Labor, would set the full benefit at an estimate of the national median cost of six hours a day of paid personal assistance, indexed to long-term care wages. People with 40 or more of those quarters would get the full benefit, and others one-fortieth of it per quarter. Under section 235(h), agencies that run federal and federally funded programs could not count the payments as income or resources when they decide whether the recipient, or the recipient's spouse or family, is eligible.

H.R. 2082 would appropriate $12 million a year in fiscal years 2026 to 2028 to set up the program and pay benefits, but it includes no tax. We model two financing designs:

- **H.R. 4289 (117th Congress), section 5:** 0.3% on employees and 0.3% on employers, on covered wages, and 0.6% on self-employment income, with no cap. The bill also covers government workers who pay Medicare's hospital insurance tax but not Social Security tax, state and local employees whom Medicare's tax exempts because they have worked for the same employer since before April 1986, and railroad workers. We approximate its base with the model's payroll tax bases. It would have excluded the benefits from gross income in a new section 86A of the tax code.
- **ARC, Oliver Wyman and GCG (26 June 2026):** a 1.70% rate on uncapped wages and self-employment income, which they estimate would fund their modeled benefits over a 75-year projection. They assume no one draws benefits before 65, and they cap the benefit at $3,600 a month in 2025 dollars, indexed to wage growth. They chose $3,600 to match earlier analyses of the bill. It falls below the $6,300 a month they cite for six hours a day of paid care, from the 2025 CareScout Cost of Care Survey, and a higher benefit would need more financing. People 61 or older at the program's start on 30 July 2025 neither pay nor receive benefits. ARC doesn't split the rate, so we apply 0.85% each to employees and employers and 1.70% to self-employment income.

## Who pays in 2026

We hold each employer's federal payroll cost per worker fixed, so employers cut wages by their share of the levy, less the existing payroll taxes they save on the lower wages. We hold hours, employment and self-employment income where they are. ARC exempts people 61 or older on 30 July 2025, but the population file records each person's age in a 2022 to 2024 survey year. We therefore run the exemption at every survey-age cutoff from 59 and older to 63 and older, and the table shows both ends and the middle.

| 2026, change from current law, $ billions unless noted | H.R. 4289, 0.6% | ARC 1.70%, survey age 59+ exempt | ARC 1.70%, survey age 61+ exempt | ARC 1.70%, survey age 63+ exempt |
|--------------------------------|-----------------:|-----------------:|-----------------:|-----------------:|
| Workers subject to the levy, millions | 189.7 | 151.3 | 159.1 | 165.4 |
| Levy, including self-employment | 75.82 | 166.25 | 176.59 | 185.83 |
| Household net income | −61.09 | −134.41 | −142.74 | −150.18 |
| Wages | −33.21 | −73.36 | −77.95 | −81.99 |
| Employee and self-employment levy | −40.71 | −88.50 | −94.01 | −99.01 |
| Lower existing payroll taxes | +2.45 | +5.46 | +5.77 | +6.05 |
| Lower federal income tax | +7.98 | +16.79 | +17.96 | +19.06 |
| Lower state and local income tax | +1.67 | +3.62 | +3.86 | +4.06 |
| Higher premium tax credits and benefits | +0.71 | +1.59 | +1.63 | +1.66 |
| Net burden per worker subject to the levy, $ | 322 | 888 | 897 | 908 |

Under H.R. 4289, lower taxes and higher benefits offset $12.82 billion of the $75.82 billion levy. Employers save $1.91 billion of existing payroll taxes on the lower wages, so they cut wages by that much less than their share of the levy, and household net income falls by 81% of the levy. Under ARC's rate, lower taxes and higher benefits offset 16.5% to 16.6% of the levy at every cutoff.

We estimate that net burden per worker rises from $86 in the lowest decile of current-law household income to $913 in the highest under H.R. 4289. Under ARC with survey ages 61 and older exempt, it rises from $200 to $1,928, counting exempt workers in each decile. Across states, H.R. 4289's net burden per worker runs from $229 in Mississippi to $450 in the District of Columbia.

In Appendix B.1, ARC projects contributions of $184 billion for the program year from July 2025 and $195 billion for the year from July 2026. Depending on how we weight the two years, we put calendar 2026 contributions at $188.6 billion to $189.5 billion. Our levy estimates fall short of that by $2.8 billion to $23.3 billion across the cutoffs, and by $12.0 billion to $12.9 billion with survey ages 61 and older exempt. Four differences could account for the gap: survey-year ages, ARC's wage projections, the smaller wage base after employers pass on their share, and our approximation of the covered base.

## Medicaid financial eligibility in three states

We ran illustrative households through PolicyEngine US's monthly screen for July 2026. Each applicant has spent at least 30 days in a nursing facility and has no qualified income trust. For an applicant tested alone, Texas and Washington compare income with $2,982 a month, 300% of the SSI federal benefit rate. Delaware deducts $20 from income and compares the rest with $2,485, 250% of the rate. Texas and Delaware cap home equity at $752,000, the federal minimum, and Washington at $1,130,000, the federal maximum.

| July 2026 nursing-facility financial screen | Texas | Delaware | Washington |
|----------------------------------------|--------------------|--------------------|--------------------|
| Single, 80, $1,600 a month of Social Security, $1,500 of savings | Passes | Passes | Passes |
| Same, with $2,700 a month | Passes | Fails income test by $195 | Passes |
| Same, with $3,300 a month | Fails income test by $318 | Fails income test by $795 | Passes as medically needy if care costs $9,000 a month |
| $1,600 a month, with $12,000 of savings | Fails resource test | Fails resource test | Fails resource test |
| $1,600 a month, owns a $900,000 home outright that nobody lives in | Fails home-equity test | Fails home-equity test | Passes |
| 70, $1,500 a month; spouse at home earning $48,000 a year; $60,000 of combined savings; $350,000 home | Fails resource test by $25,468 | Fails resource test by $25,468 | Passes |
| Couple, both 85, in the same facility for three months, $1,400 and $900 a month, $1,200 of savings each | Both pass | Both pass | Both pass |

Washington moves applicants above its income limit to a medically needy pathway, where it compares their income, net of medical expenses, with the cost of care. The $3,300 applicant passes if we set care costs at $9,000 a month and fails at $3,000. For the couple with a spouse at home, all three states exempt the home. Texas and Delaware let this spouse keep $32,532 of savings, the federal minimum allowance, on top of the applicant's $2,000, while Washington lets them keep $72,529, so the applicant passes only in Washington. For the same-facility couple, the model uses one joint budget in Texas and Delaware and two individual budgets in Washington.

For these July 2026 households, we apply ARC's exemption to people 62 and older. On the wages of a 58-year-old spouse who would otherwise earn $48,000, employers and employees together pay $810 of ARC's levy, and on a 63-year-old spouse's wages they pay none. The screen gives the applicant the same result either way.

No one could draw a WISH benefit in 2026, because the bill counts quarters of coverage only from that year, and nobody earns six in one year. We ran these households with two hypothetical monthly payments, ARC's benchmark of $3,600 in 2025 dollars and six-fortieths of it, $540, without uprating either to 2026, and held their income, savings and care costs fixed. With section 235(h) in force, states would disregard the payments, so every household would get the same result as without them. If states counted $3,600 a month as income, the $1,600 applicant would fail the income test in Texas and Delaware, and Washington would move them to its medically needy pathway, where they pass at $9,000 of care costs. If Texas counted even $540 a month as income, the $2,700 applicant would go over its limit. If states counted one saved $540 payment as a resource, the $1,600 applicant would have $2,040 of countable resources, over the $2,000 limit in all three. If households spent less on care, medically needy results and spend-down could also change; we hold care costs fixed in these runs.

## Taxes and benefits when out-of-pocket spending falls

We ran five households in a future steady state under 2026 rules, with ARC's $3,600 a month ($43,200 a year) or $540 a month ($6,480 a year). Each household uses either all or half of the payment in place of out-of-pocket spending, up to what it spends. Under section 235(h), agencies could not count WISH when they decide eligibility; we also leave the payments out when we compute SNAP and housing benefit amounts, which the bill doesn't address. We leave them out of federal taxable income as well, since H.R. 2082 says nothing about their tax treatment. The table compares each household with and without WISH when it uses as much of the payment as it can in place of spending; the working couple pays ARC's levy in both cases. The table shows three states: Texas, which has no income tax; New Jersey, whose income tax has its own medical deduction; and Washington, where the SNAP households start with larger benefits.

| Household, annual | State | Out-of-pocket cut, $ | Higher taxes or lower benefits, $ | As a share of the cut | Change in SPM resources, $ |
|------------------------------|------------|----------:|---------------------|----------:|-------------:|
| Retiree, $160,000 pension and $36,000 Social Security, $108,000 of nursing-facility costs, itemizes | Texas | 43,200 | Federal income tax 10,042 | 23% | +33,158 |
| Same | New Jersey | 43,200 | Federal 9,866; state 2,514 | 29% | +30,820 |
| Retiree, $80,000 pension and $24,000 Social Security, $72,000 of costs, itemizes | Texas | 43,200 | Federal income tax 7,271 | 17% | +35,929 |
| Retiree on SNAP, $18,000 Social Security, $12,000 of home care, $540 a month of WISH | Texas / Washington / New Jersey | 6,480 | SNAP 1,944 / 2,820 / 1,290 | 30% / 44% / 20% | +4,536 / +3,660 / +5,190 |
| Renter on SNAP with a housing voucher, $18,000 Social Security, $18,000 gross rent, $12,000 of home care, $3,600 a month of WISH | Texas / Washington / New Jersey | 12,000 | Housing 3,060; SNAP 2,205 / 3,309 / 1,356 | 44% / 53% / 37% | +6,735 / +5,631 / +7,584 |
| Couple paying ARC's levy: beneficiary, 72, $18,000 Social Security and $72,000 of care costs; spouse, 58, earning $90,000 before the levy | Texas / New Jersey | 43,200 | Income taxes 4,062 / 5,154 | 9% / 12% | +39,138 / +38,046 |

Census subtracts out-of-pocket medical spending when it measures SPM resources, so when households spend less, their SPM resources rise. We count each payment only through the spending it replaces; for the voucher household, we leave the other $31,200 of its $43,200 payment out of the calculation. The couple pays more income tax and loses no benefits, so their SPM resources rise by $43,200 less the added tax. Under the levy, the spouse's wages fall $705, and the combined employer and employee levy comes to $1,518.

Itemizers can deduct medical spending above 7.5% of adjusted gross income from federal taxable income, and New Jersey lets them deduct spending above 2% of state gross income. When the higher-income retiree uses WISH to replace half as much spending, $21,600, their federal income tax rises $4,858 in Texas, 22% of the cut. In New Jersey, their federal and state income taxes rise $5,945, or 28%.

Under SNAP, older and disabled people can deduct medical spending above $35 a month, so when the voucher holder stops spending $12,000 a year on home care, they lose $11,580 of deductions. Housing agencies deduct medical spending above 10% of income, the threshold Congress set in the Housing Opportunity Through Modernization Act; we treat every family as a new admission, without the phase-in relief for families who already claim the deduction. The voucher holder's assistance falls by $3,060, and their rent rises from $2,175 to $5,235 a year, which we count in their SNAP shelter deduction. Because New Jersey pays every eligible SNAP household at least $95 a month, the voucher holder loses the least there.

## Assumptions and evidence that would help

| Assumption | How it enters | Evidence that would help |
|----------------------|-------------------------------------------|-----------------------------------|
| Employer pass-through | We hold employers' federal payroll cost per worker fixed, so wages fall by nearly the full employer levy: $33 billion to $82 billion across the designs and cutoffs. With less pass-through, wages fall less, and so do the tax and benefit offsets. | How uncapped payroll levies divide among wages, other compensation and employers, including for older workers near an age cutoff |
| How much of a WISH payment replaces out-of-pocket spending | We replace spending with all or half of each payment, up to what the household spends, and leave the rest out. | Causal estimates of how cash LTSS benefits divide among out-of-pocket spending, unpaid care and additional paid care |
| Which household member owns its savings | The model gives each person their own bank, stock and bond assets. When we ran Medicaid's financial tests on the file, the result depended by more than 5 percentage points on how we divided those assets among household members, so we report illustrative households instead. | Ways to attribute assets to individual spouses, and to add home equity and retirement accounts to survey-based files |

## What we plan to model next

Under H.R. 2082, vesting, the waiting period and the benefit all depend on Social Security earnings records. We plan to use an open-source dynamic microsimulation model that simulates those records. With them, we can count each person's quarters of coverage, compare their average indexed monthly earnings for long-term care with the bill's yearly thresholds, and compute their waiting period and benefit. We would add four things:

1. We would estimate when care needs begin, how severe they become (two or more limitations in activities of daily living, or severe cognitive impairment) and how long they last, by age, sex, marital history, earnings and prior disability. We would draw these from longitudinal surveys of older adults and calibrate them to published prevalence.
2. We would estimate the setting and mix of care, including combinations of unpaid family care, paid home care, residential care and nursing facilities, and unmet need. These would depend on family structure, wealth and each state's home and community-based services. We would also estimate when eligible people apply for WISH and how long certification takes.
3. We would track who pays for care each month, including Medicare's skilled-nursing coverage after a hospital stay, private insurance, household spending and Medicaid, before and after WISH payments begin. We would use PolicyEngine's state screens to test Medicaid financial eligibility each month, and extend them to patient liability so we can estimate what Medicaid pays.
4. We would link each person who needs care to spouses and adult children in the same simulation, so that changes in unpaid care hours move caregivers' earnings, taxes, benefits and future Social Security benefits.

We would need evidence on Medicaid take-up and spend-down among financially eligible older people, on demand for private policies that cover WISH's waiting period, and on how spouses' and adult children's work responds to a parent's care needs.

## Reproducing the results

We publish the code, inputs, tests and tables at https://github.com/PolicyEngine/wish-ltss-exercise, with the commands in its README. We ran `policyengine-us` 2.154.3 and `policyengine-core` 3.38.0 on `populace_us_2024.h5` at revision `populace-us-2024-spm-20260909`. We cite the texts of [H.R. 2082](https://www.congress.gov/bill/119th-congress/house-bill/2082/text) (119th Congress) and [H.R. 4289](https://www.congress.gov/bill/117th-congress/house-bill/4289/text) (117th Congress), and Exhibits 1.1 and 3.1 and Appendix B.1 of ARC, Oliver Wyman and GCG's actuarial report, *Analysis of the Well-Being Insurance for Seniors to be at Home ("WISH") Act*, 26 June 2026.
