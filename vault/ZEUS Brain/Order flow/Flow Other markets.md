---
tags:
  - zeus/orderflow
  - flow/cross
type: "flow-region"
date: "2026-12-25"
findings: 45
---

# Order flow: Other markets

> [!abstract] The S&P future, the big stocks, who moves first.
> 45 findings: 0 proven, 5 likely, 30 ideas, 10 no edge. 13 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| Index futures move first; stocks and ETFs follow | likely | E-mini leads price discovery | Reading stocks to trade NQ is reading the follower |
| Price races between linked markets last 5 to 10 millionths of a second and six firms win over 80% | likely | about half a tick a race | Lead and lag between ES and NQ is not ours to trade |
| After a 5-minute close, NQ does not catch up with ES in the next 1, 2 or 5 minutes | no edge | 1.3% of the gap in 1 min, p 0.39 | Drop catch-up entries on 5m bars |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| When stocks are overweight, balanced funds sell and the S&P falls the next day | likely | about 16-17 bp per standard deviation, 1997-2023; reverts within two weeks | A context fact after big stock runs |
| Flow in other stocks helps forecast a stock, only for minutes and before costs | likely | better than own flow alone, but out-of-sample R2 stays below zero (-0.10%) and fades fast | Do not expect QQQ stock flow to call NQ minutes ahead |
| ES 5m history before April 2025 is missing here | likely | ES 5m starts 2025-04-14 | Every ES check covers about 20 months only |
| At night a faint ES to NQ 5-minute lag in 2025 and early 2026 turned negative from July 2026 | no edge | p 0.081 overall, sign flips; loses after costs even in its good years | Not tradable, and an example of an effect that died |
| The gap "NQ still owes a move against ES" over 1 s or 5 s does not forecast the next 0.1 to 60 s (one day) | no edge | explains 0.01% at best, no p below 0.15 | Do not use an ES-NQ gap indicator for entries |
| Buying MNQ after an ES jump of 2+ or 4+ ticks loses at every delay from 1 ms to 5 s and every hold from 1 s to 60 s (one day) | no edge | 24 of 24 cells lose on average; 60 s holds too few to be sure | Never build an ES-triggered NQ entry |
| Big ES bars after 10:30, or big NQ bars at any hour, say nothing about the other market's next 5 minutes | no edge | 5 tests, p 0.45 to 0.98 | Ignore the other index after a large bar |
| The 60/40 rule (short NQ when stocks are overweight, long when under) fails our bar | no edge | PF 1.14; placebo side p 0.065; ES loses $1,566 | Leave it on paper |
| ES leads NQ on 5-minute bars | no edge | no lag effect in any period | Closed for 5-minute bars; at seconds it does not pay either |
| One index sweeps and the other does not (SMT) = reversal | no edge | PF 0.67 / 1.41 / 0.30 / 0.98 | Do not trade SMT |
| ES confirming the opening breakout makes it better | no edge | 2026 H1 +$3,725 without it, +$918 with it | Do not require ES to agree |
| Pairs trading NQ against ES intraday works | no edge | flat before costs at 7 trades a week | Two sets of costs kill it |

Back to [[ZEUS Order flow]]
