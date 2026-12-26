# s-bars PREREG (wave 12-26). Written and committed BEFORE any run of this lane.

Research only: no bot, model, size or account is touched.

**Question.** Do ATLAS's three rules, and the five nearest misses that read bars, make more money when the chart is drawn
with range, volume, tick-proxy, Renko or Heikin-Ashi bars instead of 5-minute bars?

**Checked first.** `docs/TESTED_AND_REJECTED.md`: only a Heikin-Ashi *color change* rule was tested (12-17, rejected). Never tested:
an existing rule replayed on another bar type. So this is new.

## Charts (built from data/NQ_5m.csv, so nothing finer than 5 minutes is claimed)
Every bar starts fresh at 18:00 ET. A bar is KNOWN only when its last 5-minute source bar has closed; entry = the next 5m open.
No guess about the path inside a 5-minute bar is made anywhere.

| id | how it closes | main size | neighbours |
|---|---|---|---|
| C5 | clock, the control (= ATLAS today) | 5 min | - |
| C10, C15 | clock, slower: is any gain just "slower"? | 10, 15 min | - |
| HA | Heikin-Ashi open / close on the 5m bars; real high / low for sweeps, stops, fills | 5m | HA on C10, C15 |
| VOL | volume since the bar opened >= mean daily volume of the prior 20 sessions / N | N 138 | 92, 207 |
| TICK | tick proxy: least number of ticks price must have walked, sum of 2(H-L) - abs(C-O); threshold = prior-20-session mean per day / N (we have no tick count) | N 138 | 92, 207 |
| RANGE | bar's high - low >= f x prior-20-session mean daily range | f so that 2021-25 averages 138 bars a day | 92, 207 |
| RENKO | bricks of f x the same mean range, printed on 5m closes, reversal = 2 bricks, real wicks | f so that 2021-25 averages 138 bricks a day | 92, 207 |

f is set by COUNTING bars only (no profit is looked at). If a target count cannot be reached from 5m data, the nearest reachable size is
used and said. 138 a day = as many bars as a 10-minute chart.

## Rules, unchanged
- **ATLAS**: S/R `sr_nyreclaim`, MACD `macd_sweep`, EMA `ema_lon_vix` exactly as `second_model.json`. All bar counts, ATR multiples and
  EMA lengths are read on the new chart. Unchanged by design: levels, hours, higher-time-frame trend, VIX target, 15-minute check, breakeven,
  1 trade a day, stop 1 tick beyond the real sweep extreme, exits walked on 5m bars. BOOK = the three together, one position at a time, max 2 a day.
- **Gate before any result counts:** on C5 my code must reproduce the repo's own generator (`tools/atlas_es.members`, 5m path) at
  >= 99% of the trades for each member.
- **Five nearest misses whose trigger reads bars** (foundry LEADERBOARD order; Dual Thrust, Williams, overnight inventory, Open-Drive are
  touch or clock rules, a bar type cannot change them): AMD (ict S4), Turtle 20/10 on 1h (s-trend, multi-day form), ACD A, ACD C (orb), IB
  extension with the gap, no news (s-ibext). "5m close" becomes "bar close". Turtle's charts have 1h-like counts: 23 a day (15, 35), control C60, slower C120.

## Money and periods
$1.90 a micro + 1 tick on every market fill. $250 risk a trade in whole micros, 1 to 20 (one micro when the stop is wider). Per-micro $ shown too.
Periods = harness PERIODS: 2021-10..2025-12, 2026 H1, 2026 Jul 1-Oct 16, fresh Oct 17-Dec 17. ES 5m from 2025-04 = second market.

## A chart is called BETTER for a strategy only if ALL hold (main size only)
1. net $ and PF above the control in 2021-25, 2026 H1 and 2026 Jul-Oct, and net > 0 in each;
2. both neighbour sizes above the control's net in 2021-25;
3. beats 95% of **random-chop charts**: 100 charts whose bars close at random (same average count, seeds 0-99), whole-span net $;
4. White reality check (stationary bootstrap of daily $ difference to the control, 5-day blocks, 2,000 draws) over ALL strategies x charts: p < 0.05;
5. ES: above the control's net on ES.
Winner of 1-5 also gets the random-side and random-time placebo, deflated Sharpe at the full count and MFFU eval odds. Otherwise the answer is NO.

