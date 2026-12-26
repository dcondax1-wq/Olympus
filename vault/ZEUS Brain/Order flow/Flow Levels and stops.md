---
tags:
  - zeus/orderflow
  - flow/levels
type: "flow-region"
date: "2026-12-25"
findings: 75
---

# Order flow: Levels and stops

> [!abstract] Prices where stops and orders sit: sweeps, highs and lows, volume at price.
> 75 findings: 6 proven, 5 likely, 37 ideas, 27 no edge. 14 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| [[Flow fact - After a sweep of a known high or low, going on or turning back is a coin\|After a sweep of a known high or low, going on or turning back is a coin flip, as at any random price.]] | proven | goes on 49.9% vs 51.2% random (2021-25); 50.8% vs 51.2% (2026) | A swept level alone gives no direction; ask for something else first. |
| [[Flow fact - After a sweep, price is back inside within 30 minutes about 80% of the\|After a sweep, price is back inside within 30 minutes about 80% of the time, at a real level and at a random price alike.]] | proven | 80.0% vs 81.2% random (2021-25); 81.1% vs 80.9% (2026) | Never count a quick return as proof that the level worked. |
| Fading every swept level lost money after costs, in 2021-25 and in 2026. | no edge | -$1.62 (2021-25) and -$7.40 (2026) a micro trade, 60-minute exit, after $2.90 costs | Do not test plain sweep fades again. |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| [[Flow fact - Heavy-volume sweeps of real levels come back a little less often than\|Heavy-volume sweeps of real levels come back a little less often than heavy-volume moves elsewhere.]] | proven | 73.2% vs 76.4% (2021-25), 75.2% vs 78.6% (2026) back in 30 min | Heavy volume through a level is no reason to fade it. |
| [[Flow fact - After running through a round hundred, NQ comes back within 30 minutes a\|After running through a round hundred, NQ comes back within 30 minutes a bit less often than elsewhere.]] | proven | 76.5% vs 79.9% (2021-25), 76.7% vs 80.4% (2026); a second control gives 2 points less in both (p 0.002, 0.02) | Do not fade a break of a round hundred just because it is round. |
| [[Flow fact - The bar that breaks a round hundred in NQ carries slightly more volume\|The bar that breaks a round hundred in NQ carries slightly more volume than at other prices.]] | proven | +3.5% (2021-25) and +3.4% (2026); first minute +10% (1m, 2026) | Fits stops waiting there, but bars cannot prove it; that takes order data |
| [[Flow fact - Sweeps of the prior day's high or low carry more volume than sweeps of\|Sweeps of the prior day's high or low carry more volume than sweeps of random prices.]] | proven | +14% (2021-25), +20% (2026), ES +11% | More trading there, but any fresh breakout has even more: not proof of a stop pool. |
| What crypto models use most is where price sits inside the last 1 to 4 hours' range, not flow | likely | 28% of the 5-minute tree model's weight; best flow input 4% | Location first, flow second |
| In 2025 round prices still held more resting orders but no longer held the price | likely | more size, no longer stay; two of five stocks leave faster | A big number in the book at a round price is not support |
| Price can jump 15-25 points in one instant, right through a stop | likely | 60-101 ticks past the stop | no stop order type removes this risk; only size does |
| After a round number breaks in FX, price runs a little further than after other prices | likely | 0.061% against 0.054% in 15 minutes, +0.7 bp | Stops do push price; the push alone barely covers our cost |
| Stops sit just past round numbers and set off runs; profit orders sit on them | likely | FX: after a round number breaks 0.061% against 0.054% in 15 minutes; bounces about 3.4 points in 100 more often | The idea behind sweep trading: ask if the run is absorbed or keeps going |
| Going with every swept level for an hour makes money. | no edge | -$3.49 (2021-25) and -$0.26 (2026) a micro trade after $2.90 costs (post hoc) | Do not test plain sweep breakouts again. |
| Buying a strong 5-minute bar at a high, or selling one at a low, has no edge: 51 in 100 over five years, 52 needed to pay costs | no edge | 50.8% continue, band 49.6 to 52.0, 1,265 sessions | No blind breakout entries at the day, prior-day or overnight high |
| Equal highs and lows hold a bigger pool of stops than one plain swing. | no edge | volume -1.7% (p 0.08) and -1.4% (p 0.48) vs single swings (post hoc) | Do not rank equal highs above any other swing. |

Back to [[ZEUS Order flow]]
