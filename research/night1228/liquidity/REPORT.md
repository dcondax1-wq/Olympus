# Liquidity lane: do simple sweeps pay? (night of 12-28, paper only)

**Short answer: no. A sweep on its own is a coin flip, and trading it 5 times a week pays the costs 5 times a week.** Nothing here is ready for real money. One thing is worth writing down on paper every day (pick 1).
All numbers: 1 MNQ, NQ 5-minute bars, Nov 2021 to Dec 23 2026, after $1.90 and bad fills (entry 4 ticks worse, stop 2 ticks worse). **369 versions tried**, plus 9 steps of LIT; 48 of the 369 were run again after a data fix.

> **Corrected 12-28 late (PREREG addendum 6).** The first version of this report had LIT wrong in two ways: its target sat about 25% too far in 2021-22 (percent of a price that is $4,000 too high in the joined file), and 2026 used 1-minute fills while older years used 5-minute ones. Fixed: "LIT with no filters" goes from +$33 to **-$35** a month in 2021-25, and live LIT on equal bars is -$28 / +$151 / -$33. Picks 1 and 2 and the simple sweeps do not change.

| What | Trades a week | Win | PF 2021-25 / Jan-Jun / Jul-Dec 26 | $ a month, same three | Worst drop | Losing months | Verdict |
|---|---|---|---|---|---|---|---|
| **1. Trend-day dip** (add to the noise-area trade) | 0.7 | 51% | 1.98 / 1.18 / 4.35 | +136 / +59 / +329 | -$1,131 | 20 of 62 | **Lead, not proven. Paper log** |
| 2. Night sweep, New York turn (Power of Three) | 2.4 | 42% | 1.06 / 1.01 / 1.28 | +58 / +19 / +422 | -$4,515 | 29 of 62 | Fails |
| 3. LIT with every filter taken off | 5.0 | 14% | 0.96 / 1.11 / 1.00 | -35 / +144 / -3 | -$6,343 | 33 of 62 | Loses |
| Simple sweeps, all levels, 2R (the question) | 4.9 | 38% | 0.94 / 0.84 / 0.99 | -93 / -388 / -12 | -$10,530 | 31 of 62 | Loses |
| *Live LIT, 5-minute bars in every year* | 2.2 | 17% | 0.93 / 1.33 / 0.92 | -28 / +151 / -33 | -$3,806 | 37 of 62 | *No edge seen* |
| *Extra line: live LIT with its real 1-minute entry, 2026 only* | 2.7 | 24% | no data / 2.53 / 1.55 | no data / +734 / +279 | -$1,058 | 3 of 12 | *Good, but cannot be checked on old years* |
| *Noise-area rule, same ruler (not from this lane)* | 5.5 | 32% | 1.27 / 1.16 / 1.41 | +246 / +233 / +557 | -$2,355 | 26 of 62 | *Still the best we have* |

**Builder 50K at 1 MNQ, pass within a year, from zero** (in brackets: the same trades with their average removed, so pure luck):
noise-area rule alone 60% (18%), median 129 days | noise-area + pick 1 **66%** (21%), 94 days | pick 1 alone 23% (9%), too rare | pick 2 33% (about 25%) | pick 3 15-20% (18-21%) | simple sweeps 14-15% (23-25%) | live LIT 3% (4%); with 1-minute entries in 2026 only, 90% (23%).

## What it teaches
1. **The sweep is not the edge.** Same minute, same side, on a random other day: -$4,855 in 2021-25. The real sweeps: -$4,735. The whole loss is the costs ($4.55 a trade x 1,067 trades). Moved 1-20 days later with a random side: -$3,957, no different. Of 99 simple sweep versions, 4 made money in both 2021-25 and 2026, none in all three periods.
2. **LIT's filters did not help on the old years.** Same bars, right target, 2021-25: -$31 a month with no filters, -$28 with all of them, and never better than +$13 on the way.
   Its good 2026 comes only with the 1-minute entry, and it was picked on 2026. We have no 1-minute bars before Dec 28 2025, so nobody can say yet if that part is real.
3. **First read the day, then trade.** Price outside the noise band = trend day. Buying the dip on a trend day made money in 2021-25 in all 162 nearby settings. Fading the trend on the same days lost in all three periods (-$81 / -$427 / -$338 a month).
4. **Letting winners run beat a fixed 2R** by about $50-80 a month in 2021-25 in all three sweep families (each about 1 chance in 6 to 14 of being luck; mixed in 2026). A lean, not proof.
5. **More trades is not more money.** 9 trades a week on 1-minute entries (2026) lost at 2R (-$128 / -$468 a month) and at 1.5R.

**"Are we backtesting wrong?"** For LIT, yes, in two places: the too-far target on old years, and 1-minute 2026 set beside 5-minute 2021-25. Also, rules were chosen on 2026 and then checked on 2026.
The rest holds: random entries lose exactly the costs, the same tester shows the noise-area rule earning, no rule sees the future (156 signal bars rebuilt with the future replaced by nonsense, all identical), and none of the 219 trades checked in 2026 hit stop and target in the same bar.

