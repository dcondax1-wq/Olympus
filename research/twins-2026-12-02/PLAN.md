# Twins (analog memory) study: analysis plan (written before any analog number was computed)

Question: does "what happened to the k most similar PAST trades" rank a new LIT / ATLAS trade out-of-sample?
Research only: nothing live changes. Data: `trades.json` (collect.py; LIT 638, ATLAS 1,425 = EMA 651 + MD 394 + SR 380,
2021-10 .. 2026-11-30, costs in, R = net points / risk). Futures bars only (`data/NQ_5m.csv`, `VIX_1d.csv`,
`data/news/events.csv` = scheduled high-impact US events, known in advance).

Features (all known at the entry bar; only bars that CLOSED at or before entry): hours since 18:00 ET, direction,
weekday, ATR regime (14-day / 100-day mean daily range, prior days only), stop in 5m ATR, stop in daily ATR, room to the
prior-day extreme ahead / behind (daily ATR, direction-aware), position inside the day's range so far, day range used so
far, distance from the day's VWAP so far, 1h and 4h move (direction-aware), prior-day VIX close, high-impact event day,
prior-day range and close location. ATLAS adds the member (EMA / MD / SR) one-hot.

Engine (fixed before results): same bot only, pool = trades whose EXIT time is before the signal's entry time (no
overlap), z-score with the pool's own mean / sd, Euclidean, k = 30, plain mean. Pool must hold >= 60 trades.
Outputs: mean R ("analog expected R"), win % (R > 0), target %, MAE / MFE quartiles, median minutes.

Tests (per bot, spans 2021-25 / Jan-Jun 2026 / Jul-Nov 2026):
1. Spearman(analog expected R, realised R); one-sided permutation p (5,000 shuffles). Holm over the 6 (bot x span).
2. Top vs bottom tercile of analog expected R: mean R, net $ per month at a flat $500 risk per trade.
   Terciles are cut on PAST predictions only (expanding), so this is a tradeable rule.
3. Calibration of analog win %: Brier vs the naive base rate (past win % of the same bot).
"Ranks" = Spearman > 0 in all 3 spans for that bot AND Holm p < 0.05 in at least two of them. Anything else = it does
not rank, and the hub must say so. k = 15 / 50 are reported as sensitivity only, never picked.
