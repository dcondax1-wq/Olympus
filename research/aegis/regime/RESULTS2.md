# AEGIS lane `regime`, round 2: news-day rules, ATLAS 09:30-09:35 skip, R01 on 5m-only LIT (2026-12-10 night)

PAPER RESEARCH ONLY. Nothing live changed. Pre-registered in `PREREG2.md` (commit a1591b802) before any number was run.
Runner `run_round2.py` (45 s); raw numbers `results2.json`. Replays are identity-checked: ATLAS EMA + MD + S/R 0 mismatches,
LIT 0 mismatches, 5m-only LIT 0 mismatches. Data end 2026-12-03, so **the Dec 9 FOMC trades are not in this data**.

## Verdicts (14 tested units, Holm over all 14)

| Unit | A: no entries on CPI / NFP / FOMC days | B: no entries release -30 / +30 min | C: no entries 09:30-09:35 |
|---|---|---|---|
| LIT | REJECT (Jan-Jun -$6,788, 1.9 trades/wk Jul-Dec) | REJECT (fires 5 times in 5 years, none in Jul-Dec) | n/a |
| ATLAS EMA | REJECT (Jul-Dec -$1,296; 2021-25 +$18,442) | REJECT (never fires in 2026) | REJECT (never fires) |
| ATLAS MACD | REJECT (Jan-Jun -$1,918) | REJECT (never fires) | REJECT (never fires in 2026) |
| ATLAS S/R | REJECT (Jan-Jun -$2,799) | REJECT (never fires) | REJECT (cut one +$851 winner) |
| ATLAS combined | REJECT (Jan-Jun -$4,715, Jul-Dec -$441) | REJECT (never fires in 2026) | REJECT (Jan-Jun -$851) |

No CANDIDATE, nothing for the owner to approve. The same answer as the 12-02 news-day study (V1-V6): in 2026 the
news-day trades made money for every bot, so skipping them costs money. They lost in 2021-25.

## 1. News-day rules

Calendar: `data/econ_calendar.json` only holds the live look-ahead (2026-12-02 .. 12-15). History = `data/news/events.csv`
(its source): FOMC 8 a year 2021-2026; CPI and NFP **only from Sep 2023** (2023: 3 + 3, 2024: 12 + 12, 2025: 11 + 11,
2026: 11 + 12). So 2021, 2022 and most of 2023 count FOMC days only: the 2021-25 check under-counts news days
(2021-22 CPI / NFP dates are missing; nothing was invented). 154 event dates in all.

### LIT (live size; 50K = two-week eval path in 2026, LIT-size path in 2021-25)
| Period | Version | Trades/wk | PF | Net $ | $/month | Max DD $ | 50K pass / fail in 2 wks | Median sessions to pass |
|---|---|---|---|---|---|---|---|---|
| Jan-Jun | live | 3.12 | 4.74 | +33,258 | +5,456 | -2,247 | 42.9 / 0.0 | 11 |
| Jan-Jun | A news day | 2.70 | 4.49 | +26,470 | +4,343 | -2,731 | 41.2 / 0.0 | 9 |
| Jan-Jun | B +-30 min | 3.09 | 5.02 | +33,751 | +5,537 | -2,247 | 42.9 / 0.0 | 11.5 |
| Jul-Dec 3 | live | 2.23 | 2.22 | +8,290 | +1,554 | -1,466 | 32.0 / 0.0 | 12 |
| Jul-Dec 3 | A | 1.88 | 2.63 | +8,862 | +1,662 | -1,442 | 34.0 / 0.0 | 11.5 |
| Jul-Dec 3 | B | 2.23 | 2.22 | +8,290 | +1,554 | -1,466 | 32.0 / 0.0 | 12 |
| 2021-25 | live | 2.38 | 0.96 | -4,338 | -85 | -22,222 | 5.8 / 13.9 | 20 |
| 2021-25 | A | 2.19 | 0.97 | -2,503 | -49 | -23,351 | 6.2 / 10.9 | 20 |
| 2021-25 | B | 2.36 | 0.96 | -3,662 | -72 | -22,198 | 5.8 / 13.0 | 19 |

The two modes give the same numbers (A: the whole day goes; B: no later setup filled that day).
Removed LIT trades by year, rule A: 2022 6 (-$365), 2023 8 (-$432), 2024 12 (+$1,472), 2025 16 (-$2,701), 2026 19 (+$6,216:
Jan-Jun 11 trades +$6,788 incl. 2 target winners; Jul-Dec 8 trades -$572). Rule B: 2023 1 (-$24), 2025 3 (-$651), 2026 1
(-$493, in Jan-Jun): 5 trades in 5 years, all losers, -$1,169. It is harmless but almost never fires, and it never fires in Jul-Dec. p 0.064, Holm 0.58.

