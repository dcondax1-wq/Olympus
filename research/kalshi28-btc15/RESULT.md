# Bitcoin 15-minute on Kalshi: the big exam. FAIL, both rules (read once, Mon 2026-12-28 15:30 ET)

Rules: `PREREG.md` ("The big exam" + amendment), scoring frozen in b4c744287 before its data was read. Paper only.

**What was scored:** 8,137 real Kalshi windows Dec 11 2025 - Sep 17 2026 that no study of ours had seen: 6,510 of the 15,825 that could bet (random order) and 1,627 of the other 10,380. The download was
stopped by the 3:30 PM rule, so this is a fair sample, not all 26,205.

| Rule | Bets | Gain a contract (90% range, whole days redrawn) | p | At 10 contracts a bet | Worst drop on the scored bets |
|---|---|---|---|---|---|
| 1. Pay the ask | 3,800 | **-1.75c** (-2.96 to -0.55) | 0.99 | about -$181 a month | $860 |
| 2. Patient buy at the bid, no fee | 7,805 | **-1.17c** (-2.18 to -0.15) | 0.97 | about -$322 a month | $1,269 |

Bar: gain above 0 and p under 0.025. Neither is close; the whole range is below 0 for both.

**What it means**
- The signal is real but too small. Its side beats a random side by about 1.2c a contract (Rule 1: -1.75c against -2.97c; Rule 2: -1.17c against -2.34c). Not enough: spread and fee cost Rule 1 about 3c, and Rule 2 loses about 2.3c because a waiting buy fills mostly when the price is already going against it.
- The first exam's good-looking part (+0.1c and +2.9c on the biggest pushes) did not come back: -1.63c at 3c or more, -1.99c at 4c or more, on 3,338 and 1,343 bets.
- Rule 1 lost in 7 of 10 months; the 3 good ones are the first three (Dec - Feb), every month since March lost.
- One cut looks good (Rule 2, push 3c or more: +2.55c, p 0.023), but it is one of about 30 cuts shown, the next one up (4c or more) lost 0.81c, and the rules said beforehand that cuts do not count. Not a pass.

**Closed:** guessing Bitcoin 15-minute windows from Bitcoin's own prices, paying the ask or waiting at the bid. With the 48 quoting versions (`kalshi28-quoter`) and the 6 of the first exam that is 56 versions, 0 winners.
**Would reopen it:** something Kalshi's price does not hold yet, such as a faster feed next to the exchange. More training on the same prices would not.
Numbers: `bigexam.json`. Raw quotes are not in this repo.
