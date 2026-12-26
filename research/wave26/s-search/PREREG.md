# s-search: machine search done honestly (pre-registered Sat 2026-12-26, before any rule was scored)

**Question:** if a machine tries every simple rule it can write on NQ 5-minute bars, does the best one beat luck, and does it keep working on months it never saw?

**Why this is not idea mill v2 / v3 again** (38,880 + 56,160 ideas, 0 passed, `docs/TESTED_AND_REJECTED.md`): those judged each idea alone with a correction that
treats ideas as separate (BH / Simes) and noted low power. This one (a) tests the whole search jointly, so rules that are near copies do not count twice (White's
reality check, Hansen's SPA, Romano-Wolf), (b) uses AND-combinations of two states, not one trigger with a filter, (c) re-runs the ENTIRE search on shuffled days, and
(d) opens untouched months for a fixed top 20 whatever the search says, on NQ and on ES.

## Data and splits
`data/NQ_5m.csv`, `data/ES_5m.csv` (futures only), `VIX_1d`, `GEX_1d` (day before only). A day runs 18:00-17:00 ET.
- **SEARCH:** 2021-11-15 to 2025-03-31. Rules are ranked here and nowhere else.
- **Gap (thrown away):** 2025-04-01 to 2025-04-13.
- **UNTOUCHED:** 2025-04-14 to 2026-12-23, read as three pieces: 2025 Apr-Dec, 2026 Jan-Jun, 2026 Jul-Dec 23. ES starts 2025-04-14, so all of ES is outside the search.
  "Untouched" means untouched by this search. Other lanes have looked at these months before, and ES moves with NQ, so ES is a second check, not an independent one.

## A rule
IF (condition) at the close of a 5m bar inside a window THEN enter at the next bar's open. First signal of the day only, one trade a day, flat by 15:55 ET.
- **31 signed states** (+1 bull, -1 bear, 0 none; mirror images of each other): close vs EMA20; vs EMA200; EMA20 vs EMA50; close vs day VWAP (18:00 anchor); vs 18:00 open;
  vs 09:30 open; vs prior 16:00 close; beyond prior day high / low; beyond overnight high / low (09:30 on); beyond 09:30-10:00 range (10:00 on); 20-bar breakout; 78-bar breakout;
  body > 1 ATR; three closes in a row; RSI14 > 70 / < 30; last 12 bars moved > 2 ATR; beyond 2-sd Bollinger(20); beyond 2 sd from day VWAP; close in the top / bottom 20% of the bar;
  more than half a daily ATR from the 18:00 open; sweep of prior day high / low and back inside (low swept = +1); same for the 20-bar extreme; same for the overnight extreme;
  engulfing bar; 3-bar gap; volume > 3x median with bar direction; prior day direction; 09:30-style gap (now 18:00 open vs prior close, > 0.1 daily ATR);
  prior close vs its 20-day average; prior day close in the top / bottom 20% of its range; prior 5-day return sign.
- **12 on / off regimes:** VIX above / below its 60-day median; GEX above / below its 60-day median; 5m ATR above / below its 20-day norm for that time; day volume so far above / below norm;
  prior day range above / below its 20-day median; Monday-Tuesday / Thursday-Friday.
- **Conditions:** one state (31); two states agree (465); two states disagree (465); state + regime (372) = **1,333**.
- **x 2** follow / fade **x 3** both sides / long only / short only **x 6 windows** (entry 18:00-02:00, 02:00-08:00, 09:30-11:30, 11:30-13:30, 13:30-15:30, 09:30-15:30)
  **x 6 stop + exit pairs:** stop 1 tick past the last 12 bars' extreme with 1R / 2R / hold to 15:55; stop 2 ATR with 2R / 12 bars / hold to 15:55. Stop never under 4 points.
- Total **287,928 rules**. All are counted, including those with too few trades.

## Money
Equal risk: $250 a trade, size follows the stop (fractional for the search, whole micros for the top 20). Costs $1.90 a micro + 1 tick on each fill (in and out) = 1.45 NQ points.
Stop first when one bar touches both. Gap through the stop fills at the open. A rule needs 100+ trades in SEARCH to be ranked.

## Tests, in order
1. **Joint luck test on SEARCH** (daily $ series, stationary bootstrap, mean block 5 days, 2,000 draws; blocks 10 and 20 as sensitivity): White's reality check (mean $),
   Hansen's SPA-consistent (studentized), Romano-Wolf step-down count at 5%. Primary = SPA at block 5, bar p < 0.05.
2. **Shuffled market:** the whole search re-run 200 times with each day's signals paid with another day's outcomes at the same clock time (days swapped inside the same quarter).
   p = share of shuffled searches whose best t beats the real best t. This is the random-entry placebo for a search, and it also removes plain drift.
3. **Purged splits:** 16 blocks, 5 days dropped at each block start; all 12,870 half / half splits; probability of backtest overfitting (share where the in-sample best is below the
   median out of sample). Walk-forward: pick the best on all past data, trade it the next half year.
4. **Top 20 on UNTOUCHED** by t on SEARCH, skipping any rule with daily correlation > 0.7 to one already taken. Also shown: the plain top 20.
   Pass = net > 0 and PF >= 1.15 in all three pieces AND net > 0 on ES AND shuffled-day placebo p < 0.05 / 20 on UNTOUCHED. Also the equal-risk book of the 20.
   Base rate next to it: how often random ranked rules clear the same bars.
5. **Does the past predict?** Rank correlation between SEARCH t and UNTOUCHED t across all ranked rules, and by decile.
6. **Power:** plant an edge of known size and find the smallest $ a month the joint test would see. Without it "nothing found" means little.

## What counts as an answer
Survivor = tests 1 and 2 under 0.05 AND the rule passes 4. Anything less is reported as luck, in those words. Nothing changes live either way.
No rule, window, exit or date above changes after the first run. Extra looks later are labelled "after the fact".

## Addendum, written AFTER the main run and the book check, BEFORE any number below was seen (after-the-fact looks; they cannot make a survivor)
Main run: 0 of 20 pass. But the 20 finalists are all "follow the move", and as one book they made money on the untouched months. Attack on that book:
- **A1 every split, not one:** same recipe (top 20 by t, correlation <= 0.7, 100+ trades pro rata) picked on all PAST data and traded the next half year (9 half years from 2022-07);
  and picked on all OTHER half years with 5 days dropped each side (10 folds). Real tilt = both averages > 0 and at least 7 of 9 / 8 of 10 periods positive.
- **A2 fills:** slippage 2 and 3 ticks a side, and the entry one bar (5 minutes) late, on the untouched months.
- **A3 lumps:** net without its best month and without its best 5 days.
- **A4 one tradable trade:** 20 rules at $12.50 each cannot be traded. So: enter with the majority when K of the 20 have fired on one side and more than on the other (first time of the day),
  $250 risk, stop 2 ATR, hold to 15:55. K from {2, 3, 5} by best t on SEARCH only, then one reading of the untouched months and ES. Entry at the open after the K-th rule's entry bar opens.

## Addendum 2, written after A1-A4 were read (A1 FAILED: 6 of 9 and 7 of 10; A4 vote with K = 3 read $1,043 a month on the untouched months), before the numbers below
- **B1 vote, walk-forward:** every half year from 2022-07, the 20 rules are re-picked on the past only, vote K = 3, trade the next half year. Real = 7+ of 9 positive AND pooled PF >= 1.15.
- **B2 vote luck test:** shuffled days (same side and clock time, another day of the quarter), 5,000 draws, NQ and ES untouched months: p < 0.01 on both.
- **B3 vote frictions:** slippage 2 / 3 ticks, 5 more minutes late, K = 2 and 5 on the untouched months, without best month and best 5 days: all still > 0.
- **B4** eval odds on the walk-forward days (his Builder 50K and 25K), correlation with LIT and ATLAS.
All four are second looks at months already opened, so even a clean sweep is "worth paper trading", never a yes card.

## Addendum 3, before its run
**C1 how far back should you look?** Every half year from 2023-07 (7 periods; the first has about 400 days of past), pick on the last 125 / 250 / 400 days or on everything before, 5 days dropped,
trade the next half year. For each look-back: the single best rule, and the book of 20. Eight results, all reported. Good = 6+ of 7 positive and pooled PF >= 1.15.

## Addendum 4, before its run
**C2 the look-back question again, with more tries:** same as C1 but re-picked at the start of every month from 2023-07 to 2026-12 (42 months), each pick trades that month only.
Compare 125 days against 400 days by the paired monthly difference (bootstrap 90% range, blocks of 3 months). "Short tuning is worse" counts as shown only if the range stays below 0.
