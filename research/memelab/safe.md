# The danger score, tested

**No answer yet: no coin has been watched for a full hour.**

Recorded on Dec 26 18:05 New York, paper only. Brand-new coins met on Dec 26, 2026 from 17:15 New York: Solana from RugCheck's newest list, BNB chain, Ethereum and Base from new pairs on PancakeSwap and Uniswap. Not all coins, one evening only. The weights and the pass mark were committed before the outcomes (`memelab/safe/README.md`).

Before any score: of 1819 new Solana coins looked at 4 to 5 minutes after they were made, **1516 (83%) already had under $100 in the pool**. Of the 1197 with 10 or more buys, 980 (82%) were already empty.
The test below is only about coins that still had money in them at that first look.

## After one hour (the main test)

Still running: no coin has been watched that long yet.

## After 30 minutes (side question)

| coins | n | died | share | could be (95%) |
|---|---|---|---|---|
| flagged, 50 points or more | 99 | 48 | 49% | 39% to 58% |
| not flagged | 103 | 32 | 31% | 23% to 41% |
| **all (the base rate)** | 202 | 80 | 40% | 33% to 47% |

Chance that luck alone makes a gap this big: 1.4%. Pass mark met: yes. Not looked at in time: 0 (all counted as dead, the shares are 49% flagged, 31% not flagged).

By points: 0 to 24: 0 of 3 died; 25 to 49: 32 of 100 died; 50 to 79: 38 of 55 died; 80 to 100: 10 of 44 died.

By chain: base flagged 2 of 3, not flagged 7 of 8; bsc flagged 16 of 23, not flagged 15 of 42; ethereum flagged 0 of 2, not flagged 1 of 1; solana flagged 30 of 71, not flagged 9 of 52.

One coin per maker: flagged 48 of 75, not flagged 32 of 100. Only red flag points, no doubt points: 42 of 87 against 38 of 115.

Ranking power (0.5 = coin toss, 1 = perfect): the score 0.523; on coins with a known pool the score 0.427 and simply "less money in the pool" 0.51 (n 167); on Solana the score 0.595 and RugCheck's own score 0.461 (n 123).

| $100 into each, costs in | bought | came back, average | middle one | average without the best | made money | lost 90% or more |
|---|---|---|---|---|---|---|
| no flag | 66 | $57.68 | $82.59 | $55.96 | 6 | 24 |
| flagged | 86 | $59.35 | $38.38 | $54.71 | 6 | 40 |
| all | 152 | $58.62 | $76.23 | $56.01 | 12 | 64 |

Bought at the look after the score, sold at the outcome look, costs from `memelab/costs.py` (partly estimates). Coins that died before they could be bought are not in this table. $25 and $500: see `safe.json`.

## Side test 2: does the first look hold any warning at all?

Not enough coins yet.

## Copied names

Of 2410 new Solana coins met, 1693 shared their name with another new coin met the same evening, 169 carried a famous coin's name and 0 used look-alike letters. The most copied name was used 127 times.

## What this cannot say

One Saturday evening, one or two hours, brand-new coins only. A coin that lived an hour can die the next. A flagged coin can live. A low score is not "safe", and nothing here says a coin is worth buying.
