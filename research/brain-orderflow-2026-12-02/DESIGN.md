# Order-flow brain: descriptive pattern study (pre-registered 2026-12-02, before any number was computed)

Lane `orderflow` of team "Market Brain". DESCRIPTIVE market reading only: no entry/exit filter on LIT or ATLAS (those were
rejected 0/22 today, research/ofsignals-2026-12-02). Nothing here trades or touches a live file.

## Data
`python tools/of_backfill.py --restore-only` -> data/pc_days/<day>/of (engine.ofsum.read): 5-minute bars with aggressor
buy/sell volume (quote-rule sides) + a per-bar footprint (buy/sell volume at every tick). Signal days = weekdays with >= 60
RTH bars; Sunday-evening files only feed the overnight. First 5 full weekdays = warm-up (no signal, they only seed the
walk-forward thresholds). Discovery = signal days up to 2026-10-28, Confirm = 2026-10-29 on.

## Walk-forward rule
Every threshold is a quantile of the SAME feature over the bars of PRIOR signal days only (expanding window). A bar's
features use only bars up to and including it. Forecast reference price = that bar's close (the next bar's open is the
first fill a reader could get).

## Signal window and cooldown
Signal bars 02:00-14:55 ET (London + New York; 60 minutes forward always inside the day). After a call, the same pattern in
the same direction is not called again for 12 bars (60 min).

## Features (bar i)
dr = (buy - sell) / vol; rv = vol / median vol of the same 5-min slot on up to 10 prior days; hi12 / lo12 = highest high /
lowest low of bars i-12..i-1 (continuous, no gap); rng12 = mean (h - l) of bars i-12..i-1.

## Patterns (d = called direction; + = long)
- P1 ABSORPTION at a 1h extreme: h > hi12, dr >= q80(dr), close <= hi12 (heavy buying, no progress) -> d = -1. Mirror at
  lo12 with dr <= q20 -> d = +1.
- P2 EXHAUSTION: rv >= q90(rv), h > hi12, dr < 0 while sum(delta of bars i-3..i-1) > 0 (volume spike + delta flips at the
  high) -> d = -1. Mirror -> +1.
- P3 INITIATIVE vs RESPONSIVE vs the prior RTH value area (70 % of prior RTH footprint volume around its POC):
  P3i initiative: c > VAH and dr >= q60 -> +1 (continuation); c < VAL and dr <= q40 -> -1.
  P3r responsive: c > VAH and dr <= q40 -> -1 (back to value); c < VAL and dr >= q60 -> +1.
- P4 DELTA DIVERGENCE at a LIT-style sweep: l < lo12 and c > lo12 (took the 1h low, closed back in) and dr > 0 -> +1.
  Mirror at hi12 with dr < 0 -> -1. P4n = the same sweeps WITHOUT the divergence (dr <= 0 at a low sweep), also called in the
  reversal direction: the natural control.
- P5 STACKED IMBALANCE: >= 3 consecutive prices with buy[k] >= 3 x sell[k-1] and buy[k] >= 5 lots -> +1 (continuation);
  sells: sell[k] >= 3 x buy[k+1] and sell[k] >= 5 -> -1. Both sides -> no call.
- P6 CVD vs PRICE over 12 bars: dp = c_i - c_{i-12}, dcvd = sum delta i-11..i, cr = dcvd / vol of those bars.
  P6d divergence: |dp| >= q60(|dp|) and sign(dcvd) = -sign(dp) and |cr| >= 0.02 -> d = -sign(dp) (reversal).
  P6c confirmation: |dp| >= q60(|dp|) and sign(cr) = sign(dp) and |cr| >= q80(|cr|) -> d = sign(dp) (continuation).

## Outcomes (per call)
f15 = d x (c_{i+3} - c_i), f60 = d x (c_{i+12} - c_i) in NQ points; hit = f60 > 0; race = +-2 x rng12 from c_i within 12
bars, first touch wins, a bar touching both = loss (5m bars cannot order them).
Baseline "same time, no pattern": every eligible non-call bar in the same ET clock hour, signed by the call's d (the drift
of that hour). Edge = mean f60 (calls) - baseline. 90 % CI and p by a day-block bootstrap (2000 draws, seed 7).
Verdict: PREDICTS = 90 % CI of the edge excludes 0 AND same sign in Discovery and Confirm AND Holm p < 0.10 over the 9
pattern rows (P1, P2, P3i, P3r, P4, P4n, P5, P6d, P6c); HINT = same sign both halves, CI includes 0; NO = otherwise;
TOO FEW = < 30 calls. Days needed: days_now x (CI half-width / |edge|)^2 (CI half-width shrinks as 1/sqrt(days)).

## Next-session reads (scored by grade_orderflow on the following day)
N1 poor high / poor low = the RTH extreme's top (bottom) tick traded BOTH sides (buy >= 1 and sell >= 1 lot at that tick):
"unfinished", forecast = revisited (traded through) during the next RTH. N2 the prior RTH POC is touched in the next RTH.
N3 control: next RTH close-minus-open has the sign of this RTH's delta. Each with its walk-forward hit rate and a naive
baseline (N1: any RTH extreme revisited; N2: the prior RTH range midpoint touched; N3: 50 %).

Addendum 2026-12-02 (before any number): N2 baseline simplified to the prior RTH midpoint (same touch rule).
