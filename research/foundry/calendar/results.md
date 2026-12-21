| id | rule | PF P1 / P2 / P3 / fresh | net $ P1 / P2 / P3 / fresh (1 MNQ) | tr/wk | $/mo ALL | maxDD ALL | p side / time | DSR | ES 2025 net (PF) | neighbours 2021-25 net | top month | 50K pass / days (H1) | 25K pass / days (H1) | corr LIT / ATLAS | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | Macro announcement-day premium | 1.33 / 0.93 / 1.13 / 0.32 | +9,428 / -466 / +423 / -3,365 | 0.8 / 0.8 / 0.8 / 0.9 | +97 | 4,595 | 0.3383 / 0.1791 | 0.1245 | +1,329 (1.79) | +6,595 / +9,557 | 0.297 | None% / None | 0.0% / None | -0.046 / -0.003 | FAIL |
| C2 | VIX term-structure backwardation long | 1.01 / 1.32 / None / 1.06 | +243 / +860 / +0 / +401 | 0.2 / 0.4 / 0.0 / 1.2 | +24 | 5,575 | 0.3184 / 0.199 | 0.0409 | +58 (1.15) | -1,491 / +408 | 1.085 | None% / None | None% / None | -0.008 / -0.023 | FAIL |
| C3 | Variance risk premium long | 1.02 / 1.55 / 0.91 / 0.95 | +840 / +7,923 / -594 / -414 | 1.5 / 2.6 / 1.4 / 2.4 | +125 | 5,796 | 0.2388 / 0.1692 | 0.1128 | -1,671 (0.57) | +3,069 / +663 | 0.357 | None% / None | 68.0% / 69 | 0.014 / -0.042 | FAIL |
| C4 | Night after a down day | 1.08 / 1.65 / 1.02 / 1.5 | +3,757 / +5,823 / +146 / +2,948 | 2.3 / 2.3 / 3.0 / 2.5 | +204 | 5,737 | 0.1642 / 0.0647 | 0.3318 | +1,934 (1.57) | +554 / +3,045 | 0.228 | 100.0% / 95 | 50.8% / 32 | -0.0 / -0.025 | FAIL |
| C5 | Halloween indicator (Nov-Apr long) | 0.95 / 1.2 / None / 0.76 | -5,294 / +3,792 / +0 / -4,466 | 2.5 / 3.2 / 0.0 / 3.8 | -96 | 12,320 | 0.6418 / 0.3881 | 0.0103 | -1,872 (0.63) | -4,986 / -8,459 | None | 0.0% / None | 16.4% / 15 | 0.009 / 0.023 | FAIL |

Why:
- C1: net<=0 or PF<1.15 in 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.3383 / time 0.1791; DSR 0.1245; trades/wk 0.8/0.8/0.8/0.9 (filter / add-on, not standalone)
- C2: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.3184 / time 0.199; DSR 0.0409; neighbour {'thr': 0.95} 2021-25 net -1491; top month share 1.085; trades/wk 0.2/0.4/0.0/1.2 (filter / add-on, not standalone)
- C3: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.2388 / time 0.1692; DSR 0.1128; ES 2025 Apr-Dec net -1671.0; trades/wk 1.5/2.6/1.4/2.4 (filter / add-on, not standalone)
- C4: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16; placebo p side 0.1642 / time 0.0647; DSR 0.3318
- C5: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.6418 / time 0.3881; DSR 0.0103; ES 2025 Apr-Dec net -1872.0; neighbour {'stop': 0.75} 2021-25 net -4986; neighbour {'stop': 1.25} 2021-25 net -8459; top month share None; trades/wk 2.5/3.2/0.0/3.8 (filter / add-on, not standalone)
