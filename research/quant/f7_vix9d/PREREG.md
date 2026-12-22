# F7 with VIX9D as the stand-in for VIX1D (written BEFORE any run, 2026-12-22)

Question: does F7's idea hold before the years F7 was found on (2021-10..2022-12)?

## The one rule (one variant only, no tuning)
F7 exactly as implemented in `../study1221/f7_overnight.py`, with `vix1d_vix` replaced by `vix9d_vix` (VIX9D / VIX close):
- ratio known at the close of D-1; "top third" = (share of the earlier values in the trailing 250 rows below it) >= 2/3, min 60 rows,
  computed on the study's daily frame (starts 2021-10-19, so the first possible trade is about Jan 2022 and 2022 uses less than
  a full trailing year; older VIX9D history is NOT added);
- buy 1 MNQ at the 18:00 ET open that starts day D, stop 0.5 x ATR14, exit at the 09:30 ET open, long only;
- costs: $1.90 round trip + 1 tick each fill, $2 per point (the study's harness).

## Periods
P0 = 2021-10-17..2022-12-31 (the out-of-sample test, includes the 2022 bear market), 2023-2025, 2026 Jan-Jun,
2026 Jul 1-Oct 16, fresh Oct 17-Dec 17 2026. Also each calendar year.

## Reported
Trades, trades/week, PF, net $ per MNQ, $/month at $250 risk a trade (sum of R x 250 / months, as in the study; P0 months =
covered months from the first eligible day), max drawdown $ per MNQ, placebo p (random side / random night, the study's code,
200 runs, seed 7). In 2023-2026: how often the VIX9D and VIX1D versions pick the same nights, and both side by side.

## Verdict for 2021-22 (fixed now)
"Holds" = P0 net > 0 AND PF >= 1.15 (the study's survivor bar). Both placebo p < 0.05 = strong support; otherwise the
result is called weak even if it holds.

## Known limits
VIX9D is not VIX1D. The study already saw VIX9D/VIX's weak whole-day direction link over 2021-25 (which includes 2022),
so P0 is unseen for this overnight trade but not perfectly blind.
