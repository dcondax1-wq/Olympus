---
tags:
  - zeus/markets
  - markets/hub
  - hub/dayplan
type: "hub"
hub: "dayplan"
date: "2026-12-22"
---

# Data hub: Day plan

> [!info] Headline
> Tue 22 Dec NY: expect a ~545-pt day ($1,091/MNQ): 28% the overnight high gets taken, 76% the low, gap fill 48%; which side goes first and trend-vs-rotation have no edge (coin flip).

> [!success] Proven: 5179 of 7501 right (69%)
> walk-forward out-of-sample (monthly refit) 2022-11..2026-11, the 11 pieces with edge: yes/no calls right 69% vs 60% for always-the-usual-answer; 6 of 17 pieces show no edge and are labelled so

## What it learned

| Stat | Value | n |
|---|---|---|
| London 02-08 range (01:55) | no edge: pinball +20% vs 60-day range; typical miss 77 vs 75 pts (Jul-Nov) | 1067 |
| London takes the Asia high (01:55) | EDGE: Brier +14% vs base rate; hit 68% vs 45% naive (Jul-Nov) | 1067 |
| London takes the Asia low (01:55) | EDGE: Brier +14% vs base rate; hit 69% vs 55% naive (Jul-Nov) | 1067 |
| PDH taken 02:00-16:00 (01:55) | EDGE: Brier +23% vs base rate; hit 74% vs 71% naive (Jul-Nov) | 662 |
| PDL taken 02:00-16:00 (01:55) | EDGE: Brier +21% vs base rate; hit 66% vs 61% naive (Jul-Nov) | 724 |
| NY RTH range (from London) (01:55) | EDGE: pinball +18% vs 60-day range; typical miss 150 vs 202 pts (Jul-Nov) | 1029 |
| Trend day (from London) (01:55) | no edge: Brier -2% vs base rate; hit 69% vs 71% naive (Jul-Nov) | 1029 |
| NY RTH range (09:25) | EDGE: pinball +17% vs 60-day range; typical miss 155 vs 202 pts (Jul-Nov) | 1029 |
| Trend day (09:25) | no edge: Brier -2% vs base rate; hit 69% vs 71% naive (Jul-Nov) | 1029 |
| PDH taken in RTH (09:25) | EDGE: Brier +18% vs base rate; hit 86% vs 86% naive (Jul-Nov) | 461 |
| PDL taken in RTH (09:25) | EDGE: Brier +13% vs base rate; hit 78% vs 76% naive (Jul-Nov) | 554 |
| Overnight high taken in RTH (09:25) | EDGE: Brier +19% vs base rate; hit 66% vs 46% naive (Jul-Nov) | 1029 |
| Overnight low taken in RTH (09:25) | EDGE: Brier +18% vs base rate; hit 75% vs 56% naive (Jul-Nov) | 1029 |
| High of day before low of day (09:25) | no edge: Brier -4% vs base rate; hit 52% vs 50% naive (Jul-Nov) | 1029 |
| Gap fill (touch prior close) (09:25) | EDGE: Brier +9% vs base rate; hit 72% vs 43% naive (Jul-Nov) | 908 |
| Time of the RTH high (09:25) | no edge: log loss -7% vs base rates; top bucket right 28% vs 22% (Jul-Nov) | 1029 |
| Time of the RTH low (09:25) | no edge: log loss -6% vs base rates; top bucket right 33% vs 35% (Jul-Nov) | 1029 |

## Its latest read

- **NY RTH range**: 545 pts ($1,091/MNQ), middle half 433-710 (model beats the 60-day range by 17% (pinball, out-of-sample))
- **Gap vs prior close at 09:25**: -327 pts (-0.59 ATR) (fact, not a forecast)
- **Overnight high taken in RTH**: 28% (usual 63%; model Brier +19% better (out-of-sample))
- **Overnight low taken in RTH**: 76% (usual 59%; model Brier +18% better (out-of-sample))
- **PDH taken in RTH**: 14% (usual 29%; model Brier +18% better (out-of-sample))
- **PDL taken in RTH**: already taken before the cut (no forecast needed)
- **Gap fill (touch prior close)**: 48% (usual 57%; model Brier +9% better (out-of-sample))
- **Trend day**: no edge (usual 33%) (model did not beat the base rate in every span)
- **High of day before low of day**: no edge (usual 48%) (model did not beat the base rate in every span)
- **Time of the RTH high**: no edge (most often 14:00-16:00, 34%) (timing model did not beat the base rates)
- **Time of the RTH low**: no edge (most often 09:30-10:00, 33%) (timing model did not beat the base rates)
- **London plan: London 02-08 range**: 204 pts ($407/MNQ), middle half 169-272 (no edge: last-60-day range shown)
- **London plan: London takes the Asia high**: 41% (usual 57%; model Brier +14% better (out-of-sample))
- **London plan: London takes the Asia low**: 67% (usual 47%; model Brier +14% better (out-of-sample))
- **London plan: PDH taken 02:00-16:00**: 46% (usual 44%; model Brier +23% better (out-of-sample))
- **London plan: PDL taken 02:00-16:00**: 79% (usual 40%; model Brier +21% better (out-of-sample))
- **London plan: NY RTH range (from London)**: 509 pts ($1,017/MNQ), middle half 401-654 (model beats the 60-day range by 18% (pinball, out-of-sample))
- **London plan: Trend day (from London)**: no edge (usual 33%) (model did not beat the base rate in every span)

_Method: walk-forward logistic / log-range models, monthly refit on NQ 5m 2021-26, cut at 01:55 and 09:25 ET; Brier / pinball vs base rate, Holm; no-edge pieces shown as base rates_

_As of 2026-12-22T09:25:00-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
