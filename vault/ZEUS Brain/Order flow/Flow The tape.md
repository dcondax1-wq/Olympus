---
tags:
  - zeus/orderflow
  - flow/tape
type: "flow-region"
date: "2026-12-25"
findings: 89
---

# Order flow: The tape

> [!abstract] Trades as they happen: who is buying, who is selling (delta).
> 89 findings: 0 proven, 26 likely, 41 ideas, 22 no edge. 30 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| 5-minute delta explains the bar it happens in, not the next one | likely | r +0.47 same bar, -0.02 next bar (91 sessions) | Never trade a 5-minute bar's delta as a forecast |
| In the S&P future a burst of buying or selling is almost fully in the price within one second | likely | past returns explain about 8.7% of the next second | Do not build an entry that chases the tape at 1 to 5 seconds |
| Buy / sell flow is not shown to add anything to the same price setup without it, in any of the six best rules | likely | 0 of 6 rules pass; S10 -0.030 R (p 0.91), D08 +0.035 R (p 0.06), S05 +0.031 R (p 0.08), D09 -0.024 R (p 0.82), D04 +0.040 R (p 0.19), D03 +0.022 R (p 0.21) | Always test a flow rule against its own setup with the flow line removed |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| 13 months of free NQ trades exist (2025-09-19 to 2026-10-16) with real CME volume | likely | median day volume 100% of ours | Shortens the wait for the PC tick year |
| The free NQ trades carry no usable buy / sell side: no trade is ever at the ask | likely | 0% at or above the ask | Never compute delta from its ask column |
| A free two-month NQ trade sample (Feb-Mar 2025) matches our volume | likely | 99.8% of our volume, 45 of 46 days within 5% | Second fresh window for flow rules |
| After a big fund order ends, about a third of its push is given back by the close, more over weeks | likely | impact falls to about 2/3 of its peak the same day | Too slow and too hidden for us; explains why late chasers lose |
| Seven years of BTC and ETH futures: a model that also sees order flow predicts the next 1 to 60 minutes no better than one that sees price only | likely | rank corr -0.001 to +0.001 from flow, on top of 0.05 to 0.09 | Do not build an NQ direction model on 5-minute delta; price already carries it |
| Ordinary short moves in crypto partly reverse, in every year 2021-2026 and on both coins; after rare big shocks no reversal shows | likely | rank corr 0.048 to 0.086, right 56-59% on the strongest 10% of calls | Do not carry this to NQ's day session: fading the edge of the last hour's range shows nothing there in 2021-25 (rank corr -0.001) |
| Buying or selling that price does not show used to be faded in crypto; that signal shrank to about zero by 2026 | likely | 5-minute rank corr -0.023 in 2021, -0.002 in 2025, +0.003 in 2026 | Judge any flow idea on 2025-26 first; old flow results overstate today |
| Order size, swept price levels and the last 10 seconds of flow add almost nothing to a crypto forecast | likely | -0.001 to +0.001 rank corr; trees at 1 min +0.004, nearly all of it from 2021 | Big-lot and sweep alerts are description, not a forecast |
| Knowing who trades adds a little to a one-second forecast; the CME tape never says who | likely | r2 up 1.43 points to 12.31% for one-second returns; trader rank correlation 0.52 | Big prints with no name attached are much weaker evidence |
| 5-minute delta tells what the bar just did, not what the next bar does | likely | correlation +0.64 with its own bar, -0.02 with the next | Read delta as a description, never as a 5-minute forecast |
| On complete bars, a simple tick rule rebuilds NQ 5-minute delta close to what our PC recorded, but it follows price more than real flow | likely | correlation 0.91, same sign 82%; 17 days, and only the 70% of bars with matching volume. Link with the bar's own move: 0.77 rebuilt, 0.71 real | Fine for the size and side of flow over minutes, not for divergence or absorption: 1 bar in 5 has the wrong sign |
| tickstream sells NQ trades and quotes 2014-2026 for $117, one year for $9 | likely | 156 months | Cheapest long trade history; not needed now |

Back to [[ZEUS Order flow]]
