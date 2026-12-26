# Kalshi agency, Dec 26 2026: what ten lanes found

**In one line: no edge is proven. One idea is worth a paper test (the gold and silver clock, about $1.30 a week on $100 if its past repeats). Everything else we tried loses, is luck, or is worth cents.**
Paper only. No order was sent, no account touched. Real orders stay off.

## The ranking: honest dollars a week
Honest = the measured edge cut in half (it was picked for looking good), one contract for every $100. An idea that is not on trial counts $0. File: `ranking.json`, made by `k-cap/rank.py`.

| # | Idea | Verdict | On $100 | On $1,000 | The number behind it |
|---|---|---|---|---|---|
| 1 | Gold and silver clock | on paper test | +$0.62 | +$6.23 | Rebuilt twice from Kalshi's public trades: +21% per $1 (+1% to +41%), 71 bets of $2.50 since we found it. At the same number of contracts each bet the low end is under zero, so it is not proven. |
| 2 | US releases: betting the public nowcast | watch only | $0 | $0 | The nowcast made -0.8% per $1 (-14.4% to +12.9%) on 395 bets. The best of 40 rules (against the middle line, three days before) made +13.5% on 183 bets, less than luck reaches over 40 tries. Nothing proven. |
| 3 | Sets that must add up | watch only | $0 | $0 | One look at 12,164 events: 1 real gap on Kalshi, 5 cents on $42, gone at the next look. Gaps against Polymarket are real, but the bigger ones lock the money one to two years at about 0.5 to 2.4% a year. |
| 4 | The answer is already half public | watch only | $0 | $0 | All 275 old bets together: about +1% per $1 (-1.5% to +3.5%). The +4.4% was the newer half only. |
| 5 | Kalshi's reward money for resting orders | watch only | $0 | $0 | The formula promises a lot, but no payment was ever seen. In 35 minutes tonight on $100: about $1.85 of rewards against $1.74 lost on one fill. Counted as $0 until a 14-day paper record says otherwise. |
| 6 | Will X say Y | watch only | $0 | $0 | The best cell made +15.2c on 47 older bets, then lost 4.1c on 277 newer ones. 29 cells counted, 0 passed. Betting on the word's own past: +3.5c on 78 newer bets (-20% to +35% per $1), not proven. |
| 7 | S&P hourly markets, a minute after a quick futures move | dropped | $0 | $0 | Best of 172 rules. Frozen, then read on 70 new settle hours: lost 16.5c a contract (few days, but the rule was fixed first). |
| 8 | Calm-day favourite (temperature) | dropped | $0 | $0 | Scored again with separate code on days nobody had read: -0.3% per $1 (-10.5% to +10.2%). |
| 9 | Bitcoin and ether, minutes to a day | dropped | $0 | $0 | The last candidate made +2.2c on bitcoin and ether, then lost 1.3c a contract on three other coins. In the last minute the crowd is already right. |
| 10 | Near-certain contracts held for weeks | dropped | $0 | $0 | 98 of 98 had won before. On new markets 2 of 49 lost: -2.6% per $1 (-12.9% to +1.8%). |
| 11 | Resting orders instead of paying the ask | dropped | $0 | $0 | 146 simulated fills behind a typical real queue: -3.7c a contract (-6.8c to -0.7c). Filled at once, without waiting, the same bids made +0.9c. |

If the clock repeats its test in full it is about $1.30 a week on $100 and $13 on $1,000. The fee is 1.7c on every contract, at any size. No real money before mid-March at the earliest (about 155 paper bets).

