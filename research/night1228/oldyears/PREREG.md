# Old-years exam (exam A): 15 frozen rules on NQ, June 2010 to October 2021 (plan, written before any bar exists)

Written 2026-12-28/29 by lane `oldyears`. **At this commit nobody here has the bars**: no NinjaTrader minutes before Oct 2021, no Databento account, no key. Research on paper. Nothing live changes, whatever comes out. LIT is not in here: it has its own test, `PREREG_B.md`.

**Final change, Mon 2026-12-28 asked for at 22:44 ET, written and sealed at 23:31 ET, before any old bar exists.** The first version (commit 147b418c) had Book A and the noise area as deciders. The independent check (branch night-1228-check, 011d800b, `research/night1228/check/REPORT.md`) then found the open drive BROKEN in 2026 and Book A WEAKER for it, while Book B, Book C and the noise area HOLD. So now:
- **Deciders: noise area, Book B, Book C.** Book A moves to the secondary rules.
- **Three secondary rules added**, all fixed in writing by their own lanes before: Keltner break (R7), Fisher opening-range A (R1), trend-day dip. The list is closed: 15 rules, and the count of 15 is in every limit.
- Where the rules' words can be read two ways, the reading is picked below (2a).
- First source of the bars is the owner's own NinjaTrader, Databento is the backup (2).
The reason for the change is what the rules did in 2021-26. Nothing about the old years was known or used.

**The question:** the rules were found on Oct 2021 - Dec 2026. Do they also make money on eleven years nobody here has tested, after today's costs?
**One reading.** The program runs once on the real bars, writes its result into a private folder, and only shows it again after that. No setting, filter, span or limit changes afterwards. A new idea that comes out of it is a new idea, not a result.

## 1. The list is closed: 15 rules, 3 of them decide
The code is a byte-for-byte copy of the lanes' own files (`frozen/`, fingerprints in `frozen.json`). On our own bars it gives all their trades back, 0 different.

| | Rule | From | In words |
|---|---|---|---|
| **PRIMARY** | **Noise area** | research/noise27, rule P | half-hour checks 10:00 to 15:00; close outside the 14-day noise band = go with it; stop at band / VWAP, moved at each check; again if stopped; flat 15:55 |
| **PRIMARY** | **Book B** | night-1228-book f0644c81 | Big gap + First-hour break + Noise area, 1 micro each, one account, no long and short at once |
| **PRIMARY** | **Book C** | book | Big gap + First-hour break |
| secondary | Big gap (O5) | book | open at least half an ATR(14) from yesterday's cash close; at 10:00 go with the first half hour; stop beyond its other end; flat 15:55 |
| secondary | First-hour break (IBX) | book | gap at least 10% of a normal range, no Fed / CPI / jobs day; first 5-minute close outside 09:30-10:30 on the gap's side, until 15:00; stop mid-range, target 2x |
| secondary | Open drive (OD) | book | at 09:45 at least 10% of a normal range from the open and never more than 5% against; stop beyond the 15 minutes, target 2x |
| secondary | Book A | book | Book C + Open drive |
| secondary | Crabel stretch | night-1228-orb 29cb89e9 | stop orders at the open plus / minus the 10-day average of the smaller side move, 09:30-11:30, first fill only, other order = stop, flat 15:55 |
| secondary | 30-minute range | orb | first 5-minute close outside 09:30-10:00 by 15:00, stop beyond the other side, flat 15:55 |
| secondary | S3 "go-with only" | night-1228-discretion 06bf9259 | open drive at 10:00, else first-hour break on the side in control at 10:30, until 14:00; flat 15:55 |
| secondary | MONDAY | night-1228-momentum 7319dd3d | buy Sunday 18:00, sell Monday 15:55, no stop |
| secondary | DAY20 | momentum | break of the 20-hour high / low between 09:30 and 15:55, skipped after a winning signal, stop 2 x the 20-hour range, out on the 10-hour extreme or 15:55 |
| secondary | Keltner break (R7) | night-1228-methods 448b169b | 1-hour bars, all hours: 20-bar exponential average of closes, bands 2 x the 14-bar average true range away; a bar closing 10:00 to 15:00 outside a band when the one before did not = go with it at the next 5-minute open; stop at the middle line (at least 10 points, scaled); no target, flat 15:55, first signal of the day only |
| secondary | Fisher opening-range A (R1) | methods | first 5-minute close by 15:00 beyond the 09:30-09:45 range by A = 10% of the 30-day average day range; in at the next open; stop 1 tick beyond the other side (at least 10 points, scaled); no target, flat 15:55, one a day |
| secondary | Trend-day dip | night-1228-liquidity 020e85d2 | from 10:00, each half hour: 5-minute close above the 14-day noise band = longs only; price trades 1 tick under the newest untouched swing low since 09:30, and within 60 minutes a bar closes back above that low and above the last swing high before the dip: buy the next open, last entry 15:00, at most 2 a day; stop 1 tick under the dip; flat 15:55. Shorts mirror |

