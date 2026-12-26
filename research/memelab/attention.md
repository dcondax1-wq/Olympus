# Does attention come before price, or after?

**With price or after it; we found no sign that it comes before: in the 3 days before a jump in Wikipedia views the coin had already made a big move 33% of the time (11% on any other day), and buying after the jump gave nothing we can tell from luck.**

Tested on recorded prices, paper only. Made 2026-12-26T23:13Z by `memelab/attention/`. Rules written first: commit `99bd24d7`, unchanged since: yes.
The results of lane m-tests (a volume burst rule and a fresh listing rule, both not proven) were read before these rules were written, so those two families here are a repeat with other settings, not a fresh find.

## What came first

The tie between the daily change in Wikipedia views and the coin's price move, that many days before or after. 0 = no tie, 1 = lock step. Luck alone reaches 0.031 somewhere in the table 1 time in 20.

| Price move is | Tie with up or down | older / newer half | Tie with size of move | older / newer half | Coin-days |
|---|---|---|---|---|---|
| 7 days BEFORE the views | -0.016 | 0.001 / -0.033 | -0.007 | -0.013 / -0.001 | 11,521 |
| 6 days BEFORE the views | -0.002 | -0.022 / 0.017 | -0.018 | -0.033 / -0.003 | 11,528 |
| 5 days BEFORE the views | -0.013 | -0.041 / 0.014 | -0.021 | -0.041 / -0.001 | 11,535 |
| 4 days BEFORE the views | 0.003 | 0.015 / -0.009 | -0.034 | -0.075 / 0.005 | 11,540 |
| 3 days BEFORE the views | 0.000 | 0.005 / -0.004 | -0.042 * | -0.068 / -0.016 | 11,544 |
| 2 days BEFORE the views | -0.013 | -0.017 / -0.009 | -0.081 * | -0.101 / -0.062 | 11,550 |
| 1 day BEFORE the views | 0.046 * | 0.084 / 0.008 | -0.035 * | -0.052 / -0.020 | 11,557 |
| same day (order unknown) | 0.092 * | 0.145 / 0.038 | 0.064 * | 0.076 / 0.052 | 11,563 |
| 1 day after the views | 0.011 | -0.011 / 0.033 | 0.026 | 0.041 / 0.011 | 11,554 |
| 2 days after the views | 0.006 | 0.016 / -0.004 | 0.024 | 0.026 / 0.023 | 11,546 |
| 3 days after the views | 0.003 | 0.004 / 0.002 | 0.011 | 0.010 / 0.013 | 11,538 |
| 4 days after the views | 0.010 | 0.007 / 0.013 | -0.014 | -0.015 / -0.013 | 11,528 |
| 5 days after the views | -0.001 | 0.007 / -0.009 | -0.022 | -0.012 / -0.031 | 11,517 |
| 6 days after the views | -0.010 | -0.002 / -0.017 | -0.010 | -0.008 / -0.012 | 11,509 |
| 7 days after the views | -0.009 | -0.003 / -0.014 | 0.011 | 0.024 / -0.003 | 11,502 |

`*` = outside what luck reaches, same sign in both halves (cut at 2025-01-08). The day after the views is over before the count is public.

- A move of 15% or more in the 3 days up to a view jump: **47%** of 62 jumps (54 separate weeks, 95% range 34 to 60%). On any other day: 12%.
- A move of 15% or more in the 3 days after it: **28%** of 61 jumps (53 separate weeks, 95% range 16 to 40%). On any other day: 12%.

## Buying after it, per $100, costs in ($1.99 a round trip)

