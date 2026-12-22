| id | rule | PF P1 / P2 / P3 / fresh | net $ at $250 risk P1 / P2 / P3 / fresh | $/mo P1 / P2 / P3 / fresh | tr/wk | maxDD ALL | p side / time | DSR | ES 2025 net | neighbours 2021-25 net | top month | 50K pass / days (H1) | 25K pass / days (H1) | corr LIT / ATLAS | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K1 | Monthly effect: long trading days -1..+9 | 1.1 / 1.52 / 1.16 / 0.81 | +5,078 / +1,890 / +267 / -453 | +100 / +320 / +76 / -226 | 2.3 / 2.3 / 2.5 / 2.3 | 5,499 | 0.1891 / 0.1144 | 0.2896 | +985 | +5,087 / +5,452 | 0.188 | 100.0% / 119 | 49.2% / 33 | -0.006 / 0.035 | FAIL |
| K2 | Dash for cash: short the month-end liquidity sale day (T-3 under T+2, T-2 under T+1) | 1.4 / 2.91 / 4.77 / 0.0 | +1,349 / +343 / +328 / -127 | +26 / +58 / +93 / -63 | 0.2 / 0.2 / 0.2 / 0.2 | 559 | 0.1194 / 0.0398 | 0.3726 | -194 | -1,221 / -408 | 0.285 | None% / None | None% / None | 0.04 / -0.047 | FAIL |
| K3 | Lunar cycle: long the new-moon window (+-7 calendar days) | 1.05 / 1.4 / 0.7 / 0.58 | +2,804 / +1,201 / -959 / -975 | +55 / +203 / -273 / -487 | 2.5 / 2.4 / 2.8 / 2.5 | 2,595 | 0.4428 / 0.5473 | 0.0584 | -439 | +649 / +2,503 | 0.684 | 0.0% / None | 53.9% / 73 | -0.003 / -0.017 | FAIL |

Why:
- K1: net<=0 or PF<1.15 in 2021-10..2025-12, FRESH Oct17-Dec17; placebo p side 0.1891 / time 0.1144; DSR 0.2896
- K2: net<=0 or PF<1.15 in FRESH Oct17-Dec17; placebo p side 0.1194 / time 0.0398; DSR 0.3726; ES 2025 Apr-Dec net -194; neighbour 2021-25 net -1221 / -408
- K3: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.4428 / time 0.5473; DSR 0.0584; ES 2025 Apr-Dec net -439; top month share 0.684
