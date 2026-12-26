# Kalshi Lab: strategies, ranked

Written by `research/kalshilab/gen.py`. Rank = where the next hour of work pays most, not how much money it makes. Evidence levels are the brief's (0 to 5).

| # | Strategy | Level | Verdict |
|---|---|---|---|
| 1 | Gold and silver clock | 3 out-of-sample supported | Best lead we have. Paper only: the newest stretch alone still includes zero, and it fails on the sister metals. |
| 2 | Sets that must add up | 2 historically supported | Real but tiny. The scanner watches it because it costs nothing to look. |
| 3 | The answer is already half public | 2 historically supported | Third to research: the reason is good, the proof is thin. |
| 4 | Against the weather forecast, with resting orders | 1 theoretically valid | Not proven: the range includes zero. The best use of weather data we found, worth recording on paper once the engine can rest orders. |
| 5 | Resting orders instead of buying | 1 theoretically valid | No edge from resting blindly. Only useful to enter a bet that is already good. |
| 6 | Weather forecast against the price | 0 speculative | Tested twice, loses twice. Kept only as a measuring stick. |
| 7 | Cheap longshots cost too much | 1 theoretically valid | A reason never to buy longshots, not a way to earn. |
| 8 | Near-certain contracts, held for weeks | 2 historically supported | Watch only. Needs about 3,000 bets to prove. |
| 9 | Inflation and jobs releases | 1 theoretically valid | Nothing proven. |
| 10 | Sportsbook consensus against Kalshi | 1 theoretically valid | Open question. Needs data we do not pay for. |
| 11 | Watching the thermometer during the day | 0 speculative | Rejected. |
| 12 | S&P and Nasdaq ranges against futures | 0 speculative | Rejected. |
| 13 | 15-minute crypto | 0 speculative | Avoid. |

## The three we go on with
1. **Gold and silver clock, first.** The only rule still ahead on days after it was found, back in 15 minutes, and quick to disprove: about 14 bets a week.
2. **Sets that must add up.** Arithmetic, no forecast. Tiny so far, but the scanner can look at every event for free and will catch a bad day in the books.
3. **The answer is already half public.** The one idea with a clear reason (small, slow markets) and a positive newer half. It needs one collector a series.

Weather was the obvious first choice and got the most data. It lost, twice, so it is not in the three.

## 1. Gold and silver clock (`metals_clock`), level 3
- **Idea:** Gold and silver tend to drift the same way at a few fixed minutes (before the London gold auction, before the futures close), and the 15-minute markets open near 50c without pricing it.
- **What to do:** Buy gold down at 05:15 ET, gold and silver up at 16:45 ET, 20 seconds after the open, never over the highest price, hold 15 minutes.
- **Evidence:** Every tested window since we found it, Nov 19 - Dec 24, $2.50 a bet: 71 bets, 65% won at 53.6c plus a 1.7c fee, +$33.81, +21% per $1, range +1% to +41%. A second rebuild gives +20% (0% to +41%), and +16% (-4% to +37%) when every bet is the same number of contracts. Smaller than when we found it, as picked rules usually are; the price crept up about 3.6c in three weeks. Gold at 4:45 PM made $28.26 of it, but a gap that big between three times happens by luck 20% of the time, so all three stay. The same clock on platinum, palladium and copper: +0.8%.
- **Data:** Kalshi's public trades. Free.
- **Risk:** Two of the three bets share one window; a bad week is normal. **Capital:** Small, back in 15 minutes. **Scale:** Tens of dollars a bet: the first minute is thin.
- **Competition:** Copyable by anyone who sees the clock. **Difficulty:** low to build, medium to prove. **Automation:** full.
- **Fails when:** One line, set before the first bet: stop when the record is 10 times more like luck than like a 60% rule. In wins: 22 or fewer of 60, 45 or fewer of 100, 76 or fewer of 155.
- **Verdict:** Best lead we have. Paper only: the newest stretch alone still includes zero, and it fails on the sister metals.

## 2. Sets that must add up (`ladder`), level 2
- **Idea:** Each range or step is quoted alone, so a full set can briefly cost less than it must pay.
- **What to do:** Buy every leg of a set for less than its smallest payout, fees in.
- **Evidence:** Temperature ranges: 28 moments in 55,267 event-hours, usually 0.4c a set. Steps (above X against above Y): 1 in 21,049 pair-hours. Hourly quotes, so size and speed are not proven.
- **Data:** Kalshi's public order books. Free.
- **Risk:** A leg does not fill; a corrected reading. **Capital:** The whole set is paid up front. **Scale:** Cents a day at the sizes seen.
- **Competition:** Fast market makers check the same sums. **Difficulty:** low to build, low to prove. **Automation:** full.
- **Fails when:** The gap is gone before the last leg fills.
- **Verdict:** Real but tiny. On Dec 26 no set was under its payout after fees in 14,201 events, but that scan ran out of time and was one look on a Saturday, so it proves little. The scanner keeps watching because looking costs nothing.