If words and code differ, the code is the rule. The copies of the last three were checked trade for trade on our own bars: 627, 1,186 and 182 trades, none different.
A secondary rule can never turn a primary failure into a pass.

## 2a. Readings, picked now
The check lane found places where the words of the book allow two readings. This exam uses the reading of the frozen book code each time, because that code made the numbers we want to test:
| Open point | Reading used | Shown beside it |
|---|---|---|
| Half days in the 20-day range and the 14-day ATR | counted, as short days | Book B and C with half days left out |
| "No news day" for the first-hour break | Fed decision, CPI, jobs report. Nothing else | the first-hour break with no news skip at all |
| Target of the first-hour break (2x) | measured from the close of the signal bar, not from the fill | - |
| Entry bar | its low / high can hit the stop; if stop and target are both inside one bar, the stop counts | - |

Honest note: with half days left out, our own years pay a little less (Book B $665 a month instead of $686, Book C $408 instead of $429). So the reading used sits at the kinder end.

## 2. Bars
**First source: the owner's own NinjaTrader** 1-minute files, one per contract (`nt.py`). **Unknown until asked: whether NinjaTrader's server has any NQ minutes before Oct 2021.** The present export list starts there; `nt_old_years.patch` (tested, not landed) asks back to June 2010.
**Backup: Databento** GLBX.MDP3 `ohlcv-1m`, bought contract by contract (NQM0 to NQH2, 48 orders), not as the ready-made continuous series: our own bars change contract on Monday 18:00 New York of expiry week, Databento's volume roll does it on other days and in mid-session and hides the gap.
- Contracts are used from NQ 12-21 backwards as long as each one is there (80% of the weekdays of its front weeks with at least 300 minutes). The first hole ends the chain; nothing is patched over.
- At least two spans (section 4) must have about 200 usable sessions. Otherwise no reading, and nothing is used up.
- **One reading in all.** The first source that passes the checks is read. If another source later adds older years, they are shown as extra information; the verdict stands.

