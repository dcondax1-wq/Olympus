# Does anything make money in meme coins? What our attacks say

**Nothing we tested is proven to make money.** All 18 trading rules failed: their results cannot be told from luck, or they lose.
**Fees alone:** a price that never moves turns $100 into about $38 after 20 round trips in a $10,000 pool, about $67 on Coinbase or Kraken, about $26 on a new pump.fun coin in a wallet app.
**One plus is left on paper, not proven:** every new Ethereum coin, sold after an hour: average +$14 per $100, middle coin -$70, average could be -9 to +42 dollars. Much of it looks like operators trading with themselves (below).
Everything here is paper: recorded prices and made-up $100 buys. Real results would be worse. Not a tip.

House rules in plain words: `docs/memelab/RULES.md`. How the attacks work: `docs/memelab/RED_TEAM.md`. Numbers for the page: `guard.json`.

## Is the red team any good? (simulated, 100 made-up markets of each kind)
| planted | should | killed | let through |
|---|---|---|---|
| strong real edge | live | 0 | 100 |
| real edge that lives on rare giants | live | 83 | 17 |
| no edge | die | 100 | 0 |
| peeks one day ahead | die | 100 | 0 |
| prices that were not there | die | 100 | 0 |
| buys wrong prints | die | 98 | 2 |
| one lucky trade | die | 100 | 0 |
| everything went up | die | 95 | 5 |
| best of 40 useless rules | die | 97 | 3 |
| real edge of about $2.2 a trade | live | 22 | 78 |
| real edge of about $5.5 a trade | live | 0 | 100 |

So a "survived" is wrong a few times in 100, and a thin real edge is thrown away about 1 time in 5. About 240 trades in each made-up market; fewer real trades = weaker.
**Blind spot, known and kept:** an edge that lives on 1 giant winner in 25 is killed 8 times in 10 by "without its best 5%". A person with $100 a trade can miss that one trade, so we do not count on it.

## The shared cost model against today's fee pages
`rules.json` -> `cost_check` has the sources. The exchange fee was 0.60% a side, **too low**; since 18:00 on Dec 26 the shared model uses 0.90% (Coinbase US, trade press; its own page refused us; Kraken Pro 0.80%, official).
A $100 round trip costs $1.99, not $1.39. New pump.fun coins cost 1.25% a side, 2.10% inside a wallet app, not the model's 1%. Network fees are set on the safe side.
**Too kind for small Kraken coins:** the gap between buy and sell price was 1.1% to 5.2% on 7 small memes on Dec 26 about 18:25 New York (under 0.3% on most of the 32 we read); the model counts 0.2%.
m-tests put $100 through the order books of its 34 small Kraken memes at 18:16: the middle one cost $2.14 a round trip (their reading, one look).

## Six popular rules, written down before the run (tested, $100 a trade, 0.90% a side)
Commit 6ffa16e8 holds the rules, the results came after. Exchange-listed memes only, a list of coins that got famous, so the truth is worse. After the run two attacks got stricter (whole patterns slid
along the calendar; price jumps during a trade); no rule and no setting changed, and no verdict did.

| rule | trades | average $ | middle trade $ | answer | killed by |
|---|---|---|---|---|---|
| Jump on a coin that rose 30% or more in one day, hold 3 days | 234 | +1.94 | -7.69 | killed | costs doubled; without its best 5%; without any one week; against random entries, same coins, same holding time; weeks reshuffled |
| Buy the dip: down 30% or more in one day, hold 3 days | 66 | +9.41 | +8.07 | killed | without any one week; against random entries, same coins, same holding time; weeks reshuffled |
| Highest close in 20 days, hold 7 days | 1099 | +0.46 | -4.65 | killed | 9 of 15 attacks |
| Volume 5 times its 20-day average on an up day, hold 3 days | 374 | -1.05 | -4.92 | killed | 13 of 15 attacks |
| Buy Saturday's open, sell Monday's open | 6203 | -1.80 | -2.49 | killed | 13 of 15 attacks |
| Buy a coin on its second day on the exchange, hold 30 days | 50 | -4.63 | -41.57 | killed | 13 of 15 attacks |

The dip buyer looks best (+$9 a trade) and dies because one single week made the money.

## What is wrong in the data
- 57 wrong prints in 11 of the 29 one-price-a-day coins of m-data's store (a jump of 3 times or more, undone within two days). SAITAMA jumps ten million times in June 2022 (renumbered coin), SQUID flips
  between two prices. Our own dip rule on those 29 coins shows **$5.3 million a trade**. No test may use these coins without taking such trades out.
- Only 3 of the 79 memes are marked dead, but 68 of 79 are down 90% or more from their highest close and 23 are down 99% or more (wrong prints left out). The middle one is down 98%.
- The 'graduated' pools in the store are only coins that already sold out their launch: winners of the first round. Never call a result on them "new coins".

