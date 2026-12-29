# Old-years exam: 12 frozen rules on NQ, June 2010 to October 2021 (plan, written before any bar exists)

Written 2026-12-28/29 by lane `oldyears`. **At this commit nobody here has the bars**: there is no Databento account and no key. Research on paper. Nothing live changes, whatever comes out.

**The question:** the rules were found on Oct 2021 - Dec 2026. Do they also make money on eleven years nobody here has tested, after today's costs?
**One reading.** The program runs once on the real bars, writes RESULT.md, and only shows it again after that. No setting, filter, span or limit changes afterwards. A new idea that comes out of it is a new idea, not a result.

## 1. The list is closed: 12 rules, 2 of them decide
The code is a byte-for-byte copy of the lanes' own files (`frozen/`, fingerprints in `frozen.json`). On our own bars it gives all their trades back, 0 different.

| | Rule | From | In words |
|---|---|---|---|
| **PRIMARY** | **Book A** | night-1228-book f0644c81 | Big gap + First-hour break + Open drive, 1 micro each, one account, no long and short at once |
| **PRIMARY** | **Noise area** | research/noise27, rule P | half-hour checks 10:00 to 15:00; close outside the 14-day noise band = go with it; stop at band / VWAP, moved at each check; again if stopped; flat 15:55 |
| secondary | Big gap (O5) | book | open at least half an ATR(14) from yesterday's cash close; at 10:00 go with the first half hour; stop beyond its other end; flat 15:55 |
| secondary | First-hour break (IBX) | book | gap at least 10% of a normal range, no Fed / CPI / jobs day; first 5-minute close outside 09:30-10:30 on the gap's side, until 15:00; stop mid-range, target 2x |
| secondary | Open drive (OD) | book | at 09:45 at least 10% of a normal range from the open and never more than 5% against; stop beyond the 15 minutes, target 2x |
| secondary | Book B, Book C | book | A with the noise area in place of open drive; A without open drive |
| secondary | Crabel stretch | night-1228-orb 29cb89e9 | stop orders at the open plus / minus the 10-day average of the smaller side move, 09:30-11:30, first fill only, other order = stop, flat 15:55 |
| secondary | 30-minute range | orb | first 5-minute close outside 09:30-10:00 by 15:00, stop beyond the other side, flat 15:55 |
| secondary | S3 "go-with only" | night-1228-discretion 06bf9259 | open drive at 10:00, else first-hour break on the side in control at 10:30, until 14:00; flat 15:55 |
| secondary | MONDAY | night-1228-momentum 7319dd3d | buy Sunday 18:00, sell Monday 15:55, no stop |
| secondary | DAY20 | momentum | break of the 20-hour high / low between 09:30 and 15:55, skipped after a winning signal, stop 2 x the 20-hour range, out on the 10-hour extreme or 15:55 |

A secondary rule can never turn a primary failure into a pass.

