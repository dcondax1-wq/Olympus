---
tags:
  - zeus/markets
  - markets/hub
  - hub/orderflow
type: "hub"
hub: "orderflow"
date: "2026-12-23"
---

# Data hub: Order flow

> [!info] Headline
> Wed Dec 23: aggressive buyers (initiative buying), closed ABOVE yesterday's value (VAH 27810.75). Tape patterns: 0 of 9 predict the next hour better than the clock on 45 days of real order flow, so read this as context, not a signal.

> [!success] Proven: 1438 of 2898 right (50%)
> walk-forward calls (tape patterns graded 60 min later + next-session reads), 50% right vs 47% for the naive same-hour / base-rate guess; Confirm half (from 2026-10-29) 50% vs 48%

## What it learned

| Stat | Value | n |
|---|---|---|
| P1 Absorption at a 1h extreme (reversal) | -2.1 pts/60m vs -0.5 same-hour (edge -1.6, 90% CI -10.7..+7.2); hit 49% vs 50%; Disc +4.5 / Conf -8.4; Holm 1.00: no; ~1405 days to trust | 154 |
| P2 Exhaustion (reversal) | +7.2 pts/60m vs -1.9 same-hour (edge +9.1, 90% CI -9.6..+25.8); hit 52% vs 49%; Disc +15.2 / Conf +4.8; Holm 1.00: hint, as labelled; ~173 days to trust | 77 |
| P3i Initiative beyond value (continuation) | +9.4 pts/60m vs +1.1 same-hour (edge +8.4, 90% CI -1.2..+17.9); hit 56% vs 50%; Disc +2.4 / Conf +11.9; Holm 1.00: hint, as labelled; ~58 days to trust | 391 |
| P3r Responsive beyond value (back to value) | -8.8 pts/60m vs -1.3 same-hour (edge -7.5, 90% CI -16.0..+0.9); hit 45% vs 49%; Disc -6.3 / Conf -9.1; Holm 1.00: hint, the OPPOSITE way; ~58 days to trust | 383 |
| P4 Delta divergence at a sweep (reversal) | -1.6 pts/60m vs -0.1 same-hour (edge -1.6, 90% CI -12.1..+8.3); hit 50% vs 49%; Disc +8.8 / Conf -7.7; Holm 1.00: no; ~1889 days to trust | 363 |
| P4n Sweep, no divergence (reversal) | +3.0 pts/60m vs -1.0 same-hour (edge +4.1, 90% CI -4.7..+12.7); hit 51% vs 49%; Disc +2.4 / Conf +5.6; Holm 1.00: hint, as labelled; ~206 days to trust | 348 |
| P5 Stacked imbalance (continuation) | -0.1 pts/60m vs +0.2 same-hour (edge -0.3, 90% CI -3.3..+2.7); hit 50% vs 50%; Disc -2.5 / Conf +0.8; Holm 1.00: no; ~>2000 days to trust | 861 |
| P6d CVD diverges from price (reversal) | -33.4 pts/60m vs -1.4 same-hour (edge -32.0, 90% CI -66.7..-2.3); hit 47% vs 49%; Disc +3.8 / Conf -50.4; Holm 0.67: no; ~46 days to trust | 49 |
| P6c CVD confirms price (continuation) | -7.9 pts/60m vs -0.1 same-hour (edge -7.8, 90% CI -19.9..+4.6); hit 44% vs 50%; Disc -12.7 / Conf -1.2; Holm 1.00: hint, the OPPOSITE way; ~111 days to trust | 159 |
| Poor high/low traded through next RTH | 46% vs 46% naive | 26 |
| Prior POC touched next RTH | 41% vs 35% naive | 49 |
| Next RTH closes the way of the prior delta | 39% vs 50% naive | 49 |
| Order-flow data | 60 day files 2026-09-27..2026-12-23 = 50 full RTH sessions (45 signal days after 5 warm-up); quote-rule sides; no depth | 45 |

## Its latest read

- **Session read**: Wed Dec 23 (last full RTH) (newest recorded day with a full 09:30-16:00 session; skipped thin: 2026-11-26)
- **Who was in control**: Aggressive buyers: delta +2.0% of volume, price +306 pts (initiative buying; RTH 27768.25 -> 28074.50, closed ABOVE yesterday's value (VAH 27810.75); RTH delta +4743 lots)
- **Value (POC / VAH / VAL)**: 27900.00 / 28017.75 / 27847.75 (70% of RTH volume traded between VAL and VAH; range 27701.00-28077.00)
- **Absorption sat at**: 27822.50 (buyers absorbed, 02:25), 27832.75 (buyers absorbed, 08:05), 27956.50 (buyers absorbed, 12:20) (heavy aggression into a 1h extreme that closed back inside (P1); P1 alone does not predict the next hour (see stats))
- **Unfinished business**: poor high 28077.00, poor low 27701.00 (both sides traded at the extreme tick = an unfinished auction; history: traded through next RTH 46% (n=26) vs 46% for any extreme)
- **Magnet: POC 27900.00**: touched next RTH 41% of the time (n=49) (naive baseline (prior midpoint touched) 35%)
- **Does the delta carry over?**: 39% (n=49): no better than a coin flip (how often the next RTH closed the way of the prior RTH delta; coin flip = 50%)
- **Last hour: CVD vs price**: price +36.5 pts, delta -0.3% of volume (DIVERGE) (context only: neither CVD pattern beats the same-hour baseline (P6c leans the opposite way))

_Method: real NQ aggressor flow + footprint (5m), walk-forward thresholds, same-hour baseline, day-block bootstrap, Holm_

_As of 2026-12-23T15:10:00-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