- The captain's SHIB row ($5.58 back from $100) is true for Coinbase only: on Sep 10, 2021 SHIB cost about 8 times more there than on Binance, for a day. Bought at the Binance price the same day it is $43.
  The other 17 rows agree with m-tests' bars (BONK $10 instead of $8, PNUT $1.31 instead of $0.85, the rest within a few cents).

- **388 of the 613 Base coins one could "buy" at 5 minutes (about 17:36 New York, m-odds still collecting) are not real.** One pool program (hook 0xbdf938149a...) opens them all. The size estimate says $170 to $200 million;
  in the three we opened only 0.2 to 7 ETH stayed in, while 10 to 100 ETH went back and forth. All 388 were worth $0 after a day, yet 19 of the 33 Base coins that made money after an hour were these, up about 2.5% each.
  Any Base result by pool size, and any "share that went up", has to be shown without them.
- 14 of the best new Ethereum coins were checked for sales: in all 14 somebody did sell within the hour (4 to 369 sales). Their own sell taxes are not in the sums.

## The danger score of m-safe, attacked (recorded, brand-new coins of one evening)
**After 60 minutes: killed.** 473 coins, 98 with an answer, 45 of them died. "Right pairs" = how often the coin that died had the higher danger than the one that lived; 50% is a coin toss.

| question | answer | numbers |
|---|---|---|
| Every coin was alive at the look it was scored on | yes | 0 of 473 coins break it |
| Better than a coin toss | no | 47% right pairs, range 36% to 60% |
| Beats the pool size alone | no | score 40%, the fact alone 38% right pairs on 86 coins, range of the difference -20 to +25 points |
| Beats the best single fact (much trading for its pool; chosen after seeing the answer, so a hard test) | no | score 40%, the fact alone 75% right pairs on 86 coins, range of the difference -51 to -17 points |
| Still works inside one chain (else it only knows which chain is worse) | no | 50% right pairs when only coins of the same chain are compared |
| Flagging as many coins by smallest pool would do worse | yes | flagged by score: 58% died against 38%; the 38 smallest pools: 39% against 62% |
| Still better than a toss when every unread coin counts as dead | no | 0 unread coins, 47% right pairs |

Checked in the raw answers too: every checker was asked within 7 seconds of the look that is scored, so nothing in the score was read after a coin died.

## Buying every brand-new coin (recorded prices, simulated $100 each; dead ones in, false pools out; births drawn by m-odds, "sold out their launch" rows from m-data's store)
| chain, when | coins | average $ | middle $ | average could be (95%) | made money | best 5% out | answer |
|---|---|---|---|---|---|---|---|
| solana, bought at 1 minute, sold after 1 hour | 28 | -94.47 | -100.00 | -100 to -86 | 4% | -100.00 | loses |
| solana, bought at 5 minutes, sold after 1 hour | 13 | -90.19 | -100.00 | -100 to -68 | 0% | -97.23 | loses |
| solana, bought at 5 minutes, sold after 1 day | 13 | -89.66 | -100.00 | -100 to -66 | 0% | -97.10 | loses |
| solana, bought at 5 minutes, sold after 7 days | 13 | -89.97 | -100.00 | -100 to -67 | 0% | -97.18 | loses |
| base, bought at 1 minute, sold after 1 hour | 242 | -59.25 | -100.00 | -84 to -24 | 7% | -91.16 | loses |
| base, bought at 5 minutes, sold after 1 hour | 228 | -75.70 | -100.00 | -87 to -61 | 7% | -89.10 | loses |
| base, bought at 5 minutes, sold after 1 day | 228 | -87.68 | -100.00 | -96 to -77 | 3% | -97.47 | loses |
| base, bought at 5 minutes, sold after 7 days | 228 | -97.46 | -100.00 | -100 to -95 | 0% | -100.00 | loses |
| ethereum, bought at 1 minute, sold after 1 hour | 419 | +22.97 | -100.00 | -11 to +72 | 26% | -31.09 | not proven |
| ethereum, bought at 5 minutes, sold after 1 hour | 344 | +14.23 | -70.23 | -9 to +42 | 33% | -22.11 | not proven |
| ethereum, bought at 5 minutes, sold after 1 day | 344 | -52.37 | -100.00 | -85 to -8 | 5% | -97.05 | loses |
| ethereum, bought at 5 minutes, sold after 7 days | 344 | -77.48 | -100.00 | -98 to -34 | 1% | -99.91 | loses |
| ethereum, plain v2 and v3 pools only, bought at 1 minute, sold after 1 hour | 208 | +62.32 | -100.00 | +24 to +111 | 38% | +7.33 | not proven |
| ethereum, plain v2 and v3 pools only, bought at 5 minutes, sold after 1 hour | 179 | +31.48 | -41.55 | +4 to +66 | 43% | -1.45 | not proven |
| ethereum, plain v2 and v3 pools only, bought at 5 minutes, sold after 1 day | 179 | -56.80 | -100.00 | -98 to +19 | 3% | -99.64 | loses |
| ethereum, plain v2 and v3 pools only, bought at 5 minutes, sold after 7 days | 179 | -61.69 | -100.00 | -100 to +22 | 1% | -99.98 | loses |
| solana, Solana coins that sold out their launch, bought 1 minute after, sold after 1 hour | 49 | -39.44 | -93.67 | -69 to +3 | 12% | -65.52 | loses |
| solana, Solana coins that sold out their launch, bought 1 minute after, sold after 1 day | 49 | -73.82 | -96.35 | -90 to -53 | 8% | -89.43 | loses |

