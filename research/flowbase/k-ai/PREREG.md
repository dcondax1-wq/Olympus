# k-ai pre-registration (written Fri 2026-12-25, before any run)

Lane k-ai of `docs/FLOWBASE_1225.md`. Research only, paper only. No bot, engine, data or discretion-tool file is touched.
Checked first: `docs/TESTED_AND_REJECTED.md` (first touch / level fade). Sweep fades, break-retest, failed auction and gap fades are there.
The exact trade the daily plan has listed so far (limit at the first touch of yesterday's high or low, morning only) is not.

## Test A: does the trade the daily plan keeps writing have an edge? (2 tests)
Why: the plans of 12-22 and 12-23 fade the first touch of a level because "a first touch rejects about 50% and breaks about 25%" (ATLAS.md).
`d-read` says the opposite: first touches break about 65%, "do not plan fades at levels". One of them misleads the plan writer.
- Data: `data/NQ_5m.csv`, 2021-10-18 to the last full day; sessions with all 78 RTH bars; ADR = mean RTH range of the prior 20 such sessions.
- Levels: the prior session's RTH high (PDH) and RTH low (PDL). One level = at most one trade a day.
- Setup: PDH only if the 09:30 open is below it (short), PDL only if the open is above it (long). First 5m bar opening 09:30-11:55 that touches it.
- Fill at the level, 1 tick worse. Stop 0.11 ADR beyond, target 0.22 ADR (the 12-23 plan's 60 / 120 points at an ADR of 534).
- Fill bar: only the stop can count. After it: stop before target inside one bar; a stop gapped through fills at the open. Out at the 15:50 bar's close.
- 1 MNQ: $2 a point; $1.90 + 1 tick a side = $2.90. The tick of entry slippage is already in the fill, so it is charged twice on purpose (harsh side).
- **A1** = the fade. **A2** = the same touches and distances traded WITH the break (stop 0.11 ADR back, target 0.22 ADR through).
- Periods: 2021-24, 2025, 2026 Jan-Jun, 2026 Jul on.
- Placebo: the same trades at a level that is not a level: its distance from the open (in ADR) is drawn from another day's PDH / PDL distance of
  the same side, 500 shuffles. One-sided p = share of shuffles with a mean R at least as good.
- Reading: a trade with target = 2 x stop wins 33.3% on a pure coin flip, before costs.
- **Pass = net $ above 0 in all four periods AND p <= 0.05.** A pass earns forward paper only. A fail = the routine bans the bare first-touch trade.

## Calculation B: how long until we know? (simulation, no market claim, 0 tests)
Trades drawn from the 207 graded results of `x-blind/graded.csv`, shifted to a true edge of 0 / 0.05 / 0.10 / 0.20 / 0.30 R after costs. Reports trades
needed for 80% power (one-sided 5%), and how often the proof / stop rules written in HOW_CLAUDE_TRADES.md fire for each true edge.

## Calculation C: what does passing an eval prove? (simulation, 0 tests)
Builder 25K shape (+$1,500 target, $1,000 end-of-day trailing loss that stops at the start balance, open loss ignored), one trade a day, x-blind-shaped
results, true edge 0 / 0.10 / 0.20 R, risk $50 / $100 / $150 / $250 a trade, 250 days at most. Reports pass, fail, still open, median days.

Tests with a p-value: 2 (A1, A2).

## Addendum (after run.py's first result, before the two items below were run)
- Seen first: A2's fill bar is unfair on 5m bars (the bar's low often printed before the touch). `check_1m.py` measures that. It is POST-HOC and changes no verdict.
- Calculation C uses the real Builder 25K floor lock ($25,100), not "start balance".
- **Table D (0 tests):** odds that the 09:30-16:00 session touches yesterday's RTH high / low / close, by distance from the 08:40 price in ADR. Counted on
  2021-24, checked on 2025-26 (Brier against always saying the average). It is d-read's known result moved to the time the daily plan is written.
- **Calculation E (simulation, 0 tests):** days of odds (5 questions a day) needed to tell a reader who really improves on the formula from one who only adds noise.
