# CHRONOS coverage audit (cloud data, verified counts)

Built by `python -X utf8 tools/athena_db.py coverage` into `research/athena/coverage.parquet` (one row per trading date x file, 2021-01-01 .. the last NQ bar). A trading date runs 18:00 ET the evening before -> 17:00 ET (America/New_York, DST-aware); the 17:00-18:00 break and the weekend are no session. Expected bars = the timeframe's slots up to the halt (holidays and early closes from engine/cme_calendar, plus 2025-01-09). Every number below is COUNTED from the bars; nothing is estimated.

Status words: complete = every slot, no duplicate, nothing off the grid; partial = some bars short / doubled / off-grid; missing = no bar on a day the file should have; closed = holiday; outside_file = before the file starts or after it ends (not a gap); not_in_file = a sparse file (data/ltf/NQJ_*) that only holds the days imported into it.

**1326 of 1327 NQ trading days are complete in the cloud; only 53 order-flow day files (not ~300) are here. LIT's slump since Oct 17 is not a data artifact: bar times are right and NQ ticks give the same trades.**

## Cards

- **NQ 5m sessions (verified)**: 1326 complete / 1327 (2021-10-18 .. 2026-12-03; 1 partial, 0 missing)
- **NQ 1m sessions (verified)**: 237 complete / 243 (from 2025-12-29; 6 partial, 0 missing)
- **No NQ bars before**: 2021-10-18 (206 weekdays from 2021-01-01 have no NQ bar in any cloud file)
- **Order-flow days in the cloud**: 53 files = 44 weekdays + 9 Sunday stubs (42 full trading sessions; ET calendar days 2026-09-27 .. 2026-11-26)
- **'~300 days' tick archive**: NOT VERIFIED (the PC's LE_TickRec claims ~300 (up to 400) days; the cloud holds 53 files = 42 full sessions; branch of-store does not exist)
- **PC-era sessions (after 10-16)**: 34 of 34 complete (the PC filled them from NinjaTrader history; volume is MNQ after 2026-10-16)
- **Full order-flow sessions**: 42 trading days (both calendar files of the session complete; 2 more only partly)
- **LIT slump since Oct 17 vs data**: REAL (data effect -$4) (LIT -$1,373 on the files; stamps $0; NQ ticks give the same 5m trades and exits)

## Findings

- **evidence**: NQ 5m: 1326 of 1327 expected sessions are complete (every 5-minute slot from 18:00 to 17:00 ET, holidays shortened), counted bar by bar.
- **evidence**: The cloud has NO NQ bars before 2021-10-18: 2021-01 .. 2021-10 is not in any file.
- **evidence**: Order flow: 53 day files on branch of-days (44 weekdays, 9 Sunday-evening stubs), 2026-09-27 .. 2026-11-26. Files are ET calendar days, so one trading session needs two files (its 18:00-24:00 start sits in the previous day's file): 42 sessions are fully covered, 2 only partly (2026-11-25, 2026-11-26).
- **unverified**: '~300 days' is the PC tick recorder's own archive (docs/ASCENSION.md: LE_TickRec ~300 days; docs/DATA_PIPE.md: up to 400). It never reached the cloud: branch of-store does not exist (GitHub API, 2026-12-10). Until the PC pushes it, research has 53 files = 42 full trading sessions. 300 is a claim, not a count.
- **evidence**: Holes that are the market's, not ours: 2025-11-28 has the same 129-bar hole in NQ AND ES (TradingView), an exchange-wide stop that day; 2025-01-09 ends at 09:25 in every file (national day of mourning, cash markets shut). Good Fridays 2022 / 2024 / 2025 have no session; 2023 and 2026 trade to 09:15.
- **evidence**: data/ltf/NQJ_* are regular-hours-only 1m exports (09:30-16:14) of 29 days: partial by design, never a full-session source. NQ_1m minutes with no trade are simply absent (1-6 such minutes on 6 days), not lost data.
- **evidence**: After 2026-10-16 every NQ file is the PC's NinjaTrader MNQ chart: same price level (offset 0 to NQ ticks), MNQ wicks, and volume in MNQ contracts (5.52x NQ per bar, the median 5m bar's volume steps about 9x at the seam). Never compare volume across that date.
- **math**: Prices are additive back-adjusted to NQZ26 across 20 rolls (ranges and moves exact, levels shifted). 3 roll gaps are model estimates with a wide band (carry model, +/- >10 pts): levels before them carry that uncertainty. The Dec 2026 roll (Z26 -> H27, trading date Thu 2026-12-10) is PENDING in the file (next_roll: the gap is not measured yet, carry estimate 261.25 pts, never applied). Once recorded with a measured gap (python data/import_futures.py roll NQ <gap>, after Dec 4-9 are imported) every older price moves by it: rebuild ATHENA then (levels move, ranges and R do not).
- **evidence**: data/pc_days (the PC's per-day NinjaTrader bars + order flow) does not exist in the cloud: it is gitignored and PC-local. Only the 53 order-flow days of branch of-days and data/pc_live/NQ_5m.csv (2 partial days, Dec 1-2) came across.
- **evidence**: Cross-source check, TradingView era (to 2026-10-16, 18 days): the PC's NQ tick bars and data/NQ_5m.csv agree on open, high, low AND close within 1 tick on 98.2% of bars (median day), with no time shift: both files stamp a bar at its OPEN (best stamp lag [0] s).
- **evidence**: Cross-source check, PC era (after 2026-10-16, 35 days): data/NQ_5m.csv now holds MNQ chart prices, which differ from real NQ trades: OHLC within 1 tick on only 6.2% of bars (median day), within 4 ticks on 54.4%; close differs by a median 2 ticks (p90 5). No level shift (offset 0), no time shift (stamp check below). So a '1 tick beyond the sweep' level read on these bars is not the same tick on NQ.
- **evidence**: Bar stamps: NO time shift in any NQ file. Moving the 1m file by -3..+3 minutes and re-bucketing it, the NQ tick bars match best at 0 minutes in both eras (TradingView era 98% of bars within 1 tick at 0, 0.2% at best other shift; PC era 59% within 4 ticks at 0, 0.7% at best other shift). 5m moves correlate best at lag 0 (TV) and 0 (PC). Every file stamps the bar OPEN (LE_BarFeed converts NinjaTrader's close stamp; data/import_futures.ninjatrader and tools/nt_import.py do the same for NinjaTrader text exports). In the PC era the 5m file is the 1m file re-bucketed on 100% of buckets. No importer fix needed for stamps.
- **evidence**: Why PC-era bars miss NQ ticks: it is the MNQ contract, not the PC. MNQ wicks reach further: high +0.30, low -0.32 pts on average, range +0.63 pts, close -0.03 (no bias). TradingView's own MNQ1! vs NQ1! shows the same pattern (range +0.43, close within 1 tick 54% vs 47% here). Tick-sensitive research (1-tick sweeps, 1-tick stops) on bars after 2026-10-16 describes MNQ, which is what the live bot trades on (signal_root MNQ), not the NQ the backtest before it was built on.
- **evidence**: LIT slump vs data, verdict REAL: REAL, not a data artifact: the measured data effect is $-4 of LIT's $-1,373 (stamps $0, NQ-tick 5m model $-305 vs files $-309, every checkable exit the same on NQ). Open: the 1m triggers (MNQ 1m vs NQ 1m), which the live bot trades as they are.
- **evidence**: LIT on the 28 sessions with NQ ticks all day (2026-10-19 .. 2026-11-25): the 5m executor on NQ tick bars vs on the MNQ chart file: 3 vs 4 trades, -$305 vs -$309 (the shared trades the same day, side and exit; the extra one on the file is a break-even). The live 1m executor on the file: 7 trades -$858. Every checkable LIT exit is the same on NQ ticks (stops overrun on NQ by 7 to 248 ticks; no target came within 880 ticks).
- **evidence**: ATLAS (same 3 members, live code, $250 a trade): files +$4,854 (25 trades) vs NQ ticks +$4,611 (26), no slump on either feed. 24 trades are the same setup a tick or two apart; 2 differ: 2026-11-10 SR only on NQ (+$286 on NQ); 2026-11-20 EMA entry 03:45 -> 03:35 on NQ (-$468 on NQ). With vs without the 1m bars: the same trades, prices and $; only MACD's exit minute can differ (1m vs 5m exit stamp).
- **unverified**: Not measurable here: LIT's 1m entry triggers on NQ 1m bars (there are none after 2026-10-16; the History Guardian request / CHRONOS can supply them). The 2026-10-26 feed study (40 noise draws) puts the MNQ feed's cost at -$371 (p10 -$1,875, p90 +$730) over these sessions. The live bot decides on the same MNQ chart (signal_root MNQ), so this is what live LIT gets, not a backtest artifact.

## Sources by date range (what each file holds)

| file | from | to | sessions | source | contract / price basis | bar stamp (measured) | volume | session alignment |
|---|---|---|---|---|---|---|---|---|
| data/NQ_5m.csv | 2021-10-18 | 2026-10-16 | 1293 | TradingView NQ1! export (B-ADJ off; data/NQ_imported_days.json) | NQ front month, additive back-adjusted to NQZ26 (data/NQ_rolls.json) | bar OPEN (measured on 18 tick days: best 1m shift 0 min, best 5m lag 0 bars); same prices as NQ ticks: close within 1 tick 99%, range +0.00 pts vs NQ | NQ contracts | trading date 18:00-17:00 ET; 0 bars in the break |
| data/NQ_5m.csv | 2026-10-19 | 2026-12-03 | 34 | the PC's NinjaTrader chart MNQ 12-26 (LE_BarFeed -> data_pull day packs) | MNQZ26 prices, unadjusted (= the NQZ26 anchor: offset to NQ ticks 0.00 pt) | bar OPEN (measured on 35 tick days: best 1m shift 0 min, best 5m lag 0 bars); MNQ prices, not NQ: close within 1 tick 47%, range +0.63 pts vs NQ | MNQ contracts (5.52x NQ per bar) | trading date 18:00-17:00 ET; 0 bars in the break |
| data/NQ_1m.csv | 2025-12-29 | 2026-10-16 | 209 | TradingView NQ1! 1m export | NQ front month, additive back-adjusted to NQZ26 (data/NQ_rolls.json) | bar OPEN (TradingView); re-bucketed it equals the 5m file on 100% of buckets (100% within 1 tick) | NQ contracts | trading date 18:00-17:00 ET; 0 bars in the break |
| data/NQ_1m.csv | 2026-10-19 | 2026-12-03 | 34 | the PC's NinjaTrader chart MNQ 12-26, 1m | MNQZ26 prices, unadjusted (= the NQZ26 anchor: offset to NQ ticks 0.00 pt) | bar OPEN (LE_BarFeed turns NinjaTrader's close stamp into the open); re-bucketed it equals the 5m file on 100% of buckets | MNQ contracts (5.52x NQ per bar) | trading date 18:00-17:00 ET; 0 bars in the break |
| data/ES_5m.csv | 2025-04-14 | 2026-12-03 | 422 | TradingView ES1! to 2026-10-16, then the PC's NinjaTrader chart (root ES or MES: not recorded in the file) | back-adjusted to ESZ26 (data/ES_rolls.json) | bar OPEN (same import path) | contracts of the chart's root (steps at the seam) | 0 bars in the break |
| data/pc_live/NQ_5m.csv | 2026-12-01 | 2026-12-02 | 2 | the PC's signed hourly chart posts (ntfy), column sym | MNQ 12-26, unadjusted | bar OPEN (same import path) | no volume | 0 bars in the break |
| data/ltf/NQJ_1m.csv | 2026-01-14 | 2026-10-07 | 29 | extra 1m source for LIT (engine/data.LTF_EXTRA), regular hours only | back-adjusted like NQ_1m | bar OPEN (same import path) | contracts | 0 bars in the break |
| research/orderflow/real_days (branch of-days) | 2026-09-27 | 2026-11-26 | 53 | the PC's NQ tick recorder (LE_TickRec, root NQ, quote-rule sides) -> 5m buckets | NQ front month, unadjusted (offset 0 to the file after the Sep roll) | bucket = tick time floored to 5 min = bar OPEN | NQ contracts | ET CALENDAR days (a session spans two files) |
| data/tv_mnq_5m_2026-10-16.csv | 2026-08-24 | 2026-10-16 | - | TradingView MNQ1! 5m (reference only, not read by the bots) | MNQ front month | bar OPEN; vs NQ1!: close within 1 tick 54%, range +0.43 pts | MNQ contracts | - |

## NQ 5m by contract (verified)

| contract | from | to | sessions | complete | partial | missing | with gaps | dup bars | source |
|---|---|---|---|---|---|---|---|---|---|
| NQZ21 | 2021-10-18 | 2021-12-13 | 41 | 41 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQH22 | 2021-12-14 | 2022-03-14 | 64 | 64 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQM22 | 2022-03-15 | 2022-06-13 | 64 | 64 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQU22 | 2022-06-14 | 2022-09-12 | 65 | 65 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQZ22 | 2022-09-13 | 2022-12-12 | 65 | 65 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQH23 | 2022-12-13 | 2023-03-13 | 63 | 63 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQM23 | 2023-03-14 | 2023-06-12 | 65 | 65 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQU23 | 2023-06-13 | 2023-09-11 | 65 | 65 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQZ23 | 2023-09-12 | 2023-12-11 | 65 | 65 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQH24 | 2023-12-12 | 2024-03-11 | 63 | 63 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQM24 | 2024-03-12 | 2024-06-14 | 68 | 68 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQU24 | 2024-06-17 | 2024-09-16 | 66 | 66 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQZ24 | 2024-09-17 | 2024-12-16 | 65 | 65 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQH25 | 2024-12-17 | 2025-03-17 | 63 | 63 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQM25 | 2025-03-18 | 2025-06-13 | 63 | 63 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQU25 | 2025-06-16 | 2025-09-15 | 66 | 66 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQZ25 | 2025-09-16 | 2025-12-15 | 65 | 64 | 1 | 0 | 1 | 0 | tv-NQ1! |
| NQH26 | 2025-12-16 | 2026-03-16 | 63 | 63 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQM26 | 2026-03-17 | 2026-06-12 | 64 | 64 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQU26 | 2026-06-15 | 2026-09-14 | 66 | 66 | 0 | 0 | 0 | 0 | tv-NQ1! |
| NQZ26 | 2026-09-15 | 2026-12-03 | 58 | 58 | 0 | 0 | 0 | 0 | pc-ninjatrader/tv-NQ1! |

## NQ 1m by contract (verified)

| contract | from | to | sessions | complete | partial | missing | with gaps | dup bars | source |
|---|---|---|---|---|---|---|---|---|---|
| NQH26 | 2025-12-29 | 2026-03-16 | 55 | 52 | 3 | 0 | 3 | 0 | tv-NQ1! |
| NQM26 | 2026-03-17 | 2026-06-12 | 64 | 62 | 2 | 0 | 2 | 0 | tv-NQ1! |
| NQU26 | 2026-06-15 | 2026-09-14 | 66 | 65 | 1 | 0 | 1 | 0 | tv-NQ1! |
| NQZ26 | 2026-09-15 | 2026-12-03 | 58 | 58 | 0 | 0 | 0 | 0 | pc-ninjatrader/tv-NQ1! |

## ES 5m by contract (verified)

| contract | from | to | sessions | complete | partial | missing | with gaps | dup bars | source |
|---|---|---|---|---|---|---|---|---|---|
| ESM25 | 2025-04-14 | 2025-06-13 | 44 | 44 | 0 | 0 | 0 | 0 | tv-ES1! |
| ESU25 | 2025-06-16 | 2025-09-15 | 66 | 66 | 0 | 0 | 0 | 0 | tv-ES1! |
| ESZ25 | 2025-09-16 | 2025-12-15 | 65 | 64 | 1 | 0 | 1 | 0 | tv-ES1! |
| ESH26 | 2025-12-16 | 2026-03-16 | 63 | 63 | 0 | 0 | 0 | 0 | tv-ES1! |
| ESM26 | 2026-03-17 | 2026-06-12 | 64 | 64 | 0 | 0 | 0 | 0 | tv-ES1! |
| ESU26 | 2026-06-15 | 2026-09-14 | 66 | 66 | 0 | 0 | 0 | 0 | tv-ES1! |
| ESZ26 | 2026-09-15 | 2026-12-03 | 58 | 54 | 0 | 4 | 0 | 0 | pc-ninjatrader/tv-ES1! |

## Every file (sessions where the file has data)

| file | from | to | sessions | complete | partial | missing | dup rows |
|---|---|---|---|---|---|---|---|
| NQ_1m | 2025-12-29 | 2026-12-03 | 243 | 237 | 6 | 0 | 0 |
| NQ_5m | 2021-10-18 | 2026-12-03 | 1327 | 1326 | 1 | 0 | 0 |
| NQ_15m | 2021-10-18 | 2026-12-03 | 1327 | 1326 | 1 | 0 | 0 |
| NQ_1h | 2021-10-18 | 2026-12-03 | 1327 | 1326 | 1 | 0 | 0 |
| NQ_1d | 2021-10-18 | 2026-12-03 | 1327 | 1327 | 0 | 0 | 0 |
| ES_5m | 2025-04-14 | 2026-12-03 | 426 | 421 | 1 | 4 | 0 |
| ES_1d | 2025-04-14 | 2026-12-03 | 426 | 422 | 0 | 4 | 0 |
| PC_live_NQ_5m | 2026-12-01 | 2026-12-02 | 2 | 0 | 2 | 0 | 0 |
| NQJ_1m | 2026-01-14 | 2026-10-07 | 29 | 0 | 29 | 0 | 0 |
| VIX_1d | 2021-10-15 | 2026-12-03 | 1292 | 1292 | 0 | 0 | 0 |
| VXN_1d | 2021-10-18 | 2026-12-03 | 1288 | 1288 | 0 | 0 | 0 |
| GEX_1d | 2021-01-04 | 2026-12-03 | 1487 | 1487 | 0 | 0 | 0 |
| OF_ticks_day | 2026-09-27 | 2026-11-26 | 53 | 51 | 2 | 0 | 0 |

## Roll seams (data/NQ_rolls.json)

| roll | switch day | gap method | gap pts | +/- pts | check |
|---|---|---|---|---|---|
| NQZ21 -> NQH22 | 2021-12-14 | open_jump | -5.25 | 4.0 | ok |
| NQH22 -> NQM22 | 2022-03-15 | open_jump | -2.5 | 4.0 | ok |
| NQM22 -> NQU22 | 2022-06-14 | open_jump | 36.5 | 4.0 | ok |
| NQU22 -> NQZ22 | 2022-09-13 | open_jump | 82.75 | 4.0 | ok |
| NQZ22 -> NQH23 | 2022-12-13 | open_jump | 119.0 | 4.0 | ok |
| NQH23 -> NQM23 | 2023-03-14 | open_jump | 129.25 | 4.0 | ok |
| NQM23 -> NQU23 | 2023-06-13 | open_jump | 180.5 | 4.0 | ok |
| NQU23 -> NQZ23 | 2023-09-12 | open_jump | 191.0 | 4.0 | ok |
| NQZ23 -> NQH24 | 2023-12-12 | open_jump | 209.75 | 4.0 | ok |
| NQH24 -> NQM24 | 2024-03-12 | open_jump | 253.75 | 4.0 | ok |
| NQM24 -> NQU24 | 2024-06-17 | carry_model | 261.0 | 14.58 | ok |
| NQU24 -> NQZ24 | 2024-09-17 | open_jump | 235.5 | 4.0 | ok |
| NQZ24 -> NQH25 | 2024-12-17 | open_jump | 300.5 | 4.0 | ok |
| NQH25 -> NQM25 | 2025-03-18 | open_jump | 209.75 | 4.0 | ok |
| NQM25 -> NQU25 | 2025-06-16 | carry_model | 220.25 | 34.23 | ok |
| NQU25 -> NQZ25 | 2025-09-16 | open_jump | 237.25 | 4.0 | ok |
| NQZ25 -> NQH26 | 2025-12-16 | open_jump | 244.25 | 4.0 | ok |
| NQH26 -> NQM26 | 2026-03-17 | open_jump | 215.25 | 4.0 | ok |
| NQM26 -> NQU26 | 2026-06-15 | carry_model | 289.25 | 15.17 | ok |
| NQU26 -> NQZ26 | 2026-09-15 | open_jump | 294.75 | 4.0 | ok |

## Order-flow days (branch of-days) vs data/NQ_5m.csv

| ET day | weekday | 5m bars | expected | ticks | status | OHLC within 1 tick | close diff median ticks |
|---|---|---|---|---|---|---|---|
| 2026-09-27 | Sun | 72 | 72 | 51158 | complete | 97% | 0.0 |
| 2026-09-28 | Mon | 276 | 276 | 608466 | complete | 97% | 0.0 |
| 2026-09-29 | Tue | 276 | 276 | 528749 | complete | 99% | 0.0 |
| 2026-09-30 | Wed | 276 | 276 | 548706 | complete | 98% | 0.0 |
| 2026-10-01 | Thu | 276 | 276 | 728623 | complete | 98% | 0.0 |
| 2026-10-02 | Fri | 204 | 204 | 497186 | complete | 99% | 0.0 |
| 2026-10-04 | Sun | 72 | 72 | 39882 | complete | 100% | 0.0 |
| 2026-10-05 | Mon | 276 | 276 | 420567 | complete | 98% | 0.0 |
| 2026-10-06 | Tue | 276 | 276 | 436946 | complete | 98% | 0.0 |
| 2026-10-07 | Wed | 276 | 276 | 467876 | complete | 98% | 0.0 |
| 2026-10-08 | Thu | 276 | 276 | 636076 | complete | 97% | 0.0 |
| 2026-10-09 | Fri | 204 | 204 | 400644 | complete | 99% | 0.0 |
| 2026-10-11 | Sun | 72 | 72 | 46073 | complete | 100% | 0.0 |
| 2026-10-12 | Mon | 276 | 276 | 434499 | complete | 99% | 0.0 |
| 2026-10-13 | Tue | 276 | 276 | 462251 | complete | 98% | 0.0 |
| 2026-10-14 | Wed | 276 | 276 | 719704 | complete | 97% | 0.0 |
| 2026-10-15 | Thu | 276 | 276 | 714544 | complete | 96% | 0.0 |
| 2026-10-16 | Fri | 204 | 204 | 691213 | complete | 97% | 0.0 |
| 2026-10-18 | Sun | 72 | 72 | 60610 | complete | 8% | 2.0 |
| 2026-10-19 | Mon | 276 | 276 | 573122 | complete | 13% | 1.0 |
| 2026-10-20 | Tue | 276 | 276 | 651109 | complete | 13% | 1.0 |
| 2026-10-21 | Wed | 276 | 276 | 605573 | complete | 9% | 1.0 |
| 2026-10-22 | Thu | 276 | 276 | 766179 | complete | 9% | 1.0 |
| 2026-10-23 | Fri | 204 | 204 | 561144 | complete | 17% | 1.0 |
| 2026-10-25 | Sun | 72 | 72 | 70071 | complete | 0% | 2.0 |
| 2026-10-26 | Mon | 276 | 276 | 604596 | complete | 13% | 1.0 |
| 2026-10-27 | Tue | 276 | 276 | 533193 | complete | 10% | 1.0 |
| 2026-10-28 | Wed | 276 | 276 | 594366 | complete | 13% | 1.0 |
| 2026-10-29 | Thu | 276 | 276 | 751926 | complete | 10% | 1.0 |
| 2026-10-30 | Fri | 204 | 204 | 867676 | complete | 14% | 1.0 |
| 2026-11-01 | Sun | 72 | 72 | 55521 | complete | 0% | 2.0 |
| 2026-11-02 | Mon | 276 | 276 | 676122 | complete | 9% | 1.5 |
| 2026-11-03 | Tue | 276 | 276 | 684695 | complete | 9% | 2.0 |
| 2026-11-04 | Wed | 276 | 276 | 844462 | complete | 10% | 2.0 |
| 2026-11-05 | Thu | 276 | 276 | 1179618 | complete | 4% | 2.0 |
| 2026-11-06 | Fri | 204 | 204 | 689431 | complete | 4% | 2.0 |
| 2026-11-08 | Sun | 72 | 72 | 84396 | complete | 3% | 3.0 |
| 2026-11-09 | Mon | 276 | 276 | 689612 | complete | 8% | 2.0 |
| 2026-11-10 | Tue | 276 | 276 | 637516 | complete | 6% | 2.0 |
| 2026-11-11 | Wed | 276 | 276 | 595239 | complete | 12% | 2.0 |
| 2026-11-12 | Thu | 276 | 276 | 638628 | complete | 5% | 2.0 |
| 2026-11-13 | Fri | 204 | 204 | 678240 | complete | 6% | 2.0 |
| 2026-11-15 | Sun | 72 | 72 | 86355 | complete | 0% | 2.0 |
| 2026-11-16 | Mon | 276 | 276 | 807875 | complete | 5% | 2.0 |
| 2026-11-17 | Tue | 276 | 276 | 914053 | complete | 2% | 2.0 |
| 2026-11-18 | Wed | 276 | 276 | 841573 | complete | 5% | 2.0 |
| 2026-11-19 | Thu | 276 | 276 | 919195 | complete | 1% | 2.5 |
| 2026-11-20 | Fri | 204 | 204 | 1208225 | complete | 4% | 2.0 |
| 2026-11-22 | Sun | 72 | 72 | 96574 | complete | 0% | 2.5 |
| 2026-11-23 | Mon | 276 | 276 | 960254 | complete | 5% | 2.0 |
| 2026-11-24 | Tue | 276 | 276 | 847739 | complete | 3% | 2.0 |
| 2026-11-25 | Wed | 204 | 276 | 979287 | partial | 5% | 2.0 |
| 2026-11-26 | Thu | 160 | 228 | 72419 | partial | 1% | 3.0 |

## Stamp check: NQ files vs NQ tick bars (1m shift scan = share within 4 ticks; 5m lag scan = correlation of moves; bias = file minus NQ, pts)

| era | sample | 1m shift scan | 5m lag scan | bias high / low / close / range | close within 1 tick | volume ratio |
|---|---|---|---|---|---|---|
| TradingView era (to 2026-10-16) | 18 days / 4140 bars | -3m:0% -2m:0% -1m:1% +0m:99% +1m:2% +2m:1% +3m:0% | -2:0.015 -1:-0.041 +0:1.000 +1:-0.042 +2:0.015 | +0.00 / +0.00 / +0.00 / +0.00 | 99% | 1.0 |
| PC era (after 2026-10-16) | 35 days / 7888 bars | -3m:0% -2m:0% -1m:0% +0m:59% +1m:1% +2m:0% +3m:0% | -2:-0.023 -1:0.035 +0:0.997 +1:0.040 +2:-0.030 | +0.30 / -0.32 / -0.03 / +0.63 | 47% | 5.52 |
| TradingView MNQ1! vs NQ1! (2026-08-24 .. 2026-10-16) | 10875 bars | - | - | +0.21 / -0.23 / -0.02 / +0.43 | 54% | - |

## Slump check: LIT $ by cause, 2026-10-17 .. 2026-12-03 (verdict REAL)

| cause | $ | how |
|---|---|---|
| bar time stamps (open vs close, one-bar or one-minute shift) | +$0 | measured: tools/athena_db.py stamp scan, best shift 0 in both eras |
| price source on levels / sweeps / the 5m model (MNQ chart vs NQ ticks) | -$4 | measured: LIT 5m executor on the files vs on NQ tick bars, 28 fully NQ-covered sessions 2026-10-19 .. 2026-11-25 |
| fills and exits (entry traded, stop / target reached) on NQ ticks | +$0 | measured: 7 of 7 checkable LIT trades end the same on NQ ticks |
| 1m entry triggers on the MNQ 1m chart instead of NQ 1m | not measurable | NOT measurable (no NQ 1m bars after 2026-10-16). Exposed: the 1m-only trades in the NQ window $-593 (4) and the 3 trades after 2026-11-25 $-515. The 2026-10-26 noise study puts the MNQ feed at $-371 (p10 $-1,875, p90 $+730) over these 34 sessions; the live bot decides on the same MNQ chart (signal_root MNQ), so this part is real money either way. |

## Slump check: LIT trade by trade (files = PC MNQ chart; NQ = order-flow tick bars)

| day | live (1m), files | 5m executor, files | 5m executor, NQ ticks | live on NQ 5m (1m falls back to 5m) | NQ ticks all session | outcome on NQ ticks |
|---|---|---|---|---|---|---|
| 2026-10-26 | 08:37 short BE +0.00R +$1 | 08:45 short BE +0.00R +$1 | - | - | yes | same: entry traded yes, past stop -71 ticks (file -78), target 1021 ticks away |
| 2026-10-27 | 06:12 short STOP -1.01R -$137 | 06:20 short STOP -1.01R -$141 | 06:20 short STOP -1.01R -$139 | 06:20 short STOP -1.01R -$139 | yes | same: entry traded yes, past stop +225 ticks (file +223), target 1015 ticks away |
| 2026-10-28 | 03:43 short STOP -1.02R -$348 | - | - | - | yes | same: entry traded yes, past stop +7 ticks (file +6), target 955 ticks away |
| 2026-10-29 | - | 07:45 short BE +0.00R +$1 | 07:45 short BE +0.00R +$1 | 07:45 short BE +0.00R +$1 | yes | - |
| 2026-11-03 | 15:39 long EOD +0.20R +$28 | - | - | - | yes | same: entry traded yes, past stop -185 ticks (file -182), target 886 ticks away |
| 2026-11-10 | 03:33 long STOP -1.02R -$231 | - | - | - | yes | same: entry traded yes, past stop +180 ticks (file +159), target 1526 ticks away |
| 2026-11-11 | 03:56 short CUT_T15 -0.32R -$42 | - | - | - | yes | same: entry traded yes, past stop -31 ticks (file -31), target 2015 ticks away |
| 2026-11-16 | 06:16 long STOP -1.01R -$129 | 06:20 long STOP -1.01R -$169 | 06:20 long STOP -1.01R -$166 | 06:20 long STOP -1.01R -$166 | yes | same: entry traded yes, past stop +248 ticks (file +248), target 1404 ticks away |
| 2026-12-01 | 09:04 long STOP -1.02R -$304 | - | - | 09:04 long STOP -1.02R -$304 | no | no NQ ticks |
| 2026-12-02 | 05:34 long BE +0.01R +$1 | 09:10 short BE +0.00R +$1 | 09:10 short BE +0.00R +$1 | 05:34 long BE +0.01R +$1 | no | no NQ ticks |
| 2026-12-03 | 04:29 long STOP -1.02R -$212 | - | - | 04:29 long STOP -1.02R -$212 | no | no NQ ticks |
| TOTAL | 10 trades -$1,373 | 5 -$308 | 4 -$304 | 6 -$820 |  |  |

## Slump check: ATLAS at $250 a trade, 2026-10-19 .. 2026-12-03 (files vs NQ ticks)

| member | trades (files) | $ (files) | trades (NQ) | $ (NQ) | NQ minus files |
|---|---|---|---|---|---|
| EMA | 11 | +$2,659 | 11 | +$2,185 | -$474 |
| MD | 8 | +$2,099 | 8 | +$2,052 | -$47 |
| SR | 6 | +$96 | 7 | +$375 | +$279 |
| ATLAS | 25 | +$4,854 | 26 | +$4,611 | -$243 |

## Next

- NQ 1m bars after 2026-10-16 (History Guardian / CHRONOS export of an NQ chart): then re-run tools/athena_slump.py with them; LIT's 1m triggers on NQ are the only open part of the slump check.
- Import Dec 4-9 (old contract), then record the Dec roll with a MEASURED gap (python data/import_futures.py roll NQ <gap> / --measure FILE; ES the same) before any March day.
- Get the PC's tick year into the cloud (engine/ofgitpush sign-in on the PC) and re-run this audit: it will count the days, not trust the 300.
- History Guardian: re-request the short PC-era sessions from NinjaTrader (BarsRequest) and re-count.
- Add the bar open AND close stamps + a completion flag to the PC export (CHRONOS bar schema).