## 2. Bars
NQ 1-minute trades bars, Databento GLBX.MDP3 `ohlcv-1m`, bought **contract by contract** (NQM0 to NQH2, 48 orders), not as the ready-made continuous series: our own bars change contract on Monday 18:00 New York of expiry week, Databento's volume roll does it on other days and in mid-session and hides the gap.
New York session clock 18:00-17:00. The roll gap is measured in points on the minutes both contracts traded in that Monday's cash session. Older bars are moved by the sum of later gaps, exactly like `data/NQ_5m.csv`. The raw price is kept (adjusted minus later gaps; the program checks it comes back to the tick). No rule here uses % of price.
Then 5-minute bars; every rule runs on 5-minute bars, as in our own years. Days without all 78 cash bars are no trading days (half days, and the March 2020 halts).
News days: scheduled Fed decisions (federalreserve.gov), CPI and jobs reports (the government's yearly calendars, checked on a second list), `events_2010_2021.csv`. Emergency Fed meetings are left out: nobody knew at 09:30.
**Known gap in our own years:** `data/news/events.csv` has CPI and jobs days only from Oct 2023. So the first-hour break did trade 16 such days in 2022-23 that its own rule forbids. Without them its 2021-25 total is $8,299 instead of $8,889 (1 micro, old price level). The yardstick here still has them; the exam uses the full calendar.

**Check before any reading (fixed limits):** Oct 18 to Dec 31 2021 from Databento against our own TradingView bars, raw prices: at least 99.5% of cash-session 5-minute bars in both; open, high, low and close each within 1 tick on at least 97%; middle volume ratio 0.95 to 1.05; at least 90% of the nine rules' trades the same on both. Also at least 93% of weekdays with a full session. One miss = no reading, the lead decides on the bars alone.

## 3. Costs, honestly
NQ stood near 1,800 in 2010 and 15,000 in 2021. A tick stayed 0.25, so 4 ticks in, 2 on a stop and $1.90 eat about 0.9% of a daily range today and about 5% in 2010.
- **Judge = today's size.** Each trade's points are blown up by 266 / (average cash range of the 20 days before), then today's costs come off: $1.90, 4 ticks in, 2 on a stop, 1 at 15:55, 1 micro at $2 a point. 266 points is the middle 20-day range of Oct 2021 - Dec 2026. Why: the question is whether the edge is real and pays at today's costs, not whether a micro (it did not exist before 2019) would have paid in 2011.
- **Shown beside it, decides nothing:** the same trades at the old price level with fixed ticks and fee, and the cost of a trade in % of the daily range, per span; and worst fills (8 and 4 ticks).
- The noise rule and S3 have a smallest stop of 10 points. That number belongs to today's prices (it bound on 1.2% and 0% of our own trades), so it is scaled the same way. Read to the letter it would be a third of a whole day's range in 2010.

## 4. Spans
2010-13 (from the 21st session on), 2014-17, 2018 to Oct 15 2021. Our own bars start with the session of Oct 18 2021, so no exam day was ever seen here.

## 5. Pass or fail
| Mark | Primary | Secondary |
|---|---|---|
| Money: chance that a rule with no edge does this well (daily $, 5-day blocks, 20,000 draws, one-sided) | under 0.025 (0.05 for two) | under 0.0042 (0.05 for all 12) |
| Made money in every span | yes | yes |
| Better than its own trades moved 1 to 20 sessions later, same clock time, same stop and target distance, random side (20,000 draws) | under 0.05 | under 0.05 |

**MONDAY is graded harder, in both marks**, because NQ rose eightfold and just being long looks like an edge: its money mark counts the worse of two numbers (its $, and its $ above the average weekday of the same week), and its random check is the same long trade on a random weekday of that week.
- **PASS** = all three. "Strong" if the money mark also clears 0.0042, that is, counting all 12 rules.
- **FAIL** = lost money over all years, or in at least two of three spans.
- **NOT PROVEN** = the rest. It is not a pass.

What to expect, from our own years' trades drawn at random (random check left out, so slightly flattering):
| | full edge: pass | half the edge: pass / fail | no edge: pass / fail |
|---|---|---|---|
| Book A | 100% | 82% / 0% | 1% / 60% |
| Noise area | 98% | 49% / 3% | 1% / 59% |
| O5, IBX | 97% | 32% / 2% | under 1% / 58% |
| Book B, C | 100% | 61-67% / 0% | under 1% / 58% |
| MONDAY | 99% | 40% / 1% | under 1% / 57% |
| S3, OD | 85%, 63% | 19%, 11% / 6%, 14% | under 1% / 60% |
| Crabel, 30-minute, DAY20 | 58%, 46%, 36% | 5-8% / 11-18% | under 1% / 59% |

**Tried on made-up markets without any edge** (12 markets, 12 rules each, 144 verdicts): 0 passes. An earlier version of the made-up bars gave 3 false passes in 144 (Crabel once, MONDAY twice). Two causes, both fixed before this plan was sealed: the made-up highs and lows were too tame, which flattered stop orders, and MONDAY was paid for the made-up market's rise.

So a FAIL is strong bad news for a primary; NOT PROVEN for the weak ones says little.

## 6. What each outcome means (advice; the owner decides)
- **Book A passes:** the best evidence we have. Its limits were set on 2021-26, so the old years are clean for it. Next step is still paper and small size, not more size.
- **Book A fails:** it was picked luck. It leaves the shortlist and its paper log stops.
- **Noise area passes:** good, but weaker than it looks: its authors published it in 2024 on SPY data that covers most of these years. For NQ it is a second market, not unseen time. **If it fails here, it is out.**
- Size of the edge: read the $ a month of the old years, not of our own years. If the old years pay half, plan on half or less.

## 7. If it costs too much
The free price call comes first. NQ and ES together up to $60: both. Else NQ alone up to $60: NQ (ES is only a side check, 1 MES, no verdict needs it). Else stop: the lead may leave out the oldest contracts first (`--from-year`), decided on the price alone, before any bar is seen; a span with under 200 sessions then does not count and at least two must be left.

## 8. What was known before
No result of any of these rules on NQ before Oct 2021 has been seen in this lane. Known from papers: noise area and 5-minute opening ranges on SPY / QQQ, roughly 2007-2024 and 2016-2023, good as published. Known from the momentum lane: on Nasdaq daily data Mondays were bad for decades and slightly good since about 1980.

## 9. Count
12 rules x 1 reading. Side lines that decide nothing: fixed ticks, worst fills, without the 10 best trades, long / short, a fresh Builder 50K, ES.
