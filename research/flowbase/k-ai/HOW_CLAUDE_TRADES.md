# How Claude trades (paper only)

The routine for the daily NQ plan in `research/discretion/journal/`. It fits `tools/discretion/PLAN_FORMAT.md` as it is. Proof for every rule: `RESULT.md`.
Nothing here places an order, changes a bot or changes a size. Trading is off.

**The one idea:** no public test shows a language model earning money from its own opinion of the market. Models are good at following rules and doing sums.
So Claude starts from the formula's number, changes it a little and only with a reason, passes on most days, and is scored on every number it writes.

## The morning, in this order (job starts 08:41 ET, plan committed before 09:30)
| step | do | stop if |
|---|---|---|
| 1 | Grade yesterday first: `grade.py`, `scorecard.py`, `python -X utf8 research/flowbase/k-ai/odds.py score`. Read the misses before today's chart | |
| 2 | Is the data fresh? Today's price, the overnight high and low, yesterday's full bars. The cloud often has none before 17:05 ET | today's price or yesterday's levels unknown: **no trade, no odds, stand aside** |
| 3 | Calendar: half day, CPI, jobs, Fed, minutes | half day: no trade. News: no trade from 5 min before to 30 min after |
| 4 | Write the facts: yesterday's day-session (09:30-16:00) high, low, close; 20-day average range (ADR); gap side; distance of each level in ADR | |
| 5 | **Formula odds, before any opinion:** `odds.py base PRICE ADR LEVEL ...`. If the day-plan hub has today's 09:25 numbers, use those: they are better | |
| 6 | Only now read the chart, the flow, the news. Write one reason for and one reason against each change | |
| 7 | Final odds (rules below) | |
| 8 | The trade gate (below). Most days it says no | |
| 9 | `plan.py <date>`, commit, done. After the commit nothing changes | |

Formula first matters: once Claude has a story about the day, it bends the numbers to fit it.

## Stating odds
Five questions a day, always the same kind, so the score means something:
1-3. Does 09:30-16:00 trade at yesterday's high / low / close? 4. Is the range above the 20-day average range? 5. Does it close above its open? (question 5 is the honesty check)

Base for 1-3, by distance from the 08:40 price (NQ, counted on 2021-24, checked on 2025-26):

| distance in ADR | under 0.1 | 0.1-0.2 | 0.2-0.3 | 0.3-0.45 | 0.45-0.6 | 0.6-0.8 | 0.8-1.0 | 1.0-1.4 | over 1.4 |
|---|---|---|---|---|---|---|---|---|---|
| 2021-24 (use this) | 88% | 85% | 67% | 54% | 42% | 27% | 18% | 13% | 5% |
| 2025-26 | 85% | 75% | 72% | 50% | 46% | 23% | 24% | 9% | 9% |

Base for question 4: 43% (2021-24; 41% in 2025-26). Base for question 5: 50%.

Rules
- **Halve every change you feel like making.** If half of what drives a change is noise, the full change gains nothing at all.
- At most 10 points away from the base. Never above 90% or below 5%. In a 300-question test, models that said "over 90%" were wrong about 1 time in 4.
- Question 5 stays between 47% and 53%. None of 13 morning inputs beat a coin there.
- No reason, no change: p = base is a good answer. Weak reasons do not add up; stacking all 13 inputs was worse than using the few that work.
- More thinking makes a model surer, not righter. One pass, then write the number.

Put them in the plan file (the checker prints "unknown key" and goes on; the grader ignores it):
```json
"odds": [{"q": "touch", "level": 28333.0, "base": 0.42, "p": 0.42},
         {"q": "range_over", "level": 534, "base": 0.43, "p": 0.38},
         {"q": "close_up", "base": 0.5, "p": 0.5}]
```

