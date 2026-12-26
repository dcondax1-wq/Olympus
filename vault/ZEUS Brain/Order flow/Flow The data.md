---
tags:
  - zeus/orderflow
  - flow/data
type: "flow-region"
date: "2026-12-25"
findings: 37
---

# Order flow: The data

> [!abstract] What we have, what we miss, where to get it.
> 37 findings: 0 proven, 27 likely, 10 ideas, 0 no edge. 4 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| The PC holds about 160 unseen NQ flow sessions | likely | Nov 2025 to Jul 22 2026 | One step at the PC lets us throw out bad rules among the 23; it cannot prove a modest winner |
| Our 82 graded flow sessions only see effects of about 9 points or more; for one single hour 14 to 37 points | likely | smallest visible effect 8.9 points overall | Stop slicing these sessions; no hour or regime claim from them can be trusted |
| The stored NQ ticks change contract at 00:00 ET on 2026-09-11: prices jump about 299 points | likely | offset to the bar file 571.5 to 272.25 points | Regular-hours bars are clean; the 09-11 overnight low and levels carried over from 09-10 are not. Leave the day out or adjust it |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| Binance's monthly trade files for BTC and ETH futures miss some whole days and repeat others 2 to 4 times | likely | 1.0% (ETH) and 1.8% (BTC) of minutes wrong against its own minute bars | Check trade files against minute bars before trusting volume or delta |
| Free ES 1-minute bars 2016-2026 match our ES bars for 2025-26 | likely | closes within 1 tick 98-99% | Same judge for ES ideas |
| Free NQ 1-minute bars 2016-2026 exist and match our own 5m bars for 2021-26 | likely | closes within 1 tick 94-98% after removing one constant a day, volume 97-101% | Could be a fresh check of price-only rules; not approved, so not used |
| The free sample days rebuild to the exact best price 99.9% of the time, but some cancels are missing | likely | 99.93-99.96%; 11 and 225 stuck orders | remove an order the market has traded through, or minutes go blind |
| The free NQ order-level day is complete and correct | likely | 99.96% of trades at the rebuilt best price; 276 of 276 own bars same high and low; buy/sell side equal (one day 2026-08-24) | Safe to use for order book studies |
| The ticksstart ES and MNQ files share one exchange clock to about 2 microseconds, with no drift (one day) | likely | -0.03 us median, -1.7 to +1.7 us | The pair is safe for timing work on exchange time |
| The free NQ trades have holes: 61 of 278 sessions differ from our volume by over 2% | likely | 61 sessions | Drop the days listed in fresh_days.json |
| We have 91 real NQ flow sessions and every one is already used | likely | 2026-07-23 to 11-26 | They can suggest, never prove |
| of_bars5m.parquet and branch of-days hold 53 day files, not 91 sessions | likely | the 110-day store is on branch night-1215-ofdata | Use the 110-day store |
| The flow file in the main branch holds 43 full US sessions, not all 91 | likely | 43 full sessions; the rest sit on branch of-days | Load both before you quote a sample size |
| MFFU's sim accounts fill by simulator: our 36 live fills had a median slip of 0 ticks | likely | 0 ticks median | this study is the cost of a real live account |
| Cboe's free delayed option chains refused this machine | likely | HTTP 403 for NDX, SPX and QQQ on 2026-12-25 | Off limits by our rule; no workaround |

Back to [[ZEUS Order flow]]
