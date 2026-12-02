# Day plan forecaster: out-of-sample result (walk-forward, monthly refit)

Design pre-registered in DESIGN.md. Built by `python -X utf8 tools/hubs/build_dayplan.py --report`.
One fix after the first run (a bug, not tuning): range models now forecast range / ATR14, because NQ's price
level rose ~50% since 2021 and log-points models under-covered 2026 (p25-p75 coverage 14-26%).

Skill = 1 - model loss / naive loss (Brier for yes/no, pinball for ranges, log loss for time buckets);
> 0 = better than the naive baseline. EDGE = skill > 0 in all three spans AND Holm-significant.

| piece | cut | OOS n | 2022-25 | 2026 H1 | 2026 Jul-Nov | p | verdict |
|---|---|---|---|---|---|---|---|
| London 02-08 range | 01:55 | 1051 | +26.1% | +18.8% | -0.0% | 7.2e-09 | no edge |
| London takes the Asia high | 01:55 | 1051 | +11.4% | +15.7% | +21.3% | 4.7e-10 | **EDGE** |
| London takes the Asia low | 01:55 | 1051 | +14.6% | +9.7% | +20.8% | 2.7e-11 | **EDGE** |
| PDH taken 02:00-16:00 | 01:55 | 653 | +25.1% | +3.4% | +30.2% | 5.5e-14 | **EDGE** |
| PDL taken 02:00-16:00 | 01:55 | 715 | +19.8% | +33.7% | +12.4% | 2.6e-12 | **EDGE** |
| NY RTH range (from London) | 01:55 | 1013 | +15.3% | +17.2% | +27.6% | 6.3e-09 | **EDGE** |
| Trend day (from London) | 01:55 | 1013 | -2.3% | +0.6% | -5.9% | 0.92 | no edge |
| NY RTH range | 09:25 | 1013 | +15.2% | +18.0% | +25.1% | 4.4e-08 | **EDGE** |
| Trend day | 09:25 | 1013 | -2.1% | +1.8% | -11.5% | 0.93 | no edge |
| PDH taken in RTH | 09:25 | 452 | +15.8% | +20.7% | +19.4% | 0.0023 | **EDGE** |
| PDL taken in RTH | 09:25 | 546 | +10.7% | +28.9% | +10.0% | 0.00022 | **EDGE** |
| Overnight high taken in RTH | 09:25 | 1013 | +18.1% | +16.8% | +26.1% | 7.3e-13 | **EDGE** |
| Overnight low taken in RTH | 09:25 | 1013 | +15.9% | +21.7% | +27.1% | 6.3e-13 | **EDGE** |
| High of day before low of day | 09:25 | 1013 | -3.6% | -5.5% | -4.5% | 1 | no edge |
| Gap fill (touch prior close) | 09:25 | 892 | +5.6% | +12.9% | +23.3% | 4.3e-05 | **EDGE** |
| Time of the RTH high | 09:25 | 1013 | -7.6% | -5.3% | -4.4% | 1 | no edge |
| Time of the RTH low | 09:25 | 1013 | -6.5% | -4.4% | -2.8% | 1 | no edge |

## Hit rates (yes/no pieces, call = p >= 50%) and range coverage