## 3. The answer is already half public (`late_public_number`), level 2
- **Idea:** Some markets close after most of their number is out (weekly counts, weekly averages), and small traders are slow to finish the sum.
- **What to do:** Buy the late favourite at 80 to 98c when the rest cannot change it.
- **Evidence:** Study of Nov 17 in this repo: +4.4% per $1 on the newer half (+2.2% to +6.0%, 110 bets, 1 loss), but -1.3% on the older half. Not repeated tonight.
- **Data:** Public counters and Kalshi prices. Free, but one collector a series.
- **Risk:** One loss takes back 20 to 30 wins. **Capital:** Days, not minutes. **Scale:** About $3 a month at $10 a bet.
- **Competition:** Low: too small for professionals. **Difficulty:** medium to build, medium to prove. **Automation:** full.
- **Fails when:** A revision or a counting rule nobody read.
- **Verdict:** Third to research: the reason is good, the proof is thin.

## 4. Against the weather forecast, with resting orders (`fade_forecast`), level 1
- **Idea:** People bet the public forecast too hard, so the other side is a little too cheap the evening before.
- **What to do:** When the forecast makes one side look 10c+ too cheap, rest an order on the other side.
- **Evidence:** New six weeks: +1.2% (-1.1% to +3.5%), n 2,512; older part +1.1%, newer part +1.3%. Buying at the ask instead: +0.1% (-1.7% to +1.9%), n 2,922, and on Jun - Nov data that did not suggest the idea -0.1% (-2.2% to +1.8%), n 3,405.
- **Data:** Forecast guidance and Kalshi prices. Free.
- **Risk:** All cities share one weather system; fills come when the price moves against us. **Capital:** One day. **Scale:** Good: dozens of orders a day.
- **Competition:** Medium. **Difficulty:** medium to build, high to prove. **Automation:** full.
- **Fails when:** The bad fills cost more than the saved spread.
- **Verdict:** Not proven: the range includes zero. The best use of weather data we found, worth recording on paper once the engine can rest orders.

## 5. Resting orders instead of buying (`resting_orders`), level 1
- **Idea:** Most series charge a resting order no fee, so waiting at the bid saves both the spread and the fee.
- **What to do:** Post at the best bid and wait.
- **Evidence:** Counting only orders the market traded through: weather -3.1% (-3.6% to -2.6%), n 19,454; all other kinds, 24 h before the end -5.5% (-8.1% to -2.7%), n 2,667. If every touch filled: -0.4% (-1.4% to +0.7%), n 4,896. The truth is in between: you are filled when you are wrong.
- **Data:** Order book recordings, which we do not have yet.
- **Risk:** Bad fills right before the price moves. **Capital:** Money is tied up in waiting orders. **Scale:** Limited by the queue.
- **Competition:** Professional market makers. **Difficulty:** high to build, high to prove. **Automation:** full.
- **Fails when:** Fills come mostly just before a loss.
- **Verdict:** No edge from resting blindly. Only useful to enter a bet that is already good.

## 6. Weather forecast against the price (`weather_forecast`), level 0
- **Idea:** The public forecast might know more than the crowd about tomorrow's high.
- **What to do:** Buy what the forecast calls at least 5c too cheap.
- **Evidence:** New six weeks, 20 cities: -14.9% (-18.9% to -11.1%), n 4,641. The study before said -11.7%. The price forecasts better (Brier 0.079 against 0.112).
- **Data:** National Weather Service guidance and climate reports. Free.
- **Risk:** Cities share one weather system. **Capital:** Small, a day. **Scale:** Good volume.
- **Competition:** Traders already use newer models. **Difficulty:** low to build, medium to prove. **Automation:** full.
- **Fails when:** The forecast is hours old when we can use it.
- **Verdict:** Tested twice, loses twice. Kept only as a measuring stick.

## 7. Cheap longshots cost too much (`favorite_longshot`), level 1
- **Idea:** People overpay for a small chance at a big win.
- **What to do:** Sell the longshot, buy the favourite.
- **Evidence:** 24 h before the end, all kinds: buying at 5 to 10c -21.4% (-64.2% to +28.4%), n 300; at 90 to 95c -0.6% (-6.7% to +4.2%), n 214. Published studies find the same tilt, larger in older data.
- **Data:** Kalshi prices. Free.
- **Risk:** A rare loss takes back many wins. **Capital:** Capital sits for a day or more to earn 1 to 5c. **Scale:** Large.
- **Competition:** Everybody knows it. **Difficulty:** low to build, medium to prove. **Automation:** full.
- **Fails when:** The tilt is smaller than the spread and the fee.
- **Verdict:** A reason never to buy longshots, not a way to earn.

