# ORB grid + ATLAS member angles: pre-registration (2026-12-07, written BEFORE any run)

Paper research only. No live file touched. Futures data only (data/NQ_5m.csv, ES_5m.csv, VIX_1d.csv).
Spans: PICK = 2026-01-01..06-30. CHECK = 2026-07-01..11-30 and 2021-10..2025-12 (also per year).
Costs: $2.90 round trip per MNQ + 1 tick slippage each side (stress: +1 more tick each side). Size: $500 risk,
qty = floor(500 / (stop pts x $2)), capped 50, skip if 0 (also reported per 1 MNQ). Flat 15:55 ET. One trade a day.

## Pass bar (all required)
PF >= 1.2 in PICK; net > 0 in Jul-Nov 2026 AND in 2021-25; at most 1 losing year 2022-2025 (2021 stub counted with 2022);
~2-4 trades/week (>= 1.5 accepted with note); random-direction placebo (same days/times/stop/exit, 300 draws) p < 0.10 on the
CHECK spans pooled; deflated Sharpe (N = all variants of the part) reported.

## Part A: ORB on NQ 5m (RTH open 09:30 ET). Factorial cut, 47 variants total.
Definitions. OR = high/low of 09:30 .. 09:30+L. Break side = first side traded through after OR end (bar touching both
sides in one bar = day skipped). Entry window ends at W (no new entry at or after W).
- E1 stop order: entry at ORH+1 tick (long) / ORL-1 tick (short) when touched (gap: bar open), +1 tick slip.
- E2 5m close outside: first 5m close > ORH (< ORL); market at next bar open.
- E3 retest: after an E2 signal, limit at the OR edge, valid until W; no fill = no trade.
Stops (1 tick beyond structure): S_opp = other OR side; S_mid = OR midpoint; S_bar = extreme of the breakout bar
(E1: the bar that broke, active from the next bar; E2/E3: the close-outside bar).
Targets: 1R, 1.5R, 2R, 3R; 1x / 2x OR width from entry; HOLD to 15:55; TRAIL = after each 5m close stop ratchets to
1 tick beyond the lowest low (long) of the last 3 completed bars, flat 15:55.

Stage A1 (18): L in {5, 15, 30} x entry {E1, E2, E3} x W in {10:30, 11:30}, fixed S_mid + 2R.
   Pick = best PF on PICK with >= 1.5 trades/week (tie: net $).
Stage A2 (24): picked A1 entry config x stops {S_opp, S_mid, S_bar} x 8 targets. Pick as above (A1's own cell is included).
Stage A3 (5): picked A2 base + ONE confirmation at a time:
   C1 ES agrees (ES broke the same side of its own OR before the NQ entry; ES exists 2025-04-14+ only, so the 2021-25 check
      is 2025-04..12 only); C2 RVOL: OR volume >= 1.5x mean of the same OR window over the prior 20 sessions;
   C3 gap agrees: RTH open vs prior RTH close has the trade's sign; C4 prior-day trend: prior RTH close vs its 20-day SMA
      on the trade's side; C5 VIX band: prior-day VIX close in [15, 30].
   A confirmation is kept only if it beats the A2 base on PICK; then checked like everything else.
"Best entry time" is answered by A1 (OR length + window) and a descriptive split of the final pick by entry hour (no selection).

## Part B: ATLAS members (live sims, trades from research/targets-owner-2026-12-01/atlas_results.json, $500 risk usd500)
Not repeated (already rejected): targets, BE, trailing, time windows, ES stream, DOL exits, London/pre-market, size dials.
5 variants per member (EMA, MACD, S/R) = 15:
- B1 1h trend agree: last completed 1h close vs its 1h EMA50 on the trade's side.
- B2 1h trend agree strict: B1 and the 1h EMA50 rising (falling for shorts) vs 3 bars before.
- B3 5m confirmation: wait for the entry 5m bar to close in the trade's favour (beyond entry); enter at the next 5m open
     with the same stop price and the live exit (exit price / time unchanged; trades stopped first = no trade; size
     re-computed for the new stop distance). Approximation noted: BE / target levels keyed to the old entry are kept.
- B4 skip wide-OR days: for trades entering >= 10:00 ET, skip if today's 09:30-10:00 OR width > 2x its 20-session median.
- B5 VIX band: take only when prior-day VIX close is in [15, 30].
Pick per member on PICK (must beat live $/month there), checked on Jul-Nov + 2021-25 vs live; permutation p of daily
difference vs live on the CHECK spans, Holm over 15.

## Part C: bottom line, $ per month for Builder 50K / ATLAS 25K funded / Rapid 25K EOD where a variant passes
(evaluator copy research/handoff/2026-12-07/orb/evaluator.py, owner prices).
Total pre-registered variants: 47 + 15 = 62.