| piece | span | hit | naive hit | base rate / coverage p25-p75 (naive) | typical miss p50 pts (naive) |
|---|---|---|---|---|---|
| London 02-08 range | 2022-25 | | | 47% (44%) | 32.4 (42.6) |
| London 02-08 range | 2026 Jan-Jun | | | 50% (46%) | 63.0 (78.8) |
| London 02-08 range | 2026 Jul-Nov | | | 41% (49%) | 76.7 (75.3) |
| London takes the Asia high | 2022-25 | 66% | 59% | 59% | |
| London takes the Asia high | 2026 Jan-Jun | 64% | 54% | 54% | |
| London takes the Asia high | 2026 Jul-Nov | 68% | 45% | 45% | |
| London takes the Asia low | 2022-25 | 66% | 50% | 49% | |
| London takes the Asia low | 2026 Jan-Jun | 61% | 63% | 37% | |
| London takes the Asia low | 2026 Jul-Nov | 69% | 55% | 45% | |
| PDH taken 02:00-16:00 | 2022-25 | 72% | 54% | 46% | |
| PDH taken 02:00-16:00 | 2026 Jan-Jun | 64% | 48% | 52% | |
| PDH taken 02:00-16:00 | 2026 Jul-Nov | 74% | 71% | 29% | |
| PDL taken 02:00-16:00 | 2022-25 | 71% | 62% | 38% | |
| PDL taken 02:00-16:00 | 2026 Jan-Jun | 76% | 64% | 36% | |
| PDL taken 02:00-16:00 | 2026 Jul-Nov | 66% | 61% | 39% | |
| NY RTH range (from London) | 2022-25 | | | 44% (43%) | 81.4 (94.7) |
| NY RTH range (from London) | 2026 Jan-Jun | | | 50% (50%) | 115.5 (145.5) |
| NY RTH range (from London) | 2026 Jul-Nov | | | 45% (36%) | 149.5 (201.8) |
| Trend day (from London) | 2022-25 | 65% | 69% | 31% | |
| Trend day (from London) | 2026 Jan-Jun | 72% | 71% | 29% | |
| Trend day (from London) | 2026 Jul-Nov | 69% | 71% | 29% | |
| NY RTH range | 2022-25 | | | 46% (43%) | 80.8 (94.7) |
| NY RTH range | 2026 Jan-Jun | | | 51% (50%) | 114.9 (145.5) |
| NY RTH range | 2026 Jul-Nov | | | 41% (36%) | 155.0 (201.8) |
| Trend day | 2022-25 | 63% | 69% | 31% | |
| Trend day | 2026 Jan-Jun | 73% | 71% | 29% | |
| Trend day | 2026 Jul-Nov | 69% | 71% | 29% | |
| PDH taken in RTH | 2022-25 | 73% | 70% | 30% | |
| PDH taken in RTH | 2026 Jan-Jun | 71% | 66% | 34% | |
| PDH taken in RTH | 2026 Jul-Nov | 86% | 86% | 14% | |
| PDL taken in RTH | 2022-25 | 75% | 73% | 27% | |
| PDL taken in RTH | 2026 Jan-Jun | 83% | 77% | 23% | |
| PDL taken in RTH | 2026 Jul-Nov | 78% | 76% | 24% | |
| Overnight high taken in RTH | 2022-25 | 72% | 65% | 65% | |
| Overnight high taken in RTH | 2026 Jan-Jun | 69% | 62% | 62% | |
| Overnight high taken in RTH | 2026 Jul-Nov | 66% | 46% | 46% | |
| Overnight low taken in RTH | 2022-25 | 68% | 59% | 59% | |
| Overnight low taken in RTH | 2026 Jan-Jun | 71% | 54% | 54% | |
| Overnight low taken in RTH | 2026 Jul-Nov | 75% | 56% | 56% | |
| High of day before low of day | 2022-25 | 51% | 51% | 47% | |
| High of day before low of day | 2026 Jan-Jun | 51% | 54% | 46% | |
| High of day before low of day | 2026 Jul-Nov | 53% | 50% | 50% | |
| Gap fill (touch prior close) | 2022-25 | 63% | 58% | 58% | |
| Gap fill (touch prior close) | 2026 Jan-Jun | 64% | 55% | 55% | |
| Gap fill (touch prior close) | 2026 Jul-Nov | 72% | 43% | 43% | |
| Time of the RTH high | 2022-25 | 33% | 35% | | |
| Time of the RTH high | 2026 Jan-Jun | 28% | 30% | | |
| Time of the RTH high | 2026 Jul-Nov | 28% | 22% | | |
| Time of the RTH low | 2022-25 | 29% | 31% | | |
| Time of the RTH low | 2026 Jan-Jun | 36% | 41% | | |
| Time of the RTH low | 2026 Jul-Nov | 33% | 35% | | |

## Reliability (pooled OOS: forecast bucket -> mean forecast vs what happened)

