---
tags:
  - zeus/orderflow
  - flow/mind
type: "flow-region"
date: "2026-12-25"
findings: 70
---

# Order flow: The mind

> [!abstract] How an AI should read, decide and pass.
> 70 findings: 0 proven, 33 likely, 24 ideas, 13 no edge. 2 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| A quick Claude read of anonymous 5-minute order flow picks the right side 48% of the time: a coin flip | no edge | AUC 0.49 (0.44-0.54), Brier 0.2515 vs 0.2500 | Never base a trade, size or filter on Claude's footprint reading |
| The PC's year (about 265 sessions) is too short to prove any of the 23 waiting rules if the true profit factor is 1.3 | likely | best cases need 384 to 474 sessions, most 568 to 3,348 | Expect no verdict at 1.3; decide now how the year will be read |
| A control group that peeks at later highs and lows invents an edge: ours made random prices continue 54-59% of the time. | likely | false edge of about $5 a micro trade in 2021-25, gone after the fix | Check that random entries sit near 50/50 before believing any level study. |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| A small neural net learned no more than 300 simple trees or a logistic formula from the same order flow | likely | rank corr at 5 min: net 0.058, trees 0.062, logistic 0.058 | A bigger model is not the first thing to try; only one small net with one seed was tested |
| Model skill at 1 minute halved in crypto from 2021 to 2026; at 15 and 60 minutes it held up | likely | trees 1 min 0.106 to 0.049; 15 min 0.067 to 0.062; 60 min 0.047 to 0.052 | Expect the fastest patterns to die first |
| A model frozen after 2020 still kept about 90% of a fresh model's skill in 2026: the market fades it, not old age | likely | 5-minute trees: 0.050 frozen in 2020, 0.055 trained to 2025 | Monthly retraining is not a cure for a weak edge |
| Heavy-volume minutes that close with the trend continue as well without big-lot flow as with it (S10) | likely | without +0.101 R, with +0.071 R before costs | Volume and price carry it; no order flow feed needed to study this on NQ bars |
| The gate frozen into the 23 rules passes a true 1.3 rule in fewer than 2 of 100 years, so its FAIL would mean nothing | likely | 0 to 1.6%, or up to 4.3% without its 2-4 trades a week line; before the ES and neighbour checks | A fail at that old bar says little; report our newer pass bar next to it |
| In the biggest public record of funded AI traders there is no sense of direction | likely | win rate 41% vs 50% for retail; 16% of vaults profitable | Do not ask the model where price goes |
| People who day trade futures for long almost all lose too | likely | Brazil: 97% of those who lasted 300+ days lost, no learning seen (abstract only) | Losing is the normal result; passing is a skill |
| Claude extrapolates: its odds follow the last 30 minutes of price, the outcome does not | likely | correlation 0.68 with the odds, 0.03 with the outcome | Write the last move as history, never as a reason |
| Distance alone gives honest morning odds that NQ reaches yesterday's high, low or close | likely | 2021-24 table on 491 days of 2025-26: Brier 0.177 vs 0.251 for the average (29% better, 95% 24 to 35%, by day). Weak spot: 0.1 to 0.2 of a day's range away, ... | Claude starts from this table and must beat it, not a coin. The same table works for any price at that distance: it says nothing about direction or about the ... |
| Events of one day share its fate: 406 flow events are worth about 250 separate ones, and plain error bars are too narrow | likely | design effect 1.6; plain bands cover the truth 86% instead of 95% in a made-up test | Always resample whole days |
| What makes AI forecasts good: separate runs averaged, pulled to the base rate, then calibrated | likely | the full method beat the crowd price; most others only matched it | Start at the formula, halve changes, average separate reads if any |
| Models are too sure of themselves: above 90% sure they were wrong 27% of the time | likely | 5 models, 300 questions; one beat the base rate, by 0.057 Brier skill. The paper's own detail table shows more errors above 90% sure: 30% for the best model, ... | Cap odds at 90% and start from the base rate |

Back to [[ZEUS Order flow]]
