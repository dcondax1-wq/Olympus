# Machine search on NQ: 287,928 simple rules. Does anything beat luck?

**Answer: nothing to trade.** 0 of the 20 best rules pass. The search did find one weak, real-looking habit (NQ tends to keep going the way it is already going), but every honest way
of trading it forward made between -$185 and $158 a month at $250 a trade, with drawdowns of $1,500 to $20,000. **No yes / no card. Nothing live changes.**

Rules of the test were pushed before the first run (`PREREG.md`, commit 5ace6e25); later looks are labelled and each has its plan written before its run.
All money: $250 a trade, $1.90 a micro + 1 tick each way, flat by 15:55 ET, simulated on 5-minute bars.

## What was run
31 market states, alone, in pairs, or with one of 12 day types, x follow / fade x both / long / short x 6 time windows x 6 stop + exit pairs. 201,540 rules had the 100 trades needed to be ranked.
Picked on Nov 2021 to Mar 2025. Checked on Apr 2025 to Dec 23 2026 (NQ, and ES, whose data only starts there).

| Question | Result |
|---|---|
| What does a random rule make? | Loses $105 a month (median). 33% are positive |
| Best rule against luck, joint test (SPA) | p 0.128: **fails** the 0.05 bar set beforehand |
| Same test, longer day blocks (10 / 20 days) | p 0.030 / 0.004: passes. The test is strict: 0 false alarms on 60 luck-only markets, and none of the 60 scored as well as the real one |
| White's reality check | p 0.73 (dollar-weighted, so the wildest rules drown the rest) |
| The same search on 200 shuffled markets | luck's best score averages 3.5, the real one is 4.35; 4 of 200 did as well (p 0.025) |
| Top 20 on months never seen | **0 pass.** 15 of 20 still positive, all 20 made less than before. Only 3 hold up in all three periods and on ES (#7, #9, #17), none clears the luck bar for 20 tries |
| Base rate | 1.5% of ranked rules clear "all three periods and ES" too; 12.9% of the best 1,000 |
| Picked best on half the blocks, checked on the other half | score falls from 3.9 to 0.4 |

## The one lead, and how it died
All 20 finalists say the same thing: follow the move already under way. As a book split 20 ways it made **$185 a month** on unseen NQ and $162 on ES (picked months: $527), better than all 2,000 shuffles of the days.
A version he could really trade (one trade when 3 of the 20 agree) read **$1,043 a month** on unseen NQ (profit factor 1.42, drawdown $4,221) and $649 on ES. Then the attack:

| Attack | Result |
|---|---|
| Re-pick the 20 on past data only, trade the next half year, 9 times: the book | $90 a month, 6 of 9 positive (needed 7). **Fails** |
| Same for the one-trade version | **-$11 a month, profit factor 1.00, 4 of 9 positive, drawdown $20,193. Fails** |
| ... without its worst half year (Jul-Dec 2022, -$18,363, picked on only 157 days) | about $370 a month, still only 4 of 8 positive |
| Search 2025-26 first, check on 2021-25 | the 20 picks lose $157 a month there; 3 of 20 positive |
| Enter 5 minutes later | the one-trade version falls from $1,043 to $542 |
| Vote luck test on ES | p 0.018 (needed 0.01). **Fails** |
| Slippage 2 and 3 ticks | small harm ($1,008 / $974): costs are not what kills it |

Why it looked good: April 2025 to December 2026 was a good stretch for following the move. 2023, 2024 and early 2025 were not.

## What it means for evals and payouts
On the walk-forward days the one-trade version passes his Builder 50K ($91.80) 27.7% of the time and the 25K 28.1%. The same trades with the edge taken out: 28.1% and 28.7%. It adds nothing to passing, so nothing to the first payout.
(Closed-day money only: real odds would be a little worse.)

## The useful part: how far back to tune
Best rule picked on recent history, then traded the next half year, 7 half years from July 2023:

| Picked on | Promised a month | Delivered a month | Half years positive |
|---|---|---|---|
| last 6 months | $1,544 | **-$185** | 2 of 7 |
| last 12 months | $888 | $36 | 3 of 7 |
| last 19 months | $518 | $115 | 4 of 7 |
| everything before | $328 | $42 | 4 of 7 |

The book of 20 says the same: -$85 / $11 / $50 / $107. None is good enough to trade (bar: 6 of 7). **Six months of data is not enough to pick a strategy**, and LIT was picked on six months (2026 Jan-Jun).

Tested again with a fresh pick every month (42 months, July 2023 to December 2026), 90% range in brackets:

| Picked on | Best rule: promised -> delivered | Book of 20: promised -> delivered |
|---|---|---|
| last 6 months | $1,292 -> -$23 (-$194 to $149) | $1,158 -> **-$135** (-$202 to -$66) |
| last 12 months | $880 -> -$67 (-$265 to $141) | $803 -> -$8 (-$62 to $45) |
| last 19 months | $693 -> -$4 (-$180 to $163) | $667 -> $51 (-$15 to $116) |
| everything before | $474 -> $158 (-$68 to $443) | $552 -> $124 (**$21 to $226**) |

- **Shown:** a backtest's promise mostly disappears, whatever the look-back, and the gap is biggest after short tuning.
- **Shown for the book of 20:** six months is worse than 19 months by $186 a month ($102 to $270). **Not shown for a single best rule:** that difference is $19 and could be zero.
- The book picked on all past data is the only one whose range stays above zero. It is $124 a month from 20 rules at $12.50 each: smaller than one MNQ contract allows, so it can't be traded on his accounts.

## What this cannot say
- With 3.4 years of data the joint test finds a true $1,000 a month edge (at $250 a trade) 64% of the time and a $500 one 16% of the time. "Not found" is not "there is nothing small".
- Only simple 5-minute rules, one trade a day, no order flow, no news. ES moves with NQ, so it is a second check, not an independent one.
- Other lanes had looked at 2025-26 before, so "never seen" means never seen by this search.
- The look at the results on unseen months came first from a quick trial run (300 draws). The top 20 does not depend on the draws and nothing was changed after it.

## Watch it for free
The 20 rules are frozen in `top20.json`. `python -X utf8 tools/wave26/search_forward.py` scores them on days after 2026-12-23. Even if the $1,043 were true it would take about 485 trading days (two years) to tell. Paper only.

Re-run: `python -X utf8 tools/wave26/search_run.py` (7 min), `search_checks.py calib|gross|reverse|within|book`, `search_attack.py splits|fills|vote|voteplus|lookback|monthly`. Test: `tests/test_w26_s-search.py`.
Pictures: `research/design/wave-1226/s-search/`.
