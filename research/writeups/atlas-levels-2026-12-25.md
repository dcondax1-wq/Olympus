---
title: ATLAS levels (2026-12-25) - leaving out one S/R level + side (24 cells); the first half hour's high shorts helped 2021-25 but cost money in both 2026 halves; nothing changed
family: second
date: 2026-12-25
status: rejected (no change). second_model.json, account B, live_model*.json, sizing untouched.
summary: Does ATLAS get better if its S/R member ignores one level on one side? 24 level + side cells, one pick rule fixed first (drop only what loses in Oct 2021 - Dec 2023 with 20+ trades), whole live ATLAS re-run (LIT no-opposite rule, one position, max 2 a day, costs in, $250 a trade). The rule picked two: overnight-high shorts and first-half-hour-high shorts. Dropping the overnight-high shorts loses in all three check splits (-$1,266 / -$576 / -$765). Dropping the first half hour's high shorts makes +$1,455 in 2024-25 but -$882 in Jan-Jun 2026 and -$317 in Jul-Dec 2026 (in 2026 those shorts won 5 of 12 and made $990). On the funded 25K the January first-payout odds do not move and he gets about $100 less per 6 months in 2026-like markets. 0 of 24 drops beat live in all three check splits.
runs: none (research/foundry/atlas-levels/results.json, account.json)
---

## For the owner

