# s-litfresh RESULTS: why live LIT stopped working after Oct 16

> Correction 2026-12-26 (s-lit): the "12-22 long" counted below as a live LIT loss was an ATLAS trade (STATE.md 12-22 / 12-25). The verdict does not change.

Research only (trading OFF; engine/, live_model*.json untouched; no orders). PREREG fdb0314d (before any number),
addendum A 75a334e4 (before the fix test). Re-run (~15 s total): `python -X utf8 research/foundry/s-litfresh/part12.py`,
`part3.py`, `part4.py`, `fix.py` -> part12.json / part3.json / part4.json / fix.json. Base = the s-litfilters live replay,
reproduced exactly: H1 +$31,640 PF 4.56 | H2 Jul1-Oct16 +$9,739 PF 2.82 | FRESH Oct17-Dec22 -$1,907 PF 0.01 (14 trades,
1 winner, -8.7R) | 2021-25 -$3,802 PF 0.96.

## Verdict
**Not a data problem, and not ordinary 2026 bad luck. The London window got ~50% more volatile (VIX 21 / VXN 30) and
LIT's setups stopped following through: in FRESH only 21% of trades ever reached +1R (H1 59%, H2 50%, 2021-25 51%).
The displacement filter flipped (formally "filter decay" by the pre-registered rule), and the damage sits in November.
Underneath, FRESH looks like LIT's 2021-25 normal: 27% of real 2021-25 two-month windows were as bad in $.**
The 2026 edge is the unusual part, not FRESH.

The 3 strongest numbers:
1. **Live = replay to the tick**: 5 of 5 live/paper LIT trades in FRESH have the same stop (0 ticks off) and the same exit
   (STOP/STOP/STOP/STOP/BE); 20 of 20 trades rebuilt by hand from the 1m bars agree; every stop was run through by 6-674 ticks
   (MNQ wick bias ~1-2 ticks). The losses were real, not a feed artefact.
2. **Bootstrap**: a FRESH-sized run this bad has **0.8% odds ($) / 0.5% (R)** in H1+H2 resampling (no real 47-session window
   of H1+H2 was this bad: the worst was -$155), but **31% ($) / 8% (R)** in 2021-25 resampling.
3. **Market**: 02:00-08:00 ET range **282 pts vs 199 / 202** (H1 / H2), 5m ATR **31.7 vs 20.9 / 22.6** (0.114% of price vs
   0.076% / 0.075%), VIX 21.4 vs 19.4 / 16.0, VXN 29.8 vs 24.8 / 23.5. Nov 2026 ATR 36 was above every 2026 month before it.

## 1. Market at LIT's window (02:00-08:00 ET), per period
| | H1 | H2 | FRESH | 2021-25 |
|---|---|---|---|---|
| Days | 123 | 76 | 45 | 1,031 |
| Window range, mean / median (pts) | 199 / 162 | 202 / 191 | **282 / 240** | 116 / 99 |
| Window range, % of price | 0.72% | 0.67% | **1.02%** | 0.59% |
| 5m ATR14 (pts / % of price) | 20.9 / 0.076% | 22.6 / 0.075% | **31.7 / 0.114%** | 12.4 / 0.063% |
| Window range / RTH range | 0.54 | 0.62 | 0.56 | 0.46 |
| Overnight range / RTH range | 0.91 | 1.08 | 1.02 | 0.73 |
| Window high = session high | 10% | 18% | **2%** | 12% |
| Window low = session low | 11% | 11% | 18% | 13% |
| Median ET minute of window high / low | 04:45 / 04:10 | 04:47 / 04:30 | 04:50 / 04:50 | 04:40 / 04:15 |
| Trend in window (\|close-open\| / range) | 0.42 | 0.48 | 0.40 | 0.44 |
| VIX / VXN (prior close) | 19.4 / 24.8 | 16.0 / 23.5 | **21.4 / 29.8** | 19.3 / 23.7 |
| Raw LIT setups per day (sweep + shift, no filter) | 2.82 | 2.74 | 2.91 | 2.97 |
| Raw setups reaching +2R before the stop | 34.0% | 32.7% | 28.2% | 33.7% |
| Sweep depth, median (ATR) | 2.09 | 2.05 | 1.76 | 2.24 |
| Displacement, median (ATR) | 0.98 | 0.94 | 0.94 | 1.01 |
| Stop size of raw setups, median (pts) | 41.5 | 45.0 | **61.5** | 24.5 |

