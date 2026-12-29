---
tags:
  - zeus/kalshilab
  - market/kalshi
type: "part"
date: "2026-12-29"
strategies: 17
---

# Kalshi Lab

> [!warning] Paper only: real orders are off
> No proven edge yet, one good lead. Tested on 18,931 settled markets nobody here had looked at, fees in, paper only.

Last full scan: 17,107 events, 165,224 markets, 389 order books, 72 ideas priced, 0 worth a paper bet.

## Every strategy, best first

| # | Strategy | Proof | Net per $1 | Likely range | Verdict |
|---|---|---|---|---|---|
| 1 | [[Lab Gold and silver clock\|Gold and silver clock]] | historically supported | +21.0% | +1.0% to +41.0% | Best lead we have, not proven. If the test repeats, about $1.30 a week on $100 and about $13 on $1,000. We count half until it is proven. ... |
| 2 | [[Lab Sets that must add up\|Sets that must add up]] | historically supported | - | - | Real but tiny. On Dec 26 no set was under its payout after fees in 14,201 events, but that scan ran out of time and was one look on a ... |
| 3 | [[Lab The answer is already half public\|The answer is already half public]] | historically supported | +1.0% | -1.5% to +3.5% | Not proven: the range includes zero. |
| 4 | [[Lab Against the weather forecast, with resting orders\|Against the weather forecast, with resting orders]] | theoretically valid | +1.2% | -1.1% to +3.5% | Not proven: the range includes zero. The best use of weather data we found, worth recording on paper once the engine can rest orders. |
| 5 | [[Lab Resting orders instead of buying\|Resting orders instead of buying]] | theoretically valid | -3.1% | -3.6% to -2.6% | No edge from resting blindly: you are filled just before the price turns. Kalshi's reward money might pay for it, but no payment was ever ... |
| 6 | [[Lab Linked events that must agree\|Linked events that must agree]] | historically supported | - | - | Watch only: almost nothing to take. |
| 6 | [[Lab Weather forecast against the price\|Weather forecast against the price]] | speculative | -14.9% | -18.9% to -11.1% | Tested twice, loses twice. Kept only as a measuring stick. |
| 7 | [[Lab Cheap longshots cost too much\|Cheap longshots cost too much]] | theoretically valid | -0.6% | -6.7% to +4.2% | A reason never to buy longshots, not a way to earn. |
| 8 | [[Lab Near-certain contracts, held for weeks\|Near-certain contracts, held for weeks]] | speculative | -2.6% | -12.9% to +1.8% | Dead. One loss eats about 60 wins. |
| 9 | [[Lab Inflation and jobs releases\|Inflation and jobs releases]] | theoretically valid | +5.1% | -18.0% to +29.0% | Nothing proven. Not the same as proven worthless: there are few releases a year. |
| 10 | [[Lab Sportsbook consensus against Kalshi\|Sportsbook consensus against Kalshi]] | theoretically valid | - | - | Open question. Needs data we do not pay for. |
| 11 | [[Lab Watching the thermometer during the day\|Watching the thermometer during the day]] | speculative | -42.8% | - | Rejected. |
| 12 | [[Lab S&P and Nasdaq ranges against futures\|S&P and Nasdaq ranges against futures]] | speculative | -5.7% | -33.6% to +26.9% | Rejected. |
| 13 | [[Lab 15-minute crypto\|15-minute crypto]] | speculative | -9.0% | -14.0% to -4.0% | Avoid. |
| - | [[Lab Said it before\|Said it before]] | speculative | - | - |  |
| - | [[Lab S&P and Nasdaq against five years of moves\|S&P and Nasdaq against five years of moves]] | speculative | - | - | Watched, never sized. |
| - | [[Lab Calm-day favourite (temperature)\|Calm-day favourite (temperature)]] | speculative | - | - |  |

## The questions that matter

- Where is the most promising potential edge? The gold and silver clock: three 15-minute bets a weekday. Nothing else we tested is ahead.
- What evidence supports it? 71 tested windows since we found it, $2.50 a bet: 65% won at 53.6c, +$33.81, +21% per $1 after fees (range +1% to +41%). Counted at equal contracts the range includes zero (+16%, -4% to +37%), so it is not proven. Worth about $1.30 a week on $100 if it repeats.
- What evidence is missing? Our own recorded fills, and a reason. The newest 14 trading days alone still include zero (+13%, -13% to +42%), and the same clock did nothing on platinum, palladium and copper (+0.8%).
- What is the largest threat to profitability? Costs. Buying at the ask without an edge loses 4.3% in temperature markets, and prices already know the public forecasts. For the clock: others copying it.
- What can we automate immediately? Scanning, pricing with exact fees, paper bets, settling and the record. The clock needs a run at 05:12 and 16:42 ET. Live orders stay off.
- What should we avoid completely? Cheap longshots, betting the public weather forecast, 15-minute crypto, and buying 90 to 99c favourites because they usually win.
- What is the most efficient next step? Record every clock window on paper. If it truly wins 65%, about 155 bets (11 weeks) prove it.
- What would make this system scalable? Several proven edges that do not depend on each other. Today there is none proven; the clock alone takes only tens of dollars a bet.

## What surprised us

- The forecast strategy did not just fail, it lost 15% per $1: when the public forecast and the price disagree, the price is usually right.
- Temperature markets now settle on The Weather Company. It matched the National Weather Service report on 1,796 of 1,797 city-days; the miss was Houston, Dec 4 (86 paid, 88 reported).
- Small bets got cheaper: a direct member's fee is rounded to a hundredth of a cent, no longer up to a whole cent.
- A first run showed 94 "free money" moments in NFL spreads. They were our mistake (one leg's quote was hours older). With both legs read in the same hour: none.

## Where

- Page: [Kalshi Lab](https://dcondax1-wq.github.io/kalshilab/)
- Files: `docs/kalshilab/`, `kalshilab/`
- See also: [[ZEUS Kalshi]] · [[Kalshi K8]] · [[ZEUS Home]]
