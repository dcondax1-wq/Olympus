# ATHENA first look (market-state DB v1)

Built by `python -X utf8 tools/athena_db.py look` from `research/athena/market_state.parquet` (3,978 sessions, 2021-10-18 .. 2026-12-03). Bands were fixed in the builder and committed before this look ran (commit 281c85f90). Everything below is in-sample sorting of existing backtests: **hypotheses, not rules**.

Words: PF = profit factor on R (each trade the same size, costs in). $ = R x $250 a trade. 'few' = under 30 trades: proves nothing. 2021-25 LIT = 5m-only entries; 2026 LIT = 1m entries (not apples to apples, see the litbase lane).

## What the data says (plain words)

- **evidence**: NY is where the day moves: median NY range 249.6 pts (0.735x the daily ATR) vs London 114.9 and Asia 92.0 pts (1326 complete days each, Oct 2021 - Dec 2026).
- **evidence**: Event days widen NY: FOMC 1.054x daily ATR vs 0.728x on other days (41 FOMC days); jobs report 0.859x vs 0.707x (36 days since Oct 2023); CPI 0.735x vs 0.71x: CPI days are NOT wider.
- **evidence**: VIX sets the size in points, not in ATR: median NY range 182.0 pts at VIX <15 vs 333.5 pts at VIX 25+, but 0.72x vs 0.767x the daily ATR. The ATR already carries the VIX information.
- **evidence**: A sweep plus a close back inside is not a reversal by itself: in 3,120 clean events (a fresh PDH/PDL or Asia/London high-low taken by >= 1 tick, closed back inside within 30 min) the sweep's extreme was traded through again before the session ended 77.5% of the time (the median move back after the reclaim was 4.22x the 5m ATR, so both happen).
- **evidence**: Taking a session's high or low is the norm, not a signal: London trades beyond the Asia high or low on 90.6% of days, NY beyond the London high or low on 99.1%.
- **math**: Strategy tables use R (every trade the same size, costs in) and $ = R x $250; PF is on R. The runs' own $ (LIT's size rule) differ. Buckets under 30 trades are marked 'few' and prove nothing.
- **hypothesis**: LIT 2021-25 (5m entries) made its money only when the prior VIX was 25+ (PF 2.0, 70 trades, +$5,877); below 25 it lost (PF 0.92, 441 trades, -$4,052). Known since 2026-11-24 ('VIX 25+ is LIT's best band'). Not a filter: in 2026 LIT earned below 25 (PF 2.44, 124 trades, +$18,574) and had only 6 trades at 25+.
- **hypothesis**: LIT after a choppy 2 hours (ER < 0.20 on the 24 bars before the session): 2021-25 PF 0.81, 296 trades, -$6,372, but 2026 PF 2.83, 65 trades, +$13,289. The sign flips between periods: fails the both-periods rule, nothing to test.
- **hypothesis**: ATLAS does worst when the prior VIX was under 15: 2021-25 PF 0.79, 272 trades, -$8,597, 2026 PF 0.41, 11 trades, -$1,197. Same direction in both periods, but already tested and rejected (2026-11-18 / 11-23: post-hoc and a $ knife edge around 15). No new test from this alone.
- **hypothesis**: Weekdays flip: LIT Thursday 2021-25 PF 0.42, 91 trades, -$6,278 vs 2026 PF 1.64, 20 trades, +$1,794; ATLAS Friday 2021-25 PF 0.71, 231 trades, -$10,433 vs 2026 PF 4.12, 39 trades, +$11,450. Noise, as the 2026-12-02 intermarket study found.
- **hypothesis**: FOMC days: LIT 2021-25 PF 0.44, 20 trades, -$1,154, 2026 PF 3.93, 6 trades, +$1,494; ATLAS 2021-25 PF 0.57, 30 trades, -$2,274, 2026 PF 2.86, 7 trades, +$1,298. Too few trades and the sign flips; ATLAS's news-hour skip was already rejected (2026-12-02). Dec 9 (FOMC) is after this data.
- **unverified**: LIT since 2026-10-19 (edge-health replay on the PC-era bars, entry times not stored in the cloud): 10 trades, -6.2R (-$1,373 at the run's size), winners above +0.1R: 1. Counted in the 2026 rows above at day level only.

## Markets by session (complete sessions only)

| session | sessions | median range pts | range / daily ATR | median efficiency | PDH or PDL traded | clean sweep+reclaim |
|---|---|---|---|---|---|---|
| asia | 1326 | 92.0 | 0.275 | 0.095 | 41.8% | 25.9% |
| london | 1326 | 114.9 | 0.336 | 0.095 | 52.2% | 72.6% |
| ny | 1324 | 249.6 | 0.735 | 0.119 | 83.3% | 70.7% |

| NY by prior VIX | sessions | median range pts | range / daily ATR |
|---|---|---|---|
| VIX <15 | 287 | 182.0 | 0.72 |
| VIX 15-20 | 602 | 256.2 | 0.737 |
| VIX 20-25 | 243 | 267.8 | 0.727 |
| VIX 25+ | 192 | 333.5 | 0.767 |

## LIT

All: 2021-25 PF 1.03, 511 trades, +$1,825; 2026 PF 2.72, 130 trades, +$22,804.

**VIX band (prior close)** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| VIX <15 | 129 / 0.95 / -$709 | 14 (few) / 5.06 / +$5,178 |
| VIX 15-20 | 211 / 0.95 / -$1,197 | 94 / 2.06 / +$11,097 |
| VIX 20-25 | 101 / 0.84 / -$2,146 | 16 (few) / 2.98 / +$2,299 |
| VIX 25+ | 70 / 2.0 / +$5,877 | 6 (few) / 13.52 / +$4,230 |

**VXN band (prior close)** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| VXN <20 | 186 / 0.89 / -$2,424 | 7 (few) / 3.31 / +$1,439 |
| VXN 20-25 | 159 / 1.04 / +$818 | 81 / 3.14 / +$17,858 |
| VXN 25-30 | 94 / 0.72 / -$3,305 | 36 / 2.09 / +$4,046 |
| VXN 30+ | 72 / 2.15 / +$6,736 | 6 (few) / 0.09 / -$538 |

**ER of the 24 bars before the session** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| ER <0.20 (chop) | 296 / 0.81 / -$6,372 | 65 / 2.83 / +$13,289 |
| ER 0.20-0.35 | 139 / 1.41 / +$6,395 | 33 / 3.36 / +$7,052 |
| ER 0.35-0.55 | 62 / 1.13 / +$999 | 20 (few) / 2.85 / +$2,633 |
| ER 0.55+ (trend) | 14 (few) / 1.51 / +$804 | 2 (few) / - / +$1,383 |

**weekday** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| Mon | 91 / 0.74 / -$2,830 | 22 (few) / 2.49 / +$3,626 |
| Tue | 123 / 1.25 / +$3,692 | 30 / 1.99 / +$3,631 |
| Wed | 111 / 1.36 / +$4,706 | 34 / 4.32 / +$8,056 |
| Thu | 91 / 0.42 / -$6,278 | 20 (few) / 1.64 / +$1,794 |
| Fri | 95 / 1.27 / +$2,535 | 24 (few) / 3.95 / +$5,696 |

**event days** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| FOMC day | 20 (few) / 0.44 / -$1,154 | 6 (few) / 3.93 / +$1,494 |
| no FOMC | 491 / 1.05 / +$2,978 | 124 / 2.67 / +$21,310 |
| CPI day | 12 (few) / 0.83 / -$268 | 6 (few) / 2.94 / +$930 |
| no CPI | 270 / 1.02 / +$597 | 124 / 2.71 / +$21,874 |
| NFP day | 11 (few) / 1.63 / +$522 | 7 (few) / 0.84 / -$159 |
| no NFP | 271 / 0.99 / -$193 | 123 / 2.88 / +$22,964 |

**session of the entry** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| asia | 0 / - / - | 0 / - / - |
| london | 367 / 1.0 / +$155 | 99 / 2.94 / +$19,375 |
| ny | 144 / 1.11 / +$1,670 | 21 (few) / 3.99 / +$4,982 |

## ATLAS

All: 2021-25 PF 1.09, 999 trades, +$14,073; 2026 PF 2.94, 172 trades, +$38,133.

**VIX band (prior close)** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| VIX <15 | 272 / 0.79 / -$8,597 | 11 (few) / 0.41 / -$1,197 |
| VIX 15-20 | 387 / 1.29 / +$16,657 | 125 / 3.45 / +$33,082 |
| VIX 20-25 | 202 / 1.06 / +$1,952 | 22 (few) / 1.84 / +$2,390 |
| VIX 25+ | 138 / 1.2 / +$4,062 | 14 (few) / 4.01 / +$3,856 |

**VXN band (prior close)** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| VXN <20 | 373 / 0.76 / -$13,753 | 9 (few) / 1.1 / +$133 |
| VXN 20-25 | 305 / 1.43 / +$19,155 | 100 / 2.51 / +$17,025 |
| VXN 25-30 | 169 / 1.2 / +$5,062 | 48 / 4.01 / +$15,928 |
| VXN 30+ | 152 / 1.15 / +$3,608 | 15 (few) / 3.79 / +$5,046 |

**ER of the 24 bars before the session** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| ER <0.20 (chop) | 539 / 1.03 / +$2,611 | 102 / 3.38 / +$27,891 |
| ER 0.20-0.35 | 287 / 1.27 / +$11,407 | 40 / 1.47 / +$2,451 |
| ER 0.35-0.55 | 143 / 1.05 / +$983 | 27 (few) / 4.63 / +$8,303 |
| ER 0.55+ (trend) | 30 / 0.84 / -$928 | 3 (few) / 0.0 / -$512 |

**weekday** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| Mon | 120 / 0.97 / -$483 | 20 (few) / 4.38 / +$6,691 |
| Tue | 217 / 0.97 / -$1,083 | 41 / 2.91 / +$8,592 |
| Wed | 205 / 1.69 / +$20,838 | 39 / 1.79 / +$4,320 |
| Thu | 226 / 1.17 / +$5,233 | 33 / 2.75 / +$7,080 |
| Fri | 231 / 0.71 / -$10,433 | 39 / 4.12 / +$11,450 |

**event days** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| FOMC day | 30 / 0.57 / -$2,274 | 7 (few) / 2.86 / +$1,298 |
| no FOMC | 969 / 1.11 / +$16,347 | 165 / 2.94 / +$36,835 |
| CPI day | 26 (few) / 1.01 / +$58 | 10 (few) / 1.91 / +$1,128 |
| no CPI | 515 / 1.01 / +$765 | 162 / 3.01 / +$37,004 |
| NFP day | 25 (few) / 0.27 / -$2,918 | 6 (few) / 3.01 / +$1,535 |
| no NFP | 516 / 1.05 / +$3,740 | 166 / 2.93 / +$36,598 |

**session of the entry** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| asia | 0 / - / - | 0 / - / - |
| london | 644 / 1.14 / +$13,126 | 116 / 3.1 / +$29,366 |
| ny | 355 / 1.02 / +$947 | 56 / 2.53 / +$8,767 |

**setup** (trades / PF / $ at $250)

| bucket | 2021-25 | 2026 |
|---|---|---|
| EMA | 460 / 1.04 / +$2,152 | 81 / 3.13 / +$17,188 |
| MD | 285 / 1.2 / +$10,022 | 47 / 3.14 / +$14,399 |
| SR | 254 / 1.05 / +$1,899 | 44 / 2.34 / +$6,546 |

## Sources

- lit_live: research/runs/lit_live.json (git HEAD) (built 2026-11-14 19:01, 631 trades, sha256 7063de7a1ac0)
- edge_health_fresh: research/lab/edge_health.json (built 2026-12-08T02:20:51+00:00, 10 trades, sha256 e49b5c922e40)
- atlas_fresh_fixed: research/runs/atlas_fresh_fixed.json (git HEAD) (built 2026-12-03 23:36, 1171 trades, sha256 c5923da3d05e)

## Next

- Use this DB as the shared input of R02 (efficiency regime): er24_pre / net2h_pre_pts are its features at the session start; the test itself needs them at each signal's bar (next build: a per-signal point-in-time snapshot).
- Add ES (from 2025-04) and order-flow columns (53 days only) to the session rows, flagged by coverage, and re-run this look on 2027 data as an out-of-sample check of the evidence lines.
- Nothing here is a rule. Any filter idea from these tables must be written down with its threshold, committed, then tested on 2026 halves + 2021-25 (strategy-test protocol).