### ATLAS ($500 a trade, costs in; 50K = a fresh Builder 50K eval every session on that $ path)
| Member | Rule | Jan-Jun net $ (PF) | Jul-Dec 3 net $ (PF) | 2021-25 net $ (PF) | Trades/wk Jan-Jun / Jul-Dec | 50K pass / fail in 2 wks Jan-Jun, Jul-Dec |
|---|---|---|---|---|---|---|
| EMA | live | +15,276 (1.98) | +11,994 (2.47) | -56,439 (0.73) | 2.34 / 1.65 | 35.2/11.7, 22.3/2.7 |
| EMA | A | +15,278 (2.16) | +10,698 (2.69) | **-37,997** (0.79) | 2.03 / 1.34 | 39.1/7.8, 17.9/0.0 |
| EMA | B | same | same | -54,228 (0.74) | same | same |
| MACD | live | +20,375 (3.21) | +6,148 (1.85) | -9,320 (0.94) | 1.13 / 1.03 | 40.6/3.1, 12.5/0.0 |
| MACD | A | +18,457 (3.43) | same | -7,371 (0.95) | 0.98 / 1.03 | 32.8/0.0, 12.5/0.0 |
| S/R | live | +11,312 (3.32) | +2,272 (1.41) | -11,531 (0.90) | 1.13 / 0.98 | 3.9/0.0, 0.0/0.0 |
| S/R | A | +8,513 (2.97) | +3,127 (1.68) | -11,997 (0.89) | 0.94 / 0.85 | 0.8/0.0, 0.0/0.0 |
| ATLAS | live | +46,963 (2.58) | +20,414 (1.98) | -77,290 (0.83), DD -94,660 | 4.61 / 3.66 | 53.1/17.2, 49.1/19.6 |
| ATLAS | A | +42,249 (2.69) | +19,973 (2.10) | -57,365 (0.86), DD -79,729 | 3.95 / 3.21 | 52.3/13.3, 46.4/8.9 |
| ATLAS | B | same | same | -75,079 (0.84) | same | same |

B never fires for MACD or S/R (no entries 08:00-09:00 or 13:30-14:30) and fires only 6 times for EMA (all 2021-25, all
losers, -$2,211). ATLAS 25K scorer (live sizing), 2-week pass Jan-Jun / Jul-Dec: live 57.1% / 42.7%, A 49.6% / 32.0%
($1,652 -> $993 a month Jan-Jun), B and C unchanged.

Removed ATLAS trades by year, rule A (combined): 2021 3 (-$1,540), 2022 6 (-$1,245), 2023 20 (-$7,640), 2024 35 (-$3,838),
2025 35 (-$5,661), 2026 27 (**+$5,156**). By member in 2026: EMA 15 trades +$1,294 (3 targets, 12 small losses), MACD 4
+$1,918, S/R 8 +$1,944.
Strongest lead, not a pass: **EMA on news days** lost $18,442 in 2021-25 (58 trades, only 2 winners; raw p 0.003, Holm
0.046), but in 2026 the same days made +$1,294 (Jan-Jun +$2, Jul-Dec -$1,296 relative to live) and the Jul-Dec 50K 2-week pass
falls 22.3% -> 17.9%. It fails gate 1 and gate 5, so it is a REJECT. It is still worth watching: 2021-23 counts FOMC days only.

## 2. ATLAS 09:30-09:35 entry skip (rule C)
| Member | Jan-Jun | Jul-Dec 3 | 2021-25 |
|---|---|---|---|
| EMA | 0 trades cut (window ends 09:30) | 0 | 0 |
| MACD | 0 cut | 0 | 4 cut, all stops, -$2,551 |
| S/R | 1 cut: 2026-03-05 09:30 target **+$851** | 0 | 1 cut, -$780 |
| ATLAS | -$851 | $0 | +$3,330 |

In this backtest MACD **never** entered between 09:30 and 09:35 in 2026 (its 4 entries before 10:00 in 2026 were at 09:40-09:55).
In 2021-25 it happened 4 times in 338 MACD trades (2022-11-08, 2024-09-02, 2024-10-09, 2025-09-12, all at 09:30:00, all stopped). The rule
cannot be measured in 2026, so it fails the pre-registered bar (REJECT). The useful fact is for the Dec 9 autopsy: a live MACD
entry at 09:30 is something the backtest almost never does. A 09:30 fill means the signal came from the 09:25-09:30 candle
(the last pre-open bar). Check whether live used that candle the way the backtest does (autopsy lane).

