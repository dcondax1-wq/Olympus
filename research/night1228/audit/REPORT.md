# Audit lane: why so few LIT trades, and is the backtest wrong?

Paper research, 2026-12-28 night. Money = **1 MNQ**, $1.90 a round trip, entry 4 ticks worse, stop / cut / breakeven exits 2 ticks worse, unless a line says otherwise.
2021-25 has 5-minute bars only; 2026 uses 1-minute bars, as the live bot does. Rules were written first (`PREREG.md`). Rerun everything: `bash research/night1228/audit/run_all.sh` (under a minute).

## The answer
| Question | Answer |
|---|---|
| Best thing found | **Nothing new to trade.** Best number here is LIT as it already runs: 2.45 trades a week, +$85 a month over 2021-26, PF 1.21. That is -$4 a month in 2021-25, +$639 in Jan-Jun 2026, +$290 in Jul-Dec |
| Is the backtest wrong? | **The code is sound**, and live matches it: same 4 trades, -0.77R live, -0.79R backtest. One known price-scale flaw makes 2021-25 look $830 better than it was (bug 1). The other LIT bugs are worth tens of dollars |
| What is weak then? | **The proof.** 2021-25 was tested on 5-minute bars, and that is a different entry from the live one. On the same 2026 days: +$5,635 on 1-minute bars, +$377 on 5-minute bars |
| Why ~1.5 trades a week? | The wait for the entry, then the 80-point stop limit in a wild market. Not a bug |
| Would fewer filters fix it? | **No.** With the filters off it trades 5 to 23 times a week, and every such version loses money in 2021-25 |
| What did the missed trades cost? | **They saved money.** 11 LIT trades not taken since Oct 19 would have lost $719 per micro; one was a winner (+$25) |

