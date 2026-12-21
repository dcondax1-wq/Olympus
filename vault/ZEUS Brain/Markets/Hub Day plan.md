---
tags:
  - zeus/markets
  - markets/hub
  - hub/dayplan
type: "hub"
hub: "dayplan"
date: "2026-12-18"
---

# Data hub: Day plan

> [!info] Headline
> Latest data is 2026-12-18 (no newer bars here). Fri 18 Dec NY: expect a ~460-pt day ($919/MNQ): 91% the overnight high gets taken, 51% the low, gap fill 75%; which side goes first and trend-vs-rotation have no edge (coin flip).

> [!success] Proven: 5166 of 7486 right (69%)
> walk-forward out-of-sample (monthly refit) 2022-11..2026-11, the 11 pieces with edge: yes/no calls right 69% vs 60% for always-the-usual-answer; 6 of 17 pieces show no edge and are labelled so

## What it learned

| Stat | Value | n |
|---|---|---|
| London 02-08 range (01:55) | no edge: pinball +20% vs 60-day range; typical miss 77 vs 75 pts (Jul-Nov) | 1065 |
| London takes the Asia high (01:55) | EDGE: Brier +13% vs base rate; hit 68% vs 45% naive (Jul-Nov) | 1065 |
| London takes the Asia low (01:55) | EDGE: Brier +14% vs base rate; hit 69% vs 55% naive (Jul-Nov) | 1065 |
| PDH taken 02:00-16:00 (01:55) | EDGE: Brier +23% vs base rate; hit 74% vs 71% naive (Jul-Nov) | 661 |
| PDL taken 02:00-16:00 (01:55) | EDGE: Brier +21% vs base rate; hit 66% vs 61% naive (Jul-Nov) | 722 |
| NY RTH range (from London) (01:55) | EDGE: pinball +18% vs 60-day range; typical miss 150 vs 202 pts (Jul-Nov) | 1027 |
| Trend day (from London) (01:55) | no edge: Brier -2% vs base rate; hit 69% vs 71% naive (Jul-Nov) | 1027 |
| NY RTH range (09:25) | EDGE: pinball +17% vs 60-day range; typical miss 155 vs 202 pts (Jul-Nov) | 1027 |
| Trend day (09:25) | no edge: Brier -3% vs base rate; hit 69% vs 71% naive (Jul-Nov) | 1027 |
| PDH taken in RTH (09:25) | EDGE: Brier +18% vs base rate; hit 86% vs 86% naive (Jul-Nov) | 460 |
| PDL taken in RTH (09:25) | EDGE: Brier +13% vs base rate; hit 78% vs 76% naive (Jul-Nov) | 553 |
| Overnight high taken in RTH (09:25) | EDGE: Brier +19% vs base rate; hit 66% vs 46% naive (Jul-Nov) | 1027 |
| Overnight low taken in RTH (09:25) | EDGE: Brier +18% vs base rate; hit 75% vs 56% naive (Jul-Nov) | 1027 |
| High of day before low of day (09:25) | no edge: Brier -4% vs base rate; hit 52% vs 50% naive (Jul-Nov) | 1027 |
| Gap fill (touch prior close) (09:25) | EDGE: Brier +9% vs base rate; hit 72% vs 43% naive (Jul-Nov) | 906 |
| Time of the RTH high (09:25) | no edge: log loss -7% vs base rates; top bucket right 28% vs 22% (Jul-Nov) | 1027 |
| Time of the RTH low (09:25) | no edge: log loss -6% vs base rates; top bucket right 33% vs 35% (Jul-Nov) | 1027 |

## Its latest read

- **NY RTH range**: 460 pts ($919/MNQ), middle half 365-598 (model beats the 60-day range by 17% (pinball, out-of-sample))
- **Gap vs prior close at 09:25**: -106 pts (-0.20 ATR) (fact, not a forecast)
- **Overnight high taken in RTH**: 91% (usual 63%; model Brier +19% better (out-of-sample))
- **Overnight low taken in RTH**: 51% (usual 59%; model Brier +18% better (out-of-sample))
- **PDH taken in RTH**: 85% (usual 29%; model Brier +18% better (out-of-sample))
- **PDL taken in RTH**: 6% (usual 28%; model Brier +13% better (out-of-sample))
- **Gap fill (touch prior close)**: 75% (usual 57%; model Brier +9% better (out-of-sample))
- **Trend day**: no edge (usual 33%) (model did not beat the base rate in every span)
- **High of day before low of day**: no edge (usual 48%) (model did not beat the base rate in every span)
- **Time of the RTH high**: no edge (most often 14:00-16:00, 34%) (timing model did not beat the base rates)
- **Time of the RTH low**: no edge (most often 09:30-10:00, 33%) (timing model did not beat the base rates)
- **London plan: London 02-08 range**: 204 pts ($407/MNQ), middle half 169-272 (no edge: last-60-day range shown)
- **London plan: London takes the Asia high**: 34% (usual 57%; model Brier +13% better (out-of-sample))
- **London plan: London takes the Asia low**: 88% (usual 47%; model Brier +14% better (out-of-sample))
- **London plan: PDH taken 02:00-16:00**: 60% (usual 44%; model Brier +23% better (out-of-sample))
- **London plan: PDL taken 02:00-16:00**: 22% (usual 40%; model Brier +21% better (out-of-sample))
- **London plan: NY RTH range (from London)**: 460 pts ($920/MNQ), middle half 363-592 (model beats the 60-day range by 18% (pinball, out-of-sample))
- **London plan: Trend day (from London)**: no edge (usual 33%) (model did not beat the base rate in every span)

_Method: walk-forward logistic / log-range models, monthly refit on NQ 5m 2021-26, cut at 01:55 and 09:25 ET; Brier / pinball vs base rate, Holm; no-edge pieces shown as base rates_

_As of 2026-12-18T09:25:00-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
