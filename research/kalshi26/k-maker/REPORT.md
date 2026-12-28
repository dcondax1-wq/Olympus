# k-maker: resting orders on Kalshi (2026-12-26, paper only)

**Plain answer.** Waiting in the queue instead of paying the ask does not make money by itself: the fills come when the price is about to move against you.
Kalshi's reward money is the only thing that can pay for it. On paper it looks large for a very small account, but it is NOT proven, and in tonight's 35 minutes one bad fill ate the rewards.

## 1. Ordinary resting orders: no
| what | result |
|---|---|
| Orders simulated | 336 orders of 10 contracts in 117 markets, Nov 15 - Dec 25, fills only from real public trades behind a typical real queue |
| Bids at the best price (226) | 65% filled within the hour, half of those in under a minute. Held to the result: **-3.7c a contract** (range -6.8 to -0.7, n 146) |
| Same bids if everybody got filled at once (placebo) | +0.9c. The difference, about 4.6c, is the price of being picked off |
| Price after a fill | 1 minute -1.8c, 5 minutes -1.2c, 30 minutes -2.6c |
| One tick better, first in line (110) | 70% filled, -2.7c (range -5.9 to +0.4); selling after 30 minutes -4.2c |
| Selling long shots (NO bid at 80c or more) | 13 fills only: -7c, range -24 to +11. Too few to say anything |
| Queue shorter or longer (x0.25, x4, only trades through the price) | -3.0c, -4.4c, -3.7c: never positive |
| Side cells (category x price x side) | 96 allowed, none positive in the first half with 20 fills: nothing carried, nothing picked |
| Whole exchange, average resting side (17,896 trades, 41 days) | +0.5c a contract, range -2.8 to +3.5: no provable gain even for the average resting side, professionals included |

## 2. The rewards
- Live from the public endpoint: **8,412 markets pay about $177,000 a day together**, half to each side of the book, shared by size near the best price.
- **New rules filed with the CFTC on 2026-12-15, in force on or after Dec 31:** the program runs to **June 1, 2027** (our notes said it ends Jan 1), pays every day, from **1 cent** (it was $1 per program).
- Our main rule (`crowd`): only at prices where at least 1,000 contracts of others already rest, at most 10% of the money in one market. Orders frozen 18:03 ET from 800 books (out of 4,084 reward markets we could list), looked at 12 more times (the first 4 looks missed some markets).

| | $100 | $1,000 | $100, 150 random markets | $1,000, 150 random markets |
|---|---|---|---|---|
| Promised a day, before fills | $64 | $257 | $16 | $68 |
| Same orders 35 minutes later | $90 | $282 | $14 | $81 |
| Without its 3 best markets | $32 | $162 | $7 | $36 |
| Fills a day in the 3 days before, every filled contract a total loss | $0, $10, $0 | $12, $37, $7 | $7, $0, $0 | $14, $0, $0 |
| If every order fills worthless at the very end of its program | +$28 | -$481 | -$51 | -$776 |

- **Tonight's own score, $100: about $1.85 of rewards earned against $1.74 lost on one fill = nothing**, in 35 minutes, and 2 of its 14 markets were not checked. That is one fill, so it proves neither side.
- Nearly all of it is 1-cent bids ($95 of the $100). They pay well because almost nobody bothers, and one filled 1-cent bid of $10 is gone.
- The free choice ($120 a day on $100) cannot be believed: it stands where nobody else stands, and there a taker who knows the answer eats it at once.

## Why it could be wrong
1. No payment was ever seen. The sums use Kalshi's published formula on our reading of the book, not a paid receipt.
2. One Saturday evening after Christmas; the 3 days before were holiday days. Normal days can eat more bids and bring more competitors.
3. Today's queue was used for the 3 days before. Pots change every week and Kalshi can stop the program at any time.
4. The earlier real-time paper test (November, wider rule) ended at -$0.61.
5. Part 1 is small: 28 days, 117 markets. The second half (Dec 6 on) alone is -2.8c with 52 fills.

## What decides it
`python research/kalshi26/k-maker/paper.py` twice a day or more: it keeps a paper ledger on the real books (orders frozen tonight, 0 days closed). Believe it only after 14 days, among them 5 normal trading days,
with rewards minus fills above 0 for `$100 crowd` and more good days than bad. No real order before that; the owner decides then.
Kill it when: 3 days in a row are negative, the promised sum falls under $5 a day per $100, or the program is changed.

## Paper days so far
| Days closed | $100 crowd (main rule) | $100 anywhere | $1000 crowd | $1000 anywhere |
|---|---|---|---|---|
| 1: Sat 12-26 18:03 to Mon 12-28 10:14 ET (40 h, one look only) | rewards $0.89, 36 fills -$18.24 = **-$17.35** | $11.10 - $26.67 = -$15.57 | $21.54 - $164.45 = -$142.91 | $53.64 - $441.57 = -$387.93 |

Read day 1 with care: nobody looked for 40 hours, and a program that ended in between counts $0 of rewards, so the rewards are too low. The fills are real public trades and marked at today's bid.
It is a negative day all the same (1 of the 3 in a row that kill it). From 12-28 on: a look every finder round.

## Files
`PREREG.md` (rules and every change with its time), `fetch.py`, `sim.py`, `live.py`, `rewards.py`, `forward.py`, `paper.py`, `results.json`, `bets.json` (simulated fills; `result` null = no result yet, `mark` = today's bid),
`typical_queue.json`, `kalshilab/models/maker.py` (queue, fee and reward maths), `tests/test_w26_k_maker.py`. No strategy file was added: the lab's engine buys at the ask and cannot rest an order.
Variants counted: 96 cells + 12 settings in part 1, 6 ways of choosing x 2 account sizes + 4 random sets in part 2.
Part D (tonight's queue, 56 orders in 17 markets, mostly sports): 71% filled, 1 minute after a fill -1.8c. Kalshi's shared speed limit cut the sample.
Sources: public Kalshi API; [CFTC filing 2026-12-15](https://www.cftc.gov/filings/orgrules/rules12152670719.pdf); [Kalshi help page](https://help.kalshi.com/en/articles/13823851-liquidity-incentive-program).
