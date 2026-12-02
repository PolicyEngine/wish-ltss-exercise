# Results

policyengine-us 2.154.3 (commit `fa8c98f4`), policyengine-core 3.38.0, dataset `hf://datasets/policyengine/populace-us/populace_us_2024.h5@populace-us-2024-spm-20260909` (SHA-256 `6496cc43…`), year 2026. Weighted aggregates only. Built by `scripts/build_tables.py`.

## National totals, 2026

Household net income terms are signed as they move net income: a negative number lowers it. Net burden is the fall in household net income. The employer surcharge reaches households through wages, so it appears in the wages line, not as its own term.

|  | H.R. 4289 (117th) section 5: 0.3% + 0.3%, 0.6% self-employed, all workers | ARC 1.70% (0.85% + 0.85%), exempt if older than 60 on 30 July 2025 (frame age 62+ in 2026) | ARC 1.70%, exempt from frame age 61 in 2026 (sensitivity) | ARC 1.70% on every worker (illustrative only) |
|---|---:|---:|---:|---:|
| Rates (employee / employer / self-employment) | 0.30% / 0.30% / 0.60% | 0.85% / 0.85% / 1.70% | 0.85% / 0.85% / 1.70% | 0.85% / 0.85% / 1.70% |
| Exempt from age | nobody | 62 | 61 | nobody |
| **Surcharge, $B** |  |  |  |  |
|   Employee | 35.11 | 85.18 | 82.58 | 98.98 |
|   Employer | 35.11 | 85.18 | 82.58 | 98.98 |
|   Self-employment | 5.59 | 11.65 | 11.43 | 15.75 |
|   Total | 75.82 | 182.00 | 176.59 | 213.70 |
| **Household net income, change, $B** | -61.09 | -147.07 | -142.74 | -172.49 |
|   Wages (pass-through) | -33.21 | -80.44 | -77.95 | -93.61 |
|   Employee surcharge | -35.11 | -85.18 | -82.58 | -98.98 |
|   Self-employment surcharge | -5.59 | -11.65 | -11.43 | -15.75 |
|   Existing payroll taxes | 2.45 | 5.92 | 5.77 | 6.92 |
|   Federal income tax | 7.98 | 18.63 | 17.96 | 22.48 |
|   Premium tax credit | 0.39 | 0.66 | 0.66 | 0.67 |
|   State and local income tax | 1.67 | 4.00 | 3.86 | 4.72 |
|   Other market income | 0.00 | 0.00 | 0.00 | 0.00 |
|   Benefits | 0.32 | 0.99 | 0.97 | 1.05 |
|   Health costs | 0.00 | 0.00 | 0.00 | 0.00 |
|   Unexplained | 0.00 | 0.00 | 0.00 | 0.00 |
| Workers, millions | 189.7 | 189.7 | 189.7 | 189.7 |
| Liable workers, millions | 189.7 | 162.5 | 159.1 | 189.7 |
| Surcharge per worker, $ | 400 | 959 | 931 | 1,126 |
| Net burden per worker, $ | 322 | 775 | 752 | 909 |
| Surcharge per liable worker, $ | 400 | 1,120 | 1,110 | 1,126 |

## By baseline household income decile

Households are ranked by baseline (current-law) income in every scenario, so the deciles hold the same households throughout.

| Baseline income decile | hr4289: surcharge / worker $ | hr4289: net burden / worker $ | arc: surcharge / worker $ | arc: net burden / worker $ | arc_exempt_61: surcharge / worker $ | arc_exempt_61: net burden / worker $ | arc_all_workers: surcharge / worker $ | arc_all_workers: net burden / worker $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| negative income | 412 | 375 | 788 | 716 | 788 | 716 | 1,161 | 1,058 |
| 1 | 100 | 86 | 243 | 207 | 235 | 200 | 283 | 240 |
| 2 | 169 | 140 | 431 | 344 | 424 | 338 | 478 | 384 |
| 3 | 195 | 161 | 485 | 396 | 474 | 387 | 550 | 452 |
| 4 | 239 | 199 | 608 | 502 | 596 | 493 | 674 | 558 |
| 5 | 263 | 218 | 654 | 545 | 638 | 532 | 741 | 619 |
| 6 | 309 | 256 | 782 | 637 | 765 | 623 | 871 | 711 |
| 7 | 383 | 299 | 949 | 769 | 930 | 753 | 1,080 | 876 |
| 8 | 418 | 340 | 1,020 | 832 | 994 | 811 | 1,177 | 959 |
| 9 | 527 | 429 | 1,322 | 1,076 | 1,297 | 1,056 | 1,486 | 1,208 |
| 10 | 1,165 | 913 | 2,576 | 2,025 | 2,451 | 1,928 | 3,284 | 2,574 |


### H.R. 4289 (117th) section 5: 0.3% + 0.3%, 0.6% self-employed, all workers: offsets

| Baseline income decile | Households (m) | Surcharge $B | Wages $B | Employee surcharge $B | Self-emp. surcharge $B | Existing payroll $B | Federal income tax $B | PTC $B | State/local $B | Benefits $B | Other $B | Net burden $B | Surcharge / worker $ | Net burden / worker $ | Net burden / household $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| negative income | 0.3 | 0.13 | -0.05 | -0.05 | -0.02 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.12 | 412 | 375 | 397 |
| 1 | 17.0 | 1.68 | -0.68 | -0.73 | -0.22 | 0.07 | 0.03 | 0.00 | 0.02 | 0.07 | 0.00 | 1.44 | 100 | 86 | 85 |
| 2 | 13.8 | 2.60 | -1.10 | -1.18 | -0.23 | 0.11 | 0.13 | 0.01 | 0.05 | 0.08 | 0.00 | 2.14 | 169 | 140 | 155 |
| 3 | 12.6 | 2.96 | -1.25 | -1.35 | -0.26 | 0.12 | 0.19 | 0.01 | 0.05 | 0.06 | 0.00 | 2.44 | 195 | 161 | 193 |
| 4 | 12.7 | 4.38 | -1.89 | -2.04 | -0.31 | 0.17 | 0.29 | 0.03 | 0.07 | 0.02 | 0.00 | 3.65 | 239 | 199 | 287 |
| 5 | 12.2 | 5.00 | -2.16 | -2.33 | -0.35 | 0.20 | 0.32 | 0.02 | 0.09 | 0.06 | -0.00 | 4.14 | 263 | 218 | 339 |
| 6 | 11.9 | 6.29 | -2.75 | -2.96 | -0.38 | 0.25 | 0.46 | 0.01 | 0.12 | 0.02 | -0.00 | 5.22 | 309 | 256 | 438 |
| 7 | 11.2 | 7.67 | -3.34 | -3.59 | -0.50 | 0.30 | 0.68 | 0.30 | 0.16 | 0.00 | -0.00 | 5.98 | 383 | 299 | 532 |
| 8 | 10.8 | 8.92 | -3.94 | -4.22 | -0.48 | 0.32 | 0.85 | 0.01 | 0.20 | 0.00 | 0.00 | 7.27 | 418 | 340 | 675 |
| 9 | 10.6 | 11.60 | -5.17 | -5.47 | -0.67 | 0.38 | 1.22 | 0.00 | 0.26 | 0.00 | -0.00 | 9.43 | 527 | 429 | 887 |
| 10 | 11.3 | 24.58 | -10.88 | -11.20 | -2.17 | 0.53 | 3.81 | 0.00 | 0.66 | 0.00 | 0.00 | 19.26 | 1,165 | 913 | 1,706 |


### ARC 1.70% (0.85% + 0.85%), exempt if older than 60 on 30 July 2025 (frame age 62+ in 2026): offsets

