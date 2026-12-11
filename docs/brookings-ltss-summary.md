# The WISH Act in PolicyEngine: financing, Medicaid eligibility and out-of-pocket costs

PolicyEngine, for Session 1 of the Workshop on Modeling the Effects of Changes to Long-Term Services and Supports, 11 February 2027

> Draft for discussion, not for circulation.

## What we found

Under H.R. 2082, the WISH Act, Social Security would pay a monthly cash benefit to people at or past retirement age with serious long-term care needs, but the bill sets no ongoing source of financing. We estimate what two payroll levies would cost households in 2026. Actuarial Research Corporation (ARC), Oliver Wyman and GCG found that a 1.70% rate on pay would fund their model of H.R. 2082 over 75 years. H.R. 4289, an earlier version of the bill, proposed a levy of 0.6% of pay.

We estimate that employers, workers and the self-employed would pay $75.8 billion in 2026 under H.R. 4289's levy, and $166 billion to $186 billion under ARC's rate, depending on the age cutoff we use for ARC's exemption. Household net income would fall by about four-fifths of each levy. Employers would save on existing payroll taxes as they cut wages, and households would owe less in existing taxes and receive slightly more in benefits. H.R. 4289's levy would average $1,165 per worker in the top decile of household income, against $100 in the bottom decile. ARC exempts older people, so workers 62 and older would pay nothing in our main ARC case, while H.R. 4289's levy would average $361 for workers 65 and older.

Each state sets its own financial test for Medicaid long-term care. For example, among our constructed cases, a single 80-year-old in a nursing facility with $2,700 a month of Social Security passes in Texas and Washington and fails in Delaware. Under H.R. 2082, states couldn't count WISH payments in that test. If a state counted ARC's $3,600 monthly benefit to each applicant as income, every Texas and Delaware applicant in our examples who now passes would fail.

In five constructed households, families who use WISH payments to cut out-of-pocket care spending would lose 9% to 53% of that saving to higher income taxes and lower SNAP and housing assistance. Through an open-source dynamic microsimulation model, we plan to add care episodes, the order in which payers cover care, and effects on family caregivers.

## Our model, now and next

We build PolicyEngine, an open-source microsimulation model of US taxes and benefits, and we're adding dynamic microsimulation that would carry each person forward year by year. With it, we could show in a single run who pays for a long-term care program, who draws on it, and how it interacts with Medicaid, the tax code and family care.

For the national runs we use PolicyEngine's 2024 population file (`populace_us_2024.h5`, revision `populace-us-2024-spm-20260909`), which we built from household survey records for 2022 to 2024 to represent the US household population. We simulate 2026 without advancing anyone's age, and the file has no one in nursing facilities, no home values and no retirement-account balances. We compare each levy with current law for the same households.

We've also added to PolicyEngine US a monthly Medicaid financial screen for long-term services and supports, or LTSS (policyengine-us#9184), and policyengine-us 2.201.4 holds its financial parameters for 30 states. Here we use the Texas, Delaware and Washington rules as of policyengine-us 2.154.3.

## What H.R. 2082 sets and leaves open

Representative Suozzi, with Representative Moolenaar, introduced H.R. 2082 on 11 March 2025. To draw its benefit, a person would need to reach retirement age and, when applying, hold six quarters of coverage earned from 2026 on. They would also need a continual serious functional disability. The bill requires chronic illness under the tax code's long-term care test (26 U.S.C. 7702B(c)(2)) and adds its own test, an expected duration of at least a year or until death. Before applying, they would need to have had that disability throughout a waiting period. The bill sets that period at 12 months, plus a month for each 1.25 percentiles of average indexed earnings from 2026 on above the 40th percentile, up to 60 months. Social Security credits each worker with at most four quarters of coverage a year, so nobody could draw a benefit in 2026.

The Secretary of Health and Human Services would estimate the median US cost of six hours a day of paid personal assistance, indexed to long-term care wages. Each beneficiary would receive one-fortieth of that amount for each quarter of coverage earned from 2026 on, up to the full amount. Under section 235(h), federal programs, and state or local programs using federal funds, couldn't count a payment as income or a resource when they decide whether the recipient, or the recipient's spouse or family, qualifies. The disregard covers eligibility only, and we chose to leave payments out of SNAP and housing benefit amounts and out of taxable income as well.

