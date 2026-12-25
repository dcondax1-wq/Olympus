# The 15 things that matter most (order flow study, 2026-12-25)

**In plain words:** we looked hard for money in order flow and did not find a trade. What we found saves money: which ideas are dead, what our costs really are, and what one
year of our own data can and cannot tell us. **Nothing here changes LIT or ATLAS. Trading stays off.** Steps marked "owner" need a yes or his hands; the rest is Claude's work, on paper.

| # | What we learned | What it means in $ | Next step |
|---|---|---|---|
| 1 | **Order flow explains the bar it happens in, not the next one by enough to pay.** In crypto none of the six best flow rules beat the same setup without the flow line. | A normal burst of buying moves price about $2.70 a micro (an S&P futures study turned into NQ prices, not measured on NQ); a round trip costs about $2.90. | Standard from now on: every flow rule must beat its own setup with the flow line removed. |
| 2 | **A swept high or low is no better than a random price.** Price is back inside within 30 minutes 80 to 81% of the time at both; after that it is a coin flip. | Per micro trade. Fading every sweep: 2021-25 -$1.62, 2026 -$7.40. Following it: 2021-25 -$3.49, 2026 -$0.26. | No more plain sweep tests. "It came back fast" is not a reason to enter. |
| 3 | **A stop 1 tick beyond the sweep is not protected by the level.** In blind sweep fades (not LIT's own trades) it was hit within the hour about 65% of the time in 2026, the same as at a random spike. One more ATR of room makes that 39%. | About $52 more risk per micro on each trade for that room. It buys fewer stop-outs, not an edge. | Nothing changes on LIT. Any other stop goes through the full proof first. |
| 4 | **LIT's best and worst trades look the same in the 12 traits we checked before entry.** None held in both periods. | No new filter, so no trades given up for nothing. | Stop looking for LIT filters in these 12 traits. |
| 5 | **Our tests are a little too kind on costs,** mostly on stops in fast minutes. | Real trading would make roughly $90 to $165 a month less than the tests show on LIT (5 micros), $25 to $95 less on ATLAS (3). Not a new bill; one calm day measured. | Record bid and ask at each of our own fills (bot code: the lead decides). |
| 6 | **Bigger orders cost more than their share.** One calm day, London, entry orders, ticks per fill: 1.5 for 1-2 micros, 2 for 5, 2.6 for 10, 3.7 for 20, 5.6 for 40. | Estimate: going from 5 to 10 micros multiplies LIT's hidden cost about 3 times, $110 to $145 a month more. | Grow by accounts, not by order size, above 10 micros. Charge this table in tests once more days confirm it. |
| 7 | **Keep market entries.** Limit orders fill 92 to 98% of the time, and the few they miss are the runners. | On ATLAS's test trades limits were $224 to $383 a month worse in Jan-Jun and even at best later. | None. Rejected, do not retest. |
| 8 | **One year of our own ticks cannot prove a modest rule.** A true profit factor of 1.3 needs 384 sessions or more; we have about 265. If every rule were worthless, one or two would still look good. | Protects the eval fees ($91.80 a Builder 50K) from a lucky year. | Use the year to throw rules out: a daily rule that ends under about 1.05 is dropped (that loses a good one about 1 time in 20). S10, S11, D08 and D09 trade too rarely for any verdict. A good year earns paper trading only. |
| 9 | **The PC holds about 160 NQ sessions nobody has looked at.** The best data we can get, and free. | $0. It kills bad rules before they meet an eval. | Owner, at the PC: finish the data export that is already on his list. |
| 10 | **Free order book history may be running out.** NinjaTrader's Market Replay is said to keep about 90 days (not confirmed). | $0. A paid five-year set costs $300 now and $1,199 later; not worth it for us. | Owner, at the PC: the clicks are at the top of `DATA_IDEAS.md`. |
| 11 | **Buy nothing.** No book signal paid its costs on the one day we could test, and dealer gamma improves the daily range forecast by 0.3 points. | Avoids $300 for the book, $199 a month for a data plan, and any gamma subscription. We pay none of these today. | VIX plus recent ranges does the job. |
| 12 | **Claude cannot read the tape.** Right side 48% of 600 blind cases, in quick reads. Seeing order flow or a written guide did not help. | Its boldest NQ calls made about -$30 a trade on 1 micro (60 trades, so not a proven loss). | Claude tests and checks. It never picks a trade, a size or a filter from a chart or footprint. |
| 13 | **OPEN** | | |
| 14 | **Room to move depends on the clock.** 11:30 to 15:00 covers about a third less ground than 10:00 to 11:30. At 10:00 a 20-point stop is touched by plain noise more than 8 times in 10. | For trades read from a chart (not LIT's or ATLAS's stop): twice the normal bar at 10:00 is about $384 a micro, so $250 of risk does not fit even one. | Size from the stop, never the stop from the size. |
| 15 | **Closed on NQ:** fading the first touch of yesterday's high or low, ES bars leading NQ, SMT, gamma as a trend or fade switch, following the closing push. Fading heavy flow lost in crypto (all 7 kinds); its NQ versions still run once with the 23, expect nothing. | The prior-day fade alone lost about $140 a month per micro over 591 trades. | All in `docs/TESTED_AND_REJECTED.md`, so nobody pays to test them twice. |

## What would change our mind
The 23 written-down rules stay frozen and run once on the PC's year, each beside its own no-flow twin (first check each twin with a meaningless label: it was tilted against S10 in crypto). None gets a head start: the crypto lab was asked to pick favourites and picked none.

## How sure are we
- Crypto, China and stock results teach method. They are never an NQ result.
- The cost numbers come from one or two calm days. The order book results come from one day.
- The 91 NQ flow sessions were used before, so nothing found on them can count as proof.
- A second session checked every lane, not every claim. Not checked: the two big-trade rules in crypto (S10, D04), the limit order numbers behind line 7, 12 papers that would not open. Full list: "Not checked" in `SKEPTIC.md`.