| Baseline income decile | Households (m) | Surcharge $B | Wages $B | Employee surcharge $B | Self-emp. surcharge $B | Existing payroll $B | Federal income tax $B | PTC $B | State/local $B | Benefits $B | Other $B | Net burden $B | Surcharge / worker $ | Net burden / worker $ | Net burden / household $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| negative income | 0.3 | 0.26 | -0.10 | -0.11 | -0.04 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.23 | 788 | 716 | 758 |
| 1 | 17.0 | 4.08 | -1.69 | -1.82 | -0.45 | 0.17 | 0.06 | 0.00 | 0.06 | 0.18 | 0.00 | 3.47 | 243 | 207 | 205 |
| 2 | 13.8 | 6.61 | -2.83 | -3.05 | -0.51 | 0.27 | 0.35 | 0.01 | 0.12 | 0.36 | -0.00 | 5.27 | 431 | 344 | 381 |
| 3 | 12.6 | 7.35 | -3.13 | -3.37 | -0.61 | 0.30 | 0.49 | 0.03 | 0.13 | 0.16 | -0.00 | 6.01 | 485 | 396 | 475 |
| 4 | 12.7 | 11.14 | -4.86 | -5.23 | -0.68 | 0.44 | 0.74 | 0.08 | 0.18 | 0.12 | 0.00 | 9.20 | 608 | 502 | 723 |
| 5 | 12.2 | 12.44 | -5.43 | -5.84 | -0.76 | 0.49 | 0.79 | 0.04 | 0.23 | 0.10 | -0.00 | 10.38 | 654 | 545 | 849 |
| 6 | 11.9 | 15.93 | -6.98 | -7.51 | -0.90 | 0.62 | 1.15 | 0.30 | 0.30 | 0.03 | -0.00 | 12.98 | 782 | 637 | 1,089 |
| 7 | 11.2 | 18.99 | -8.40 | -9.03 | -0.94 | 0.73 | 1.69 | 0.15 | 0.40 | 0.01 | -0.00 | 15.38 | 949 | 769 | 1,367 |
| 8 | 10.8 | 21.79 | -9.68 | -10.36 | -1.07 | 0.79 | 2.04 | 0.03 | 0.47 | 0.01 | -0.00 | 17.77 | 1,020 | 832 | 1,651 |
| 9 | 10.6 | 29.08 | -13.09 | -13.84 | -1.39 | 0.93 | 3.05 | 0.01 | 0.66 | 0.00 | -0.00 | 23.67 | 1,322 | 1,076 | 2,227 |
| 10 | 11.3 | 54.34 | -24.25 | -25.02 | -4.30 | 1.16 | 8.26 | 0.01 | 1.43 | 0.00 | 0.00 | 42.72 | 2,576 | 2,025 | 3,784 |


## By the household head's age

| Head's age | hr4289: surcharge / worker $ | hr4289: net burden / worker $ | arc: surcharge / worker $ | arc: net burden / worker $ | arc_exempt_61: surcharge / worker $ | arc_exempt_61: net burden / worker $ | arc_all_workers: surcharge / worker $ | arc_all_workers: net burden / worker $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| under 25 | 225 | 186 | 623 | 516 | 621 | 514 | 635 | 526 |
| 25-34 | 361 | 294 | 1,000 | 809 | 998 | 807 | 1,019 | 824 |
| 35-44 | 424 | 337 | 1,187 | 946 | 1,174 | 937 | 1,196 | 954 |
| 45-54 | 440 | 355 | 1,231 | 994 | 1,228 | 991 | 1,241 | 1,002 |
| 55-60 | 435 | 353 | 1,156 | 946 | 1,125 | 920 | 1,225 | 1,001 |
| 61 | 467 | 376 | 1,239 | 997 | 318 | 264 | 1,315 | 1,060 |
| 62-64 | 477 | 385 | 323 | 264 | 290 | 237 | 1,345 | 1,084 |
| 65+ | 338 | 272 | 262 | 217 | 255 | 211 | 952 | 768 |


### H.R. 4289 (117th) section 5: 0.3% + 0.3%, 0.6% self-employed, all workers: offsets

| Head's age | Households (m) | Surcharge $B | Wages $B | Employee surcharge $B | Self-emp. surcharge $B | Existing payroll $B | Federal income tax $B | PTC $B | State/local $B | Benefits $B | Other $B | Net burden $B | Surcharge / worker $ | Net burden / worker $ | Net burden / household $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| under 25 | 4.7 | 2.01 | -0.88 | -0.95 | -0.12 | 0.07 | 0.15 | 0.00 | 0.03 | 0.02 | 0.00 | 1.67 | 225 | 186 | 352 |
| 25-34 | 20.3 | 12.29 | -5.44 | -5.80 | -0.69 | 0.43 | 1.13 | 0.03 | 0.26 | 0.11 | 0.00 | 9.98 | 361 | 294 | 490 |
| 35-44 | 23.5 | 17.03 | -7.51 | -7.95 | -1.13 | 0.56 | 1.75 | 0.26 | 0.39 | 0.11 | -0.00 | 13.51 | 424 | 337 | 576 |
| 45-54 | 21.0 | 18.57 | -8.17 | -8.62 | -1.33 | 0.58 | 2.04 | 0.08 | 0.43 | 0.03 | 0.00 | 14.96 | 440 | 355 | 713 |
| 55-60 | 13.1 | 10.57 | -4.67 | -4.93 | -0.71 | 0.32 | 1.16 | 0.01 | 0.22 | 0.02 | -0.00 | 8.59 | 435 | 353 | 655 |
| 61 | 2.3 | 1.74 | -0.77 | -0.81 | -0.12 | 0.05 | 0.20 | 0.00 | 0.04 | 0.00 | 0.00 | 1.40 | 467 | 376 | 619 |
| 62-64 | 6.3 | 4.44 | -1.96 | -2.06 | -0.32 | 0.13 | 0.53 | 0.00 | 0.09 | 0.01 | 0.00 | 3.58 | 477 | 385 | 568 |
| 65+ | 33.4 | 9.17 | -3.80 | -4.00 | -1.16 | 0.31 | 1.02 | 0.01 | 0.21 | 0.02 | 0.00 | 7.40 | 338 | 272 | 222 |


### ARC 1.70% (0.85% + 0.85%), exempt if older than 60 on 30 July 2025 (frame age 62+ in 2026): offsets

| Head's age | Households (m) | Surcharge $B | Wages $B | Employee surcharge $B | Self-emp. surcharge $B | Existing payroll $B | Federal income tax $B | PTC $B | State/local $B | Benefits $B | Other $B | Net burden $B | Surcharge / worker $ | Net burden / worker $ | Net burden / household $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| under 25 | 4.7 | 5.57 | -2.45 | -2.63 | -0.31 | 0.20 | 0.40 | 0.01 | 0.10 | 0.07 | 0.00 | 4.61 | 623 | 516 | 973 |
| 25-34 | 20.3 | 34.00 | -15.11 | -16.10 | -1.80 | 1.17 | 3.14 | 0.17 | 0.71 | 0.33 | 0.00 | 27.50 | 1,000 | 809 | 1,352 |
| 35-44 | 23.5 | 47.65 | -21.06 | -22.29 | -3.07 | 1.56 | 4.89 | 0.50 | 1.09 | 0.38 | -0.00 | 37.99 | 1,187 | 946 | 1,620 |
| 45-54 | 21.0 | 51.92 | -22.86 | -24.12 | -3.68 | 1.61 | 5.72 | 0.11 | 1.21 | 0.11 | 0.00 | 41.90 | 1,231 | 994 | 1,997 |
| 55-60 | 13.1 | 28.13 | -12.42 | -13.10 | -1.93 | 0.87 | 3.07 | -0.15 | 0.58 | 0.07 | -0.00 | 23.01 | 1,156 | 946 | 1,756 |
| 61 | 2.3 | 4.62 | -2.05 | -2.15 | -0.31 | 0.13 | 0.55 | 0.00 | 0.10 | 0.01 | 0.00 | 3.72 | 1,239 | 997 | 1,638 |
| 62-64 | 6.3 | 3.00 | -1.34 | -1.43 | -0.15 | 0.11 | 0.27 | 0.01 | 0.07 | 0.01 | 0.00 | 2.45 | 323 | 264 | 389 |
| 65+ | 33.4 | 7.12 | -3.15 | -3.36 | -0.40 | 0.26 | 0.58 | 0.01 | 0.14 | 0.02 | -0.00 | 5.89 | 262 | 217 | 176 |


## By state

