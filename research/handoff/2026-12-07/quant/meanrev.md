# Mean-reversion lane: 14 pre-declared variants, 0 survivors (paper research, 2026-12-07)
Rules fixed before any run in `DESIGN.md`. Code: `meanrev.py` (harness verdict, eod 15:55, n_variants=14, 200+200 placebos).
Per 1 MNQ, costs in (1 tick every fill + $1.90 RT). Period cells = PF / net $. Placebo p = direction / time. DSR = deflated Sharpe.
What is new vs the earlier rejections (11-17 published strategies, 11-23 popular classics): daily signals are traded as an
MFFU-legal session hold (enter at the 18:00 reopen, flat 15:55 next day), so they keep the overnight leg without breaking the
16:10 flat rule. Overnight drift is the legal 18:00 -> 09:30 version, not close-to-open. Gaps are split by size vs ATR10.

| Variant | tr/wk | PF | net $ | $/mo | maxDD $ | worst yr | 2021-24 | 2025 | 2026H1 | 2026Jul-Dec3 | placebo p | DSR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RSI2_A Connors 10/90 + SMA200, both sides | 0.39 | 1.00 | +70 | 1 | 4,538 | 2026 -2,495 | 1.04/+241 | 1.43/+2,324 | 0.69/-1,657 | 0.82/-838 | 0.47/0.33 | 0.04 |
| RSI2_B long only RSI2<5 + SMA200 | 0.14 | 1.73 | +5,139 | 83 | 1,918 | 2024 -417 | 0.73/-528 | 1.74/+1,408 | 18.3/+3,502 | 1.25/+758 | 0.05/0.02 | 0.29 |
| IBS_A long IBS<0.2 | 0.92 | 1.25 | +11,695 | 190 | 6,876 | 2022 -2,117 | 1.02/+622 | 1.87/+6,043 | 1.81/+2,655 | 1.33/+2,375 | 0.09/0.03 | 0.29 |
| IBS_B long <0.2 / short >0.8 | 2.42 | 1.06 | +7,420 | 121 | 7,701 | 2024 -5,424 | 1.00/-88 | 1.33/+6,542 | 0.77/-3,204 | 1.29/+4,170 | 0.27/0.04 | 0.12 |
| BB_A 5m Bollinger 20/2 fade, 1st/day | 4.80 | 0.86 | -12,309 | -200 | 13,689 | 2022 -5,455 | 0.83/-8,489 | 0.90/-1,855 | 0.84/-2,001 | 1.00/+37 | 0.92/0.99 | 0.00 |
| BB_B 15m Bollinger 20/2 fade | 3.69 | 0.87 | -14,094 | -229 | 15,554 | 2022 -6,222 | 0.84/-8,928 | 1.05/+959 | 0.61/-6,442 | 1.02/+317 | 0.94/0.91 | 0.00 |
| VWAP_A z>=2.5 fade, stop 3.5 sd | 2.01 | 0.89 | -2,383 | -39 | 3,525 | 2022 -2,332 | 0.79/-2,670 | 1.17/+785 | 1.24/+502 | 0.63/-999 | 0.59/0.64 | 0.01 |
| VWAP_B z>=3 fade, stop 4 sd | 0.55 | 0.82 | -985 | -16 | 1,253 | 2026 -625 | 0.76/-830 | 1.55/+470 | 0.53/-284 | 0.53/-341 | 0.79/0.73 | 0.01 |
| GAP_A fade 0.1-0.5 ATR gaps to prior close | 2.74 | 0.98 | -1,092 | -18 | 7,505 | 2022 -2,601 | 0.96/-1,498 | 0.88/-1,568 | 1.14/+1,152 | 1.08/+823 | 0.44/0.41 | 0.03 |
| GAP_B fade 0.5-1.0 ATR gaps | 0.77 | 1.25 | +7,247 | 118 | 3,317 | 2024 -2,272 | 0.89/-1,897 | 2.83/+7,385 | 2.31/+3,208 | 0.73/-1,449 | 0.10/0.02 | 0.33 |
| PULL3_A 3 lower closes + SMA200, long | 0.24 | 1.38 | +4,349 | 71 | 2,306 | 2024 -562 | 1.10/+423 | 1.19/+425 | 22.6/+4,366 | 0.82/-866 | 0.09/0.17 | 0.20 |
| PULL3_B 3 lower highs+lows + SMA200 | 0.17 | 0.67 | -3,681 | -60 | 5,234 | 2025 -2,207 | 0.98/-64 | 0.47/-2,208 | inf/+865 | 0.34/-2,274 | 0.80/0.87 | 0.00 |
| ON_A long 18:00 -> 09:30 (overnight drift) | 4.91 | 1.05 | +6,809 | 111 | 9,973 | 2022 -6,236 | 0.99/-642 | 1.11/+2,912 | 1.34/+6,030 | 0.94/-1,492 | 0.16/0.47 | 0.13 |
| ON_B short 09:30 -> 15:55 (inverse) | 4.91 | 1.00 | -285 | -5 | 18,412 | 2023 -8,110 | 0.99/-835 | 0.99/-390 | 0.81/-5,331 | 1.30/+6,271 | 0.48/0.43 | 0.04 |

## Verdict
0 survivors out of 14. No variant clears PF >= 1.15 in all four periods. None has a deflated Sharpe above 0.33, where 0.95 is needed.
- The intraday fades (Bollinger, VWAP z, small-gap fade) lose in 2021-24 and overall. That repeats the 11-23 result, now
  with the literature stops.
- **Overnight drift (legal 18:00 -> 09:30):** +$6.8k over 5 years, but PF 1.05 and a $10k drawdown. It loses 2021-24 and
  Jul-Dec 2026. It is mostly long beta.
- **Nearest miss, IBS_A** (long after an RTH close in the bottom 20% of the day's range, held 18:00 -> 15:55):
  - positive in every period and +$190/mo;
  - but 2021-24 PF is only 1.02, placebo-direction p is 0.09 and DSR is 0.29, which is long-NQ beta in a bull market;
  - 0.9 trades/wk, below the 2-4/wk target.
- **RSI2_B and PULL3_A:** fewer than 0.4 trades/wk. Their totals come from a handful of 2026H1 trades (PF 18 and 22 on 5 and
  9 trades), so they are not evidence.
- **GAP_B (fading gaps of 0.5-1.0 ATR):** won 2025 and 2026H1, then lost Jul-Dec 2026 and 2021-24. That is a regime pattern,
  not an edge.

## Honest limits
- **SMA200 needs 200 days of history.** The data starts 2021-10, so RSI2 and PULL3 only trade from mid-2022 and have very few trades.
- **The daily-hold stops are wide.** They are catastrophe stops at 1 x ATR10, which is 150-350 pts or $300-700 per micro. As
  sized they do not fit the eval daily-loss rules without cutting size.
- **The last period ends 2026-12-03,** the last session in the data.
- **The time placebo cannot judge the every-day rules** (ON_A, ON_B), because every day already trades. They fail it by
  construction, and they also fail the period test.
- **No variant was tuned after seeing results,** and no post-hoc filters were added.
- **No per-trade survivor CSV is written,** since there is no survivor. Per-variant results are in `res_*.json`; the full log is `run.log`.
