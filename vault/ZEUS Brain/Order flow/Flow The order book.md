---
tags:
  - zeus/orderflow
  - flow/book
type: "flow-region"
date: "2026-12-25"
findings: 56
---

# Order flow: The order book

> [!abstract] Orders that wait: size, walls, icebergs, orders that vanish.
> 56 findings: 0 proven, 15 likely, 37 ideas, 4 no edge. 17 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| On one day, best-price imbalance entered 1 second later (our speed) did not pay | no edge | -0.07 pts at 5 s, -1.64 after costs (one day 2026-08-24) | Do not build it |
| Good forecasts from the order book are mostly not tradable | likely | chance of a correct full trade about 5-15% | Judge a flow signal by filled trades after costs, not by accuracy |
| From order book imbalance the fastest trader earns, not the fairly fast one | likely | rank of speed decides profit (simulation) | We can never win this race from a PC; leave it |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| One minute ahead, order flow forecasts of stocks are worse than guessing the average | likely | next-minute out-of-sample r2 -0.37 own flow, -0.10 all stocks (table gives no unit); authors show a profit only before costs | Same-minute fit of 65% or more is an explanation, not a trade |
| Even a trader with perfect foresight earned little by paying the spread for a 10 ms hold | likely | $62 thousand at 10 ms against $3.4 bn at 10 s, 19 stocks, all of 2008 | Hold longer: costs eat every very short trade |
| Book imbalance forecasts much better where the spread is always one tick; NQ is not such a market | likely | 20-30% better forecast with a one-tick spread, 2-6% with a wide one | Expect less from the NQ book than papers on large-tick stocks show |
| ticksstart names no CME license and passes exchange terms on to the buyer | likely | 0 licenses or sources named | Treat its rights as unproven |
| Sierra Chart keeps historical market depth for at most 180 days | likely | 180 days | Not a source for years of book |
| tickstream admits its older NQ book data is often inconsistent | likely | whole book consistent in 61-72% of checks | Do not use its old book for fill studies |
| The thicker side of the best quotes predicts the very next tick | likely | 20-30% better forecast for large-tick stocks, 2-6% for small-tick; 10 Nasdaq stocks, 2014 | NQ is small-tick and the signal lasts moments: entry timing only |
| The micro-price (book-weighted fair price) beats the mid for very short-term prices | likely | no effect size in the abstract | Could choose between limit and market order; no direction trade |
| Ten book levels explain the price move of the same moment better than the best quote alone | likely | fit improves with each level, 6 Nasdaq stocks; same moment, not a forecast | Gone before a 1-2 second trader can act |
| One minute ahead, book imbalance forecasts fail out of sample | likely | out-of-sample R2 -0.37 (own flow) and -0.10 (with other stocks) at 1 minute, unit not stated in the table; about 100 US stocks, 2017-2019 | Do not build a 1-minute direction bot on the book |
| Hidden (iceberg) orders on CME are partly predictable | likely | 9% of ES book volume was icebergs in 2011; one ES day in 2019: 4% native, 3-14% synthetic | Could confirm absorption; needs recorded depth |
| On one day, orders pulled from one side did not tell where price went in the next 5 minutes | no edge | +0.4 pts at 60 s (p 0.77), -1.4 at 300 s (p 0.66) (one day 2026-08-24) | Ignore pulling as a signal |

Back to [[ZEUS Order flow]]
