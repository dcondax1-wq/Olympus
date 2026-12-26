# The danger score, tested

**Weak and not proven. The pass mark on the flag was NOT met after one hour (22 of 38 flagged coins died, 23 of 60 without the flag), and the ranking by points was not better than a coin toss (47% right pairs, a toss is 50%; the red team found 51% at 30 minutes). A low score never means safe.**

The red team's attack (133 coins, 30 minutes): 51% right pairs, range 37% to 68%, not better than looking at the pool size alone. One single fact, much trading for its pool, reached 74%, but it was picked after seeing the answer: it proves nothing until test 3 below. The points are not changed tonight.

Recorded on Dec 26 18:26 New York, paper only. Brand-new coins met on Dec 26, 2026 from 17:15 New York: Solana from RugCheck's newest list, BNB chain, Ethereum and Base from new pairs on PancakeSwap and Uniswap. Not all coins, one evening only. The weights and the pass mark were committed before the outcomes (`memelab/safe/README.md`).

Before any score: of 2054 new Solana coins looked at 4 to 5 minutes after they were made, **1729 (84%) already had under $100 in the pool**. Of the 1348 with 10 or more buys, 1115 (83%) were already empty.
The test below is only about coins that still had money in them at that first look.

## After one hour (the main test)

| coins | n | died | share | could be (95%) |
|---|---|---|---|---|
| flagged, 50 points or more | 38 | 22 | 58% | 42% to 72% |
| not flagged | 60 | 23 | 38% | 27% to 51% |
| **all (the base rate)** | 98 | 45 | 46% | 36% to 56% |

Chance that luck alone makes a gap this big: 6.5%. Pass mark met: **no**. Not looked at in time: 0 (all counted as dead, the shares are 58% flagged, 38% not flagged).

By points: 0 to 24: 0 of 0 died; 25 to 49: 23 of 60 died; 50 to 79: 16 of 19 died; 80 to 100: 6 of 19 died.

By chain: base flagged 1 of 1, not flagged 4 of 4; bsc flagged 9 of 15, not flagged 13 of 35; ethereum flagged 0 of 2, not flagged 1 of 1; solana flagged 12 of 20, not flagged 5 of 20.

One coin per maker: flagged 22 of 33, not flagged 23 of 59. Only red flag points, no doubt points: 20 of 35 against 25 of 63.

Ranking power (0.5 = coin toss, 1 = perfect): the score 0.467; on coins with a known pool the score 0.402 and simply "less money in the pool" 0.378 (n 86); on Solana the score 0.632 and RugCheck's own score 0.449 (n 40).

| $100 into each, costs in | bought | came back, average | middle one | average without the best | made money | lost 90% or more |
|---|---|---|---|---|---|---|
| no flag | 47 | $49.27 | $80.76 | $48.35 | 0 | 19 |
| flagged | 32 | $48.69 | $0.0 | $37.13 | 1 | 18 |
| all | 79 | $49.03 | $40.94 | $44.44 | 1 | 37 |

Bought at the look after the score, sold at the outcome look, costs from `memelab/costs.py` (partly estimates). Coins that died before they could be bought are not in this table. $25 and $500: see `safe.json`.

| single flag | coins with it | died | share | base rate |
|---|---|---|---|---|
| age | 98 | 45 | 46% | 46% |
| liq | 63 | 28 | 44% | 46% |
| copies | 26 | 11 | 42% | 46% |
| lp_locked | 14 | 7 | 50% | 46% |
| nobody_sold | 12 | 6 | 50% | 46% |
| top10 | 10 | 2 | 20% | 46% |
| top1 | 10 | 2 | 20% | 46% |
| turnover | 5 | 5 | 100% | 46% |
| mirror | 5 | 4 | 80% | 46% |
| famous_name | 3 | 0 | 0% | 46% |
| maker_rugs | 1 | 1 | 100% | 46% |
| maker_coins | 1 | 1 | 100% | 46% |
| paper | 1 | 0 | 0% | 46% |

Many flags are looked at here, so one or two will look good or bad by luck.

## After 30 minutes (side question)

| coins | n | died | share | could be (95%) |
|---|---|---|---|---|
| flagged, 50 points or more | 191 | 91 | 48% | 41% to 55% |
| not flagged | 170 | 54 | 32% | 25% to 39% |
| **all (the base rate)** | 361 | 145 | 40% | 35% to 45% |

Chance that luck alone makes a gap this big: 0.3%. Same mark met here (a side question, it does not count as a pass): yes. Not looked at in time: 0 (all counted as dead, the shares are 48% flagged, 32% not flagged).

By points: 0 to 24: 0 of 8 died; 25 to 49: 54 of 162 died; 50 to 79: 70 of 100 died; 80 to 100: 21 of 91 died.

By chain: base flagged 3 of 4, not flagged 12 of 13; bsc flagged 24 of 32, not flagged 25 of 60; ethereum flagged 0 of 2, not flagged 1 of 2; solana flagged 64 of 153, not flagged 16 of 95.

One coin per maker: flagged 91 of 133, not flagged 54 of 167. Only red flag points, no doubt points: 78 of 168 against 67 of 193.

Ranking power (0.5 = coin toss, 1 = perfect): the score 0.509; on coins with a known pool the score 0.418 and simply "less money in the pool" 0.564 (n 306); on Solana the score 0.582 and RugCheck's own score 0.448 (n 248).

| $100 into each, costs in | bought | came back, average | middle one | average without the best | made money | lost 90% or more |
|---|---|---|---|---|---|---|
| no flag | 114 | $55.45 | $77.45 | $54.27 | 12 | 44 |
| flagged | 163 | $55.74 | $40.86 | $53.29 | 8 | 72 |
| all | 277 | $55.62 | $73.46 | $54.18 | 20 | 116 |

Bought at the look after the score, sold at the outcome look, costs from `memelab/costs.py` (partly estimates). Coins that died before they could be bought are not in this table. $25 and $500: see `safe.json`.

## Traps the price page does not show

- One maker put out 6 coins of this sample: about $28,999 in each pool, about 20 buys, and no sale at all in 6 of them at the first look. 6 were flagged, 0 died within the hour. A row of copies like this is a machine, not a crowd.

## Side test 2: does the first look hold any warning at all?

One small model learned on 265 older coins, checked once on 96 newer ones: ranking power 0.692, against 0.518 for the danger score and 0.432 for "less money in the pool". Its mark was 0.65: met. What it leaned on most: traded against pool size, holders not checked, sales as a share of trades.

## Test 3: one single fact on new coins only

Much trading for its pool, written down before the first of these coins was met (from 18:19 New York).

- Main, 30 minutes on: no coin has been watched that long yet.
- Early reading, 15 minutes on (cannot pass): no coin has been watched that long yet.

## Copied names

Of 3380 new Solana coins met, 2440 shared their name with another new coin met the same evening, 225 carried a famous coin's name and 1 used look-alike letters. The most copied name was used 170 times.

## What this cannot say

One Saturday evening, one or two hours, brand-new coins only. A coin that lived an hour can die the next. A flagged coin can live. A low score is not "safe", and nothing here says a coin is worth buying.
