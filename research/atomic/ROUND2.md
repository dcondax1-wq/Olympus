# Atomic Edge round 2: are the two live bots robust? (NEMESIS, MORPHEUS, ORACLE)

Research only (2026-12-08). Nothing in `engine/`, the live configs or the PC bot changed. Every number below is from futures
data (TradingView NQ1! 5m + LIT's own 1m bars, PC NinjaTrader bars after 2026-10-16) with costs in: $1.90 a micro round
trip plus each backtest's own 1 tick of slippage. Periods: 2021-25 (reference), 2026 Jan-Jun (LIT's pick period), 2026
Jul-Dec (to 2026-12-03 for LIT, 2026-12-02 for ATLAS).
LIT $ are at its standard backtest size ($800 risk up to a 20-pt stop). That is not the owner's eval size (two_week, room_f 0.4),
so read the $ as proportions. ATLAS $ are at a fixed $250 a trade, the book `tools/edge_health.py` reads.

## The answer in plain words

| bot | verdict | 2026 Jan-Jun | 2026 Jul-Dec | 2021-25 |
|---|---|---:|---:|---:|
| **LIT** base | | **$33,666** (PF 4.9, $5,523/mo, DD -$2,213) | **$8,454** (PF 2.3, $1,585/mo, DD -$1,419) | -$664 (PF 0.99, DD -$20,378) |
| LIT +2 ticks a side | robust | $32,726 | $8,086 | -$8,378 |
| LIT 20% of fills missed (median / worst 5%) | robust | $27,094 / $17,220 | $7,096 / $2,883 | -$482 / -$12,609 |
| LIT entry 2 bars late | **fragile** | $25,649 | **$2,443** (PF 1.34) | $7,086 |
| LIT +1 tick, comm x1.5, 10% missed (median) | robust | $30,718 | $7,701 | -$6,663 |
| **ATLAS** base | | **$18,362** (PF 2.9, $3,012/mo, DD -$1,062) | **$10,648** (PF 2.85, $2,015/mo, DD -$876) | $10,364 (PF 1.08, DD -$11,403) |
| ATLAS +2 ticks a side | robust | $17,738 | $10,310 | $1,166 (about flat) |
| ATLAS 20% missed (median / worst 5%) | robust | $15,021 / $10,303 | $8,723 / $5,627 | $8,284 / $375 |
| ATLAS entry 2 bars late (replica) | mixed | $9,522 | $13,682 | $2,482 |
| ATLAS +1 tick, comm x1.5, 10% missed (median) | robust | $16,058 | $9,440 | $543 |

**LIT: robust to costs and missed fills, fragile to late entries and to two of its sixteen settings. It is also
flat before 2026.**
- Costs barely matter because LIT trades about 2-3 times a week with big winners. Each extra tick a side costs $470 in
  Jan-Jun and $184 in Jul-Dec.
- Missing 1 fill in 5 still leaves $27k / $7k (median).
- Entering late does matter. One bar late is about neutral: -$6.3k in Jan-Jun and +$2.7k in Jul-Dec. Two bars late cut
  Jul-Dec from $8,454 to $2,443. The live bot must fill on the bar the backtest fills.
- Parameter plateau: 10 of the 16 settings barely move anything (sweep depth, inducement age, limit wait, min / max stop,
  min R, breakeven offset, the three 15-minute-check numbers). The sharp ones:
  - Displacement 0.8 is a narrow peak. Every ±10% change costs about $11k in 2021-25 and $1-3k in Jul-Dec.
  - Breakeven below 1R falls off a cliff (0.8R: -$18.5k in 2021-25, Jul-Dec $5.1k).
  - Smaller, mostly at ±20%: inducement distance 0.8 (Jul-Dec $2.3k), max R 9.6 ($4.9k), 1m-CISD window 18 ($5.8k;
    Jan-Jun $24k) and VIX band x0.8 ($6.1k).
- Moving all 16 settings at random by up to ±20%:
  - 100% of the configs still made money in Jan-Jun and 95.5% in Jul-Dec, but only 8.5% in 2021-25.
  - The live setting sits at the 92nd-93rd percentile of its neighbours in both 2026 halves.
  - The typical neighbour made $28.7k / $4.4k, against live's $33.7k / $8.5k.
- In plain words: the 2026 edge is real for this family of settings, but the live numbers are near the top of what the
  family does. Plan on roughly half of the Jul-Dec backtest live, not all of it.
- 2021-25 at real costs is -$664 over 4 years with a -$20k drawdown at standard size, the same "LIT is a 2026 strategy"
  finding as before.

**ATLAS: robust on everything tested; its thin spot is 2021-25 costs.**
- Both 2026 halves stay strongly positive under every scenario:
  - worst: 2 bars late in Jan-Jun, $9.5k;
  - worst 5% of 20%-missed runs: $10.3k / $5.6k.
- Every one of 200 random joint changes of its exits (target distance, breakeven, 15-minute check) made money in both
  2026 halves, and 99% in 2021-25.
- Each member's entry settings re-run through its own generator:
  - SR (14 changes) is positive in every period, but thin in Jul-Dec ($71 to $1,505; live $1,188). The stop cap (80 pts) is
    the sensitive one.
  - MD (12 changes) is positive in all periods ($943 to $2,943 in Jul-Dec; live $2,634).
  - EMA's entries are on/off rules with no number to scale; its exits are in the cloud above.
- 2021-25 goes from +$10.4k to +$1.2k with 2 extra ticks a side, so it is a cost-sensitive edge outside 2026.