## Count
Charts other than the control: 17 (C10, C15, HA x3, VOL x3, TICK x3, RANGE x3, RENKO x3). ATLAS 3 members + book = 4 x 17 = 68;
misses 4 x 17 + Turtle 16 (C120, HA x3, 12) = 84. **152 variants.** ES repeats them, not counted as new picks.

## 1-minute look (2026 only, cannot prove 2021-25, never a reason to say yes)
The same bar types built from data/NQ_1m.csv at N = 276 a day (as many as the 5m chart), ATLAS only, against C5 on the same days: 4 more variants x 4 = 16, total 168.

## Addendum A (17:11 ET, written after the 2026 1-minute look, before this test was run)
The 1-minute look raised a sharper question. In 2026 the 5-minute clock made about $30,900 for the ATLAS book while every other chart of the same speed made
about nothing. Either 5-minute clock closes are special, or the rules were fitted to those exact candles.
- **Shifted clock (2026, 1-minute source):** the same 5-minute candles, started 1, 2, 3 and 4 minutes later (:01, :06 ...). Nothing else changes. A real edge
  must survive most of this. Reported: $ for each of the 5 starts, each member and the book, by half; the average of the 4 shifted ones = the start-free estimate.
- **Random 5-minute-speed charts (2026, 1-minute source):** 100 charts closing at random every 5 minutes on average; where does the real clock rank?
- **Overlap:** of the 5-minute clock's trades, how many does the shifted clock also take (same day, same side, entry within 15 minutes), and what do shared and unshared trades earn?
- Same for LEVEL-only information: none (no other rule is touched). These are checks of the control, not new picks: 4 more charts x 4 = 16 variants, total 184.

## Addendum B (17:14 ET, written after the main table and the $ of the shifted clock; the overlap numbers were not looked at yet)
Main result so far: no chart type is better (0 pass), and ATLAS alone falls apart when the candles change. The random charts of mark 3 are half as fast as the 5-minute
chart, so they mix "slower" with "different". Two gentler shakes that keep the speed, on ALL years:
- **Merge a few:** each 5m candle is glued to the next with chance 5%, 10%, 20%, 30% (30 seeds each). Entries, exits, costs stay on real 5m prices.
- **Nudge a little:** every signal candle's open / high / low / close moves by a random whole number of ticks within +-1, +-2, +-4 (30 seeds each; high / low kept outside
  the body). Only what the detector sees changes; stops are the real extreme, fills are real.
- Reported: median and 5-95% range of net $, 2021-25 and 2026 apart, for ATLAS and, as a yardstick, AMD, ACD A, ACD C, IB extension.
- **Robust-only filter (one rule, no tuning):** for each real 5m ATLAS trade, the share of the 30 charts of the 10% merge that also take it (same rule, same day, same side, entry
  within 15 minutes). Take the trade only when at least half agree. It can be computed live. Marks: average R AND net $ of the book better in 2021-25, 2026 H1 and
  2026 Jul-Oct, and beats dropping the same number of trades at random (p < 0.05, 5,000 draws). ES must not disagree. 1 more variant per member + book = 4, total 188.

## Addendum C (17:19 ET, written after A and B were read, before these ran)
B says small price noise does not hurt ATLAS, but gluing 10% of the candles takes the 2021-25 profit away. Next questions:
1. **Is the :00 / :05 clock special for everybody, or only for ATLAS?** AMD, ACD A, ACD C and IB extension on the same five start minutes (2026, 1m source, same exits
   walked on 1m bars). If untuned rules also do best on :00, the clock is special (everyone watches those closes). If only ATLAS does, the likelier reason is fitting.
