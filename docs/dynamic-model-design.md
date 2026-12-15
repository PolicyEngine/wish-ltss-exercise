# Design: care episodes, payers and caregivers

PolicyEngine, for Session 1 of the Workshop on Modeling the Effects of Changes to Long-Term Services and Supports, 11 February 2027

<div>

We would compare current law with H.R. 2082, the WISH Act, for the same people as they work, need care and give care. We would estimate who pays either levy in our summary, who draws the benefit, when people meet Medicaid's financial test, and how families' earnings, taxes and benefits differ. We would use an open-source dynamic microsimulation model, and PolicyEngine for taxes and benefits. The model's yearly projection engine, which we are connecting to a full starting population, ages people and simulates deaths, births, marriage, divorce, widowhood, remarriage, work-limiting disability and earnings. It doesn't yet model care need, caregiving or long-term care.

</div>

**Need.** A person could come to need substantial help with at least two of six daily activities, or substantial supervision for severe cognitive impairment. We would estimate monthly onset, severity, recovery and death from panel survey data by age, sex, marital status, earnings and work-limiting disability. For people in need, we would use these death rates in place of the engine's.

**Entitlement.** At application, the model would check retirement age and six quarters of coverage from 2026 on. It would also check for that level of need, certified and expected to last at least a year or until death. Before applying, people would wait 12 to 60 months with that need, longer the higher their percentile of indexed earnings. Social Security would pay a fortieth of HHS's median cost of six hours a day of paid personal assistance per quarter of coverage, up to 40. The model would simulate who applies and when, and end entitlement with the month of death or, if earlier, the first month without that level of need.

**Care.** Families would choose unpaid care, paid home care, both, residential care or a nursing facility, given need, family, income, wealth and waiver slots. They would set paid hours, each relative's unpaid hours and facility days, revisiting them as need, coverage or savings change. We would track unmet need and whether families use WISH cash to cut spending, buy more care or save.

**Payers.** Each month, Medicare would pay for qualifying post-acute stays, and private insurers for covered claims. PolicyEngine would apply the state's financial test to income, care costs, home equity and the savings left after past bills, with our need measure as a proxy for its functional test. The model would simulate enrollment. Medicaid would pay for enrollees' covered care, less their share from income, and families the rest from WISH cash, income and savings. We would compute enrollees' share with and without counting WISH cash, which states couldn't count in the financial test.

**Family.** We would link each person in need to relatives able to help, and estimate how caregivers' work and earnings change, including when families pay a relative already giving care. We would recompute caregivers' taxes, benefits and Social Security records. We would run cases in which fewer, as many or more people buy private long-term care insurance.

We would also add more states, costs by setting and state, payers such as WA Cares, and people already in care, with time in care and savings. We would leave out other health spending at first.
