# Does anything make money in meme coins? What our attacks say

**No. Nothing we tested makes money you could count on.** All 18 trading rules failed, and so did buying new coins blind.
Fees alone hurt: $100 in and out 20 times in a small pool leaves $38, even if the price never moves.
The best looking trick, buying every new Ethereum coin and selling after an hour, wins on paper only because of a few giants; the middle buyer has $43 left of $100.
Everything here is paper: old prices and made-up $100 buys. No real money, no advice to buy.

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
**After 30 minutes: killed.** 415 coins, 133 with an answer, 59 of them died. "Right pairs" = how often the coin that died had the higher danger than the one that lived; 50% is a coin toss.

| question | answer | numbers |
|---|---|---|
| Every coin was alive at the look it was scored on | yes | 0 of 133 coins break it |
| Better than a coin toss | no | 51% right pairs, range 37% to 68% |
| Beats the pool size alone | no | score 46%, the fact alone 51% right pairs on 118 coins, range of the difference -30 to +24 points |
| Beats the best single fact (much trading for its pool; chosen after seeing the answer, so a hard test) | no | score 46%, the fact alone 74% right pairs on 118 coins, range of the difference -48 to -4 points |
| Still works inside one chain (else it only knows which chain is worse) | no | 54% right pairs when only coins of the same chain are compared |
| Flagging as many coins by smallest pool would do worse | yes | flagged by score: 54% died against 35%; the 65 smallest pools: 42% against 60% |
| Still better than a toss when every unread coin counts as dead | yes | 0 unread coins, 51% right pairs |

Checked in the raw answers too: every checker was asked within 7 seconds of the look that is scored, so nothing in the score was read after a coin died.

## Buying every brand-new coin (recorded prices, simulated $100 each; dead ones in, the false pools out; births drawn by m-odds, the 'sold out their launch' rows from m-data's store)
| chain, when | coins | average $ | middle $ | made money | best 5% out | answer |
|---|---|---|---|---|---|---|
| base, bought at 1 minute, sold after 1 hour | 247 | -60.07 | -100.00 | 6% | -91.35 | killed |
| base, bought at 5 minutes, sold after 1 hour | 232 | -76.11 | -100.00 | 6% | -89.30 | killed |
| base, bought at 5 minutes, sold after 1 day | 232 | -87.90 | -100.00 | 3% | -97.52 | killed |
| base, bought at 5 minutes, sold after 7 days | 232 | -97.51 | -100.00 | 0% | -100.00 | killed |
| ethereum, bought at 1 minute, sold after 1 hour | 163 | +42.56 | -100.00 | 26% | -37.87 | killed |
| ethereum, bought at 5 minutes, sold after 1 hour | 139 | +33.15 | -57.04 | 32% | -18.77 | killed |
| ethereum, bought at 5 minutes, sold after 1 day | 139 | -12.76 | -100.00 | 8% | -92.31 | killed |
| ethereum, bought at 5 minutes, sold after 7 days | 139 | -47.52 | -100.00 | 1% | -98.73 | killed |
| solana, Solana coins that sold out their launch, bought 1 minute after, sold after 1 hour | 49 | -39.44 | -93.67 | 12% | -65.52 | killed |
| solana, Solana coins that sold out their launch, bought 1 minute after, sold after 1 day | 49 | -73.82 | -96.35 | 8% | -89.43 | killed |

**The trap to know:** on Ethereum the average coin bought minutes after birth shows a big gain after one hour. Take out the best 1 in 20 and it is a loss; the middle coin loses more than half.
After a day the average is gone too. The average is made by a few giants nobody can pick, and sell taxes and being traded ahead of are not even in it.

## Kill list: lane m-tests' 12 rules, their own trades (tested, $100 a trade, 0.90% a side, luck bar for 21 tests)
**12 of 12 killed** at today's fee, 12 of 12 at the old 0.60% too, so the fee does not decide it.

| rule | trades | average $ | middle $ | best 5% out | luck does as well | killed by |
|---|---|---|---|---|---|---|
| Momentum | 554 | +1.86 | -11.16 | -10.34 | 16.4% | costs doubled, best trade out, best 5% out, one coin out, one week out, one half loses, could be luck, weeks reshuffled |
| Breakout | 500 | +0.76 | -13.00 | -10.78 | 27.8% | costs doubled, best trade out, best 5% out, one coin out, one week out, one half loses, could be luck, weeks reshuffled, some coins die |
| Buy the crash | 316 | +2.62 | +1.18 | -1.48 | 2.4% | best 5% out, one week out, could be luck, weeks reshuffled |
| Dip in an uptrend | 484 | +0.14 | +0.27 | -1.75 | 8.6% | costs doubled, best trade out, best 5% out, one day later, one coin out, one week out, one half loses, could be luck, weeks reshuffled, some coins die |
| Volume burst | 825 | +0.65 | -4.50 | -4.23 | 2.7% | costs doubled, best 5% out, one coin out, one week out, could be luck, weeks reshuffled |
| Weekend | 6895 | -1.79 | -2.49 | -3.35 | 38.6% | loses after costs (12 of 15) |
| Bitcoin moves first | 1806 | -1.49 | -1.86 | -2.11 | 0.7% | loses after costs (12 of 15) |
| Only in bitcoin sunshine | 1500 | +5.35 | -6.41 | -9.21 | 1.8% | best trade out, best 5% out, one coin out, one week out, one half loses, could be luck, weeks reshuffled |
| Weekly leaders | 254 | +3.43 | -10.15 | -8.97 | 5.2% | best 5% out, could be luck, weeks reshuffled |
| Fresh listing | 76 | -0.26 | -17.81 | -18.41 | 18.4% | loses after costs (11 of 15) |
| Breakout, stop and target | 808 | -1.02 | -16.69 | -2.54 | 22.6% | loses after costs (12 of 15) |
| Breakout, trailing stop | 440 | +4.19 | -16.08 | -9.61 | 11.4% | best 5% out, could be luck, weeks reshuffled |

No rule beats buying the same coins on random days by more than luck explains after 21 tries, and none survives its weeks being reshuffled or its best 5% taken out. At the old fee our averages match theirs to the cent.
Their engine was read line by line: it decides on closed bars and fills at the next open, no look-ahead found. The trades hold up (every price lies inside its bar); the edge does not.
