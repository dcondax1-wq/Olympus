# The danger score, tested

**Weak and not proven. The one-hour test is still running; at 30 minutes our own red team found the ranking no better than a coin toss (51% right pairs on 133 coins).**

The red team's attack (133 coins, 30 minutes): 51% right pairs, range 37% to 68%, not better than looking at the pool size alone. One single fact, much trading for its pool, reached 74%, but it was picked after seeing the answer: it proves nothing until test 3 below. The points are not changed tonight.

Recorded on Dec 26 18:18 New York, paper only. Brand-new coins met on Dec 26, 2026 from 17:15 New York: Solana from RugCheck's newest list, BNB chain, Ethereum and Base from new pairs on PancakeSwap and Uniswap. Not all coins, one evening only. The weights and the pass mark were committed before the outcomes (`memelab/safe/README.md`).

Before any score: of 2054 new Solana coins looked at 4 to 5 minutes after they were made, **1729 (84%) already had under $100 in the pool**. Of the 1348 with 10 or more buys, 1115 (83%) were already empty.
The test below is only about coins that still had money in them at that first look.

## After one hour (the main test)

Still running: no coin has been watched that long yet.

## After 30 minutes (side question)

| coins | n | died | share | could be (95%) |
|---|---|---|---|---|
| flagged, 50 points or more | 142 | 66 | 47% | 39% to 55% |
| not flagged | 141 | 45 | 32% | 25% to 40% |
| **all (the base rate)** | 283 | 111 | 39% | 34% to 45% |

Chance that luck alone makes a gap this big: 1.5%. Pass mark met: yes. Not looked at in time: 0 (all counted as dead, the shares are 47% flagged, 32% not flagged).

By points: 0 to 24: 0 of 5 died; 25 to 49: 45 of 136 died; 50 to 79: 50 of 70 died; 80 to 100: 16 of 72 died.

By chain: base flagged 2 of 3, not flagged 10 of 11; bsc flagged 20 of 28, not flagged 21 of 52; ethereum flagged 0 of 2, not flagged 1 of 2; solana flagged 44 of 109, not flagged 13 of 76.

One coin per maker: flagged 66 of 98, not flagged 45 of 138. Only red flag points, no doubt points: 55 of 123 against 56 of 160.

Ranking power (0.5 = coin toss, 1 = perfect): the score 0.504; on coins with a known pool the score 0.401 and simply "less money in the pool" 0.586 (n 235); on Solana the score 0.581 and RugCheck's own score 0.429 (n 185).

| $100 into each, costs in | bought | came back, average | middle one | average without the best | made money | lost 90% or more |
|---|---|---|---|---|---|---|
| no flag | 91 | $56.68 | $80.76 | $55.22 | 10 | 36 |
| flagged | 121 | $58.49 | $76.04 | $55.2 | 5 | 52 |
| all | 212 | $57.71 | $76.58 | $55.84 | 15 | 88 |

Bought at the look after the score, sold at the outcome look, costs from `memelab/costs.py` (partly estimates). Coins that died before they could be bought are not in this table. $25 and $500: see `safe.json`.

## Side test 2: does the first look hold any warning at all?

One small model learned on 265 older coins, checked once on 18 newer ones: ranking power 0.762, against 0.506 for the danger score and 0.512 for "less money in the pool". Its mark was 0.65: **not met**. What it leaned on most: traded against pool size, holders not checked, sales as a share of trades.

## Test 3: one single fact on new coins only

Much trading for its pool, written down before the first of these coins was met (from 18:19 New York).

- Main, 30 minutes on: no coin has been watched that long yet.
- Early reading, 15 minutes on (cannot pass): no coin has been watched that long yet.

## Copied names

Of 3033 new Solana coins met, 2169 shared their name with another new coin met the same evening, 205 carried a famous coin's name and 1 used look-alike letters. The most copied name was used 144 times.

## What this cannot say

One Saturday evening, one or two hours, brand-new coins only. A coin that lived an hour can die the next. A flagged coin can live. A low score is not "safe", and nothing here says a coin is worth buying.