2. **Same check on 2021-25, where only 5m data exists:** 10-minute candles started at :00 or :05, 15-minute candles started at :00, :05, :10, all strategies but Turtle.
3. **What it means for his accounts:** 25K eval (+$1,500 before the $1,000 end-of-day trailing floor, 60 sessions) and first payout on a funded 25K (+$1,350 first), started on
   every session, open losses counted, $250 risk: ATLAS on the clock, on each main chart, and on the shifted clocks. The 50% best-day rule and the daily pause are left out.
Diagnostics only: no pick can come from these. 4 strategies x 4 starts + 8 strategies x 3 extra starts = 40 more looks, total 228.

## Addendum D (17:20 ET, before running)
ATLAS's settings were chosen on data up to 2026-10-16. If the :00 clock's lead over the shifted clocks is fitting, it should shrink on the unseen weeks after that
(Oct 17-Dec 17). Reported from the runs of addendum A, nothing new is picked: book $ per month for :00, mean of :01-:04 and the 100 random 5m-speed charts, before / after Oct 17.

## Addendum E (17:22 ET, before running)
1. **LIT on the shifted clock (2026).** engine/lit.py unchanged (live settings), 1-minute entries as live. The whole clock is relabelled: minute :01 is called :00 and so on
   for 1-4 minutes, so 5-minute candles, session boxes and hours all start k minutes later. 2021-12 to 2025-12 bars stay as they are (only history for the levels). Reported: trades,
   $ per 1 micro and at LIT's own size rule, by half and after Oct 16 (LIT was picked on Jan-Jun, checked on Jul-Oct). :00 through the same code must equal the stored run.
2. **ATLAS the same way** through the repo's own generators (tools/atlas_es.members, 5m exits): an independent check of addendum A by other code.
3. **ATLAS at its measured fills** (engine/costs.py: 12 ticks in, 10 ticks out on stops and market exits, commission $1.90) instead of 1 tick: clock, main charts, shifted clocks.
Diagnostics, no picks: 4 + 4 looks, total 236.

Outcome note for E3: the main charts' saved trades carry no exit type, so they are reported as two bounds (no exit slip on winners / 10 ticks on every exit), not as one number.

## Addendum F (written AFTER looking, so description only, not a test)
Read from runs already made: the four non-ATLAS rules' net on every chart, their 25K odds, and how many extra ticks a trade eat each rule's profit. No new variant was run and nothing can be picked from it.

## Addendum G (17:27 ET, before running)
Question: if nobody can know which start minute is the lucky one, is it better to split the same $250 over several starts?
- **Split book (2026, 1m source, trades of addendum A):** ATLAS on the four shifted clocks :01-:04 at $62.50 each (whole micros, at least 1), and all five clocks at $50 each. Each clock keeps its own
  one-position and two-a-day rule. A trade is skipped while another clock holds the opposite side.
- The fair yardstick is the AVERAGE of the four single shifted clocks at $250 (nobody can pick the best one beforehand); the :00 clock is shown but is the fitted one.
- Reported: net $, max drawdown on closed trades, average real risk a day, 25K eval and first-payout odds. Open losses: once trade by trade (kind) and once with all of a day's worst dips added together (harsh).
- **Counts as useful only if** the :01-:04 split has a net at least 80% of the four-clock average, a smaller drawdown than the average of the four, and higher eval odds than their average even on the harsh count.
  2026 only, so even a pass is a paper idea, never a card. 2 variants, total 238.

Outcome of G: fails 2 of 3 marks (drawdown not smaller, eval odds worse).

## Addendum H (17:28 ET, before running)
Shifting the clock 1-4 minutes changes two things at once: which minutes make a candle, and the strategies' hours (session boxes, entry windows). Relabelling by 5, 10 and 15 minutes
keeps every 5-minute candle EXACTLY as it is and moves only the hours. relabel.py unchanged otherwise, LIT and ATLAS, 2026.
- If :05 / :10 / :15 keep most of the :00 profit (mean at least 75%), the loss at :01-:04 comes from the candles. If they fall as far as :01-:04, the hours are what was fitted. In between: both.
- Diagnostic, no pick. 3 + 3 looks, total 244.

Outcome of H: 83% (ATLAS), 80% and 83% (LIT) kept, above the 75% line: the loss at :01-:04 comes from the candles, not the hours.