Reading: the "overnight market" from the m-study handbook is all of 2026 (0.91-1.08), not new in FRESH. What is new is the
size of the moves (+40-50%) and VIX/VXN up. Setup supply is unchanged (2.9 a day); their raw follow-through dipped (28% vs
33-34%, p = 0.25: not significant on its own).

## 2. Filter funnel and whether each filter still separates
Share of candidates reaching +2R before the stop (5m bars, stop 1 tick past the sweep, to 15:55):
| | H1 | H2 | FRESH | 2021-25 |
|---|---|---|---|---|
| Raw (02:00-08:00) | 347 / 34.0% | 208 / 32.7% | 131 / 28.2% | 3,063 / 33.7% |
| + depth 0.5 | 324 / 34.0% | 190 / 35.3% | 117 / 27.4% | 2,805 / 33.9% |
| + displacement 0.8 | 226 / 35.0% | 125 / 34.4% | 77 / 24.7% | 1,997 / 34.3% |
| + inducement | 165 / 33.3% | 85 / 38.8% | **54 / 22.2%** | 1,427 / 34.6% |
| Traded (after 1m CISD, stop band, rules), win % | 80 / 20% | 40 / 35% | 14 / 7% | 512 / 17% |

Each filter's own job (candidates that pass the other two; pass vs fail +2R rate):
| Filter | H1 pass / fail | H2 pass / fail | FRESH pass / fail | 2021-25 pass / fail |
|---|---|---|---|---|
| displacement 0.8 | 33.3% / 30.1% | 38.8% / 34.7% | **22.2% / 35.5%** (flipped) | 34.6% / 31.6% |
| inducement | 33.3% / 39.3% | 38.8% / 25.0% | 22.2% / 30.4% | 34.6% / 33.5% |
| depth 0.5 | 33.3% / 45.5% (n 11) | 38.8% / 0% (n 10) | 22.2% / 33.3% (n 3) | 34.6% / 29.3% |
Pass rates are steady (displacement lets 63-69% through in every period; inducement 68-73%; depth 90-95%): the filters did not
start letting more through; the setups they pick went bad. Filtered setups FRESH 22.2% vs H1+H2 35.2% (p = 0.066).
By month the filtered rate was 10% in **November** and 44% in December (Jan-Oct 2026: 22-44%). Displacement buckets in FRESH:
0.8-1.2 ATR 19% and 1.2-2.0 ATR 26% vs 31-42% in H1/H2 - the strong-candle setups are the ones that failed.

Trade shape: share of trades that ever reached +1R = 59% H1, 50% H2, **21% FRESH**, 51% 2021-25; +2R = 33% / 38% / **7%** / 24%.
Targets were not further away (median 6.1R / 5.0R / 5.8R): price simply did not move our way.

