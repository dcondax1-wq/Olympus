# filters-trend: none of the 24 EMA / MACD / ADX filters passes. No change to LIT or ATLAS.
- LIT: every one of the 12 trend filters cuts Jan-Jun 2026 profit, by $9.3k (F10) up to $30.9k (F08), from $33,258 to $2.4k-$23.9k. Today's LIT is best as it is.
- ATLAS: 11 of 12 filters lose money in 2026. The one strong signal is F09, "skip when 5m ADX < 20 (choppy market)". It fails the pre-registered pick: Jan-Jun 2026 drops $46,963 -> $27,632.
- F09 does help everywhere else: Jul-Dec 3 2026 goes $20,414 -> $24,557 (PF 1.98 -> 3.30, 10-day fail 26.8% -> 6.2%), and 2021-25 goes -$77,290 -> -$287. Choppy ATLAS trades lost in every year from 2021 to 2025. Holm p 0.0024.
- Same pattern as the 12-08 / 12-10 regime rejections: the filter works in 2021-25 and late 2026 but cuts the Jan-Jun 2026 winners. Verdict: REJECT. F09 stays a paper watch item, not a live rule.
- Size: LIT at its live size; ATLAS at $500 a trade in micros. Costs in, under both the backtest cost and the measured +4.9-tick entry cost. 25K eval at half size gives the same pass % as the 50K at full size.

## Base (today's bots, data to 2026-12-03)
| book | span | trades/wk | win % | PF | net $ | $/month | max DD $ | 50K 10-day pass / fail | median days to pass |
|---|---|---|---|---|---|---|---|---|---|
| LIT | Jan-Jun 26 | 3.12 | 22.5 | 4.74 | 33,258 | 5,456 | -2,247 | 30.5 / 1.6 | 12 |
| LIT | Jul-Oct 26 | 2.44 | 32.6 | 2.57 | 9,196 | 2,195 | -1,466 | 20.5 / 0.0 | 21 |
| LIT | Oct17-Dec3 | 1.47 | 10.0 | 0.02 | -1,400 | -865 | -1,400 | 0 / 0 | - |
| LIT | 2021-25 (5m) | 2.38 | 16.6 | 0.96 | -4,338 | -85 | -22,222 | 5.8 / 13.9 | 20 |
| ATLAS (backtest cost) | Jan-Jun 26 | 4.61 | 35.6 | 2.58 | 46,963 | 7,705 | -3,064 | 53.1 / 17.2 | 6 |
| ATLAS (backtest cost) | Jul-Dec3 26 | 3.66 | 32.9 | 1.98 | 20,414 | 3,828 | -5,367 | 49.1 / 26.8 | 6 |
| ATLAS (backtest cost) | 2021-25 | 5.67 | 19.1 | 0.83 | -77,290 | -1,514 | -94,660 | 17.4 / 70.8 | 3 |
| ATLAS (measured cost) | Jan-Jun / Jul-Dec / 2021-25 | | | 3.02 / 2.26 / 1.01 | 51,844 / 23,335 / 5,294 | | | | |