Under H.R. 2082, Congress would appropriate $12 million a year in fiscal years 2026 to 2028 and $50 million for public education, and anyone could give or bequeath money to the trust fund. The bill says nothing about taxing benefits, while H.R. 4289 would have excluded them from gross income. In our reading, beneficiaries could owe income tax on part of a WISH benefit under section 86, as on other title II monthly benefits, but our runs leave section 86 out.

Representative Suozzi introduced H.R. 4289, under the same short title, on 30 June 2021. We model its levy as a second design, not as H.R. 2082's financing. It proposed 0.3% of covered wages on workers and 0.3% on employers, with no wage cap, and 0.6% of self-employment income. Its levy would also have covered railroad workers, government workers outside Social Security, and certain state and local workers exempt from Medicare tax because they have worked continuously since before April 1986. ARC applies its 1.70% to uncapped wages and self-employment income, and it exempts people 61 or older on 30 July 2025, when its 75-year projection starts, from both paying and receiving benefits. It gives no employer-worker split, so we charge each 0.85% and the self-employed 1.70%.

## Who would pay

In our runs, employers cut wages until their total federal payroll cost, levy included, returns to its earlier level, following the Joint Committee on Taxation's benchmark of full pass-through. We hold hours, earnings and self-employment fixed apart from that wage change. We apply each levy to the model's Medicare wage base and taxable self-employment income, and we exempt workers at or above the cutoff from ARC's rate. Because we don't advance ages from 2024 to 2026, we report ARC's exemption at cutoffs from 59 to 63, and for a single main case we exempt workers 62 and older.

| $ billions, 2026 | H.R. 4289 | ARC, 59+ | ARC, 62+ | ARC, 63+ | ARC, none exempt |
|-----------------------------------|------------:|------------:|------------:|------------:|------------:|
| Levy collected | 75.82 | 166.25 | 182.00 | 185.83 | 213.70 |
| Wages | −33.21 | −73.36 | −80.44 | −81.99 | −93.61 |
| Worker and self-employment levy | −40.71 | −88.50 | −96.82 | −99.01 | −114.72 |
| Lower federal income tax | +7.98 | +16.79 | +18.63 | +19.06 | +22.48 |
| Lower payroll and state and local income taxes | +4.12 | +9.07 | +9.92 | +10.11 | +11.64 |
| Higher benefits and premium tax credit | +0.71 | +1.59 | +1.65 | +1.66 | +1.72 |
| Household net income | −61.09 | −134.41 | −147.07 | −150.18 | −172.49 |
| Share of levy offset | 19.4% | 19.2% | 19.2% | 19.2% | 19.3% |

Rows from wages to benefits sum to the change in household net income, up to rounding. Employers cut wages by less than their half of the levy, since they save on existing payroll taxes as wages fall, and the fall in federal income tax alone equals about a tenth of each levy.

| Income decile | H.R. 4289 levy | H.R. 4289 net cost | ARC levy | ARC net cost |
|---|---:|---:|---:|---:|
| 1 | 100 | 86 | 243 | 207 |
| 2 | 169 | 140 | 431 | 344 |
| 3 | 195 | 161 | 485 | 396 |
| 4 | 239 | 199 | 608 | 502 |
| 5 | 263 | 218 | 654 | 545 |
| 6 | 309 | 256 | 782 | 637 |
| 7 | 383 | 299 | 949 | 769 |
| 8 | 418 | 340 | 1,020 | 832 |
| 9 | 527 | 429 | 1,322 | 1,076 |
| 10 | 1,165 | 913 | 2,576 | 2,025 |

Dollars per worker in 2026, by current-law household income decile: each decile's whole levy, employer half included, divided by all its workers. We group households with negative income separately and leave them out. In the ARC columns, we exempt workers 62 and older but keep them in the count.

By each worker's age in the population file, the levy would average $516 a year for workers aged 45 to 54 under H.R. 4289 and $1,454 under ARC's rate. With the 62 cutoff, households headed by someone 65 or older would still bear $217 per worker in net cost under ARC's rate, through younger workers in those households. Under H.R. 4289's levy, net cost per worker would run from $229 in Mississippi to $450 in the District of Columbia, and under ARC's rate from $545 to $1,085 in the same places.

## Medicaid financial eligibility in three states

We built nine household types for July 2026, each with an applicant who has lived in a nursing facility for 30 days or more. The model gives each person their own bank, stock and bond assets. When we changed how we divided those assets among household members, the screen's answer moved by more than 5 percentage points, so we report illustrative households.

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