## The gold and silver clock
- **What:** gold DOWN at 5:15 AM New York, gold UP and silver UP at 4:45 PM, 15 to 60 seconds after the open, up to 70c, held 15 minutes. About 14 bets a week.
- **Since it was found (Nov 19 - Dec 24), $2.50 a bet:** 71 bets, 65% won at 53.6c plus a 1.7c fee, +$33.81, +21% per $1, range +1% to +41% (the lead's count).
- **My own rebuild from Kalshi's raw public trades:** same dollars a bet +20% (-0.1% to +40.9%); same number of contracts a bet +16% (-4% to +37%). Borderline, so not proven.
- **Checks it passed:** 15 minutes earlier loses 4.9c (71 bets); 30 seconds late still +15%; better than the luck bar over 384 clocks (k-red).
- **Against it:** smaller than when it was found, as picked rules usually are. The price crept up about 3.6c in three weeks. Platinum, palladium and copper show nothing (+0.8%).
- **Gold at 4:45 PM made $28.26 of the $33.81.** A gap that big between three times happens by luck 20% of the time, so there is no "gold afternoon only" rule.
- "59% won of 144" is all six times ever tried, at 51.9c. The three tested times won 65% of 72 at 53.6c. The two must not be mixed.

**What changed so the test means something**
1. The paper desk now follows the tested rule. Before, its own careful sizing stopped at 50c and would have skipped more than half of the tested bets.
2. Every window goes in the ledger before its result: also the ones over 70c, with no quote or with no answer from Kalshi ("skipped"), with the result later.
3. **One stop line, set before the first bet:** stop when the record is 10 times more like luck than like a rule that wins 60%. That is 22 wins or fewer of 60, 45 of 100, 76 of 155.

| Simulated year | Old: under 58% after 60 | Old: low end under zero at 155 | The line |
|---|---|---|---|
| Kills a rule that really wins 59.3% | 81% | 86% | **13%** |
| Kills a rule that really wins 65% | 32% | 43% | **0.2%** |
| Catches a rule with no edge | 100% | 99% | **88%**, after about 233 bets, $5.55 lost on paper |

4. Two paper records cover the same windows. The Lab's desk is the test. The older cloud record (`tools/kalshi_cloud.py`, 27 bets, +$12.44) stays separate and is never added.

## What each lane found
| Lane | Tried | Result |
|---|---|---|
| Weather | 87 variants | 0 pass. Calm-day favourite: +6.5c on 305 old bets, then nothing on 175 bets from days nobody had read: -0.8c by the lane's count, -0.2c by mine (range -10% to +10%) |
| S&P / Nasdaq | 172 rules | 0 pass. The one frozen lead made +8.3c when picked and lost 16.5c on 43 new bets |
| US releases | 40 rules | Nothing proven. Best +13.5% on 183 bets, less than luck reaches over 40 tries. The price beat the public nowcasts on inflation |
| Bitcoin / ether | 68 settings | 0 pass. In the last minute the crowd is already right |
| Prices that must add up | 12,164 events, 77,175 contracts | 1 real gap: 5 cents on $42, gone at the next look. Against Polymarket: 12 real gaps, the bigger ones lock money 1 to 2 years at about 0.5 to 2.4% a year; Polymarket is closed to US users |
| Resting orders | 96 side cells, 146 simulated fills | They lose 3.7c a contract (-6.8c to -0.7c): you are filled just before the price turns. Kalshi's reward money looks large on paper but no payment was ever seen: tonight $1.85 of rewards against $1.74 lost on one fill. Watch on paper for 14 days |
| Who is badly priced, "will X say Y" | 29 cells with enough bets | 0 pass. Best cell +15.2c on 47 older bets, then -4.1c on 277 newer. A word said in 4 of 5 earlier events comes again 79% of the time, but whether the price already knows it is not settled (+3.5c on 78 newer bets, -20% to +35% per $1) |
| Bet size | 14 sizing rules | None turns a losing bet into a winner. Unproven: one contract for every $100 |
| Red team | every claim | 33 claims attacked: 14 dead, 4 wounded, 2 stand, 5 to watch. Near-certain bets died: 98 of 98 had won, then 2 of 49 lost (-2.6% per $1). Eight faults that flattered the paper record are fixed |
| Floor | the page | The agency floor at `/kalshilab/`: desks, honest dollars, stop line, next tests |

**Sets that add up, said carefully:** the engine's own scan found 0 of 14,201 events under their payout, but it ran out of time and was one look on a Saturday. The k-struct look is separate and agrees.

## What I checked myself
- The clock from raw trades, and the calm-day favourite on its unread weeks, both with my own code.
- Every bet file from weather, index, releases and crypto scored again with my own fee and day-range code: all fees agree with Kalshi's formula, and the lanes' headline numbers come out the same.
- 32 bets drawn at random from those four files against Kalshi's own records: 32 of 32 results right, 32 of 32 prices inside the ask range of the minute before and after.
- Not checked again from the source: the lanes' full bet lists. Nothing in them is claimed as an edge.

## Faults found on the way
- The old daily index file kept only strikes that ended near the close, so any older number built on it is void.
- A 95% range above zero proves little for bets over 85c: with 10 to 60 days it lights up for no reason 9% to 63% of the time.
- Kalshi settled the Nasdaq markets of Dec 8, 4 PM, on the Dec 7 number: a 92c "sure" bet paid nothing.

## Next
1. Monday Dec 28, 4:45 PM New York: first windows of the clock test. The branch must be on pc before 4:38 PM.
2. Read the stop line as bets settle, and the range once, at bet 155.
3. No new Kalshi idea gets a desk without a rule written down first and days nobody has read.
