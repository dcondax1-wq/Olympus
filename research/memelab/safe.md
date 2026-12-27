# The danger score, tested

**Weak and not proven. The pass mark on the flag was met after one hour (57 of 117 flagged coins died, 41 of 123 without the flag), but the ranking by points was not better than a coin toss (51% right pairs, a toss is 50%; the red team found 51% at 30 minutes). A low score never means safe.**

The red team's attack (133 coins, 30 minutes): 51% right pairs, range 37% to 68%, not better than looking at the pool size alone. One single fact, much trading for its pool, reached 74%, but it was picked after seeing the answer: it proves nothing until test 3 below. The points are not changed tonight.

Recorded on Dec 26 18:43 New York, paper only. Brand-new coins met on Dec 26, 2026 from 17:15 New York: Solana from RugCheck's newest list, BNB chain, Ethereum and Base from new pairs on PancakeSwap and Uniswap. Not all coins, one evening only. The weights and the pass mark were committed before the outcomes (`memelab/safe/README.md`).

Before any score: of 2054 new Solana coins looked at 4 to 5 minutes after they were made, **1729 (84%) already had under $100 in the pool**. Of the 1348 with 10 or more buys, 1115 (83%) were already empty.
The test below is only about coins that still had money in them at that first look.

## After one hour (the main test)

| coins | n | died | share | could be (95%) |
|---|---|---|---|---|
| flagged, 50 points or more | 117 | 57 | 49% | 40% to 58% |
| not flagged | 123 | 41 | 33% | 26% to 42% |
| **all (the base rate)** | 240 | 98 | 41% | 35% to 47% |

Chance that luck alone makes a gap this big: 1.8%. Pass mark met: yes. Not looked at in time: 0 (all counted as dead, the shares are 49% flagged, 33% not flagged).

By points: 0 to 24: 0 of 5 died; 25 to 49: 41 of 118 died; 50 to 79: 41 of 59 died; 80 to 100: 16 of 58 died.

By chain: base flagged 2 of 3, not flagged 10 of 10; bsc flagged 18 of 24, not flagged 19 of 46; ethereum flagged 0 of 2, not flagged 1 of 1; solana flagged 37 of 88, not flagged 11 of 66.

One coin per maker: flagged 57 of 83, not flagged 41 of 120. Only red flag points, no doubt points: 50 of 103 against 48 of 137.

Ranking power (0.5 = coin toss, 1 = perfect): the score 0.511; on coins with a known pool the score 0.395 and simply "less money in the pool" 0.523 (n 195); on Solana the score 0.609 and RugCheck's own score 0.471 (n 154).

| $100 into each, costs in | bought | came back, average | middle one | average without the best | made money | lost 90% or more |
|---|---|---|---|---|---|---|
| no flag | 77 | $53.31 | $73.46 | $49.71 | 4 | 33 |
| flagged | 100 | $62.41 | $48.21 | $54.72 | 4 | 46 |
| all | 177 | $58.45 | $51.52 | $54.1 | 8 | 79 |

Bought at the look after the score, sold at the outcome look, costs from `memelab/costs.py` (partly estimates). Coins that died before they could be bought are not in this table. $25 and $500: see `safe.json`.

| single flag | coins with it | died | share | base rate |
|---|---|---|---|---|
| age | 240 | 98 | 41% | 41% |
| liq | 120 | 60 | 50% | 41% |
| copies | 82 | 24 | 29% | 41% |
| lp_locked | 63 | 25 | 40% | 41% |
| nobody_sold | 41 | 8 | 20% | 41% |
| top1 | 22 | 8 | 36% | 41% |
| top10 | 20 | 7 | 35% | 41% |
| turnover | 15 | 15 | 100% | 41% |
| mirror | 13 | 6 | 46% | 41% |
| maker_rugs | 8 | 6 | 75% | 41% |
| maker_coins | 8 | 6 | 75% | 41% |
| famous_name | 7 | 2 | 29% | 41% |
| insiders | 3 | 2 | 67% | 41% |
| paper | 3 | 2 | 67% | 41% |
| cannot_sell | 1 | 1 | 100% | 41% |
| sell_tax | 1 | 1 | 100% | 41% |
| mint_open | 1 | 0 | 0% | 41% |
| closed_source | 1 | 1 | 100% | 41% |

