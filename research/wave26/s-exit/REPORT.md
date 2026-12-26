# s-exit (wave 12-26): new ways out of an ATLAS trade, 56 tests. None beats today's.

Research only, on recorded prices, costs in. Nothing live changed, no card for the owner.
Plan written before each run: PREREG.md (4e876c7a), ADDENDUM_A (9e31226e), B (bd24524c), C (b65035c4).

## In plain words
- **Keep today's exits.** Of 29 tries on the whole ATLAS book (27 rules + 2 that re-pick the best rule every quarter), 0 pass.
- **Taking half off at +1R costs money:** $9,324 in 2021-25, $7,215 in Jan-Jun 2026, $880 in Jul-Oct, at $250 a trade.
  Why: a trade that touched +1R and was left alone went on to make 1.18R on average in 2021-25, 2.25R in Jan-Jun and 1.56R in Jul-Oct.
  That is true even though 61% / 43% / 42% of them came all the way back.
- **Few trades carry everything:** the best 64 of 1,283 trades made $113,750; all the others together lost $63,540. An exit that trims those 64 has nothing to pay it back.
- **Trailing the stop behind recent lows is the worst idea here:** $25,473 (30-min low) and $22,467 (60-min low) worse in 2021-25.
- **Getting out of overnight trades before 09:30** loses $7,198 in 2021-25 and $4,238 in Jan-Jun; it helped only in Jul-Oct (+$1,546).
  ATLAS never holds from one day to the next: it is flat at 15:55 already.
- **Re-picking the exit every quarter** from what worked before never beat leaving it alone: worse in 2021-25 and Jan-Jun, the same or worse in Jul-Oct.

## The nearest miss: V2, a wide trail (3 hourly ranges behind the best price)
Better in all three periods, on ES and with higher costs, but only +$1,524 / +$470 / +$92 (about $30 a month), from 53 changed trades in five years.
Best of 29 tries by luck alone would look this good 81% of the time, the same rule on random other days does as well 27% of the time, and its neighbours
(2.25, 2.5, 2.75 ranges) lose in 2021-25. **Luck, not an edge.**

