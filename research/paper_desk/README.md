# The paper desk

Every rule we follow on paper, one command, one table. **No orders, no network, nothing live.**

`python -X utf8 tools/paper_desk.py` after the data pull (about 10 seconds). Table: `DESK.md`. Log: `ledger.json`. Marks: `rules.json`.

## What each state means
| State | When | What happens |
|---|---|---|
| Too early | under 60 trades | nothing |
| Check fills and code only | 60 trades | no yes or no yet: half of all dead rules are up at this point |
| **Card** | trade 250, wins at least $1.10 per $1 lost, looked at once | a yes / no question for the owner. Nothing switches on by itself |
| Missed its mark | trade 250, under that | off the desk |
| Stop line hit | the drop is deeper than its line | off the desk, also if it comes back later |

Two rules have an exam of their own from their lane, fixed before the first trade: **Monday** 52 Mondays and at least +$2,500 (one trade a week: 250 would take 5 years, and this mark is as
strict), **20-hour breakout** at least +$1,200 at trade 130, and then the 250 mark as well.

## How much a card is worth (`odds.py`, the last five years redrawn 1,500 times)
| Rule | Card if it has no edge | Card at half its old edge | Card if as good as before | Trades a week | Card after about |
|---|---|---|---|---|---|
| Noise area | 27% | 51% | 75% | 5.6 | 10 months |
| Book C | 20% | 59% | 87% | 2.9 | 20 months |
| Book B (= book C + noise area) | 30% | 59% | 82% | 8.5 | 7 months |
| Keltner 1-hour | 28% | 58% | 84% | 2.4 | 2 years |
| Fisher ACD A | 25% | 46% | 69% | 4.6 | 1 year |
| Monday long | 26% | 51% | 75% | 1.0 | 1 year |
| 20-hour breakout | 21% | 39% | 60% | 2.5 | 2 years |
| Trend-day dip | 5% | 48% | 95% | 0.7 | 7 years |

- **One card is weak proof.** If all 7 separate rules were worth nothing, at least one would still get a card 72% of the time.
- **They are not 7 bets, more like 4.** 98% of the dip's trades, 75% of Keltner's and 53% of Fisher's run while the noise area holds the same side. Never add their dollars up as if they were separate.
- "As good as before" is the hopeful column: these rules were picked for looking good on those same five years.

## Stop lines (1 MNQ)
Noise area, books B and C, Monday and the 20-hour breakout keep the lines their lanes froze. Keltner -$5,300, Fisher -$6,350 and the dip -$2,300 are new: a rule as good as before gets that deep 1 time in 20.
Monday and the 20-hour breakout count the drop from the start, the others from the highest point, as their lanes wrote it.

## What it refuses to do
- Count a day from before a rule was frozen, or a day that is not over (a day with missing bars or an early close waits until 5 later days exist).
- Change a logged trade. If later bars give another answer, the day is noted and the first version stays.
- Score a rule whose code, files or marks were edited (exit 2). Never re-freeze: an edited rule is a new rule with a new day one.
- Drop a rule quietly. One taken out of `rules.json` still shows.

## Add a rule
New entry in `rules.json` with a `day_one` after the newest bar, its trades in `adapters.py` as a **new** function (editing an old one breaks that rule's freeze), then `odds.py`, then the desk once, then commit.

The lanes' files are byte-for-byte copies at their own paths (`research/night1228/...`): book 56b60b5f, momentum 63b29bf5, liquidity 020e85d2, methods 448b169b. `JOBS.patch` = the nightly and weekly job edits, for the lead to apply.