**Overfitting statistics** (over each bot's neighbourhood of settings).
- LIT, PBO by CSCV (Bailey, Borwein, Lopez de Prado & Zhu 2017): 0.31 on 2026 data and 0.71 over 2021-26. Read: "pick the
  best setting on half the data" fails out of sample most of the time once 2021-25 is in, because 2021-25 and 2026 rank
  settings differently.
- LIT, deflated Sharpe (Bailey & Lopez de Prado 2014): 0.91 on 2026 with the 63 neighbourhood variants, but 0.44 if the
  real number of LIT variants ever tried is about 1,000. That number is unknown; it is likely in the hundreds or more.
- ATLAS: PBO 0.39 (2026) and 0.40 (2021-26); DSR 0.999 (2026, 23 variants), and 0.92 even at 1,000 variants.

**MORPHEUS (regimes): no regime rule survives; don't gate either bot on a regime.**
- Labels:
  - volatility tercile: very stable (same label next day 89-93% of days, runs of 9-13 days);
  - 2-state HMM fitted on Jan-Jun only: fairly stable (76-82%, runs of 4-6 days);
  - trend tercile: unstable (59-74%, runs of 2-4 days).
- LIT on high- vs low-volatility days flips sign:
  - 2021-25: +$134 a trade;
  - Jan-Jun: -$530 (only 8 low-vol trades);
  - Jul-Dec: -$455 (p 0.048, q 0.36 after BH).
- ATLAS does better on high-volatility days in all three periods: +$50 / +$291 / +$217 a trade, Jul-Dec p 0.018, q 0.24.
  It cannot validate, because Jan-Jun had only 8 ATLAS trades on low-vol days (2026 H1 was 66% high-vol days).
- 0 of 6 regime contrasts were VALIDATED and all are INCONCLUSIVE.

**ORACLE (a calibrated "will it hit the target before the stop?"): no usable forecast.**
- The setups: 114 / 66 / 585 that end at the target or the stop, with a base rate of 20%. LIT's targets are far.
- Forward selection on Jan-Jun kept one feature: "before 09:30".
- On Jul-Dec the model lost to the plain base rate:
  - log loss 0.593 vs 0.517;
  - Brier skill -1.7%.
- The 5 after-09:30 setups in Jan-Jun had all failed, so the model learned a near-zero probability that Jul-Dec did not
  confirm.
- A stronger-ridge sensitivity (post-hoc, not tested) is about equal to the base rate.
- The one robust side fact: in 2021-25 the setups before 09:30 earned +0.61 R more than the later ones (q 0.013 across
  both rounds). That is one period only. It agrees with round 1's time-of-day hints, but it is not a rule.

## Recommendations to the lead (research only; the owner decides anything live)

1. **No live change.** Neither bot fails a stress test in 2026. Nothing here earns a filter, a regime gate or a new setting.
2. **Execution watch for LIT (the one fragile point found).**
   - Log the bar the live bot fills on vs the backtest's bar.
   - Two bars late costs about 70% of Jul-Dec; one bar is about neutral.
   - This is a monitoring item for `engine/lit_live.py` / NinjaTrader fills, not a strategy change.
3. **Expectations.** Size the plan on the neighbourhood median, not the live backtest:
   - LIT about $4.4k per Jul-Dec half-year at standard size, not $8.5k;
   - ATLAS about $10.2k on the replica, not $11.1k.
4. **Do not tune displacement or the breakeven trigger.** Both sit on a peak or edge, and any "improvement" found there
   would be noise-fitting (PBO above).
5. **ATLAS member SR:** the stop cap is its one sensitive number. Keep it at 80, with no tightening or loosening on
   Jul-Dec evidence.

## What was run (pre-registered before each part's first run; additions in the honesty log)

- **NEMESIS**, `research/atomic/nemesis.py`. Every scenario per period: net $, PF, max drawdown (peak to trough of the
  trade-by-trade equity), $/month (21 sessions) and trades/week (5 sessions).
  - LIT: its own backtest, `engine/lit.run_x` with the live `live_model.json` "lit" block, imported read-only, from
    2021-11-09 (the golden book's start). Bookings are restated from $1.40 to the real $1.90.
  - ATLAS: the stored book `atlas_fresh_fixed` (1,171 trades, 2021-10-19..2026-12-02).
  - Slippage: +k ticks a side = -$1.00 x k x micros per trade, on every trade (target fills included: conservative).
  - Commission x1.5: $1.90 -> $2.85.
  - Late entry:
    - LIT: the engine's own research switch `entry_delay`. The fill is k bars after the CISD bar at that bar's open + 1
      tick; no trade if the stop or the target traded in between. 1 bar = 1 minute on 2026 days with full 1m bars,
      5 minutes otherwise.
    - ATLAS: the same rule on a replay that re-walks each stored entry / stop / target on 5m bars. The replay agrees with
      the book on 92-96% of exit kinds (correlation of $ 0.97-0.995), and its base is shown next to the book.
  - Missed fills: 200 seeded runs dropping each trade with probability 10% / 20%, with no replacement trade.
  - Neighbourhood:
    - LIT: 16 parameters at -20/-10/+10/+20% one at a time (62 changes after rounding / dedupe), plus 200 random joint
      draws in x[0.8, 1.2].
    - ATLAS: the exits and the stop cap (22 variants + 200 joint), plus each member's entry settings through its own
      generator. SR reproduces 372/372 stored trades and MD 387/387.
  - PBO: CSCV with S = 16 blocks (12,870 splits) on 2021-26 and S = 8 on 2026, Sharpe of daily P&L.
  - DSR: `research/kit/stats.deflated_sharpe` on the live daily P&L (zeros included).
- **MORPHEUS**, `research/atomic/morpheus.py`.
  - Volatility = daily ATR14 of prior days as a percentile of the prior 250 days. Trend = 20-day efficiency ratio as a
    percentile of the prior 250 days. Terciles of each.
  - HMM: diagonal Gaussian, 2 vs 3 states by BIC, on (log day range / close, close-to-close return; roll days left out),
    fitted on the 126 days of 2026 Jan-Jun. Each day is labelled by the forward filter's forecast made at the prior close.
  - Tests: mean $ per trade in vs out (high vs low tercile; most volatile HMM state vs the rest), 5-day-block bootstrap.
  - Verdict rule (round 1): discovery Jan-Jun q <= 0.05, check Jul-Dec same sign p <= 0.10, 2021-25 same sign. The
    smallest effect worth trading is 0.10 R ($34 LIT, $21 ATLAS).
- **ORACLE**, `research/atomic/oracle.py`.
  - The setups: every LIT candidate that passes the live setup filters, filled and walked by `engine/lit.simulate_x` with
    its live stop and target but no breakeven / 15-minute check. One row per fill; a 15:55 exit is dropped.
  - Model: logistic regression with at most 5 of 9 entry-time features, forward selection by blocked 5-fold CV log loss
    on Jan-Jun, fitted on Jan-Jun, scored on Jul-Dec and 2021-25.
- **Multiple testing.** 22 round-2 tests, BH within round 2 and across both rounds (158 p-values). Configurations evaluated
  in round 2: 553 (neighbourhoods, clouds, delays, member grids, ORACLE feature sets).

## Honesty log (round 2)

- LIT's `entry_delay` drops a trade when the stop or the target trades before the late fill. That is realistic (you would
  not chase), but it means "late" also removes some fast losers. One bar late therefore helped 2021-25 and Jul-Dec. It
  is reported as found, not explained away.
- Missed fills drop trades without letting a later setup take the slot (LIT one a day, ATLAS max 2 a day). This is a
  little pessimistic for LIT.
- The ATLAS late-entry numbers come from a replica, not the members' own simulators. MD's 2026 rows used 1m bars, the
  replica uses 5m. The replica base is $400-1,500 above the book per period; read the delays against the replica base.
- ATLAS one-at-a-time "stop cap" variants can only tighten (wider stops were never in the book). A member's entry settings
  that are categories (EMA window / trend / pullback, SR level set) or zero (SR depth 0.0, EMA displacement 0.0) cannot be
  scaled ±10/20%; they were not varied.
- SR's min_rr was run at four values, but with SR's fixed 2R target it changes nothing (identical to live). Those four rows
  were removed as duplicates.
- ORACLE: the pre-registered ridge (0.01) let one feature with 5 contrary rows reach a near-zero probability. The ridge 10
  run was added after seeing that. It is a sensitivity only, never in BH, and it did not rescue the forecast. The VIX was
  missing on 3 setup days (filled with 20); the volatility percentile was missing early on (filled with 0.5).
- The HMM labels on 2021-25 come from parameters fitted on 2026 Jan-Jun (later data). Each label is still a forward-only
  forecast, but the state definitions come from 2026, so the 2021-25 regime rows are a reference, not a test of real time.
- Cross-check: LIT's base $/month here ($5,523 / $1,585 / -$13) matches the 2026-12-02 context study's live LIT
  ($5,456 / $1,698 / -$85 on slightly different spans). The LIT backtest used here reproduced the golden book on 631 of 631
  days in round 1.
- The verdict wording (VERDICT dict in round2.py) and these recommendations were written after reading the numbers. The
  scenario list, periods, costs, the 10/20% steps and the tests were fixed before the first run.
- The neighbourhood's DSR uses the neighbourhood's variant count. LIT's true search history (rounds of research since
  2026) is larger and not countable from the repo. The N = 1,000 column shows how much that matters.

