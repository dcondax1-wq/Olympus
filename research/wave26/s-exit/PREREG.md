# s-exit (wave 12-26): ATLAS exits never tested before. PRE-REGISTERED: no variant has been run when this is committed.

Research only. `engine/`, `second_model.json`, `config/` are read, never written. Nothing armed, no orders.

## Question
ATLAS's entries stay exactly as they are. Does another way OUT make more $ after costs than today's way out?
The one stop rule stays: 1 tick past the sweep. No variant ever widens it; a rule may only tighten it after the entry.

## Already tested on ATLAS (not repeated)
| idea | where | result |
|---|---|---|
| half off at 0.75 / 1 / 1.5R + breakeven runner (funded account only) | 10-31 `atxd_partial_*` | worse |
| half off at 2R, 60-minute stop, PDH/PDL and session-pool targets, 0.3 ATR, giveback guard | 11-30 exits-atlas | 0 pass |
| 5m / 15m protected-swing (BOS) stop, 15m structure trail, CHoCH exit / BE | 10-29 `atlas_struct_*` | lose in 2026 |
| fixed 2 / 2.5 / 3 / 4R, lock +1.5R at +3R, 5m EMA20 exit after 2.5R | 12-01 targets-owner | 0 of 29 |
| draw-on-liquidity partials, trail behind swept pools, probability exits | 12-01 dol-engine | 0 of 60 |
| learned exit (monthly model) | 12-01 | 0 of 4 |
| profit locks at a share of the target | 12-11 | 0 of 8 |
| practitioner exits (chandelier 3 ATR of 5m after a half, EMA21 trail, MACD zero, channel, range midpoint) | 12-23 s-atlas-native | 0 of 9 |
Near neighbours that are here again on purpose: P1/P2 (all accounts, whole micros, and the rest managed as today instead of breakeven for MACD and S/R).

## Entries, bars, costs (fixed)
- Entries: `research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json` (EMA 656, MACD 400, S/R 383; 2021-10-19 .. 2026-12-22). They contain the entry price with 1 tick.
- Base "TODAY" = the template arm of s-atlas-native (replays the live route to the cent). Every variant = TODAY + one rule.
- Bars: 5m; MACD on 1m in 2026 (as live). Rules decide at a CLOSED 5m bar and act on the next bar. Stop before target in one bar.
- Costs: $1.90 a micro + 1 tick on every market / stop fill; a limit fills at its price. Size = max(1, floor($250 / (stop pts x $2))).
  Partials use WHOLE micros: floor(q x share); with 1 micro there is nothing to split and the trade is as today.
- Book = 3 members, one position at a time, applied after each re-run (an earlier exit can let the next trade in).

## The 27 variants (all count)
R = entry to stop. ATR1h = 14-bar ATR of the closed 1h bars at the entry. "Tighten" is known at a 5m close, works from the next bar.
| id | rule |
|---|---|
| P1 | 1/3 off at +1R (limit), the rest as today |
| P2 | 1/2 off at +1R, the rest as today |
| P3 | 1/2 off at +1R, stop to entry + 1.25 pts, runner has no target, flat 15:55 |
| P4 | 1/2 off at +1R, runner behind the low of the last 12 closed 5m bars, target as today |
| T1 / T2 / T3 | once +1R was touched: stop to 1 tick past the low (high) of the last 6 / 12 / 24 closed 5m bars; target as today |
| T4 | as T2 but only once +2R was touched |
| V1 / V2 | stop trails the best price by 2 / 3 x ATR1h from the entry on; target as today |
| V3 | shock: a 5m bar with range >= 3 x ATR14(5m, the bar before) that closes in its worst third against the trade: out at the next open |
| V4 | when ATR14(5m) is >= 1.5 x its value at the entry: stop trails the best price by 1R |
| D1 | goal decays in a straight line from today's target at the entry to +1R at 15:55 |
| D2 / D3 | today's target until 11:00 / 14:00, then a straight line to +1R at 15:55 |
| D4 | from 12:00 the goal is half of today's R (never under +1R) |
| D5 | goal R x square root of the time left / time at entry (never under +1R) |
| O1 | opposite sweep: a 5m bar trades through a pool on the target side and it or one of the next 2 bars closes back inside: out at the next open |
| O2 | O1, only if +1R was touched before |
| O3 | O1, but half off, the rest as today |
| O4 | O1, but only the stop goes to entry + 1.25 pts (if price is beyond it, else nothing) |
| N1 | trades entered before 09:25 are flat at 09:25 (no trade carried from the overnight session into the open) |
| N2 | N1 only if the trade is losing at 09:25 |
| N3 | N1 unless the trade is at +1R or more at 09:25 |
| N4 / N5 | everything flat at 12:00 / 14:00 |
| N6 | N1 changed: at 09:25 the stop goes to entry + 1.25 pts if the trade is in profit by more than that |
Pools for O (known at the entry, beyond the entry price in the target direction): yesterday's RTH high / low, the session high / low since 18:00,
the Asia box (18:00-02:00) and the London box (02:00-05:00) once complete. (ATLAS never holds from one day to the next: it is flat 15:55 already.)
Two more, counted: WF1 / WF2 = every quarter from 2023 use the exit (TODAY included) with the best net on all history / the last 12 months.
**29 tries on the book. Members alone are shown for reading, never picked.**

## Pass rule (all of it, on the book)
1. net $ better than TODAY in 2021-10..2025-12, in 2026 Jan-Jun AND in 2026 Jul 1-Oct 16. Oct 17-Dec 22 is shown and must not be worse by more than $250.
2. Luck of picking the best of 29: White-style reality check on the daily $ difference (stationary bootstrap, mean block 10 days, 5,000 draws,
   studentised maximum, seed 7), family p < 0.05.
3. Placebo: the same variant on the same trades moved to a random other day within 20 days (same clock time, side, stop and goal distance; 40 moves). The gain on
   the real entries must beat 95% of the moved ones. This separates "a better exit for ATLAS" from "a better exit for anything".
4. ES (entries `atlas_ES_1.0.json`, MES, 2025-04 on): not worse than TODAY. Stop x0.8 / x1.25 entry files: better than TODAY in 2021-25 in both.
5. Costs: still better in all three periods with 3 more ticks on every market fill.
Shown for everything: trades a week, PF, net $, $ a month, max drawdown $, and the MFFU chain (`s-prop` `sim_cell`, real worst excursion of each trade, 2,000 paths,
seed 7): eval pass, days to pass, funded 25K first payout, blown first; on all days and on 2026 days.
Calmer-but-poorer is reported as exactly that: if a variant fails 1 but raises first payout on BOTH day pools, it is a finding, not a pass.
Bar check: 2026 repeated with 1m bars for all three members (order of events inside a 5m bar).