| What happened | Hold | Events | Separate weeks | Net | 95% range | Any day | Bitcoin same days | Middle one | Ended up / any day | Older half | Newer half | Without best | Without best 5% | Marks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Wikipedia views jump (coin has its own page) | 1 d | 61 | 51 | +$2.11 | -$3.09 to +$7.89 | -$1.66 | -$2.48 | -$4.48 | 33% / 27% | +$5.27 (31) | -$1.15 (30) | +$0.31 | -$1.56 | 3 of 6 |
| Wikipedia views jump (coin has its own page) | 3 d | 61 | 51 | +$3.50 | -$3.85 to +$11.93 | -$1.34 | -$1.26 | -$4.37 | 36% / 33% | +$6.68 (31) | +$0.22 (30) | +$1.43 | -$1.51 | 4 of 6 |
| Wikipedia views jump (coin has its own page) | 7 d | 61 | 51 | +$3.68 | -$3.97 to +$12.33 | -$0.69 | -$0.09 | -$2.01 | 39% / 35% | +$5.33 (31) | +$1.98 (30) | +$1.30 | -$1.90 | 4 of 6 |
| The same, while the price had been quiet | 1 d | 20 | 20 | -$2.19 | -$5.55 to +$2.30 | -$1.72 | -$2.55 | -$4.09 | 25% / 26% | -$0.91 (10) | -$3.47 (10) | -$4.02 | -$4.02 | 0 of 6 |
| The same, while the price had been quiet | 3 d | 20 | 20 | -$2.79 | -$5.76 to +$0.39 | -$1.52 | -$0.12 | -$3.52 | 30% / 32% | -$0.15 (10) | -$5.42 (10) | -$3.93 | -$3.93 | 0 of 6 |
| The same, while the price had been quiet | 7 d | 20 | 20 | -$5.43 | -$9.53 to -$1.38 | -$1.12 | -$2.05 | -$2.62 | 35% / 34% | -$2.63 (10) | -$8.23 (10) | -$6.38 | -$6.38 | 0 of 6 |
| Views jump on the page of the joke or animal | 1 d | 23 | 21 | -$2.56 | -$5.05 to +$0.03 | -$1.75 | -$1.81 | -$3.35 | 26% / 29% | -$1.75 (11) | -$3.31 (12) | -$3.66 | -$3.66 | 0 of 6 |
| Views jump on the page of the joke or animal | 3 d | 23 | 21 | -$6.49 | -$9.81 to -$3.54 | -$0.94 | -$2.84 | -$5.63 | 9% / 34% | -$7.11 (11) | -$5.93 (12) | -$7.35 | -$7.35 | 0 of 6 |
| Views jump on the page of the joke or animal | 7 d | 23 | 21 | -$2.44 | -$8.36 to +$3.79 | -$0.87 | -$1.97 | -$6.08 | 17% / 34% | +$0.23 (11) | -$4.89 (12) | -$4.67 | -$4.67 | 0 of 6 |
| Volume burst | 1 d | 1291 | 226 | -$1.71 | -$2.75 to -$0.68 | -$1.77 | -$1.78 | -$3.04 | 31% / 29% | -$1.35 (647) | -$2.08 (644) | -$1.80 | -$3.47 | 1 of 6 |
| Volume burst | 3 d | 1287 | 226 | -$0.80 | -$2.96 to +$1.39 | -$1.87 | -$1.66 | -$3.71 | 35% / 34% | +$0.58 (647) | -$2.19 (640) | -$0.97 | -$3.96 | 1 of 6 |
| Volume burst | 7 d | 1284 | 225 | -$1.30 | -$3.73 to +$1.25 | -$2.11 | -$1.66 | -$5.66 | 33% / 34% | -$0.19 (647) | -$2.43 (637) | -$1.70 | -$5.85 | 1 of 6 |
| First day on an exchange | 1 d | 47 | 28 | -$5.79 | -$12.86 to +$2.24 | -$2.00 | -$1.92 | -$10.26 | 28% / 29% | +$1.46 (23) | -$12.73 (24) | -$7.83 | -$8.61 | 1 of 6 |
| First day on an exchange | 3 d | 47 | 28 | +$2.84 | -$14.57 to +$25.36 | -$2.06 | -$2.22 | -$14.32 | 30% / 34% | +$20.59 (23) | -$14.18 (24) | -$4.54 | -$7.97 | 2 of 6 |
| First day on an exchange | 7 d | 47 | 28 | -$6.46 | -$25.82 to +$17.58 | -$2.20 | -$2.56 | -$21.93 | 28% / 35% | +$15.83 (23) | -$27.82 (24) | -$13.14 | -$18.85 | 1 of 6 |

"Any day" = the same coins bought on any other day. All 6 marks are needed: enough events, above $0 after costs, both halves, whole range above $0, without its best event, beats luck.

## Luck

- 47 tests in all (15 of buying, 30 of lead or lag, 2 of shares). With no truth in any of them, about 2.4 would still look real at the usual 1-in-20 line.
- Of the 15 buying tests, 0 beat any-day buying clearly on their own (about 0.4 would by luck alone) and 0 passed all marks.
- The best one was: Wikipedia views jump (coin has its own page), 1 day. The same tests on random weeks do at least that well 42% of the time.

## What tilts this

- Only 9 of the 76 coins have a Wikipedia page of their own, and a page gets written after a coin is already famous. These are the winners of their day: results are tilted up at the start of a coin's life, and say nothing about new or unknown coins.
- 25 of the 62 view jumps are Dogecoin and 14 are SafeMoon: this is mostly the story of a few old coins.
- Exchange costs are used for every coin. SafeMoon and Chill Guy trade in pools or on small venues, where costs are higher, so their results are too good. Exchange costs are a share of the trade: the same at $25 or $500.
- The first four weeks of every page are not tested (no normal level yet). That is often when the biggest rush happened.
- $HAWK, $Libra and LGBcoin have pages and crashed, but we have no daily prices for them.
- Views count one page title in English. Google, X, TikTok and Telegram are not measured: attention may show there first.
- Listing dates are the first day in our price source, not always the coin's first day anywhere.

Paid boosts: 23 boosted coins recorded, 0 looked at again after an hour. Paid adverts on DexScreener, recorded only since 26 Dec 2026: one evening is one event, so nothing is tested yet.

## Added after the first results, to read them right

- The 3 days up to a jump include the jump day. Without it, in the 3 days that end the day before: a move of 15% or more 33% of the time, 11% on other days (gap 10 to 35 points). So price really was often first.
- On the jump day itself the coin moved 10% or more 37% of the time (9% on other days). Daily numbers cannot say which came first inside that day.
- After a jump, big moves (either way) stay more common: 28%. After days of the same coin with the same size of move but no jump: 17% (gap -1 to 24 points). That is not clear from luck, and it says rough days, not up or down.
- The minus signs in the size column at lag -3, -2, -1 mean views were FALLING back in the days after a big move: the rush dies quickly.