New York session clock 18:00-17:00. The roll gap is measured in points on the minutes both contracts traded in that Monday's cash session. Older bars are moved by the sum of later gaps, exactly like `data/NQ_5m.csv`. The raw price is kept (adjusted minus later gaps; the program checks it comes back to the tick). No rule here uses % of price.
Then 5-minute bars; every rule runs on 5-minute bars, as in our own years. Days without all 78 cash bars are no trading days (half days, and the March 2020 halts).
News days: scheduled Fed decisions (federalreserve.gov), CPI and jobs reports (the government's yearly calendars, checked on a second list), `events_2010_2021.csv`. Emergency Fed meetings are left out: nobody knew at 09:30.
**Known gap in our own years:** `data/news/events.csv` has CPI and jobs days only from Oct 2023, so the first-hour break did trade 16 days in 2022-23 that its own rule forbids. The yardstick here (`own_years.json`) uses the full calendar (`tools/quant/event_calendar.py` where it reaches), and so does the exam.
**Half days:** no exit here comes from `tools/quant/harness.py`. MONDAY sells at the last bar of a short day (12:55 or 13:10); nothing is filled at the 18:00 reopening.

**Check before any reading (fixed limits):** Oct 18 to Dec 31 2021 from the new source against our own TradingView bars, raw prices: at least 99.5% of cash-session 5-minute bars in both; open, high, low and close each within 1 tick on at least 97%; middle volume ratio 0.95 to 1.05; at least 90% of the 12 single rules' trades the same on both. Also at least 93% of weekdays with a full session. One miss = no reading, the lead decides on the bars alone.

## 3. Costs, honestly
NQ stood near 1,800 in 2010 and 15,000 in 2021. A tick stayed 0.25, so 4 ticks in, 2 on a stop and $1.90 eat about 0.9% of a daily range today and about 5% in 2010.
- **Judge = today's size.** Each trade's points are blown up by 266 / (average cash range of the 20 days before), then today's costs come off: $1.90, 4 ticks in, 2 on a stop, 1 at 15:55, 1 micro at $2 a point. 266 points is the middle 20-day range of Oct 2021 - Dec 2026. Why: the question is whether the edge is real and pays at today's costs, not whether a micro (it did not exist before 2019) would have paid in 2011.
- **Shown beside it, decides nothing:** the same trades at the old price level with fixed ticks and fee, and the cost of a trade in % of the daily range, per span; and worst fills (8 and 4 ticks).
- The noise rule, S3, R7 and R1 have a smallest stop of 10 points. That number belongs to today's prices, so it is scaled the same way. Read to the letter it would be a third of a whole day's range in 2010.

## 4. Spans
2010-13 (from the 21st session on), 2014-17, 2018 to Oct 15 2021. Our own bars start with the session of Oct 18 2021, so no exam day was ever seen here.

## 5. Pass or fail
| Mark | Primary | Secondary |
|---|---|---|
| Money: chance that a rule with no edge does this well (daily $, 5-day blocks, 20,000 draws, one-sided) | under 0.0167 (0.05 for three) | under 0.0033 (0.05 for all 15) |
| Made money in every span that has 200 sessions (at least two spans) | yes | yes |
| Better than its own trades moved 1 to 20 sessions later, same clock time, same stop and target distance, random side (20,000 draws) | under 0.05 | under 0.05 |

**MONDAY is graded harder, in both marks**, because NQ rose eightfold and just being long looks like an edge: its money mark counts the worse of two numbers (its $, and its $ above the average weekday of the same week), and its random check is the same long trade on a random weekday of that week.
- **PASS** = all three. "Strong" if the money mark also clears 0.0033, that is, counting all 15 rules.
- **FAIL** = lost money over all years, or in at least two spans.
- **NOT PROVEN** = the rest. It is not a pass.

What to expect, from our own years' trades drawn at random (random check left out, so slightly flattering):
| | full edge: pass | half the edge: pass / fail | no edge: pass / fail |
|---|---|---|---|
| **Book B** | 100% | 81% / 0% | 1% / 58% |
| **Book C** | 100% | 75% / 0% | 1% / 59% |
| **Noise area** | 98% | 44% / 3% | 1% / 58% |
| Book A | 100% | 57% / 0% | under 1% / 62% |
| O5, IBX | 97%, 93% | 29%, 25% / 2-3% | under 1% / 59% |
| MONDAY | 99% | 37% / 1% | under 1% / 57% |
| Trend-day dip, S3, R7, R1 | 85%, 84%, 77%, 72% | 10-16% / 6-8% | under 1% / 59% |
| OD, Crabel, 30-minute, DAY20 | 61%, 55%, 43%, 34% | 5-9% / 10-18% | under 1% / 60% |

At a third of the edge Book B still passes 42% of the time, Book C 37%, the noise area 18%.

**Tried on made-up markets without any edge** (24 markets, 15 rules, 360 verdicts, this final version): 0 passes. After costs most rules simply lose there, as they should. The first made-up bars gave 3 false passes in 144; two causes, both fixed before anything was sealed: highs and lows too tame, which flattered stop orders, and MONDAY paid for the made-up market's rise.

So a FAIL is strong bad news for a primary; NOT PROVEN for the weak ones says little.

## 6. What each outcome means (advice; the owner decides)
- **Book B or C passes:** the best evidence we have. Their limits were set on 2021-26, so the old years are clean for them. Next step is still paper and small size, not more size.
- **Book B or C fails:** it was picked luck. It leaves the shortlist and its paper log stops. C is inside B: if C fails and B passes, the noise area carries it, and then the noise area alone is the simpler rule.
- **Noise area passes:** good, but weaker than it looks: its authors published it in 2024 on SPY data that covers most of these years. For NQ it is a second market, not unseen time. **If it fails here, it is out.**
- Size of the edge: read the $ a month of the old years, not of our own years. If the old years pay half, plan on half or less.

## 7. If Databento is needed and costs too much
The free price call comes first. NQ and ES together up to $60: both. Else NQ alone up to $60: NQ (ES is only a side check, 1 MES, no verdict needs it). Else stop: the lead may leave out the oldest contracts first (`--from-year`), decided on the price alone, before any bar is seen; a span with under 200 sessions then does not count and at least two must be left.

## 8. What was known before
No result of any of these rules on NQ before Oct 2021 has been seen in this lane. Known from papers: noise area and 5-minute opening ranges on SPY / QQQ, roughly 2007-2024 and 2016-2023, good as published. The same goes for any rule in a book or paper (Crabel, Fisher, Keltner): their authors saw parts of these years. Known from the momentum lane: on Nasdaq daily data Mondays were bad for decades and slightly good since about 1980.

## 9. Count
15 rules x 1 reading. Side lines that decide nothing: fixed ticks, worst fills, without the 10 best trades, long / short, a fresh Builder 50K, the other readings of 2a, ES (Databento only).

## 10. Where results go
Everything from real bars goes to `<OLDYEARS_DATA>/private`, outside git. **Databento's agreement (1.5e) covers the data "or other information derived from the same" for internal use only: no bars, trades, tables or verdict from Databento may enter a commit, STATE.md or a page.** NinjaTrader's own data licence has not been checked: bars and trade lists stay private too, and whether the verdict may be published is decided before anyone does it.