## The nearest miss: ATLAS F09, skip when 5m ADX14 < 20
| cost | span | trades/wk | win % | PF | net $ (base) | $/month | max DD $ | 50K/25K 10-day pass / fail | 30-day pass / fail | median days |
|---|---|---|---|---|---|---|---|---|---|---|
| backtest | Jan-Jun 26 | 2.77 | 36.6 | 2.55 | 27,632 (46,963) | 4,533 | -2,723 | 35.2 / 14.1 | 61.7 / 31.2 | 9 |
| backtest | Jul-Dec3 26 | 2.32 | 38.5 | 3.30 | 24,557 (20,414) | 4,604 | -3,034 | 44.6 / 6.2 | 67.9 / 28.6 | 8.5 |
| backtest | 2021-25 | 3.67 | 22.5 | 1.00 | -287 (-77,290) | -6 | -50,186 | 20.5 / 44.9 | 31.9 / 67.3 | 8 |
| measured | Jan-Jun / Jul-Dec / 2021-25 | | | 2.98 / 3.81 / 1.21 | 30,508 / 26,300 / 52,016 | 5,005 / 4,931 / 1,019 | | | | |
The skipped choppy trades by member, Jan-Jun / Jul-Dec / 2021-25: EMA +$7,034 / -$774 / -$39,907; MACD +$9,128 / -$2,261 / -$27,000;
S/R +$3,169 / -$1,108 / -$10,464. By year 2021-25: -$5.5k, -$30.5k, -$4.7k, -$29.0k, -$7.7k.
Threshold check, done AFTER the run (information only, not a test): Jul-Dec 2026 money from trades below ADX 15 / 18 / 20 / 22 / 25 =
-$1.3k / -$4.2k / -$4.1k / -$0.1k / +$4.3k. So the Jul-Dec gain holds only for cut-offs of 18-22, and it is a knife edge.
Gates: pick Jan-Jun FAIL, Jul-Dec PASS, 2021-25 PASS, measured cost Jan-Jun FAIL, 50K Jan-Jun pass FAIL (53 -> 35%).

## All 24 (LIT = live Mode A, a later setup may trade; ATLAS = trade removed; backtest cost)
| rule | LIT Jan-Jun / Jul-Oct / Oct17-Dec3 / 2021-25 net $ | ATLAS Jan-Jun / Jul-Dec / 2021-25 net $ | Holm p LIT / ATLAS |
|---|---|---|---|
| base | 33,258 / 9,196 / -1,400 / -4,338 | 46,963 / 20,414 / -77,290 | |
| F01 1h EMA50 side against | 21,233 / 464 / -778 / -2,740 | 22,734 / 14,849 / -62,050 | 1 / 1 |
| F02 1h EMA200 side against | 17,730 / 942 / -684 / -1,354 | 10,901 / 15,698 / -53,327 | 1 / 1 |
| F03 5m EMA21 slope against | 6,871 / -219 / -132 / -4,077 | 19,735 / 2,836 / -25,086 | 1 / 1 |
| F04 1h EMA stack against | 21,152 / 3,106 / -779 / -4,832 | 25,982 / 20,834 / -66,048 | 1 / 1 |
| F05 5m EMA stack against | 5,822 / -184 / -675 / -11,352 | 14,551 / 3,344 / -65,920 | 1 / 1 |
| F06 5m MACD hist against | 14,769 / 6,871 / -831 / -6,213 | 25,599 / 4,008 / -37,317 | 1 / 1 |
| F07 15m MACD hist against | 9,201 / -628 / -177 / -38 | 13,103 / -1,000 / -42,606 | 1 / 1 |
| F08 1h MACD hist against | 2,356 / 2,928 / 1,347 / 1,200 | 14,276 / 8,197 / -32,705 | 1 / 1 |
| F09 5m ADX < 20 | 13,337 / 5,576 / 710 / -3,543 | 27,632 / **24,557** / **-287** | 1 / **0.0024** |
| F10 ADX >= 25 + DI against | 23,920 / **10,484** / -693 / -1,543 | 30,404 / 4,705 / -70,491 | 1 / 1 |
| F11 15m + 1h EMA21 against | 12,838 / 3,582 / -561 / -1,679 | 25,528 / 14,551 / -95,791 | 1 / 1 |
| F12 vote 4 of 5 against | 8,251 / 2,873 / -789 / -6,582 | 28,434 / 10,488 / -64,673 | 1 / 1 |

What this says: LIT's 2026 money comes from counter-trend sweeps. A LIT trade against the 1h trend, the 1h MACD or the 5m
slope made money in Jan-Jun (for example, the 58 trades F08 removes made +$32,683). Trend filters cut LIT's best trades. Do
not test this again without new data.

Files: DESIGN.md (pre-registered, commit 949fc409), run_filters.py, results.json, ledger_features.csv (2,068 backtest trades
with the shared feature columns and the 12 rule flags, for the autopsy and ml-meta lanes to join on strat + entry_t).
Run: `python -X utf8 research/wave1211/filters-trend/run_filters.py` (~1 min with caches).
