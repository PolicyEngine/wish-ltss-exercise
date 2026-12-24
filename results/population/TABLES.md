# Piece B: the 65+ population through the Medicaid LTSS screen

`scripts/summarize_population.py` builds these tables from both passes. The screen runs for July 2026 on every person of unadvanced 2024 frame age 65 or older in Texas, Delaware, and Washington households of the pinned population file, modeling each person as a nursing-facility applicant with any spouse at home. Shares use person weights; `Records` gives unweighted record counts, and any cell marked `†` rests on fewer than 50 unweighted records and is withheld from claims. Self-care difficulty means CPS `PEDISDRS == 1` (difficulty dressing or bathing). "Both" reports the composite Medicaid long-term services and supports (LTSS) financial screen; everyone passes the home-equity test because the file holds no home values, so home-equity gaps are omitted. Retirement accounts also count as zero. Washington headline figures assume $9,000 a month cost of care, $0 medical expenses.

**Validated: no.** **Population figures may be cited: no.** **Results may be published: yes.** See `validation.json`. **Losses and rounding explain the gap between the screen's default income and SSI's gross income: yes.**

## Shares passing, by state and ownership scenario

| State | Ownership | Records | Income test | Resource test | Both | Unmodeled (records) |
|---|---|---:|---:|---:|---:|---:|
| TX | carrier | 636 | 51.6% | 64.5% | 39.0% | 0.0% (0) |
| TX | pooled | 636 | 51.6% | 59.9% | 36.8% | 0.0% (0) |
| DE | carrier | 558 | 31.8% | 51.4% | 22.7% | 0.0% (0) |
| DE | pooled | 558 | 31.8% | 47.6% | 20.5% | 0.0% (0) |
| WA | carrier | 543 | 85.4% (conditional on cost) | 68.6% | 60.2% (conditional on cost) | 0.0% (0) |
| WA | pooled | 543 | 85.4% (conditional on cost) | 67.2% | 58.8% (conditional on cost) | 0.0% (0) |
| Self-care, pooled | carrier | 93 | 74.3% | 75.8% | 61.7% | |
| Self-care, pooled | pooled | 93 | 74.3% | 62.3% | 48.2% | |

## Shares passing, by state and pathway (headline)

| State | Pathway | Ownership | Records | Share of state | Income test | Resource test | Both |
|---|---|---|---:|---:|---:|---:|---:|
| DE | SPECIAL_INCOME | carrier | 558 | 100.0% | 31.8% | 51.4% | 22.7% |
| TX | SPECIAL_INCOME | carrier | 636 | 100.0% | 51.6% | 64.5% | 39.0% |
| WA | INSTITUTIONAL_MEDICALLY_NEEDY | carrier | 330 | 49.4% | 70.4% (conditional on cost) | 61.7% | 44.7% (conditional on cost) |
| WA | SPECIAL_INCOME | carrier | 213 | 50.6% | 100.0% | 75.3% | 75.3% |
| DE | SPECIAL_INCOME | pooled | 558 | 100.0% | 31.8% | 47.6% | 20.5% |
| TX | SPECIAL_INCOME | pooled | 636 | 100.0% | 51.6% | 59.9% | 36.8% |
| WA | INSTITUTIONAL_MEDICALLY_NEEDY | pooled | 330 | 49.4% | 70.4% (conditional on cost) | 61.7% | 44.7% (conditional on cost) |
| WA | SPECIAL_INCOME | pooled | 213 | 50.6% | 100.0% | 72.6% | 72.6% |

## Ownership difference (pooled minus carrier, percentage points)

| Group | Resource test | Both | Within 5 points |
|---|---:|---:|---|
| TX | -4.6 | -2.2 | yes |
| DE | -3.8 | -2.2 | yes |
| WA | -1.4 | -1.4 | yes |
| Self-care, pooled | -13.5 | -13.5 | no |

## Washington across its assumed cost of care (headline ownership: carrier)

| Assumption | Income test | Both |
|---|---:|---:|
| $9,000 a month cost of care, $0 medical expenses | 85.4% | 60.2% |
| $6,000 a month cost of care, $0 medical expenses | 75.8% | 54.9% |
| $12,000 a month cost of care, $0 medical expenses | 91.6% | 65.1% |
| $9,000 a month cost of care, $1,000 a month medical expenses | 88.5% | 62.0% |

## Gap to each threshold, weighted quartiles (headline, carrier)

Threshold less value, $ a month for income and $ for resources; negative means the test fails. Modeled cases only.

| State | Income gap (25th, median, 75th) | Resource gap (25th, median, 75th) |
|---|---|---|
| TX | -3,381, 45, 1,641 | -36,598, 2,000, 31,368 |
| DE | -2,757, -1,331, 285 | -67,825, 1,473, 33,191 |
| WA | 712, 1,736, 3,001 | -28,586, 50,801, 70,002 |

## Sensitivity: both spouses in the same facility

Couples where both spouses are unadvanced 2024 frame age 65 or older. Texas receives unit size 2 as input and falls back to individual budgets (unit 1) under G-6120 when the couple exceeds either couple limit; Delaware derives its own unit; Washington budgets each spouse individually. These cells are not part of the validation checks. Pooled same-facility self-care cells (44 records each, under 50) are flagged in `validation.json` and omitted from the table below.

| State | Ownership | Records | Resource test | Both |
|---|---|---:|---:|---:|
| TX | carrier | 394 | 65.7% | 51.5% |
| DE | carrier | 330 | 33.0% | 5.7% |
| WA | carrier | 348 | 59.7% | 56.0% |
| TX | pooled | 394 | 34.6% | 28.4% |
| DE | pooled | 330 | 33.0% | 5.7% |
| WA | pooled | 348 | 25.2% | 24.2% |

Texas G-6120 fallback to individual budgets (unit 1): 77.8% weighted (394 records evaluated) under carrier, 77.8% under pooled.