**What it would take:** the older 1-minute history (Oct 2021 to Jan 2026, asked for by `tools\bat\EXPORT_ALL.bat`, already on the owner's list). It would test the real entry on about four more years. Until then LIT rests on 135 trades from 2026,
and without its 10 best trades each half of 2026 loses (-$1,628 and -$2,396).

## 1. Where the trades go (setups a week)
| After this step | 2021-25 | Jan-Jun 26 | Jul-Oct 16 | Oct 17-Dec 23 |
|---|---|---|---|---|
| Sweep + shift found | 33.9 | 32.5 | 31.5 | 32.9 |
| 02:00-15:30 ET | 31.0 | 29.9 | 28.8 | 30.3 |
| Sweep deep enough | 28.6 | 27.4 | 26.2 | 27.0 |
| Strong push back | 20.1 | 19.2 | 16.7 | 18.1 |
| Inducement taken first | 13.4 | 12.9 | 10.9 | 12.0 |
| Monday rule | 12.7 | 12.0 | 10.2 | 10.8 |
| Stop at least 8 points | 12.3 | 12.0 | 10.2 | 10.8 |
| **Stop 80 points or less** | 11.1 | 8.8 | 7.2 | **5.9** |
| Target at least 1.5R | 10.9 | 8.7 | 6.9 | 5.4 |
| **Entry filled** | 2.9 | 4.1 | 3.4 | **1.7** |
| One trade a day = LIT | 2.4 | 3.1 | 2.6 | 1.6 |

Setups that passed every filter, tried one by one:
| What happened | 2021-25 (2,369) | Jan-Jun 26 (222) | Jul-Dec 26 (160) |
|---|---|---|---|
| Filled | 29% | 55% | 49% |
| Price never came back to the level in 30 minutes | 23% | 23% | 26% |
| Touched, but no small shift in 22 minutes | 25% | 4% | 8% |
| Sweep extreme broken first | 18% | 14% | 11% |

The rest had the shift too far from the stop, or reached the target without us. The 25% against 4-8% is the 5-minute problem in bug 4.

## 2. What each filter is worth
Live LIT minus LIT with that one filter off, so plus = the filter earns money. Range = 95%, from redrawn months (added after the first results).

| Filter | 2021-25 | Jan-Jun 26 | Jul-Dec 26 | All years, range |
|---|---|---|---|---|
| Hours 02:00-15:30 | +1,327 | +190 | -116 | +1,402 (-771 to +3,462) |
| Sweep depth | +1,092 | +261 | +501 | +1,855 (+93 to +3,751) |
| Strong push back | +3,879 | +225 | -861 | +3,245 (-1,728 to +8,051) |
| Inducement | +2,444 | +96 | +867 | +3,408 (-1,910 to +8,207) |
| Monday rule | -1,024 | +1,212 | +556 | +745 (-1,959 to +3,716) |
| Stop at least 8 | +220 | 0 | 0 | +220 (-329 to +850) |
| **Stop 80 or less** | **-4,131** | +409 | **+3,402** | -319 (-8,567 to +8,425) |
| Target at least 1.5R | -1,220 | -243 | -41 | -1,503 (-3,075 to -128) |
| Small shift entry | +1,600 | +1,140 | +885 | +3,625 (-2,887 to +10,289) |
| 15-minute cut | +21 | +501 | +383 | +906 (+380 to +1,545) |
| Breakeven at 1R | -911 | -447 | +893 | -465 (-5,847 to +4,482) |
| Bank at 8R | -1,132 | -87 | +397 | -821 (-4,066 to +2,601) |
| One trade a day | +640 | +42 | -2 | +681 (-2,110 to +3,407) |

- After correcting for 13 looks, only the 15-minute cut is more than luck. Even that was chosen on the same 2026 months, and it can hardly act on 5-minute bars, so 2021-25 does not confirm it.
- With 5-minute fills everywhere, inducement is the only one that helps clearly in all three periods. The small shift entry then **costs** $3,331 and $597 in 2026.
- All eight setup filters off (small shift, breakeven and one a day kept): 4.65 / 4.92 / 4.88 trades a week, -$4,260 / +$1,180 / -$1,501.

**Other stop limits** (also added afterwards; needed profit in all three periods on both bar sizes):
| Limit | Trades a week | 2021-25 | Jan-Jun 26 | Jul-Dec 26 | Jan-Jun, 5m fills | Jul-Dec, 5m fills | Worst drop | Biggest risk on 1 MNQ |
|---|---|---|---|---|---|---|---|---|
| 60 | 2.30 | -434 | +2,641 | +1,902 | -349 | +188 | -3,617 | $176 |
| **80 (live)** | 2.45 | -191 | +3,895 | +1,739 | +332 | +45 | -3,559 | $176 |
| 100 | 2.62 | +136 | +3,388 | +1,788 | +556 | -265 | -3,575 | $223 |
| 125 | 2.73 | +297 | +3,224 | +726 | +67 | -584 | -3,804 | $276 |
| none | 2.83 | +3,940 | +3,486 | -1,663 | -614 | -2,068 | -4,115 | $1,272 |

None passes. No limit at all looks good in 2021-25, but it loses in Jul-Dec 2026 and one trade could risk $1,272. A wider limit adds at most 0.4 trades a week. Keep 80. (Four wider caps were also rejected on Nov 27.)

## 3. Bugs and traps
| # | Where | What | Money |
|---|---|---|---|
| 1 | `engine/lit.py:272` | The VIX target takes a % of the back-adjusted price, which is too high in old years (median +25% in 2021, +32% in 2022, +2% in 2026) | With true prices 2021-25 is -$1,021, not -$191; Jan-Jun +$4,512, not +$3,895; Jul-Dec +$1,700, not +$1,739. Known since Dec 20. Hits any %-of-price rule on old years |
| 2 | `engine/data.py:151` | The raw 1-minute export overwrites good rows: 799 points off on Jan 14-15, 295 off Aug 31-Sep 14 2026 | $0 for LIT (it repairs them itself); wrong for any other test that calls `load_ltf` |
| 3 | `tools/quant/harness.py:246`, same at `:659` | On half days a 15:55 exit fills at the 18:00 reopening | $244 on 3,096 LITE trades |
| 4 | `engine/lit.py:1039-1040` | On 5-minute bars the 22-minute small shift becomes 4 bars | 2021-25 tests a different entry. The biggest limit on everything we say about LIT |
| 5 | `engine/lit.py:1188`, also `:684` | A stop fills at its price even when the bar opens past it | 3 trades, $32 at 1 MNQ |
| 6 | `tools/livegap.py:404`, `:456` | MISSED is live minus backtest, so a **plus means money saved**; 2 rows marked missed were really traded | "$1,401 missed" = 17 real rows, **$1,281 saved** |
| 7 | `data/import_futures.py:95-131` | Two wrong bars each in NQ_15m and NQ_1h (Dec 16 05:00, Dec 18 16:00 ET); wrong Dec 18 high / close in NQ_1d. Exact cause not proven | Not used by LIT's money here |
| 8 | Harness defaults | 1 tick a side, data to Dec 17, holds to 16:55 | Lanes must set real costs and dates themselves |
| 9 | "Random entry on the same side" as a control | On the day of a sweep the side already carries hindsight, so it flatters a rule | LITE: p 0.003 against same-side, 0.585 against random-side |
| 10 | `data/news/events.csv` | No CPI or jobs days before Oct 2023; 8 extra "high" days from Oct 27 2026 (a 9th, Oct 15, is in `ff_archive.csv`); CPI of Oct 14 2026 missing | $0 for LIT, ATLAS and live. Section 5 |

**Fixes for 2 and 3** are in `fixes.patch` (first simulator only; `:659` still needs it). With it LIT is unchanged to the cent, both simulators agree on all 3,096 trades, and the live-loop, look-ahead and quant tests pass (live-loop rerun in full on a clean patched copy: OK).
It is **not applied** on this branch: shared files, so the lead decides.

**Checked and fine**
- 200 setups rebuilt without the future: 0 different. Live loop against backtest: test passes.
- All 74 LIT targets were traded through by at least a tick. No day where a later setup would have filled first.
- NQ 5m, 367,467 bars: no duplicates, no bad bars; the 09:30 jump sits at 09:30 ET all year, so daylight saving is right.
- 20 NQ and 6 ES contract rolls match the raw exports exactly.
- LIT entered 1 minute late in 2026 still makes +$2,267 and +$1,200 (5-minute bar late in 2021-25: +$232). Worst fills: -$1,706 / +$3,668 / +$1,584.

## 4. Live against backtest since Oct 19
| | Trades | Per micro |
|---|---|---|
| Backtest, all | 15 | -$1,050 |
| Taken live | 4 | -$331 |
| Not taken: bot, feed, account name or PC off (Oct 26, 27, Nov 3, 10, 11) | 5 | -$279 |
| Not taken: an ATLAS trade was open (Dec 1, 2, 17, 21) | 4 | -$281 |
| Not taken: no live row, cause unknown (Dec 18) | 1 | -$158 |
| Not taken: trading was off (Dec 23) | 1 | -$2 |

- The "8 live trades at -0.77R" are 4 signals (5 account fills). Entries were within 1.5 points of the backtest.
- The loss since Oct 17 is LIT itself: 15 trades, 1 win, PF 0.02, average -0.6R. It is not the bot.
- Of the ledger's -$1,199 SLIPPED, -$1,076 is two ATLAS funded trades (Dec 2 and 4) whose stop was moved. The Dec 2 one is noted as by hand.

## 5. The news calendar file (asked by the lead)
| Question | Answer |
|---|---|
| Does LIT read it? | **No.** `engine/lit.py` and `engine/lit_live.py` have no news rule, in the backtest or live |
| Does ATLAS read it? | **No.** `engine/second.py` has no news rule. Live, `engine/account_b.py:2251` asks the shared news guard, which is off |
| Is the live news block on? | **Off by default** (`engine/guards.py:76`), and neither `live_model.json` nor `live_model_lit.json` turns it on. The PC's own start settings cannot be seen from here |
| Were LIT's 2021-23 tests run without a news skip? | Yes, and so was every other year, on purpose: LIT never skips news. So the hole does not change LIT's results |
| Did live skip or take a wrong day because of it? | **None found.** No live or paper entry (39 rows) was within 2 minutes of a high release. On the 9 extra days there was one row, a LIT paper trade on Oct 27. No missed trade is blamed on news |

- **The hole:** 23 CPI and 23 jobs days between Oct 18 2021 and Sep 2023. Nothing is missing after that except the Oct 14 2026 CPI, which the bot still gets from `ff_archive.csv`.
- **LIT at 1 MNQ (2021-25 / Jan-Jun / Jul-Dec):** as it runs -$191 / +$3,895 / +$1,739. Skipping CPI, jobs and FOMC days by the file +$136 / +$3,454 / +$1,877; by the full calendar +$93 / +$3,454 / +$1,877.
  The 18 LIT trades on the missing days made $43 together. Skipping news was already rejected on Dec 20 with the full calendar (`research/quant/events/RESULT.md`).
- **Who does use it live:** the keep-alive (`engine/keepalive.py:1082`) and the Rapid **funded** news ban (`engine/multi_account.py:832`, `engine/rapid.py:798`). Both pick CPI, jobs and FOMC by name (`multi_account.py:444`),
  so the 9 extra days are ignored. The keep-alive trades 15:33-15:48 ET, well clear of every release. The phone's news warning (`engine/live.py:2880`) is info only, but it does fire on the extra days.
- **If the news guard is ever switched on**, it would also block 2 minutes around the extra releases, because `engine/guards.py:328` takes every "high" row. In backtests it would have blocked 1 of 657 LIT trades and 1 of 708 ATLAS trades.
- **Who is affected:** any test that picks CPI or jobs days straight from this file. The old engine before LIT (`engine/model.py:129`, news block on) ran its 2021-23 backtests without CPI and jobs blocks; it is not traded. `tools/quant/market_rules.py:24` (`release_bar`) has no trades before Oct 2023. `tools/quant/event_calendar.py` already has the full, bar-checked dates: use that.

## 6. LIT-LITE and CORE-LIT: more trades, all losing
**LITE:** price breaks yesterday's or last week's high / low, or the Asia (20:00-00:00) or London (02:00-05:00) high / low. A 5-minute bar then closes back through the open of the last run of candles into the extreme.
Enter at the next open, 02:00-15:30 ET. Stop 1 tick beyond the extreme, target 2R, out 15:55, no stop over 125 points.
**CORE-LIT:** live LIT without depth, push, inducement, Monday, small shift, 15-minute cut and weekly half size. One a day.

| | Trades a week | 2021-25 | Jan-Jun 26 | Jul-Dec 26 | PF by period | Win % by period | Worst drop | Losing months |
|---|---|---|---|---|---|---|---|---|
| LIT (live) | 2.45 | -$191, -$4/mo | +$3,895, +$639/mo | +$1,739, +$290/mo | 0.99 / 2.35 / 1.57 | 17 / 20 / 27 | -$3,559 | 31 of 63 |
| LITE | 11.5 | -$19,932, -$385/mo | -$4,461, -$732/mo | +$977, +$163/mo | 0.86 / 0.79 / 1.06 | 34 / 31 / 35 | -$26,134 | 44 of 63 |
| CORE-LIT | 4.9 | -$3,277, -$63/mo | +$1,298, +$213/mo | -$507, -$85/mo | 0.89 / 1.28 / 0.92 | 8 / 10 / 11 | -$4,695 | 35 of 63 |

(CORE-LIT on 5m fills; on 1m fills 2026 is +$1,325 / -$411. LIT's low win % is because a breakeven exit counts as a small loss after costs.)

| By year | 2021 | 2022 | 2023 | 2024 | 2025 | All 2026 |
|---|---|---|---|---|---|---|
| LIT | -390 | +2,553 | -2,204 | +465 | -616 | +5,635 |
| LITE | -156 | -3,779 | -2,929 | -7,647 | -5,421 | -3,484 |
| CORE-LIT | -1,052 | -1,154 | -642 | +52 | -481 | +791 |

| Builder 50K, 1 MNQ, one year: passes (same trades with their average removed) | 2021-25 | 2026 | All | Median days, all |
|---|---|---|---|---|
| LIT | 3% (3%) | 88% (23%) | 17% (7%) | 180 |
| LITE | 3% (23%) | 12% (25%) | 4% (23%) | 84 |
| CORE-LIT | 3% (6%) | 28% (21%) | 6% (10%) | 176 |

- LITE before any cost still loses in 2021-25 (-$7,877) and Jan-Jun (-$3,234). It is no better than random entries on a random side (p 0.585). One bar late: -$21,372 / -$4,891 / -$498. Worst fills: -$27,032 / -$5,186 / +$373.
- All 20 LITE versions (5 targets, 2 level sets, 2 entries) lose in 2021-25, and none makes money in all three periods. On ES, LITE at 2R loses in 2025, Jan-Jun and Jul-Dec.
- CORE-LIT before costs is +$1,889 in 2021-25, so costs eat it. Two a day: -$10,377 / -$234 / -$1,607. No limit: -$23,464 / +$882 / -$1,572.

**Lesson: the plain sweep-and-turn has no edge by itself.** More of it only pays more costs. If LIT has an edge, it is in the 1-minute entry, and that part has only been tested on 2026.

## What this lane cannot say
- Whether LIT works in 2021-25 with its real entry: no 1-minute bars.
- Random entries and one bar late were planned for CORE-LIT too. Not done: it already failed on money, and the engine's late switch does nothing without the small shift.
- The Dec 11 NQ roll (+276.75) looks smooth, but there is no raw export to check it against. `tests.test_dst` could not run here (fastapi is not installed).
- 2026 has been looked at many times by earlier work, so its numbers are too kind to LIT.
- Changed after seeing results: the random-side control, the ranges and the stop-limit table. The news section was added at the lead's request. The funnel and bug runs were done twice, because the first pass let in fills that the live size rule skips.

**Versions run: about 97** (44 funnel, 5 bugs, 21 LITE, 6 CORE-LIT, 5 ES, 6 new stop limits, about 10 late-entry runs). Files: `results.json`, `trades_LIT.csv`, `trades_LITE.csv`, `trades_CORE-LIT.csv`.
