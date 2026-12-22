# s-trend results table (auto, run_strend.py)

$ at $250 risk a trade (size follows the stop). Periods 2021-10..2025-12 / 2026H1 / 2026 Jul1-Oct16 / FRESH Oct17-Dec17.

| id | rule | tf | trades/wk | PF | net $ | $/month | max DD $ (21-25) | p side / time | DSR | ES Apr-Dec25 / 2026 | neighbours 21-25 | month max | hold (median days) | 1 micro risk $ | 50K / 25K pass (days) | corr LIT / ATLAS | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1s | Turtle System 1 daily 20/10, 2N, skip-after-winner [session form] | 1d | 0.15 | 0.45 / 0.00 / 0.17 / - | -2,524 / -867 / -399 / 0 | -50 / -147 / -113 / 0 | 2,587 | 1.00 / 0.96 | 0.0 | -502.0 / -401.0 | -2,175 / -388 | None | 14.0 | 1352.0 | 0.0% (None) / 0.0% (None) | -0.005 / 0.024 | **FAIL** |
| C2s | Turtle System 2 daily 55/20, 2N [session form] | 1d | 0.1 | 0.65 / 0.87 / 0.00 / 3.17 | -1,099 / -97 / -440 / 420 | -22 / -16 / -125 / 210 | 1,852 | 0.66 / 0.71 | 0.002 | -612.0 / -595.0 | -1,183 / -662 | None | 26.0 | 1378.0 | 0.0% (None) / 2.6% (334) | -0.007 / 0.021 | **FAIL** |
| C3s | Clenow core: EMA50/100 filter, 50-day close breakout, 3 ATR(100) trailing [session form] | 1d | 0.05 | 1.31 / 0.81 / 0.00 / 0.00 | 344 / -98 / -203 / -66 | 7 / -17 / -58 / -33 | 914 | 0.41 / 0.60 | 0.009 | -385.0 / -912.0 | -79 / 6 | None | 36.5 | 2221.0 | None% (None) / 100.0% (465) | -0.004 / 0.011 | **FAIL** |
| C4s | Supertrend(10,3) daily, stop and reverse [session form] | 1d | 0.14 | 0.94 / inf / 1,739.89 / - | -184 / 641 / 664 / 0 | -4 / 108 / 189 / 0 | 1,117 | 0.18 / 0.29 | 0.034 | -966.0 / -245.0 | -804 / -994 | 0.598 | 36.0 | 2197.0 | None% (None) / 16.0% (227) | -0.011 / 0.019 | **FAIL** |
| C5s | Supertrend(10,3) 4h, stop and reverse [session form] | 4h | 0.95 | 0.96 / 0.58 / 1.04 / 1.48 | -804 / -1,494 / 59 / 294 | -16 / -253 / 17 / 147 | 3,783 | 0.60 / 0.54 | 0.003 | -1735.0 / -2252.0 | 1,276 / -3,576 | None | 6.0 | 945.0 | 0.2% (408) / 12.7% (42) | -0.01 / 0.063 | **FAIL** |
| C6s | Supertrend(10,3) 1h, stop and reverse [session form] | 1h | 3.03 | 1.11 / 0.76 / 0.85 / 1.08 | 8,219 / -2,363 / -866 / 239 | 163 / -400 / -246 / 120 | 5,185 | 0.21 / 0.21 | 0.037 | -2071.0 / -4364.0 | 760 / 9,581 | 0.533 | 1.0 | 458.0 | 29.4% (74) / 31.1% (24) | 0.022 / 0.103 | **FAIL** |
| C7s | Turtle System 1 rules on 4h bars, held multi-day [session form] | 4h | 0.84 | 1.34 / 0.50 / 1.51 / 1.64 | 6,625 / -2,197 / 518 / 361 | 131 / -372 / 147 / 180 | 2,765 | 0.07 / 0.18 | 0.084 | -968.0 / -2525.0 | 9,100 / 7,721 | 0.415 | 3.0 | 515.0 | 49.5% (239) / 33.4% (68) | -0.042 / 0.078 | **FAIL** |
| C8s | Turtle System 1 rules on 1h bars, held multi-day [session form] | 1h | 3.73 | 1.15 / 1.29 / 1.31 / 1.39 | 14,064 / 2,727 / 1,815 / 1,542 | 279 / 461 / 516 / 769 | 7,866 | 0.01 / 0.06 | 0.286 | -7970.0 / -3613.0 | 11,454 / 14,825 | 0.257 | 1.0 | 231.0 | 50.1% (56) / 43.6% (19) | 0.04 / 0.123 | **WATCH** |
| C1 | Turtle System 1 daily 20/10, 2N, skip-after-winner [multi-day reference] | 1d | 0.15 | 0.43 / 0.01 / 0.25 / - | -2,649 / -838 / -339 / 0 | -53 / -142 / -96 / 0 | 2,738 | 1.00 / 0.99 | 0.0 | -371.0 / -365.0 | -2,254 / -459 | None | 14.0 | 1352.0 | 0.0% (None) / 0.0% (None) | 0.005 / 0.023 | **REFERENCE** |
| C2 | Turtle System 2 daily 55/20, 2N [multi-day reference] | 1d | 0.1 | 1.04 / 0.69 / 0.00 / 1.61 | 111 / -233 / -501 / 152 | 2 / -39 / -142 / 76 | 1,738 | 0.59 / 0.57 | 0.005 | -132.0 / -712.0 | -123 / 589 | None | 26.0 | 1378.0 | 0.0% (None) / 23.6% (375) | -0.009 / 0.019 | **REFERENCE** |
| C3 | Clenow core: EMA50/100 filter, 50-day close breakout, 3 ATR(100) trailing [multi-day reference] | 1d | 0.05 | 3.02 / 0.57 / 0.00 / 0.00 | 1,406 / -247 / -221 / -124 | 28 / -42 / -63 / -62 | 798 | 0.25 / 0.08 | 0.036 | -187.0 / -1202.0 | 992 / 935 | 0.698 | 36.5 | 2221.0 | None% (None) / 100.0% (625) | -0.008 / 0.012 | **REFERENCE** |
| C4 | Supertrend(10,3) daily, stop and reverse [multi-day reference] | 1d | 0.14 | 1.17 / 7.43 / inf / - | 563 / 422 / 557 / 0 | 11 / 71 / 159 / 0 | 1,127 | 0.20 / 0.08 | 0.051 | -984.0 / -508.0 | -167 / -260 | 0.561 | 36.0 | 2197.0 | None% (None) / 10.5% (1250) | -0.007 / 0.022 | **REFERENCE** |
| C5 | Supertrend(10,3) 4h, stop and reverse [multi-day reference] | 4h | 0.95 | 0.86 / 0.60 / 0.98 / 0.69 | -3,201 / -1,226 / -24 / -248 | -63 / -207 / -7 / -124 | 5,091 | 0.87 / 0.76 | 0.0 | -1876.0 / -2310.0 | -491 / -5,561 | None | 6.0 | 945.0 | 0.0% (None) / 8.9% (42) | -0.014 / 0.068 | **REFERENCE** |
| C6 | Supertrend(10,3) 1h, stop and reverse [multi-day reference] | 1h | 3.03 | 1.12 / 0.77 / 0.76 / 1.08 | 8,575 / -2,300 / -1,488 / 199 | 170 / -389 / -423 / 99 | 4,971 | 0.27 / 0.28 | 0.033 | -1992.0 / -2128.0 | 2,781 / 8,501 | 0.53 | 1.0 | 458.0 | 32.7% (86) / 29.0% (25) | 0.021 / 0.108 | **REFERENCE** |
| C7 | Turtle System 1 rules on 4h bars, held multi-day [multi-day reference] | 4h | 0.84 | 1.34 / 0.43 / 1.82 / 1.01 | 6,687 / -2,485 / 785 / 7 | 133 / -420 / 223 / 3 | 2,961 | 0.12 / 0.22 | 0.07 | -342.0 / -2404.0 | 8,895 / 7,037 | 0.419 | 3.0 | 515.0 | 45.8% (227) / 31.2% (60) | -0.037 / 0.072 | **REFERENCE** |
| C8 | Turtle System 1 rules on 1h bars, held multi-day [multi-day reference] | 1h | 3.73 | 1.18 / 1.36 / 1.28 / 1.43 | 17,107 / 3,438 / 1,695 / 1,643 | 339 / 581 / 482 / 820 | 8,125 | 0.01 / 0.04 | 0.381 | -8146.0 / -2002.0 | 15,785 / 17,434 | 0.208 | 1.0 | 231.0 | 53.9% (60) / 49.7% (18) | 0.037 / 0.122 | **REFERENCE** |

