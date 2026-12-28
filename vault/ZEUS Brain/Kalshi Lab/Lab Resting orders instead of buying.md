---
tags:
  - zeus/kalshilab
  - market/kalshi
  - proof/theoretically-valid
type: "lab-strategy"
date: "2026-12-28"
rank: 5
---

# Resting orders instead of buying

> [!abstract] Rank 5 · theoretically valid
> No edge from resting blindly: you are filled just before the price turns. Kalshi's reward money might pay for it, but no payment was ever seen.

**The idea.** Most series charge a resting order no fee, so waiting at the bid saves both the spread and the fee.

**How.** Post at the best bid and wait.

**What the test says.** Simulated behind a real queue, Nov 15 - Dec 25: -3.7c a contract (-6.8c to -0.7c), 146 fills. An older count of orders the market traded through: weather -3.1% per $1, all other kinds -5.5%.

| Number | Value |
|---|---|
| Bets | 19,454 |
| Won | 50.4% |
| Average price | 52c |
| Net per $1 after fees | -3.1% |
| Likely range | -3.6% to -2.6% |

**What kills it.** Fills come mostly just before a loss.
**Risk.** Bad fills right before the price moves.

Back to [[ZEUS Kalshi Lab]] · [[ZEUS Kalshi]]
