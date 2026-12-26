# m-guard: the red team and the rules of the house

Rules in plain words: `docs/memelab/RULES.md`. How the attacks work: `docs/memelab/RED_TEAM.md`. Numbers for the page: `guard.json`.

## Is the red team any good? (simulated, 100 made-up markets of each kind)
| planted | should | killed | let through |
|---|---|---|---|
| strong real edge | live | 0 | 100 |
| real edge of about $5.50 a trade | live | 0 | 100 |
| real edge of about $2.20 a trade | live | 20 | 80 |
| no edge | die | 100 | 0 |
| peeks one day ahead | die | 100 | 0 |
| prices that were not there | die | 100 | 0 |
| one lucky trade | die | 100 | 0 |
| everything went up | die | 94 | 6 |
| best of 40 useless rules | die | 98 | 2 |

So a "survived" is wrong a few times in 100, and a thin real edge is thrown away 1 time in 5. About 240 trades in each made-up market, fewer real trades = weaker.

## The shared cost model against today's fee pages
`rules.json` -> `cost_check` has the sources. Exchange fee 0.60% a side is **too low**: 0.80% (Kraken Pro, official) to 0.90% (Coinbase US, trade press; its own page refused us). A $100 round trip costs $1.79 to $1.99,
not $1.39. New pump.fun coins cost 1.25% a side, 2.10% inside a wallet app, not 1%. Network fees are set on the safe side.

## Kill list
None yet: waiting for m-tests.