## Limitations

- The owner's real fills (NinjaTrader / MFFU) are not in this data. Slippage and missed fills are modelled, not measured.
  Measuring them needs the PC's fill log against the backtest's bar.
- 2026 is one year: 80 + 50 LIT trades and 104 + 68 ATLAS trades. Every 2026 result has wide error bars.
- The regimes use only OHLCV and VIX. Anything else (order flow, options positioning) is "not answerable with OHLCV".
- PBO over a neighbourhood of near-identical settings measures how stable the ranking is, not whether the family has an
  edge (the cloud's share-profitable answers that).

## Reproduce

    python -X utf8 research/atomic/nemesis.py      # ~8 min (LIT ~2, ATLAS ~5, SR ~4, MD <1): nemesis_results.json
    python -X utf8 research/atomic/round2.py       # ~15 s: round2_results.json, this file's tables, nemesis.json, registry
    python -X utf8 -m tests.test_atomic            # ~2 s, synthetic

<!-- AUTO:BEGIN (research/atomic/round2.py writes everything below; edit above) -->

## A. NEMESIS: every scenario (net $ at the real $1.90 commission + the backtest's own 1 tick)

### LIT (LIT's standard backtest size ($800 risk up to a 20-pt stop, weekly-stop multiplier))

| scenario | period | trades | net $ | PF | max DD $ | $/month | trades/wk |
|---|---|---:|---:|---:|---:|---:|---:|
| base | 2021-25 | 511 | -664 | 0.99 | -20,378 | -13 | 2.39 |
| base | 2026 Jan-Jun | 80 | 33,666 | 4.92 | -2,213 | 5,523 | 3.12 |
| base | 2026 Jul-Dec | 50 | 8,454 | 2.27 | -1,419 | 1,585 | 2.23 |
| slip+1 | 2021-25 | 511 | -4,521 | 0.96 | -22,286 | -89 | 2.39 |
| slip+1 | 2026 Jan-Jun | 80 | 33,196 | 4.73 | -2,247 | 5,446 | 3.12 |
| slip+1 | 2026 Jul-Dec | 50 | 8,270 | 2.22 | -1,466 | 1,551 | 2.23 |
| slip+2 | 2021-25 | 511 | -8,378 | 0.92 | -24,512 | -164 | 2.39 |
| slip+2 | 2026 Jan-Jun | 80 | 32,726 | 4.55 | -2,281 | 5,369 | 3.12 |
| slip+2 | 2026 Jul-Dec | 50 | 8,086 | 2.17 | -1,513 | 1,516 | 2.23 |
| delay1 | 2021-25 | 500 | 6,401 | 1.06 | -19,015 | 126 | 2.33 |
| delay1 | 2026 Jan-Jun | 79 | 27,371 | 4.20 | -2,029 | 4,491 | 3.09 |
| delay1 | 2026 Jul-Dec | 51 | 11,150 | 2.74 | -1,722 | 2,091 | 2.28 |
| delay2 | 2021-25 | 489 | 7,086 | 1.07 | -18,794 | 139 | 2.28 |
| delay2 | 2026 Jan-Jun | 78 | 25,649 | 3.78 | -3,633 | 4,208 | 3.05 |
| delay2 | 2026 Jul-Dec | 51 | 2,443 | 1.34 | -2,428 | 458 | 2.28 |
| comm x1.5 | 2021-25 | 511 | -4,328 | 0.96 | -22,191 | -85 | 2.39 |
| comm x1.5 | 2026 Jan-Jun | 80 | 33,220 | 4.74 | -2,245 | 5,450 | 3.12 |
| comm x1.5 | 2026 Jul-Dec | 50 | 8,279 | 2.22 | -1,464 | 1,552 | 2.23 |
| miss10 p5 | 2021-25 | 449 | -10,436 | 0.89 | -25,072 | -204 | 2.10 |
| miss10 p5 | 2026 Jan-Jun | 68 | 23,460 | 4.04 | -2,541 | 3,849 | 2.66 |
| miss10 p5 | 2026 Jul-Dec | 42 | 4,239 | 1.69 | -1,871 | 795 | 1.88 |
| miss10 p50 | 2021-25 | 460 | 172 | 1.00 | -18,181 | 4 | 2.15 |
| miss10 p50 | 2026 Jan-Jun | 72 | 31,514 | 5.03 | -2,111 | 5,170 | 2.81 |
| miss10 p50 | 2026 Jul-Dec | 45 | 8,023 | 2.32 | -1,419 | 1,504 | 2.01 |
| miss10 p95 | 2021-25 | 470 | 8,222 | 1.09 | -14,056 | 161 | 2.19 |
| miss10 p95 | 2026 Jan-Jun | 76 | 34,742 | 6.04 | -1,818 | 5,700 | 2.97 |
| miss10 p95 | 2026 Jul-Dec | 48 | 9,554 | 2.85 | -1,239 | 1,792 | 2.14 |
| miss20 p5 | 2021-25 | 395 | -12,609 | 0.85 | -25,352 | -247 | 1.84 |
| miss20 p5 | 2026 Jan-Jun | 58 | 17,220 | 3.37 | -2,681 | 2,825 | 2.27 |
| miss20 p5 | 2026 Jul-Dec | 35 | 2,883 | 1.57 | -1,859 | 541 | 1.56 |
| miss20 p50 | 2021-25 | 408 | -482 | 0.99 | -17,281 | -9 | 1.90 |
| miss20 p50 | 2026 Jan-Jun | 63 | 27,094 | 4.99 | -2,052 | 4,445 | 2.46 |
| miss20 p50 | 2026 Jul-Dec | 40 | 7,096 | 2.37 | -1,409 | 1,330 | 1.79 |
| miss20 p95 | 2021-25 | 421 | 10,503 | 1.14 | -11,307 | 206 | 1.97 |
| miss20 p95 | 2026 Jan-Jun | 69 | 33,873 | 6.39 | -1,568 | 5,557 | 2.70 |
| miss20 p95 | 2026 Jul-Dec | 44 | 9,671 | 3.10 | -1,142 | 1,813 | 1.96 |
| stack: slip+1, comm x1.5, miss10 p5 | 2021-25 | 449 | -17,077 | 0.82 | -29,285 | -334 | 2.10 |
| stack: slip+1, comm x1.5, miss10 p5 | 2026 Jan-Jun | 68 | 22,640 | 3.73 | -2,687 | 3,715 | 2.66 |
| stack: slip+1, comm x1.5, miss10 p5 | 2026 Jul-Dec | 42 | 3,927 | 1.62 | -2,012 | 736 | 1.88 |
| stack: slip+1, comm x1.5, miss10 p50 | 2021-25 | 460 | -6,663 | 0.93 | -21,940 | -131 | 2.15 |
| stack: slip+1, comm x1.5, miss10 p50 | 2026 Jan-Jun | 72 | 30,718 | 4.67 | -2,180 | 5,040 | 2.81 |
| stack: slip+1, comm x1.5, miss10 p50 | 2026 Jul-Dec | 45 | 7,701 | 2.22 | -1,511 | 1,444 | 2.01 |
| stack: slip+1, comm x1.5, miss10 p95 | 2021-25 | 470 | 1,473 | 1.02 | -17,599 | 29 | 2.19 |
| stack: slip+1, comm x1.5, miss10 p95 | 2026 Jan-Jun | 76 | 33,899 | 5.55 | -1,890 | 5,562 | 2.97 |
| stack: slip+1, comm x1.5, miss10 p95 | 2026 Jul-Dec | 48 | 9,272 | 2.72 | -1,277 | 1,739 | 2.14 |

Parameter neighbourhood (LIT), net $ per period:

| variant | 2021-25 | 2026 Jan-Jun | 2026 Jul-Dec |
|---|---:|---:|---:|
| live | -664 | 33,666 | 8,454 |
| disp=0.64 (-20%) | -20,707 | 36,015 | 8,856 |
| disp=0.72 (-10%) | -10,976 | 32,720 | 7,246 |
| disp=0.88 (+10%) | -11,232 | 30,106 | 5,495 |
| disp=0.96 (+20%) | -11,949 | 23,362 | 2,332 |
| depth=0.4 (-20%) | -3,195 | 33,666 | 8,454 |
| depth=0.45 (-10%) | -2,197 | 33,666 | 8,454 |
| depth=0.55 (+10%) | 538 | 33,666 | 8,453 |
| depth=0.6 (+20%) | -2,951 | 34,226 | 8,453 |
| idm_dist=0.8 (-20%) | 2,218 | 32,943 | 2,268 |
| idm_dist=0.9 (-10%) | 1,068 | 32,895 | 6,571 |
| idm_dist=1.1 (+10%) | 768 | 34,533 | 7,818 |
| idm_dist=1.2 (+20%) | 671 | 30,549 | 9,811 |
| idm_age=29 (-19%) | -1,137 | 33,848 | 12,916 |
| idm_age=32 (-11%) | -1,335 | 33,600 | 8,454 |
| idm_age=40 (+11%) | -1,030 | 33,666 | 8,454 |
| idm_age=43 (+19%) | -1,744 | 33,666 | 8,454 |
| wait=5 (-17%) | -3,342 | 31,827 | 8,809 |
| wait=7 (+17%) | -1,737 | 33,666 | 8,454 |
| cisd1m=18 (-18%) | -3,324 | 24,112 | 5,813 |
| cisd1m=20 (-9%) | -664 | 33,666 | 8,028 |
| cisd1m=24 (+9%) | -664 | 33,407 | 8,455 |
| cisd1m=26 (+18%) | 6,059 | 33,407 | 8,272 |
| min_stop=6.4 (-20%) | 1,761 | 33,666 | 8,454 |
| min_stop=7.2 (-10%) | -862 | 33,666 | 8,454 |
| min_stop=8.8 (+10%) | -780 | 33,666 | 8,454 |
| min_stop=9.6 (+20%) | 1,464 | 33,666 | 8,454 |
| max_stop=64 (-20%) | -1,640 | 33,303 | 7,874 |
| max_stop=72 (-10%) | -880 | 33,617 | 8,400 |
| max_stop=88 (+10%) | -669 | 33,681 | 8,337 |
| max_stop=96 (+20%) | -669 | 33,040 | 8,337 |
| vix_k=0.8 (-20%) | -1,133 | 32,684 | 6,128 |
| vix_k=0.9 (-10%) | -3,157 | 33,494 | 7,758 |
| vix_k=1.1 (+10%) | 1,698 | 32,920 | 8,990 |
| vix_k=1.2 (+20%) | 3,190 | 33,502 | 9,199 |
| min_rr=1.2 (-20%) | 943 | 33,980 | 8,454 |
| min_rr=1.35 (-10%) | 136 | 33,666 | 8,454 |
| min_rr=1.65 (+10%) | 1,725 | 33,666 | 8,454 |
| min_rr=1.8 (+20%) | 1,585 | 33,666 | 8,454 |
| max_rr=6.4 (-20%) | 2,515 | 27,239 | 6,168 |
| max_rr=7.2 (-10%) | -4,890 | 30,628 | 7,379 |
| max_rr=8.8 (+10%) | -4,284 | 37,151 | 6,026 |
| max_rr=9.6 (+20%) | -2,771 | 33,815 | 4,877 |
| be_r=0.8 (-20%) | -18,530 | 33,239 | 5,086 |
| be_r=0.9 (-10%) | -5,056 | 32,735 | 8,225 |
| be_r=1.1 (+10%) | 447 | 33,533 | 8,454 |
| be_r=1.2 (+20%) | 1,287 | 31,424 | 8,454 |
| be_off=1 (-20%) | -1,438 | 33,570 | 8,431 |
| be_off=1.125 (-10%) | -1,051 | 33,618 | 8,442 |
| be_off=1.375 (+10%) | -276 | 33,714 | 8,465 |
| be_off=1.5 (+20%) | 111 | 33,762 | 8,476 |
| tcheck_x=0.24 (-20%) | -664 | 33,817 | 8,311 |
| tcheck_x=0.27 (-10%) | -664 | 33,666 | 8,311 |
| tcheck_x=0.33 (+10%) | -664 | 33,666 | 8,273 |
| tcheck_x=0.36 (+20%) | -664 | 33,325 | 7,981 |
| tcheck_mfe=0.4 (-20%) | -664 | 33,666 | 8,162 |
| tcheck_mfe=0.45 (-10%) | -664 | 33,666 | 8,162 |
| tcheck_mfe=0.55 (+10%) | -664 | 33,752 | 8,700 |
| tcheck_mfe=0.6 (+20%) | -664 | 33,752 | 8,700 |
| tcheck_at=12 (-20%) | -628 | 33,334 | 7,483 |
| tcheck_at=14 (-7%) | -670 | 33,484 | 7,962 |
| tcheck_at=16 (+7%) | -604 | 33,414 | 8,249 |
| tcheck_at=18 (+20%) | -616 | 33,008 | 8,206 |

Random joint changes (200 configs, every parameter x U(0.8, 1.2) at once):

| period | share profitable | p5 $ | median $ | p95 $ | live $ | live percentile |
|---|---:|---:|---:|---:|---:|---:|
| 2021-25 | 8.5% | -21,187 | -9,056 | 2,631 | -664 | 89.5 |
| 2026 Jan-Jun | 100.0% | 20,613 | 28,665 | 34,740 | 33,666 | 92.5 |
| 2026 Jul-Dec | 95.5% | 61 | 4,398 | 9,408 | 8,454 | 92.5 |

Overfitting statistics (CSCV PBO: Bailey, Borwein, Lopez de Prado & Zhu 2017; DSR: Bailey & Lopez de Prado 2014):

| set | span | PBO | IS-best median OOS rank | IS-best loses OOS |
|---|---|---:|---:|---:|
| one-at-a-time (N=63) | 2021-11..2026-12 (S=16) | 0.878 | 0.188 | 0.09 |
| one-at-a-time (N=63) | 2026 only (S=8) | 0.471 | 0.508 | 0.0 |
| joint cloud (N=201) | 2021-11..2026-12 (S=16) | 0.708 | 0.307 | 0.263 |
| joint cloud (N=201) | 2026 only (S=8) | 0.314 | 0.713 | 0.0 |

| DSR on the live daily P&L | annual SR | N variants | DSR (var 1/T) | DSR (neighbourhood var) | DSR if N = 1000 |
|---|---:|---:|---:|---:|---:|
| 2021-11..2026-12 | 0.84 | 63 | 0.3084 | 0.9356 | 0.0644 |
| 2026 only | 3.24 | 63 | 0.9054 | 1.0 | 0.4379 |

### ATLAS (a fixed $250 a trade)

| scenario | period | trades | net $ | PF | max DD $ | $/month | trades/wk |
|---|---|---:|---:|---:|---:|---:|---:|
| base | 2021-25 | 999 | 10,364 | 1.08 | -11,403 | 200 | 4.60 |
| base | 2026 Jan-Jun | 104 | 18,362 | 2.92 | -1,062 | 3,012 | 4.06 |
| base | 2026 Jul-Dec | 68 | 10,648 | 2.85 | -876 | 2,015 | 3.06 |
| slip+1 | 2021-25 | 999 | 5,765 | 1.04 | -13,747 | 111 | 4.60 |
| slip+1 | 2026 Jan-Jun | 104 | 18,050 | 2.85 | -1,072 | 2,961 | 4.06 |
| slip+1 | 2026 Jul-Dec | 68 | 10,479 | 2.79 | -911 | 1,983 | 3.06 |
| slip+2 | 2021-25 | 999 | 1,166 | 1.01 | -16,092 | 23 | 4.60 |
| slip+2 | 2026 Jan-Jun | 104 | 17,738 | 2.78 | -1,082 | 2,910 | 4.06 |
| slip+2 | 2026 Jul-Dec | 68 | 10,310 | 2.73 | -946 | 1,951 | 3.06 |
| comm x1.5 | 2021-25 | 999 | 5,995 | 1.05 | -13,629 | 116 | 4.60 |
| comm x1.5 | 2026 Jan-Jun | 104 | 18,065 | 2.85 | -1,072 | 2,964 | 4.06 |
| comm x1.5 | 2026 Jul-Dec | 68 | 10,488 | 2.79 | -909 | 1,984 | 3.06 |
| replica base | 2021-25 | 999 | 10,882 | 1.09 | -10,798 | 210 | 4.60 |
| replica base | 2026 Jan-Jun | 104 | 19,866 | 3.02 | -1,062 | 3,259 | 4.06 |
| replica base | 2026 Jul-Dec | 68 | 11,061 | 2.96 | -876 | 2,093 | 3.06 |
| delay1 (replica) | 2021-25 | 935 | 4,551 | 1.04 | -18,061 | 88 | 4.30 |
| delay1 (replica) | 2026 Jan-Jun | 95 | 18,685 | 3.37 | -1,014 | 3,065 | 3.71 |
| delay1 (replica) | 2026 Jul-Dec | 64 | 9,330 | 2.78 | -1,005 | 1,765 | 2.88 |
| delay2 (replica) | 2021-25 | 854 | 2,482 | 1.02 | -18,528 | 48 | 3.93 |
| delay2 (replica) | 2026 Jan-Jun | 86 | 9,522 | 2.29 | -1,527 | 1,562 | 3.36 |
| delay2 (replica) | 2026 Jul-Dec | 51 | 13,682 | 5.51 | -464 | 2,589 | 2.30 |
| miss10 p5 | 2021-25 | 883 | 2,147 | 1.02 | -14,638 | 42 | 4.07 |
| miss10 p5 | 2026 Jan-Jun | 89 | 13,619 | 2.52 | -1,306 | 2,235 | 3.48 |
| miss10 p5 | 2026 Jul-Dec | 57 | 6,769 | 2.29 | -1,442 | 1,280 | 2.57 |
| miss10 p50 | 2021-25 | 899 | 8,710 | 1.08 | -11,045 | 168 | 4.14 |
| miss10 p50 | 2026 Jan-Jun | 94 | 16,601 | 2.90 | -1,062 | 2,724 | 3.67 |
| miss10 p50 | 2026 Jul-Dec | 61 | 9,746 | 2.90 | -876 | 1,844 | 2.75 |
| miss10 p95 | 2021-25 | 915 | 14,810 | 1.13 | -8,574 | 286 | 4.21 |
| miss10 p95 | 2026 Jan-Jun | 99 | 19,070 | 3.33 | -871 | 3,129 | 3.87 |
| miss10 p95 | 2026 Jul-Dec | 65 | 11,183 | 3.27 | -727 | 2,115 | 2.93 |
| miss20 p5 | 2021-25 | 775 | 375 | 1.00 | -15,231 | 7 | 3.57 |
| miss20 p5 | 2026 Jan-Jun | 75 | 10,303 | 2.36 | -1,506 | 1,690 | 2.93 |
| miss20 p5 | 2026 Jul-Dec | 50 | 5,627 | 2.11 | -1,649 | 1,065 | 2.25 |
| miss20 p50 | 2021-25 | 796 | 8,284 | 1.08 | -10,470 | 160 | 3.66 |
| miss20 p50 | 2026 Jan-Jun | 83 | 15,021 | 2.97 | -1,062 | 2,464 | 3.24 |
| miss20 p50 | 2026 Jul-Dec | 54 | 8,723 | 2.88 | -1,002 | 1,650 | 2.43 |
| miss20 p95 | 2021-25 | 815 | 16,276 | 1.17 | -7,738 | 315 | 3.75 |
| miss20 p95 | 2026 Jan-Jun | 89 | 18,013 | 3.64 | -838 | 2,955 | 3.48 |
| miss20 p95 | 2026 Jul-Dec | 59 | 10,951 | 3.66 | -640 | 2,072 | 2.66 |
| stack: slip+1, comm x1.5, miss10 p5 | 2021-25 | 883 | -5,950 | 0.95 | -19,885 | -115 | 4.07 |
| stack: slip+1, comm x1.5, miss10 p5 | 2026 Jan-Jun | 89 | 13,068 | 2.41 | -1,414 | 2,144 | 3.48 |
| stack: slip+1, comm x1.5, miss10 p5 | 2026 Jul-Dec | 57 | 6,474 | 2.19 | -1,494 | 1,224 | 2.57 |
| stack: slip+1, comm x1.5, miss10 p50 | 2021-25 | 899 | 543 | 1.00 | -15,450 | 10 | 4.14 |
| stack: slip+1, comm x1.5, miss10 p50 | 2026 Jan-Jun | 94 | 16,058 | 2.77 | -1,082 | 2,634 | 3.67 |
| stack: slip+1, comm x1.5, miss10 p50 | 2026 Jul-Dec | 61 | 9,440 | 2.77 | -944 | 1,786 | 2.75 |
| stack: slip+1, comm x1.5, miss10 p95 | 2021-25 | 915 | 6,690 | 1.06 | -11,582 | 129 | 4.21 |
| stack: slip+1, comm x1.5, miss10 p95 | 2026 Jan-Jun | 99 | 18,488 | 3.17 | -894 | 3,033 | 3.87 |
| stack: slip+1, comm x1.5, miss10 p95 | 2026 Jul-Dec | 65 | 10,876 | 3.12 | -765 | 2,058 | 2.93 |

Replica agreement (the replay re-walks each stored entry / stop / target on the kit 5m bars):

| period | book trades | replayed | same exit kind | corr of $ |
|---|---:|---:|---:|---:|
| 2021-25 | 999 | 999 | 0.943 | 0.978 |
| 2026 Jan-Jun | 104 | 104 | 0.923 | 0.967 |
| 2026 Jul-Dec | 68 | 68 | 0.956 | 0.995 |

Parameter neighbourhood (ATLAS), net $ per period:

| variant | 2021-25 | 2026 Jan-Jun | 2026 Jul-Dec |
|---|---:|---:|---:|
| replica base | 10,882 | 19,866 | 11,061 |
| target distance x0.8 | 2,942 | 14,802 | 12,373 |
| target distance x0.9 | 3,920 | 16,942 | 10,730 |
| target distance x1.1 | 14,057 | 19,938 | 9,471 |
| target distance x1.2 | 17,208 | 19,371 | 9,491 |
| EMA breakeven trigger (R) x0.8 | 10,192 | 19,134 | 10,574 |
| EMA breakeven trigger (R) x0.9 | 9,725 | 19,134 | 10,409 |
| EMA breakeven trigger (R) x1.1 | 8,276 | 19,623 | 10,825 |
| EMA breakeven trigger (R) x1.2 | 5,806 | 19,314 | 10,825 |
| EMA breakeven offset (pts) x0.8 | 11,120 | 19,829 | 11,050 |
| EMA breakeven offset (pts) x0.9 | 11,365 | 19,847 | 11,055 |
| EMA breakeven offset (pts) x1.1 | 11,129 | 19,882 | 11,067 |
| EMA breakeven offset (pts) x1.2 | 11,376 | 19,903 | 11,073 |
| 15-min check: below entry (R) x0.8 | 9,602 | 19,971 | 11,061 |
| 15-min check: below entry (R) x0.9 | 10,532 | 19,971 | 11,061 |
| 15-min check: below entry (R) x1.1 | 10,022 | 19,866 | 10,977 |
| 15-min check: below entry (R) x1.2 | 10,409 | 19,866 | 11,228 |
| 15-min check: best so far (R) x0.8 | 11,323 | 19,866 | 10,977 |
| 15-min check: best so far (R) x0.9 | 11,406 | 19,866 | 11,061 |
| 15-min check: best so far (R) x1.1 | 11,089 | 19,866 | 11,061 |
| 15-min check: best so far (R) x1.2 | 11,089 | 20,030 | 11,061 |
| stop cap 80 pts (tighter only) x0.8 | 7,111 | 18,050 | 7,579 |
| stop cap 80 pts (tighter only) x0.9 | 8,252 | 20,485 | 9,459 |

Random joint changes (200 configs, every parameter x U(0.8, 1.2) at once):

| period | share profitable | p5 $ | median $ | p95 $ | live $ | live percentile |
|---|---:|---:|---:|---:|---:|---:|
| 2021-25 | 99.0% | 1,973 | 7,261 | 15,736 | 10,882 | 75.5 |
| 2026 Jan-Jun | 100.0% | 14,334 | 18,477 | 20,286 | 19,866 | 86.0 |
| 2026 Jul-Dec | 100.0% | 8,640 | 10,241 | 11,159 | 11,061 | 92.0 |

Overfitting statistics (CSCV PBO: Bailey, Borwein, Lopez de Prado & Zhu 2017; DSR: Bailey & Lopez de Prado 2014):

| set | span | PBO | IS-best median OOS rank | IS-best loses OOS |
|---|---|---:|---:|---:|
| one-at-a-time (N=23) | 2021-11..2026-12 (S=16) | 0.763 | 0.292 | 0.018 |
| one-at-a-time (N=23) | 2026 only (S=8) | 0.514 | 0.312 | 0.0 |
| joint cloud (N=201) | 2021-11..2026-12 (S=16) | 0.401 | 0.569 | 0.023 |
| joint cloud (N=201) | 2026 only (S=8) | 0.386 | 0.589 | 0.0 |

| DSR on the live daily P&L | annual SR | N variants | DSR (var 1/T) | DSR (neighbourhood var) | DSR if N = 1000 |
|---|---:|---:|---:|---:|---:|
| 2021-11..2026-12 | 1.14 | 23 | 0.7638 | 0.9931 | 0.24 |
| 2026 only | 4.35 | 23 | 0.9993 | 1.0 | 0.9151 |

### ATLAS member SR (NY reclaim): entry-side neighbourhood (its own generator, $250 a trade, data to 2026-12-03)

| variant | 2021-25 | 2026 Jan-Jun | 2026 Jul-Dec |
|---|---:|---:|---:|
| live | 4,408 | 5,191 | 1,188 |
| disp=0.24 | 3,469 | 5,585 | 872 |
| disp=0.27 | 3,874 | 5,324 | 1,091 |
| disp=0.33 | 5,741 | 5,191 | 1,188 |
| disp=0.36 | 5,361 | 4,574 | 884 |
| W=3 | 4,702 | 5,005 | 598 |
| W=5 | 4,693 | 4,441 | 1,188 |
| tg=1.6 | 1,466 | 3,769 | 1,149 |
| tg=1.8 | 1,841 | 4,480 | 872 |
| tg=2.2 | 7,112 | 4,848 | 1,505 |
| tg=2.4 | 6,125 | 4,528 | 1,162 |
| max_stop=64 | 301 | 5,106 | 268 |
| max_stop=72 | 2,118 | 5,502 | 1,186 |
| max_stop=88 | 4,026 | 5,343 | 654 |
| max_stop=96 | 4,020 | 5,233 | 71 |

depth 0.0 cannot be scaled by +-10/20%; min_rr does nothing with the fixed 2R target; the 15-minute check thresholds are covered by the ATLAS replay

### ATLAS member MD (MACD divergence at a sweep): entry-side neighbourhood (its own generator, $250 a trade, data to 2026-12-03)

Live variant reproduces the stored rows: 387 of 387 matched (to 2026-10-16).

| variant | 2021-25 | 2026 Jan-Jun | 2026 Jul-Dec |
|---|---:|---:|---:|
| live | 8,526 | 8,882 | 2,634 |
| W=19 | 7,191 | 7,285 | 2,854 |
| W=22 | 9,297 | 8,882 | 2,634 |
| W=26 | 8,087 | 8,882 | 2,641 |
| W=29 | 7,379 | 8,642 | 2,434 |
| LB=38 | 7,836 | 8,675 | 1,027 |
| LB=43 | 8,251 | 9,035 | 943 |
| LB=53 | 5,570 | 7,180 | 2,187 |
| LB=58 | 10,824 | 7,180 | 2,187 |
| depth=0.4 | 7,540 | 8,643 | 2,634 |
| depth=0.45 | 7,858 | 8,882 | 2,634 |
| depth=0.55 | 9,698 | 6,780 | 2,943 |
| depth=0.6 | 9,684 | 6,780 | 1,839 |

the 2026 trade path of the stored MD rows used 1m bars; this re-run is the generator's own 5m path

## B. MORPHEUS: regimes

HMM fitted on 126 days of 2026 Jan-Jun: BIC {2: 702.9, 3: 720.2} -> 2 states; mean day range [1.42, 2.72] % of price, mean day return [0.262, -0.211] %; fitted transition matrix [[0.855, 0.145], [0.263, 0.737]].

| period | label | stay same next day | mean run (days) | share of days per state |
|---|---|---:|---:|---|
| 2021-25 | vol_tercile | 0.894 | 9.38 | [0.358, 0.28, 0.361] |
| 2021-25 | trend_tercile | 0.729 | 3.47 | [0.359, 0.327, 0.314] |
| 2021-25 | hmm | 0.821 | 5.57 | [0.782, 0.218] |
| 2026 Jan-Jun | vol_tercile | 0.929 | 12.8 | [0.07, 0.266, 0.664] |
| 2026 Jan-Jun | trend_tercile | 0.741 | 3.62 | [0.23, 0.322, 0.448] |
| 2026 Jan-Jun | hmm | 0.756 | 4.0 | [0.719, 0.281] |
| 2026 Jul-Dec | vol_tercile | 0.91 | 10.18 | [0.223, 0.179, 0.598] |
| 2026 Jul-Dec | trend_tercile | 0.593 | 2.37 | [0.253, 0.325, 0.422] |
| 2026 Jul-Dec | hmm | 0.775 | 4.31 | [0.58, 0.42] |

Tests (difference in mean $ per trade, regime vs the rest; day-block bootstrap; q = BH across both rounds):

| bot | contrast | verdict | 2021-25 $ (n in/out, p, q) | 2026 Jan-Jun | 2026 Jul-Dec |
|---|---|---|---|---|---|
| LIT | hmm s1 vs rest | INCONCLUSIVE | 123 (102/409, p 0.062, q 0.3982) | -86 (18/62, p 0.724, q 0.9204) | -217 (13/37, p 0.1502, q 0.5003) |
| LIT | trend strong vs weak | INCONCLUSIVE | 37 (102/123, p 0.701, q 0.9204) | 168 (29/9, p None, q None) | 69 (12/12, p 0.776, q 0.9231) |
| LIT | vol hi vs lo | INCONCLUSIVE | 134 (179/180, p 0.074, q 0.4261) | -530 (46/8, p None, q None) | -455 (25/16, p 0.0481, q 0.3619) |
| ATLAS | hmm s1 vs rest | INCONCLUSIVE | 6 (199/800, p 0.844, q 0.9525) | 118 (26/78, p 0.41, q 0.7431) | 109 (26/42, p 0.409, q 0.7431) |
| ATLAS | trend strong vs weak | INCONCLUSIVE | 95 (187/241, p 0.04, q 0.316) | 64 (33/16, p 0.7049, q 0.9204) | -165 (24/12, p 0.4034, q 0.7431) |
| ATLAS | vol hi vs lo | INCONCLUSIVE | 50 (338/337, p 0.152, q 0.5003) | 291 (65/8, p None, q None) | 217 (42/15, p 0.0185, q 0.2432) |

LIT: mean $ per trade by volatility tercile (v0 low .. v2 high) x trend tercile (t0 weak .. t2 strong), n in brackets:

| period | v0t0 | v0t1 | v0t2 | v1t0 | v1t1 | v1t2 | v2t0 | v2t1 | v2t2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021-25 | -17 (36) | -1 (30) | 14 (43) | 79 (39) | -32 (20) | -82 (28) | -29 (48) | 66 (44) | 206 (31) |
| 2026 Jan-Jun | - (0) | -170 (1) | - (0) | 959 (3) | -139 (7) | 165 (14) | -100 (6) | 319 (10) | 659 (15) |
| 2026 Jul-Dec | 286 (3) | 847 (3) | 22 (5) | - (0) | - (0) | - (0) | -111 (9) | -149 (5) | 81 (7) |

ATLAS: mean $ per trade by volatility tercile (v0 low .. v2 high) x trend tercile (t0 weak .. t2 strong), n in brackets:

| period | v0t0 | v0t1 | v0t2 | v1t0 | v1t1 | v1t2 | v2t0 | v2t1 | v2t2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021-25 | -45 (64) | -57 (64) | 87 (90) | -83 (78) | 40 (55) | 4 (50) | 23 (99) | 65 (90) | 89 (47) |
| 2026 Jan-Jun | - (0) | 214 (1) | - (0) | 229 (4) | 83 (8) | 238 (17) | 160 (12) | 211 (18) | 244 (16) |
| 2026 Jul-Dec | -160 (2) | 393 (1) | -55 (7) | - (0) | -220 (1) | 1,209 (1) | 322 (10) | 327 (14) | 64 (16) |

## C. ORACLE: P(target before stop) for LIT setups

Rows (setups that end at the target or the stop, no breakeven / 15-min check): {'2021-25': 585, '2026H1': 114, '2026H2': 66}. Jan-Jun base rate 0.202. Forward selection on Jan-Jun (blocked 5-fold CV log loss, base 0.5184): [{'add': 'pre0930', 'cv_logloss': 0.5102}] -> features ['pre0930'], standardised coefficients {'const': -1.593, 'pre0930': 1.277}; 17 feature sets tried. Verdict: INCONCLUSIVE.

pre-registered (ridge 0.01):

| period | n | base rate | Brier model | Brier base | Brier skill | log loss model | log loss base | gain (nats, CI, p) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 2026 Jan-Jun | 114 | 0.202 | 0.1592 | 0.161 | 0.0116 | 0.4927 | 0.5028 | 0.0101 [0.0008, 0.021], p 0.031 |
| 2026 Jul-Dec | 66 | 0.212 | 0.1701 | 0.1672 | -0.0173 | 0.5933 | 0.5171 | -0.0763 [-0.2773, 0.0231], p 0.699 |
| 2021-25 | 585 | 0.162 | 0.1373 | 0.1376 | 0.0023 | 0.4931 | 0.4487 | -0.0444 [-0.1009, 0.0051], p 0.086 |

post-hoc sensitivity (ridge 10):

| period | n | base rate | Brier model | Brier base | Brier skill | log loss model | log loss base | gain (nats, CI, p) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 2026 Jan-Jun | 114 | 0.202 | 0.1595 | 0.161 | 0.0095 | 0.4967 | 0.5028 | 0.0062 [0.0006, 0.0126], p 0.026 |
| 2026 Jul-Dec | 66 | 0.212 | 0.1681 | 0.1672 | -0.0054 | 0.5216 | 0.5171 | -0.0045 [-0.0356, 0.0139], p 0.743 |
| 2021-25 | 585 | 0.162 | 0.136 | 0.1376 | 0.0114 | 0.4426 | 0.4487 | 0.0061 [-0.0025, 0.0142], p 0.151 |

Reliability (pre-registered model; quantile bins of the forecast):

| period | bin | n | mean forecast | observed |
|---|---|---:|---:|---:|
| 2026 Jan-Jun | 0.001-0.211 | 5 | 0.001 | 0.0 |
| 2026 Jan-Jun | 0.211-0.211 | 109 | 0.211 | 0.211 |
| 2026 Jul-Dec | 0.001-0.211 | 5 | 0.001 | 0.2 |
| 2026 Jul-Dec | 0.211-0.211 | 61 | 0.211 | 0.213 |
| 2021-25 | 0.001-0.211 | 81 | 0.001 | 0.086 |
| 2021-25 | 0.211-0.211 | 504 | 0.211 | 0.175 |

## D. Test ledger (22 round-2 tests; BH within round 2 and across both rounds = 158 p-values; 553 configurations evaluated in round 2)

| test | period | unit | effect | 95% CI | p | q (round 2) | q (both rounds) |
|---|---|---|---:|---|---:|---:|---:|
| MORPHEUS.LIT.vol hi vs lo | 2021-25 | $ per trade (in - out) | 133.821 | [-11.471, 278.061] | 0.0740 | 0.221 | 0.426 |
| MORPHEUS.LIT.trend strong vs weak | 2021-25 | $ per trade (in - out) | 37.130 | [-151.078, 230.238] | 0.7010 | 0.815 | 0.920 |
| MORPHEUS.LIT.hmm s1 vs rest | 2021-25 | $ per trade (in - out) | 122.791 | [-3.329, 267.837] | 0.0620 | 0.221 | 0.398 |
| MORPHEUS.LIT.vol hi vs lo | 2026 Jan-Jun | $ per trade (in - out) | -529.512 | [-4,305.928, 975.251] | - | - | - |
| MORPHEUS.LIT.trend strong vs weak | 2026 Jan-Jun | $ per trade (in - out) | 167.787 | [-538.667, 964.984] | - | - | - |
| MORPHEUS.LIT.hmm s1 vs rest | 2026 Jan-Jun | $ per trade (in - out) | -86.468 | [-614.405, 528.254] | 0.7240 | 0.815 | 0.920 |
| MORPHEUS.LIT.vol hi vs lo | 2026 Jul-Dec | $ per trade (in - out) | -454.729 | [-1,129.325, -9.021] | 0.0481 | 0.216 | 0.362 |
| MORPHEUS.LIT.trend strong vs weak | 2026 Jul-Dec | $ per trade (in - out) | 68.688 | [-353.484, 482.615] | 0.7760 | 0.822 | 0.923 |
| MORPHEUS.LIT.hmm s1 vs rest | 2026 Jul-Dec | $ per trade (in - out) | -216.581 | [-524.016, 71.421] | 0.1502 | 0.304 | 0.500 |
| MORPHEUS.ATLAS.vol hi vs lo | 2021-25 | $ per trade (in - out) | 50.016 | [-18.990, 117.957] | 0.1520 | 0.304 | 0.500 |
| MORPHEUS.ATLAS.trend strong vs weak | 2021-25 | $ per trade (in - out) | 94.871 | [4.083, 187.204] | 0.0400 | 0.216 | 0.316 |
| MORPHEUS.ATLAS.hmm s1 vs rest | 2021-25 | $ per trade (in - out) | 6.379 | [-55.047, 69.107] | 0.8440 | 0.844 | 0.953 |
| MORPHEUS.ATLAS.vol hi vs lo | 2026 Jan-Jun | $ per trade (in - out) | 291.165 | [20.352, 475.927] | - | - | - |
| MORPHEUS.ATLAS.trend strong vs weak | 2026 Jan-Jun | $ per trade (in - out) | 63.513 | [-425.019, 393.903] | 0.7049 | 0.815 | 0.920 |
| MORPHEUS.ATLAS.hmm s1 vs rest | 2026 Jan-Jun | $ per trade (in - out) | 118.305 | [-134.822, 404.370] | 0.4100 | 0.615 | 0.743 |
| MORPHEUS.ATLAS.vol hi vs lo | 2026 Jul-Dec | $ per trade (in - out) | 216.784 | [49.335, 356.146] | 0.0185 | 0.166 | 0.243 |
| MORPHEUS.ATLAS.trend strong vs weak | 2026 Jul-Dec | $ per trade (in - out) | -165.144 | [-656.936, 175.177] | 0.4034 | 0.615 | 0.743 |
| MORPHEUS.ATLAS.hmm s1 vs rest | 2026 Jul-Dec | $ per trade (in - out) | 108.813 | [-154.192, 377.772] | 0.4090 | 0.615 | 0.743 |
| ORACLE.logloss gain vs base rate | 2026 Jul-Dec | nats per setup | -0.076 | [-0.277, 0.023] | 0.6990 | 0.815 | 0.920 |
| ORACLE.top-half minus bottom-half R | 2026 Jul-Dec | R | 0.617 | [-0.522, 1.584] | - | - | - |
| ORACLE.logloss gain vs base rate | 2021-25 | nats per setup | -0.044 | [-0.101, 0.005] | 0.0860 | 0.221 | 0.426 |
| ORACLE.top-half minus bottom-half R | 2021-25 | R | 0.611 | [0.333, 0.891] | 0.0005 | 0.009 | 0.013 |

<!-- AUTO:END -->