Single applicants, all 80, have $1,600 a month of Social Security and $1,500 saved, $500 under the resource limit, unless the row says otherwise. We give each gap on the test we vary in that row, and the couple row covers two types, with a spouse of 58 or 63, that get the same result.

In those couples, the 70-year-old applicant has $1,500 a month, the couple holds $60,000, as it did when care began, and the spouse earns $48,000 and lives in their $350,000 home, which all three states exempt. Texas and Delaware let the spouse keep $32,532, the federal minimum allowance, so the couple's $60,000 exceeds their $34,532 threshold by $25,468. Washington sets a state minimum of $72,529, so the same couple passes with $14,529 to spare. Washington also lets the $3,300 applicant qualify as medically needy while their cost of care, which we set at $9,000 a month, exceeds that income. The ninth type, a couple aged 85 in the same facility, passes in all three states, with one joint budget in Texas and Delaware and two individual budgets in Washington.

Counting both halves, H.R. 4289's levy on a spouse who would otherwise earn $48,000 comes to $287 a year, and ARC's to $810 for a 58-year-old spouse and nothing for a 63-year-old. With the screen's other inputs fixed, every result stays the same under either levy, because the spouse's wages fall outside the applicant's income test.

Under section 235(h), states couldn't count WISH payments in these tests, so with other inputs fixed, every result would hold with a benefit. If a state counted ARC's $3,600 a month to each applicant as income, every Texas and Delaware applicant who now passes would fail, while every Washington applicant who now passes would still pass as medically needy. If a state counted the six-quarter benefit as income, six-fortieths of $3,600 or $540 a month, only the Texas applicant with $2,700 would newly fail, and Washington's would still pass as medically needy. If a state counted one month's saved $540 as a resource, every unmarried applicant who now passes would fail, since $1,500 plus $540 exceeds the $2,000 limit.

## When WISH lowers out-of-pocket costs

We also built five hypothetical households in which families use a WISH payment to cut out-of-pocket spending on care. We ran them in Texas, Delaware, Washington and New Jersey, which has a 2% income floor on its state medical deduction. We hold any levy fixed. The table gives the share of the cut each household would lose to taxes and benefits when families cut spending by the full payment, up to what they spend.

| Household | Texas | Delaware | Washington | New Jersey |
|---|---:|---:|---:|---:|
| Retiree, $104,000 income, itemizes | 16.8% | 15.8% | 16.7% | 16.1% |
| Retiree, $196,000 income, itemizes | 23.2% | 22.8% | 23.2% | 28.7% |
| Retiree on SNAP, $540 payment | 30.0% | 30.0% | 43.5% | 19.9% |
| Retiree on SNAP with a voucher | 43.9% | 43.9% | 53.1% | 36.8% |
| Couple, spouse pays ARC's levy | 9.4% | 10.5% | 9.6% | 11.9% |

The four retirees, all single and 78, receive a $3,600 monthly payment except in the first SNAP case. In the couple, ARC's levy on a 58-year-old spouse who would earn $90,000 before the levy comes to $1,518 a year, both halves included, with or without the payment. The couple loses its share of the cut only to income taxes.

For example, the itemizing retiree with $104,000 would deduct $43,200 less in medical expenses and owe $7,271 more federal income tax in Texas. The retiree on SNAP would use the $540 payment to cut out-of-pocket costs by $6,480 a year, and SNAP would fall by $1,944 in Texas and Delaware. New Jersey pays at least $95 a month, so that household would keep $1,140 a year of SNAP there. With a voucher as well, the retiree would use $12,000 of the $43,200 in payments to cover all out-of-pocket costs. In Texas and Delaware, SNAP would fall by $2,205, and the retiree's share of rent would rise from $2,175 to $5,235 a year, since the model applies HUD's medical-expense rules for new admissions to every family. Resources under the Supplemental Poverty Measure would still rise by $6,735, and we don't model what the household does with the other $31,200.

## The four questions: what we model now and what we plan

