---
tags:
  - zeus/markets
  - markets/hub
  - hub/intermarket
type: "hub"
hub: "intermarket"
date: "2026-12-23"
---

# Data hub: Cross-market and regime

> [!info] Headline
> Thursday: expect ROTATION (57%), range about 424 pts; direction is a coin flip. Range forecasts work, regime calls do not beat the naive guess.

> [!success] Proven: 582 of 1068 right (54%)
> range forecast closer than the 20-day average on 582 of 1068 sessions (walk-forward, out-of-sample); regime calls (monthly refit, past only) 52% vs same-as-yesterday 42% / always-rotation 56%; log-loss 0.932 vs 0.948 climatology; range MAE 116.8 vs 132.9 pts (20-day mean), 80% band holds 75%; direction 53% vs 54% always-up

## What it learned

| Stat | Value | n |
|---|---|---|
| VIX up > 10% today | range x1.23, up 61% -> range info | 118 |
| VIX above VIX3M (inverted) | range x1.32, up 63% -> range info | 75 |
| today a shock day | range x1.25, up 59% -> range info | 140 |
| today range > 1.3x its 20-day mean | range x1.17, up 59% -> range info | 272 |
| today range < 0.7x its 20-day mean | range x0.87, up 51% -> range info | 294 |
| NQ beat ES today (ES since 2025-04) | range x0.96, up 53% -> noise | 242 |
| NQ and ES closed opposite ways (ES since 2025-04) | range x1.11, up 40% -> noise | 42 |
| next day Monday | range x0.98, up 61% -> noise | 244 |
| next day Tuesday | range x0.95, up 52% -> range info | 290 |
| next day Thursday | range x1.12, up 46% -> noise | 258 |
| next day month-end (last 2) | range x1.02, up 53% -> noise | 127 |
| next day in OPEX week | range x1.03, up 47% -> noise | 307 |
| next day in roll week | range x1.04, up 52% -> noise | 105 |
| next day in a holiday week | range x0.91, up 53% -> range info | 236 |
| Sweep: both indexes swept | reverses by 16:00 50%, avg -11 pts | 130 |
| Sweep: only NQ swept (ES held) | reverses by 16:00 42%, avg -6 pts | 181 |
| Sweep: only ES swept (NQ held) | reverses by 16:00 51%, avg +11 pts | 158 |
| Range model MAE | 116.8 pts vs 156.7 yesterday-copy, 132.9 20-day mean; 80% band holds 75% | 1068 |
| Regime model | 52% right vs 42% same-as-yesterday, 56% always-rotation | 1068 |
| ES features added (ES era) | regime 55% -> 55%, direction 54% -> 52% | 168 |

## Its latest read

- **Next session**: Thursday 2026-12-24 (holiday week, early close) (calendar from the date alone)
- **Regime call**: rotation 57% (trend 39% / rotation 57% / shock 4%; today was rotation; type calls do NOT beat always-rotation (52% vs 56%))
- **Expected range**: 424 pts (80%: 264-669) (20-day mean 694 pts; VXN-implied 1-sigma move 373 pts)
- **Direction**: coin flip (the model says 47% up, a normal day is 54%; on days it had not seen it was right 53% of the time, always saying up 54%: no real edge)
- **VIX**: 15.68 (15-20), -9.6% today (VIX/VIX3M 0.82; VXN-VIX 5.4)
- **NQ vs ES**: NQ led ES by 0.20% (5-day NQ ahead 0.22%; NQ/ES ratio 20-day rising)
- **SMT today**: none (first sweep of the prior session's high / low; 'only one swept' = SMT)
- **Gap odds**: small gap fills 83%, large 35% (09:30 open vs prior 16:00 close, sized by the 20-day range; fill = touches the prior close in RTH)

_Method: regime = trend (|C-O|/range >= 0.55) / rotation / shock (range >= 1.6x 20-day mean); numpy softmax + ridge on 19 facts at the prior close, refit monthly on the past only; signals judged by same sign in 2021-25 + both 2026 halves and Holm p < 0.05 over all 58 tests_

_As of 2026-12-23T17:00:00 ET._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
