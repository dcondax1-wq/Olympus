---
tags:
  - zeus/markets
  - markets/hub
  - hub/orderflow
type: "hub"
hub: "orderflow"
date: "2026-11-26"
---

# Data hub: Order flow

> [!info] Headline
> Wed Nov 25: passive buyers (responsive buying from below value), closed BELOW yesterday's value (VAL 26131.00). Tape patterns: 0 of 9 predict the next hour better than the clock on 38 days of real order flow, so read this as context, not a signal.

> [!success] Proven: 1208 of 2455 right (49%)
> walk-forward calls (tape patterns graded 60 min later + next-session reads), 49% right vs 48% for the naive same-hour / base-rate guess; Confirm half (from 2026-10-29) 49% vs 48%

## What it learned

| Stat | Value | n |
|---|---|---|
| P1 Absorption at a 1h extreme (reversal) | -1.2 pts/60m vs -1.6 same-hour (edge +0.3, 90% CI -10.1..+9.8); hit 48% vs 49%; Disc +4.5 / Conf -7.2; Holm 1.00: no; ~>2000 days to trust | 129 |
| P2 Exhaustion (reversal) | +7.4 pts/60m vs -2.6 same-hour (edge +10.0, 90% CI -8.6..+29.1); hit 53% vs 48%; Disc +15.2 / Conf +5.1; Holm 1.00: hint, as labelled; ~136 days to trust | 74 |
| P3i Initiative beyond value (continuation) | +9.9 pts/60m vs +2.0 same-hour (edge +7.9, 90% CI -3.4..+18.5); hit 55% vs 51%; Disc +2.4 / Conf +11.8; Holm 1.00: hint, as labelled; ~74 days to trust | 327 |
| P3r Responsive beyond value (back to value) | -9.0 pts/60m vs -2.4 same-hour (edge -6.6, 90% CI -16.1..+3.5); hit 46% vs 49%; Disc -6.3 / Conf -7.1; Holm 1.00: hint, the OPPOSITE way; ~85 days to trust | 320 |
| P4 Delta divergence at a sweep (reversal) | -1.9 pts/60m vs -0.7 same-hour (edge -1.2, 90% CI -13.1..+10.4); hit 50% vs 49%; Disc +8.8 / Conf -9.2; Holm 1.00: no; ~>2000 days to trust | 307 |
| P4n Sweep, no divergence (reversal) | +6.3 pts/60m vs -1.9 same-hour (edge +8.3, 90% CI -0.5..+17.3); hit 52% vs 49%; Disc +2.4 / Conf +14.7; Holm 0.98: hint, as labelled; ~45 days to trust | 293 |
| P5 Stacked imbalance (continuation) | -1.5 pts/60m vs +0.2 same-hour (edge -1.8, 90% CI -5.0..+1.3); hit 49% vs 50%; Disc -2.5 / Conf -1.4; Holm 1.00: hint, the OPPOSITE way; ~118 days to trust | 736 |
| P6d CVD diverges from price (reversal) | -39.2 pts/60m vs -2.5 same-hour (edge -36.7, 90% CI -77.8..-0.8); hit 51% vs 49%; Disc +3.8 / Conf -67.7; Holm 0.82: no; ~42 days to trust | 37 |
| P6c CVD confirms price (continuation) | -10.0 pts/60m vs +0.6 same-hour (edge -10.6, 90% CI -23.9..+2.4); hit 42% vs 51%; Disc -12.7 / Conf -5.0; Holm 1.00: hint, the OPPOSITE way; ~59 days to trust | 139 |
| Poor high/low traded through next RTH | 45% vs 45% naive | 20 |
| Prior POC touched next RTH | 38% vs 36% naive | 42 |
| Next RTH closes the way of the prior delta | 33% vs 50% naive | 42 |
| Order-flow data | 53 day files 2026-09-27..2026-11-26 = 43 full RTH sessions (38 signal days after 5 warm-up); quote-rule sides; no depth | 38 |

## Its latest read

- **Session read**: Wed Nov 25 (last full RTH) (newest recorded day with a full 09:30-16:00 session; skipped thin: 2026-11-26)
- **Who was in control**: Passive buyers: price +691 pts on balanced aggression (delta -0.5% of volume), so resting limit orders, not market orders, moved it (responsive buying from below value; RTH 25409.25 -> 26100.50, closed BELOW yesterday's value (VAL 26131.00); RTH delta -4643 lots)
- **Value (POC / VAH / VAL)**: 25127.00 / 25853.75 / 25034.00 (70% of RTH volume traded between VAL and VAH; range 25027.50-26146.25)
- **Absorption sat at**: 25581.25 (sellers absorbed, 05:25), 25485.25 (sellers absorbed, 07:05), 25562.75 (buyers absorbed, 08:20), 25462.00 (sellers absorbed, 08:45) (heavy aggression into a 1h extreme that closed back inside (P1); P1 alone does not predict the next hour (see stats))
- **Unfinished business**: poor low 25027.50 (both sides traded at the extreme tick = an unfinished auction; history: traded through next RTH 45% (n=20) vs 45% for any extreme)
- **Magnet: POC 25127.00**: touched next RTH 38% of the time (n=42) (naive baseline (prior midpoint touched) 36%)
- **Does the delta carry over?**: 33% (n=42): leans the OPPOSITE way (fade it), z -2.2, one of many looks: not proof (how often the next RTH closed the way of the prior RTH delta; coin flip = 50%)
- **Last hour: CVD vs price**: price +83.0 pts, delta -3.0% of volume (DIVERGE) (context only: neither CVD pattern beats the same-hour baseline (P6c leans the opposite way))

_Method: real NQ aggressor flow + footprint (5m), walk-forward thresholds, same-hour baseline, day-block bootstrap, Holm_

_As of 2026-11-26T23:55:00-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