1. We model financial eligibility for Medicaid long-term care one month at a time, through the screen of income, resources and home equity. We don't model functional eligibility, take-up, spend-down over time, the 60-month look-back on asset transfers, patient liability, enrollment or WISH's own eligibility tests. We plan to add H.R. 2082's eligibility tests, take-up and spend-down in the dynamic model, and to extend the screen to more states.
2. We don't determine utilization or the mix of care, since we fix the setting and Washington's cost of care in the household examples. We plan to simulate care episodes, from onset to recovery or death, and their mix of paid and unpaid, home and institutional care.
3. We don't determine the payer. The screen shows whether a household passes Medicaid's financial test, and in the out-of-pocket examples we set how much of a WISH payment replaces out-of-pocket spending. We plan to route each month of care through a payer waterfall across WISH, Medicare, Medicaid, private insurance and family spending. As a person spends down, the screen would tell us when they meet Medicaid's financial test.
4. We don't model spillovers on unpaid caregivers, non-LTSS health care costs or private long-term care insurance. In the financing runs and out-of-pocket examples, we trace a different channel, through income and payroll taxes, premium tax credits and benefits such as SNAP and housing assistance. We plan to model caregivers' time and earnings, including the minimum-wage and withholding laws that section 235(i) would require beneficiaries to follow when they hire an employee from outside the family to provide personal care.

## Where research would help most

We drew on the Joint Committee on Taxation's benchmark for employer incidence and on ARC's benefit amount and rate, and we see four gaps where research would help most:

1. How much of a new employer payroll levy reaches workers' wages, and how fast. We assume all of it, and every incidence figure we report depends on that assumption.
2. Whether WISH leads people to drop private long-term care insurance or to buy coverage alongside it. ARC leaves out of its projections any change in morbidity from new private insurance.
3. How far a cash benefit replaces unpaid family care, and what that does to caregivers' work and earnings.
4. How many people who qualify take up WISH, and how its payments change take-up of Medicaid long-term care.

## Our assumptions beside ARC's

| Assumption | H.R. 2082 | ARC | Our runs |
|----------------|----------------------------|----------------------------|----------------------------|
| Benefit age | Retirement age, 67 for those turning 62 after 2021 | 65 | No payments in 2026 |
| Disability test | Chronically ill, expected for a year or until death | Expected to need substantial help with at least 2 of 6 daily activities for at least 90 days, or substantial supervision for severe cognitive impairment | Not modeled |
| Benefit | HHS's estimate of six hours of daily care, times one-fortieth per quarter of coverage from 2026, up to the full amount | $3,600 a month in 2025, indexed to wages | ARC's $3,600 and $540 |
| Financing | No ongoing source | 1.70% of uncapped pay; 61+ at start exempt | H.R. 4289's levy; ARC's rate at cutoffs 59 to 63 |
| Medicaid | Programs would disregard payments in eligibility tests | WISH would pay before Medicaid, the payer of last resort; fewer beneficiaries from less spend-down | State rules in three states, one month |

ARC chose $3,600 for consistency with earlier analyses. It notes that six hours a day of paid personal care cost a median $6,300 a month in 2025 survey data, and that a higher benefit would raise the financing requirement. ARC also assumes that the incidence of long-term care needs doesn't vary with lifetime income, that beneficiaries use the full cash benefit, and, for a universal and mandatory program, no adverse selection.

ARC projects contributions of $184 billion for the program year starting in July 2025 and $195 billion for the year after. We put calendar 2026 at about $188.6 billion to $189.5 billion, depending on how we weight the two years. Our ARC levy for 2026 falls short of that by $2.8 billion to $3.7 billion at the 63 cutoff and $22.3 billion to $23.3 billion at the 59 cutoff. Our fixed ages, even split and self-employment treatment, ARC's wage projection and definition of covered earnings, and coverage of public-sector and railroad workers could each contribute to these gaps.

## Limits and reproduction

The screen covers Texas's and Delaware's institutional pathways and Washington's institutional pathway and three home and community-based waiver pathways. We keep the illustrative benefits, ARC's $3,600 and six-fortieths of it, in 2025 dollars, and the pinned policyengine-us 2.154.3 leaves out Delaware's state medical expense deduction.

We cite the texts of H.R. 2082 (119th Congress) and H.R. 4289 (117th Congress), and ARC, Oliver Wyman and GCG's actuarial report, *Analysis of the Well-Being Insurance for Seniors to be at Home ("WISH") Act*, 26 June 2026. We publish the code, inputs, tests and tables at https://github.com/PolicyEngine/wish-ltss-exercise. We ran our estimates with policyengine-us 2.154.3 and policyengine-core 3.38.0, and the national runs on the population file revision above. The repository's README lists the commands that verify the pins, run the tests and rebuild each table.
