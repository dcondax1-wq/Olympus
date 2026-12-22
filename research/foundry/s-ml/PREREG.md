# s-ml PREREG: walk-forward machine learning done honestly (Strategy Foundry wave 2, lane s-ml, 2026-12-22)

Written and committed ALONE before any model is fit or any result is seen. Research only (paper). Nothing here touches
engine/, server.py, live_model*.json, sizing or arming. Rules of research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md apply.

Source: Marcos Lopez de Prado, "Advances in Financial Machine Learning" (Wiley 2018): triple-barrier labels (ch. 3, ptSl = [1, 1],
daily vol = EWMA std of returns, span 100 = his `getDailyVol` default), meta-labeling (ch. 3.6), purged K-fold with an embargo
(ch. 7), walk-forward backtest (ch. 11-12). One parameter set from the source; hyper-parameters below are fixed here, never tuned.

## Already tested (checked first: docs/TESTED_AND_REJECTED.md, mnemosyne)
- 2026-12-07 quant ML lane A1/A2 (logistic / boosting, next-session direction from daily facts, no GEX, 09:30 -> 15:55, stop
  1 ATR): REJECTED (hit rate 49.8 / 48.4%). 2026-12-07 B1 + WAVE 1211 ml-meta + 2026-10-23 meta-labeling: ATLAS skip gate on
  P(win): REJECTED (win % works against $). 2026-12-21 step 4: daily gauges (GEX, DIX, VIX...) as LIT/ATLAS filters: 0 of 40.
- So this lane does NOT re-run those. It is a **re-test on new inputs / a new design**, flagged as such:
  (1) GEX z / DIX (data/GEX_1d.csv) and the overnight move are new direction features; (2) de Prado's triple barrier (not a
  1-ATR stop with no target); (3) the trade threshold chosen by an inner purged CV on the training folds (A1/A2 used a fixed
  0.55); (4) a new intraday (hourly) horizon; (5) the ATLAS meta-label is trained on the trade's R in $ (a regressor), not on
  win / loss: the exact failure the 1211 study named. Prior evidence says expect FAIL; we test it once, honestly.

## Data (futures only)
NQ 5m 2021-10 -> 2026-12 (data/NQ_5m.csv via tools/quant/harness.py, back-adjusted, roll seams respected); VIX / VXN daily
(prior close); data/GEX_1d.csv (gex, dix; published after the close -> used for day D from D-1). ES 5m exists only from
2025-04-14, so: **the ES-NQ spread feature is EXCLUDED** unless ES history covers 2021-10 onward (data/ltf/ESNT_1m.csv from the
PC export); the run script adds it automatically then (one feature, `esnq1`, defined below) and says so in RESULT.md.
ATLAS trades for the meta-label: research/wave1211/ml-meta/ledger_features.csv.gz (book atlas_fresh_fixed, 3 members, 1,124 trades
2022-01-12 .. 2026-12-02, R net as booked, features computed on bars closed before entry, cut-data checked in that study).

## Events, barriers, costs (the trade = the label, de Prado triple barrier, ptSl = [1, 1])
- D (daily): one event per RTH day at the 09:30 ET bar open. sigma_d = EWMA std (span 100, min 20 obs) of RTH open->close log
  returns of days < D; barrier width W = sigma_d x open price (points). Long or short: stop W, target W, vertical barrier = the
  harness flat 15:55 ET.
- H (hourly): events at 10:00, 11:00, 12:00, 13:00, 14:00, 15:00 ET bar opens. sigma_h = EWMA std (span 100, min 20) of the
  60-minute log returns of earlier hourly events (strictly before t). W = sigma_h x price. Stop W, target W, vertical barrier
  t + 60 min (15:00 events are cut at 15:55 by the harness).
- Every event is simulated BOTH ways once (harness H.simulate, $1.90 a micro round trip + 1 tick slippage every fill). Label
  y = 1 if the long trade's points > 0 else 0. The money of a taken trade = that side's simulated trade.
- $ at **$250 risk a trade, size follows the stop**: usd250 = usd_per_micro x 250 / (risk_pts x $2) (fractional micros; costs in).
  One position at a time per model (events do not overlap by construction).

