# Twins (analog memory) for LIT and ATLAS: RESULT

**Verdict: it does NOT rank trades. LIT: no. ATLAS: no.** Plan fixed before any number (`PLAN.md`, commit 92898c2c).
So there is no size / skip DESIGN.md: there is nothing to size on. Paper research only; nothing live changed.

## What was built
- `collect.py`: every LIT (638) and ATLAS (1,425: EMA 651, MACD 394, S/R 380) backtest trade 2021-10 .. 2026-11-30 from the
  identity-checked live simulators (research/learned-exit-2026-12-01), costs in, R = net points / risk.
- `tools/hubs/twins.py`: 17 entry-time features per trade (time since 18:00 ET, side, weekday, ATR regime, stop in 5m / daily
  ATR, room to the prior-day high / low ahead and behind, place in today's range so far, range used so far, distance to today's
  VWAP, 1h / 4h move, prior-day VIX, high-impact event day, prior-day range and close; ATLAS + member). Only bars closed at or
  before entry (test b cuts the bar file at entry: identical features). `twins_for(signal)` = 30 nearest past trades of the same
  bot that had already EXITED before the signal -> win %, mean R, target %, MAE / MFE quartiles, minutes to target / stop.
- `evaluate.py` -> `result.json`: the walk-forward test.

## Results (walk-forward, every call from trades closed before it; $ at a flat $500 risk per trade)
| bot / span | calls | rank corr | Holm p | top third by twin R | bottom third | all trades |
|---|---:|---:|---:|---|---|---:|
| LIT 2021-25 | 410 | -0.09 | 1.00 | -0.31R, -$297/mo (76) | -0.02R, -$34/mo (172) | -$121/mo |
| LIT Jan-Jun 2026 | 80 | -0.06 | 1.00 | +0.29R, $675/mo (28) | +0.66R, $1,051/mo (19) | $5,640/mo |
| LIT Jul-Nov 2026 | 47 | +0.13 | 0.95 | +0.80R, $2,147/mo (27) | +0.71R, $634/mo (9) | $2,557/mo |
| ATLAS 2021-25 | 1,062 | +0.05 | 0.27 | +0.02R, $86/mo (345) | -0.24R, -$967/mo (362) | -$1,552/mo |
| ATLAS Jan-Jun 2026 | 118 | -0.02 | 1.00 | +0.70R, $2,859/mo (49) | +1.01R, $2,434/mo (29) | $8,997/mo |
| ATLAS Jul-Nov 2026 | 80 | -0.04 | 1.00 | +0.63R, $2,088/mo (33) | +1.00R, $1,894/mo (19) | $3,883/mo |
Terciles are cut on past calls only. The pass rule (positive in all 3 spans, Holm < 0.05 in 2) fails for both bots.
- Win-% calibration (Brier, lower = better): LIT twins 0.257 / 0.253 / 0.265 vs naive past win rate 0.252 / 0.246 / 0.254:
  **worse than naive**. ATLAS twins 0.145 / 0.243 / 0.222 vs 0.154 / 0.254 / 0.233: a little better, but that comes from
  the member one-hot (MACD and EMA win far less often than S/R), not from the setup context.
- Target-% twins vs result: rank corr -0.10 / -0.14 / +0.13 (LIT), +0.10 / +0.10 / -0.01 (ATLAS). No.
- "Better / worse than a typical trade" calls in 2026: right 152 of 325 (47%). Always saying "worse" was right 219 of 325
  (67%), because most trades end below the average and a few big winners lift it.
- Sensitivity (not picked): k = 15 and k = 50 give the same picture (LIT -0.02..+0.17, ATLAS -0.09..+0.09).

## Plain words
The memory works as memory: for any signal it finds the 30 past trades most like it and tells you how they went. But
"trades that looked like this" did not do better or worse than average in a way that repeats. The money in both bots comes
from rare 5-8R runners, and the runners do not cluster in any context we can see at entry (the same lesson as the 60 DOL
variants, learned exits and order-flow filters). Show the twins as context in the thought log; never skip or size on them.

## Lead for later (post-hoc, NOT tested, do not act)
Inside ATLAS S/R alone, the twin call ranked 2021-25 (rank corr +0.28, 284 trades) and Jul-Nov 2026 (+0.54, 22) but not
Jan-Jun 2026 (-0.13, 29). It was found after the plan, so it is a hypothesis only. A fresh pre-registered test needs more
2026 S/R trades (at ~1 a week that is months away).