| State | hr4289: surcharge / worker $ | hr4289: net burden / worker $ | arc: surcharge / worker $ | arc: net burden / worker $ | arc_exempt_61: surcharge / worker $ | arc_exempt_61: net burden / worker $ | arc_all_workers: surcharge / worker $ | arc_all_workers: net burden / worker $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AK | 355 | 295 | 869 | 724 | 825 | 689 | 1,001 | 834 |
| AL | 339 | 271 | 800 | 636 | 780 | 620 | 956 | 762 |
| AR | 300 | 245 | 750 | 603 | 735 | 593 | 845 | 683 |
| AZ | 357 | 293 | 871 | 716 | 812 | 668 | 1,006 | 826 |
| CA | 481 | 378 | 1,191 | 939 | 1,139 | 899 | 1,356 | 1,066 |
| CO | 441 | 356 | 1,101 | 889 | 1,057 | 855 | 1,243 | 1,003 |
| CT | 476 | 375 | 1,056 | 841 | 1,042 | 830 | 1,342 | 1,065 |
| DC | 575 | 450 | 1,382 | 1,085 | 1,304 | 1,026 | 1,620 | 1,269 |
| DE | 379 | 305 | 908 | 727 | 884 | 707 | 1,069 | 859 |
| FL | 370 | 296 | 860 | 680 | 846 | 669 | 1,042 | 829 |
| GA | 355 | 290 | 835 | 671 | 803 | 646 | 1,001 | 803 |
| HI | 359 | 282 | 831 | 638 | 805 | 617 | 1,013 | 783 |
| IA | 330 | 271 | 809 | 659 | 779 | 634 | 930 | 756 |
| ID | 320 | 262 | 776 | 625 | 767 | 618 | 903 | 728 |
| IL | 435 | 351 | 1,061 | 857 | 1,039 | 841 | 1,225 | 988 |
| IN | 352 | 291 | 773 | 638 | 770 | 635 | 993 | 815 |
| KS | 327 | 266 | 810 | 653 | 778 | 628 | 922 | 745 |
| KY | 317 | 261 | 822 | 675 | 798 | 654 | 894 | 734 |
| LA | 306 | 252 | 706 | 583 | 693 | 572 | 863 | 711 |
| MA | 512 | 410 | 1,178 | 946 | 1,102 | 886 | 1,442 | 1,157 |
| MD | 448 | 356 | 1,004 | 818 | 985 | 802 | 1,264 | 1,020 |
| ME | 343 | 275 | 739 | 594 | 729 | 586 | 966 | 774 |
| MI | 360 | 294 | 851 | 697 | 842 | 689 | 1,014 | 828 |
| MN | 414 | 329 | 1,053 | 831 | 1,047 | 827 | 1,168 | 923 |
| MO | 352 | 285 | 848 | 686 | 829 | 670 | 992 | 804 |
| MS | 278 | 229 | 694 | 545 | 667 | 522 | 785 | 620 |
| MT | 324 | 259 | 819 | 660 | 811 | 653 | 914 | 737 |
| NC | 365 | 298 | 954 | 781 | 937 | 767 | 1,027 | 840 |
| ND | 382 | 317 | 991 | 825 | 962 | 802 | 1,076 | 895 |
| NE | 339 | 277 | 804 | 657 | 796 | 651 | 954 | 780 |
| NH | 436 | 364 | 951 | 795 | 917 | 766 | 1,230 | 1,025 |
| NJ | 474 | 380 | 1,022 | 822 | 989 | 798 | 1,335 | 1,069 |
| NM | 310 | 251 | 744 | 598 | 701 | 565 | 874 | 707 |
| NV | 359 | 301 | 845 | 707 | 837 | 700 | 1,012 | 848 |
| NY | 475 | 374 | 1,144 | 903 | 1,130 | 891 | 1,339 | 1,056 |
| OH | 348 | 284 | 893 | 735 | 846 | 697 | 982 | 810 |
| OK | 316 | 259 | 838 | 688 | 826 | 677 | 891 | 729 |
| OR | 373 | 294 | 844 | 667 | 832 | 656 | 1,052 | 828 |
| PA | 405 | 331 | 958 | 784 | 930 | 761 | 1,141 | 934 |
| RI | 383 | 308 | 834 | 664 | 803 | 638 | 1,081 | 859 |
| SC | 321 | 242 | 806 | 635 | 766 | 603 | 906 | 716 |
| SD | 324 | 272 | 808 | 677 | 759 | 635 | 913 | 765 |
| TN | 365 | 299 | 826 | 685 | 811 | 673 | 1,029 | 851 |
| TX | 374 | 308 | 920 | 773 | 885 | 744 | 1,055 | 885 |
| UT | 383 | 313 | 1,006 | 821 | 1,003 | 819 | 1,079 | 881 |
| VA | 431 | 347 | 874 | 708 | 868 | 703 | 1,213 | 976 |
| VT | 351 | 281 | 749 | 614 | 718 | 588 | 988 | 796 |
| WA | 480 | 397 | 1,220 | 1,007 | 1,188 | 981 | 1,353 | 1,118 |
| WI | 346 | 281 | 839 | 681 | 798 | 649 | 976 | 792 |
| WV | 301 | 243 | 705 | 572 | 689 | 558 | 849 | 690 |
| WY | 351 | 294 | 814 | 684 | 797 | 670 | 990 | 827 |


### H.R. 4289 (117th) section 5: 0.3% + 0.3%, 0.6% self-employed, all workers: offsets

