# Foundry lane ORDER FLOW: pre-registration (day-1221-f-orderflow, 2026-12-21)

Written and committed BEFORE any run on any data (this file alone in its commit; the hash is the proof). Paper research only:
nothing here trades, sizes, arms or touches engine/, server.py or live_model*.json. Rules: research/foundry/WAVE_BRIEF.md.

## What is NOT repeated (already failed on the PC's tick year or the same data)
| idea | where | why not here |
|---|---|---|
| LF large-lot FADE | of2 12-07, PC year 132 tr PF 0.75 | brief: do not repeat (S10 below FOLLOWS blocks instead, a different trade) |
| DF delta flip after a sweep | of2, PC year 70 tr PF 1.39, H2 negative | brief: do not repeat |
| HC / HP first-hour CVD continuation (+ C1-C3, HC2) | hcmaster 12-09, PC year PF 1.22 | brief: do not repeat |
| TRIDENT sweep + delta flip, VIX target | of2 / PC year | brief: do not repeat |
| POSEIDON drive + stacked imbalance | PC year 78 tr PF 1.14 | failed on the full year already |
| IB break on delta, sweep-and-go, VWAP pullback (ofcont) | PC year IB PF 0.76, SG 1.08 | failed on the full year already |
| order flow as a LIT / ATLAS filter (40+ variants) | 11-30, 12-02, 12-07, 12-10, 12-15 | not a strategy; every version removed LIT's best trades |
| 80% rule, prior POC, VA fades, LVN (B1/OF3), prior-session delta (PD), opening drive / ORB | 11-23 program, ofhunt | price-level ideas already graded; not order-flow-first |

**Re-test on new data** (tested only on 44-110 days of 5-minute summaries; the 1-minute year + book materially changes the test):
S01 (S1 / P6d were at PDH/ONH or on 38 days), S02 (AS / AK never fired on 5m; 1m pending), S03 (S3 / P5 on 44 / 38 days),
S04 (EX on cloud days), S05 (P6c descriptive on 38 days). **New** (never tested, need the book or 1m big-trade counts):
S06-S11.

## Data (the PC's export, docs/EXPORT_ALL.md on branch day-1221-exportall; loaders in tools/data_pull_private.py)
`data/of_private/ofx/<ROOT>/<YYYY-MM>/<ROOT>_<day>_{m1,fp1,bk1}.csv.gz`, ROOT = NQ (and ES where recorded).
- m1: t (minute open, unix s UTC), o h l c, d (= buy - sell), vol, buy, sell, unk, n, nb, ns, vwap, mx, b1b b1s v1b v1s (trades >=
  10 NQ / 25 ES lots), b2b b2s v2b v2s (>= 50 NQ / 100 ES).
- fp1: t, k (price = k x 0.25), a (bought at the ask), b (sold at the bid), u, n.
- bk1: t, n, bid5, ask5, imb (5-level), bmax, amax, pull_b, pull_a, stack_b, stack_a, spread, imb1 (top of book), ofi (Cont-
  Kukanov-Stoikov), dep1.