| What | Result |
|---|---|
| Question | Should ATLAS stop trading one of its price levels (like shorts at the first half hour's high)? |
| Answer | **No. Keep ATLAS as it is.** No single level + side makes it better in every period |
| Shorts at the first half hour's high | Lost $1,891 over 5 years (15 of 53 won), but **made $990 in 2026** (5 of 12 won). Leaving them out: +$1,455 in 2024-25, **-$882 in Jan-Jun 2026, -$317 in Jul-Dec 2026** |
| Shorts at the overnight high | Leaving them out loses in every check period (-$1,266, -$576, -$765) |
| Your funded 25K in January | First payout stays 26 / 46-47 in 100 (Jul-Dec-like / Jan-Jun-like market); no gain |

Your steps: none.

## 1. Method (research/foundry/atlas-levels/PREREG.md, commit 97ac76b3e, before any run)
- Cells: 12 levels (yesterday's high / low, overnight, Asia, London, first half hour, last week) x buy / short = 24. Tries counted: 24 single
  drops + 1 "both picked" = 25. A dropped level frees the S/R member's one trade of the day and the account's slot.
- Whole ATLAS with the live rules: EMA + MACD + S/R, no entry against an open LIT trade or an armed LIT setup, closed when LIT enters the
  other way, one position, max 2 a day, each member's one target. $250 a trade, 2021-10-18 -> 2026-12-22, futures bars only.
- Costs A = $1.90 a micro + 1 tick a side. Costs B = heavy fills of `engine/costs.py` (12 ticks in, 10 ticks out on stops).
- Checks of the machine: S/R re-run = the stored live route 383 of 383 trades; LIT 656 of 656; the account loop gives s-size-live's published
  odds exactly. Counts match the preview page (overnight low buys 28 of 59, first half hour low 26 of 67, high shorts 19 of 67 for the member alone).

## 2. Whole ATLAS vs each drop ($250 a trade)

| Costs A | Pick 2021-23 | 2024-25 | 2026 Jan-Jun | 2026 Jul-Dec |
|---|---|---|---|---|
| **Live**: trades/wk, PF, net $, $/mo, max DD | 4.64, 1.07, +5,078, +192, 9,564 | 4.52, 1.08, +4,918, +205, 5,482 | 4.02, 2.83, +18,330, +3,083, 1,062 | 3.04, 2.37, +9,580, +1,666, 1,121 |
| Drop first-half-hour-high shorts (picked by the rule; also FOUND AFTER LOOKING) | 4.47, 1.10, +7,037, +266, 8,746 | 4.34, 1.11, +6,373, +265, 5,542 | 3.79, 2.83, **+17,448**, +2,934, 1,286 | 2.84, 2.42, **+9,263**, +1,611, 1,121 |
| Drop overnight-high shorts (picked) | 4.44, 1.08, +5,731, +217, 8,653 | 4.32, 1.06, **+3,652**, +152, 5,445 | 3.91, 2.80, **+17,754**, +2,986, 1,268 | 2.92, 2.29, **+8,815**, +1,533, 1,121 |
| Drop both | 4.25, 1.13, +8,066, +305, 7,835 | 4.11, 1.09, +5,165, +215, 5,689 | 3.64, 2.87, **+17,101**, +2,876, 1,286 | 2.68, 2.38, **+8,629**, +1,501, 1,121 |

| Costs B (heavy fills), net $ (PF) | 2021-23 | 2024-25 | 2026 Jan-Jun | 2026 Jul-Dec |
|---|---|---|---|---|
| **Live** | -20,376 (0.78) | -17,106 (0.79) | +15,411 (2.26) | +7,901 (1.96) |
| Drop first-half-hour-high shorts | -17,524 (0.81) | -14,976 (0.81) | **+14,603** (2.24) | **+7,667** (1.99) |
| Drop overnight-high shorts | -19,012 (0.79) | **-17,812** (0.77) | **+14,868** (2.23) | **+7,189** (1.89) |
| Drop both | -15,714 (0.82) | -15,508 (0.79) | **+14,307** (2.26) | **+7,096** (1.96) |

Bold = worse than live. 0 of the 24 single drops beat live in all three check splits (20 of them change nothing in at least one: too few trades).

## 3. The cells in the live book (costs A; trades / won / net $)

| Level + side | 2021-23 | 2024-25 | 2026 Jan-Jun | 2026 Jul-Dec | All (heavy fills) |
|---|---|---|---|---|---|
| Overnight high, short | 33 / 10 / -1,295 | 31 / 10 / +192 | 4 / 2 / +348 | 4 / 2 / +633 | -122 (-2,090) |
| First half hour high, short | 21 / 5 / -1,470 | 20 / 5 / -1,413 | 7 / 3 / +675 | 5 / 2 / +317 | -1,891 (-3,687) |
| First half hour low, buy | 21 / 7 / +138 | 22 / 10 / +1,578 | 5 / 4 / +1,200 | 7 / 3 / -37 | +2,879 (+1,552) |
| Overnight low, buy | 26 / 9 / +201 | 17 / 10 / +2,699 | 2 / 1 / +243 | 2 / 1 / +163 | +3,306 (+1,966) |

Every other cell has 0-16 trades in five years: too few to say anything.

## 4. His funded 25K (from +$429, floor -$117, the bot's real size function, $2 more slippage a micro, 2,000 runs)

| Per 100 runs | Live: first payout by Jan 29 / lost | Drop first-half-hour-high shorts | Live: lost in 6 months, $ to him | Drop first-half-hour-high shorts |
|---|---|---|---|---|
| 2026 Jan-Jun like | 47.2 / 7.8 | 46.5 / 8.6 | 11.1, $2,094 | **12.4**, $2,001 |
| 2026 Jul-Dec like | 26.5 / 7.3 | 26.4 / 5.9 | 16.8, $1,568 | 14.4, $1,463 |
| 2024-25 like | 11.0 / 29.6 | 11.0 / 27.5 | 76.6, $166 | 74.5, $166 |
| 2021-25 like | 10.2 / 29.2 | 10.2 / 25.9 | 78.8, $129 | 75.5, $147 |

Overnight-high shorts out: January first payout 46.1 / 23.9 / 10.1 / 9.3 (lower in all four). Both out: 45.9 / 24.2 / 9.8 / 9.3.
The live column is not the s-size-live table (55 / 26 / 9): this one adds the live one-position and LIT rules and the Oct 14-25 trades.

## 5. Noise check
- Dropping random S/R setups of the same count (1,000 times) normally COSTS about $2,085 over the check splits, because S/R makes money as a
  whole. Dropping the first half hour's high shorts gained $256 there; 5 in 100 random drops did as well. Over all years: +$2,215, under 1 in 100.
- But it was the worst-looking of 24 cells. Shuffling the level names 1,000 times, the best single drop of 24 does as well in **8 in 100**
  shuffles. So these shorts may really be weaker, but it is not proven, and in 2026 they paid.
- Overnight-high shorts: 69 in 100 random drops do as well or better in the check splits (= no information).

## 6. Honest limits
- 53 first-half-hour-high shorts in 5 years, 12 in 2026: two trades decide each 2026 half. The pick had 21 trades against a bar of 20.
- Live ATLAS with heavy fills loses in 2021-25 (-$37,482 at $250 a trade): dropping almost anything "helps" those years by trading less.
- MACD also trades off swept levels; its levels were not tested here. NQ only, no ES check (nothing passed to check).
- The LIVE base here ($9,996 in 2021-25) is lower than the older tables' $19,000 because those leave out the LIT no-opposite rule and the
  2-a-day cap.

Files: `research/foundry/atlas-levels/` (PREREG.md, prep.py, run.py, account.py, results.json, account.json).
