# Opening-range breakouts on NQ (lane orb, night of 2026-12-28)

**In one line:** two textbook opening trades made money in 2021-25 and in both halves of 2026 at our real fill costs, about 5 trades a week. Neither is ready for an account:
the worst drop is about three times what a Builder 50K may lose, and luck across all the versions tried could look this good. **They win on the same days as the noise-area rule, so they are not a second income next to it.**

All numbers: 1 MNQ, $1.90 a round trip, entries 4 ticks worse, stops 2 ticks worse, Oct 2021 - Dec 22 2026. Simulated, not account results.

## The best two, next to the rule we already have
| | Crabel opening breakout | 30-minute range, wait for the close | Noise area (known, `noise27`) |
|---|---|---|---|
| Trades a week / won | 4.8 / 44% | 4.9 / 50% | 5.5 / 32% |
| $ a month 2021-25 / 2026 | **+333 / +388** | **+270 / +321** | +251 / +410 |
| 2022, 2023, 2024, 2025 | +5,094, +816, +3,683, +7,767 | +6,269, +1,297, +3,327, +2,699 | +5,268, +2,445, +3,167, +1,316 |
| 2026 Jan-Jun / Jul-Dec | +2,512 / +1,996 | +2,278 / +1,447 | +1,418 / +3,340 |
| PF 2021-25 | 1.16 | 1.14 | 1.27 |
| **Worst drop** | **-$5,876** | **-$6,485** | -$2,355 |
| Losing months | 27 of 63 | 27 of 63 | 26 of 63 |
| At the worst fills (8 / 4), 2021-25 / 2026 | +14,162 / +3,918 | +11,052 / +3,201 | (all) +13,195 |
| One bar late, 2021-25 / 2026 | +16,424 / +4,600 | +12,387 / +4,477 | keeps about 40% |
| Without its 10 best trades | +4,600 | +1,948 | |
| Random trades do as well: moved to later days / same days | 4 / **6** in 100 | 3 / 4 in 100 | same days: 2 in 1,000 |
| **Luck of the pick** (21 planned / all 72 looked at) | **31% / 47%** | **44% / 63%** | |
| Fresh Builder 50K, 1 MNQ: pass (same trades, no edge) | 40 (22) in 100, 51 days | 38 (22), 58 days | **60 (19), 128 days** |
| ES, 1 MES, Apr-Dec 2025 / 2026 | -1,313 / -130 | -979 / +2,581 | loses |

**What they failed.** Both: the luck of the pick had to be under 10%. Crabel also just misses the first random-entry check (5.8 in 100, the line was 5); it passes the fairer one the lead asked for later (3.6). An earlier version of this page said it passed both; 1,000 random worlds were too few to tell.
Random trades with a stop, held to the close, earn $1 to $6 before costs here. My engine gives about $0 on scrambled days, so that is NQ trending a little inside the day. The fills eat all of it.

**Rules, exactly.** One trade a day, full sessions only, out at 15:55.
- **Crabel** (1990 book): stretch = average over the last 10 sessions of the smaller of (high - open) and (open - low). At 09:30 place a buy stop at the open + stretch and a sell stop at the open - stretch. First one filled is the trade, until 11:30. The other level is the stop.
  Typical risk on 1 MNQ: about $200 in 2021-25, $320 in 2026; biggest loss $662.
- **30-minute range:** high and low of 09:30-10:00. First 5-minute close outside it by 15:00, in at the next open. Stop 1 tick beyond the other side. Typical risk $230, in 2026 $410; biggest loss $895.

## Does it add different days? No
| Next to noise27 | Crabel | 30-minute range | First-hour gap break* |
|---|---|---|---|
| Of its days, noise trades too / same side | 60% / 80% | 58% / 86% | 70% / 96% |
| Correlation of daily $ | 0.46 | 0.56 | 0.42 |
| What it made on days noise traded | +62,300 | +52,794 | |
| What it made on days noise stayed out | **-41,186** | **-35,634** | -6,336 |
| $ a month left once noise is accounted for | +105 (t 0.7) | +7 (t 0.1) | +156 (t 2.4) |
| Both rules, 1 MNQ each: $ a month / worst drop | +625 / -5,860 | +562 / -6,298 | **+524 / -2,577** |
| Both rules on a fresh 50K: pass (no edge) | 42 (20) | 39 (21) | **66 (23)** |

Noise alone: 1 MNQ 281 a month, drop 2,355, pass 60 (19). 2 MNQ 562, drop 4,709, pass 50 (23).
Both kinds of rule are paid by trend days. The noise rule waits until the day has shown itself; the opening trade pays for every quiet day first. (Which days noise will trade is only known later in the day, so that split explains the money; it is not a filter.)

*Not my test: saved trades of `foundry/s-ibext` (about 1.7 a week), only re-priced and put side by side. It was the best of about 300 tries on these same years, so its numbers flatter it. If its edge is only luck, adding it cuts the pass rate from 60 to 44. In 2026 alone it did not help the pass rate (57 against 58). It is already on its own paper sheet.

## No picking at all
The plain average of all 12 textbook ranges (10 to 60 minutes, both entries): **+338 a month in 2021-25, every year positive**, t 2.1, random trades do as well 1 in 100. In 2026: -95 a month. After noise27: +11 a month, t 0.1. On ES it loses (-1,377).
So the family did hold something real in 2021-25, and the noise rule already collects it.
- Crabel's neighbours: 15 of 15 made money in 2021-25, 6 of 15 in all three spans.
- Ranges: 12 of 12 in 2021-25, 5 of 12 in all three. All five are 30, 45 or 60 minutes. **The short ranges broke in 2026: 15 minutes with an order at the edge lost $8,528.**