| State | Households (m) | Surcharge $B | Wages $B | Employee surcharge $B | Self-emp. surcharge $B | Existing payroll $B | Federal income tax $B | PTC $B | State/local $B | Benefits $B | Other $B | Net burden $B | Surcharge / worker $ | Net burden / worker $ | Net burden / household $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AK | 0.2 | 0.15 | -0.07 | -0.07 | -0.01 | 0.01 | 0.01 | 0.00 | 0.00 | 0.00 | -0.00 | 0.13 | 355 | 295 | 527 |
| AL | 1.9 | 0.85 | -0.36 | -0.39 | -0.08 | 0.03 | 0.08 | 0.00 | 0.03 | 0.00 | -0.00 | 0.68 | 339 | 271 | 358 |
| AR | 1.1 | 0.48 | -0.21 | -0.22 | -0.03 | 0.02 | 0.04 | 0.00 | 0.01 | 0.00 | 0.00 | 0.39 | 300 | 245 | 356 |
| AZ | 2.7 | 1.44 | -0.63 | -0.67 | -0.11 | 0.05 | 0.14 | 0.00 | 0.02 | 0.01 | -0.00 | 1.19 | 357 | 293 | 436 |
| CA | 13.8 | 10.86 | -4.85 | -5.10 | -0.66 | 0.38 | 1.21 | 0.01 | 0.44 | 0.03 | -0.00 | 8.54 | 481 | 378 | 619 |
| CO | 2.1 | 1.55 | -0.67 | -0.71 | -0.13 | 0.05 | 0.17 | 0.00 | 0.03 | 0.00 | -0.00 | 1.25 | 441 | 356 | 586 |
| CT | 1.4 | 1.07 | -0.48 | -0.50 | -0.07 | 0.03 | 0.13 | 0.00 | 0.04 | 0.00 | 0.00 | 0.85 | 476 | 375 | 614 |
| DC | 0.3 | 0.24 | -0.11 | -0.11 | -0.02 | 0.01 | 0.03 | 0.00 | 0.01 | 0.00 | -0.00 | 0.19 | 575 | 450 | 650 |
| DE | 0.4 | 0.21 | -0.09 | -0.10 | -0.02 | 0.01 | 0.02 | 0.00 | 0.01 | 0.00 | 0.00 | 0.17 | 379 | 305 | 448 |
| FL | 9.0 | 4.76 | -2.06 | -2.17 | -0.41 | 0.15 | 0.52 | 0.15 | 0.00 | 0.02 | -0.00 | 3.82 | 370 | 296 | 424 |
| GA | 4.0 | 2.18 | -0.96 | -1.02 | -0.14 | 0.07 | 0.22 | 0.00 | 0.05 | 0.01 | 0.00 | 1.77 | 355 | 290 | 446 |
| HI | 0.5 | 0.29 | -0.12 | -0.13 | -0.02 | 0.01 | 0.03 | 0.00 | 0.01 | 0.01 | 0.00 | 0.23 | 359 | 282 | 485 |
| IA | 1.2 | 0.63 | -0.27 | -0.29 | -0.05 | 0.02 | 0.06 | 0.00 | 0.01 | 0.00 | 0.00 | 0.52 | 330 | 271 | 438 |
| ID | 0.7 | 0.35 | -0.15 | -0.16 | -0.02 | 0.01 | 0.03 | 0.00 | 0.01 | 0.00 | -0.00 | 0.28 | 320 | 262 | 419 |
| IL | 4.8 | 3.08 | -1.33 | -1.41 | -0.26 | 0.09 | 0.34 | 0.00 | 0.07 | 0.01 | -0.00 | 2.49 | 435 | 351 | 514 |
| IN | 2.5 | 1.31 | -0.58 | -0.62 | -0.08 | 0.04 | 0.12 | 0.00 | 0.03 | 0.00 | 0.00 | 1.08 | 352 | 291 | 437 |
| KS | 1.1 | 0.56 | -0.25 | -0.27 | -0.02 | 0.02 | 0.05 | 0.00 | 0.01 | 0.00 | 0.00 | 0.46 | 327 | 266 | 413 |
| KY | 1.7 | 0.76 | -0.33 | -0.35 | -0.07 | 0.03 | 0.07 | 0.00 | 0.01 | 0.00 | -0.00 | 0.63 | 317 | 261 | 364 |
| LA | 1.7 | 0.73 | -0.32 | -0.34 | -0.04 | 0.02 | 0.07 | 0.00 | 0.01 | 0.00 | -0.00 | 0.60 | 306 | 252 | 346 |
| MA | 2.7 | 2.18 | -0.97 | -1.01 | -0.16 | 0.06 | 0.26 | 0.00 | 0.05 | 0.01 | -0.00 | 1.75 | 512 | 410 | 652 |
| MD | 2.3 | 1.66 | -0.71 | -0.75 | -0.16 | 0.05 | 0.18 | 0.00 | 0.07 | 0.00 | -0.00 | 1.31 | 448 | 356 | 575 |
| ME | 0.6 | 0.28 | -0.12 | -0.13 | -0.02 | 0.01 | 0.03 | 0.00 | 0.01 | 0.00 | -0.00 | 0.22 | 343 | 275 | 407 |
| MI | 3.8 | 1.98 | -0.86 | -0.91 | -0.16 | 0.06 | 0.20 | 0.00 | 0.04 | 0.01 | -0.00 | 1.61 | 360 | 294 | 422 |
| MN | 2.2 | 1.41 | -0.62 | -0.65 | -0.10 | 0.05 | 0.15 | 0.00 | 0.05 | 0.00 | -0.00 | 1.12 | 414 | 329 | 501 |
| MO | 2.2 | 1.16 | -0.51 | -0.54 | -0.08 | 0.04 | 0.11 | 0.00 | 0.03 | 0.00 | -0.00 | 0.94 | 352 | 285 | 419 |
| MS | 1.1 | 0.41 | -0.18 | -0.19 | -0.02 | 0.01 | 0.04 | 0.00 | 0.01 | 0.00 | 0.00 | 0.34 | 278 | 229 | 300 |
| MT | 0.4 | 0.21 | -0.09 | -0.09 | -0.02 | 0.01 | 0.02 | 0.00 | 0.01 | 0.00 | -0.00 | 0.16 | 324 | 259 | 391 |
| NC | 4.1 | 2.22 | -0.95 | -1.01 | -0.20 | 0.07 | 0.21 | 0.01 | 0.04 | 0.01 | -0.00 | 1.81 | 365 | 298 | 438 |
| ND | 0.3 | 0.18 | -0.07 | -0.07 | -0.03 | 0.01 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 | 0.15 | 382 | 317 | 515 |
| NE | 0.7 | 0.40 | -0.18 | -0.19 | -0.02 | 0.01 | 0.04 | 0.00 | 0.01 | 0.00 | 0.00 | 0.32 | 339 | 277 | 475 |
| NH | 0.5 | 0.39 | -0.17 | -0.18 | -0.02 | 0.01 | 0.04 | 0.00 | 0.00 | 0.00 | -0.00 | 0.32 | 436 | 364 | 603 |
| NJ | 3.5 | 2.75 | -1.21 | -1.27 | -0.20 | 0.08 | 0.31 | 0.00 | 0.08 | 0.01 | 0.00 | 2.21 | 474 | 380 | 633 |
| NM | 0.8 | 0.33 | -0.14 | -0.15 | -0.02 | 0.01 | 0.03 | 0.00 | 0.01 | 0.00 | 0.00 | 0.27 | 310 | 251 | 326 |
| NV | 1.1 | 0.65 | -0.29 | -0.30 | -0.04 | 0.02 | 0.06 | 0.00 | 0.00 | 0.00 | 0.00 | 0.55 | 359 | 301 | 475 |
| NY | 7.6 | 5.19 | -2.28 | -2.39 | -0.40 | 0.15 | 0.61 | 0.00 | 0.21 | 0.02 | 0.00 | 4.09 | 475 | 374 | 534 |
| OH | 4.5 | 2.33 | -1.02 | -1.08 | -0.17 | 0.08 | 0.22 | 0.00 | 0.03 | 0.04 | -0.00 | 1.90 | 348 | 284 | 426 |
| OK | 1.5 | 0.64 | -0.28 | -0.30 | -0.04 | 0.02 | 0.06 | 0.00 | 0.01 | 0.00 | 0.00 | 0.53 | 316 | 259 | 341 |
| OR | 1.6 | 0.90 | -0.39 | -0.41 | -0.08 | 0.03 | 0.09 | 0.00 | 0.04 | 0.00 | 0.00 | 0.71 | 373 | 294 | 446 |
| PA | 5.0 | 2.94 | -1.25 | -1.33 | -0.29 | 0.09 | 0.31 | 0.00 | 0.04 | 0.02 | -0.00 | 2.40 | 405 | 331 | 480 |
| RI | 0.5 | 0.25 | -0.11 | -0.12 | -0.01 | 0.01 | 0.03 | 0.00 | 0.01 | 0.00 | 0.00 | 0.20 | 383 | 308 | 442 |
| SC | 2.1 | 0.93 | -0.42 | -0.44 | -0.04 | 0.03 | 0.09 | 0.06 | 0.02 | 0.00 | -0.00 | 0.70 | 321 | 242 | 338 |
| SD | 0.4 | 0.17 | -0.08 | -0.08 | -0.01 | 0.01 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 | 0.15 | 324 | 272 | 402 |
| TN | 2.6 | 1.42 | -0.60 | -0.63 | -0.16 | 0.05 | 0.15 | 0.00 | 0.00 | 0.02 | -0.00 | 1.17 | 365 | 299 | 447 |
| TX | 10.7 | 6.48 | -2.87 | -3.03 | -0.42 | 0.20 | 0.66 | 0.11 | 0.00 | 0.02 | 0.00 | 5.33 | 374 | 308 | 497 |
| UT | 1.1 | 0.75 | -0.32 | -0.34 | -0.07 | 0.02 | 0.07 | 0.00 | 0.02 | 0.00 | 0.00 | 0.62 | 383 | 313 | 549 |
| VA | 3.1 | 2.15 | -0.95 | -1.01 | -0.13 | 0.07 | 0.23 | 0.00 | 0.06 | 0.00 | 0.00 | 1.73 | 431 | 347 | 564 |
| VT | 0.3 | 0.14 | -0.06 | -0.06 | -0.01 | 0.00 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.11 | 351 | 281 | 415 |
| WA | 2.8 | 2.18 | -0.97 | -1.02 | -0.13 | 0.07 | 0.24 | 0.00 | 0.00 | 0.00 | 0.00 | 1.80 | 480 | 397 | 635 |
| WI | 2.4 | 1.26 | -0.55 | -0.58 | -0.09 | 0.04 | 0.12 | 0.00 | 0.03 | 0.01 | 0.00 | 1.02 | 346 | 281 | 430 |
| WV | 0.6 | 0.27 | -0.12 | -0.13 | -0.01 | 0.01 | 0.02 | 0.00 | 0.01 | 0.00 | -0.00 | 0.22 | 301 | 243 | 345 |
| WY | 0.2 | 0.12 | -0.05 | -0.05 | -0.01 | 0.00 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.10 | 351 | 294 | 445 |


### ARC 1.70% (0.85% + 0.85%), exempt if older than 60 on 30 July 2025 (frame age 62+ in 2026): offsets

