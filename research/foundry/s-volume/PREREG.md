# Foundry wave 2, lane S-VOLUME: volume / VSA / Wyckoff from bars - PRE-REGISTERED

Written 2026-12-22 BEFORE any run in this lane (this file alone in its commit; the hash is the proof). Paper research only:
nothing here trades, sizes, arms or touches engine/, server.py, live_model*.json. Rules: research/foundry/WAVE_BRIEF.md +
WAVE2_BRIEF.md (wave 2 wins: no trade-count rule, any holding time, STRONG / WATCH / FAIL tiers).

Sources: Tom Williams, *Master the Markets* (TradeGuider, 1993/2005) = VSA: "no demand", "no supply", "stopping volume /
selling climax", "buying climax"; R. D. Wyckoff course (1931) as taught by H. Pruden, *The Three Skills of Top Trading* (2007) and
D. Weis, *Trades About to Happen* (2013) = spring / upthrust of a trading range; the volume-confirmed breakout (W. O'Neil, *How to
Make Money in Stocks*: breakout on volume >= 40-50% above average; Wyckoff "sign of strength" on expanding volume).

## 1. Checked first (never repeat)
| idea | where | status here |
|---|---|---|
| Wyckoff spring / upthrust, 5m, box = prior 3 sessions, low-volume pierce, close back within 3 bars, 2R | ICT lab 2 (TESTED_AND_REJECTED 2026-11-25; S_WYCKOFF 21 trades in 5 years, +$43/mo) | **not re-run**. Only the classic DAILY trading-range version (W4 below) is new: a different timeframe, range and target (range opposite side) |
| PDH/PDL sweep + climax volume gate | E2 2026-11-13 ("the volume gate makes it worse") | not re-run; W3 is a VSA climax at a 20-bar extreme with a close-location rule, no sweep level |
| ORB + volume | E2, ICT lab 2 (ORBV +$63) | not re-run; W5 is a 20-bar high/low breakout at any time 09:45-15:00, not the opening range |
| LVN / HVN / POC / single prints / volume profile (5m + 1m) | order-flow round 2 2026-11-23, foundry auction 12-21 | not re-run (the 1m "second look" below is a close-location-of-volume confirm inside one VSA bar, not a profile level) |
| absorption, CVD divergence, delta (order flow) | foundry orderflow lane | not re-run (needs aggressor data; bars only here) |
| no demand / no supply, VSA climax bars, daily volume breakout, daily Wyckoff range | mnemosyne + grep: no match | **new** |

## 2. Common mechanics (all rules, NQ and ES identically, frozen)
- Data: data/NQ_5m.csv, data/ES_5m.csv (TradingView NQ1!/ES1!, ES only from 2025-04-14) via tools/quant/harness.py; daily bars =
  data/<SYM>_1d.csv. Trade sim = H.simulate on 5m bars (costs $1.90 a micro round trip + 1 tick every fill, stop before target,
  roll seams). Volume = the bar's volume as exported.
- Averages: avgV(n) / avgR(n) = mean volume / mean range (high - low) of the n bars BEFORE the signal bar (not including it).
  Intraday rules use the previous 20 RTH 5m bars of the series (RTH = bars starting 09:30-15:55 ET; across sessions), so the
  overnight's thin bars never enter the average. Daily rules use the previous 20 daily bars.
- Close location CL = (close - low) / (high - low) (0 = closed on the low, 1 = on the high).
- Intraday window: the signal bar starts 09:45..14:55 ET (the 09:30-09:40 bars are never signal bars: the open's volume is a
  clock effect, not VSA). Signal known at the signal (or confirmation) bar close; entry = market at the next 5m bar open. Flat
  at 15:55 ET if neither stop nor target hit. At most 1 trade per rule per day per side; one position per rule at a time.
- Daily rules: signal known at the daily close (16:00 ET bar close of day D); entry = market at the first 5m RTH bar of day D+1
  (09:30 open). Exit = stop, target, or the 09:30 open of the 10th trading day after entry (time exit). Holds overnight and over
  weekends. One position per rule at a time.
- Stops (Williams / Wyckoff give the invalidation = the bar's extreme): 1 tick beyond the setup's extreme as stated per rule.
  Skip if the stop distance < 4 ticks (any rule).
- Target: the sources give none for VSA bars -> 2R from the fill (one target). W4 uses the range's far side (Wyckoff's target).
- Size: $250 risk a trade, micros = floor(250 / (risk_pts x $/pt + 1.90)), min 1, max 40 (MNQ $2/pt, MES $5/pt). Results in $.

