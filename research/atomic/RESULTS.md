# Atomic Edge, round 1 (2026-12-07 night, Project Omega): does each piece of LIT add information?

Research only. Nothing here changes a bot, a size or `live_model*.json`. Findings are recommendations to the lead.

## In plain words

We took LIT apart (the level, the sweep, the displacement candle, the entry clock, the skip conditions, each of LIT's 7
gates) and measured every piece on its own, on NQ futures 5-minute bars, with costs in ($2.90 per micro round trip). We
picked on 2026 Jan-Jun, checked on 2026 Jul-Dec 3 without touching it, and show 2021-25 as a reference. 204 configurations,
159 tests, all corrected together (Benjamini-Hochberg).

**Result: no single piece is proven to add information. 0 of 18 VALIDATED, 2 REJECTED, 16 INCONCLUSIVE.** That is a real
result, not a failure to look: the effects either flip sign between the two 2026 halves or are too small to see with the
trades we have.

| what we asked | answer |
|---|---|
| A. Does a sweep (price runs 0.5 ATR or more past an old high / low, then closes back) turn price around better than a shallow touch of the same kind of level? | **No stable answer.** 1 hour later: +0.15 ATR in 2021-25, -0.38 in Jan-Jun, +0.24 in Jul-Dec (none significant). A generic sweep-and-reclaim trade does not pay after costs: -0.04 / -0.07 / +0.06 R a trade (2026 CIs include 0), and holding it 1 hour loses about $1 / $16 / $5 a micro. Same as the 12-04 hunt's "generic sweep + reclaim -0.10R". |
| A0. Does it matter that the level is real (a session / day / week / month high or low) rather than a made-up price nearby? | **No stable answer** (-0.47 / -0.80 / +0.33 ATR). Made-up levels did better in 2 of 3 periods (point estimates). |
| B. Does waiting for a big displacement candle (0.8 ATR body) after the sweep make more money than entering at the reclaim? | **REJECTED: it nets to zero.** +0.00 / -0.01 R per sweep in Jan-Jun / Jul-Dec (+0.04 in 2021-25). Waiting skips the sweeps that fail before any push comes (+0.30-0.36 R a sweep saved) but pays it back on the ones that work by entering about 37-40 points (1.4 ATR) later (-0.20-0.30 R a sweep; each delayed trade is 0.8-1.0 R worse than the early one, the same in all three periods, q 0.014). It trades 35-45% fewer times for the same money. |
| C. Do VIX band, ATR percentile, weekday, news day or time of day tell LIT's losers from its winners beforehand? | **REJECTED as skip rules.** Nothing passed the Jan-Jun screen (80 trades). Too few trades to see small differences (a typical skip group's 95% CI is 3 R wide). One pattern shows only in Jul-Dec (high-ATR-percentile days lost: -0.38 R vs +1.31 R, 25 trades) and it was the other way in Jan-Jun, so it is a watch item, not a rule. |
| D. Does a sweep signal go stale? | **No measurable decay.** Entering 15, 30 or 60 minutes late changes R per signal by 0.13 R or less, and where it moved at all (generic sweeps, Jan-Jun) late was *better* (generic sweeps and LIT's own setups); on LIT's real trades, R does not fall with minutes from the sweep to the fill (rho +0.04 / -0.18, not significant). There is no fast edge to lose. |
| E. Are LIT's 7 gates redundant? Does each one add something? | **Not redundant** (they barely overlap: correlations at most 0.08, except stop size vs target room 0.25). **But no gate's own contribution holds across periods** (e.g. sweep depth +0.20 / -0.01 / +0.74 R; displacement +0.09 / +0.44 / -0.05 R). The two significant cells are single-period: the Monday rule in Jan-Jun (+1.20 R, 12 blocked setups; it was chosen on 2026 data, so in-sample) and depth in Jul-Dec (+0.74 R, 16 setups). |
| F. Where does LIT's 2026 money come from: picking the side, or picking the moment? | **Leans "the moment", not proven.** Replaying LIT's own 2026 trades with a coin-flip side still earns +0.47 R (Jan-Jun) / +0.28 R (Jul-Dec) a trade; every trade flipped still earns +0.23 / +0.15 R. The same clock time on other days earns about 0. So the side pick adds about +0.2 R a trade (p 0.18 / 0.29) and the moment about +0.5-0.7 R (p 0.012 / 0.12, after correction q 0.19 / 0.51). The next hour's move is not bigger at LIT's moments, so it is not plain volatility. In 2021-25 none of this exists (LIT about 0 R). |

**For the lead (recommendations, no live change):**
1. Keep LIT as it is. Nothing here supports adding a displacement wait or a VIX / ATR / weekday / news / time skip, or
   dropping a gate. B and C join the rejected list.
2. Stop spending rounds on single-piece filters on 5m bars: 0 of 18 here and 0 of 66 in the 12-07 quant round. 130 LIT
   trades in 2026 cannot see a skip group's difference unless it is about 1 R or more.
3. The one lead is F: LIT's 2026 edge looks like *when* it trades plus its far VIX-band target, not *which way*. Worth a
   pre-registered follow-up: the same placebos on every new forward trade, and an exit piece (LIT's own entries with the
   VIX band vs a fixed 2R / 3R vs a time exit) as a measurement, not a rule hunt (exits were tested a lot; read the list).
4. Watch item: LIT on high-ATR-percentile days in Jul-Dec (overlaps the Oct-Dec slump). Check-half-only evidence.

**Not answerable with OHLCV:** whether a sweep really trapped traders (LIT's inducement story) needs trade-by-trade prints
with the aggressor side or MBO (order-by-order book) data to see stops triggering and being absorbed, and Level II depth to
see liquidity pulled; the limit fill at the CISD level needs bid / ask and queue position. The PC's tick data is too short
for this round (two order-flow filters on LIT were already rejected).

## Data, periods, costs

- NQ1! futures 5m (TradingView export; after 2026-10-16 the PC's NinjaTrader MNQ bars, same price; volume not used):
  2021-10-18 .. 2026-12-03, 363,624 bars. NQ 1m (2025-12-28 .. 2026-12-03) only inside LIT's own backtest for 2026 fills.
  VIX prior close (2021-10-15 .. 2026-12-03). Tier-1 news days from `data/news/events.csv`: FOMC from 2021, CPI / NFP from
  mid-2023 (complete from 2024), PPI missing. No Yahoo, no CFD. ES and VXN not used.
- Periods: **2021-25** (reference), **2026H1** = Jan 1 - Jun 30 (discovery: every pick is made here), **2026H2** = Jul 1 -
  Dec 3 (check, the latest bar; it includes LIT's Oct 17 - Dec 4 slump). Asserted chronological in code and tests.
- Costs: $1.90 commission per micro round trip + 1 tick on every fill (MNQ $2 / pt) = $2.90 (research/kit/bars.py).
  LIT's backtest books $1.40; its R is restated at $1.90.
- Samples: 37,084 level instances -> 14,275 reclaim events (A1), 16,151 fixed-clock events (A2), 7,243 deep sweeps (B, D1;
  5,784 with a stop of 8-80 points), 8,923 LIT candidates (E), 3,503 LIT setups (D2), 641 LIT trades (511 / 80 / 50; C, D3, F).

## Pre-registered design (written in `experiments.py` PREREG before the first run)

- Levels = LIT's own (engine/lit.Market.levels: Asia / London / premarket / NY session boxes, previous day / week / month
  high and low), each known only after its last bar closed. Touch = the first bar through the level after it is known,
  02:00-15:30 ET. Sweep = the extreme ran >= 0.5 x 5m ATR past it (LIT's depth). A1 decides at the first close back
  across the level (within 2 h); A2 decides 30 minutes after the touch whatever happened. Entry = the next 5m open.
- Primary outcome: the 1-hour forward return in the reversal direction, in the pre-touch 5m ATR. Also 30 min / 2 h,
  +1 ATR before -1 ATR, and a structural trade (stop 1 tick beyond the extreme, 2R target, flat 15:55, LIT's 8-80 pt stop range).
- Matching: exact strata of volatility regime (daily-ATR percentile vs the prior 250 days, terciles), time bucket (02-07,
  07-09:30, 09:30-11, 11-14, 14-16 ET), 4-hour trend in the event's direction (with / flat / against, 0.25 daily ATR),
  side of the 18:00 open, session vs daily level. Effect = matched difference on the treated (> 90% of treated matched).
- CIs: 95%, moving-block bootstrap of trading days (5-day blocks, 2,000 draws; all events of a day stay together); p =
  two-sided bootstrap p; groups under 10 get no p. BH over every test. F uses the kit's placebos (500 books, one-sided p).
- Verdict: VALIDATED = discovery q <= 0.05, the check half the same sign with p <= 0.10, and 2021-25 the same sign.
  REJECTED = discovery significant but the check flips (p <= 0.10), or neither 2026 half p <= 0.05 with both CIs inside
  +-2 x the smallest tradable effect (0.05 ATR ~ one round trip; 0.10 R). C has its own pick rule (discovery BH q <= 0.10
  and in-group net $ < 0, then the check half read untouched). Everything else INCONCLUSIVE.

## Honesty log (what changed after the first run, and why)

The first run (A-E, 2026-12-08 03:02 UTC) gave A1 / A2 / D1 INCONCLUSIVE, B / C / D2 REJECTED, E.depth and E.rr1.5
REJECTED, other gates INCONCLUSIVE. Then, before writing anything up:
1. Structural trades now follow LIT's 8-80 point stop range: shallow touches made 1-3 point stops where costs alone were
   -0.5 R or worse, which flattered the sweep-vs-touch trade-R gap.
2. Groups under 10 observations get no p and stay out of BH: the first C pick was "09:30-11:00" on 3 trades (it failed the
   check anyway). Effect: E.rr1.5 (9 trades fail it in Jul-Dec) INCONCLUSIVE instead of REJECTED.
3. "The check flips sign = REJECTED" now needs a significant discovery effect: E.depth had a -0.01 R discovery effect.
   Effect: E.depth INCONCLUSIVE, D2 INCONCLUSIVE.
4. B's "selection" test was dropped (it split events by what happened after the entry, a built-in answer) and replaced by
   the descriptive breakdown in the B table.
5. LIT's trade list starts 2021-11-09 like the 12-07 book (10 warm-up trades in Oct-Nov 2021 dropped).
6. Added after the first run (all inside the BH family): A0 placebo levels, D3, F (placebos, the 1-hour move check) and
   F's range-to-close check (added after seeing F). No verdict moved to VALIDATED in any run.

Checks: the LIT backtest here reproduces the 12-07 book (`research/kit/golden/mc_trades_1207`): 631 of 631 trades on the
same days, $ per micro identical after the $1.90 restatement. `atomic.barrier` = the kit simulator on 300 random real
signals (0 mismatches). The kit bars and LIT's bars are asserted identical (times, ET minute, ATR) at every run.

## Limitations

5m bars only (LIT fills on 1m in 2026); many levels sit close together, so events overlap (the day-block bootstrap covers
the dependence, not the redundancy); the matching is coarse (exact strata, no continuous covariates); bootstrap p-values
are approximate; 80 / 50 LIT trades in the two 2026 halves give low power; E and D2 use a simplified LIT trade (market entry
at the next 5m open, no breakeven / 15-minute check); F's replay enters at the 5m open after the 1m fill.

## Reproduce

```
python -X utf8 research/atomic/experiments.py      # ~1 min on 4 cores: results.json, the tables below, atomic_registry.json,
                                                   # tools/web_public/omega/data/atomic.json
python -X utf8 -m tests.test_atomic                # < 1 s: no look-ahead, chronological splits, fills, costs, BH, matching
```
Framework: `research/atomic/atomic.py` (events, labels, matching, bootstrap, BH, ledger, verdict); experiments:
`research/atomic/experiments.py`; tables / registry / public file: `research/atomic/report.py`.

<!-- AUTO:BEGIN (research/atomic/report.py writes everything below; edit above) -->

Built 2026-12-08T03:21:26+00:00 from bars to 2026-12-03 in 52 s. Configurations evaluated: **204**; tests in the BH family: **159** (every test below, q = Benjamini-Hochberg over all of them). CIs: 95%, moving-block bootstrap over trading days (5-day blocks, 2,000 draws, all events of a day together); p = two-sided bootstrap p. Costs: $2.90 per micro round trip. Periods: 2021-25 2021-01-01..2025-12-31, 2026H1 2026-01-01..2026-06-30, 2026H2 2026-07-01..2026-12-03.

### Verdicts

| id | component | verdict | effect (95% CI) per period |
|---|---|---|---|
| A0 | The level itself (real vs placebo level) | **INCONCLUSIVE** | 2021-25 -0.47 ATR [-0.95, +0.05] n=6045/2745; 2026H1 -0.80 ATR [-1.58, -0.06] n=663/327; 2026H2 +0.33 ATR [-0.45, +1.40] n=535/246 |
| A1 | Sweep depth (LIT 0.5 ATR) at the reclaim | **INCONCLUSIVE** | 2021-25 +0.15 ATR [-0.02, +0.32] n=6045/5769; 2026H1 -0.38 ATR [-0.80, +0.03] n=663/691; 2026H2 +0.24 ATR [-0.22, +0.70] n=535/572 |
| A2 | Sweep depth, fixed 30 minutes after the touch | **INCONCLUSIVE** | 2021-25 -0.14 ATR [-0.33, +0.08] n=10972/2394; 2026H1 -0.50 ATR [-1.02, +0.03] n=1249/294; 2026H2 -0.22 ATR [-1.04, +0.74] n=977/265 |
| B | Displacement bar before entry | **REJECTED** | 2021-25 +0.04 R/event [+0.02, +0.07] n=5002; 2026H1 +0.00 R/event [-0.09, +0.10] n=473; 2026H2 -0.01 R/event [-0.15, +0.14] n=309 |
| C | Abstention: pre-trade conditions on LIT's own trades | **REJECTED** | no condition passed the pre-registered discovery pick (BH q <= 0.10 and in-group net $ < 0) on 80 Jan-Jun trades; underpowered (median 95% CI width 3.1 R), so only large effects are ruled out. check half only: atrp_hi -1.69 R vs the rest (q 0.040), discovery +0.22 R, so not a rule |
| D1 | Opportunity expiration (generic sweeps) | **INCONCLUSIVE** | 2021-25 +0.03 R/signal [-0.01, +0.08] n=4982; 2026H1 +0.10 R/signal [+0.01, +0.19] n=469; 2026H2 -0.04 R/signal [-0.24, +0.15] n=306 |
| D2 | Opportunity expiration (LIT setups) | **INCONCLUSIVE** | 2021-25 +0.02 R/signal [-0.03, +0.06] n=2416; 2026H1 -0.06 R/signal [-0.20, +0.07] n=198; 2026H2 -0.02 R/signal [-0.21, +0.15] n=129 |
| D3 | Opportunity expiration (LIT's own trades) | **INCONCLUSIVE** | 2021-25 -0.06 rho [-0.15, +0.03] n=511; 2026H1 +0.04 rho [-0.16, +0.23] n=80; 2026H2 -0.18 rho [-0.45, +0.10] n=50 |
| E.window | LIT gate: entry window 02:00-15:30 ET | **INCONCLUSIVE** | 2021-25 +0.33 R [+0.02, +0.63] n=2368/235; 2026H1 +0.15 R [-0.76, +0.98] n=222/29; 2026H2 -0.15 R [-1.55, +0.89] n=143/21 |
| E.depth | LIT gate: sweep depth >= 0.5 ATR | **INCONCLUSIVE** | 2021-25 +0.20 R [-0.10, +0.47] n=2368/207; 2026H1 -0.01 R [-1.15, +1.05] n=222/19; 2026H2 +0.74 R [+0.37, +1.17] n=143/16 |
| E.disp | LIT gate: displacement body >= 0.8 ATR | **INCONCLUSIVE** | 2021-25 +0.09 R [-0.10, +0.27] n=2368/1003; 2026H1 +0.44 R [-0.07, +0.96] n=222/118; 2026H2 -0.05 R [-0.75, +0.59] n=143/106 |
| E.idm | LIT gate: inducement (a swing within 1 ATR, <= 36 bars old) | **INCONCLUSIVE** | 2021-25 +0.09 R [-0.07, +0.25] n=2368/1108; 2026H1 +0.26 R [-0.30, +0.81] n=222/86; 2026H2 -0.15 R [-0.92, +0.53] n=143/59 |
| E.monday | LIT gate: the Monday rule | **INCONCLUSIVE** | 2021-25 -0.00 R [-0.39, +0.31] n=2368/134; 2026H1 +1.20 R [+0.85, +1.56] n=222/12; 2026H2 +0.47 R [-0.16, +1.11] n=143/12 |
| E.stop8_80 | LIT gate: stop 8-80 points | **INCONCLUSIVE** | 2021-25 -0.02 R [-0.29, +0.21] n=2368/287; 2026H1 +0.27 R [-0.23, +0.74] n=222/66; 2026H2 +0.07 R [-0.34, +0.49] n=143/57 |
| E.rr1.5 | LIT gate: VIX-band target >= 1.5R | **INCONCLUSIVE** | 2021-25 +0.14 R [-0.14, +0.43] n=2368/30; 2026H1 +0.72 R [-0.25, +1.41] n=222/3; 2026H2 -0.76 R [-1.13, -0.31] n=143/2 |
| F.direction | LIT's entry stack: direction | **INCONCLUSIVE** | 2021-25 +0.03 R/trade over placebo (p 0.353) n=511; 2026H1 +0.20 R/trade over placebo (p 0.184) n=80; 2026H2 +0.15 R/trade over placebo (p 0.287) n=50 |
| F.move | LIT's entry moment: size of the next hour's move | **INCONCLUSIVE** | 2021-25 -0.01 daily ATR [-0.02, +0.00] n=511; 2026H1 +0.02 daily ATR [-0.01, +0.05] n=80; 2026H2 +0.01 daily ATR [-0.02, +0.05] n=50 |
| F.time | LIT's entry stack: timing | **INCONCLUSIVE** | 2021-25 +0.06 R/trade over placebo (p 0.260) n=511; 2026H1 +0.67 R/trade over placebo (p 0.012) n=80; 2026H2 +0.47 R/trade over placebo (p 0.122) n=50 |

### A0: sweep-and-reclaim (depth >= 0.5 ATR) at real levels minus at placebo levels (matched)

| period | real sweeps | placebo sweeps | fwd 1h effect | p | q | sym effect | trade R effect | placebo mean fwd 1h | placebo trade R mean |
|---|---|---|---|---|---|---|---|---|---|
| 2021-25 | 6,045 | 2,745 | -0.474 [-0.950, +0.048] | 0.079 | 0.479 | -0.024 [-0.075, +0.046] | +0.003 [-0.207, +0.188] | +0.184 [-0.005, +0.385] | -0.044 [-0.116, +0.031] |
| 2026H1 | 663 | 327 | -0.798 [-1.578, -0.057] | 0.036 | 0.315 | +0.030 [-0.081, +0.133] | -0.032 [-0.774, +0.543] | +0.709 [+0.318, +1.122] | +0.124 [-0.227, +0.464] |
| 2026H2 | 535 | 246 | +0.333 [-0.447, +1.398] | 0.364 | 0.700 | -0.015 [-0.168, +0.109] | +0.507 [-0.173, +0.888] | -0.113 [-0.719, +0.417] | +0.099 [-0.299, +0.485] |

### A1: sweep (>= 0.5 ATR) minus matched shallow touch (decision at the reclaim close)

Effect = matched difference (strata: vol tercile x time bucket x 4h trend x side of the 18:00 open x session/daily level). fwd = forward return in the reversal direction in pre-touch 5m ATRs; sym = P(+1 ATR before -1 ATR, 2 h); trade R = stop 1 tick beyond the extreme, 2R target, flat 15:55, costs in.

| period | events | sweeps | days | fwd 1h effect | p | q | fwd 30m effect | fwd 2h effect | sym effect | trade R effect | sweep mean fwd 1h | touch mean fwd 1h | sweep trade R mean | sweep $/micro 1h net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-25 | 11,814 | 6,045 | 1,086 | +0.151 [-0.020, +0.317] | 0.086 | 0.479 | +0.113 [-0.014, +0.228] | +0.160 [-0.065, +0.374] | -0.016 [-0.038, +0.003] | +0.074 [+0.005, +0.136] | +0.075 [-0.062, +0.204] | -0.063 [-0.164, +0.036] | -0.043 [-0.084, -0.002] | -0.75 [-5.23, +3.67] |
| 2026H1 | 1,354 | 663 | 128 | -0.383 [-0.795, +0.033] | 0.082 | 0.479 | -0.345 [-0.655, -0.048] | -0.741 [-1.459, +0.002] | -0.039 [-0.106, +0.016] | -0.068 [-0.256, +0.077] | -0.316 [-0.650, +0.009] | -0.066 [-0.423, +0.251] | -0.073 [-0.184, +0.048] | -16.12 [-35.64, +3.48] |
| 2026H2 | 1,107 | 535 | 112 | +0.239 [-0.215, +0.701] | 0.293 | 0.684 | -0.022 [-0.416, +0.397] | +0.027 [-0.716, +0.754] | -0.025 [-0.087, +0.027] | +0.144 [-0.126, +0.453] | -0.020 [-0.388, +0.317] | -0.105 [-0.408, +0.184] | +0.061 [-0.136, +0.263] | -5.13 [-35.06, +22.58] |

Dose-response (mean 1h forward return in ATR by depth bin, unmatched):

| period | depth 0-0.1 (n) | depth 0.1-0.25 (n) | depth 0.25-0.5 (n) | depth 0.5-1 (n) | depth >=1 (n) |
|---|---|---|---|---|---|
| 2021-25 | +0.091 (1,510) | -0.187 (1,994) | -0.056 (2,265) | +0.006 (2,369) | +0.119 (3,676) |
| 2026H1 | +0.034 (162) | -0.301 (245) | +0.080 (284) | -0.283 (274) | -0.339 (389) |
| 2026H2 | -0.104 (173) | -0.412 (196) | +0.191 (203) | +0.047 (200) | -0.060 (335) |

### A2: sweep (>= 0.5 ATR) minus matched shallow touch (decision 30 min after the touch)

Effect = matched difference (strata: vol tercile x time bucket x 4h trend x side of the 18:00 open x session/daily level). fwd = forward return in the reversal direction in pre-touch 5m ATRs; sym = P(+1 ATR before -1 ATR, 2 h); trade R = stop 1 tick beyond the extreme, 2R target, flat 15:55, costs in.

| period | events | sweeps | days | fwd 1h effect | p | q | fwd 30m effect | fwd 2h effect | sym effect | trade R effect | sweep mean fwd 1h | touch mean fwd 1h | sweep trade R mean | sweep $/micro 1h net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-25 | 13,366 | 10,972 | 1,086 | -0.136 [-0.332, +0.084] | 0.270 | 0.684 | -0.131 [-0.272, +0.029] | -0.147 [-0.435, +0.190] | -0.000 [-0.033, +0.035] | -0.016 [-0.119, +0.090] | +0.007 [-0.096, +0.120] | +0.011 [-0.131, +0.154] | -0.077 [-0.115, -0.040] | -3.97 [-7.49, -0.49] |
| 2026H1 | 1,543 | 1,249 | 128 | -0.504 [-1.016, +0.030] | 0.063 | 0.441 | -0.305 [-0.788, +0.149] | -0.376 [-1.217, +0.350] | -0.044 [-0.138, +0.036] | -0.147 [-0.419, +0.119] | -0.219 [-0.532, +0.102] | +0.246 [-0.105, +0.585] | -0.071 [-0.180, +0.031] | -11.17 [-27.32, +5.78] |
| 2026H2 | 1,242 | 977 | 112 | -0.216 [-1.037, +0.738] | 0.704 | 0.932 | -0.270 [-1.005, +0.451] | -0.495 [-1.746, +0.713] | -0.010 [-0.116, +0.114] | +0.161 [-0.226, +0.441] | -0.073 [-0.352, +0.216] | -0.155 [-0.662, +0.429] | +0.018 [-0.110, +0.147] | -5.23 [-25.92, +14.45] |

Dose-response (mean 1h forward return in ATR by depth bin, unmatched):

| period | depth 0-0.1 (n) | depth 0.1-0.25 (n) | depth 0.25-0.5 (n) | depth 0.5-1 (n) | depth >=1 (n) |
|---|---|---|---|---|---|
| 2021-25 | +0.210 (410) | -0.053 (697) | -0.018 (1,287) | +0.008 (2,476) | +0.007 (8,496) |
| 2026H1 | +0.052 (49) | +0.589 (92) | +0.101 (153) | -0.102 (305) | -0.257 (944) |
| 2026H2 | +0.195 (45) | +0.416 (80) | -0.594 (140) | +0.044 (231) | -0.109 (746) |

### B: displacement wait (E1) vs entry at the reclaim (E0), same deep-sweep events, same stop and target price

| period | events | displacement before / after / none / dead | E0 trades, mean R, $/trade, $/month (1 micro) | E1 trades, mean R, $/trade, $/month | E0 MFE / MAE R | E1 MFE / MAE R | B1 paired R/event (E1-E0) | p | q | B2 paired $/event | B3 timing only (late entries) R | late entry: price cost pts (ATR), delay min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-25 | 5,002 | 2008 / 1354 / 215 / 1425 | 5002, -0.043, -0.95, -95 | 3259, -0.001, +0.65, +42 | +1.11 / +0.79 | +0.89 / +0.70 | +0.042 [+0.016, +0.070] | 0.001 | 0.023 | +1.38 [-0.44, +3.27] | -0.806 [-0.851, -0.763] | +23.04 (+1.39), +16 |
| 2026H1 | 473 | 155 / 138 / 23 / 157 | 473, -0.073, -5.71, -460 | 275, -0.119, -12.01, -562 | +1.09 / +0.81 | +0.79 / +0.71 | +0.004 [-0.092, +0.101] | 0.976 | 0.990 | -1.27 [-10.79, +7.86] | -0.920 [-1.064, -0.772] | +37.06 (+1.36), +14 |
| 2026H2 | 309 | 78 / 103 / 21 / 107 | 309, +0.061, +3.46, +211 | 171, +0.094, +11.30, +382 | +1.12 / +0.79 | +0.74 / +0.62 | -0.009 [-0.153, +0.137] | 0.939 | 0.990 | +2.79 [-9.20, +15.27] | -0.997 [-1.184, -0.806] | +40.32 (+1.41), +18 |

Where B1 comes from (descriptive, no test: the classes use what happened after the reclaim). Per sweep event: R the wait adds (E1 - E0) from each class, and E0's mean R in that class:

| period | before: n, E0 mean R, adds R/event | after: n, E0 mean R, adds R/event | after_no_fill: n, E0 mean R, adds R/event | none: n, E0 mean R, adds R/event | dead: n, E0 mean R, adds R/event |
|---|---|---|---|---|---|
| 2021-25 | 2,008, +0.05, +0.000 | 1,251, +0.73, -0.202 | 103, +1.92, -0.040 | 215, +0.37, -0.016 | 1,425, -1.05, +0.299 |
| 2026H1 | 155, -0.17, +0.000 | 120, +0.86, -0.233 | 18, +1.93, -0.073 | 23, +0.55, -0.027 | 157, -1.02, +0.338 |
| 2026H2 | 78, +0.10, +0.000 | 93, +1.09, -0.300 | 10, +1.94, -0.063 | 21, +0.11, -0.007 | 107, -1.04, +0.361 |

before = the displacement candle came at or before the reclaim (same entry); after = it came later (E1 enters later); after_no_fill = it came too late (after 15:50) or price was already past the target at E1's open; none = no displacement within 1 hour; dead = the stop traded first.

### C: abstention conditions on LIT's own backtest trades (live settings, engine/lit.run_x; R restated at $1.90 commission)

| period | trades | mean R | net $ (base size) |
|---|---|---|---|
| 2021-25 | 511 | +0.007 | -664 |
| 2026H1 | 80 | +0.839 | +33,666 |
| 2026H2 | 50 | +0.465 | +8,454 |

Discovery pick (pre-registered: R(in) < R(out) with BH q <= 0.10 within C's 15 discovery tests and in-group net $ < 0): **none**.

| condition | 2021-25: n in, R in / out, diff [CI], p, q | 2026H1: n in, R in / out, diff [CI], p, q | 2026H2: n in, R in / out, diff [CI], p, q | skip it: $ change (base size) H1 / H2 |
|---|---|---|---|---|
| vix<15 | 129, -0.03 / +0.02, -0.05 [-0.33, +0.24], 0.755, 0.933 | 5, +2.75 / +0.71, +2.04 [-1.85, +3.32], -, - | 9, +0.76 / +0.40, +0.36 [-1.25, +1.84], -, - | -9,779 / -1,331 |
| vix15-20 | 211, -0.03 / +0.03, -0.06 [-0.34, +0.22], 0.656, 0.909 | 55, +0.48 / +1.62, -1.14 [-2.40, +0.27], 0.116, 0.506 | 39, +0.44 / +0.55, -0.10 [-1.20, +1.28], 0.913, 0.990 | -12,792 / -7,401 |
| vix20-25 | 101, -0.09 / +0.03, -0.12 [-0.42, +0.19], 0.428, 0.758 | 14, +0.71 / +0.87, -0.16 [-1.39, +1.10], 0.766, 0.933 | 2, -0.41 / +0.50, -0.91 [-1.93, +0.04], -, - | -7,036 / +279 |
| vix>=25 | 70, +0.33 / -0.04, +0.38 [-0.06, +0.90], 0.106, 0.506 | 6, +2.82 / +0.68, +2.14 [-0.19, +4.06], -, - | 0, - / +0.47, -, -, - | -4,059 / -0 |
| atrp_lo | 180, -0.13 / +0.08, -0.22 [-0.49, +0.07], 0.123, 0.506 | 8, +1.05 / +0.82, +0.24 [-1.97, +5.69], -, - | 16, +1.08 / +0.17, +0.91 [-1.04, +3.68], 0.326, 0.688 | -7,878 / -6,047 |
| atrp_hi | 179, +0.10 / -0.04, +0.14 [-0.13, +0.43], 0.346, 0.700 | 46, +0.93 / +0.71, +0.22 [-1.13, +1.49], 0.777, 0.938 | 25, -0.38 / +1.31, -1.69 [-2.78, -0.70], 0.002, 0.040 | -20,943 / +1,920 |
| mon | 91, -0.13 / +0.04, -0.17 [-0.48, +0.14], 0.280, 0.684 | 12, +1.38 / +0.74, +0.64 [-0.78, +2.28], 0.447, 0.782 | 10, -0.22 / +0.64, -0.85 [-1.86, +0.28], 0.130, 0.506 | -3,933 / +349 |
| tue | 123, +0.11 / -0.03, +0.14 [-0.20, +0.50], 0.420, 0.758 | 17, +0.34 / +0.97, -0.64 [-1.86, +0.78], 0.321, 0.688 | 13, +0.66 / +0.40, +0.27 [-1.12, +1.84], 0.730, 0.932 | -6,246 / -4,206 |
| wed | 111, +0.16 / -0.04, +0.20 [-0.16, +0.60], 0.276, 0.684 | 20, +0.77 / +0.86, -0.09 [-0.98, +0.99], 0.803, 0.940 | 14, +1.18 / +0.19, +0.99 [-0.03, +2.06], 0.058, 0.427 | -8,566 / -3,563 |
| thu | 91, -0.28 / +0.07, -0.35 [-0.61, -0.07], 0.018, 0.252 | 13, +0.59 / +0.89, -0.30 [-1.79, +1.38], 0.717, 0.932 | 7, -0.09 / +0.56, -0.64 [-1.97, +1.35], -, - | -2,707 / -1,070 |
| fri | 95, +0.10 / -0.01, +0.11 [-0.22, +0.47], 0.528, 0.840 | 18, +1.20 / +0.73, +0.47 [-0.94, +2.03], 0.568, 0.858 | 6, +0.16 / +0.51, -0.35 [-1.48, +1.37], -, - | -12,213 / +37 |
| news | 42, -0.09 / +0.02, -0.11 [-0.48, +0.34], 0.588, 0.867 | 11, +0.96 / +0.82, +0.14 [-1.42, +2.13], 0.932, 0.990 | 8, -0.21 / +0.59, -0.81 [-1.79, +0.45], -, - | -6,910 / +522 |
| pre0930 | 415, +0.01 / +0.01, -0.01 [-0.29, +0.27], 0.968, 0.990 | 74, +0.87 / +0.45, +0.42 [-1.48, +1.71], -, - | 45, +0.40 / +1.08, -0.69 [-1.55, +0.02], -, - | -32,024 / -7,396 |
| 0930-11 | 44, -0.07 / +0.01, -0.09 [-0.49, +0.33], 0.642, 0.907 | 3, -0.52 / +0.89, -1.41 [-2.08, -0.81], -, - | 2, +1.30 / +0.43, +0.86 [-0.40, +2.22], -, - | +207 / -531 |
| after11 | 52, +0.09 / -0.00, +0.09 [-0.21, +0.39], 0.571, 0.858 | 3, +1.42 / +0.82, +0.60 [-1.14, +2.26], -, - | 3, +0.94 / +0.43, +0.51 [-0.22, +1.28], -, - | -1,849 / -526 |

### D1: generic deep sweeps (reclaim signal): entry delayed k minutes after the signal

R per signal (dead signal = 0 R; stop 1 tick beyond the extreme, 2R target), alive share, mean 1h forward return of the live ones (ATR):

| period | signals | +0 min | +5 min | +10 min | +15 min | +30 min | +45 min | +60 min |
|---|---|---|---|---|---|---|---|---|
| 2021-25 | 5,002 | -0.04 R, 100%, +0.08 | -0.04 R, 91%, +0.16 | -0.03 R, 80%, +0.12 | -0.03 R, 74%, +0.09 | -0.01 R, 62%, +0.06 | -0.00 R, 55%, +0.05 | -0.01 R, 50%, +0.06 |
| 2026H1 | 473 | -0.07 R, 100%, -0.31 | -0.10 R, 86%, -0.38 | -0.09 R, 74%, -0.36 | -0.05 R, 67%, -0.42 | +0.03 R, 56%, +0.04 | +0.04 R, 49%, +0.14 | +0.06 R, 44%, +0.17 |
| 2026H2 | 309 | +0.06 R, 100%, -0.04 | +0.04 R, 86%, -0.19 | -0.01 R, 78%, -0.19 | -0.01 R, 71%, -0.14 | +0.02 R, 59%, +0.17 | +0.01 R, 49%, -0.19 | -0.00 R, 45%, -0.39 |

| period | +15 min - 0 (R/signal) | +30 min - 0 | p | q | +60 min - 0 | stale (> 30 min since the sweep) - fresh (<= 15) fwd 1h ATR | p | stale 0-15 min: n, fwd1h, R | stale 15-30 min: n, fwd1h, R | stale 30-60 min: n, fwd1h, R | stale >60 min: n, fwd1h, R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-25 | +0.02 [-0.02, +0.05] | +0.03 [-0.01, +0.08] | 0.137 | 0.506 | +0.03 [-0.01, +0.08] | +0.13 [-0.29, +0.52] | 0.547 | 3,850, -0.03, -0.08 | 677, +0.69, +0.12 | 374, +0.09, +0.06 | 101, +0.16, -0.13 |
| 2026H1 | +0.02 [-0.12, +0.15] | +0.10 [+0.01, +0.19] | 0.035 | 0.315 | +0.13 [+0.02, +0.23] | -0.53 [-1.37, +0.27] | 0.195 | 392, -0.30, -0.06 | 50, -0.02, -0.01 | 24, -0.64, -0.33 | 7, -1.51, -0.17 |
| 2026H2 | -0.07 [-0.29, +0.15] | -0.04 [-0.24, +0.15] | 0.734 | 0.932 | -0.06 [-0.27, +0.14] | +0.09 [-1.02, +1.08] | 0.873 | 258, -0.03, +0.02 | 34, -0.18, +0.22 | 14, -0.19, +0.10 | 3, +1.25, +1.38 |

### D2: LIT setups (candidates passing LIT's setup filters): entry delayed k minutes after the signal

R per signal (dead signal = 0 R; stop 1 tick beyond the extreme, 2R target), alive share, mean 1h forward return of the live ones (ATR):

| period | signals | +0 min | +5 min | +10 min | +15 min | +30 min | +45 min | +60 min |
|---|---|---|---|---|---|---|---|---|
| 2021-25 | 2,432 | -0.03 R, 100%, +0.01 | -0.05 R, 98%, -0.01 | -0.04 R, 95%, -0.01 | -0.04 R, 91%, -0.07 | -0.02 R, 81%, -0.07 | +0.01 R, 74%, -0.03 | +0.03 R, 67%, +0.02 |
| 2026H1 | 198 | -0.05 R, 100%, +0.21 | +0.12 R, 97%, +0.28 | -0.01 R, 94%, +0.22 | -0.01 R, 92%, +0.08 | -0.11 R, 82%, -0.00 | -0.07 R, 74%, -0.09 | +0.01 R, 65%, +0.13 |
| 2026H2 | 131 | -0.05 R, 100%, -0.48 | -0.13 R, 98%, -0.55 | -0.07 R, 93%, -0.25 | -0.06 R, 90%, -0.22 | -0.09 R, 78%, -0.28 | +0.08 R, 65%, +0.22 | +0.02 R, 58%, +0.12 |

| period | +15 min - 0 (R/signal) | +30 min - 0 | p | q | +60 min - 0 | stale (> 30 min since the sweep) - fresh (<= 15) fwd 1h ATR | p | stale 0-15 min: n, fwd1h, R | stale 15-30 min: n, fwd1h, R | stale 30-60 min: n, fwd1h, R | stale >60 min: n, fwd1h, R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-25 | -0.01 [-0.04, +0.03] | +0.02 [-0.03, +0.06] | 0.485 | 0.790 | +0.05 [+0.00, +0.10] | +0.32 [-0.54, +1.19] | 0.416 | 65, -0.36, -0.07 | 215, +0.51, +0.11 | 615, -0.05, -0.05 | 1,537, -0.03, -0.04 |
| 2026H1 | +0.04 [-0.05, +0.12] | -0.06 [-0.20, +0.07] | 0.400 | 0.757 | +0.05 [-0.14, +0.22] | +0.25 [-1.44, +1.87] | - | 5, -0.14, +0.16 | 20, +1.11, +0.01 | 59, +0.07, -0.03 | 114, +0.14, -0.07 |
| 2026H2 | -0.01 [-0.20, +0.18] | -0.02 [-0.21, +0.15] | 0.796 | 0.940 | +0.09 [-0.19, +0.34] | +0.40 [-3.94, +4.87] | - | 5, -0.82, -0.43 | 17, -0.79, -0.32 | 31, +0.77, +0.44 | 78, -0.90, -0.16 |

### D3: LIT's own trades, R vs minutes from the sweep bar to the fill

| period | trades | median minutes | Spearman rho [CI] | p | q | 0-30 min: n, mean R | 30-60 min: n, mean R | 60-120 min: n, mean R | >120 min: n, mean R |
|---|---|---|---|---|---|---|---|---|---|
| 2021-25 | 511 | +100 | -0.06 [-0.15, +0.03] | 0.186 | 0.566 | 12, -0.10 | 102, +0.24 | 214, +0.03 | 183, -0.14 |
| 2026H1 | 80 | +100 | +0.04 [-0.16, +0.23] | 0.665 | 0.913 | 1, -1.03 | 19, +0.98 | 32, +0.47 | 28, +1.24 |
| 2026H2 | 50 | +86 | -0.18 [-0.45, +0.10] | 0.225 | 0.630 | 0, - | 14, +0.80 | 19, +0.27 | 17, +0.41 |

### F: LIT's entry stack vs its own payoff shape (kit placebos, 500 books each, one-sided p)

| period | LIT trades | LIT mean R (1m, real rules) | 5m replay: trades, mean R (target share) | every trade flipped: mean R (target share) | random side: null mean R/trade, p, q | random day same clock: null mean R/trade, p, q | abs 1h move after the fill vs same clock other days (daily ATR): LIT / others, excess [CI], p, q | range fill..15:55 vs same clock other days (daily ATR, added after the first F run): LIT / others, excess [CI], p, q |
|---|---|---|---|---|---|---|---|---|
| 2021-25 | 511 | +0.007 | 511, +0.062 (15%) | +0.017 (14%) | +0.036, 0.353, 0.700 | +0.003, 0.260, 0.684 | +0.096 / +0.103, -0.007 [-0.016, +0.001], 0.088, 0.479 | +0.820 / +0.825, -0.005 [-0.040, +0.030], 0.785, 0.939 |
| 2026H1 | 80 | +0.839 | 80, +0.670 (22%) | +0.233 (15%) | +0.474, 0.184, 0.566 | +0.001, 0.012, 0.187 | +0.113 / +0.094, +0.019 [-0.008, +0.050], 0.166, 0.553 | +0.884 / +0.850, +0.034 [-0.055, +0.130], 0.466, 0.790 |
| 2026H2 | 50 | +0.465 | 50, +0.433 (20%) | +0.150 (22%) | +0.283, 0.287, 0.684 | -0.038, 0.122, 0.506 | +0.095 / +0.088, +0.007 [-0.024, +0.051], 0.807, 0.940 | +0.743 / +0.763, -0.020 [-0.111, +0.075], 0.648, 0.907 |

### E: LIT gate redundancy (8,923 LIT candidates 2021-10..2026-12-03, both directions)

Pass rates: window 92%, depth 92%, disp 69%, idm 69%, monday 95%, stop8_80 84%, rr1.5 95%.

Correlation (phi) between gate pass flags / normalized mutual information:

| | window | depth | disp | idm | monday | stop8_80 | rr1.5 |
|---|---|---|---|---|---|---|---|
| window | +1.00 / 1.00 | +0.05 / 0.00 | +0.01 / 0.00 | -0.08 / 0.01 | -0.02 / 0.00 | +0.03 / 0.00 | -0.03 / 0.00 |
| depth | +0.05 / 0.00 | +1.00 / 1.00 | +0.04 / 0.00 | -0.07 / 0.01 | +0.01 / 0.00 | -0.00 / 0.00 | +0.02 / 0.00 |
| disp | +0.01 / 0.00 | +0.04 / 0.00 | +1.00 / 1.00 | -0.00 / 0.00 | -0.01 / 0.00 | -0.07 / 0.01 | -0.06 / 0.01 |
| idm | -0.08 / 0.01 | -0.07 / 0.01 | -0.00 / 0.00 | +1.00 / 1.00 | -0.01 / 0.00 | +0.05 / 0.00 | +0.03 / 0.00 |
| monday | -0.02 / 0.00 | +0.01 / 0.00 | -0.01 / 0.00 | -0.01 / 0.00 | +1.00 / 1.00 | +0.01 / 0.00 | +0.07 / 0.01 |
| stop8_80 | +0.03 / 0.00 | -0.00 / 0.00 | -0.07 / 0.01 | +0.05 / 0.00 | +0.01 / 0.00 | +1.00 / 1.00 | +0.25 / 0.12 |
| rr1.5 | -0.03 / 0.00 | +0.02 / 0.00 | -0.06 / 0.01 | +0.03 / 0.00 | +0.07 / 0.01 | +0.25 / 0.12 | +1.00 / 1.00 |

Leave one gate out: among candidates passing every OTHER gate, R(pass) - R(fail) (simplified trade) and 1h forward ATR:

| gate | 2021-25: n pass / fail, R diff [CI], p, q, fwd1h diff | 2026H1: n pass / fail, R diff [CI], p, q, fwd1h diff | 2026H2: n pass / fail, R diff [CI], p, q, fwd1h diff |
|---|---|---|---|
| window | 2,369 / 235, +0.33 [+0.02, +0.63], 0.031, 0.315, +0.12 | 222 / 29, +0.15 [-0.76, +0.98], 0.746, 0.932, +0.03 | 143 / 21, -0.15 [-1.55, +0.89], 0.880, 0.972, +0.28 |
| depth | 2,369 / 207, +0.20 [-0.10, +0.47], 0.190, 0.566, +0.38 | 222 / 19, -0.01 [-1.15, +1.05], 0.970, 0.990, -0.64 | 143 / 16, +0.74 [+0.37, +1.17], 0.001, 0.014, +1.06 |
| disp | 2,369 / 1,003, +0.09 [-0.10, +0.27], 0.333, 0.688, +0.18 | 222 / 118, +0.44 [-0.07, +0.96], 0.104, 0.506, +0.56 | 143 / 106, -0.05 [-0.75, +0.59], 0.877, 0.972, -0.73 |
| idm | 2,369 / 1,108, +0.09 [-0.07, +0.25], 0.275, 0.684, +0.27 | 222 / 86, +0.26 [-0.30, +0.81], 0.363, 0.700, -0.38 | 143 / 59, -0.15 [-0.92, +0.53], 0.702, 0.932, -0.36 |
| monday | 2,369 / 134, -0.00 [-0.39, +0.31], 0.973, 0.990, -0.17 | 222 / 12, +1.20 [+0.85, +1.56], 0.001, 0.014, +0.24 | 143 / 12, +0.47 [-0.16, +1.11], 0.139, 0.506, -1.55 |
| stop8_80 | 2,369 / 287, -0.02 [-0.29, +0.21], 0.868, 0.972, -0.11 | 222 / 66, +0.27 [-0.23, +0.74], 0.293, 0.684, +0.46 | 143 / 57, +0.07 [-0.34, +0.49], 0.734, 0.932, -0.60 |
| rr1.5 | 2,369 / 46, +0.14 [-0.14, +0.43], 0.365, 0.700, -0.11 | 222 / 3, +0.72 [-0.25, +1.41], -, -, +0.68 | 143 / 9, -0.76 [-1.13, -0.31], -, -, -0.90 |

<details><summary>Every test in the BH family</summary>

| exp | test | period | unit | n (treated / all) | effect [95% CI] | p | q (BH) |
|---|---|---|---|---|---|---|---|
| A1 | A1.fwd12 | 2021-25 | ATR | 6045 | +0.151 [-0.020, +0.317] | 0.086 | 0.479 |
| A1 | A1.fwd6 | 2021-25 | ATR | 6045 | +0.113 [-0.014, +0.228] | 0.084 | 0.479 |
| A1 | A1.fwd24 | 2021-25 | ATR | 6045 | +0.160 [-0.065, +0.374] | 0.165 | 0.553 |
| A1 | A1.sym | 2021-25 | P(+1ATR first) | 6043 | -0.016 [-0.038, +0.003] | 0.100 | 0.506 |
| A1 | A1.tr_r | 2021-25 | R | 5002 | +0.074 [+0.005, +0.136] | 0.034 | 0.315 |
| A1 | A1.usd12 | 2021-25 | $/micro | 6045 | +5.519 [-0.816, +11.123] | 0.089 | 0.479 |
| A1 | A1.fwd12 | 2026H1 | ATR | 663 | -0.383 [-0.795, +0.033] | 0.082 | 0.479 |
| A1 | A1.fwd6 | 2026H1 | ATR | 663 | -0.345 [-0.655, -0.048] | 0.023 | 0.293 |
| A1 | A1.fwd24 | 2026H1 | ATR | 663 | -0.741 [-1.459, +0.002] | 0.052 | 0.404 |
| A1 | A1.sym | 2026H1 | P(+1ATR first) | 663 | -0.039 [-0.106, +0.016] | 0.141 | 0.506 |
| A1 | A1.tr_r | 2026H1 | R | 473 | -0.068 [-0.256, +0.077] | 0.326 | 0.688 |
| A1 | A1.usd12 | 2026H1 | $/micro | 663 | -27.292 [-49.552, -2.509] | 0.035 | 0.315 |
| A1 | A1.fwd12 | 2026H2 | ATR | 535 | +0.239 [-0.215, +0.701] | 0.293 | 0.684 |
| A1 | A1.fwd6 | 2026H2 | ATR | 535 | -0.022 [-0.416, +0.397] | 0.926 | 0.990 |
| A1 | A1.fwd24 | 2026H2 | ATR | 535 | +0.027 [-0.716, +0.754] | 0.937 | 0.990 |
| A1 | A1.sym | 2026H2 | P(+1ATR first) | 533 | -0.025 [-0.087, +0.027] | 0.322 | 0.688 |
| A1 | A1.tr_r | 2026H2 | R | 309 | +0.144 [-0.126, +0.453] | 0.260 | 0.684 |
| A1 | A1.usd12 | 2026H2 | $/micro | 535 | +11.494 [-22.905, +48.031] | 0.485 | 0.790 |
| A2 | A2.fwd12 | 2021-25 | ATR | 10972 | -0.136 [-0.332, +0.084] | 0.270 | 0.684 |
| A2 | A2.fwd6 | 2021-25 | ATR | 10972 | -0.131 [-0.272, +0.029] | 0.118 | 0.506 |
| A2 | A2.fwd24 | 2021-25 | ATR | 10972 | -0.147 [-0.435, +0.190] | 0.462 | 0.790 |
| A2 | A2.sym | 2021-25 | P(+1ATR first) | 10953 | -0.000 [-0.033, +0.035] | 0.961 | 0.990 |
| A2 | A2.tr_r | 2021-25 | R | 7724 | -0.016 [-0.119, +0.090] | 0.824 | 0.946 |
| A2 | A2.usd12 | 2021-25 | $/micro | 10972 | -8.151 [-20.923, +3.910] | 0.212 | 0.606 |
| A2 | A2.fwd12 | 2026H1 | ATR | 1249 | -0.504 [-1.016, +0.030] | 0.063 | 0.441 |
| A2 | A2.fwd6 | 2026H1 | ATR | 1249 | -0.305 [-0.788, +0.149] | 0.172 | 0.560 |
| A2 | A2.fwd24 | 2026H1 | ATR | 1249 | -0.376 [-1.217, +0.350] | 0.334 | 0.688 |
| A2 | A2.sym | 2026H1 | P(+1ATR first) | 1243 | -0.044 [-0.138, +0.036] | 0.303 | 0.688 |
| A2 | A2.tr_r | 2026H1 | R | 824 | -0.147 [-0.419, +0.119] | 0.267 | 0.684 |
| A2 | A2.usd12 | 2026H1 | $/micro | 1249 | -23.265 [-55.220, +9.896] | 0.165 | 0.553 |
| A2 | A2.fwd12 | 2026H2 | ATR | 977 | -0.216 [-1.037, +0.738] | 0.704 | 0.932 |
| A2 | A2.fwd6 | 2026H2 | ATR | 977 | -0.270 [-1.005, +0.451] | 0.535 | 0.842 |
| A2 | A2.fwd24 | 2026H2 | ATR | 977 | -0.495 [-1.746, +0.713] | 0.471 | 0.790 |
| A2 | A2.sym | 2026H2 | P(+1ATR first) | 975 | -0.010 [-0.116, +0.114] | 0.882 | 0.972 |
| A2 | A2.tr_r | 2026H2 | R | 617 | +0.161 [-0.226, +0.441] | 0.519 | 0.835 |
| A2 | A2.usd12 | 2026H2 | $/micro | 977 | -21.577 [-86.807, +55.756] | 0.685 | 0.931 |
| A0 | A0.fwd12 | 2021-25 | ATR | 6045 | -0.474 [-0.950, +0.048] | 0.079 | 0.479 |
| A0 | A0.sym | 2021-25 | P(+1ATR first) | 6043 | -0.024 [-0.075, +0.046] | 0.411 | 0.758 |
| A0 | A0.tr_r | 2021-25 | R | 5002 | +0.003 [-0.207, +0.188] | 0.983 | 0.990 |
| A0 | A0.fwd12 | 2026H1 | ATR | 663 | -0.798 [-1.578, -0.057] | 0.036 | 0.315 |
| A0 | A0.sym | 2026H1 | P(+1ATR first) | 663 | +0.030 [-0.081, +0.133] | 0.626 | 0.904 |
| A0 | A0.tr_r | 2026H1 | R | 473 | -0.032 [-0.774, +0.543] | 0.998 | 0.998 |
| A0 | A0.fwd12 | 2026H2 | ATR | 535 | +0.333 [-0.447, +1.398] | 0.364 | 0.700 |
| A0 | A0.sym | 2026H2 | P(+1ATR first) | 533 | -0.015 [-0.168, +0.109] | 0.709 | 0.932 |
| A0 | A0.tr_r | 2026H2 | R | 309 | +0.507 [-0.173, +0.888] | 0.128 | 0.506 |
| B | B1.paired_R(E1-E0) | 2021-25 | R/event | 5002 | +0.042 [+0.016, +0.070] | 0.001 | 0.023 |
| B | B2.paired_usd(E1-E0) | 2021-25 | $/micro/event | 5002 | +1.377 [-0.439, +3.266] | 0.129 | 0.506 |
| B | B3.timing_R(after-disp) | 2021-25 | R/trade | 1251 | -0.806 [-0.851, -0.763] | 0.001 | 0.014 |
| B | B1.paired_R(E1-E0) | 2026H1 | R/event | 473 | +0.004 [-0.092, +0.101] | 0.976 | 0.990 |
| B | B2.paired_usd(E1-E0) | 2026H1 | $/micro/event | 473 | -1.271 [-10.794, +7.862] | 0.762 | 0.933 |
| B | B3.timing_R(after-disp) | 2026H1 | R/trade | 120 | -0.920 [-1.064, -0.772] | 0.001 | 0.014 |
| B | B1.paired_R(E1-E0) | 2026H2 | R/event | 309 | -0.009 [-0.153, +0.137] | 0.939 | 0.990 |
| B | B2.paired_usd(E1-E0) | 2026H2 | $/micro/event | 309 | +2.792 [-9.203, +15.275] | 0.642 | 0.907 |
| B | B3.timing_R(after-disp) | 2026H2 | R/trade | 93 | -0.997 [-1.184, -0.806] | 0.001 | 0.014 |
| C | C.vix<15 | 2021-25 | R (in - out) | 129 | -0.050 [-0.329, +0.243] | 0.755 | 0.933 |
| C | C.vix<15 | 2026H1 | R (in - out) | 5 | +2.042 [-1.851, +3.317] | - | - |
| C | C.vix<15 | 2026H2 | R (in - out) | 9 | +0.359 [-1.252, +1.838] | - | - |
| C | C.vix15-20 | 2021-25 | R (in - out) | 211 | -0.064 [-0.340, +0.218] | 0.656 | 0.909 |
| C | C.vix15-20 | 2026H1 | R (in - out) | 55 | -1.142 [-2.397, +0.271] | 0.116 | 0.506 |
| C | C.vix15-20 | 2026H2 | R (in - out) | 39 | -0.104 [-1.204, +1.283] | 0.913 | 0.990 |
| C | C.vix20-25 | 2021-25 | R (in - out) | 101 | -0.123 [-0.419, +0.188] | 0.428 | 0.758 |
| C | C.vix20-25 | 2026H1 | R (in - out) | 14 | -0.157 [-1.392, +1.099] | 0.766 | 0.933 |
| C | C.vix20-25 | 2026H2 | R (in - out) | 2 | -0.914 [-1.934, +0.044] | - | - |
| C | C.vix>=25 | 2021-25 | R (in - out) | 70 | +0.375 [-0.064, +0.897] | 0.106 | 0.506 |
| C | C.vix>=25 | 2026H1 | R (in - out) | 6 | +2.137 [-0.188, +4.063] | - | - |
| C | C.vix>=25 | 2026H2 | R (in - out) | 0 | - | - | - |
| C | C.atrp_lo | 2021-25 | R (in - out) | 180 | -0.215 [-0.492, +0.071] | 0.123 | 0.506 |
| C | C.atrp_lo | 2026H1 | R (in - out) | 8 | +0.238 [-1.969, +5.686] | - | - |
| C | C.atrp_lo | 2026H2 | R (in - out) | 16 | +0.909 [-1.040, +3.676] | 0.326 | 0.688 |
| C | C.atrp_hi | 2021-25 | R (in - out) | 179 | +0.142 [-0.133, +0.427] | 0.346 | 0.700 |
| C | C.atrp_hi | 2026H1 | R (in - out) | 46 | +0.218 [-1.133, +1.489] | 0.777 | 0.938 |
| C | C.atrp_hi | 2026H2 | R (in - out) | 25 | -1.693 [-2.777, -0.701] | 0.002 | 0.040 |
| C | C.mon | 2021-25 | R (in - out) | 91 | -0.169 [-0.476, +0.142] | 0.280 | 0.684 |
| C | C.mon | 2026H1 | R (in - out) | 12 | +0.636 [-0.779, +2.284] | 0.447 | 0.782 |
| C | C.mon | 2026H2 | R (in - out) | 10 | -0.852 [-1.860, +0.285] | 0.130 | 0.506 |
| C | C.tue | 2021-25 | R (in - out) | 123 | +0.139 [-0.198, +0.502] | 0.420 | 0.758 |
| C | C.tue | 2026H1 | R (in - out) | 17 | -0.637 [-1.856, +0.777] | 0.321 | 0.688 |
| C | C.tue | 2026H2 | R (in - out) | 13 | +0.266 [-1.119, +1.836] | 0.730 | 0.932 |
| C | C.wed | 2021-25 | R (in - out) | 111 | +0.198 [-0.158, +0.597] | 0.276 | 0.684 |
| C | C.wed | 2026H1 | R (in - out) | 20 | -0.086 [-0.982, +0.985] | 0.803 | 0.940 |
| C | C.wed | 2026H2 | R (in - out) | 14 | +0.991 [-0.026, +2.062] | 0.058 | 0.427 |
| C | C.thu | 2021-25 | R (in - out) | 91 | -0.352 [-0.609, -0.066] | 0.018 | 0.252 |
| C | C.thu | 2026H1 | R (in - out) | 13 | -0.297 [-1.790, +1.384] | 0.717 | 0.932 |
| C | C.thu | 2026H2 | R (in - out) | 7 | -0.644 [-1.968, +1.347] | - | - |
| C | C.fri | 2021-25 | R (in - out) | 95 | +0.114 [-0.216, +0.474] | 0.528 | 0.840 |
| C | C.fri | 2026H1 | R (in - out) | 18 | +0.471 [-0.937, +2.028] | 0.568 | 0.858 |
| C | C.fri | 2026H2 | R (in - out) | 6 | -0.351 [-1.479, +1.365] | - | - |
| C | C.news | 2021-25 | R (in - out) | 42 | -0.110 [-0.483, +0.343] | 0.588 | 0.867 |
| C | C.news | 2026H1 | R (in - out) | 11 | +0.144 [-1.415, +2.134] | 0.932 | 0.990 |
| C | C.news | 2026H2 | R (in - out) | 8 | -0.807 [-1.791, +0.452] | - | - |
| C | C.pre0930 | 2021-25 | R (in - out) | 415 | -0.007 [-0.292, +0.275] | 0.968 | 0.990 |
| C | C.pre0930 | 2026H1 | R (in - out) | 74 | +0.424 [-1.475, +1.710] | - | - |
| C | C.pre0930 | 2026H2 | R (in - out) | 45 | -0.687 [-1.553, +0.019] | - | - |
| C | C.0930-11 | 2021-25 | R (in - out) | 44 | -0.087 [-0.495, +0.333] | 0.642 | 0.907 |
| C | C.0930-11 | 2026H1 | R (in - out) | 3 | -1.415 [-2.077, -0.805] | - | - |
| C | C.0930-11 | 2026H2 | R (in - out) | 2 | +0.865 [-0.398, +2.222] | - | - |
| C | C.after11 | 2021-25 | R (in - out) | 52 | +0.088 [-0.212, +0.386] | 0.571 | 0.858 |
| C | C.after11 | 2026H1 | R (in - out) | 3 | +0.600 [-1.136, +2.261] | - | - |
| C | C.after11 | 2026H2 | R (in - out) | 3 | +0.507 [-0.215, +1.285] | - | - |
| D | D1.delay15m_minus_0 | 2021-25 | R/signal | 4994 | +0.016 [-0.022, +0.052] | 0.425 | 0.758 |
| D | D1.delay30m_minus_0 | 2021-25 | R/signal | 4982 | +0.035 [-0.009, +0.080] | 0.137 | 0.506 |
| D | D1.delay60m_minus_0 | 2021-25 | R/signal | 4940 | +0.031 [-0.015, +0.078] | 0.190 | 0.566 |
| D | D1.stale_vs_fresh_fwd12 | 2021-25 | ATR (stale - fresh) | 475 | +0.127 [-0.286, +0.523] | 0.547 | 0.851 |
| D | D1.delay15m_minus_0 | 2026H1 | R/signal | 472 | +0.020 [-0.116, +0.146] | 0.742 | 0.932 |
| D | D1.delay30m_minus_0 | 2026H1 | R/signal | 469 | +0.103 [+0.009, +0.195] | 0.035 | 0.315 |
| D | D1.delay60m_minus_0 | 2026H1 | R/signal | 464 | +0.129 [+0.025, +0.229] | 0.008 | 0.140 |
| D | D1.stale_vs_fresh_fwd12 | 2026H1 | ATR (stale - fresh) | 31 | -0.534 [-1.373, +0.269] | 0.195 | 0.569 |
| D | D1.delay15m_minus_0 | 2026H2 | R/signal | 308 | -0.067 [-0.285, +0.149] | 0.576 | 0.858 |
| D | D1.delay30m_minus_0 | 2026H2 | R/signal | 306 | -0.043 [-0.240, +0.147] | 0.734 | 0.932 |
| D | D1.delay60m_minus_0 | 2026H2 | R/signal | 303 | -0.064 [-0.274, +0.140] | 0.567 | 0.858 |
| D | D1.stale_vs_fresh_fwd12 | 2026H2 | ATR (stale - fresh) | 17 | +0.093 [-1.017, +1.075] | 0.873 | 0.972 |
| D | D2.delay15m_minus_0 | 2021-25 | R/signal | 2432 | -0.005 [-0.043, +0.034] | 0.812 | 0.940 |
| D | D2.delay30m_minus_0 | 2021-25 | R/signal | 2416 | +0.016 [-0.029, +0.062] | 0.485 | 0.790 |
| D | D2.delay60m_minus_0 | 2021-25 | R/signal | 2352 | +0.054 [+0.002, +0.105] | 0.040 | 0.329 |
| D | D2.stale_vs_fresh_fwd12 | 2021-25 | ATR (stale - fresh) | 2152 | +0.322 [-0.542, +1.188] | 0.416 | 0.758 |
| D | D2.delay15m_minus_0 | 2026H1 | R/signal | 198 | +0.042 [-0.045, +0.121] | 0.314 | 0.688 |
| D | D2.delay30m_minus_0 | 2026H1 | R/signal | 198 | -0.060 [-0.205, +0.073] | 0.400 | 0.757 |
| D | D2.delay60m_minus_0 | 2026H1 | R/signal | 196 | +0.045 [-0.139, +0.222] | 0.626 | 0.904 |
| D | D2.stale_vs_fresh_fwd12 | 2026H1 | ATR (stale - fresh) | 173 | +0.255 [-1.442, +1.865] | - | - |
| D | D2.delay15m_minus_0 | 2026H2 | R/signal | 131 | -0.005 [-0.195, +0.178] | 0.965 | 0.990 |
| D | D2.delay30m_minus_0 | 2026H2 | R/signal | 129 | -0.025 [-0.214, +0.148] | 0.796 | 0.940 |
| D | D2.delay60m_minus_0 | 2026H2 | R/signal | 123 | +0.094 [-0.195, +0.340] | 0.478 | 0.790 |
| D | D2.stale_vs_fresh_fwd12 | 2026H2 | ATR (stale - fresh) | 109 | +0.399 [-3.944, +4.871] | - | - |
| D | D3.lit_trades_rank_corr(R, minutes since sweep) | 2021-25 | Spearman rho | 511 | -0.062 [-0.151, +0.028] | 0.186 | 0.566 |
| D | D3.lit_trades_rank_corr(R, minutes since sweep) | 2026H1 | Spearman rho | 80 | +0.039 [-0.165, +0.232] | 0.665 | 0.913 |
| D | D3.lit_trades_rank_corr(R, minutes since sweep) | 2026H2 | Spearman rho | 50 | -0.176 [-0.447, +0.105] | 0.225 | 0.630 |
| E | E.loo_window_R | 2021-25 | R (pass - fail | all other gates pass) | 2368 | +0.333 [+0.021, +0.626] | 0.031 | 0.315 |
| E | E.loo_depth_R | 2021-25 | R (pass - fail | all other gates pass) | 2368 | +0.198 [-0.103, +0.472] | 0.190 | 0.566 |
| E | E.loo_disp_R | 2021-25 | R (pass - fail | all other gates pass) | 2368 | +0.090 [-0.098, +0.271] | 0.333 | 0.688 |
| E | E.loo_idm_R | 2021-25 | R (pass - fail | all other gates pass) | 2368 | +0.086 [-0.066, +0.251] | 0.275 | 0.684 |
| E | E.loo_monday_R | 2021-25 | R (pass - fail | all other gates pass) | 2368 | -0.003 [-0.388, +0.311] | 0.973 | 0.990 |
| E | E.loo_stop8_80_R | 2021-25 | R (pass - fail | all other gates pass) | 2368 | -0.021 [-0.285, +0.213] | 0.868 | 0.972 |
| E | E.loo_rr1.5_R | 2021-25 | R (pass - fail | all other gates pass) | 2368 | +0.135 [-0.143, +0.425] | 0.365 | 0.700 |
| E | E.loo_window_R | 2026H1 | R (pass - fail | all other gates pass) | 222 | +0.145 [-0.759, +0.980] | 0.746 | 0.932 |
| E | E.loo_depth_R | 2026H1 | R (pass - fail | all other gates pass) | 222 | -0.014 [-1.148, +1.054] | 0.970 | 0.990 |
| E | E.loo_disp_R | 2026H1 | R (pass - fail | all other gates pass) | 222 | +0.439 [-0.073, +0.959] | 0.104 | 0.506 |
| E | E.loo_idm_R | 2026H1 | R (pass - fail | all other gates pass) | 222 | +0.258 [-0.297, +0.813] | 0.363 | 0.700 |
| E | E.loo_monday_R | 2026H1 | R (pass - fail | all other gates pass) | 222 | +1.202 [+0.848, +1.564] | 0.001 | 0.014 |
| E | E.loo_stop8_80_R | 2026H1 | R (pass - fail | all other gates pass) | 222 | +0.269 [-0.234, +0.735] | 0.293 | 0.684 |
| E | E.loo_rr1.5_R | 2026H1 | R (pass - fail | all other gates pass) | 222 | +0.717 [-0.251, +1.414] | - | - |
| E | E.loo_window_R | 2026H2 | R (pass - fail | all other gates pass) | 143 | -0.154 [-1.549, +0.887] | 0.880 | 0.972 |
| E | E.loo_depth_R | 2026H2 | R (pass - fail | all other gates pass) | 143 | +0.739 [+0.371, +1.173] | 0.001 | 0.014 |
| E | E.loo_disp_R | 2026H2 | R (pass - fail | all other gates pass) | 143 | -0.055 [-0.751, +0.594] | 0.877 | 0.972 |
| E | E.loo_idm_R | 2026H2 | R (pass - fail | all other gates pass) | 143 | -0.150 [-0.925, +0.532] | 0.702 | 0.932 |
| E | E.loo_monday_R | 2026H2 | R (pass - fail | all other gates pass) | 143 | +0.468 [-0.161, +1.108] | 0.139 | 0.506 |
| E | E.loo_stop8_80_R | 2026H2 | R (pass - fail | all other gates pass) | 143 | +0.071 [-0.342, +0.490] | 0.734 | 0.932 |
| E | E.loo_rr1.5_R | 2026H2 | R (pass - fail | all other gates pass) | 143 | -0.756 [-1.132, -0.315] | - | - |
| F | F.direction_placebo | 2021-25 | R/trade vs placebo (one-sided p) | 511 | +0.026 [-, -] | 0.353 | 0.700 |
| F | F.time_placebo | 2021-25 | R/trade vs placebo (one-sided p) | 511 | +0.060 [-, -] | 0.260 | 0.684 |
| F | F.direction_placebo | 2026H1 | R/trade vs placebo (one-sided p) | 80 | +0.196 [-, -] | 0.184 | 0.566 |
| F | F.time_placebo | 2026H1 | R/trade vs placebo (one-sided p) | 80 | +0.669 [-, -] | 0.012 | 0.187 |
| F | F.direction_placebo | 2026H2 | R/trade vs placebo (one-sided p) | 50 | +0.151 [-, -] | 0.287 | 0.684 |
| F | F.time_placebo | 2026H2 | R/trade vs placebo (one-sided p) | 50 | +0.472 [-, -] | 0.122 | 0.506 |
| F | F.abs_move_excess | 2021-25 | daily ATR (|1h move| after LIT fill - same clock other days) | 511 | -0.007 [-0.016, +0.001] | 0.088 | 0.479 |
| F | F.range_to_close_excess | 2021-25 | daily ATR (range fill..15:55 - same clock other days; added after F) | 511 | -0.005 [-0.040, +0.030] | 0.785 | 0.939 |
| F | F.abs_move_excess | 2026H1 | daily ATR (|1h move| after LIT fill - same clock other days) | 80 | +0.019 [-0.008, +0.050] | 0.166 | 0.553 |
| F | F.range_to_close_excess | 2026H1 | daily ATR (range fill..15:55 - same clock other days; added after F) | 80 | +0.034 [-0.055, +0.130] | 0.466 | 0.790 |
| F | F.abs_move_excess | 2026H2 | daily ATR (|1h move| after LIT fill - same clock other days) | 50 | +0.007 [-0.024, +0.051] | 0.807 | 0.940 |
| F | F.range_to_close_excess | 2026H2 | daily ATR (range fill..15:55 - same clock other days; added after F) | 50 | -0.020 [-0.111, +0.075] | 0.648 | 0.907 |

</details>

<!-- AUTO:END -->