## All 29 on the book ($250 a trade; net $ and $ a month in 2021-25 / Jan-Jun 2026 / Jul 1-Oct 16 / Oct 17-Dec 22)
B25 pass = Builder 25K eval, first payout = funded 25K from $0; all days / 2026 days, 2,000 random paths. Max DD = worst single period.
"Luck" = family p over the 29. "Moved" = share of random-day runs that gain as much. ES = MES net since 2025-04.
| id | exit | net $ | $ a month | PF | trades/wk | max DD $ | B25 pass (median days) | first payout | better | luck | moved | ES $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TODAY | Today's exits | 19,000 / 21,326 / 4,884 / 5,000 | 377 / 3586 / 1377 / 2272 | 1.13 / 3.06 / 2.18 / 2.4 | 4.75 | 12,810 | 39% / 77% (9 d) | 26% / 79% | 0 of 3 | - | - | -1650 |
| P1 | 1/3 off at +1R | 10,944 / 18,019 / 4,156 / 3,430 | 217 / 3030 / 1171 / 1558 | 1.08 / 2.81 / 2.02 / 2.0 | 4.75 | 11,757 | 38% / 77% (11 d) | 28% / 79% | 0 of 3 | 1.0 | 1.0 | -4282 |
| P2 | 1/2 off at +1R | 9,675 / 14,111 / 4,004 / 3,821 | 192 / 2373 / 1129 / 1736 | 1.08 / 2.48 / 2.01 / 2.25 | 4.75 | 9,214 | 37% / 80% (13 d) | 30% / 80% | 0 of 3 | 1.0 | 1.0 | -5117 |
| P3 | 1/2 off at +1R, rest breakeven, no goal | 17,123 / 14,386 / 6,181 / 1,195 | 339 / 2419 / 1742 / 543 | 1.14 / 2.55 / 2.63 / 1.36 | 4.79 | 9,621 | 36% / 68% (16 d) | 22% / 58% | 1 of 3 | 1.0 | 0.854 | -6310 |
| P4 | 1/2 off at +1R, rest behind the 60-min low | -2,794 / 11,504 / 4,542 / 1,816 | -55 / 1935 / 1280 / 825 | 0.98 / 2.21 / 2.08 / 1.55 | 4.88 | 14,218 | 33% / 78% (17 d) | 29% / 78% | 0 of 3 | 1.0 | 1.0 | -8591 |
| T1 | Stop behind the 30-min low after +1R | -6,474 / 10,995 / 5,533 / 2,435 | -128 / 1849 / 1559 / 1106 | 0.95 / 2.15 / 2.27 / 1.76 | 4.95 | 13,096 | 31% / 76% (15 d) | 24% / 75% | 1 of 3 | 1.0 | 1.0 | -5870 |
| T2 | Stop behind the 60-min low after +1R | -3,467 / 15,097 / 4,758 / 2,413 | -69 / 2539 / 1341 / 1096 | 0.97 / 2.57 / 2.09 / 1.71 | 4.89 | 16,885 | 30% / 74% (13 d) | 23% / 73% | 0 of 3 | 1.0 | 1.0 | -8664 |
| T3 | Stop behind the 2-hour low after +1R | 5,243 / 19,049 / 4,922 / 4,133 | 104 / 3204 / 1387 / 1878 | 1.04 / 2.99 / 2.18 / 2.19 | 4.83 | 8,106 | 36% / 83% (11 d) | 25% / 81% | 1 of 3 | 1.0 | 0.78 | 1012 |
| T4 | Stop behind the 60-min low after +2R | 0 / 15,591 / 6,229 / 2,394 | 0 / 2622 / 1756 / 1088 | 1.0 / 2.57 / 2.5 / 1.71 | 4.84 | 11,035 | 33% / 81% (12 d) | 24% / 80% | 1 of 3 | 1.0 | 0.976 | -9612 |
| V1 | Trail by 2 hourly ranges | 17,846 / 20,711 / 5,102 / 5,022 | 354 / 3483 / 1438 / 2282 | 1.12 / 3.05 / 2.23 / 2.41 | 4.77 | 9,915 | 41% / 80% (10 d) | 27% / 80% | 1 of 3 | 0.998 | 0.561 | -429 |
| V2 | Trail by 3 hourly ranges | 20,524 / 21,796 / 4,976 / 5,000 | 407 / 3666 / 1402 / 2272 | 1.14 / 3.14 / 2.2 / 2.4 | 4.75 | 11,769 | 41% / 79% (9 d) | 28% / 79% | 3 of 3 | 0.809 | 0.268 | -1616 |
| V3 | Out on a shock bar against | 20,681 / 20,944 / 5,616 / 5,698 | 410 / 3522 / 1583 / 2589 | 1.14 / 3.03 / 2.35 / 2.64 | 4.79 | 8,456 | 40% / 78% (9 d) | 27% / 77% | 2 of 3 | 0.946 | 0.415 | -2005 |
| V4 | Trail by 1R when the market gets wild | 4,409 / 18,802 / 4,853 / 5,239 | 87 / 3162 / 1368 / 2380 | 1.03 / 2.89 / 2.17 / 2.46 | 4.88 | 12,183 | 37% / 81% (10 d) | 26% / 80% | 0 of 3 | 1.0 | 0.829 | -2623 |
| D1 | Goal shrinks from the entry | 5,618 / 19,396 / 6,892 / 5,346 | 111 / 3262 / 1942 / 2429 | 1.04 / 2.91 / 2.66 / 2.54 | 4.81 | 8,750 | 38% / 82% (9 d) | 26% / 81% | 1 of 3 | 1.0 | 0.902 | -7248 |
| D2 | Goal shrinks from 11:00 | 17,646 / 20,583 / 4,907 / 4,975 | 350 / 3462 / 1383 / 2260 | 1.12 / 2.99 / 2.18 / 2.39 | 4.75 | 10,331 | 40% / 79% (9 d) | 25% / 77% | 1 of 3 | 1.0 | 0.317 | -2863 |
| D3 | Goal shrinks from 14:00 | 16,553 / 21,375 / 5,022 / 5,000 | 328 / 3595 / 1415 / 2272 | 1.11 / 3.07 / 2.21 / 2.4 | 4.75 | 13,280 | 40% / 76% (9 d) | 26% / 79% | 2 of 3 | 1.0 | 0.878 | -1156 |
| D4 | Half the goal from 12:00 | 16,718 / 20,702 / 6,131 / 5,000 | 331 / 3482 / 1728 / 2272 | 1.11 / 3.0 / 2.48 / 2.4 | 4.75 | 11,231 | 40% / 80% (9 d) | 26% / 79% | 1 of 3 | 0.999 | 0.268 | -2471 |
| D5 | Goal shrinks with the root of time | 12,238 / 18,861 / 6,912 / 5,951 | 243 / 3172 / 1948 / 2704 | 1.08 / 2.83 / 2.66 / 2.71 | 4.79 | 7,931 | 38% / 80% (9 d) | 28% / 79% | 1 of 3 | 1.0 | 0.707 | -3857 |
| O1 | Out on an opposite sweep | 3,219 / 15,412 / 3,481 / 3,322 | 64 / 2592 / 981 / 1509 | 1.02 / 2.62 / 1.86 / 1.91 | 4.89 | 13,347 | 35% / 78% (11 d) | 23% / 77% | 0 of 3 | 1.0 | 0.976 | -9935 |
| O2 | Out on an opposite sweep after +1R | 11,541 / 19,472 / 4,689 / 3,403 | 229 / 3275 / 1321 / 1546 | 1.08 / 2.91 / 2.13 / 1.9 | 4.83 | 9,088 | 37% / 80% (11 d) | 27% / 80% | 0 of 3 | 1.0 | 0.659 | -5363 |
| O3 | Half out on an opposite sweep | 14,960 / 18,966 / 4,159 / 4,782 | 296 / 3190 / 1172 / 2172 | 1.11 / 2.91 / 2.0 / 2.4 | 4.75 | 11,204 | 39% / 82% (10 d) | 27% / 80% | 0 of 3 | 1.0 | 0.902 | -5001 |
| O4 | Breakeven on an opposite sweep | 19,706 / 21,664 / 3,524 / 5,014 | 391 / 3643 / 993 / 2278 | 1.15 / 3.27 / 1.85 / 2.41 | 4.81 | 9,287 | 40% / 79% (10 d) | 25% / 77% | 2 of 3 | 0.994 | 0.634 | -1442 |
| N1 | Overnight trades flat at 09:25 | 11,801 / 17,088 / 6,430 / 5,325 | 234 / 2874 / 1812 / 2419 | 1.08 / 2.68 / 2.53 / 2.44 | 4.86 | 11,333 | 38% / 79% (9 d) | 26% / 76% | 1 of 3 | 1.0 | 0.756 | -7125 |
| N2 | Overnight losers flat at 09:25 | 16,322 / 21,326 / 4,836 / 5,000 | 323 / 3586 / 1363 / 2272 | 1.11 / 3.06 / 2.15 / 2.4 | 4.76 | 12,371 | 37% / 78% (9 d) | 25% / 78% | 0 of 3 | 1.0 | 0.805 | -4425 |
| N3 | Overnight trades under +1R flat at 09:25 | 16,138 / 19,369 / 3,915 / 3,979 | 320 / 3257 / 1103 / 1808 | 1.11 / 2.88 / 1.93 / 2.05 | 4.78 | 10,702 | 38% / 73% (9 d) | 25% / 73% | 0 of 3 | 1.0 | 0.976 | -2919 |
| N4 | All flat at 12:00 | 18,648 / 19,875 / 5,451 / 5,660 | 370 / 3342 / 1536 / 2572 | 1.13 / 2.95 / 2.32 / 2.7 | 4.75 | 8,776 | 39% / 77% (9 d) | 27% / 76% | 1 of 3 | 0.996 | 0.244 | -3027 |
| N5 | All flat at 14:00 | 18,920 / 20,270 / 5,162 / 5,000 | 375 / 3409 / 1455 / 2272 | 1.13 / 2.96 / 2.24 / 2.4 | 4.75 | 10,700 | 40% / 78% (9 d) | 26% / 77% | 1 of 3 | 0.998 | 0.415 | -2608 |
| N6 | Overnight winners to breakeven at 09:25 | 22,514 / 20,052 / 4,884 / 3,981 | 446 / 3372 / 1377 / 1809 | 1.16 / 2.97 / 2.18 / 2.08 | 4.76 | 10,925 | 42% / 75% (10 d) | 27% / 76% | 1 of 3 | 0.954 | 0.293 | -865 |
| WF1 | Re-pick every quarter, all history | 14,398 / 20,052 / 4,884 / 3,981 | 285 / 3372 / 1377 / 1809 | 1.1 / 2.97 / 2.18 / 2.08 | 4.77 | 12,558 | 40% / 75% (10 d) | 26% / 76% | 0 of 3 | 1.0 | - | - |
| WF2 | Re-pick every quarter, last 12 months | 18,855 / 18,464 / 4,222 / 5,000 | 374 / 3105 / 1190 / 2272 | 1.14 / 2.9 / 2.02 / 2.4 | 4.77 | 9,494 | 41% / 79% (10 d) | 27% / 77% | 0 of 3 | 0.999 | - | - |

