---
tags:
  - zeus/markets
  - markets/hub
  - hub/orderflow
type: "hub"
hub: "orderflow"
date: "2026-12-21"
---

# Data hub: Order flow

> [!info] Headline
> Mon Dec 21: passive sellers (responsive selling from above value), closed ABOVE yesterday's value (VAH 28136.00). Tape patterns: 0 of 9 predict the next hour better than the clock on 43 days of real order flow, so read this as context, not a signal.

> [!success] Proven: 1367 of 2759 right (50%)
> walk-forward calls (tape patterns graded 60 min later + next-session reads), 50% right vs 47% for the naive same-hour / base-rate guess; Confirm half (from 2026-10-29) 49% vs 48%

## What it learned

| Stat | Value | n |
|---|---|---|
| P1 Absorption at a 1h extreme (reversal) | -0.8 pts/60m vs -0.6 same-hour (edge -0.2, 90% CI -9.7..+8.7); hit 50% vs 50%; Disc +4.5 / Conf -7.1; Holm 1.00: no; ~>2000 days to trust | 146 |
| P2 Exhaustion (reversal) | +7.2 pts/60m vs -1.9 same-hour (edge +9.0, 90% CI -10.7..+27.2); hit 52% vs 49%; Disc +15.2 / Conf +4.1; Holm 1.00: hint, as labelled; ~190 days to trust | 75 |
| P3i Initiative beyond value (continuation) | +10.0 pts/60m vs +1.3 same-hour (edge +8.7, 90% CI -1.1..+18.5); hit 56% vs 50%; Disc +2.4 / Conf +12.7; Holm 1.00: hint, as labelled; ~55 days to trust | 368 |
| P3r Responsive beyond value (back to value) | -8.7 pts/60m vs -1.4 same-hour (edge -7.3, 90% CI -15.9..+2.1); hit 46% vs 49%; Disc -6.3 / Conf -8.8; Holm 1.00: hint, the OPPOSITE way; ~66 days to trust | 362 |
| P4 Delta divergence at a sweep (reversal) | -2.1 pts/60m vs -0.2 same-hour (edge -1.9, 90% CI -12.5..+8.7); hit 50% vs 49%; Disc +8.8 / Conf -9.1; Holm 1.00: no; ~1359 days to trust | 345 |
| P4n Sweep, no divergence (reversal) | +3.3 pts/60m vs -1.3 same-hour (edge +4.6, 90% CI -4.5..+13.3); hit 51% vs 49%; Disc +2.4 / Conf +6.6; Holm 1.00: hint, as labelled; ~161 days to trust | 333 |
| P5 Stacked imbalance (continuation) | -0.7 pts/60m vs +0.2 same-hour (edge -0.9, 90% CI -4.1..+2.0); hit 49% vs 50%; Disc -2.5 / Conf -0.2; Holm 1.00: hint, the OPPOSITE way; ~448 days to trust | 825 |
| P6d CVD diverges from price (reversal) | -39.4 pts/60m vs -1.2 same-hour (edge -38.2, 90% CI -72.3..-10.5); hit 46% vs 49%; Disc +3.8 / Conf -62.6; Holm 0.14: no; ~29 days to trust | 46 |
| P6c CVD confirms price (continuation) | -8.6 pts/60m vs +0.2 same-hour (edge -8.8, 90% CI -21.5..+4.6); hit 44% vs 50%; Disc -12.7 / Conf -3.1; Holm 1.00: hint, the OPPOSITE way; ~95 days to trust | 152 |
| Poor high/low traded through next RTH | 46% vs 46% naive | 24 |
| Prior POC touched next RTH | 40% vs 34% naive | 47 |
| Next RTH closes the way of the prior delta | 36% vs 50% naive | 47 |
| Order-flow data | 58 day files 2026-09-27..2026-12-21 = 48 full RTH sessions (43 signal days after 5 warm-up); quote-rule sides; no depth | 43 |

## Its latest read

- **Session read**: Mon Dec 21 (last full RTH) (newest recorded day with a full 09:30-16:00 session; skipped thin: 2026-11-26)
- **Who was in control**: Passive sellers: price -76 pts on balanced aggression (delta -0.6% of volume), so resting limit orders, not market orders, moved it (responsive selling from above value; RTH 28262.25 -> 28185.75, closed ABOVE yesterday's value (VAH 28136.00); RTH delta -2057 lots)
- **Value (POC / VAH / VAL)**: 28110.00 / 28146.25 / 28029.75 (70% of RTH volume traded between VAL and VAH; range 27972.50-28332.50)
- **Absorption sat at**: 28278.00 (sellers absorbed, 03:25), 28226.75 (sellers absorbed, 07:25), 28027.00 (sellers absorbed, 11:30), 28096.25 (sellers absorbed, 14:00) (heavy aggression into a 1h extreme that closed back inside (P1); P1 alone does not predict the next hour (see stats))
- **Unfinished business**: none (both extremes finished) (both sides traded at the extreme tick = an unfinished auction; history: traded through next RTH 46% (n=24) vs 46% for any extreme)
- **Magnet: POC 28110.00**: touched next RTH 40% of the time (n=47) (naive baseline (prior midpoint touched) 34%)
- **Does the delta carry over?**: 36% (n=47): leans the OPPOSITE way (fade it), z -1.9, one of many looks: not proof (how often the next RTH closed the way of the prior RTH delta; coin flip = 50%)
- **Last hour: CVD vs price**: price +80.5 pts, delta -1.7% of volume (DIVERGE) (context only: neither CVD pattern beats the same-hour baseline (P6c leans the opposite way))

_Method: real NQ aggressor flow + footprint (5m), walk-forward thresholds, same-hour baseline, day-block bootstrap, Holm_

_As of 2026-12-21T23:55:00-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