### New Ethereum coins, sold after one hour: a plus on paper, NOT PROVEN, and much of it looks staged
- All pools, bought at 1 minute: average +$23, middle coin -$100, average could be -11 to +72 (419 coins, two samples, the second one drawn after its rules were written). At 5 minutes: average +$14, middle -$70, -9 to +42.
- Only the plain v2 and v3 pools at 1 minute: average +$62, middle -$100, +24 to +111 (208 coins). This row got through all eight usual attacks, best 5% out included. So we opened the pools.
- **What we found on the chain:** 76 programs behind 208 coins. Two programs make up 95 of the first 210 coins. We opened 6 paying pools of each, spread over the month (recorded).
  First program: 57 to 59 trades in the first hour in every pool, 34 or 35 wallets, and **33 of those wallets are in all 6 pools**. 26 of its 27 coins "pay" about $300. Second program: up to 50 wallets a pool, and in 4 of the 6 pools
  nearly every wallet (23 of 23, 40 of 50, 50 of 50, 50 of 50) was already in another pool we opened. All 12 pools were worth $0 a day later.
  That looks like one operator per program buying and selling with his own wallets. In the first program at most 3 of about 35 wallets a pool could be strangers. What happens when a stranger with $100 sells there, no price record can say.
- With copies counted as one story, the 1-in-20 bad case is -$1. Without these two programs: the other 114 make +11.08 on average, middle -100.00.
- The two programs were found after seeing the result, and 12 pools were opened: strong reason for doubt, not a proof about every coin. **Not a tip.** After one day the average is a loss everywhere.

## Kill list: lane m-tests' 12 rules, their own trades (tested, $100 a trade, 0.90% a side, luck bar for 21 tests)
**12 of 12 killed** at today's fee, 12 of 12 at the old 0.60% too, so the fee does not decide it.

| rule | trades | average $ | middle $ | best 5% out | reached by luck | killed by |
|---|---|---|---|---|---|---|
| Momentum | 553 | +1.90 | -11.14 | -10.33 | 16.2% | costs doubled, best trade out, best 5% out, one coin out, one week out, one half loses, could be luck, weeks reshuffled |
| Breakout | 500 | +0.85 | -13.00 | -10.69 | 26.6% | costs doubled, best trade out, best 5% out, one coin out, one week out, one half loses, could be luck, weeks reshuffled |
| Buy the crash | 316 | +2.80 | +1.18 | -1.29 | 2.3% | best 5% out, one week out, could be luck, weeks reshuffled |
| Dip in an uptrend | 484 | +0.14 | +0.27 | -1.75 | 8.6% | costs doubled, best trade out, best 5% out, one day later, one coin out, one week out, one half loses, could be luck, weeks reshuffled, some coins die |
| Volume burst | 825 | +0.65 | -4.50 | -4.23 | 2.7% | costs doubled, best 5% out, one coin out, one week out, could be luck, weeks reshuffled |
| Weekend | 6885 | -1.78 | -2.49 | -3.35 | 38.2% | loses after costs (12 of 15) |
| Bitcoin moves first | 1806 | -1.49 | -1.86 | -2.11 | 0.7% | loses after costs (12 of 15) |
| Only in bitcoin sunshine | 1495 | +5.48 | -6.39 | -9.13 | 1.9% | best trade out, best 5% out, one coin out, one week out, one half loses, could be luck, weeks reshuffled |
| Weekly leaders | 254 | +3.47 | -10.00 | -8.93 | 5.2% | best 5% out, could be luck, weeks reshuffled |
| Fresh listing | 76 | -0.26 | -17.81 | -18.41 | 18.4% | loses after costs (11 of 15) |
| Breakout, stop and target | 808 | -1.02 | -16.69 | -2.54 | 22.6% | loses after costs (12 of 15) |
| Breakout, trailing stop | 440 | +4.19 | -16.08 | -9.61 | 11.4% | best 5% out, could be luck, weeks reshuffled |

No rule can be told from luck after 21 tries (against buying the same coins on random days), and none survives its weeks being reshuffled or its best 5% taken out. Our averages match theirs to the cent. Results on small Kraken coins are too kind: m-tests read a middle cost of $2.14 per $100 round trip from 34 order books tonight, the model counts $0.20. Trades are the corrected ones of 18:35 (coin M sold at its last Kraken price, Saber out).
Their engine was read line by line: it decides on closed bars and fills at the next open, no look-ahead found. The trades hold up (every price lies inside its bar); the edge does not.