Why each failed:

- C1s: loses in 2021-10..2025-12, 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo side 1.00 / time 0.96; DSR 0.0; ES Apr-Dec 2025 -502.0; a neighbour loses 2021-25
- C2s: loses in 2021-10..2025-12, 2026H1, 2026Jul1-Oct16; placebo side 0.66 / time 0.71; DSR 0.002; ES Apr-Dec 2025 -612.0; a neighbour loses 2021-25
- C3s: loses in 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo side 0.41 / time 0.60; DSR 0.009; ES Apr-Dec 2025 -385.0; a neighbour loses 2021-25
- C4s: loses in 2021-10..2025-12, FRESH Oct17-Dec17; placebo side 0.18 / time 0.29; DSR 0.034; ES Apr-Dec 2025 -966.0; a neighbour loses 2021-25; one month = 60% of profit
- C5s: loses in 2021-10..2025-12, 2026H1; placebo side 0.60 / time 0.54; DSR 0.003; ES Apr-Dec 2025 -1735.0; a neighbour loses 2021-25
- C6s: loses in 2026H1, 2026Jul1-Oct16; placebo side 0.21 / time 0.21; DSR 0.037; ES Apr-Dec 2025 -2071.0; one month = 53% of profit
- C7s: loses in 2026H1; placebo side 0.07 / time 0.18; DSR 0.084; ES Apr-Dec 2025 -968.0; one month = 42% of profit
- C8s: placebo side 0.01 / time 0.06; DSR 0.286; ES Apr-Dec 2025 -7970.0
- C1: multi-day form does not fit MFFU (FAIL): loses in 2021-10..2025-12, 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo side 1.00 / time 0.99; DSR 0.0; ES Apr-Dec 2025 -371.0; a neighbour loses 2021-25
- C2: multi-day form does not fit MFFU (FAIL): loses in 2026H1, 2026Jul1-Oct16; placebo side 0.59 / time 0.57; DSR 0.005; ES Apr-Dec 2025 -132.0; a neighbour loses 2021-25
- C3: multi-day form does not fit MFFU (FAIL): loses in 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo side 0.25 / time 0.08; DSR 0.036; ES Apr-Dec 2025 -187.0; one month = 70% of profit
- C4: multi-day form does not fit MFFU (FAIL): loses in FRESH Oct17-Dec17; placebo side 0.20 / time 0.08; DSR 0.051; ES Apr-Dec 2025 -984.0; a neighbour loses 2021-25; one month = 56% of profit
- C5: multi-day form does not fit MFFU (FAIL): loses in 2021-10..2025-12, 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo side 0.87 / time 0.76; DSR 0.0; ES Apr-Dec 2025 -1876.0; a neighbour loses 2021-25
- C6: multi-day form does not fit MFFU (FAIL): loses in 2026H1, 2026Jul1-Oct16; placebo side 0.27 / time 0.28; DSR 0.033; ES Apr-Dec 2025 -1992.0; one month = 53% of profit
- C7: multi-day form does not fit MFFU (FAIL): loses in 2026H1; placebo side 0.12 / time 0.22; DSR 0.07; ES Apr-Dec 2025 -342.0; one month = 42% of profit
- C8: multi-day form does not fit MFFU (WATCH): DSR 0.381; ES Apr-Dec 2025 -8146.0