Exact rules: PREREG.md. The three members alone, 1-minute bars in 2026, wider / tighter stops and 3 extra ticks of cost: `results.json`.
With 3 more ticks on every market fill today's own 2021-25 profit drops from $19,000 to $3,854: better fills are worth far more than the best exit gain found here.

## Passing evals and the first payout
- 10 calmer exits were re-run with 10,000 paths on three separate markets (A1). None is a finding. Only V2 is higher on all three, and that holds in just 64% (2021-25) and 68% (2026) of redrawn histories.
- Half off at +1R lifts the first payout odds in a 2021-25-like market (17% to 22%) but in a Jan-Jun-like one it adds nothing and pays less.
- A calmer exit only until the first payout, from $0 and from ATLAS's last reported state (B): 0 of 4 pass. The control, trading HALF SIZE until the first payout, beat all four on payout odds everywhere.
  **That is not a new proposal:** smaller funded size was tested on 11-24 on the bot's real sizing code (`atlas-funded-150-2026-11-24.md`) and paid less in both 2026 halves.
  This simulator uses a flat $250 and does not have the live bot's size cut near the floor or its best-day guard, so read its payout odds as comparisons between exits, not as forecasts.

## The follow-up: does the London EMA trade go stale after midday? (C, 12 cells) No.
All 12 cells were better over 2026 as a whole and 10 of 12 in all three periods, which looks good. But the main one (half the goal from 12:00) changes 13 trades in five years,
$2,479 of its $3,216 is 2024 alone, luck p is 0.237, and on ES it loses (-$120; only 3 of 12 cells gain there). It did beat random days (p 0.02).
It was also found by looking through 81 member rows. Not real enough to act on.

## How sure is this
- The base replays all 1,439 live-route trades to the cent. A second simulator, written separately, gives the same $ on every trade for TODAY and six rules (`second_look.py`). It covers 7 of the 28 exits, 5m bars only.
- What this cannot see: a small gain. The 90% range of a typical variant is about +/- $138 a month, so an exit worth $50 a month could hide here. A big one could not.
- Every number comes from the same five years earlier ATLAS tests used; there is no untouched NQ history left. MACD uses 1m bars in 2026 only; earlier years cannot show the order of events inside a 5m bar (stop is always taken first).
- The book keeps one position at a time but not the live "max 2 a day" and "never against LIT" rules, for today and every variant alike.

Re-run: `exits.py run`, `payout.py draw | redraw | why`, `stage.py`, `ema_noon.py`, `second_look.py`; test `python -X utf8 -m tests.test_w26_s_exit`.
