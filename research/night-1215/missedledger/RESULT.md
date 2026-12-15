# Where the money goes: every backtest signal since Oct 19 vs live (night-1215-missedledger)

Research only: nothing live was touched. New tool: `python -X utf8 tools/missed_ledger.py` (nightly: the 2nd command of the `livegap` step in
`tools/learn_night.py`, after livegap_daily). It writes `research/missedledger/ledger.json` (every row + evidence) and
`tools/web_public/nq/missed_ledger.json` (the small card the dashboard can read: totals, weeks, one row per signal, no evidence text, no ids).
It reuses the livegap / money_audit twins, lane sizes and PC-off windows, plus the stored day-folder audits (livegap `daily.json`,
`missed-audit-2026-12-01`). Covered: Oct 19 to Dec 11 (where the futures bars stop). The cloud's live records stop Dec 9.

## 1. Why ~1.8 trades a week and not ~7
| What | Signals a week |
|---|---|
| Backtest, 2026 Jan-Jun (where the "~7" comes from) | LIT 3.1 + ATLAS 4.2 = **7.3** |
| Backtest, Jul 1 - Oct 18 | LIT 2.6 + ATLAS 3.2 = 5.7 |
| **Backtest on the live weeks themselves** (Oct 19 - Dec 11) | LIT 1.5 + ATLAS 3.3 = **4.8** |
| Live (main lanes, 13 taken in 7.7 weeks) | **1.7** |

So about **2.5 of the "missing" 5 trades a week were never there**: the market simply gave fewer setups in these weeks, LIT above all
(1.5 a week vs 3.1 in the first half). The other ~3 a week are real misses, listed below.

## 2. Every main-lane signal (LIT -> the 50K, ATLAS -> its own 25K): 32 signals, 13 taken, 19 not
$ = what the backtest made on that trade at the lane's live size, costs in (+ = money left on the table, - = a loser the miss dodged).

| Why it was not taken | Signals | Left on table | Losers dodged | Net |
|---|---|---|---|---|
| PC off / bot frozen (Nov 9-15 outage: 7; Dec 8 freeze: 1) | 8 | $0 | -$1,625 | **-$1,625** (luck) |
| Platform bug (Oct 27 refused orders x2, Nov 27 stuck record) | 3 | $1,959 | -$690 | **+$1,269** (all fixed) |
| ATLAS not switched on yet (before Nov 6) | 4 | $300 | -$504 | -$203 |
| Rule by design (one position: LIT Dec 1 / Dec 2 while ATLAS's combo trade was open) | 2 | $0 | -$102 | -$102 (correct) |
| Not armed (Nov 3, bot re-set up by hand) | 1 | $54 | $0 | +$54 |
| Feed gap (Oct 26) | 1 | $1 | $0 | +$1 |
| Late hold (seen too late, not chased) | 0 found | | | |
| Unknown | **0** | | | |

**Real misses (PC off + bugs + not armed + feed gap): net -$301**: they left $2,014 on the table ($1,657 of it is the Oct 27 ATLAS
MACD +8R the broker refused) but dodged $2,315 of losers. Missing signals has **not** cost money so far; it was luck, not a plan.

By week (main lanes): signals / taken / real-miss $
Oct 19: 0/0 | Oct 26: 6/1, +$968 | Nov 2: 4/1, +$54 | Nov 9: 7/0, -$1,307 (PC off) | Nov 16: 4/4 | Nov 23: 1/0, +$302 (stuck record) |
Nov 30: 7/5, $0 (2 by rule) | Dec 7: 3/2, -$318 (PC froze Dec 8).

## 3. The bigger leak is on trades that WERE taken: hands on open trades
| What | Trades | Live minus backtest |
|---|---|---|
| **Dec 4 10:15 S/R LONG**: backtest went to target (+2R, +$289 a lane); closed by hand / stop moved on 5 lanes | 5 | **-$1,335** (backtest $1,446, live $111) |
| Nov 30 MACD + Dec 1 EMA on ATLAS 25K, closed by hand | 2 | +$684 (hand closes beat the backtest) |
| All hand closes / moved stops, every lane | 7 | **-$650** |
| Fills and size, every lane (biggest: Dec 2 MACD combo 3 micros on the 50K / 1 on the 25K #2 where the replay sizes 4 / 2: -$665) | 22 | -$946 |

One hand close (Dec 4) cost more than all the missed signals together.

## 4. Other lanes (combos, 25K #2, Rapids): 41 checks
21 taken, 5 missed PC froze Dec 8 (-$796, dodged), 1 stuck record Nov 27 on the 25K #2 combo (+$302 left), 6 size 0 / one position by
rule, **8 unknown (+$167)**: LIT on the 25K #2 / Rapids (the replay does not size those lanes) and Rapid #3 on Dec 4 / Dec 9 (no live row,
no record why).

## Honest limits
- Late holds (MAX_AGE_S / LIT 90 s) are recorded only in the PC's day folders and posts, which are not in the cloud for December. None
  of the 19 main-lane misses needs one to be explained, but the tool will count them once `data/pc_days` or the feed archive is present
  (`--feed-dir`).
- ATLAS 25K size before Nov 20 is an estimate (2 micros, its usual live size). Combo / Rapid sizes are the replay's rule, not the PC's.
- Dec 10-11 had no signal; Dec 14-15 is past the bars. Hand-close $ for Nov 30 / Dec 1 comes from the earlier audit's notes ("about").
