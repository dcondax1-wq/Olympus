# m-learn PREREG: how much can a model learn from order flow? (Fri 2026-12-25, written before any model was fit)

Method lab. Crypto numbers teach method; none of them is an NQ result. Paper research, nothing live is touched.
Seen before writing: file formats, row counts, NQ bar counts, NQ's long-run 5m volatility. No forward return was looked at.

## Already tested (not repeated)
s-ml (12-22, NQ price / VIX / GEX features, AUC 0.50-0.53, 0 of 5), quant ML 12-07, meta-labels, learned exit 12-01. New here: real
aggressor side, seven years, the question "what does FLOW add over price", skill per year, model ageing, and one carry-over look at NQ.

## Data
- BTCUSDT and ETHUSDT perpetual futures, 2020-01 .. 2026-11, data.binance.vision: monthly aggTrades (every trade, taker side; `agg.c`
  condenses each month to per-minute sums, taker orders rebuilt from prints with the same millisecond and side) and 1m klines
  (OHLC, volume, taker-buy volume; used as the cross-check of agg.c and for OHLC). Nothing raw or per-minute is committed.
- China futures: only if lane m-futures reports that the license allows it before 17:30 ET; otherwise not used.
- NQ: 5m bars with buy / sell volume from real ticks, branch night-1215-ofdata, 2026-07-23 .. 2026-11-26 (the "91 sessions"; the file
  named in the brief, of_bars5m.parquet, holds only 53 day files = 42 full sessions, so the fuller store is used). Used ONCE, at the end.

## Decisions and targets
Every 5 minutes, at the close of a 5m bar, per coin. Horizons h = 1, 5, 15, 60 minutes. Entry = open of the next minute, exit = open h
minutes later. Label y = 1 if that return > 0 (zero returns dropped from training). Features use only minutes already closed.

## Features (all scaled by trailing volatility / trailing size, no price levels)
- P (price, volume, clock): returns over 1, 5, 15, 60, 240 min / sigma; close location in the last 5, 60, 240 min range; range; fast / slow
  volatility; relative volume; hour (sin, cos), weekend.
- F (flow): (taker buy - taker sell) / volume over 1, 5, 15, 60, 240 min, each / its trailing rms; the lagged 5m value; flow minus price
  (scaled flow - scaled return) at 5, 15, 60 min = "absorption"; relative number of trades.
- R (trade level, from every trade): net taker flow by order size (<5k, 5-50k, 50-500k, >500k USD) over 5 and 60 min; order-count
  imbalance; swept-levels imbalance; last-10-seconds imbalance; largest order signed.
Sets: P, F, PF, PFR. (Tree splits decide themselves; nothing is selected on test data.)

## Models (fixed here, never tuned)
- L: L2 logistic regression, C = 0.01, features clipped at +-5 and standardized on training rows.
- T: LightGBM, 300 trees, learning rate 0.03, 31 leaves, min 2,000 rows a leaf, 0.7 feature and row sampling, lambda 10.
- N: small causal 1-D conv net (torch, CPU, under 20k weights) on the last 60 one-minute bars x (return, range, relative volume,
  flow imbalance, relative trade count), one output per horizon, 3 epochs, one seed. Set = PF information.
BTC and ETH pooled in one model, reported per coin.

## Walk-forward, purge, embargo
Train on everything up to the end of year Y (Y = 2020 .. 2025), drop training rows whose label ends within 2 days of the test start
(purge + embargo), test on EVERY later year. Main numbers = year Y+1 (never seen). The other cells of the matrix = ageing.
No inner tuning, so no inner folds are needed.

## Measures
1. Skill: IC = Spearman correlation of the score with the forward return / sigma, per year and coin; AUC. p one-sided from daily
   values (rank-product mean per day, both coins averaged), Newey-West 5 lags, 2021-2026 together.
