---
tags:
  - zeus/markets
  - markets/hub
  - hub/intermarket
type: "hub"
hub: "intermarket"
date: "2026-12-18"
---

# Data hub: Cross-market and regime

> [!info] Headline
> Monday: expect ROTATION (51%), range about 410 pts; direction lean up 67% (weak). Range forecasts work, regime calls do not beat the naive guess.

> [!success] Proven: 580 of 1065 right (54%)
> range forecast closer than the 20-day average on 580 of 1065 sessions (walk-forward, out-of-sample); regime calls (monthly refit, past only) 52% vs same-as-yesterday 42% / always-rotation 55%; log-loss 0.933 vs 0.949 climatology; range MAE 116.8 vs 132.6 pts (20-day mean), 80% band holds 75%; direction 53% vs 53% always-up

## What it learned

| Stat | Value | n |
|---|---|---|
| VIX up > 10% today | range x1.23, up 61% -> range info | 118 |
| VIX above VIX3M (inverted) | range x1.32, up 63% -> range info | 75 |
| today a shock day | range x1.25, up 59% -> range info | 140 |
| today range > 1.3x its 20-day mean | range x1.17, up 59% -> range info | 272 |
| today range < 0.7x its 20-day mean | range x0.87, up 51% -> range info | 293 |
| NQ beat ES today (ES since 2025-04) | range x0.97, up 53% -> noise | 241 |
| NQ and ES closed opposite ways (ES since 2025-04) | range x1.11, up 40% -> noise | 42 |
| next day Monday | range x0.98, up 61% -> noise | 243 |
| next day Tuesday | range x0.95, up 52% -> range info | 289 |
| next day Thursday | range x1.12, up 46% -> noise | 258 |
| next day month-end (last 2) | range x1.02, up 53% -> noise | 127 |
| next day in OPEX week | range x1.03, up 47% -> noise | 307 |
| next day in roll week | range x1.04, up 52% -> noise | 105 |
| next day in a holiday week | range x0.92, up 53% -> range info | 233 |
| Sweep: both indexes swept | reverses by 16:00 50%, avg -11 pts | 129 |
| Sweep: only NQ swept (ES held) | reverses by 16:00 43%, avg -5 pts | 180 |
| Sweep: only ES swept (NQ held) | reverses by 16:00 51%, avg +11 pts | 158 |
| Range model MAE | 116.8 pts vs 156.3 yesterday-copy, 132.6 20-day mean; 80% band holds 75% | 1065 |
| Regime model | 52% right vs 42% same-as-yesterday, 55% always-rotation | 1065 |
| ES features added (ES era) | regime 55% -> 54%, direction 53% -> 51% | 165 |

## Its latest read

- **Next session**: Monday 2026-12-21 (holiday week) (calendar from the date alone)
- **Regime call**: rotation 51% (trend 46% / rotation 51% / shock 2%; today was trend; type calls do NOT beat always-rotation (52% vs 55%))
- **Expected range**: 410 pts (80%: 255-647) (20-day mean 820 pts; VXN-implied 1-sigma move 417 pts)
- **Direction**: lean up 67% (model P(up) 67% vs base 54%; out-of-sample hit 53% vs 53% always-up: no real edge)
- **VIX**: 17.39 (15-20), -14.7% today (VIX/VIX3M 0.86; VXN-VIX 6.1)
- **NQ vs ES**: NQ led ES by 0.38% (5-day NQ ahead 2.42%; NQ/ES ratio 20-day rising)
- **SMT today**: high: ES only (first sweep of the prior session's high / low; 'only one swept' = SMT)
- **Gap odds**: small gap fills 83%, large 35% (09:30 open vs prior 16:00 close, sized by the 20-day range; fill = touches the prior close in RTH)

_Method: regime = trend (|C-O|/range >= 0.55) / rotation / shock (range >= 1.6x 20-day mean); numpy softmax + ridge on 19 facts at the prior close, refit monthly on the past only; signals judged by same sign in 2021-25 + both 2026 halves and Holm p < 0.05 over all 58 tests_

_As of 2026-12-18T17:00:00 ET._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
