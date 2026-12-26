---
tags:
  - zeus/orderflow
  - flow/fills
type: "flow-region"
date: "2026-12-25"
findings: 38
---

# Order flow: Fills and costs

> [!abstract] What an order really costs us.
> 38 findings: 0 proven, 12 likely, 23 ideas, 3 no edge. 3 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| Size costs more than its share: 10 micros pay 2.6 ticks in London, 20 pay 3.7, 40 pay 5.6 (one calm day) | likely | 2.61 / 3.66 / 5.64 ticks | charge slippage by size in every test; keep size under 5-10 micros |
| A limit order at the signal price did worse than a market order | no edge | fills 92-98%, misses the runners | Keep market entries for the second bot |
| A resting target limit that is touched gets filled: 99.9-100% up to 20 micros, 98% within 1 s for 1 micro | likely | 99.9-100% | leave targets as limits at the level; no need to move them in |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| Even if crypto were as cheap as MNQ, trading the strongest 10% of model calls would only break even or lose | likely | -1.1 to +0.9 bp net a trade; none survives the luck correction | Being right 57-59% is not an edge: the wins are smaller than the losses plus cost |
| At 1 minute a third to a half of the crypto models' gain is gone if the order is 5 seconds late, and all of it after 60 seconds | likely | trees 1.34 bp at once, 0.78 at +5 s, 0.01 at +60 s | Our bots send 3 to 15 s after the signal: ignore 1-minute flow signals |
| At 5 minutes and longer, being 5 seconds late costs the crypto tree model about a fifth of its gain or less | likely | 5 min: 1.08 to 0.85 bp; 15 min: 1.47 to 1.35 bp; 60 min: 2.16 to 2.10 bp | Slow signals suit our speed, but these are too small to pay |
| When a limit order fills, price has usually just moved against it by nearly the half spread it earned | likely | about -0.45 tick after a fill, 10-year Treasury future | A limit entry is not free money: count the bad fills in every backtest |
| With real orders on Bitcoin futures, easy fills were the losing fills | likely | one second later -0.78 to -1.16 bp at the back of the queue, -0.06 bp at the front | A backtest that fills every touch lies; ask for a trade through the price |
| A simple table of cost by time of day beats clever cost models | likely | NYSE stocks 2002-12; size of saving not in the abstract | Build an NQ cost-by-clock table and use it in every test |
| Orders sent in a visible pattern pay more | likely | cost rises with how regular the slices are | If we ever split an entry, vary size and timing |
| Moving price costs the square root of your size, the same in every stock | likely | power 0.5 across all Tokyo stocks | At 1 to 40 micros our cost is the spread and fees, not our own push |
| Wide stops make commission almost free; tight stops do not | likely | median stop 86 points = 1.4 micros at $250 | Tight-stop order flow setups pay the most costs |
| In the US session these small crypto edges survive entering one minute late, so 1-5 seconds of delay is not what limits them | likely | US session, before costs: D03 +0.133, D08 +0.135, S05 +0.113 R | For slow trend rules like these, work on costs and size before speed |
| At real crypto fees none of the 24 pre-set machine learning rules made money after costs | no edge | -7.5 to -10.8 bp net a trade | Never trade a 1 to 60 minute flow model there; the 11 bp round trip is far bigger than the 0.2 to 3.5 bp gain |
| That saving also holds when we enter in the direction of the last bar, as our bots do | no edge | -0.23 ticks (p 0.64) on MNQ | keep market entries |

Back to [[ZEUS Order flow]]
