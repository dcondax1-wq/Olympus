# Noise-area day trade on NQ (published 2024): the best-supported day trade we have. Not proven. 2026-12-27

**In plain words:** price leaves its normal range for that time of day -> go with it; back inside -> out. Published rule, no tuning, 1 MNQ, real-fill costs (4 ticks worse in, 2 out, $1.90).

| 1 MNQ, rule as published | trades | $ | $ a month | PF | worst drop |
|---|---|---|---|---|---|
| 2022 / 2023 / 2024 / 2025 | 314 / 272 / 284 / 266 | +5,268 / +2,445 / +3,167 / +1,316 | 443 / 207 / 267 / 112 | 1.40 / 1.30 / 1.29 / 1.10 | -2,355 (2025) |
| 2021-25 | 1,173 | +12,506 | 251 | 1.27 | -2,355 |
| 2026 Jan-Jun / Jul-Oct 16 | 149 / 71 | +1,418 / +1,934 | 242 / 534 | 1.16 / 1.49 | -1,989 |
| **Oct 19 - Dec 22 2026 (after our first look in October)** | 56 | +1,406 | 656 | 1.34 | -1,300 |
| all | 1,449 | +17,264 | 281 | 1.27 | -2,355 |
| all, at the worst fills (8 in, 4 out) | 1,449 | +13,195 | 215 | 1.20 | -2,697 |

**For it:** every calendar year positive, also at the worst fills. t 2.7. Random entries with the same days, stops and exits do as well 2 times in 1,000 (2021-25 and all; H1 2026 and the newest weeks alone: 32% and 29%, too short to say).
All 54 neighbour settings make money in 2021-25, 52 of 54 since Oct 17; in Jan-Jun 2026 only 22 of 54. A second person coded it apart and got +$17,474 at 4 ticks a fill (1,224 trades). The authors report NQ 2007-2024 with Sharpe 1.23; an outside log (ripbacktest.com, one NQ, 1,504 trades, Jan 2020 - Sep 2026) is positive every year, PF 1.28, and its author calls it "a candidate, not a proof".
**Against it:** loses on ES (-$1,404 per MES Apr 2025 - Dec 2026, stop floor scaled); outside tests have the Dow and gold failing and NQ 2010-17 flat to negative. Two in three trades lose. The outside log's worst drop on closed trades was $44,648 per NQ = about $4,465 per MNQ, almost twice ours. Without the 20 best of 1,449 trades it makes nothing.
Orders 5 minutes late keep only 40% of the money. At $250 risk a trade the newest weeks lost $885 while 1 micro made $1,406: size it at 1 micro, not by the stop.
**On the accounts (1 micro, one year, 2,000 paths, `accts.py`; the same trades with no edge in brackets):** Builder 50K passes 73 in 100 (34); in a market like 2025-26 56 (31); median 72 days. Rapid 25K 43 (13), Rapid #2 35 (8), Builder 25K #2 27 (12). Funded ATLAS 25K gets a payout 46 (21).
Average money out per year on the 50K about $460; the middle path still pays $0, because a year is short.
**Size of luck in the pick:** it was one of about 300 ideas looked at over two months. It was the only one with a published record from before our data, which is why it gets the test.

**Next (written before the first trade):** paper log from 2026-12-28 (`forward.py`, one frozen hash, stop line -$2,700). Practice orders on NinjaTrader's simulation account to measure the real entry cost: after 20 practice trades, average entry no worse than 4 ticks
against the paper log and at least 9 in 10 trades matching -> yes/no card for the owner: 1 micro on the Builder 50K only. Nothing goes on a real account without his words.