| State | Households (m) | Surcharge $B | Wages $B | Employee surcharge $B | Self-emp. surcharge $B | Existing payroll $B | Federal income tax $B | PTC $B | State/local $B | Benefits $B | Other $B | Net burden $B | Surcharge / worker $ | Net burden / worker $ | Net burden / household $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AK | 0.2 | 0.37 | -0.16 | -0.17 | -0.02 | 0.01 | 0.04 | 0.00 | 0.00 | 0.00 | 0.00 | 0.31 | 869 | 724 | 1,293 |
| AL | 1.9 | 2.00 | -0.87 | -0.93 | -0.15 | 0.07 | 0.19 | 0.01 | 0.08 | 0.01 | -0.00 | 1.59 | 800 | 636 | 842 |
| AR | 1.1 | 1.20 | -0.53 | -0.57 | -0.06 | 0.04 | 0.11 | 0.00 | 0.02 | 0.02 | -0.00 | 0.96 | 750 | 603 | 875 |
| AZ | 2.7 | 3.52 | -1.54 | -1.65 | -0.23 | 0.12 | 0.34 | 0.01 | 0.04 | 0.02 | -0.00 | 2.90 | 871 | 716 | 1,064 |
| CA | 13.8 | 26.89 | -12.12 | -12.75 | -1.38 | 0.93 | 2.94 | 0.03 | 1.08 | 0.09 | 0.00 | 21.18 | 1,191 | 939 | 1,534 |
| CO | 2.1 | 3.87 | -1.68 | -1.79 | -0.29 | 0.13 | 0.42 | 0.00 | 0.08 | 0.01 | 0.00 | 3.13 | 1,101 | 889 | 1,463 |
| CT | 1.4 | 2.38 | -1.05 | -1.11 | -0.16 | 0.08 | 0.26 | 0.00 | 0.07 | 0.01 | 0.00 | 1.90 | 1,056 | 841 | 1,376 |
| DC | 0.3 | 0.58 | -0.26 | -0.27 | -0.03 | 0.02 | 0.07 | 0.00 | 0.02 | 0.00 | -0.00 | 0.45 | 1,382 | 1,085 | 1,567 |
| DE | 0.4 | 0.51 | -0.23 | -0.24 | -0.03 | 0.02 | 0.05 | 0.00 | 0.02 | 0.00 | -0.00 | 0.41 | 908 | 727 | 1,068 |
| FL | 9.0 | 11.08 | -4.87 | -5.15 | -0.79 | 0.34 | 1.17 | 0.47 | 0.00 | 0.05 | 0.00 | 8.77 | 860 | 680 | 975 |
| GA | 4.0 | 5.11 | -2.31 | -2.46 | -0.20 | 0.17 | 0.47 | 0.01 | 0.11 | 0.09 | 0.00 | 4.11 | 835 | 671 | 1,033 |
| HI | 0.5 | 0.67 | -0.30 | -0.32 | -0.03 | 0.02 | 0.06 | 0.00 | 0.02 | 0.03 | 0.00 | 0.51 | 831 | 638 | 1,098 |
| IA | 1.2 | 1.55 | -0.69 | -0.74 | -0.08 | 0.05 | 0.14 | 0.00 | 0.03 | 0.02 | -0.00 | 1.26 | 809 | 659 | 1,065 |
| ID | 0.7 | 0.84 | -0.37 | -0.39 | -0.05 | 0.03 | 0.08 | 0.00 | 0.02 | 0.01 | -0.00 | 0.67 | 776 | 625 | 999 |
| IL | 4.8 | 7.51 | -3.25 | -3.44 | -0.63 | 0.22 | 0.81 | 0.01 | 0.18 | 0.03 | -0.00 | 6.07 | 1,061 | 857 | 1,256 |
| IN | 2.5 | 2.88 | -1.26 | -1.35 | -0.19 | 0.09 | 0.23 | 0.01 | 0.06 | 0.03 | -0.00 | 2.38 | 773 | 638 | 958 |
| KS | 1.1 | 1.39 | -0.62 | -0.66 | -0.06 | 0.05 | 0.13 | 0.00 | 0.04 | 0.01 | -0.00 | 1.12 | 810 | 653 | 1,013 |
| KY | 1.7 | 1.98 | -0.85 | -0.91 | -0.16 | 0.07 | 0.18 | 0.00 | 0.04 | 0.01 | 0.00 | 1.62 | 822 | 675 | 941 |
| LA | 1.7 | 1.68 | -0.75 | -0.80 | -0.07 | 0.06 | 0.14 | 0.00 | 0.03 | 0.01 | -0.00 | 1.39 | 706 | 583 | 800 |
| MA | 2.7 | 5.03 | -2.24 | -2.35 | -0.34 | 0.14 | 0.59 | 0.00 | 0.13 | 0.02 | -0.00 | 4.04 | 1,178 | 946 | 1,505 |
| MD | 2.3 | 3.71 | -1.57 | -1.67 | -0.37 | 0.12 | 0.37 | -0.09 | 0.16 | 0.03 | -0.00 | 3.02 | 1,004 | 818 | 1,323 |
| ME | 0.6 | 0.60 | -0.27 | -0.28 | -0.04 | 0.02 | 0.05 | 0.00 | 0.02 | 0.00 | -0.00 | 0.48 | 739 | 594 | 880 |
| MI | 3.8 | 4.67 | -2.06 | -2.19 | -0.29 | 0.15 | 0.45 | 0.01 | 0.09 | 0.02 | -0.00 | 3.82 | 851 | 697 | 1,001 |
| MN | 2.2 | 3.58 | -1.57 | -1.66 | -0.25 | 0.12 | 0.39 | 0.00 | 0.14 | 0.02 | -0.00 | 2.83 | 1,053 | 831 | 1,267 |
| MO | 2.2 | 2.80 | -1.24 | -1.32 | -0.15 | 0.09 | 0.27 | 0.01 | 0.07 | 0.01 | -0.00 | 2.27 | 848 | 686 | 1,009 |
| MS | 1.1 | 1.02 | -0.46 | -0.49 | -0.04 | 0.03 | 0.09 | 0.04 | 0.02 | 0.01 | 0.00 | 0.80 | 694 | 545 | 713 |
| MT | 0.4 | 0.52 | -0.23 | -0.24 | -0.04 | 0.02 | 0.05 | 0.00 | 0.01 | 0.00 | 0.00 | 0.42 | 819 | 660 | 997 |
| NC | 4.1 | 5.81 | -2.54 | -2.69 | -0.42 | 0.19 | 0.55 | 0.02 | 0.11 | 0.03 | -0.00 | 4.75 | 954 | 781 | 1,148 |
| ND | 0.3 | 0.47 | -0.18 | -0.19 | -0.09 | 0.02 | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 | 0.39 | 991 | 825 | 1,341 |
| NE | 0.7 | 0.94 | -0.43 | -0.46 | -0.02 | 0.03 | 0.09 | 0.00 | 0.02 | 0.00 | 0.00 | 0.77 | 804 | 657 | 1,128 |
| NH | 0.5 | 0.84 | -0.37 | -0.39 | -0.05 | 0.03 | 0.09 | 0.00 | 0.00 | 0.00 | -0.00 | 0.70 | 951 | 795 | 1,317 |
| NJ | 3.5 | 5.93 | -2.56 | -2.71 | -0.52 | 0.19 | 0.64 | 0.01 | 0.16 | 0.02 | 0.00 | 4.77 | 1,022 | 822 | 1,370 |
| NM | 0.8 | 0.79 | -0.36 | -0.38 | -0.02 | 0.03 | 0.08 | 0.00 | 0.02 | 0.01 | 0.00 | 0.63 | 744 | 598 | 775 |
| NV | 1.1 | 1.53 | -0.67 | -0.72 | -0.10 | 0.05 | 0.15 | 0.00 | 0.00 | 0.01 | -0.00 | 1.28 | 845 | 707 | 1,117 |
| NY | 7.6 | 12.50 | -5.60 | -5.89 | -0.73 | 0.37 | 1.45 | 0.00 | 0.48 | 0.05 | 0.00 | 9.86 | 1,144 | 903 | 1,290 |
| OH | 4.5 | 5.97 | -2.64 | -2.79 | -0.39 | 0.19 | 0.59 | 0.00 | 0.07 | 0.05 | -0.00 | 4.92 | 893 | 735 | 1,103 |
| OK | 1.5 | 1.70 | -0.76 | -0.81 | -0.08 | 0.06 | 0.15 | 0.01 | 0.03 | 0.01 | -0.00 | 1.40 | 838 | 688 | 906 |
| OR | 1.6 | 2.04 | -0.89 | -0.95 | -0.14 | 0.07 | 0.19 | 0.00 | 0.10 | 0.01 | 0.00 | 1.61 | 844 | 667 | 1,012 |
| PA | 5.0 | 6.97 | -2.93 | -3.11 | -0.75 | 0.22 | 0.72 | 0.01 | 0.09 | 0.04 | 0.00 | 5.70 | 958 | 784 | 1,138 |
| RI | 0.5 | 0.54 | -0.24 | -0.26 | -0.02 | 0.02 | 0.05 | 0.00 | 0.01 | 0.01 | 0.00 | 0.43 | 834 | 664 | 951 |
| SC | 2.1 | 2.33 | -1.05 | -1.11 | -0.10 | 0.07 | 0.23 | 0.07 | 0.05 | 0.01 | 0.00 | 1.84 | 806 | 635 | 888 |
| SD | 0.4 | 0.43 | -0.19 | -0.20 | -0.03 | 0.01 | 0.04 | 0.00 | 0.00 | 0.00 | 0.00 | 0.36 | 808 | 677 | 1,001 |
| TN | 2.6 | 3.22 | -1.37 | -1.46 | -0.30 | 0.12 | 0.30 | 0.01 | 0.00 | 0.04 | -0.00 | 2.67 | 826 | 685 | 1,024 |
| TX | 10.7 | 15.93 | -7.11 | -7.53 | -0.87 | 0.50 | 1.57 | -0.04 | 0.00 | 0.09 | 0.00 | 13.39 | 920 | 773 | 1,250 |
| UT | 1.1 | 1.98 | -0.86 | -0.92 | -0.15 | 0.06 | 0.19 | 0.01 | 0.05 | 0.01 | -0.00 | 1.62 | 1,006 | 821 | 1,441 |
| VA | 3.1 | 4.36 | -1.91 | -2.03 | -0.29 | 0.15 | 0.39 | 0.01 | 0.12 | 0.03 | -0.00 | 3.53 | 874 | 708 | 1,150 |
| VT | 0.3 | 0.29 | -0.13 | -0.14 | -0.02 | 0.01 | 0.02 | 0.00 | 0.01 | 0.00 | -0.00 | 0.24 | 749 | 614 | 907 |
| WA | 2.8 | 5.53 | -2.52 | -2.66 | -0.22 | 0.19 | 0.63 | 0.00 | 0.00 | 0.01 | -0.00 | 4.56 | 1,220 | 1,007 | 1,611 |
| WI | 2.4 | 3.04 | -1.36 | -1.44 | -0.16 | 0.10 | 0.29 | 0.01 | 0.08 | 0.01 | -0.00 | 2.47 | 839 | 681 | 1,041 |
| WV | 0.6 | 0.63 | -0.28 | -0.30 | -0.03 | 0.02 | 0.05 | 0.00 | 0.02 | 0.01 | -0.00 | 0.51 | 705 | 572 | 810 |
| WY | 0.2 | 0.28 | -0.12 | -0.13 | -0.02 | 0.01 | 0.03 | 0.00 | 0.00 | 0.00 | -0.00 | 0.24 | 814 | 684 | 1,036 |


