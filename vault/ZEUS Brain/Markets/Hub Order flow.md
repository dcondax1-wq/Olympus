---
tags:
  - zeus/markets
  - markets/hub
  - hub/orderflow
type: "hub"
hub: "orderflow"
date: "2026-12-22"
---

# Data hub: Order flow

> [!info] Headline
> Tue Dec 22: passive sellers (initiative selling), closed BELOW yesterday's value (VAL 28029.75). Tape patterns: 0 of 9 predict the next hour better than the clock on 44 days of real order flow, so read this as context, not a signal.

> [!success] Proven: 1398 of 2834 right (49%)
> walk-forward calls (tape patterns graded 60 min later + next-session reads), 49% right vs 47% for the naive same-hour / base-rate guess; Confirm half (from 2026-10-29) 49% vs 48%

## What it learned

| Stat | Value | n |
|---|---|---|
| P1 Absorption at a 1h extreme (reversal) | -2.0 pts/60m vs -0.4 same-hour (edge -1.6, 90% CI -10.9..+7.5); hit 49% vs 50%; Disc +4.5 / Conf -9.2; Holm 1.00: no; ~1412 days to trust | 151 |
| P2 Exhaustion (reversal) | +6.9 pts/60m vs -1.9 same-hour (edge +8.8, 90% CI -9.5..+27.1); hit 51% vs 49%; Disc +15.2 / Conf +4.1; Holm 1.00: hint, as labelled; ~192 days to trust | 76 |
| P3i Initiative beyond value (continuation) | +9.7 pts/60m vs +1.4 same-hour (edge +8.3, 90% CI -1.7..+18.2); hit 56% vs 51%; Disc +2.4 / Conf +11.6; Holm 1.00: hint, as labelled; ~64 days to trust | 380 |
| P3r Responsive beyond value (back to value) | -8.9 pts/60m vs -1.6 same-hour (edge -7.3, 90% CI -16.1..+1.6); hit 45% vs 49%; Disc -6.3 / Conf -8.6; Holm 1.00: hint, the OPPOSITE way; ~65 days to trust | 374 |
| P4 Delta divergence at a sweep (reversal) | -1.6 pts/60m vs -0.2 same-hour (edge -1.4, 90% CI -12.3..+8.7); hit 50% vs 49%; Disc +8.8 / Conf -7.8; Holm 1.00: no; ~>2000 days to trust | 355 |
| P4n Sweep, no divergence (reversal) | +2.8 pts/60m vs -1.2 same-hour (edge +4.0, 90% CI -4.8..+12.8); hit 51% vs 49%; Disc +2.4 / Conf +5.5; Holm 1.00: hint, as labelled; ~217 days to trust | 340 |
| P5 Stacked imbalance (continuation) | -0.6 pts/60m vs +0.2 same-hour (edge -0.8, 90% CI -3.9..+1.9); hit 49% vs 50%; Disc -2.5 / Conf -0.1; Holm 1.00: hint, the OPPOSITE way; ~525 days to trust | 845 |
| P6d CVD diverges from price (reversal) | -39.9 pts/60m vs -1.4 same-hour (edge -38.5, 90% CI -71.8..-11.1); hit 45% vs 49%; Disc +3.8 / Conf -62.2; Holm 0.09: no; ~28 days to trust | 47 |
| P6c CVD confirms price (continuation) | -8.0 pts/60m vs -0.0 same-hour (edge -8.0, 90% CI -20.0..+4.4); hit 44% vs 50%; Disc -12.7 / Conf -1.5; Holm 1.00: hint, the OPPOSITE way; ~105 days to trust | 157 |
| Poor high/low traded through next RTH | 46% vs 46% naive | 24 |
| Prior POC touched next RTH | 40% vs 33% naive | 48 |
| Next RTH closes the way of the prior delta | 38% vs 50% naive | 48 |
| Order-flow data | 59 day files 2026-09-27..2026-12-22 = 49 full RTH sessions (44 signal days after 5 warm-up); quote-rule sides; no depth | 44 |

## Its latest read

- **Session read**: Tue Dec 22 (last full RTH) (newest recorded day with a full 09:30-16:00 session; skipped thin: 2026-11-26)
- **Who was in control**: Passive sellers: price -36 pts on balanced aggression (delta +1.1% of volume), so resting limit orders, not market orders, moved it (initiative selling; RTH 27858.50 -> 27823.00, closed BELOW yesterday's value (VAL 28029.75); RTH delta +4011 lots)
- **Value (POC / VAH / VAL)**: 27750.00 / 27810.75 / 27681.75 (70% of RTH volume traded between VAL and VAH; range 27577.75-27861.50)
- **Absorption sat at**: 27892.25 (sellers absorbed, 03:45), 27843.25 (sellers absorbed, 05:15), 27827.25 (sellers absorbed, 06:55), 27673.25 (buyers absorbed, 13:15) (heavy aggression into a 1h extreme that closed back inside (P1); P1 alone does not predict the next hour (see stats))
- **Unfinished business**: poor high 27861.50, poor low 27577.75 (both sides traded at the extreme tick = an unfinished auction; history: traded through next RTH 46% (n=24) vs 46% for any extreme)
- **Magnet: POC 27750.00**: touched next RTH 40% of the time (n=48) (naive baseline (prior midpoint touched) 33%)
- **Does the delta carry over?**: 38% (n=48): leans the OPPOSITE way (fade it), z -1.7, one of many looks: not proof (how often the next RTH closed the way of the prior RTH delta; coin flip = 50%)
- **Last hour: CVD vs price**: price +88.5 pts, delta +0.2% of volume (agree) (context only: neither CVD pattern beats the same-hour baseline (P6c leans the opposite way))

_Method: real NQ aggressor flow + footprint (5m), walk-forward thresholds, same-hour baseline, day-block bootstrap, Holm_

_As of 2026-12-22T23:55:00-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