## 3. Data seam at Oct 16 (TradingView NQ1! -> NinjaTrader MNQ)
| Check | Result |
|---|---|
| Duplicate / off-grid stamps (5m, 1m) | 0 / 0 |
| 02:00-08:00 bars per day | 72 of 72 on 100% of days, all periods; no 5-60 min holes inside sessions |
| 1m coverage (LIT manages on 1m only on fully covered days) | H1 99.2%, H2 100%, FRESH 100% of days |
| Roll NQZ26 -> NQH27 (12-11) | no jump at the switch; biggest Dec 8-14 gap = the Sunday 12-13 18:00 open (127 pts, 3.3 ATR), a real gap |
| MNQ vs NQ wicks (TV MNQ1! vs NQ1!, Aug 23 - Oct 16, 10,875 bars) | MNQ bar range +0.43 pt (SEAMS.md: +0.63); every FRESH stop was run through by >= 6 ticks |
| Volume | MNQ volume after the seam (median 5m bar 7,091 vs 755-773): no live LIT filter reads volume |
| Rebuild by hand (6 last H2 + all 14 FRESH trades, own 1m walk, no engine call) | 20/20 fills inside the fill bar; 20/20 exits explained (STOP first, BE after 1R, cut / EOD) |
| Live / paper fills vs replay (d-review trades_labeled.csv, +276.75 before the roll) | 10-27, 10-28, 11-16, 12-03, 12-15: stops 0 ticks off, entries 0 / 0 / 3 / 0 / 5.7 ticks, same exits |
| Live trades the replay does not have | 10-19 paper short (BE, -$14) and 12-22 long (STOP, -$196): live did slightly worse than the replay, not better |
Verdict on data: **clean**. The FRESH bars are the bars the bot really traded.

## 4. Bad luck?
| Pool (stationary block bootstrap, block 10 sessions, 20,000 draws, 47-session window) | P(net <= -$1,907) | P(R <= -8.7R) | Real windows this bad | P(<= 1 winner in 14) |
|---|---|---|---|---|
| H1+H2 2026 (mean window +$9,441 / +20.8R) | **0.8%** | **0.5%** | 0 of 160 (worst -$155) | 10.1% |
| H1 only | 0.5% | - | 0 (worst +$1,612) | 19.8% |
| 2021-25 (mean window -$167 / +0.5R) | **31%** | **8.3%** | 27% ($) / 8.6% (R) | 29% |
"Almost every trade lost" alone is not rare (LIT wins 20-35% of trades: <= 1 winner in 14 is 10%); the size of the loss with
no runner is (0.5-0.8% under 2026 conditions).

## Fix test (addendum A; LIT rule: pick on H1, check on H2, both better than live)
| Variant | H1 n / PF / net | H2 n / PF / net | FRESH n / PF / net | 2021-25 n / PF / net | Pass |
|---|---|---|---|---|---|
| LIVE | 80 / 4.56 / +$31,640 | 40 / 2.82 / +$9,739 | 14 / 0.01 / -$1,907 | 512 / 0.96 / -$3,802 | - |
| VS1.3 pause when 20-day window range >= 1.3x 120-day | 57 / 4.74 / +$22,219 | identical (0 days hit) | 7 / 0.03 / -$875 | 473 / 1.00 / -$44 | **NO** (H1 -$9,421) |
| VS1.5 | 77 / 4.37 / +$29,788 | identical | identical (0 days hit) | 495 / 0.97 / -$3,403 | **NO** |
A volatility pause would have halved FRESH's loss but costs a third of H1 (March 2026 was a vol spike LIT made money in).
Displacement OFF (s-litfilters) is the same story: +$5,693 FRESH, -$6,573 H1 / -$11,161 H2. **No fix passes; no yes/no card.**

## What it means (plain)
- The bot did exactly what the backtest says, tick for tick. Nothing is broken in the data or the code.
- Since mid-October NQ moves ~50% bigger in London and VIX/VXN are up. LIT's setups still appear (3 a day) but most trades
  never got even 1R in our favour before the stop, worst in November.
- 2026 Jan-Oct was LIT's golden stretch; 2021-25 LIT was flat (PF 0.96) and FRESH looks like a normal 2021-25 stretch.
  Expect LIT to be closer to break-even than to H1's +$5,191/month until the edge shows up again.
- Nothing to change: the one rule that would have helped (pause in a vol shock) fails the 2026 check. Keep trading OFF as
  ordered; when it returns, watch the share of trades reaching +1R (normal 50-59%; FRESH 21%).
