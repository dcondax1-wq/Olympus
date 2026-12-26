# m-guard: the red team and the rules of the house

Rules in plain words: `docs/memelab/RULES.md`. How the attacks work: `docs/memelab/RED_TEAM.md`. Numbers for the page: `guard.json`.

## Is the red team any good? (simulated, 100 made-up markets of each kind)
| planted | should | killed | let through |
|---|---|---|---|
| strong real edge | live | 0 | 100 |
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

## The shared cost model against today's fee pages
`rules.json` -> `cost_check` has the sources. Exchange fee 0.60% a side is **too low**: 0.80% (Kraken Pro, official) to 0.90% (Coinbase US, trade press; its own page refused us). A $100 round trip costs $1.79 to $1.99,
not $1.39. New pump.fun coins cost 1.25% a side, 2.10% inside a wallet app, not 1%. Network fees are set on the safe side.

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

## Kill list
None yet: waiting for m-tests.
