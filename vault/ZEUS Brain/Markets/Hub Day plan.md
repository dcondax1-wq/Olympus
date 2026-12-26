---
tags:
  - zeus/markets
  - markets/hub
  - hub/dayplan
type: "hub"
hub: "dayplan"
date: "2026-12-23"
---

# Data hub: Day plan

> [!info] Headline
> Latest data is 2026-12-23 (nothing newer on file). Wed 23 Dec NY: expect a ~491-pt day ($982/MNQ): 64% the overnight high gets taken, 66% the low, gap fill 73%; which side goes first and trend-vs-rotation have no edge (coin flip).

> [!success] Proven: 5180 of 7503 right (69%)
> walk-forward out-of-sample (monthly refit) 2022-11..2026-11, the 11 pieces with edge: yes/no calls right 69% vs 60% for always-the-usual-answer; 6 of 17 pieces show no edge and are labelled so

## What it learned

| Stat | Value | n |
|---|---|---|
| London 02-08 range (01:55) | no edge: error 20% smaller than the 60-day average; typical miss 77 vs 75 pts (Jul-Nov) | 1068 |
| London takes the Asia high (01:55) | EDGE: error 14% smaller than the usual answer; right 68% vs 45% (Jul-Nov) | 1068 |
| London takes the Asia low (01:55) | EDGE: error 14% smaller than the usual answer; right 69% vs 55% (Jul-Nov) | 1068 |
| PDH taken 02:00-16:00 (01:55) | EDGE: error 23% smaller than the usual answer; right 74% vs 71% (Jul-Nov) | 662 |
| PDL taken 02:00-16:00 (01:55) | EDGE: error 21% smaller than the usual answer; right 66% vs 61% (Jul-Nov) | 724 |
| NY RTH range (from London) (01:55) | EDGE: error 18% smaller than the 60-day average; typical miss 150 vs 202 pts (Jul-Nov) | 1029 |
| Trend day (from London) (01:55) | no edge: error 2% bigger than the usual answer; right 69% vs 71% (Jul-Nov) | 1029 |
| NY RTH range (09:25) | EDGE: error 17% smaller than the 60-day average; typical miss 155 vs 202 pts (Jul-Nov) | 1029 |
| Trend day (09:25) | no edge: error 2% bigger than the usual answer; right 69% vs 71% (Jul-Nov) | 1029 |
| PDH taken in RTH (09:25) | EDGE: error 18% smaller than the usual answer; right 86% vs 86% (Jul-Nov) | 461 |
| PDL taken in RTH (09:25) | EDGE: error 13% smaller than the usual answer; right 78% vs 76% (Jul-Nov) | 554 |
| Overnight high taken in RTH (09:25) | EDGE: error 19% smaller than the usual answer; right 66% vs 46% (Jul-Nov) | 1029 |
| Overnight low taken in RTH (09:25) | EDGE: error 18% smaller than the usual answer; right 75% vs 56% (Jul-Nov) | 1029 |
| High of day before low of day (09:25) | no edge: error 4% bigger than the usual answer; right 52% vs 50% (Jul-Nov) | 1029 |
| Gap fill (touch prior close) (09:25) | EDGE: error 9% smaller than the usual answer; right 72% vs 43% (Jul-Nov) | 908 |
| Time of the RTH high (09:25) | no edge: error 7% bigger than the usual answer; top pick right 28% vs 22% (Jul-Nov) | 1029 |
| Time of the RTH low (09:25) | no edge: error 6% bigger than the usual answer; top pick right 33% vs 35% (Jul-Nov) | 1029 |

## Its latest read

- **NY RTH range**: 491 pts ($982/MNQ), middle half 390-639 (closer than the 60-day average by 17% on days it had not seen)
- **Gap vs prior close at 09:25**: -61 pts (-0.11 ATR) (fact, not a forecast)
- **Overnight high taken in RTH**: 64% (usual 63%; 19% closer than the usual number on days it had not seen)
- **Overnight low taken in RTH**: 66% (usual 59%; 18% closer than the usual number on days it had not seen)
- **PDH taken in RTH**: already taken before the cut (no forecast needed)
- **PDL taken in RTH**: 56% (usual 28%; 13% closer than the usual number on days it had not seen)
- **Gap fill (touch prior close)**: 73% (usual 57%; 9% closer than the usual number on days it had not seen)
- **Trend day**: no edge (usual 33%) (model did not beat the base rate in every span)
- **High of day before low of day**: no edge (usual 48%) (model did not beat the base rate in every span)
- **Time of the RTH high**: no edge (most often 14:00-16:00, 34%) (timing model did not beat the base rates)
- **Time of the RTH low**: no edge (most often 09:30-10:00, 33%) (timing model did not beat the base rates)
- **London plan: London 02-08 range**: 204 pts ($407/MNQ), middle half 169-272 (no edge: last-60-day range shown)
- **London plan: London takes the Asia high**: 40% (usual 57%; 14% closer than the usual number on days it had not seen)
- **London plan: London takes the Asia low**: 51% (usual 47%; 14% closer than the usual number on days it had not seen)
- **London plan: PDH taken 02:00-16:00**: already taken before the cut (no forecast needed)
- **London plan: PDL taken 02:00-16:00**: 71% (usual 40%; 21% closer than the usual number on days it had not seen)
- **London plan: NY RTH range (from London)**: 506 pts ($1,013/MNQ), middle half 399-652 (closer than the 60-day average by 18% on days it had not seen)
- **London plan: Trend day (from London)**: no edge (usual 33%) (model did not beat the base rate in every span)

_Method: walk-forward logistic / log-range models, monthly refit on NQ 5m 2021-26, cut at 01:55 and 09:25 ET; Brier / pinball vs base rate, Holm; no-edge pieces shown as base rates_

_As of 2026-12-23T09:25:00-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