Many flags are looked at here, so one or two will look good or bad by luck.

## After 30 minutes (side question)

| coins | n | died | share | could be (95%) |
|---|---|---|---|---|
| flagged, 50 points or more | 255 | 121 | 48% | 41% to 54% |
| not flagged | 214 | 70 | 33% | 27% to 39% |
| **all (the base rate)** | 469 | 191 | 41% | 36% to 45% |

Chance that luck alone makes a gap this big: 0.1%. Same mark met here (a side question, it does not count as a pass): yes. Not looked at in time: 0 (all counted as dead, the shares are 48% flagged, 33% not flagged).

By points: 0 to 24: 0 of 10 died; 25 to 49: 70 of 204 died; 50 to 79: 92 of 129 died; 80 to 100: 29 of 126 died.

By chain: base flagged 4 of 5, not flagged 16 of 19; bsc flagged 33 of 42, not flagged 31 of 73; ethereum flagged 0 of 2, not flagged 1 of 3; solana flagged 84 of 206, not flagged 22 of 119.

One coin per maker: flagged 120 of 171, not flagged 70 of 209. Only red flag points, no doubt points: 101 of 223 against 90 of 246.

Ranking power (0.5 = coin toss, 1 = perfect): the score 0.497; on coins with a known pool the score 0.415 and simply "less money in the pool" 0.585 (n 407); on Solana the score 0.55 and RugCheck's own score 0.416 (n 325).

| $100 into each, costs in | bought | came back, average | middle one | average without the best | made money | lost 90% or more |
|---|---|---|---|---|---|---|
| no flag | 150 | $54.33 | $64.67 | $53.3 | 17 | 58 |
| flagged | 217 | $57.79 | $60.06 | $55.96 | 12 | 94 |
| all | 367 | $56.38 | $64.63 | $55.29 | 29 | 152 |

Bought at the look after the score, sold at the outcome look, costs from `memelab/costs.py` (partly estimates). Coins that died before they could be bought are not in this table. $25 and $500: see `safe.json`.

## Traps the price page does not show

- A test sale failed on 1 coin of the one-hour test at the first look; 0 of them showed a HIGHER price an hour later. On the screen a win, in the hand $0: the main test looks only at price and pool.
- One maker put out 33 coins of this sample: about $28,970 in each pool, about 20 buys, and no sale at all in 33 of them at the first look. 33 were flagged, 0 counted as died within the hour: the price just stands still. This is the main reason the highest points do not die most often. A row of copies like this is a machine, not a crowd.

## Side test 2: does the first look hold any warning at all?

One small model learned on 265 older coins, checked once on 204 newer ones: ranking power 0.754, against 0.479 for the danger score and 0.51 for "less money in the pool". Its mark was 0.65: met. What it leaned on most: traded against pool size, holders not checked, sales as a share of trades.

Same evening, same kind of coins, 30 minutes on; partial numbers were seen at 18:18 before this final count, nothing was changed after. A lead for a later test, not a tool.

## Test 3: one single fact on new coins only

Much trading for its pool, written down before the first of these coins was met (from 18:19 New York).

- Main, 30 minutes on: 61% right pairs (95% range 53% to 68%) on 223 coins, 124 died; the danger score on the same coins 44%. Pass mark not met. The 74% did not hold up: a weak hint at best. 26 coins could not be read and are left out. Scored at 19:25; tests 1 and 2 above stay as recorded at 18:43, because later coins had no one-hour look.
- Early reading, 15 minutes on (cannot pass): 56% right pairs (95% range 48% to 63%) on 227 coins, 112 died; the danger score on the same coins 43%.

## Copied names

Of 4165 new Solana coins met, 3029 shared their name with another new coin met the same evening, 261 carried a famous coin's name and 1 used look-alike letters. The most copied name was used 188 times.

## What this cannot say

One Saturday evening, one or two hours, brand-new coins only. A coin that lived an hour can die the next. A flagged coin can live. A low score is not "safe", and nothing here says a coin is worth buying.