## The famous paper does not carry over to NQ
Zarattini, Barbon, Aziz 2024 ([paper](https://ssrn.com/abstract=4729284)): order at the edge of the first candle, stop 10% of the daily range, out at the close. Never run here before. They used the 20 busiest US stocks a day (Sharpe 2.81; only 0.48 on all stocks) and never tested futures.
| 1 MNQ, 5-minute bars | 2021-25: unclear bars were stops / were not | 2021-25 best estimate | 2026: were stops / were not | extra: 2026 on 1-minute bars |
|---|---|---|---|---|
| 5-minute range | -11,883 / +9,321 | **about -900** | -1,730 / +4,920 | +4,689 |
| 15 | -7,977 / +16,502 | about +6,600 | -3,785 / +67 | -651 |
| 30 | -11,743 / +8,663 | about -700 | -8,339 / -3,362 | -4,748 |
| 60 | -12,000 / +3,346 | about -2,300 | -1,655 / +1,343 | +99 |

- Its "busy open" filter did not rescue it: with it 2021-25 reads -5,082 / +5,596 (5 minutes) and 2026 reads -2,423 / +330.
- The 2023 paper's version (market order at 09:35, stop 5% of the range): +19 a month in 2021-25, +354 in 2026, wins 1 in 10. 2026 only. With a 10% stop: +72 / +95.
- Tsai 2019 (5-minute break, no stop): -78 / -38 a month.
- Crabel only after a narrow day (NR4 / NR7 / inside day): fewer trades and worse, +53, +33 and -27 a month in 2021-25, all three negative in 2026.
- Outside check: a 2026 replication of the 2023 paper on NQ found +0.13 R a trade before costs and about zero after ([MQL5 blog](https://www.mql5.com/en/blogs/post/776235)).

## Biggest lesson
**With a tight stop, 5-minute bars cannot tell a winner from a loser.** In about a third of the paper's trades the entry and the stop sit in the same bar, and the same rule reads -$11,883 or +$9,321 depending on a guess. In 2026 the 1-minute bars showed 37 to 48% of those really were stops. Any lane here that shows a tight-stop entry on 2021-25 bars should show both readings.

## What it would take
1. **Older NQ bars.** At this pace the Crabel trade needs about 14 years of days to be sure (t of 3); we have 5. NQ history from before Oct 2021 would test Crabel, the noise rule and the first-hour gap break on days nobody here has seen. That is worth more than another night of rules.
2. **Smaller risk.** At 1 MNQ, the smallest size there is, the drop is already about three times the 50K's $2,000. No sizing fixes that.
3. **My advice:** no account and no new paper sheet for the opening trades. Keep noise27 as the main paper trade; do not add an opening trade beside it (pass 60 -> 42 or 39).

## Count and checks
**72 versions looked at:** 21 planned, 24 more stop x range cells, 4 "one bar late", 14 Crabel neighbours, 8 more ranges, 1 family average. Plan committed before the first run. Addenda 1 to 3 were written before their own runs but committed together afterwards, so only the 21 planned versions and addendum 4 have a commit time as proof.
- Market entries match the older engine on all 1,272 trades. The order entries and the 30-minute close rule match slow bar-by-bar recounts. noise27's +$17,264 and its eval odds (73 / 34; mine 71 / 34) come back.
- Crabel against the 12-23 lane's separate code: $23,249 against $23,549 at light fills. I suspected that code of hiding losing days; it did, but only 2 days and $307 in 2021-25. On 1-minute bars Crabel's 2026 is identical.
- The lead's data traps do not touch this lane: every rule works in points, not percent of price; the 1-minute file is read directly; no 15m / 1h / 1d file is used; the stop is checked inside the entry bar.
- **Not checked:** 1-minute bars before Dec 29 2025 do not exist here. ES starts Apr 2025. The Tsai rule comes from a summary, because the paper itself would not load. The eval model leaves out the $1,000 daily pause and assumes days like the past ones.
- The two-rule eval assumes both trades hit their worst point at the same moment, which is slightly harsh on every pair.

Rerun: `python research/night1228/orb/run_all.py` (about a minute). Numbers: `results.json`. Trades: `trades_CR.csv`, `trades_T30c.csv`, `trades_Z5.csv`.

## Lines for docs/TESTED_AND_REJECTED.md (for the lead to paste)
- 2026-12-28 night1228 orb, published opening-range breakouts at real fills (`research/night1228/orb/`, PREREG e2996441, 72 versions, 1 MNQ, 4 / 2 ticks + $1.90; net 2021-25 / 26H1 / 26H2): Crabel stretch (10 sessions, until 11:30, stop the opposite level, out 15:55) +16,606 / +2,512 / +1,996, PF 1.16, random trades on later days 0.036 / same days 0.058, luck of the pick 0.31, drop 5,876, 50K pass 40 (22); 30-minute range with a 5-minute close outside +13,435 / +2,278 / +1,447, PF 1.14, luck 0.44, drop 6,485, pass 38 (22). NOT ADOPTED: fail the luck test, same days as noise27 (left after it: +105 and +7 a month).
- Same lane: Zarattini-Barbon-Aziz 2024 ATR-stop ORB 5 / 15 / 30 / 60 minutes, with and without relative volume: 2021-25 undecidable on 5-minute bars (5 minutes: -11,883 to +9,321, estimate -900), 1-minute 2026 +4,689 / -651 / -4,748 / +99. NO. 2023 version (5% ATR stop) +931 / +1,082 / +3,028, luck 0.82. NO. Crabel after NR4 / NR7 / ID-NR4, Tsai 5-minute break without a stop: NO.
