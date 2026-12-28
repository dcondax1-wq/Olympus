# Why our strategy tests keep losing, and what to build instead (2026-12-27)

Owner, 12-27 ~10 PM ET: "every time we've run strategy tests, we've lost. So think about why we're losing and how to really make the best AI trader possible."
No new strategy was tested here. This reads the tests already on file (sources in brackets). $ are per $250 risked.

## Why they lose
1. **Most rules have nothing in them.** 128 published strategies tested as written: in 2021-25 the middle one lost $3.40 a trade, 42% made money.
   14 of 127 made money in all three periods; luck alone gives about 9. Two machine searches (710,208 rules): 0 of 40 finalists passed.
   [foundry/leaderboard.json, wave26 s-search, s-search2]
2. **Direction is a coin flip, for the AI too.** The morning plan called the day's direction right 48% of the time (always guessing the usual side: 53%).
   Claude reading 240 blind charts: +$12 a trade, no better than the first-breakout rule (+$31). What CAN be called: which price level gets reached
   (70-72% right against 49-55%) and how big the day will be. [discretion/d-read, quant/x-blind]
3. **The fill eats the edge.** An ATLAS entry costs about 8 ticks more than the test charged. 2021-25: +$252 a month at test fills, -$95 at real fills.
   The gap (about $300 a month) is bigger than the expected profit ($147). [wave26 s-fillcost, s-truth]
4. **The good results are one market.** ATLAS at real fills: -$95 a month in 2021-25, +$3,025 Jan-Jun 2026 (rules were picked there), +$1,517 Jul-Dec 2026.
   NQ moved 328 points a day in 2021-25, 534 in Jan-Jun and 639 in Jul-Dec 2026. Six months cannot prove it lasts.
5. **Five accounts are one bet.** The same signal on 3-5 accounts multiplies wins and losses; it adds no edge. More than 9 in 10 evals never pay.

## What does carry over (weak, checked today)
Rules that did better in 2021-25 did a little better in Jul-Oct 2026 (rank correlation 0.33, p 0.008; 0.17 for Jan-Jun, p 0.08). The bottom fifth stayed bad
(-$52 a trade), the top fifth made +$20. So past tests are good at naming losers, poor at naming winners.

## What to build: one trader with four jobs
1. **Stop hunting chart patterns.** No new price-only rule searches; the shelf is empty and each extra try raises the bar for the rest.
2. **ATLAS only, on practice.** Signals stamped with the live price at that second, so the real fill cost is in. Real accounts stay on keep-alive.
3. **An exam written before the first trade:** 60 practice trades from the start day, average at least +0.30R ($75 per $250) after real fills.
   A dead edge passes 11 in 100 times, the Jul-Dec 2026 pace passes 90 in 100, a half-as-good edge 48 in 100. 13 to 19 trades a month (Jul-Oct and Jan-Jun 2026) = 3 to 5 months.
   Stop early at -15R. Passing gives the owner a yes/no card, never an automatic restart.
4. **Fix the fills first:** every account's order in the same second, none late. The one late order on Dec 22 moved the average from about 4 to 8 ticks.
5. **One new kind of information:** order flow from the owner's own NinjaTrader data. 23 rules are frozen, one look each. Honest odds: low
   (0 of 43 tests passed on other futures). If it fails, that door closes too.
The AI's job: execution, risk, when not to trade, honest scorekeeping. Not guessing up or down.

Limits: the 2021-25 fills are an estimate from 11 live signals; the exam odds resample ATLAS's own past trades and treat them as independent.