## 8. Near-certain contracts, held for weeks (`carry`), level 2
- **Idea:** Money locked for weeks wants a reward.
- **What to do:** Buy at 97 to 99c, 7 to 60 days before the end.
- **Evidence:** Study of Nov 18 in this repo: 98 of 98 won, +1.6% per $1. With no loss seen, the true loss rate could still be 3%, and 1.5% is enough to lose.
- **Data:** Kalshi prices. Free.
- **Risk:** One surprise takes back 60 wins. **Capital:** Locked for about three weeks. **Scale:** Medium.
- **Competition:** Idle cash earns interest anyway. **Difficulty:** low to build, very high to prove. **Automation:** full.
- **Fails when:** The first loss.
- **Verdict:** Watch only. Needs about 3,000 bets to prove.

## 9. Inflation and jobs releases (`econ_nowcast`), level 1
- **Idea:** A public nowcast could beat the crowd.
- **What to do:** Compare the nowcast with the ladder a day before.
- **Evidence:** 12-26: 40 rules on the inflation, jobs and growth releases. Betting the public nowcast lost 2.4% per $1 (360 bets). The best rule made +13.5% on 173 bets, less than luck alone reaches over 40 tries. On inflation the price was closer than the nowcast every time.
- **Data:** Cleveland Fed, BLS. Free.
- **Risk:** One number decides everything. **Capital:** Days. **Scale:** Large.
- **Competition:** Economists and funds. **Difficulty:** low to build, very high to prove. **Automation:** full.
- **Fails when:** 12 releases a year: decades to prove.
- **Verdict:** Nothing proven. Not the same as proven worthless: there are few releases a year.

## 10. Sportsbook consensus against Kalshi (`sports_consensus`), level 1
- **Idea:** Sharp bookmakers set better odds than a slow Kalshi book.
- **What to do:** Remove the bookmaker's margin, buy what is cheaper on Kalshi.
- **Evidence:** NOT TESTED against bookmakers: no free, permitted history of odds. Against Polymarket (Nov 17, this repo) the two almost never disagreed: 8 bets in 3 weeks.
- **Data:** A paid odds feed. We do not have one.
- **Risk:** Injury news reaches others first. **Capital:** Hours. **Scale:** The largest volume on Kalshi.
- **Competition:** Very high. **Difficulty:** high to build, high to prove. **Automation:** full.
- **Fails when:** The gap closes in seconds.
- **Verdict:** Open question. Needs data we do not pay for.

## 11. Watching the thermometer during the day (`thermometer`), level 0
- **Idea:** Once the high is reached, some ranges are dead or certain.
- **What to do:** Buy the known side before the price moves.
- **Evidence:** Studies of Nov 13 in this repo: after the reading is public the price is already at 99c; a model of the afternoon rise lost 43% per $1.
- **Data:** Station readings. Free, but minutes late.
- **Risk:** The official number can differ by a degree. **Capital:** Hours. **Scale:** Small.
- **Competition:** Bots with faster feeds. **Difficulty:** medium to build, medium to prove. **Automation:** full.
- **Fails when:** The price moves before the public reading.
- **Verdict:** Rejected.

## 12. S&P and Nasdaq ranges against futures (`index_ranges`), level 0
- **Idea:** Futures and their volatility give a fair price for every range.
- **What to do:** Buy the ranges the model calls cheap.
- **Evidence:** Study of Nov 13 in this repo: Nasdaq -5.7% per $1 (-34% to +27%), S&P -3.3% (-21% to +14%).
- **Data:** Futures bars. Have them.
- **Risk:** Jumps near the close. **Capital:** Hours. **Scale:** Medium.
- **Competition:** High. **Difficulty:** medium to build, medium to prove. **Automation:** full.
- **Fails when:** The model is no better than the price.
- **Verdict:** Rejected.

## 13. 15-minute crypto (`short_crypto`), level 0
- **Idea:** Many markets a day, so a small edge would grow fast.
- **What to do:** Copy the faster venue, or the busy hours.
- **Evidence:** Study of Nov 17 in this repo: copying another venue -9% per $1 (-14% to -4%); 854 time slices tried, 4 looked good, all 4 failed on new data.
- **Data:** Public prices. Free.
- **Risk:** All coins move together. **Capital:** Minutes. **Scale:** Huge.
- **Competition:** The fastest traders there are. **Difficulty:** high to build, medium to prove. **Automation:** full.
- **Fails when:** The fee is up to 1.75c on a 50c bet, 96 times a day.
- **Verdict:** Avoid.
