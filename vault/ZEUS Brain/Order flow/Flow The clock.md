---
tags:
  - zeus/orderflow
  - flow/clock
type: "flow-region"
date: "2026-12-25"
findings: 67
---

# Order flow: The clock

> [!abstract] Time of day, the open, the close, the auctions.
> 67 findings: 1 proven, 12 likely, 39 ideas, 15 no edge. 11 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| [[Flow fact - Sweeps between 09-30 and 10-30 go about three times as far as those\|Sweeps between 09:30 and 10:30 go about three times as far as those between 02:00 and 05:00.]] | proven | middle 29.5 vs 9.5 points (2026); 15.8 vs 6.0 (2021-25) | Size by the clock: the same stop in points means a different risk at the open. |
| From 11:30 to 15:00 NQ covers about a third less ground per 30 minutes than from 10:00 to 11:30; the last hour is as quiet | likely | ratio 0.71 (2021-25) and 0.63 (2026) against 10:00-11:30; 0.92 and 0.97 against 15:00-16:00 | Backs the pros' habit of stopping at midday; affects room, not direction |
| At 15:50:00 ET Nasdaq publishes the closing imbalance and QQQ jumps the way it points within one second, on 12 of 12 days | idea | 4.18 bp in 1 s | Expect a jump at 15:50:00; never chase it |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| NQ covers about a third less ground in the next 30 minutes when volume is below normal for that time of day | likely | 0.21 vs 0.30 of a day's range in both periods; only 4 to 15% less once the size of the last half hour is known, depending on the method | Shorten targets when volume is low; the size of the last half hour already says most of it |
| The last half hour followed the day in 60+ futures for decades | likely | NQ t 7.97 to 2020; only when dealers were short gamma | Dead on our own NQ data since 2021: do not trade it |
| MNQ paused 5 seconds at 16:29 ET on 2026-11-09; stops waited and filled 101 ticks away | likely | 101 ticks | one more reason to be flat by 15:55 |
| Published evidence: closing auction prices are pushed away from the last quotes, half comes back soon after the close and the rest overnight | likely | 8.1 bp average over all stocks, only 2.7 bp for large ones | The give-back is overnight, when prop accounts must be flat |
| That closing push fades: in equity futures its predictive power is gone within two days | likely | about two days | A closing push is pressure, not news |
| S&P 500 a.m. settlement prices sat above Thursday's close on monthly expiry days, 2003-2021 | likely | +18 bp, t 3.5, given back by about noon | Know why the third-Friday open can look stretched; do not trade it |
| The same paper finds a third-Friday bump in Nasdaq-100 futures | likely | +14 bp overnight, then about the same back by noon | Our 62 later expiries do not show the overnight leg |
| A 3x fund must trade 6% of its assets per 1% index move, always in the day's direction | likely | assets x move x (L x L - L) | The one forced flow we can compute free by 15:30; knowing it has not paid |
| TQQQ alone must trade about $2.2bn of Nasdaq-100 exposure per 1% move | likely | 6 x $36.62bn x 1% (assets of 2026-09-18); files match the reset direction on 13 of 15 days | About 3,900 NQ contracts at 28,000: large, but known to everyone |
| In 2011 a 1% market move forced about $1bn of leveraged fund trades, with an estimated 7 bp price push in an average large stock | likely | $1.04bn; 6.9 bp, calculated from a price impact model, not observed in the index | Flow has grown a lot since, yet our close rules still lose |
| Around 2000 prices took 5 to 60 minutes to absorb one-sided flow; now the S&P future takes about a second | likely | more than 5 and less than 60 minutes then | Old order flow books describe a market that no longer exists |
| Going with the 15:50 five-minute bar on NQ (15:55 to 16:00) earns $3.17 a MNQ and costs $2.90: nothing left | no edge | $3.17 gross, $0.27 net | Do not trade it; the effect is real-looking but the size of the cost |

Back to [[ZEUS Order flow]]