2. What flow adds: the daily difference IC(PF) - IC(P), and IC(PFR) - IC(PF). Same p.
3. Money: hold h minutes when |score - 0.5| is above its own trailing-30-day 90th (main) / 99th percentile (known at the time), one position
   a coin, no overlap. Gross bp a trade, then net after (a) real crypto taker cost 5 bp + 0.5 bp slip a side = 11 bp a round trip;
   (b) "MNQ-like" cost: MNQ's $1.90 + 1 tick a fill = 1.45 points = 0.065 of NQ's 5m day-session standard deviation (22.2 points, 2021-26),
   applied as 0.065 x the coin's trailing 30-day 5m standard deviation. (b) answers "would the skill pay if trading it were as cheap as MNQ?"
   p from daily net returns.
4. Fading: IC per calendar year (slope over the 6 years), and IC by model age (years since the training end).
5. Latency (descriptive): the same main trades entered at +1 s, +5 s, +60 s.
6. Leak checks: labels shuffled by day (IC must be ~0) for L and T at 5 min; a planted "peek one bar ahead" feature must light up.

## Test count
Skill 3 models x 4 horizons = 12 (PF). Flow added: PF-P 2 x 4 = 8; PFR-PF 2 x 4 = 8. Money: 12 x 2 thresholds x 2 costs = 48.
NQ look 12. Total 88. Raw p reported for all; Holm inside each family; the captain corrects the wave.
Skill "kept" = Holm p < 0.05 AND IC > 0 in at least 5 of 6 years AND both coins. Money "kept" = same rule on net return.

## The ONE NQ look (frozen now; run once, no change after)
- Transfer models use only what our NQ 5m bars hold: o, h, l, c, volume, buy, sell. The same P and F ideas on 5m bars (1, 3, 12, 48 bars,
  no clock features because crypto has no open). Trained on BTC + ETH 2020-01-01 .. 2026-07-20 (ends before the first NQ day). L and T, horizons 5, 15,
  60 min, sets PF and P = 12 numbers.
- **Primary** = the PF model (L or T) and horizon with the highest 2021-2026 walk-forward p-value rank (largest daily IC t) on crypto
  with this same feature set. Its NQ IC over all bars, one-sided p < 0.05, daily blocks (session = 18:00 ET day). The rest is secondary.
- NQ rows need 48 earlier bars and a label window with no session break; bars across a contract change (jump between day files over 8 sigma
  in September) are dropped. Entry = open of the next 5m bar. Also shown: day session only, and the top-10% rule after $2.90 a micro.
- Reading: PASS = "the pattern carries over, worth a frozen test on the PC's tick year". FAIL = "crypto flow skill does not carry to NQ in
  this sample". Neither is a trading rule. The smallest IC the sample could have shown (power) is reported beside it.

## Amendment 1 (2026-12-25 ~16:00 ET, before the NQ look; asked for by the captain after lane a-reader's finding)
The recorder changed futures contract inside session 2026-09-11 (a jump of about 299 points). Sessions 2026-09-11 and 2026-09-14 are left out. So
the jump cannot leak into the trailing volatility either, features are computed separately before 09-11 and from 09-15 on, each part with a
300-bar warm-up. This replaces the "8 sigma jump between day files" rule (kept as a printed check). All NQ sessions were used by earlier studies: the
look is one frozen, in-sample look, grade C at most, never a pass for trading.
Also logged: crypto results are always shown beside the price-only model; two baselines (last bar's sign, always long) were added on z-skeptic's checklist.

## Amendment 2 (2026-12-25, before the NQ look; makes the bar stricter)
A dry run on made-up random-walk bars gave t = +3.0 once. 26 more random paths: t of the primary averages about +0.2 with a spread of about 1.2 (textbook:
0 and 1), so the daily-block p is a little too friendly on one short sample. The primary now needs BOTH the pre-set p < 0.05 AND an IC above the 95th percentile of
120 random-walk paths (seeds 0-119, `null.py`, same bars-per-session, day / night volatility and flow-return link). Nothing else changes.