## Features (all known at the event time; nothing else)
Daily set (for day D, by 09:30): r1 = RTH return D-1 / sigma_d; r5, r20 = close-to-close returns over 5 / 20 days / (sigma_d x
sqrt n); on = (09:30 open D / RTH close D-1 - 1) / sigma_d; onrng = ETH (18:00-09:30) range / ATR14 (ATR14 = mean of the 14
prior RTH ranges); rng1 = RTH range D-1 / ATR14; clv1 = RTH close location D-1 ((C-L)/(H-L)); vol = sigma_d; logvix = ln VIX
close D-1; dvix = VIX D-1 / VIX D-2 - 1; vxnvix = VXN - VIX (D-1); gexz = (GEX D-1 - mean of the prior 252 values) / their std;
dix = DIX D-1; ddix = DIX D-1 - mean DIX D-5..D-1; dow one-hot (Mon..Fri). [esnq1 = ES RTH return D-1 - NQ RTH return D-1, only
when ES covers the span, see Data.]
Hourly set = the daily set plus: h30 = 30-min return / sigma_h; h60 = 60-min return / sigma_h; hopen = return since the 09:30
open / sigma_d; hpos = (price - RTH low so far) / (RTH high - low so far); hrng = RTH range so far / ATR14; htod = minutes since
09:30 / 390.

## Models (5 main + 2 neighbours each = 15 variants; neighbours = sensitivity only, the verdict uses the main)
| id | events | model (sklearn 1.x, fixed) | neighbours |
|---|---|---|---|
| ML1 | D | L2 logistic, C = 0.1, standardized, median-imputed | C = 0.01 / C = 1.0 |
| ML2 | D | HistGradientBoostingClassifier(max_depth=3, max_iter=100, learning_rate=0.05, min_samples_leaf=30, l2_regularization=1.0) | max_depth 2 / 4 |
| ML3 | H | as ML1 | C = 0.01 / 1.0 |
| ML4 | H | as ML2 | max_depth 2 / 4 |
| ML5 | ATLAS meta | HistGradientBoostingRegressor, same settings, target = trade R; features = the 1211 ledger set (all its feature columns, member one-hot) + gexz, dix, ddix | max_depth 2 / 4 |

## Walk-forward (purged, embargo; every reported number is out of sample)
- Refit at each calendar month start on an expanding window of events strictly before the month; drop training events whose
  label ends within 5 trading days of the test month start (purge + embargo 5 days). First test month once >= 252 trading days
  (D, H) or >= 150 trades (ML5) are in the training set. random_state = 0 everywhere.
- **Threshold on training folds only** (never on a test fold): inside each training set, purged contiguous 5-fold CV (5-day
  embargo each side) gives inner out-of-fold predictions. ML1-4: side = sign(p - 0.5), take if |p - 0.5| >= theta, theta from
  {0.00, 0.025, 0.05, 0.075, 0.10}, picked by the largest inner total usd250 with >= 20 inner trades; if the best total <= 0 the
  model stands aside that month. ML5: skip a trade when its prediction is below the q-quantile of the inner out-of-fold
  predictions, q from {0, 10, 20, 30, 40}% (q = 0 = take all), picked by the largest inner total R of kept trades.
- The model is then refit on the whole (purged) training set and applied to the test month with that theta / q.

## ES (second market, untouched)
ML1-4: each month's NQ model and theta applied to ES events with ES's own features (same definitions, ES prices; VIX / GEX the
same). ES 5m starts 2025-04-14, so "ES 2021-25" = 2025-04-14 .. 2025-12-31 only (said plainly). ES full span when the PC export lands.

## Verdict (WAVE2 tiers, on the main variant only; n_variants = 15 for the deflated Sharpe)
- ML1-4 standalone: STRONG / WATCH / FAIL exactly as WAVE2_BRIEF.md (periods = H.PERIODS; OOS months only, so 2021-25 starts
  ~2022-10; placebo = H.placebo side and time, 200 draws; DSR via H.deflated_sharpe; month share; ES; neighbours; prop numbers).
  Holding time: intraday, flat 15:55 (fits every MFFU account).
- ML5 is a FILTER (role "filter"): STRONG-filter = filtered ATLAS beats unfiltered ATLAS in net $ AND PF in every period
  (2021-25 OOS part, 2026 H1, 2026 Jul 1-Oct 16, Oct 17-Dec 2) and a random-skip placebo (same skips per month, 2,000 draws)
  p < 0.05; WATCH-filter = higher total net, better in >= 3 of 4 periods, random-skip p < 0.10, both neighbours higher total
  net; else FAIL. The filtered book's own period numbers are reported too.
- Also reported: OOS AUC (ML1-4 on all OOS events; ML5 Spearman IC of prediction vs R), trades / week, PF, net $, $/month at
  $250 risk, max DD $, 50K / 25K eval pass odds + median days (Builder 50K $91.80: +$3,000 / $2,000 trailing; 25K $63 / $43:
  +$1,500 / $1,000; Rapid 25K $97.20 as the 25K), correlation with live LIT / ATLAS days.

## Re-run (one command; picks up the ES / 1m history automatically when it lands)
`python -X utf8 research/foundry/s-ml/run_ml.py`