### By the worker's own age

People with wages or self-employment income, by their own age, so the exemption shows where it falls. The wage change is the pass-through of the employer half.

| Worker's age | Workers (m) | hr4289: surcharge $B | hr4289: per worker $ | hr4289: wage change / worker $ | arc: surcharge $B | arc: per worker $ | arc: wage change / worker $ | arc_exempt_61: surcharge $B | arc_exempt_61: per worker $ | arc_exempt_61: wage change / worker $ | arc_all_workers: surcharge $B | arc_all_workers: per worker $ | arc_all_workers: wage change / worker $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| under 25 | 22.8 | 3.67 | 161 | -72 | 10.34 | 453 | -203 | 10.34 | 453 | -203 | 10.34 | 453 | -203 |
| 25-34 | 40.9 | 13.56 | 331 | -147 | 38.22 | 934 | -414 | 38.22 | 934 | -414 | 38.22 | 934 | -414 |
| 35-44 | 39.3 | 16.99 | 433 | -191 | 47.88 | 1,219 | -539 | 47.88 | 1,219 | -539 | 47.88 | 1,219 | -539 |
| 45-54 | 35.0 | 18.04 | 516 | -228 | 50.85 | 1,454 | -642 | 50.85 | 1,454 | -642 | 50.85 | 1,454 | -642 |
| 55-60 | 21.1 | 10.40 | 493 | -215 | 29.30 | 1,390 | -607 | 29.30 | 1,390 | -607 | 29.30 | 1,390 | -607 |
| 61 | 3.4 | 1.92 | 562 | -258 | 5.41 | 1,583 | -727 | 0.00 | 0 | 0 | 5.41 | 1,583 | -727 |
| 62-64 | 7.7 | 4.19 | 542 | -238 | 0.00 | 0 | 0 | 0.00 | 0 | 0 | 11.81 | 1,527 | -669 |
| 65+ | 19.5 | 7.06 | 361 | -145 | 0.00 | 0 | 0 | 0.00 | 0 | 0 | 19.89 | 1,018 | -409 |


## The residual in household net income (H.R. 4289)

The 28 November smoke test left about $4.3 billion of the change in household net income unexplained by wages, the two Medicare taxes and federal income tax. The run below walks household net income to its leaves and lists every other leaf's change.

| Term | $B |
|---|---:|
| Household net income | -61.09 |
| Employment income (wage pass-through) | -33.21 |
| less employee Medicare tax | -34.63 |
| less self-employment Medicare tax | -5.50 |
| less federal income tax (`income_tax`) | 7.98 |
| **Residual** | **4.27** |

The residual, leaf by leaf (household net income sign: positive comes back to households):

| Leaf | $B |
|---|---:|
| tax:household_state_tax_before_refundable_credits | 1.56 |
| tax:employee_social_security_tax | 1.42 |
| refundable:premium_tax_credit_in_force | 0.39 |
| tax:self_employment_social_security_tax | 0.26 |
| benefit:snap | 0.22 |
| tax:additional_medicare_tax | 0.11 |
| tax:employee_state_payroll_tax | 0.09 |
| tax:local_income_tax_before_refundable_credits | 0.07 |
| refundable:household_refundable_state_tax_credits | 0.05 |
| benefit:free_school_meals | 0.04 |
| benefit:wic | 0.02 |
| benefit:ssi | 0.02 |
| 50 other leaves, each under $0.01B | 0.02 |
| **Sum of these leaves** | **4.27** |

The residual less the sum of these leaves is 0.00 billion dollars. A nonzero value would come from federal income tax, where `income_tax` and the leaves household net income uses for it (income tax before refundable credits, flat tax and refundable credits) could differ; here they differ by 0.00 billion dollars.


## Reconciling ARC's base

