# WAVE 1211 lane ml-meta: DESIGN (pre-registered, committed BEFORE any model is fit or any result is looked at)

Question: from facts known at the entry bar, can a model tell LIT / ATLAS winners from losers OUT of sample well enough to
skip the bad ones and make more money? (Meta-labeling: the strategies' own signals stay; the model only says take / skip.)

## What is new vs the rejected studies (docs/TESTED_AND_REJECTED.md)
- 2026-10-23 meta-labeling (tools/meta_label.py, 102 facts, 10 models): SIZE only (x0.5-1.5), trades to Oct 16, old ATLAS book.
- 2026-11-22 edge-hunt lane D: small size rules on LIT only.
- 2026-12-07 quant hunt "meta-label skip": literature defaults, LIT only.
New here: (1) the owner's indicator set, the WAVE 1211 shared feature set (EMA 9/21/50/200 side on 5m/15m/1h, EMA stacks and
slopes, MACD histogram 5m/15m/1h + 5m divergence, RSI, ADX, HTF trend, distances to PDH/PDL/ONH/ONL/week/VWAP/round 100 in R,
room to the next level); (2) data to 2026-12-03 (the live LIT config via engine/lit.run_x, the current ATLAS book
research/runs/atlas_fresh_fixed.json incl. the live-code replay to Dec 2); (3) a SKIP gate judged in $, eval speed and against a
random-skip placebo; (4) one pooled LIT+ATLAS model next to each strategy alone.

## Trades (fixed, no selection)
- LIT: live_model.json "lit" through engine/lit.run_x (as research/atomic/nemesis.py lit_setup / lit_run), from 2021-11-09 to
  2026-12-03. 2026 on 1m entries (as live), 2021-25 on 5m. Cost: the book's $1.40/micro restated to MFFU $1.90 (minus $0.50/micro).
- ATLAS: research/runs/atlas_fresh_fixed.json (3 members: EMA London pullback, MD MACD-at-sweep, SR NY reclaim; $250 a trade),
  2021-10-19 .. 2026-12-02. Backtest cost as booked; ALSO reported with the measured +4.9 ticks/entry (= $2.45/micro).
- $ for the comparison and the eval sims: every trade at a fixed $250 risk (R x $250 minus the per-trade cost difference above,
  scaled by qty share), so LIT and ATLAS are on one scale. 50K eval sims use $500 a trade.

## Label
win = trade R > 0 (net). The money tests use the trade's actual R.

## Features (only bars CLOSED before the entry bar; data/NQ_5m/15m/1h/1d.csv, VIX/VXN prior close; side-signed so +1 = "with the trade")
ema{9,21,50,200}_{5m,15m,1h}_side, ema21_5m_slope, ema50_1h_slope (in ATR, signed), ema_stack_5m/1h, macd_hist_{5m,15m,1h}
(/ATR, signed), macd_div_5m, rsi14_5m / rsi14_1h (signed: side x (RSI-50)), atr14_5m_pts, atr14_1d_pts, vix, vxn, adx14_5m,
dist_{pdh,pdl,onh,onl,wkh,wkl,vwap,round100}_R (signed by side, in R of the trade), room_to_next_level_R, htf_trend_1h / 1d
(signed), with_trend, prior_day_range_pts, gap_pts, overnight_range_pts (/ daily ATR), news_tier1_within_30m
(data/news history if present, else dropped and said), dow, hour, session (one-hot), risk_pts, stop_vs_atr, plus member
one-hot (ATLAS) and strat one-hot (pooled). NOT used: 1m EMAs (1m bars only in 2026, would split the sample), es_nq_smt (ES
intraday only from 2025-04), sweep_depth (not in the ATLAS book). A cut-data check recomputes the features of 20 random trades
on bars truncated at the entry and must match exactly.

## Models (6 variants, hyper-parameters fixed here, never tuned)
Sets: LIT alone, ATLAS alone, POOLED (LIT+ATLAS).  x  Models: (a) L2 logistic, C = 0.1, standardized, median-imputed;
(b) sklearn HistGradientBoostingClassifier(max_depth=3, max_iter=100, learning_rate=0.05, min_samples_leaf=30, l2=1.0).
Purged expanding walk-forward by calendar month: train = trades whose EXIT is >= 2 days before the test month opens; first test
month once >= 150 training trades. Every prediction used below is out of sample.

## Use: the skip gate (one rule, fixed)
Skip a trade when its predicted p is in the bottom 25% of the predictions the same model gives its own training trades
(threshold from training only). Everything else is taken at the same size.

## Spans
2021-25 (OOS walk-forward months only), 2026 H1 (Jan-Jun = LIT's pick span), 2026 Jul-Oct 16 (LIT check), 2026 Oct 17-Dec 3
(extra forward). For ATLAS / pooled: 2021-25, 2026 H1, 2026 H2 (Jul-Dec 3).

## Pass bar (all must hold for a variant; 6 variants -> Bonferroni alpha 0.05/6 = 0.0083)
1. Skill: OOS AUC > 0.5 over all walk-forward trades with label-permutation p < 0.0083 (labels shuffled within the walk-forward,
   200 permutations for the logistic, 100 for boosting; the whole walk-forward re-fit each time).
2. Money: the skip gate raises net $ AND PF in EVERY span listed above for that strategy (and for both strategies inside POOLED).
3. Placebo: in 2026 H2 (Jul-Dec 3) the gate's net $ beats >= 95% of 2000 random skips of the same count.
4. Eval: the gated version is not worse on Builder 25K pass % within 30 trading days (rolling starts, $250/trade) in 2026.
Anything else = REJECT (an in-sample-only or one-span win is a rejection).

## Reported for every variant
OOS AUC, Brier skill vs base rate, permutation p; for all-trades and gated: trades/week, win %, PF ($), net $, $/month, max DD $,
eval speed (median trading days to pass, pass % / fail % within 10 and 30 trading days) on a Builder 25K (+$1,500 / $1,000 EOD
trailing, locks at +$100) at $250 a trade and a Builder 50K (+$3,000 / $2,000) at $500 a trade, rolling daily starts.
Plus, descriptive only (not a rule): which features the boosting leans on (permutation importance on OOS months).