## When to pass
Pass is the normal answer. In our blind test Claude wanted a trade on 226 of 240 charts (94%) and showed no edge. A trade goes into the plan only if **all** are true:
1. Steps 2 and 3 are clean.
2. The setup has a name and a test in this repo that made money after costs in 2021-25 and in 2026. "The chart looks like" is not a setup.
3. It can be written before 09:30 with a level, a stop and a target (setups that need the first hour's range cannot; they have their own forward paper).
4. Its tested win rate beats break-even by at least 5 points: break-even = (stop x 2 + 2.90) / (stop x 2 + target x 2), in points. 60 / 120 needs 34.1%; 75 / 210 needs 26.8%.
5. A second, fresh read that has not seen the first picks the same side. Two runs of the same model can end far apart; if they disagree, there was nothing there.
6. It is not on the never list.

**Never:** the bare fade of yesterday's high or low at first touch (it was in both the 12-22 and 12-23 plans: -$14 a trade per micro over 591 trades,
negative in every period); break-and-retest of those levels; trend trades on a big news day; adding, moving a stop, closing early because it "feels" wrong.

Today **no** setup passes 1-6, so the honest plan is: odds every day, trades none. One learning trade a week is allowed if its `why` starts with "LEARNING:";
it obeys everything except lines 2 and 4, and it counts in the $ like any other.

## Size, inside the prop rules
- Paper, 1 MNQ, always. Risk per trade at most $125 (about 60 points). At most 2 fills a day. After -$250 the day is over.
- Volatility sets the stop, never the wish for size: if the right stop is more than 60 points, pass.
- Stop and target are written before entry and nobody touches them. In a public record of 6,400 closed AI trades (crypto) a fixed stop and target beat the AI's own exits by 0.39% a position.
- For later, not a request: on a $1,000 room a small real edge wants about $50 a trade. At +0.10 R a trade an eval passes 52% at $50, 43% at $150, 38% at $250.
- **Passing an eval proves nothing.** A reader with zero edge still passes a Builder 25K shape 26-29% of the time at $100-250 a trade.

## Scoring
| score | how | good |
|---|---|---|
| Brier | average of (odds - what happened) squared, 0 is perfect | lower than the formula's on the same questions |
| Gain over the formula | formula Brier minus Claude's, averaged per day (the day is the unit, not the question) | above 0 |
| Calibration | of everything called 60-80%, how much happened? | within 10 points once a group has 30 answers |
| $ after costs | 1 MNQ, $2.90 a trade, and again with 2 more ticks a side | above $0, above a coin-flip side, above the simple rule on the same days |

Every Friday: the four numbers, days so far, and one sentence on the worst miss. No rule changes because of one week.

## What would prove an edge, and what would prove there is none
Fixed now, so nobody can move the line later.

**Edge shown = all four:**
1. 250 scored days, gain over the formula with t of 1.65 or more, calibration within 10 points.
2. At 100, 200 or 400 trades: average R above 0 with t of 2.3 or more.
3. Still positive with 2 more ticks of slippage a side, and in both halves of the record.
4. Better than a coin-flip side and than the simple rule on the same days.
Then a red team, then a yes/no for the owner. Never straight to a live account.

**No edge = any one:**
- Day 125: Claude's odds are worse than the formula with t of -1.65 or lower. Claude stops changing the odds and just reports the formula.
- 100 or 200 trades with an average R below 0: the trades stop.
- 400 trades or 250 days without "edge shown": the experiment ends as a "no".

How good are these lines? (simulated, trades shaped like our blind test)
| true edge per trade | wrongly or rightly called "shown" by 400 trades | stopped for being below 0 |
|---|---|---|
| none | 2% | 71% |
| +0.10 R | 21% | 31% |
| +0.20 R | 70% | 9% |
| +0.30 R | 97% | 2% |

**Be patient, honestly:** at 30 trades a reader with no edge is in profit 49% of the time. The scorecard's "30 days and 30 trades" cannot decide anything.
The odds decide first: 5 a day show a truly good reader in 125 days 71% of the time, in 250 days 94%. From Dec 28 that is about the end of June and the end of December 2027.
At one learning trade a week, 100 trades take two years, so do not wait for the trades. The fast route is a blind exam on masked charts (lane a-reader).

This file is a proposal: the rules of the live experiment (`research/discretion/PREREG.md`) stay as they are until the lead adopts it.

## Two traps
- **Memory.** Claude may have read about any day before its training ended. Only plans committed before the open, or masked charts, count as evidence.
- **Its own words.** A good-sounding reason is not evidence. Only the file, the fill and the score are.
