# s-days: which days should ATLAS sit out? (written BEFORE any result was looked at, 2026-12-26)

Research only: engine/, server.py, live models, sizing and arming are read only. No orders. Trading stays OFF.

## What was already tried (so what is new here)
Rejected before, on single trades: 16 pro sit-out rules (12-23 d-skip), 20 daily gauges, worst third picked on Jan-Jun 2026 only (12-21
study1221 step 4), event days (12-02, 12-10, 12-20), day-type classifier (11-26), regime switch (12-23 s-regime), machine learning
take / skip four times (last 12-22 s-ml), MACD VIX floor 15 (12-07). I have read those results. They are NOT new evidence and none is re-tuned.
New reasons to look once more:
1. **The clock.** ATLAS's EMA member enters 03:00-09:29 and MACD often 02:00-04:59. A fact known at 09:29 cannot save those trades. Every
   fact here carries the time it is known and only stops entries after it.
2. **Whole family at once.** Every cell is scored in all five years AND both 2026 halves, with one luck test over the whole list.
3. **A selector with no hindsight** that re-picks its sit-out days every month from past trades only.
4. **What could be seen at all:** how big a bad-day effect would have to be before this many trades could show it.
Events (CPI, jobs, Fed) are left out: tested to death.

## Trades
The whole live ATLAS book exactly as `research/foundry/atlas-levels/run.py` builds it (EMA + MACD stored live-route run, S/R re-run, LIT
no-opposite rule, one position, max 2 a day), 2021-10-18..2026-12-22. $250 a trade, micros = max(1, floor(250 / (stop x $2))), max 20.
Costs A (main) $1.90 a micro + 1 tick a market fill. Costs B heavy fills (entry 12 ticks, stop / market exit 10). Skipping a day, or
everything after 09:30, never frees a slot for another trade, so "book minus skipped trades" is exact.

## Facts and clocks (code: `cells.py`, committed with this file)
Session = the CME day 18:00-17:00. D-1 = the last date with data before the session date. ADR20 = mean of the prior 20 RTH ranges.
- **Clock P** (known at the prior evening, stops the whole session). Low third and high third of the trailing 250 sessions (min 120, today not
  in its own threshold): VIX level, VIX 1-day change, VXN/VIX, VIX9D/VIX, VIX/VIX3M, dealer gamma, prior range / ADR20, prior close location in
  its range, 5-day efficiency, prior open-to-close move / ADR20. Yes / no: gamma negative, gamma changed sign, Monday..Friday, first 3 and last 3
  trading days of the month, options-expiry week, week after it, day before / after a market holiday, prior day trend up / trend down /
  reversal / range (dayclass labels, no news class), inside day, outside day, narrowest of 7, three closes the same way.