## 3. Does ATLAS hold up in 2021-25? (per year, $500 a trade, costs in)
| Member | 2021 (Nov-Dec) | 2022 | 2023 | 2024 | 2025 | 2026 H1 | 2026 H2 (to Dec 3) |
|---|---|---|---|---|---|---|---|
| EMA PF (net $) | 1.21 (+1,429) | 0.51 (-23,231) | 1.04 (+1,901) | 0.47 (-28,443) | 0.82 (-8,542) | 1.98 (+15,276) | 2.47 (+11,994) |
| MACD PF (net $) | 1.42 (+2,707) | 1.17 (+5,246) | 0.57 (-17,089) | 0.92 (-3,461) | 1.10 (+2,882) | 3.21 (+20,375) | 1.85 (+6,148) |
| S/R PF (net $) | 1.12 (+556) | 0.86 (-3,917) | 0.84 (-4,708) | 0.85 (-4,162) | 1.04 (+880) | 3.32 (+11,312) | 1.41 (+2,272) |
| ATLAS PF (net $) | 1.26 (+4,691) | 0.79 (-21,902) | 0.84 (-19,896) | 0.71 (-36,065) | 0.95 (-4,780) | 2.58 (+46,963) | 1.98 (+20,414) |
| ATLAS trades | 57 | 281 | 311 | 305 | 273 | 118 | 82 |

Yes, the historical record is much weaker. Every member lost money over 2021-25: EMA -$56,439, MACD -$9,320, S/R -$11,531,
ATLAS -$77,290 (-$1,514 a month, max DD -$94,660, 50K 2-week fail 70%). No year 2022-2025 has ATLAS PF above 1. 2026 is
also where the members were chosen, so this data cannot separate overfitting from a regime change. Only forward trading can.

## 4. R01 on 5m-only LIT (descriptive)
| Period | LIT 1m entries (live) | LIT 5m-only entries | 5m-only + R01 (next setup may trade) |
|---|---|---|---|
| Jan-Jun 2026 | 80 tr, PF 4.74, +$33,258 | 54 tr, PF 1.83, +$6,398 | 40 tr, PF 1.83, +$5,671 (-$727) |
| Jul-Dec 3 2026 | 50 tr, PF 2.22, +$8,290 | 28 tr, PF 1.26, +$1,102 | 23 tr, PF 1.31, +$1,232 (+$130) |
| 2021-25 | 511 tr, PF 0.96, -$4,338 | 510 tr, PF 0.96, -$3,819 | 416 tr, PF 1.02, +$1,462 |

(2021-25 differs by 1 trade between the two columns: NQ_1m starts 2025-12-29, so the live run uses 1m entries for that one week.)
Two readings:
- **R01:** it lowers 5m-only net in Jan-Jun. By the pre-stated rule, its 2021-25 gain fits a regime effect (the 2021-25
  market), not entry resolution. Small samples (54 / 28 trades).
- **LIT itself:** the 1m CISD entry is where most of the 2026 money comes from. With 5m-only entries, 2026 makes
  +$6,398 / +$1,102 instead of +$33,258 / +$8,290 (PF 1.83 / 1.26 vs 4.74 / 2.22), and 5m-only 2026 looks much more like 2021-25.
  Part of the "2026 vs 2021-25" gap is therefore data resolution, not regime. The litbase lane owns the full comparison. This
  also fits round 1's entry-delay fact (a 2-bar delay cut Jul-Dec profit by 71%): execution reliability on the 1m entry is
  worth more than any filter tested tonight.

## Fact / math / hypothesis / unverified
- Evidence: all tables (identity-checked replays, futures data only, costs in).
- Math: removing trades whose 2026 total is positive can only lower 2026 net $. Every news-day variant does that in at least one half.
- Hypothesis: EMA's 2021-25 news-day losses are real (58 trades, 2 winners), but 2026 does not show them. The 2021-23 calendar gap
  (FOMC only) means the 2021-25 news-day set is incomplete.
- Unverified: why live MACD entered at 09:30 on Dec 9 when the backtest MACD never did in 2026 (autopsy lane). Also whether
  ATLAS/MACD management on synthetic bars where 1m data is missing (2021-25) matches 2026's 1m path.

## Reproduce
`python -X utf8 research/aegis/regime/run_round2.py` (needs `research/runs/baseline.json`; `--no25k` skips the 25K scorer).
