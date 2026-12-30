---
tags:
  - zeus/markets
  - markets/hub
  - hub/liquidity
type: "hub"
hub: "liquidity"
date: "2026-12-28"
---

# Data hub: Liquidity map

## Touch odds per wall kind

| Wall kind | Seen | Touched | Distance alone says | Rejected on first touch |
|---|---|---|---|---|
| D_POC | 1065 | 77% | 75% | 48% |
| D_VAH | 1068 | 72% | 71% | 46% |
| D_VAL | 1068 | 66% | 67% | 44% |
| W_POC | 1000 | 31% | 32% | 42% |
| W_VAH | 987 | 34% | 35% | 44% |
| W_VAL | 943 | 31% | 30% | 47% |
| C_POC | 882 | 31% | 32% | 45% |
| C_VAH | 901 | 27% | 30% | 51% |
| C_VAL | 756 | 26% | 24% | 45% |
| HVN | 3065 | 52% | 53% | 45% |
| LVN | 1377 | 31% | 31% | 47% |
| NPOC | 1333 | 15% | 16% | 49% |
| VWAP | 1070 | 74% | 73% | 48% |
| VWAP_P1 | 1065 | 73% | 72% | 48% |
| VWAP_M1 | 1067 | 66% | 68% | 45% |
| VWAP_P2 | 1066 | 63% | 61% | 48% |
| VWAP_M2 | 1069 | 55% | 56% | 43% |
| AVWAP_W | 1065 | 53% | 53% | 45% |
| AVWAP_S | 1058 | 67% | 67% | 48% |
| IBH | 1068 | 58% | 59% | 41% |
| IBL | 1068 | 55% | 54% | 44% |
| RTHH | 1050 | 60% | 60% | 43% |
| RTHL | 1067 | 52% | 53% | 40% |
| SP | 204 | 55% | 60% | 60% |
| SETTLE | 1031 | 89% | 89% | 45% |
| EQH | 941 | 40% | 36% | 37% |
| EQL | 960 | 39% | 37% | 45% |
| PDH | 1046 | 55% | 55% | 45% |
| PDL | 1060 | 44% | 45% | 41% |
| PWH | 514 | 15% | 18% | 43% |
| PWL | 530 | 13% | 11% | 39% |
| FVG1H | 2495 | 39% | 41% | 48% |
| FVG4H | 979 | 23% | 26% | 46% |
| SWH | 1904 | 22% | 24% | 42% |
| SWL | 2653 | 19% | 18% | 39% |
| RND | 4284 | 78% | 78% | 46% |

> [!info] Headline
> Dealers lean lower: 28,057.25 (equal lows (stops)) is the most likely visit at 53%. Distance and volatility decide it, not the level type. No level reliably stops price: first touches reject about 45% of the time.

> [!success] Proven: 698 of 1071 right (65%)
> Out of sample (walk-forward, monthly refit since 2022-11): the named draw level was reached 698 of 1071 sessions (65%; the model said 65% on average). The distance-only pick was reached 63%. Touch Brier 0.146 vs distance-only 0.148 vs base rate 0.250.

## What it learned

| Stat | Value | n |
|---|---|---|
| Touch model, Brier (lower = better) | 0.146 vs distance-only 0.148 vs base rate 0.250 | 45169 |
| Touch model, AUC | 0.871 vs distance-only 0.867 | 45169 |
| Touch Brier 2021-25 | 0.1459 vs distance 0.1480 | 34355 |
| Touch Brier 2026 Jan-Jun | 0.1529 vs distance 0.1538 | 5281 |
| Touch Brier 2026 Jul-Nov | 0.1402 vs distance 0.1421 | 5533 |
| First-touch reject rate (all levels) | 45% | 21785 |
| Reject model, Brier / AUC | 0.2475 vs distance-only 0.2477; AUC 0.516 (0.5 = coin) | 21785 |
| Said 0-10% touch | hit 4% | 9297 |
| Said 10-20% touch | hit 17% | 4099 |
| Said 20-30% touch | hit 28% | 3188 |
| Said 30-40% touch | hit 38% | 2804 |
| Said 40-50% touch | hit 46% | 2901 |
| Said 50-60% touch | hit 55% | 3318 |
| Said 60-70% touch | hit 64% | 3847 |
| Said 70-80% touch | hit 76% | 4799 |
| Said 80-90% touch | hit 85% | 5807 |
| Said 90-100% touch | hit 94% | 5109 |
| Draw call reached | 65% (said 65%); distance-only pick 63% | 1071 |
| Magnets (touched more than distance says) | none | 70 |
| Repellents (touched less) | none | 70 |
| Walls (reject more on first touch) | none | 70 |
| Run-through (stops get run, price keeps going) | none | 70 |
| Overnight gap vs settle: RTH back to settle | gap 0.0-0.1 ADR 91%; gap 0.1-0.25 ADR 69%; gap 0.25-0.5 ADR 46%; gap 0.5-up ADR 27% (Brier 0.190 vs 0.244) | 1065 |

## Its latest read

- **Draw**: DOWN to 28,057.25 (equal lows (stops)) 53% (most likely level at least a quarter of a day's range away (walk-forward model))
- **Magnet below**: 28,057.25 equal lows (stops) 53% (190 pts away; distance-only says 64%)
- **First level above**: 28,248 VWAP -2 sigma: touch 97%, rejects 43% (reject = bounces 0.1 day-range before breaking 0.1 through; near a coin flip for every type)
- **First level below**: 28,200 round number: touch 82%, rejects 46% (reject = bounces 0.1 day-range before breaking 0.1 through; near a coin flip for every type)
- **Close vs value**: 28,247.25 below prior-day value (28,295-28,375) (where the last session's volume agreed on price)
- **Expected range**: ~696 pts (20-day avg); VXN implies ~573 (how far price can travel: the main driver of every touch probability)
- **Hit so far**: 21 of 44 levels (the session being forecast is in progress; the map is still the one made at the prior close)
- **Initial balance**: breaks one side 80%, both 14%, none 7% (last 240 RTH days; IB is ~0.44 of the day's range)

_Method: Levels at the prior 17:00 ET close from NQ futures 5m bars (volume profile day/week/20-day, VWAP bands, anchored VWAPs, IB, poor highs/lows, single prints, settle, engine/dol_map.py stop pools); logistic P(touch next session) and per-type shrunk P(reject first touch), refit monthly on past sessions only; scored out of sample vs a distance-only model._

_As of 2026-12-28T04:05:00-0500._

## The draw call, by period

| Period | Reached | Of | Distance-only pick |
|---|---|---|---|
| all | 698 | 1071 | 677 |
| 2021-25 | 530 | 816 | 511 |
| 2026 Jan-Jun | 85 | 127 | 81 |
| 2026 Jul-Nov | 83 | 128 | 85 |

Back to [[ZEUS Markets]] · [[ZEUS Home]]