**2021-25 is impossible for order flow** (no ticks exist before the PC's year); every 2021-25 line reads "n/a: no order flow".

## Common rules (all strategies, frozen)
- Session = RTH minutes with bar open 09:30..15:59 ET. A day is used only if it has >= 300 RTH minutes and its median RTH minute
  volume is >= 25% of the median over the previous 10 used days (the roll / thin-file guard). Weekends skipped.
- CVD(m) = sum of d from 09:30 through minute m. VWAP(m) = sum(vwap x vol) / sum(vol) from 09:30. RTH high / low so far =
  over minutes 09:30..m-1 unless said otherwise. "5-min setup extreme" = highest high / lowest low of minutes m-4..m.
- Signal known at the CLOSE of minute m; market entry at the OPEN of minute m+1, filled 1 tick worse. Stop = a stop order at the
  stated price (a minute that opens beyond it fills at its open), exit filled 1 tick worse. Target = limit at the stated price,
  filled when the minute trades through it, also 1 tick worse (brief: slippage every fill). Stop checked before target in the
  same minute. Flat at the open of the 15:55 minute (1 tick worse). No signals after 15:30 unless a tighter window is stated.
- At most 1 trade a day per strategy (the first valid signal), one position at a time. A trade whose risk (entry fill to stop)
  is under 1.00 point, or whose entry fill is already beyond the stop, is skipped (written now, not after a look).
- Target 2R from the entry fill unless the strategy says otherwise (no source gives one).
- Costs: $1.90 per micro round trip + 1 tick slippage every fill. $ per micro: NQ $2/pt (MNQ), ES $5/pt (MES).
- $ reported at **$250 risk a trade, size follows the stop**: micros = floor(250 / (risk_pts x $/pt + 1.90)), 1..40.
- 5-minute footprint bars (S03, S04) = fp1 + m1 summed over the clock 5 minutes 09:30-09:34, 09:35-09:39, ...; the signal is known
  at the close of the 5-minute bar, entry at the next minute's open.

## The 11 strategies (ONE main parameter set each; neighbours = main parameter one step down / up, for sensitivity only)

**S01 DIV - CVD divergence at a new session high / low.** Source: Michael Valtos (Orderflows, "delta divergence"), Axia Futures
footprint course; topic 2 of research/writeups/orderflow-program-2026-11-23.md. 10:00-15:00. Short: minute m makes a new RTH high
(high(m) > RTH high so far); P = the minute that set the previous RTH high; m - P >= G minutes; CVD(m) < CVD(P). Stop 1 tick above
the 5-min setup extreme, target 2R. Long = mirror at a new RTH low with CVD(m) > CVD(P). **G = 15** (neighbours 10 / 20; the source
gives no number: 15 min = three 5-minute bars, a separate swing).

**S02 ABS - absorption at the session extreme.** Source: Axia Futures ("absorption: heavy aggression, no price progress"), Jigsaw
Trading absorption teaching. 10:00-15:00. Short: minute m makes a new RTH high, vol(m) >= **2.0** x mean vol of the 20 previous RTH
minutes, d(m) / vol(m) >= +0.20 (buyers aggressive), close(m) <= low(m) + 0.5 x (high(m) - low(m)) and close(m) <= high(m) - 2
ticks. Stop 1 tick above high(m), target 2R. Long = mirror at a new RTH low (d / vol <= -0.20, close in the upper half). Main volume
multiple **2.0** (neighbours 1.5 / 2.5).

**S03 STK - stacked imbalances, continuation.** Source: NinjaTrader 8 Order Flow Volumetric bars (diagonal imbalance), Jigsaw /
Axia "3 stacked imbalances at 300%". 5-minute footprint bars, 09:35-15:30. Buy imbalance at price k: a[k] >= R x max(b[k-1], 1)
and a[k] >= 10. Sell imbalance at k: b[k] >= R x max(a[k+1], 1) and b[k] >= 10. Long: the bar has >= 3 consecutive buy-imbalance
prices, no 3-stack of sell imbalances, and closes up (c > o). Entry next minute open, stop 1 tick below the 5-minute bar's low,
2R. Short = mirror. **R = 3.0** (neighbours 2.5 / 3.5).

**S04 EXH - exhaustion print / finished auction at the extreme.** Source: Valtos exhaustion print ("single-digit volume at the
high on the ask"), Dalton / Steidlmayer finished auction. 5-minute footprint bars, 10:00-15:00. Short: the bar's high is a new RTH
high, ask volume at the bar's high tick <= **X = 9**, bar volume >= mean of the previous 6 bars, close < high. Stop 1 tick above
the bar high, 2R. Long = mirror (bid volume at the low tick <= X at a new RTH low, close > low). Neighbours X = 6 / 12.

**S05 CVDC - CVD confirms the breakout (trend confirmation).** Source: Axia Futures / Valtos "CVD confirming the move" (the
opposite reading of S01). 10:30-15:00. Long: minute m makes a new RTH high, CVD(m) > max CVD of all earlier RTH minutes, and
close(m) >= high(m) - **0.25** x (high(m) - low(m)) (strong close). Stop 1 tick below the 5-min setup extreme, 2R. Short = mirror.
Neighbours close fraction 0.15 / 0.35.

**S06 OFI - order-flow imbalance burst (book).** Source: Cont, Kukanov & Stoikov (2014), "The price impact of order book events",
J. Financial Econometrics. 09:45-15:30. z(m) = ofi(m) / sd(ofi of the 60 previous RTH minutes) (needs >= 30). Long: z >= **2.0**,
imb1(m) >= 0 and d(m) > 0. Short = mirror. Stop 1 tick beyond the 5-min setup extreme, no target, out at the open of minute m+6
(the paper's impact is short-lived; 5 minutes held). Neighbours z 1.5 / 2.5.

**S07 BKI - 5-level book imbalance before a move.** Source: Gould & Bonart (2016), "Queue imbalance as a one-tick-ahead price
predictor in a limit order book", Market Microstructure and Liquidity; Cartea, Donnelly & Jaimungal (2018), "Enhancing trading
strategies with order book signals". 09:45-15:30. Long: imb >= **0.30** in each of minutes m-2, m-1, m and close(m) > close(m-3).
Short = mirror (imb <= -0.30, close(m) < close(m-3)). Stop 1 tick beyond the extreme of minutes m-2..m, 2R. Neighbours 0.20 / 0.40.

**S08 PULL - offers pulled at a breakout (DOM pulling / stacking).** Source: Jigsaw Trading DOM "pulling & stacking" teaching
(liquidity pulled ahead of price = the path of least resistance). 10:00-15:30. Long: close(m) > highest high of minutes m-30..m-1,
pull_a(m) >= **2.0** x mean pull_a of minutes m-60..m-1 (and >= 1), pull_a(m) > pull_b(m), stack_b(m) >= stack_a(m). Short =
mirror. Stop 1 tick beyond the 5-min setup extreme, 2R. Neighbours 1.5 / 2.5.

**S09 WALL - a big resting order holds (iceberg / wall absorption).** Source: Christensen & Woodmansey (2013), "Prediction of
hidden liquidity in the limit order book of GLOBEX futures", J. of Trading; Jigsaw / Bookmap "big size on the offer holds".
10:00-15:30. Short: high(m) >= highest high of m-30..m-1 minus 1 tick (a test of the 30-min high), amax(m) >= **4** x median amax
of m-60..m-1, d(m) > 0 (buyers hit it) and close(m) < open(m) (price did not go through). Stop 1 tick above high(m), 2R. Long =
mirror with bmax at the 30-min low, d < 0, close > open. Neighbours 3 / 5.

**S10 BLK - follow the big trades (block following).** Source: tape-reading "follow the large lots" (Jigsaw "Large Trades",
Bookmap large-lot teaching); the FADE (LF) already failed, this is the follow. 10:00-15:30. net(m) = v1b - v1s (trades >= 10 NQ /
25 ES lots). Threshold = the **99th** percentile of |net| over all RTH minutes of the 5 previous used days (needs >= 3 days). Long:
net(m) >= threshold, close(m) > open(m), close(m) > VWAP(m). Short = mirror. Stop 1 tick beyond the 5-min setup extreme, 2R.
Neighbours percentile 98 / 99.5.

**S11 IBOF - failed initial-balance break with trapped aggressors.** Source: Trader Dale, "Order Flow: Trading Setups" (failed
breakout with trapped buyers / sellers); Dalton, Mind Over Markets (initial balance = first hour). IB = high / low of 09:30-10:29.
10:30-14:00. Short: the first minute whose high > IBH starts a break; D_out = sum of d over minutes of the break that CLOSE above
IBH; if within **N = 5** minutes of the break start a minute closes back below IBH and D_out > 0, short at the next open. Stop 1
tick above the highest high since the break start, target = IB midpoint (Dalton: rotation back through the IB). Long = mirror at
IBL (D_out < 0). One break episode per side per day; first trade of the day only. Neighbours N = 3 / 10.

**Variant count: 11 strategies x 3 (main + 2 neighbours) = 33.** ES runs the same 11 main rules as the gauntlet's second-market
check (not counted as selection).

## Periods and the gauntlet (verdict uses the main parameter set only)
- OF-A / OF-B = the first / second half of the used NQ order-flow days (by day count). H.PERIODS windows (2026 H1, 2026 Jul 1-Oct
  16, FRESH Oct 17-Dec 17) are reported where they hold >= 20 used days; 2021-25 = n/a (no order flow exists).
- SURVIVOR needs ALL: net > 0 and PF >= 1.15 in OF-A, OF-B and every H.PERIODS window with >= 20 days; placebo p < 0.05 for random
  side AND random time (200 draws each, same simulator; time = same time of day on a random other used day within +-20 calendar
  days); deflated Sharpe >= 0.95 on the daily $ series with n_variants = 33; ES net > 0 over all ES days (no ES order flow
  recorded = FAIL "ES not recorded", reported as such); both neighbours net > 0 over the whole year; no month > 40% of the profit;
  2-4 trades a week (outside = FAIL as a standalone, said plainly).
- Also reported: max drawdown, 50K / 25K eval pass % and median days (rolling start on every used day, $250 a trade, closed-trade
  P&L, Builder 50K +$3,000 / $2,000 EOD trailing locked at +$100 / $1,000 soft day; Builder 25K +$1,500 / $1,000 / $600 soft;
  owner prices 50K $91.80, 25K $63), correlation with live LIT / ATLAS days (H.corr_with_current, overlap to 2026-10-16).

## Smoke runs (never a verdict)
- Synthetic m1 / fp1 / bk1 days (code test only).
- The cloud's 110 real days of 5-MINUTE summaries (2026-07-23..12-11, data/pc_days after tools/of_backfill.py restore): the same
  rules on 5-minute rows (minute windows become bar counts, ceil(minutes / 5)); S06-S09 cannot run (no book); S10 uses the 5m
  signed b10. These days were seen by earlier lanes: IN-SAMPLE SMOKE, never a verdict.

## The one command for the PC's data
`python -X utf8 research/foundry/orderflow/run.py` (reads data/of_private after `python -X utf8 tools/data_pull_private.py`;
writes results.json + RESULT_REAL.md). Rules above stay frozen.