- London takes the Asia high: 0-20% n=49 said 11% got 12%; 20-40% n=124 said 31% got 32%; 40-60% n=258 said 52% got 46%; 60-80% n=487 said 70% got 67%; 80-100% n=133 said 86% got 79%
- London takes the Asia low: 0-20% n=123 said 11% got 11%; 20-40% n=224 said 30% got 29%; 40-60% n=370 said 50% got 54%; 60-80% n=293 said 69% got 64%; 80-100% n=41 said 87% got 68%
- PDH taken 02:00-16:00: 0-20% n=168 said 8% got 14%; 20-40% n=128 said 30% got 28%; 40-60% n=160 said 51% got 56%; 60-80% n=145 said 70% got 71%; 80-100% n=52 said 87% got 81%
- PDL taken 02:00-16:00: 0-20% n=208 said 10% got 14%; 20-40% n=177 said 30% got 25%; 40-60% n=151 said 50% got 46%; 60-80% n=140 said 69% got 69%; 80-100% n=39 said 84% got 72%
- Trend day (from London): 0-20% n=38 said 17% got 21%; 20-40% n=652 said 31% got 28%; 40-60% n=285 said 47% got 38%; 60-80% n=36 said 67% got 31%; 80-100% n=2 said 82% got 50%
- Trend day: 0-20% n=78 said 17% got 32%; 20-40% n=604 said 30% got 26%; 40-60% n=287 said 48% got 38%; 60-80% n=41 said 67% got 37%; 80-100% n=3 said 85% got 33%
- PDH taken in RTH: 0-20% n=194 said 7% got 7%; 20-40% n=87 said 30% got 30%; 40-60% n=72 said 50% got 44%; 60-80% n=65 said 72% got 52%; 80-100% n=34 said 88% got 68%
- PDL taken in RTH: 0-20% n=271 said 9% got 13%; 20-40% n=126 said 29% got 29%; 40-60% n=90 said 48% got 39%; 60-80% n=54 said 69% got 59%; 80-100% n=5 said 87% got 80%
- Overnight high taken in RTH: 0-20% n=77 said 13% got 20%; 20-40% n=150 said 30% got 39%; 40-60% n=163 said 50% got 48%; 60-80% n=231 said 71% got 65%; 80-100% n=392 said 89% got 85%
- Overnight low taken in RTH: 0-20% n=71 said 12% got 17%; 20-40% n=168 said 31% got 34%; 40-60% n=258 said 50% got 49%; 60-80% n=268 said 70% got 69%; 80-100% n=248 said 88% got 82%
- High of day before low of day: 0-20% n=4 said 16% got 75%; 20-40% n=197 said 35% got 45%; 40-60% n=675 said 49% got 47%; 60-80% n=134 said 66% got 51%; 80-100% n=3 said 84% got 67%
- Gap fill (touch prior close): 0-20% n=41 said 12% got 10%; 20-40% n=102 said 32% got 39%; 40-60% n=274 said 52% got 49%; 60-80% n=402 said 70% got 65%; 80-100% n=73 said 84% got 77%

Pooled score: 5094/7386. walk-forward out-of-sample (monthly refit) 2022-11..2026-11, the 11 pieces with edge: yes/no calls right 69% vs 60% for always-the-usual-answer; 6 of 17 pieces show no edge and are labelled so.

## Plain words

- What predicts: HOW FAR the NY session runs (RTH range) and WHICH LEVELS get reached (Asia high/low in London,
  overnight high/low and PDH/PDL in NY, gap fill). These are distance + volatility effects, calibrated, and they
  beat the base rate in 2022-25, 2026 H1 and 2026 Jul-Nov.
- London 02-08 range: beat the 60-day range in 2022-25 and 2026 H1 but tied it in 2026 Jul-Nov, so by the rule it
  is 'no edge' and the hub shows the 60-day range for it.
- What does NOT predict (no edge, shown as base rates only): trend day vs rotation, high-before-low (direction),
  the time of the day's high / low. Same verdict as research/dayclass and engine/daily_bias: direction is a coin flip
  from these facts.
- Not a strategy test: nothing here changes what LIT / ATLAS trade. Any filter built on it must go through
  .claude/skills/strategy-test.