## 3. The rules (main parameter set; neighbours = main one step down / up, sensitivity only, verdict = main only)
| id | rule (source) | exact definition | stop | target | main / neighbours |
|---|---|---|---|---|---|
| W1 | No demand / no supply, 5m (Williams) | ND: up bar (close > previous close), narrow spread (range < avgR(20)), CL <= 0.5, volume < each of the previous K bars' volume, background weak (close < SMA20 of closes). Confirmed when the NEXT bar closes below the ND bar's low -> short. NS = mirror (down bar, narrow, CL >= 0.5, volume < previous K, close > SMA20, next bar closes above NS high) -> long. | 1 tick beyond the extreme of the ND/NS bar + confirm bar | 2R | K = 2 (Williams: "less than the previous two bars") / 1, 3 |
| W2 | No demand / no supply, daily (Williams) | W1 on daily bars (SMA20 of daily closes, avgR(20) daily, confirm = next day closes beyond). | as W1 (2-day extreme) | 2R, 10-day time exit | K = 2 / 1, 3 |
| W3 | Climax / stopping volume, 5m (Williams) | Selling climax: volume >= M x avgV(20), range >= 1.5 x avgR(20), low = lowest low of the last 20 bars (incl. this), CL >= 0.5 (closes off the low: supply absorbed) -> long. Buying climax = mirror (new 20-bar high, CL <= 0.5) -> short. | 1 tick beyond the climax bar's extreme | 2R | M = 2.0 ("ultra high") / 1.5, 2.5 |
| W3D | Climax / stopping volume, daily | W3 on daily bars (20-day extreme, avgV/avgR over 20 days). | as W3 | 2R, 10-day time exit | M = 2.0 / 1.5, 2.5 |
| W4 | Wyckoff spring / upthrust, daily trading range (Wyckoff, Pruden, Weis) | Range = high / low of the N daily bars before day D. Spring: low(D) < range low, close(D) > range low, volume(D) < avgV(20) (low-volume test; Weis "spring on light volume"). Long. Upthrust = mirror. | 1 tick beyond D's extreme | the range's far side (the Wyckoff objective), 10-day time exit | N = 20 / 10, 30 |
| W5 | Volume breakout, 5m (O'Neil / Wyckoff SOS) | Bar closes above the highest high of the previous 20 bars with volume >= M x avgV(20) and CL >= 0.5 -> long; mirror short (below the 20-bar low, CL <= 0.5). | 1 tick beyond the breakout bar's opposite extreme | 2R | M = 2.0 / 1.5, 2.5 |
| W5D | Volume breakout, daily | W5 on daily bars (20-day high/low, avgV(20) daily). | as W5 | 2R, 10-day time exit | M = 1.5 (O'Neil "40-50% above average") / 1.25, 2.0 |

Variants on NQ: 7 rules x 3 = **21** (+ the 7 mains replayed on ES as the second-market check, not new selections).

## 4. The 1-minute volume-at-price second look (2026 only; descriptive, NOT a verdict)
Data/NQ_1m.csv (TradingView, from 2025-12-28; or the full NinjaTrader 1m when tools/nt_hist_1m.py has built it). For each W1 / W3
/ W5 main signal bar, build the bar's volume at price from its five 1m bars (each 1m bar's volume at its close). VAP confirm:
long only if the volume-weighted price of the bar sits in its lower half (supply absorbed at the low: Williams' "volume on the
low"), short only if in the upper half; for W5 the reverse (volume at the breakout side = initiative). 3 more variants
(W1-VAP, W3-VAP, W5-VAP), reported on 2026 only next to the same rule without the confirm. Never a STRONG / WATCH candidate
unless the 1m history covers 2021-25 (then the same command makes it a full test).
**Total variants counted: 24.**

## 5. Gauntlet (exactly WAVE2_BRIEF)
STRONG = all 4 H.PERIODS net > 0 and PF >= 1.15; H.placebo side AND time p < 0.05 (200 draws); deflated Sharpe >= 0.95 at
n_variants = 24; ES net > 0 over its 2021-25 span (= Apr-Dec 2025, ES data starts 2025-04-14); both neighbours net > 0 in
2021-25; max month <= 40% of total profit; prop numbers shown. WATCH = net > 0 every period, PF >= 1.10 over 2021-25 and over
2026 combined, raw placebo p < 0.10 (side or time), both neighbours net > 0. Else FAIL.
Prop: Builder 50K (+$3,000, $2,000 EOD trailing to +$100) and 25K (+$1,500, $1,000) pass odds and median days, an eval started
every trading day, 60 trading days max, at $250 a trade; corr with live LIT / ATLAS days (H.corr_with_current). prop_note:
intraday rules (flat 15:55) "fits every MFFU account"; daily rules hold overnight -> MFFU allows no overnight / weekend holds on
any account (research/lit/mffu_rules.json overnight_weekend) -> "needs overnight holds: no MFFU account allows it".
Outputs: RESULT.md, results.json (brief schema + prop_note + tier), dated FAIL lines in docs/TESTED_AND_REJECTED.md,
research/writeups/ note. Re-run command: `python research/foundry/s-volume/run.py` (uses the full 1m history when present).
