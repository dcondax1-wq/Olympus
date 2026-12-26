---
tags:
  - zeus/orderflow
  - market/nq
type: "part"
date: "2026-12-25"
findings: 587
---

# Order flow

> [!abstract] 587 findings, 870 tests run
> 8 proven, 173 likely, 275 ideas, 131 no edge. 108 wait for data.
> We looked hard for money in order flow and did not find a trade. What it gives: what not to do, and what a fill really costs.

Start with [[Order flow - what matters most]].

## The regions

| Region | What it is | Findings | Proven | Likely | Ideas | No edge |
|---|---|---|---|---|---|---|
| [[Flow The tape\|The tape]] | Trades as they happen: who is buying, who is selling (delta). | 89 | 0 | 26 | 41 | 22 |
| [[Flow The order book\|The order book]] | Orders that wait: size, walls, icebergs, orders that vanish. | 56 | 0 | 15 | 37 | 4 |
| [[Flow Levels and stops\|Levels and stops]] | Prices where stops and orders sit: sweeps, highs and lows, volume at price. | 75 | 6 | 5 | 37 | 27 |
| [[Flow Options and forced flow\|Options and forced flow]] | Dealers, gamma and funds that must trade. | 31 | 0 | 12 | 10 | 9 |
| [[Flow The clock\|The clock]] | Time of day, the open, the close, the auctions. | 67 | 1 | 12 | 39 | 15 |
| [[Flow Other markets\|Other markets]] | The S&P future, the big stocks, who moves first. | 45 | 0 | 5 | 30 | 10 |
| [[Flow Fills and costs\|Fills and costs]] | What an order really costs us. | 38 | 0 | 12 | 23 | 3 |
| [[Flow Size and rules\|Size and rules]] | How much to risk, and the prop firm's rules. | 38 | 1 | 12 | 19 | 6 |
| [[Flow The mind\|The mind]] | How an AI should read, decide and pass. | 70 | 0 | 33 | 24 | 13 |
| [[Flow News\|News]] | Releases, the Fed, earnings. | 10 | 0 | 4 | 2 | 4 |
| [[Flow The data\|The data]] | What we have, what we miss, where to get it. | 37 | 0 | 27 | 10 | 0 |
| [[Flow The memory\|The memory]] | What was tested before, so it is not tested twice. | 31 | 0 | 10 | 3 | 18 |

## Proven facts

- [[Flow fact - After a sweep of a known high or low, going on or turning back is a coin|After a sweep of a known high or low, going on or turning back is a coin flip, as at any random price.]]
- [[Flow fact - A stop 1 tick beyond a sweep is hit within an hour about as often as one|A stop 1 tick beyond a sweep is hit within an hour about as often as one beyond any random spike.]]
- [[Flow fact - Sweeps between 09-30 and 10-30 go about three times as far as those|Sweeps between 09:30 and 10:30 go about three times as far as those between 02:00 and 05:00.]]
- [[Flow fact - After a sweep, price is back inside within 30 minutes about 80% of the|After a sweep, price is back inside within 30 minutes about 80% of the time, at a real level and at a random price alike.]]
- [[Flow fact - Heavy-volume sweeps of real levels come back a little less often than|Heavy-volume sweeps of real levels come back a little less often than heavy-volume moves elsewhere.]]
- [[Flow fact - After running through a round hundred, NQ comes back within 30 minutes a|After running through a round hundred, NQ comes back within 30 minutes a bit less often than elsewhere.]]
- [[Flow fact - The bar that breaks a round hundred in NQ carries slightly more volume|The bar that breaks a round hundred in NQ carries slightly more volume than at other prices.]]
- [[Flow fact - Sweeps of the prior day's high or low carry more volume than sweeps of|Sweeps of the prior day's high or low carry more volume than sweeps of random prices.]]

## Where

- Page: [The giant](https://dcondax1-wq.github.io/renaissance/hubs/giant.html)
- Files: `research/flowbase/`, `docs/ORDER_FLOW_BASE.md`
- See also: [[Hub Order flow]] · [[ZEUS Markets]] · [[ZEUS Lessons]] · [[ZEUS Home]]
