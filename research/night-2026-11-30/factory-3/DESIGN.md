# Lane factory-3: pre-registration (written 2026-12-01 BEFORE any run)

Paper research only. Harness: `tools/factory/run.py` (read-only checkout), run through a tiny wrapper (`run_lane.py`) that only
redirects the card output folder to this lane folder (no harness logic changed). Batch tag `night-f3`, Holm across the 4 specs.

Checked first: `docs/TESTED_AND_REJECTED.md` has ORB 5/15/30 + IB breaks (anchored at 09:30), the value-area RE-ENTRY / 80% rule /
VAH-VAL fades, PDH/PDL sweeps + Turtle Soup, RSI/MACD divergence. None of the four ideas below is on it: School Run anchors on the
4th 5m bar (09:45), the Valentini model is continuation OUT of value (the fade back in was rejected), the 80-20 failure is
conditioned on a prior 80-20 trend day, the Anti is a stochastic slow-line pullback hook.

## Common (factory fixed, same for every spec)
- Data: `data/NQ_5m.csv` (NQ1! futures 5m, 2021-11 -> 2026-11). MNQ $2/pt, $250 risk a trade, size follows the stop (max 40 micros).
- Costs: $1.90/micro round trip, market entry 1 tick slip, stop/time exits 2 ticks, targets need 1 tick through. Same-bar stop+target = stop.
- Splits: PICK 2026 Jan-Jun (best net $ variant picked; nothing else looked at), CHECK 2026 Jul-Nov, REF 2021-25 (bars from 2021-11).
- Metrics: trades, trades/week, win %, PF, net $, $/month, max DD $, MFFU Builder 50K / 25K rolling eval pass/fail % and median
  sessions to pass, direction-flip placebo p (500 runs) Holm across the batch, portfolio adds vs LIT+ATLAS, look-ahead cut check.
- Entries: signal decided at the close of 5m bar i, market at the open of bar i+1. "R" targets measured from the signal close c[i].
- Adversarial extra (after the factory run, no new variant picked): +1 tick each side cost stress on the picked variant
  (entry slip 2 ticks, exits 3 ticks) reported in RESULT.md.

## Spec 1 `f3_school_run` (Hougaard Advanced School Run)
- Signal bar = the 09:45 bar (09:45-09:50). If its range < 0.3 x mean range of the 09:30/09:35/09:40 bars, use the 09:50 bar instead.
- From the bar after the signal bar, while the bar opens before 11:00: first 5m close > signal high + 1 tick -> long;
  first close < signal low - 1 tick -> short. Next open entry. 1 a day (first break only).
- Stop 1 tick beyond the other side of the signal bar; floor: stop distance from c[i] at least 0.05 x ATR_d (14-session).
- Variants (3): v0 target 2R; v1 no target, exit 15:55; v2 narrow-CPR gate + 2R. CPR from the prior RTH H/L/C:
  P=(H+L+C)/3, BC=(H+L)/2, TC=2P-BC, width=|TC-BC|; narrow = width <= the 33rd percentile of the prior 20 sessions' RTH CPR widths
  (needs >= 10 prior sessions). Expected ~4/wk (v0/v1), ~1.3/wk (v2).

## Spec 2 `f3_valentini_trend` (auction-market continuation out of balance)
- Prior session's RTH (09:30-16:00) 5m bars -> volume profile, of_lvn.py method (2-pt bins, bar volume spread evenly over the bins
  the bar touched); POC = max bin; 70% value area by expanding from the POC to the larger neighbour; VAL = low edge, VAH = high edge.
- Window: bars opening 09:30-12:00. Acceptance above = two consecutive RTH closes > VAH (bars k-1, k); "breakout bar" = k-1;
  volume gate (v0 on): v[k-1] >= 1.5 x median volume of the 20 bars before k-1 (any session hours). If the gate fails the scan goes on
  to the next pair. Acceptance is decided at the close of bar k.
- After acceptance: hs = highest high from bar k-1 to bar i-1. Signal = first bar i > k with low <= VAH + 0.25 x (hs - VAH) and close > VAH.
- Stop 1 tick below bar i's low; skip the day if that stop is below VAL. Target = prior RTH high if it is >= 1R above c[i], else 2R.
  Exit 15:55. Mirror below VAL (target prior RTH low). 1 a day: whichever side gives the first signal.
- Variants (2): volume gate v0 on, v1 off. Expected ~1-1.5/wk. Tick add-on (pullback delta >= 0) = forward paper only, not tested here.

## Spec 3 `f3_raschke_8020` (80-20 next-day failure)
- Prior RTH day (rth_open/high/low/close from the prior session): bull 80-20 = (open-low)/range <= 0.2 and (close-low)/range >= 0.8
  -> today SHORT setup; bear 80-20 = (high-open)/range <= 0.2 and (high-close)/range >= 0.8 -> today LONG setup.
- Today, bars opening 09:30-11:25: once an RTH bar's high >= prior RTH high + 0.03 x ATR_d (short case), the first later-or-same
  5m close < prior RTH high = signal. Next open entry. Stop 1 tick above today's RTH high so far (through bar i). Mirror for longs.
- Target v0 = prior RTH midpoint (skip if not beyond c[i]); v1 = 2R. Exit 15:55. 1 a day. Expected ~0.3-0.5/wk (below the 2-4 band
  by design; it can only pass via "adds to the portfolio").

## Spec 4 `f3_raschke_anti` (stochastic Anti, 15m)
- 15m bars built from the session's 5m bars by 15-minute bucket (since 18:00). Raw %K(7) = (C - LL7)/(HH7 - LL7) x 100,
  slow %K = SMA4(raw %K), %D = SMA10(slow %K), all on completed 15m bars of the current session.
- Long setup on completed 15m bar j: D[j] > D[j-1] > D[j-2] (rising over the last 3 bars); K[j-3] > K[j-2] > K[j-1] (fell 2 bars) with
  K[j-3] > D[j-3] (falling toward %D from above); K[j] > K[j-1] (hook up). Mirror for shorts.
- Trigger: a 5m bar inside the NEXT 15m bucket (the following 3 bars) that closes above 15m bar j's high -> long next open.
  Stop 1 tick below 15m bar j's low. Signal bar must open 08:00-14:55. Max 2 a day; no new signal until 12 bars (60 min) after one.
- Variants (2): v0 time exit 60 min after entry (no target); v1 1.5R target or 60 min, whichever first. Expected ~3/wk.

## Verdict rule
Factory gates (PICK net>0 PF>=1.2; CHECK net>0 PF>=1.1; REF net>0 PF>=1.05; 1.5-5 trades/wk on CHECK; Holm placebo p<0.05;
no look-ahead; adds to LIT+ATLAS) + owner rule (beats zero in both 2026 halves, not losing on 2021-25, 2-4/wk or adds without
hurting eval pass rates). PASS only if all hold. Spec bugs found by the look-ahead check get fixed and noted (not a new variant).