- **Clock A** (01:59, stops entries from 02:00): 18:00-01:59 range / ADR20 and move / ADR20, low and high third.
- **Clock O** (09:29, the 09:25 bar's close; stops entries from 09:30 only): overnight range / ADR20, |gap| / ADR20, signed gap / ADR20,
  |overnight move| / overnight range, place inside the overnight range, |08:00-09:29 move| / ADR20, low and high third; price above / inside / below
  yesterday's range; overnight took both, or neither, of yesterday's high and low.
Missing fact = trade. Every cell = one variant "sit out when true". The exact count is printed by `cells.py` and counted.

## Periods
2021-25 (also shown 2021-23 and 2024-25), 2026 Jan-Jun, 2026 Jul 1-Dec 22.

## Tests
1. **Every cell** against "trade every day": net, PF, max drawdown, trades a week, in each period, costs A and B.
2. **Luck test:** 2,000 times slide the day results against the facts (a circular shift, separately inside each period, so streaks in both
   stay). (a) best cell's z (minus the skipped $ / (day sd x sqrt of days skipped with trades)) over all cells; (b) how many cells beat live in all three periods.
   p = share of slides that do as well as the real list.
3. **Monthly selector (main):** from Nov 2022, at each month start sit out next month the cells whose PAST trades number >= 30 with mean R < 0
   and t <= -1. Neighbours: t <= -0.5 and t <= -1.5. Same slide test, 500 times.
4. **Each member alone** (EMA, MACD, S/R x every cell): secondary, own luck test over the full member list, all counted.
5. **What could be seen:** the smallest loss per skipped trade that test 2a would catch 80% of the time, for cells of 10%, 20% and 33% of days.
6. For the nearest cells: the thirds moved to quarters and to 40% (neighbours). Gamma one more day late (publication risk).
7. **Accounts:** live, the selector, any pass and the nearest 3 on the ATLAS funded 25K (method of atlas-levels/account.py, today's size code):
   first payout and lost per 100, 18 and 126 sessions. ES: only if something passes 1-3 (no ATLAS stream on ES before Apr 2025).

## Verdict (fixed now)
YES card only if a cell or the main selector has more net $ than live in ALL three periods at costs A AND B, luck p < 0.05 over the whole list
(2a, or the selector's own), both neighbours better in 2021-25, and the funded 25K not worse by more than 1 point in any pool.
Better in all periods but p >= 0.05 = "could be luck", paper note only. Everything else = trade every day.
Half size on those days is not a separate test: it is exactly half of each $ change.

Count, printed before any result: **62 cells** (41 clock P, 4 clock A, 17 clock O) + 3 selectors + 186 member cells (secondary) = 251 tries.
Facts need 120 earlier sessions for the thirds, so third-type cells start skipping in spring 2022.

---
## Addendum A (written after tests 1-6 were seen, before any of the below was run)
Seen: 0 of 62 cells beat live in all three periods, the selector lost. All of this is therefore second-look work: it can produce a paper note,
never a YES card.
- **A1. Pairs.** A day type may need two facts together. Every pair of the 62 cells (sit out when BOTH are true) with >= 30 skipped trades
  overall and >= 3 in each 2026 half. Same z, same slide test (500 slides) over the full pair list; count printed.
- **A2. The mirror: bigger on good days.** The best cell for ATLAS (lowest z): is it better than the best cell under slides (2,000)? And a monthly
  no-hindsight selector that trades 1.5x on days in cells whose past trades number >= 30 with t >= 2 (one setting), against 1.5x on slid facts.
- **A3. Drawdown only.** For each cell: 5-year max drawdown after skipping vs the drawdown when the facts are slid (1,000). Best-of-list
  luck test: share of slides whose best drawdown cut is as large as the real best. Only cells that lose under $1,000 in each 2026 half count
  as useful.
- **A4. The trap.** Pick the best cells on one period, score on the others: what "it looked good" was worth. Rank correlation of the 62 cell gains
  per trade between 2021-23, 2024-25, 2026 Jan-Jun, 2026 Jul-Dec.
- **A5. No peeking.** Rebuild the facts for 40 random sessions from data cut at the clock time: every cell must be the same.

## Addendum B (written after addendum A's results, before running this)
Seen: pairs, bigger-on-good-days and drawdown-only all sit inside luck. Two gaps left, both second-look work (paper note at most):
- **B1. The three-day cycle** (Taylor's idea: buy day, sell day, short day). 9 cells, clock P: a fixed 1-2-3 count of sessions from the first
  session (3 cells); 1, 2 or 3 sessions since the last 10-day closing low (3); 1, 2 or 3 sessions since the last 10-day closing high (3).
  Same z, own slide test (2,000) over the 9.
- **B2. Old data may mislead.** The monthly selector again, but learning only from the last 250 sessions (>= 15 trades, t <= -1; neighbours
  t <= -0.5, -1.5). Slide test 300.

## Addendum C (written before running): the same cells on ES
ATLAS's rules on ES (`tools/atlas_es.py members ES`, point settings scaled as there, 5m bars, from 2025-04-14; ES history is no longer than that).
One position, max 2 a day, $250 a trade at $5 a point, no LIT rule. Same 62 facts (made from NQ and the daily gauges). Read-out: (a) do the five
nearest NQ cells (highest z: month_last3, open_above, post_holiday, vix9d_vix_low, on_range_low) also save money on ES in 2025 Apr-Dec, 2026
Jan-Jun, 2026 Jul-Dec; (b) rank correlation of the 62 cell effects per trade, NQ vs ES. Not independent (same dates): a no counts, a yes only
says "the market's days, not NQ's luck".
