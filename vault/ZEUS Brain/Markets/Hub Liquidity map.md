---
tags:
  - zeus/markets
  - markets/hub
  - hub/liquidity
type: "hub"
hub: "liquidity"
date: "2026-12-23"
---

# Data hub: Liquidity map

## Touch odds per wall kind

| Wall kind | Seen | Touched | Distance alone says | Rejected on first touch |
|---|---|---|---|---|
| D_POC | 1063 | 77% | 75% | 48% |
| D_VAH | 1066 | 72% | 71% | 46% |
| D_VAL | 1066 | 66% | 67% | 44% |
| W_POC | 1000 | 31% | 32% | 42% |
| W_VAH | 985 | 34% | 36% | 44% |
| W_VAL | 943 | 31% | 30% | 47% |
| C_POC | 880 | 31% | 32% | 45% |
| C_VAH | 899 | 27% | 30% | 51% |
| C_VAL | 754 | 26% | 25% | 45% |
| HVN | 3061 | 52% | 53% | 45% |
| LVN | 1377 | 31% | 31% | 47% |
| NPOC | 1332 | 15% | 16% | 49% |
| VWAP | 1068 | 74% | 73% | 48% |
| VWAP_P1 | 1063 | 74% | 72% | 48% |
| VWAP_M1 | 1065 | 66% | 68% | 45% |
| VWAP_P2 | 1064 | 63% | 61% | 48% |
| VWAP_M2 | 1067 | 55% | 56% | 42% |
| AVWAP_W | 1063 | 53% | 53% | 45% |
| AVWAP_S | 1056 | 67% | 67% | 48% |
| IBH | 1066 | 58% | 59% | 41% |
| IBL | 1066 | 55% | 54% | 44% |
| RTHH | 1048 | 60% | 60% | 43% |
| RTHL | 1065 | 52% | 53% | 40% |
| SP | 204 | 55% | 60% | 60% |
| SETTLE | 1030 | 89% | 89% | 45% |
| EQH | 941 | 40% | 36% | 37% |
| EQL | 956 | 39% | 36% | 45% |
| PDH | 1045 | 55% | 54% | 45% |
| PDL | 1058 | 44% | 45% | 41% |
| PWH | 514 | 15% | 18% | 43% |
| PWL | 530 | 13% | 11% | 39% |
| FVG1H | 2492 | 39% | 41% | 49% |
| FVG4H | 972 | 23% | 26% | 46% |
| SWH | 1901 | 22% | 24% | 42% |
| SWL | 2637 | 19% | 18% | 39% |
| RND | 4276 | 78% | 78% | 46% |

> [!info] Headline
> Dealers lean lower: 27,882.75 (4h fair-value gap) is the most likely visit at 49%, 28,283 the other way at 48%. Distance and volatility decide it, not the level type. No level reliably stops price: first touches reject about 45% of the time.

> [!success] Proven: 696 of 1069 right (65%)
> Out of sample (walk-forward, monthly refit since 2022-11): the named draw level was reached 696 of 1069 sessions (65%; the model said 65% on average). The distance-only pick was reached 63%. Touch Brier 0.146 vs distance-only 0.148 vs base rate 0.250.

## What it learned

| Stat | Value | n |
|---|---|---|
| Touch model, Brier (lower = better) | 0.146 vs distance-only 0.148 vs base rate 0.250 | 45080 |
| Touch model, AUC | 0.871 vs distance-only 0.867 | 45080 |
| Touch Brier 2021-25 | 0.1459 vs distance 0.1480 | 34355 |
| Touch Brier 2026 Jan-Jun | 0.1529 vs distance 0.1538 | 5281 |
| Touch Brier 2026 Jul-Nov | 0.1402 vs distance 0.1420 | 5444 |
| First-touch reject rate (all levels) | 45% | 21748 |
| Reject model, Brier / AUC | 0.2475 vs distance-only 0.2477; AUC 0.516 (0.5 = coin) | 21748 |
| Said 0-10% touch | hit 4% | 9272 |
| Said 10-20% touch | hit 17% | 4091 |
| Said 20-30% touch | hit 28% | 3181 |
| Said 30-40% touch | hit 38% | 2799 |
| Said 40-50% touch | hit 46% | 2896 |
| Said 50-60% touch | hit 55% | 3311 |
| Said 60-70% touch | hit 64% | 3839 |
| Said 70-80% touch | hit 76% | 4789 |
| Said 80-90% touch | hit 85% | 5797 |
| Said 90-100% touch | hit 94% | 5105 |
| Draw call reached | 65% (said 65%); distance-only pick 63% | 1069 |
| Magnets (touched more than distance says) | none | 70 |
| Repellents (touched less) | none | 70 |
| Walls (reject more on first touch) | none | 70 |
| Run-through (stops get run, price keeps going) | none | 70 |
| Overnight gap vs settle: RTH back to settle | gap 0.0-0.1 ADR 91%; gap 0.1-0.25 ADR 69%; gap 0.25-0.5 ADR 46%; gap 0.5-up ADR 27% (Brier 0.189 vs 0.244) | 1064 |

## Its latest read

- **Draw**: DOWN to 27,882.75 (4h fair-value gap) 49% (most likely level at least a quarter of a day's range away (walk-forward model))
- **Magnet above**: 28,283 prior-day high 48% (208.25 pts away; distance-only says 63%)
- **Magnet below**: 27,882.75 4h fair-value gap 49% (192 pts away; distance-only says 63%)
- **First level above**: 28,075.75 prior RTH high: touch 97%, rejects 44% (reject = bounces 0.1 day-range before breaking 0.1 through; near a coin flip for every type)
- **First level below**: 28,050 round number: touch 91%, rejects 46% (reject = bounces 0.1 day-range before breaking 0.1 through; near a coin flip for every type)
- **Close vs value**: 28,074.75 above prior-day value (27,860-28,025) (where the last session's volume agreed on price)
- **Expected range**: ~694 pts (20-day avg); VXN implies ~596 (how far price can travel: the main driver of every touch probability)
- **Initial balance**: breaks one side 79%, both 14%, none 7% (last 240 RTH days; IB is ~0.44 of the day's range)

_Method: Levels at the prior 17:00 ET close from NQ futures 5m bars (volume profile day/week/20-day, VWAP bands, anchored VWAPs, IB, poor highs/lows, single prints, settle, engine/dol_map.py stop pools); logistic P(touch next session) and per-type shrunk P(reject first touch), refit monthly on past sessions only; scored out of sample vs a distance-only model._

_As of 2026-12-23T15:15:00-0500._

## The draw call, by period

| Period | Reached | Of | Distance-only pick |
|---|---|---|---|
| all | 696 | 1069 | 675 |
| 2021-25 | 530 | 816 | 511 |
| 2026 Jan-Jun | 85 | 127 | 81 |
| 2026 Jul-Nov | 81 | 126 | 83 |

Back to [[ZEUS Markets]] · [[ZEUS Home]]