## The rules
### Pick 1: trend-day dip (a lead for the paper log)
1. At 10:00 and every half hour, look at the noise band: today's open or yesterday's close (the higher one for the top, the lower one for the bottom), plus or minus the average move from the open at that time over the last 14 days.
2. The 5m close is above the top = up day, longs only. Below the bottom = down day, shorts only. Inside = no trade.
3. Up day: price trades 1 tick under the newest untouched 5m swing low made since 09:30 (2 bars on each side).
4. Within 60 minutes a 5m bar closes back above that low **and** above the last 5m swing high before the dip. Buy the next open. Last entry 15:00, at most 2 a day.
5. Stop 1 tick under the low of the dip (typical risk $130). No target. Out at 15:55. Shorts are the mirror.

**For:** all 81 nearby settings make money in 2021-25 and all 81 in Jul-Dec 2026; still +$6,534 / +$292 / +$1,933 at the worst fills and +$6,454 / +$147 / +$2,000 one bar late; random entries on days that were trending the same way did as well only 1 time in 87, the same trade moved 1-20 days later 1 in 333, a random time and side on the same day 1 in 25.
**Against:** 182 trades in 5 years; **2025 alone is $5,124 of the $9,246**; without its 10 best trades 2021-25 is -$141; Jan-Jun 2026 is no better than random (44 of 81 nearby settings green there); ES loses a little (-$142, 46 trades); I noticed it after a run; and against all 376 result lines a best one this good shows up by luck about 1 time in 5 (all years) to 2 in 5 (2021-25). It fails the bar I wrote before starting.
**What it is worth:** 89% of its signals come while the noise-area trade is already on, always the same way. So it means "add 1 micro on the dip": $279 -> $426 a month, worst drop -$2,355 -> -$3,302. Simply doubling the noise-area trade makes more ($559) but drops $4,709 and passes the 50K less often (51%).

### Pick 2: night sweep, New York turn (fails, kept for the chart eye)
Between 02:00 and 05:00 price takes only one side of the 20:00-00:00 range. From 08:30 to 11:00, first 5m close back across the midnight open, away from the sweep: enter next open. Stop 1 tick beyond the 02:00-05:00 extreme. 2R, out 15:55, 1 a day.
Fails: -$4,939 in 2021-25 without its 10 best; random entries match it 1 time in 4; the same entry on days with **no** one-sided sweep made about the same in 2021-25 (+$89 a month); only 23 of 48 nearby settings make money in both periods, and the wider version loses $501 a month in Jul-Dec 2026. For it: it stays green at the worst fills, one bar late, and on ES (+$1,421, 203 trades).

### Pick 3: LIT with no filters (loses)
LIT's own levels, a sweep, a 5m close back through the open of the last run of candles, limit there for 60 minutes, stop 1 tick past the extreme, LIT's target, 1 a day. -$1,799 in 2021-25, -$4,858 at the worst fills, -$9,846 without its 10 best, ES -$405. 11 of 48 nearby settings make money in 2021-25.

## What it would take
- **4-8 trades a week, all periods green** exists only as noise-area rule + pick 1 (6.2 a week, +$388 / +$292 / +$885 a month), and about two thirds of that money is the noise-area rule, not sweeps.
- Next step costs nothing: log pick 1 on paper beside the noise-area log (`research/noise27/forward.py`). Honest limit: at 0.7 a week it needs about 130 new trades, over 3 years, to prove itself alone, and that is if it stays as good as in the past. The log mainly checks fills and habits.
- **To settle LIT:** NQ 1-minute bars for 2021-25 from NinjaTrader (the one-click export is already built: menu 55, `docs/EXPORT_ALL.md`). Then the real 1-minute LIT can be tested on years it was not picked on.
- No LIT change and no real account from this lane.

## Not checked, or weak
- 2026 has been looked at many times in this repo, so it is not a clean test. ES only from Apr 2025; 1-minute bars only from Dec 28 2025; no order-book data.
- Fills are assumed, not measured. Prices are roll-adjusted: right in points, too high in the printed price. Only LIT's target used a percent of price; everything else here is in points.
- The same too-far target is in the repo's own LIT backtests of old years (`engine/lit.py` reads the joined file). I did not touch the engine or rerun those.
- The combined worst drop assumes both trades hit their low together (the harsh way). Pass rates here start a fresh 50K from zero. `noise27` says 73% for the noise-area rule because it starts part-way to the goal; from that same start this tester gives 72%, so the two agree.
- Two early comparisons for the trend-day idea knew the day would trend; they were thrown out (PREREG addendum 5).

## For docs/TESTED_AND_REJECTED.md (not edited here)
- 12-28 Simple sweeps of PD / Asia / London / overnight / equal highs-lows, structure shift, 1.5R / 2R / opposite level, 1-2 a day, 99 versions: headline -$93 / -$388 / -$12 a month; same as random entries; 4 of 99 positive in both periods.
- 12-28 Night sweep + New York turn over the midnight open, 48 versions: +$58 / +$19 / +$422, fails without its 10 best and against random entries.
- 12-28 LIT without filters, 48 versions, raw-price target, 5m fills: -$35 / +$144 / -$3, 11 of 48 positive in 2021-25.

**Rerun everything:** `python -X utf8 research/night1228/liquidity/run_all.py` (under 4 minutes). Rules fixed before each run: `PREREG.md`. Everything in one file: `results.json`. Trades: `trades_*.csv`.
