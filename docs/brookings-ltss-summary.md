# The WISH Act in PolicyEngine: financing, Medicaid eligibility and out-of-pocket costs

PolicyEngine, for Session 1 of the Workshop on Modeling the Effects of Changes to Long-Term Services and Supports, 11 February 2027\
Figures as of 23 December 2026, from policyengine-us 2.247.2

## What we found

Under H.R. 2082, the WISH Act, Social Security would pay a monthly cash benefit to people at or past retirement age with serious long-term care needs, but the bill sets no ongoing source of financing. We estimate what two payroll levies would cost households in 2026. Actuarial Research Corporation (ARC), Oliver Wyman and GCG Consultants found that a 1.70% rate on pay would fund the H.R. 2082 benefits they modeled over 75 years. In H.R. 4289, an earlier version of the bill, Representative Suozzi proposed a levy of 0.6% of pay.

We estimate that employers, workers and the self-employed would pay $75.8 billion in 2026 under H.R. 4289's levy, and $166 billion to $186 billion under ARC's rate, depending on the age cutoff we use for ARC's exemption. If employers cut wages to hold their federal payroll costs fixed, as we assume, household net income would fall by about four-fifths of each levy. Employers would save on existing payroll taxes as they cut wages, and households would owe less in existing taxes and receive slightly more in benefits. We estimate that H.R. 4289's levy would average $1,167 per worker in the top decile of household income, against $100 in the bottom decile. ARC exempts older people. In our main ARC case we exempt workers 62 and older, so ARC's levy on workers 65 and older comes to nothing. H.R. 4289's levy on them would average $361 per worker, employer half included.

Each state sets its own financial test for Medicaid long-term care. For example, among our constructed cases, a single 80-year-old in a nursing facility with $2,700 a month of Social Security passes in Texas and Washington and fails in Delaware. Under H.R. 2082, states couldn't count WISH payments in that test.

We gave five constructed households a hypothetical WISH payment. Families who use it to cut out-of-pocket care spending would deduct less for medical care. They would lose 9% to 53% of their saving on care to higher income taxes, lower SNAP food benefits and higher rent in assisted housing. Through an open-source dynamic microsimulation model, we plan to add care episodes, the order in which payers cover care, and effects on family caregivers.

## Our model, now and next

We build PolicyEngine, an open-source microsimulation model of US taxes and benefits, and we're adding dynamic microsimulation that would carry each person forward year by year. With it, we could show in a single run who pays for a long-term care program, who draws on it, and how it interacts with Medicaid, the tax code and family care.

For the national runs we use PolicyEngine's 2024 population file, which we built from household survey records for 2022 to 2024 to represent the US household population. We simulate 2026 without advancing anyone's age, and the file has no one in nursing facilities, no home values and no retirement-account balances. We compare each levy with current law for the same households.

