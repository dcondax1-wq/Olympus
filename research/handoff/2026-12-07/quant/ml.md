# ML / meta-labeling / ensemble lane: 0 of 5 survive (paper research)
Script: ml_lane.py (numpy logistic + numpy gradient boosting; sklearn not installed). Log: run.log. Pre-registered in the
script docstring before any run: 5 variants, all reported, n_variants=5 used for the deflated Sharpe. Costs in (harness:
1 tick per fill + $1.90 RT). Per 1 MNQ. Walk-forward: refit at each month start on data strictly before that month.

## Variants (per 1 MNQ; periods = 2021-10..2024-12 / 2025 / 2026H1 / 2026Jul-Dec3)
| Variant | Trades/wk | PF by period | Net $ by period | ALL net, $/mo | Max DD $ | Worst year | Placebo p dir/time | DSR | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| A1 logistic next-session direction | 1.55 | 1.04 / 1.14 / 1.39 / 0.74 | +948 / +2,009 / +3,001 / -2,442 | +$3,516, $57 | 4,022 | 2023 -1,827 | 0.39 / 0.13 | 0.23 | NO |
| A2 gradient boosting direction | 1.92 | 0.94 / 1.10 / 1.69 / 0.58 | -2,017 / +1,735 / +5,098 / -6,286 | -$1,469, -$24 | 7,332 | 2023 -3,530 | 0.72 / 0.33 | 0.09 | NO |
| C equal-weight vote of 5 textbook signals | 2.43 | 1.05 / 1.20 / 0.54 / 0.72 | +2,587 / +3,700 / -6,334 / -4,029 | -$4,076, -$66 | 12,945 | 2026 -10,363 | 0.64 / 0.95 | 0.06 | NO |
| B1 meta-label ATLAS (skip bottom-25% P(win)) | 3.77 (base 4.81) | 1.16 / 1.37 / 3.26 / 3.85 | +3,939 / +2,682 / +6,731 / +1,876 | +$15,227, $247 (base +$18,700, $304) | 2,681 | 2023 -807 | random-skip p 0.48 | - | NO |
| B2 meta-label LIT (same rule) | 1.58 (base 2.36) | 1.11 / 0.73 / 1.81 / 2.30 | +1,001 / -872 / +1,910 / +1,454 | +$3,493, $57 (base +$7,745, $126) | 2,853 | 2025 -872 | random-skip p 0.98 | - | NO |

Raw out-of-sample hit rate of the direction models (P>=0.5 = up): logistic 49.8%, boosting 48.4% on 1,055 days: a coin flip.
Daily correlation with LIT / ATLAS: A1 -0.02/-0.01, A2 -0.03/0.00, C 0.00/-0.01 (uncorrelated, but also no edge).

## Exact rules (as tested)
- Features for day D, all known before the 09:30 open: prior RTH return/ATR14, prior range/ATR14, 5-day return/ATR14, prior
  close location, log VIX(D-1), VIX change (D-1 vs D-2), weekday; direction models also the opening gap/ATR14.
  ATR14 = mean of the 14 prior RTH ranges.
- A1/A2: >= 250 training days (predictions start ~Oct 2022). Long if P(up) >= 0.55, short if <= 0.45; enter at the 09:30 open,
  stop 1.0 x ATR14, no target, flat 15:55. A1 = L2 logistic (lambda 1), A2 = 100 trees, depth 2, lr 0.05, min leaf 20.
- C: votes = TSMOM 20d sign, close vs SMA50, Connors RSI(2) <10 / >90, IBS <0.2 / >0.8, gap fade. Trade if |sum| >= 2, same execution.
- B1/B2: label = trade won (current_trades.csv usd_1mnq); features = side, side x (prior return, 5d return, close location),
  range, VIX, VIX change, stop/ATR14, entry-hour sin/cos (no gap: many bot trades are before 09:30). >= 150 past trades.
  Skip when P(win) < 25th percentile of the training-set fitted P. Pass needs: better than unfiltered net in every period
  and random-skip placebo (same skips per month, 1,000 draws) p < 0.05.

## What it means
- Next-session direction from daily facts is not predictable here (49% / 48% hit rate). The 2026H1 profits of A1/A2 are luck
  that reverses in Jul-Dec; placebo and DSR agree.
- The 5-signal textbook vote made money 2022-2025 and lost $10,363 in 2026: regime-dependent, no edge.
- Meta-labeling CUT profit on both bots: ATLAS -$3,473 (no better than skipping 279 random trades, p 0.48), LIT -$4,253
  (worse than random, p 0.98: the model skips the big winners). B1 "filtered all-period pass" is only because ATLAS
  itself passes; the filter adds nothing. Confirms the earlier rejections (L-Q1 2026-12-02, lane D 2026-11-22, meta-labeling
  2026-10-23); now also shown for ATLAS.
- Survivors: none. No per-trade survivor csv. Variant trade files (A1/A2/C/B1/B2 *_trades.csv) kept for audit only.

## Honest limits
- Bot trades end 2026-10-16, so the B rows' last period is Jul to mid-Oct only. NQ data's last session is Dec 3.
- One fixed feature set and threshold per idea; a different set might do differently, but trying many would be overfitting.
- A1/A2 start ~Oct 2022 (250-day warm-up), so their first period is shorter. B warm-up trades (first 150) are all kept.
- Recommendation: do not use ML direction calls or meta-label skips on LIT or ATLAS. Do not re-test without new information
  (for example order flow), not just new models.
