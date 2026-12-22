# s-trend results table (auto, run_strend.py)

$ at $250 risk a trade (size follows the stop). Periods 2021-10..2025-12 / 2026H1 / 2026 Jul1-Oct16 / FRESH Oct17-Dec17.

| id | rule | tf | trades/wk | PF | net $ | $/month | max DD $ (21-25) | p side / time | DSR | ES Apr-Dec25 / 2026 | neighbours 21-25 | month max | hold (median days) | 1 micro risk $ | 50K / 25K pass (days) | corr LIT / ATLAS | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | Turtle System 1 daily 20/10, 2N, skip-after-winner | 1d | 0.15 | 0.43 / 0.01 / 0.25 / - | -2,649 / -838 / -339 / 0 | -53 / -142 / -96 / 0 | 2,738 | 1.00 / 0.99 | 0.0 | -371.0 / -365.0 | -2,254 / -459 | None | 14.0 | 1352.0 | 0.0% (None) / 0.0% (None) | 0.005 / 0.023 | **FAIL** |
| C2 | Turtle System 2 daily 55/20, 2N | 1d | 0.1 | 1.04 / 0.69 / 0.00 / 1.61 | 111 / -233 / -501 / 152 | 2 / -39 / -142 / 76 | 1,738 | 0.59 / 0.57 | 0.011 | -132.0 / -712.0 | -123 / 589 | None | 26.0 | 1378.0 | 0.0% (None) / 23.6% (375) | -0.009 / 0.019 | **FAIL** |
| C3 | Clenow core: EMA50/100 filter, 50-day close breakout, 3 ATR(100) trailing | 1d | 0.05 | 3.02 / 0.57 / 0.00 / 0.00 | 1,406 / -247 / -221 / -124 | 28 / -42 / -63 / -62 | 798 | 0.25 / 0.08 | 0.063 | -187.0 / -1202.0 | 992 / 935 | 0.698 | 36.5 | 2221.0 | None% (None) / 100.0% (625) | -0.008 / 0.012 | **FAIL** |
| C4 | Supertrend(10,3) daily, stop and reverse | 1d | 0.14 | 1.17 / 7.43 / inf / - | 563 / 422 / 557 / 0 | 11 / 71 / 159 / 0 | 1,127 | 0.20 / 0.08 | 0.085 | -984.0 / -508.0 | -167 / -260 | 0.561 | 36.0 | 2197.0 | None% (None) / 10.5% (1250) | -0.007 / 0.022 | **FAIL** |
| C5 | Supertrend(10,3) 4h, stop and reverse | 4h | 0.95 | 0.86 / 0.60 / 0.98 / 0.69 | -3,201 / -1,226 / -24 / -248 | -63 / -207 / -7 / -124 | 5,091 | 0.87 / 0.76 | 0.001 | -1876.0 / -2310.0 | -491 / -5,561 | None | 6.0 | 945.0 | 0.0% (None) / 8.9% (42) | -0.014 / 0.068 | **FAIL** |
| C6 | Supertrend(10,3) 1h, stop and reverse | 1h | 3.03 | 1.12 / 0.77 / 0.76 / 1.08 | 8,575 / -2,300 / -1,488 / 199 | 170 / -389 / -423 / 99 | 4,971 | 0.27 / 0.28 | 0.059 | -1992.0 / -2128.0 | 2,781 / 8,501 | 0.53 | 1.0 | 458.0 | 32.7% (86) / 29.0% (25) | 0.021 / 0.108 | **FAIL** |
| C7 | Turtle System 1 rules on 4h bars, held multi-day | 4h | 0.84 | 1.34 / 0.43 / 1.82 / 1.01 | 6,687 / -2,485 / 785 / 7 | 133 / -420 / 223 / 3 | 2,961 | 0.12 / 0.22 | 0.114 | -342.0 / -2404.0 | 8,895 / 7,037 | 0.419 | 3.0 | 515.0 | 45.8% (227) / 31.2% (60) | -0.037 / 0.072 | **FAIL** |
| C8 | Turtle System 1 rules on 1h bars, held multi-day | 1h | 3.73 | 1.18 / 1.36 / 1.28 / 1.43 | 17,107 / 3,438 / 1,695 / 1,643 | 339 / 581 / 482 / 820 | 8,125 | 0.01 / 0.04 | 0.49 | -8146.0 / -2002.0 | 15,785 / 17,434 | 0.208 | 1.0 | 231.0 | 53.9% (60) / 49.7% (18) | 0.037 / 0.122 | **WATCH** |

Why each failed:

- C1: loses in 2021-10..2025-12, 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo side 1.00 / time 0.99; DSR 0.0; ES Apr-Dec 2025 -371.0; a neighbour loses 2021-25
- C2: loses in 2026H1, 2026Jul1-Oct16; placebo side 0.59 / time 0.57; DSR 0.011; ES Apr-Dec 2025 -132.0; a neighbour loses 2021-25
- C3: loses in 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo side 0.25 / time 0.08; DSR 0.063; ES Apr-Dec 2025 -187.0; one month = 70% of profit
- C4: loses in FRESH Oct17-Dec17; placebo side 0.20 / time 0.08; DSR 0.085; ES Apr-Dec 2025 -984.0; a neighbour loses 2021-25; one month = 56% of profit
- C5: loses in 2021-10..2025-12, 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo side 0.87 / time 0.76; DSR 0.001; ES Apr-Dec 2025 -1876.0; a neighbour loses 2021-25
- C6: loses in 2026H1, 2026Jul1-Oct16; placebo side 0.27 / time 0.28; DSR 0.059; ES Apr-Dec 2025 -1992.0; one month = 53% of profit
- C7: loses in 2026H1; placebo side 0.12 / time 0.22; DSR 0.114; ES Apr-Dec 2025 -342.0; one month = 42% of profit
- C8: DSR 0.49; ES Apr-Dec 2025 -8146.0
