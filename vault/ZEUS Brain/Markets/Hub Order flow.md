---
tags:
  - zeus/markets
  - markets/hub
  - hub/orderflow
type: "hub"
hub: "orderflow"
date: "2026-12-16"
---

# Data hub: Order flow

> [!info] Headline
> Wed Dec 16: passive buyers (initiative buying), closed ABOVE yesterday's value (VAH 26375.25). Tape patterns: 0 of 9 predict the next hour better than the clock on 41 days of real order flow, so read this as context, not a signal.

> [!success] Proven: 1289 of 2618 right (49%)
> walk-forward calls (tape patterns graded 60 min later + next-session reads), 49% right vs 47% for the naive same-hour / base-rate guess; Confirm half (from 2026-10-29) 49% vs 48%

## What it learned

| Stat | Value | n |
|---|---|---|
| P1 Absorption at a 1h extreme (reversal) | -1.4 pts/60m vs -0.7 same-hour (edge -0.7, 90% CI -11.2..+8.6); hit 48% vs 50%; Disc +4.5 / Conf -9.2; Holm 1.00: no; ~>2000 days to trust | 136 |
| P2 Exhaustion (reversal) | +7.2 pts/60m vs -2.2 same-hour (edge +9.4, 90% CI -10.1..+27.3); hit 52% vs 49%; Disc +15.2 / Conf +4.6; Holm 1.00: hint, as labelled; ~165 days to trust | 75 |
| P3i Initiative beyond value (continuation) | +9.0 pts/60m vs +1.8 same-hour (edge +7.2, 90% CI -2.7..+16.8); hit 55% vs 51%; Disc +2.4 / Conf +10.3; Holm 1.00: hint, as labelled; ~76 days to trust | 348 |
| P3r Responsive beyond value (back to value) | -8.3 pts/60m vs -2.1 same-hour (edge -6.2, 90% CI -14.8..+3.5); hit 46% vs 49%; Disc -6.3 / Conf -6.5; Holm 1.00: hint, the OPPOSITE way; ~91 days to trust | 342 |
| P4 Delta divergence at a sweep (reversal) | -3.1 pts/60m vs -0.6 same-hour (edge -2.6, 90% CI -13.3..+7.8); hit 50% vs 49%; Disc +8.8 / Conf -10.6; Holm 1.00: no; ~685 days to trust | 328 |
| P4n Sweep, no divergence (reversal) | +3.4 pts/60m vs -1.8 same-hour (edge +5.2, 90% CI -4.3..+13.8); hit 51% vs 49%; Disc +2.4 / Conf +8.5; Holm 1.00: hint, as labelled; ~126 days to trust | 312 |
| P5 Stacked imbalance (continuation) | -0.6 pts/60m vs +0.3 same-hour (edge -0.9, 90% CI -4.2..+2.2); hit 49% vs 50%; Disc -2.5 / Conf -0.2; Holm 1.00: hint, the OPPOSITE way; ~463 days to trust | 787 |
| P6d CVD diverges from price (reversal) | -40.5 pts/60m vs -2.6 same-hour (edge -37.9, 90% CI -73.7..-8.5); hit 46% vs 48%; Disc +3.8 / Conf -63.6; Holm 0.23: no; ~31 days to trust | 43 |
| P6c CVD confirms price (continuation) | -8.4 pts/60m vs +0.2 same-hour (edge -8.7, 90% CI -20.8..+4.7); hit 44% vs 50%; Disc -12.7 / Conf -2.3; Holm 1.00: hint, the OPPOSITE way; ~90 days to trust | 146 |
| Poor high/low traded through next RTH | 46% vs 46% naive | 22 |
| Prior POC touched next RTH | 40% vs 36% naive | 45 |
| Next RTH closes the way of the prior delta | 36% vs 50% naive | 45 |
| Order-flow data | 56 day files 2026-09-27..2026-12-16 = 46 full RTH sessions (41 signal days after 5 warm-up); quote-rule sides; no depth | 41 |

## Its latest read

- **Session read**: Wed Dec 16 (last full RTH) (newest recorded day with a full 09:30-16:00 session; skipped thin: 2026-11-26)
- **Who was in control**: Passive buyers: price +124 pts on balanced aggression (delta -0.9% of volume), so resting limit orders, not market orders, moved it (initiative buying; RTH 26376.00 -> 26500.25, closed ABOVE yesterday's value (VAH 26375.25); RTH delta -4355 lots)
- **Value (POC / VAH / VAL)**: 26400.00 / 26420.25 / 26071.50 (70% of RTH volume traded between VAL and VAH; range 26062.00-26646.25)
- **Absorption sat at**: 26307.75 (buyers absorbed, 06:40), 26374.50 (buyers absorbed, 07:40), 26396.50 (buyers absorbed, 09:15) (heavy aggression into a 1h extreme that closed back inside (P1); P1 alone does not predict the next hour (see stats))
- **Unfinished business**: poor high 26646.25, poor low 26062.00 (both sides traded at the extreme tick = an unfinished auction; history: traded through next RTH 46% (n=22) vs 46% for any extreme)
- **Magnet: POC 26400.00**: touched next RTH 40% of the time (n=45) (naive baseline (prior midpoint touched) 36%)
- **Does the delta carry over?**: 36% (n=45): leans the OPPOSITE way (fade it), z -1.9, one of many looks: not proof (how often the next RTH closed the way of the prior RTH delta; coin flip = 50%)
- **Last hour: CVD vs price**: price -79.2 pts, delta -2.7% of volume (agree) (context only: neither CVD pattern beats the same-hour baseline (P6c leans the opposite way))

_Method: real NQ aggressor flow + footprint (5m), walk-forward thresholds, same-hour baseline, day-block bootstrap, Holm_

_As of 2026-12-16T23:55:00-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