PolicyEngine US also runs a monthly Medicaid financial screen for long-term services and supports, or LTSS (policyengine-us#9184), with financial parameters for 30 states. Here we use the Texas, Delaware and Washington rules.

## What H.R. 2082 sets and leaves open

Representative Suozzi, with Representative Moolenaar, introduced H.R. 2082 on 11 March 2025. To draw its benefit, a person would need to reach retirement age and, when applying, hold six quarters of coverage earned from 2026 on. They would also need a continual serious functional disability. Applicants would have to be chronically ill under the tax code's long-term care test (26 U.S.C. 7702B(c)(2)), and the bill adds its own test: an expected duration of at least a year or until death. Before applying, they would need to have had that disability throughout a waiting period. Applicants whose average indexed monthly earnings from 2026 on fall at or below the 40th percentile would wait 12 months. Others would wait a month longer for each 1.25-percentile interval above it, up to 60 months. Social Security credits each worker with at most four quarters of coverage a year, so nobody could draw a benefit in 2026.

The Secretary of Health and Human Services would estimate the median US cost of six hours a day of paid personal assistance, indexed to long-term care wages. Each beneficiary would receive one-fortieth of that amount for each quarter of coverage earned from 2026 on, up to the full amount. Under section 235(h), federal programs, and state or local programs using federal funds, couldn't count a payment as income or a resource when they decide whether the recipient, or the recipient's spouse or family, qualifies. The disregard covers eligibility only, and we chose to leave payments out of SNAP and housing benefit amounts as well.

Under H.R. 2082, Congress would appropriate $12 million a year in fiscal years 2026 to 2028 and $50 million for public education, and anyone could give or bequeath money to the trust fund. The bill says nothing about taxing benefits, while H.R. 4289 would have let taxpayers exclude them from gross income. In our reading, beneficiaries could owe income tax on part of a WISH benefit under section 86, as on other title II monthly benefits, but we leave WISH payments out of taxable income.

Representative Suozzi introduced H.R. 4289, under the same short title, on 30 June 2021. He proposed its rate alongside that bill's own benefits, so we model its levy as a second design rather than as H.R. 2082's financing. Under it, workers and employers would each have paid 0.3% of covered wages, with no wage cap, and the self-employed 0.6% of self-employment income. Its levy would also have covered railroad workers, government workers outside Social Security, and state and local workers exempt from Medicare tax because they have worked continuously since before April 1986. ARC applies its 1.70% to uncapped wages and self-employment income. In its 75-year projection, which starts on 30 July 2025, people 61 or older on that date neither pay the levy nor receive benefits. It gives no employer-worker split, so we charge each 0.85% and the self-employed 1.70%.

## Who would pay

In our runs, employers cut wages until their total federal payroll cost, levy included, returns to its earlier level. The Joint Committee on Taxation also assumes that workers bear the full cost, but it splits the cut between wages and untaxed benefits, and we take all of it from wages. We hold hours, earnings and self-employment fixed apart from that wage change. We apply each levy to taxable self-employment income and to the model's Medicare wage base, our stand-in for the wages each levy covers. We exempt workers at or above the cutoff from ARC's rate. Because we don't advance ages from 2024 to 2026, ARC's exemption falls anywhere from 59, if the file's ages are exact ages on 1 July 2024, to 63, if they are ages at the end of 2026. We ran all five cutoffs and show three below. For a single main case we exempt workers 62 and older, the lower of the two year-end 2026 cutoffs and the one in our household examples.

| $ billions, 2026 | H.R. 4289 | ARC, 59+ | ARC, 62+ | ARC, 63+ | ARC, none exempt |
|-----------------------------------|------------:|------------:|------------:|------------:|------------:|
| Total levy | 75.82 | 166.25 | 182.00 | 185.83 | 213.70 |
| Wages | −33.21 | −73.36 | −80.44 | −81.99 | −93.61 |
| Worker and self-employment levy | −40.71 | −88.50 | −96.82 | −99.01 | −114.72 |
| Lower federal income tax | +8.04 | +16.95 | +18.80 | +19.22 | +22.65 |
| Lower payroll and state and local income taxes | +4.13 | +9.06 | +9.91 | +10.10 | +11.63 |
| Higher premium tax credit, SNAP and other benefits | +0.71 | +1.55 | +1.61 | +1.62 | +1.68 |
| Household net income | −61.03 | −134.29 | −146.95 | −150.06 | −172.37 |
| Employer saving on existing payroll taxes | +1.91 | +4.39 | +4.74 | +4.83 | +5.37 |
| Offsets as a share of the levy | 19.5% | 19.2% | 19.3% | 19.2% | 19.3% |

Rows from wages to benefits sum to the change in household net income, up to rounding. Employers cut wages by less than their share of the levy, since they save on existing payroll taxes as wages fall. We count that saving, with households' lower taxes and higher benefits, in the offsets. The fall in federal income tax alone equals about a tenth of each levy.

| Income decile | H.R. 4289 levy | H.R. 4289 net cost | ARC levy | ARC net cost |
|---|---:|---:|---:|---:|
| 1 | 100 | 85 | 242 | 206 |
| 2 | 170 | 140 | 431 | 345 |
| 3 | 195 | 161 | 486 | 397 |
| 4 | 239 | 197 | 609 | 502 |
| 5 | 262 | 219 | 652 | 544 |
| 6 | 308 | 256 | 781 | 636 |
| 7 | 382 | 304 | 947 | 772 |
| 8 | 418 | 334 | 1,023 | 828 |
| 9 | 527 | 428 | 1,318 | 1,071 |
| 10 | 1,167 | 913 | 2,582 | 2,026 |

Dollars per worker in 2026, by current-law household income decile. For each decile, we divide its whole levy, employer half included, and its fall in household net income by all its workers. We group households with negative income separately and leave them out. In the ARC columns, we exempt workers 62 and older but keep them in the count.

For example, by each worker's age in the population file, we estimate that the levy would average $516 a year for workers aged 45 to 54 under H.R. 4289 and $1,454 under ARC's rate. With the 62 cutoff, we estimate that households headed by someone 65 or older would still bear $216 per worker in net cost under ARC's rate, through younger workers in those households. By state, we estimate that net cost per worker would run from $229 in Mississippi to $449 in the District of Columbia under H.R. 4289's levy. Under ARC's rate, it would run from $544 to $1,081 in the same places.

## Medicaid financial eligibility in three states

The population file has no one in nursing facilities and no home values. We ran the screen on everyone 65 or older in its Texas, Delaware and Washington households, as if each had entered a nursing facility, but we leave those results out of this summary. The run failed an income check we had set in advance: too many people had no unearned income, such as Social Security or a pension, once interest and dividends were set aside. So we report results for nine constructed household types for July 2026, each with an applicant who has lived in a nursing facility for 30 days or more.

For a single applicant, Texas and Washington set a special income limit of $2,982 a month, three times the SSI federal benefit rate. Delaware sets one of $2,485, two and a half times that rate, and disregards $20 of income first. All three states cap a single applicant's resources at $2,000, and none of our applicants has a qualified income trust. Texas and Delaware cap home equity at $752,000, and Washington at $1,130,000.

| Household | Texas | Delaware | Washington |
|---|---|---|---|
| Single, $1,600 income | Passes, $1,382 under | Passes, $905 under | Passes, $1,382 under |
| Single, $2,700 income | Passes, $282 under | Fails, $195 over | Passes, $282 under |
| Single, $3,300 income | Fails, $318 over | Fails, $795 over | Passes as medically needy |
| Single, $12,000 saved | Fails, $10,000 over | Fails, $10,000 over | Fails, $10,000 over |
| Single, $900,000 home | Fails, $148,000 over | Fails, $148,000 over | Passes, $230,000 under |
| Single, $1,250,000 home | Fails, $498,000 over | Fails, $498,000 over | Fails, $120,000 over |
| Couple, spouse at home | Fails, $25,468 over | Fails, $25,468 over | Passes, $14,529 under |

Single applicants, all 80, have $1,600 a month of Social Security and $1,500 saved, $500 under the resource limit, unless the row says otherwise. In each row we vary the applicant's income, resources or home equity, and give the gap from the matching limit or the pathway on which the applicant passes. Couples with a spouse of 58 or 63 get the same result, so one row covers both types.

In those couples, the 70-year-old applicant has $1,500 a month and the spouse earns $48,000 a year. The couple holds $60,000, as it did when care began, and the spouse lives in their $350,000 home, which all three states exempt. Texas and Delaware let the spouse keep $32,532, the federal minimum allowance, and the applicant $2,000, so the couple's $60,000 exceeds that $34,532 threshold by $25,468. Washington sets a state minimum of $72,529 for the spouse, so the same couple passes its $74,529 threshold with $14,529 to spare. Washington also lets the $3,300 applicant qualify as medically needy while their cost of care, which we set at $9,000 a month, exceeds that income. At a cost of $3,000 a month, they would fail by $300. In our ninth type, two 85-year-old spouses in the same facility both pass in all three states, on one joint budget in Texas and Delaware and on two individual budgets in Washington.

Counting both halves, H.R. 4289's levy on a spouse who would otherwise earn $48,000 comes to $287 a year, and ARC's to $810 for a 58-year-old spouse and nothing for a 63-year-old. With the screen's other inputs fixed, every result stays the same under either levy, because the spouse's wages fall outside the applicant's income test.

Under section 235(h), states couldn't count WISH payments in these tests, so with other inputs fixed, every result would hold with a benefit. If a state counted ARC's $3,600 a month to each applicant as income, every Texas and Delaware applicant who now passes would fail, while every Washington applicant who now passes would keep passing, as medically needy. The six-quarter benefit comes to six-fortieths of $3,600, or $540 a month. If a state counted it as income, only the Texas applicant with $2,700 would newly fail, and the Washington applicant with $2,700 would keep passing, as medically needy. If a state counted one month's saved $540 as a resource, every unmarried applicant who now passes would fail, since $1,500 plus $540 exceeds the $2,000 limit.

## When families use WISH to cut out-of-pocket costs

We also built five hypothetical households in which families use a WISH payment to cut out-of-pocket spending on care. We ran them in Texas, Delaware, Washington and New Jersey. Delaware lets residents who itemize deduct medical expenses above the federal floor of 7.5% of income, and New Jersey lets residents deduct those above 2% of income whether or not they itemize. We hold any levy fixed. Each family cuts its unreimbursed care spending by the full payment, or by all it spends if that's less. The table gives the share of that cut each family would lose to higher taxes and lower benefits.

| Household | Texas | Delaware | Washington | New Jersey |
|---|---:|---:|---:|---:|
| Retiree, $104,000 income, itemizes | 16.8% | 20.0% | 16.7% | 16.1% |
| Retiree, $196,000 income, itemizes | 23.2% | 29.1% | 23.2% | 28.7% |
| Retiree on SNAP, $540 payment | 30.0% | 30.0% | 43.5% | 19.9% |
| Retiree on SNAP with a voucher, $3,600 payment | 43.9% | 43.9% | 53.1% | 36.8% |
| Couple, spouse pays ARC's levy | 9.4% | 16.2% | 9.6% | 11.9% |

The four retirees, each single and 78, live in separate households. The retiree on SNAP without a voucher receives a $540 monthly payment, and the other three $3,600. In the couple, ARC's levy on a 58-year-old spouse who would earn $90,000 before the levy comes to $1,518 a year, both halves included, with or without the payment. The couple loses its share of the cut only to income taxes.

For example, the itemizing retiree with $104,000 would deduct $43,200 less in medical expenses and owe $7,271 more federal income tax in Texas. The retiree on SNAP without a voucher would use the $540 payment to cut out-of-pocket costs by $6,480 a year, and SNAP would fall by $1,944 in Texas and Delaware. New Jersey pays at least $95 a month, so that household would keep $1,140 a year of SNAP there. The retiree with a housing voucher and $3,600 a month would use $12,000 of the $43,200 in payments to cover all out-of-pocket costs. In Texas and Delaware, that retiree's SNAP would fall by $2,205. Their share of rent would rise from $2,175 to $5,235 a year, since the model applies HUD's medical-expense rules for new admissions to every family. Counting only the $12,000 of care costs the payments cover, resources under the Supplemental Poverty Measure would rise by $6,735. We don't model what the household does with the other $31,200.

## The four questions: what we model now and what we plan

1. We model financial eligibility for Medicaid long-term care one month at a time, through the screen of income, resources and home equity. We don't model functional eligibility, take-up, spend-down over time, the 60-month look-back on asset transfers, patient liability, enrollment or WISH's own eligibility tests. We plan to add WISH's eligibility tests and take-up, and Medicaid spend-down, to the dynamic model, and to run these examples in more of the screen's 30 states.
2. We don't determine utilization or the mix of care, since we fix the setting and Washington's cost of care in the household examples. We plan to simulate care episodes, from onset to recovery or death, and their mix of paid and unpaid, home and institutional care.
3. We don't determine the payer. The screen shows whether a household passes Medicaid's financial test, and in the out-of-pocket examples we set how much of a WISH payment replaces out-of-pocket spending. We plan to route each month of care through a payer waterfall across WISH, Medicare, Medicaid, private insurance and family spending. As a person spends down, the screen would tell us when they meet Medicaid's financial test. ARC estimates that fewer people would spend down their assets to qualify for Medicaid long-term care once the population vested in WISH stabilizes, around 2060. Our one-month screen can't capture that.
4. We don't model spillovers on unpaid caregivers, non-LTSS health care costs or private long-term care insurance. In the financing runs and out-of-pocket examples, we trace a different channel, through income and payroll taxes, premium tax credits and benefits such as SNAP and housing assistance. We plan to model caregivers' time and earnings. Under section 235(i), a beneficiary who hires an employee outside the family for paid personal care would have to follow minimum-wage and payroll-tax withholding laws, and we plan to model that too.

## Where research would help most

We drew on the Joint Committee on Taxation's benchmark for employer incidence and on ARC's benefit amount and rate, and we need evidence on four questions:

1. How far and how fast employers pass a new payroll levy on to workers through lower wages. We assume they cut wages until their total federal payroll cost returns to its earlier level, and every incidence figure we report depends on that assumption.
2. Whether people drop private long-term care insurance because of WISH, or buy coverage alongside it. ARC leaves out of its projections any change in morbidity from new private insurance.
3. How far families use a cash benefit to replace unpaid care, and how caregivers change their work and earnings.
4. How many people who qualify take up WISH, and whether recipients take up Medicaid long-term care more or less often than they would without it.

## Our assumptions beside ARC's

| Assumption | H.R. 2082 | ARC | Our runs |
|-------------|----------------------------|----------------------------------|-------------------------|
| Benefit age | Retirement age, 67 for those turning 62 after 2021 | 65 | Nobody qualifies in 2026 |
| Disability test | Chronically ill, expected for at least a year or until death | Expected to need substantial help with at least 2 of 6 daily activities for at least 90 days, or substantial supervision for severe cognitive impairment | We don't model it |
| Benefit | One-fortieth of HHS's median cost of six hours of daily care per quarter of coverage from 2026, up to the full amount | $3,600 a month in 2025, indexed to wages | ARC's $3,600, and six-fortieths of it, $540 |
| Financing | No ongoing source | 1.70% of uncapped pay; 61+ at start exempt | H.R. 4289's levy; ARC's rate at cutoffs 59 to 63 |
| Medicaid | Federal and federally funded programs would disregard payments in eligibility tests | WISH pays before Medicaid; Medicaid eligibility by initial care setting, with transitions in care episodes | State rules in three states, one month |

ARC chose $3,600 for consistency with earlier analyses. It notes that six hours a day of paid personal care cost a median $6,300 a month in 2025 survey data, and that a higher benefit would raise the financing requirement. ARC also assumes that the incidence of long-term care needs doesn't vary with lifetime income and that beneficiaries use the full cash benefit. For a universal and mandatory program, it assumes no adverse selection. ARC projects its tax base from the 2025 Social Security Trustees Report's labor force participation, unemployment and earnings projections, and in the repository we compare our 2026 totals with ARC's projected contributions.

## Limits and reproduction

In the three states we use, the screen covers Texas's and Delaware's institutional pathways and Washington's institutional pathway and three home and community-based waiver pathways. We keep the illustrative benefits, ARC's $3,600 and six-fortieths of it, in 2025 dollars.

We cite the texts of H.R. 2082 (119th Congress) and H.R. 4289 (117th Congress), and ARC, Oliver Wyman and GCG's actuarial report, *Analysis of the Well-Being Insurance for Seniors to be at Home ("WISH") Act*, 26 June 2026. We publish the code, inputs, tests and tables at https://github.com/PolicyEngine/wish-ltss-exercise. We ran our estimates with policyengine-us 2.247.2 and policyengine-core 3.49.41, and the national runs on `populace_us_2024.h5`, revision `populace-us-2024-spm-20260909`. The repository's README lists the commands that verify the pins, run the tests and rebuild each table.
