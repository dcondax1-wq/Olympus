---
tags:
  - zeus/orderflow
  - flow/options
type: "flow-region"
date: "2026-12-25"
findings: 31
---

# Order flow: Options and forced flow

> [!abstract] Dealers, gamma and funds that must trade.
> 31 findings: 0 proven, 12 likely, 10 ideas, 9 no edge. 6 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| Next to VIX and recent ranges, gamma improves the daily range forecast by only 0.3 NQ points, and made it worse in 2026 H1 and Jul-Oct | likely | mean error 93.6 -> 93.3 points a day | Use VIX plus the last 1, 5 and 22 days' range; no gamma subscription |
| VIX measures predict how big tomorrow's range is | likely | range clusters; direction does not | Use for stop and size expectations only |
| Dealer gamma did not tell which days trend and which reverse | no edge | day-type switch PF 1.5 / 0.87 / 0.92 | Do not switch style on gamma |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| The daily version of that option flow has no dates for QQQ | likely | 3,121 rows without a date | Use the 5-minute file |
| NQ's median day range is 1.99% when gamma is in its low third and 1.08% in its high third | likely | rank correlation -0.55 before VIX is taken into account | A plain-words day label: low gamma = expect wide swings; it says nothing about direction |
| Low dealer gamma yesterday means a bigger NQ day today, and it still holds with VIX and recent ranges in the model | likely | out-of-sample squared error -0.99%, p 0.0015 (Holm 0.009); worse than VIX alone in 2026 H1 and Jul-Oct | Do not add GEX to any size or stop rule: the gain is real but too small to use |
| Across 60+ futures (1974-2020) the last 30 minutes followed the day, mainly when dealers were short gamma | likely | 2,930 short-gamma vs 3,158 long-gamma days; not significant on long-gamma days | The mechanism is real in the past; our NQ years do not pay it |
| 0DTE dealer gamma was tiny next to S&P futures trading in 2023 | likely | average $170M-$670M; hedging 0.04%-0.17% of daily futures liquidity (Cboe's own data) | '0DTE gamma drove the day' is usually wrong |
| The tails are bigger: 0DTE net gamma ranged from -$5bn to +$7.7bn at 15:30 | likely | 1.3%-1.9% of futures daily volume at the extremes | Only rare late-day extremes could matter, and we cannot see them free |
| 0DTE options made the S&P slightly calmer on average, not wilder | likely | -60 annualized bp of volatility (read through a review, not the paper) | Do not blame 0DTE for NQ swings |
| Dealer hedging drives end-of-day momentum in futures | likely | published on 60+ futures | True on paper; every NQ version here lost after costs |
| Dealer gamma does not make NQ half hours follow through or give back | no edge | interaction +0.005, p 0.73; smallest visible effect 0.044 | Stop testing 'fade in positive gamma, chase in negative gamma' on daily GEX |
| When NQ crosses its 20/50/100/200-day averages it does not keep going the next session | no edge | PF 0.80; both neighbours lose; slope points the other way, p 0.12 | Ignore 'CTA trigger level' headlines as entries |
| Gamma, VIX or skew levels tell the bots when to stand aside | no edge | 0 of 40 filters; no steady sign | Do not gate the bots on option gauges |
| Last-30-minute momentum with low gamma pays on NQ | no edge | PF 0.92 / 1.18 / 1.07 / 0.61 | The closest gamma rule still loses |

Back to [[ZEUS Order flow]]
