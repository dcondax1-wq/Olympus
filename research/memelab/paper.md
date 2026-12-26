# The paper desk: does any of it work from tonight on?

**Simulated money. No real trade was made.** Started 2026-12-26 18:04 New York (the chain-read desk at 18:07). Answer today: **nothing is proven, the desk has only just begun.**

## What it does
Every night it follows a few simple rules with a simulated $1,000 each, writes each choice down before it looks at the price, waits at least a minute, then takes the price that is really there, costs in.
At most $25 a coin, 10 coins, 30% of the money in at once. Down 30% = that desk is finished.

| Desk | What it does | Why it is here |
|---|---|---|
| Buys every new coin | Ethereum coins born in the last ten minutes, sold after one hour | the only average in the research that looked like a plus |
| Every new coin, read from the chain | the same rule for every coin born after the rule was written, day and night, read back from the chain | enough coins to get an answer; kept in its own file |
| Random coin | drawn by lot from coins one to seven days old | the control |
| Cash, bitcoin | nothing, or bitcoin | the plain choices |
| Breakout with a trailing stop, Weekly leaders | listed coins, daily bars | failed the test, watched on paper |

## What the past says at $25 a coin (tested, not paper trades)
<!-- PAST -->
| Bought at | Sell tax | Coins | Average per $25 | Middle coin | 95% range of the average | Without the best 5% | Ahead |
|---|---|---|---|---|---|---|---|
| 1 min old | none | 164 | +$14.25 | -$24.50 | +$4.64 to +$26.18 | +$1.03 | 66 |
| 1 min old | 10% each way | 164 | +$6.65 | -$24.91 | -$1.17 to +$16.44 | -$4.16 | 64 |
| 5 min old | none | 142 | +$8.09 | -$8.57 | -$0.66 to +$19.88 | -$1.95 | 62 |
| 5 min old | 10% each way | 142 | +$1.59 | -$12.21 | -$5.56 to +$11.25 | -$6.63 | 57 |

The average is a plus because of a few coins; the middle coin loses. Coins from 56 separate hours of the last 38 days (m-odds' two draws from the chain, v2 and v3 pools). At $25 the network fee alone takes $6.67 a round trip.
<!-- /PAST -->

## When may anybody say "it works"?
<!-- RULE -->
- **At least 467 closed trades on one desk.** For the chain-read desk that is about 8 days (about 60 coins a day can be bought). The live desk, one look a night, would need about 1,105 nights: alone it can never settle this.
- If a 10% tax each way is the truth, the plus is so small that it takes 8,134 trades.
- About 8% of the accounts drawn from the past at that length were stopped at -30% first, even with the plus in them.
- And then only if the low end of the 95% range (redrawn by day) is above $0, the result without the best 5% is above $0, and the random-coin desk did worse. Before that the only honest words are "not proven".
<!-- /RULE -->

## First looks (recorded tonight)
<!-- FIRST -->
| Desk | Closed | Open | Could not be bought | Simulated money |
|---|---|---|---|---|
| Buys every new coin, sells after one hour | 0 | 0 | 0 | $1000.00 |
| Random coin, sells after one hour | 0 | 1 | 5 | $1000.00 |
| Holds cash | 0 | 0 | 0 | $1000.00 |
| Holds bitcoin | 0 | 1 | 0 | $980.26 |
| Breakout, trailing stop | 0 | 0 | 0 | $1000.00 |
| Weekly leaders | 0 | 0 | 0 | $1000.00 |
| Every new coin, one hour, read from the chain | 0 | 0 | 0 | $1000.00 |

State of 2026-12-26 18:07 New York. Bitcoin starts below $1,000 because buying and selling costs about 1% each way. The first new-coin results need an hour, and the next nightly run books them.
<!-- /FIRST -->

## What stays unknown
- Sell taxes and coins that cannot be sold: the desk sees the pool, not the coin's own code. The second result with a 10% tax each way is a guess at that, and a coin nobody can sell would be worth $0.
- Being traded ahead of, and what our own buy would have done to the others.
- The dollar price of ETH is the last closed hour on Coinbase, so it can be up to an hour old.
- The chain-read desk was not there at the moment. Its rule was fixed first, but a real buyer could have been slower or have failed.
