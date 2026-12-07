# TRIDENT: the order-flow strategy (POSEIDON) - PRE-REGISTERED 2026-12-07, before any result

Owner 2026-12-07: "Finish order flow and start putting together a strategy." PAPER ONLY. Nothing here trades, sizes, arms or
routes; it is not wired into any live loop. Code: `engine/of_strat.py` (rules) + `engine/of_cands.py` (the PC's nightly run).
This file is committed BEFORE the rules were run on any data (the 53 cloud days included). Any change after the first result
is a new idea with a new name and a new date.

## Where it comes from (research/handoff/2026-12-07/of2/REPORT.md, 44 RTH sessions 2026-09-28..11-26)
- S4 "delta flip after a sweep" of PDH/PDL/ONH/ONL: 11 trades, PF 2.08, +$681 per micro, both halves positive, luck p 0.14. LEAD.
- S6 "large-lot fade" (b20 >= 200 lots against the bar's big prints): 20 trades, PF 1.68, +$551, luck p 0.05, fragile to the stop cap. LEAD.
- Not used: S5 first-hour CVD (price alone did better), order flow as a LIT/ATLAS filter (REJECTED twice, not re-tested here).
- Honest note: both leads were FOUND on 2026-09-27..11-26. Those days are in-sample forever: they never count as proof.

## Data
- The PC's own NQ futures ticks (NinjaTrader, aggressor side by the quote rule) summarised per ET day by `engine/ofsum.py` into
  5-minute bars: o h l c vol buy sell b20 (b20 = signed volume of single trades of 20+ lots). A raw tick day is replayed through
  the same `ofsum.summarize`, so the tick replay and the summary run are the same numbers.
- VIX daily close (`data/VIX_1d.csv`, CBOE) for the target band. Futures only; no Yahoo, no CFD.
- 2021-2025: IMPOSSIBLE for this rule. Tick-level aggressor side (delta, big lots) exists only from the PC's recorder/backfill
  (about Dec 2025 on). The TradingView / NinjaTrader bar exports have no buy/sell split. The price-only twin (below) could run on
  2021-25 bars as context, but that is not the strategy and proves nothing about order flow.

## The rules (all variants share these)
- Session: a weekday with >= 40 RTH 5m bars 09:30-15:55 ET (same session builder as the frozen candidates,
  `engine/of_candidates.sessions`).
- Levels: PDH / PDL = the prior RTH session's high / low (09:30-15:55 bars). ONH / ONL = high / low of the 15.5 h before 09:30
  (18:00-09:25 ET). Checked in the order ONH, ONL, PDH, PDL.
- Sweep: bar m (09:35 bar or later) is the FIRST bar of the session whose high trades ABOVE a high level (no earlier RTH bar,
  09:30 included, had a high above it); mirror for a low level (low below, first time).
- Delta flip: one of the next 3 bars, j = m+1..m+3, CLOSES back inside the level (close < level after a high sweep,
  close > level after a low sweep) with bar delta (buy - sell) AGAINST the sweep (< 0 after a high sweep, > 0 after a low one).
  The flip bar must open 09:35..14:55 ET (signal on its close, the last entry is 15:00).
- Direction: fade the sweep (short after a high sweep, long after a low sweep).
- Entry: market at the open of bar j+1 (= the first trade after the flip bar's close in the tick replay).
- Stop: 1 tick (0.25) beyond the sweep extreme = the highest high (lowest low) of bars m..j.
- Risk: stop distance 3..80 points, else no trade.
- Size follows the stop: micros = floor($250 / (stop points x $2)), at most 40 micros (= 4 minis, the Builder 50K limit);
  0 micros = no trade. Every number is also reported per 1 micro.
- Target, ONE: the VIX band, as LIT. One VIX move = the last VIX close BEFORE the session date / 100 / sqrt(252) x the 18:00 ET
  open (the open of the first 5m bar 18:00-18:05 ET the evening before; Monday = Sunday 18:00). Long target = 18:00 open + 1
  move, short target = 18:00 open - 1 move. It must be >= 1.5R from the entry, else no trade; further than 8R: banked at 8R.
  No 18:00 bar (a data hole) or no VIX close = no trade, counted as "no context".
- Exit: stop, target, or the close of the 15:50 bar (flat by 15:55 ET; a half day: the last bar's close). A bar that touches both
  the stop and the target = the stop. The entry bar's own range counts. No breakeven move, no scale-in, no trailing.
- One position at a time. First signal of a setup per day only: if that first signal fails a check (risk, size, target),
  that setup is done for the day (no hunting for a later, nicer one).
- Costs: $1.90 a round trip + 1 tick slippage each side = $2.90 per micro per trade, on every trade (target fills too).

## Variants (3 pickable + 2 controls; that is the whole list)
| id | what | max trades/day |
|---|---|---|
| A  | sweep + delta flip (the S4 lead, VIX target) | 1 |
| AL | A, only when the BIG LOTS were trapped: the sum of b20 over bars m..j, signed with the sweep (+ for a high sweep), is > 0 (big lots bought the high / sold the low that failed) | 1 |
| AB | A + a second setup B = the frozen large-lot fade: a bar opening 09:35..14:55 with abs(b20) >= 200 -> trade against its sign at the next open, stop 1 tick beyond that bar's extreme, same risk / size / VIX target / costs. Each setup's FIRST signal of the day only; one position at a time: a setup whose first signal comes while the other setup's trade is still open (signal bar before that trade's exit bar) is skipped for the day; A wins a tie on the same bar | 2 |
| control A2R | A with the lead's 2R target instead of the VIX band (shows what the owner's target rule does to it) | 1 |
| control APX | price-only twin of A: the same sweep + close back inside within 3 bars, NO delta test | 1 |

## The proof plan (repo protocol: pick on Jan-Jun 2026, check on Jul-Nov 2026; costs in)
- PICK half: 2026-01-01..06-30 sessions the PC has ticks for. Among A / AL / AB at $250 risk: those with >= 20 trades, PF >= 1.3
  and net > 0; the pick = the highest net $. None qualifies = REJECTED (no pick, nothing to check).
- CHECK half: 2026-07-01..2026-12-31 MINUS the discovery window 2026-09-27..11-26 (the leads were found there) = the clean check.
  The discovery window is reported on its own, labelled in-sample. Dec 2025 sessions (if the PC has them) are reported, not used.
- PASS (all must hold, fixed now):
  1. a pick exists (above);
  2. the clean check has >= 10 trades, net > 0 and PF >= 1.3 (fewer than 10 trades = WEAK: wait for more days);
  3. pick + clean check together: >= 30 trades, PF >= 1.3, net > 0, both halves net >= 0;
  4. order flow must add something: the pick's mean R on pick + clean check beats the price-only twin APX's mean R there.
  Otherwise FAIL. The two controls are never picked.
- Frequency: the repo wants 2-4 trades a week. A PASS under 2 a week is labelled "PASS, too rare for an eval: paper forward only".
- Numbers reported for every variant and each half: trades, trades/week, win %, PF, net $ (at $250 risk and per micro),
  $/month, max drawdown $, mean R; eval pass speed = a fresh MFFU Builder 50K eval ($3,000 target, $2,000 EOD trailing,
  engine/analytics PLANS builder_50k) started on every check session at $250 risk: pass %, fail %, average days to pass.
- Multiple tests: 3 pickable variants on one pick half; with 4 order-flow ideas already in this program (drive-stack, LF, DF,
  HC) a lone PASS is a paper-forward candidate, never a live change. Live money = the owner's yes/no only, after a paper forward.

## Where it runs
- The PC, nightly, outside 09:25-16:10 ET (and inside the tick autopilot's own window, ended 15 min before 02:00 ET), as part of
  `engine/of_cands.pc_nightly` from `engine/tickrec.autopilot`: per-day summaries only (never raw ticks in the nightly), a time
  budget with resume the next night, results in `logs/orderflow/ofcands_*.json`, a <= 200-byte verdict into the PC's status post
  (core "ods" -> "c", the first thing the post drops when it is too big). The phone's POSEIDON page shows it.
- The cloud's 53 summary days (2026-09-27..11-26) are ALL inside the discovery window: a run there is an in-sample replay only.
- Later (not now, needs the lead + red team): a paper shadow in the paper lane, same code, OFF by default (`LE_OFSTRAT=1` to try).