ARC's contribution line is the new levy alone, so the comparison is with the surcharge. ARC labels a row's year as running from 31 July to the next 30 June ("2025 represents July 31, 2025 through June 30, 2026"), which leaves open how a row splits across calendar years, so calendar 2026 is shown both ways. ARC exempts people older than 60 at the start (30 July 2025); in 2026 that cohort is about 62 and older, which is the headline cutoff here. The model doesn't advance the frame's ages from 2024 (no one's age differs between the two years), so the frame's ages stand in for 2026 ages (see the README).

| Step | $B |
|---|---:|
| 1.70% on every worker's wages and taxable self-employment income, before wages move | 215.44 |
| less the exempt cohort (frame age 62 and older) | -31.96 |
| = 1.70% on the liable workers' static base | 183.48 |
| less the smaller base after the employer half passes through to wages | -1.48 |
| **= modeled ARC surcharge, calendar 2026** | **182.00** |
| ARC B.1, calendar 2026: half of each row (rows as July-to-June years) | 189.5 |
| ARC B.1, calendar 2026: 7/12 of the 2025 row and 5/12 of the 2026 row (rows as years from 31 July) | 188.6 |
| ARC B.1, 2026 row (31 July 2026 to 30 June 2027, as ARC labels it) | 195.0 |
| **Model less ARC's calendar 2026: half of each row** | **-7.50** |
| **Model less ARC's calendar 2026: 7/12 of the 2025 row and 5/12 of the 2026 row** | **-6.58** |
| Model less ARC's 2026 row | -13.00 |
| Check: the all-worker run's surcharge (illustrative) | 213.70 |

Static surcharge (1.70% before wages move) by exemption cutoff, from the baseline bases by single year of frame age:

| Exempt | Static surcharge on the rest $B | Exempt cohort's base × 1.70% $B |
|---|---:|---:|
| 60 and older | 173.03 | 42.41 |
| 61 and older | 178.02 | 37.42 |
| 62 and older | 183.48 | 31.96 |
| 63 and older | 187.34 | 28.10 |
| 64 and older | 191.80 | 23.64 |

Whatever gap remains after these steps is not explained here. Candidates: ARC's wage projection and covered-earnings definition, coverage the model may treat differently (public-sector, railroad and §1402 earnings), and the frame's wage totals.


## Household examples, July 2026

Every case is a counterfactual: the applicant has been in a nursing facility for 30 or more consecutive days (`INSTITUTIONAL`). Every input is in `results/households/inputs.json`. Gaps are threshold less value: negative fails.

### TX

| Case | Applicant | Pathway | Unit | Income $/mo | Income threshold | Income gap $ | Resources tested $ | Resource threshold $ | Resource gap $ | Home equity $ | Equity limit $ | Equity gap $ | Passes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_modest | applicant | SPECIAL_INCOME | 1 | 1,600 | special income limit $2,982 | 1,382 | 1,500 | 2,000 | 500 | 0 | 752,000 | – | **yes** |
| single_250_300 | applicant | SPECIAL_INCOME | 1 | 2,700 | special income limit $2,982 | 282 | 1,500 | 2,000 | 500 | 0 | 752,000 | – | **yes** |
| single_above_300 | applicant | SPECIAL_INCOME | 1 | 3,300 | special income limit $2,982 | -318 | 1,500 | 2,000 | 500 | 0 | 752,000 | – | no |
| single_resources_12k | applicant | SPECIAL_INCOME | 1 | 1,600 | special income limit $2,982 | 1,382 | 12,000 | 2,000 | -10,000 | 0 | 752,000 | – | no |
| single_home_900k | applicant | SPECIAL_INCOME | 1 | 1,600 | special income limit $2,982 | 1,382 | 1,500 | 2,000 | 500 | 900,000 | 752,000 | -148,000 | no |
| single_home_1250k | applicant | SPECIAL_INCOME | 1 | 1,600 | special income limit $2,982 | 1,382 | 1,500 | 2,000 | 500 | 1,250,000 | 752,000 | -498,000 | no |
| couple_spouse_63 | applicant | SPECIAL_INCOME | 1 | 1,500 | special income limit $2,982 | 1,482 | 60,000 | 34,532 | -25,468 | 175,000 | 752,000 | exempt (spouse at home) | no |
| couple_spouse_58 | applicant | SPECIAL_INCOME | 1 | 1,500 | special income limit $2,982 | 1,482 | 60,000 | 34,532 | -25,468 | 175,000 | 752,000 | exempt (spouse at home) | no |
| couple_same_facility | applicant | SPECIAL_INCOME | 2 | 2,300 | special income limit $5,964 | 3,664 | 2,400 | 3,000 | 600 | 0 | 752,000 | – | **yes** |
| couple_same_facility | spouse | SPECIAL_INCOME | 2 | 2,300 | special income limit $5,964 | 3,664 | 2,400 | 3,000 | 600 | 0 | 752,000 | – | **yes** |

### DE

| Case | Applicant | Pathway | Unit | Income $/mo | Income threshold | Income gap $ | Resources tested $ | Resource threshold $ | Resource gap $ | Home equity $ | Equity limit $ | Equity gap $ | Passes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_modest | applicant | SPECIAL_INCOME | 1 | 1,580 | special income limit $2,485 | 905 | 1,500 | 2,000 | 500 | 0 | 752,000 | – | **yes** |
| single_250_300 | applicant | SPECIAL_INCOME | 1 | 2,680 | special income limit $2,485 | -195 | 1,500 | 2,000 | 500 | 0 | 752,000 | – | no |
| single_above_300 | applicant | SPECIAL_INCOME | 1 | 3,280 | special income limit $2,485 | -795 | 1,500 | 2,000 | 500 | 0 | 752,000 | – | no |
| single_resources_12k | applicant | SPECIAL_INCOME | 1 | 1,580 | special income limit $2,485 | 905 | 12,000 | 2,000 | -10,000 | 0 | 752,000 | – | no |
| single_home_900k | applicant | SPECIAL_INCOME | 1 | 1,580 | special income limit $2,485 | 905 | 1,500 | 2,000 | 500 | 900,000 | 752,000 | -148,000 | no |
| single_home_1250k | applicant | SPECIAL_INCOME | 1 | 1,580 | special income limit $2,485 | 905 | 1,500 | 2,000 | 500 | 1,250,000 | 752,000 | -498,000 | no |
| couple_spouse_63 | applicant | SPECIAL_INCOME | 1 | 1,480 | special income limit $2,485 | 1,005 | 60,000 | 34,532 | -25,468 | 175,000 | 752,000 | exempt (spouse at home) | no |
| couple_spouse_58 | applicant | SPECIAL_INCOME | 1 | 1,480 | special income limit $2,485 | 1,005 | 60,000 | 34,532 | -25,468 | 175,000 | 752,000 | exempt (spouse at home) | no |
| couple_same_facility | applicant | SPECIAL_INCOME | 2 | 2,280 | special income limit $3,728 | 1,448 | 2,400 | 3,000 | 600 | 0 | 752,000 | – | **yes** |
| couple_same_facility | spouse | SPECIAL_INCOME | 2 | 2,280 | special income limit $3,728 | 1,448 | 2,400 | 3,000 | 600 | 0 | 752,000 | – | **yes** |

### WA

| Case | Applicant | Pathway | Unit | Income $/mo | Income threshold | Income gap $ | Resources tested $ | Resource threshold $ | Resource gap $ | Home equity $ | Equity limit $ | Equity gap $ | Passes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single_modest | applicant | SPECIAL_INCOME | 1 | 1,600 | special income limit $2,982 | 1,382 | 1,500 | 2,000 | 500 | 0 | 1,130,000 | – | **yes** |
| single_250_300 | applicant | SPECIAL_INCOME | 1 | 2,700 | special income limit $2,982 | 282 | 1,500 | 2,000 | 500 | 0 | 1,130,000 | – | **yes** |
| single_above_300 | applicant | INSTITUTIONAL_MEDICALLY_NEEDY | 1 | 3,300 | cost of care $9,000 (assumed) | 5,700 | 1,500 | 2,000 | 500 | 0 | 1,130,000 | – | **yes** |
| single_resources_12k | applicant | SPECIAL_INCOME | 1 | 1,600 | special income limit $2,982 | 1,382 | 12,000 | 2,000 | -10,000 | 0 | 1,130,000 | – | no |
| single_home_900k | applicant | SPECIAL_INCOME | 1 | 1,600 | special income limit $2,982 | 1,382 | 1,500 | 2,000 | 500 | 900,000 | 1,130,000 | 230,000 | **yes** |
| single_home_1250k | applicant | SPECIAL_INCOME | 1 | 1,600 | special income limit $2,982 | 1,382 | 1,500 | 2,000 | 500 | 1,250,000 | 1,130,000 | -120,000 | no |
| couple_spouse_63 | applicant | SPECIAL_INCOME | 1 | 1,500 | special income limit $2,982 | 1,482 | 60,000 | 74,529 | 14,529 | 175,000 | 1,130,000 | exempt (spouse at home) | **yes** |
| couple_spouse_58 | applicant | SPECIAL_INCOME | 1 | 1,500 | special income limit $2,982 | 1,482 | 60,000 | 74,529 | 14,529 | 175,000 | 1,130,000 | exempt (spouse at home) | **yes** |
| couple_same_facility | applicant | SPECIAL_INCOME | 1 | 1,400 | special income limit $2,982 | 1,582 | 1,200 | 2,000 | 800 | 0 | 1,130,000 | – | **yes** |
| couple_same_facility | spouse | SPECIAL_INCOME | 1 | 900 | special income limit $2,982 | 2,082 | 1,200 | 2,000 | 800 | 0 | 1,130,000 | – | **yes** |
| single_above_300_low_cost | applicant | INSTITUTIONAL_MEDICALLY_NEEDY | 1 | 3,300 | cost of care $3,000 (assumed) | -300 | 1,500 | 2,000 | 500 | 0 | 1,130,000 | – | no |

### What each household pays in 2026

Annual 2026 dollars, with the employer half passed through to wages. Households with no earner pay nothing.

| Case | State | Scenario | Earners | Surcharge $ | Wage change $ | Federal income tax change $ | Net income change $ | Screen unchanged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| single_modest | TX | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_modest | TX | arc | none | 0 | 0 | 0 | 0 | yes |
| single_modest | DE | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_modest | DE | arc | none | 0 | 0 | 0 | 0 | yes |
| single_modest | WA | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_modest | WA | arc | none | 0 | 0 | 0 | 0 | yes |
| single_250_300 | TX | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_250_300 | TX | arc | none | 0 | 0 | 0 | 0 | yes |
| single_250_300 | DE | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_250_300 | DE | arc | none | 0 | 0 | 0 | 0 | yes |
| single_250_300 | WA | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_250_300 | WA | arc | none | 0 | 0 | 0 | 0 | yes |
| single_above_300 | TX | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_above_300 | TX | arc | none | 0 | 0 | 0 | 0 | yes |
| single_above_300 | DE | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_above_300 | DE | arc | none | 0 | 0 | 0 | 0 | yes |
| single_above_300 | WA | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_above_300 | WA | arc | none | 0 | 0 | 0 | 0 | yes |
| single_resources_12k | TX | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_resources_12k | TX | arc | none | 0 | 0 | 0 | 0 | yes |
| single_resources_12k | DE | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_resources_12k | DE | arc | none | 0 | 0 | 0 | 0 | yes |
| single_resources_12k | WA | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_resources_12k | WA | arc | none | 0 | 0 | 0 | 0 | yes |
| single_home_900k | TX | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_home_900k | TX | arc | none | 0 | 0 | 0 | 0 | yes |
| single_home_900k | DE | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_home_900k | DE | arc | none | 0 | 0 | 0 | 0 | yes |
| single_home_900k | WA | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_home_900k | WA | arc | none | 0 | 0 | 0 | 0 | yes |
| single_home_1250k | TX | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_home_1250k | TX | arc | none | 0 | 0 | 0 | 0 | yes |
| single_home_1250k | DE | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_home_1250k | DE | arc | none | 0 | 0 | 0 | 0 | yes |
| single_home_1250k | WA | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_home_1250k | WA | arc | none | 0 | 0 | 0 | 0 | yes |
| couple_spouse_63 | TX | hr4289 | spouse 63 | 287 | -133 | -13 | -240 | yes |
| couple_spouse_63 | TX | arc | spouse 63 | 0 | 0 | 0 | 0 | yes |
| couple_spouse_63 | DE | hr4289 | spouse 63 | 287 | -133 | -13 | -232 | yes |
| couple_spouse_63 | DE | arc | spouse 63 | 0 | 0 | 0 | 0 | yes |
| couple_spouse_63 | WA | hr4289 | spouse 63 | 287 | -133 | -13 | -238 | yes |
| couple_spouse_63 | WA | arc | spouse 63 | 0 | 0 | 0 | 0 | yes |
| couple_spouse_58 | TX | hr4289 | spouse 58 | 287 | -133 | -13 | -240 | yes |
| couple_spouse_58 | TX | arc | spouse 58 | 810 | -376 | -38 | -677 | yes |
| couple_spouse_58 | DE | hr4289 | spouse 58 | 287 | -133 | -13 | -232 | yes |
| couple_spouse_58 | DE | arc | spouse 58 | 810 | -376 | -38 | -655 | yes |
| couple_spouse_58 | WA | hr4289 | spouse 58 | 287 | -133 | -13 | -238 | yes |
| couple_spouse_58 | WA | arc | spouse 58 | 810 | -376 | -38 | -672 | yes |
| couple_same_facility | TX | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| couple_same_facility | TX | arc | none | 0 | 0 | 0 | 0 | yes |
| couple_same_facility | DE | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| couple_same_facility | DE | arc | none | 0 | 0 | 0 | 0 | yes |
| couple_same_facility | WA | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| couple_same_facility | WA | arc | none | 0 | 0 | 0 | 0 | yes |
| single_above_300_low_cost | WA | hr4289 | none | 0 | 0 | 0 | 0 | yes |
| single_above_300_low_cost | WA | arc | none | 0 | 0 | 0 | 0 | yes |

### Hypothetical WISH benefit and the §235(h) disregard

Hypothetical: no one can be paid before vesting. Section 235(h) disregards the benefit for Medicaid eligibility, so with the disregard the screen reads the same inputs as without a benefit. The other columns show what counting it would do. Benefit taxation is left out.

| Case | State | Applicant | Benefit | $/mo | Passes with disregard | Passes if counted as income | Pathway if counted as income | Passes if a month saved counts as a resource |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| single_modest | TX | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | no |
| single_modest | TX | applicant | full (ARC's $3,600) | 3,600 | yes | no | SPECIAL_INCOME | no |
| single_modest | DE | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | no |
| single_modest | DE | applicant | full (ARC's $3,600) | 3,600 | yes | no | SPECIAL_INCOME | no |
| single_modest | WA | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | no |
| single_modest | WA | applicant | full (ARC's $3,600) | 3,600 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_250_300 | TX | applicant | 6/40 prorated | 540 | yes | no | SPECIAL_INCOME | no |
| single_250_300 | TX | applicant | full (ARC's $3,600) | 3,600 | yes | no | SPECIAL_INCOME | no |
| single_250_300 | DE | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_250_300 | DE | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_250_300 | WA | applicant | 6/40 prorated | 540 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_250_300 | WA | applicant | full (ARC's $3,600) | 3,600 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_above_300 | TX | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_above_300 | TX | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_above_300 | DE | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_above_300 | DE | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_above_300 | WA | applicant | 6/40 prorated | 540 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_above_300 | WA | applicant | full (ARC's $3,600) | 3,600 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_resources_12k | TX | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_resources_12k | TX | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_resources_12k | DE | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_resources_12k | DE | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_resources_12k | WA | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_resources_12k | WA | applicant | full (ARC's $3,600) | 3,600 | no | no | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_home_900k | TX | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_home_900k | TX | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_home_900k | DE | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_home_900k | DE | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_home_900k | WA | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | no |
| single_home_900k | WA | applicant | full (ARC's $3,600) | 3,600 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_home_1250k | TX | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_home_1250k | TX | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_home_1250k | DE | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_home_1250k | DE | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| single_home_1250k | WA | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| single_home_1250k | WA | applicant | full (ARC's $3,600) | 3,600 | no | no | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| couple_spouse_63 | TX | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| couple_spouse_63 | TX | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| couple_spouse_63 | DE | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| couple_spouse_63 | DE | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| couple_spouse_63 | WA | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | yes |
| couple_spouse_63 | WA | applicant | full (ARC's $3,600) | 3,600 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | yes |
| couple_spouse_58 | TX | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| couple_spouse_58 | TX | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| couple_spouse_58 | DE | applicant | 6/40 prorated | 540 | no | no | SPECIAL_INCOME | no |
| couple_spouse_58 | DE | applicant | full (ARC's $3,600) | 3,600 | no | no | SPECIAL_INCOME | no |
| couple_spouse_58 | WA | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | yes |
| couple_spouse_58 | WA | applicant | full (ARC's $3,600) | 3,600 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | yes |
| couple_same_facility | TX | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | yes |
| couple_same_facility | TX | spouse | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | yes |
| couple_same_facility | TX | applicant | full (ARC's $3,600) | 3,600 | yes | no | SPECIAL_INCOME | no |
| couple_same_facility | TX | spouse | full (ARC's $3,600) | 3,600 | yes | no | SPECIAL_INCOME | no |
| couple_same_facility | DE | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | no |
| couple_same_facility | DE | spouse | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | no |
| couple_same_facility | DE | applicant | full (ARC's $3,600) | 3,600 | yes | no | SPECIAL_INCOME | no |
| couple_same_facility | DE | spouse | full (ARC's $3,600) | 3,600 | yes | no | SPECIAL_INCOME | no |
| couple_same_facility | WA | applicant | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | yes |
| couple_same_facility | WA | spouse | 6/40 prorated | 540 | yes | yes | SPECIAL_INCOME | yes |
| couple_same_facility | WA | applicant | full (ARC's $3,600) | 3,600 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| couple_same_facility | WA | spouse | full (ARC's $3,600) | 3,600 | yes | yes | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_above_300_low_cost | WA | applicant | 6/40 prorated | 540 | no | no | INSTITUTIONAL_MEDICALLY_NEEDY | no |
| single_above_300_low_cost | WA | applicant | full (ARC's $3,600) | 3,600 | no | no | INSTITUTIONAL_MEDICALLY_NEEDY | no |
