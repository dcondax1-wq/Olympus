# s-orbdeep: the gap opening-range rule, taken apart (2026-12-26)

**Answer: the rule is ROBUST by the marks I fixed beforehand, but not proven. Paper only.** It passed every check on how it is built. It cannot pass the one that counts, days nobody had seen, because we have none left.

- At **1 micro** it made about **$194 a month in 2021-25 and $577 a month in 2026**. Worst drop $1,213 and $1,821.
- **Best way to limit the risk: move the stop closer, do not skip the trade.** With the loss held to about $250 a trade it made +$9,581 and +$6,721. Skipping the big ones left +$7,326 and +$1,121.
- **60 days of paper cannot say yes.** Even if the edge is as good as 2021-25, it would clear a fair mark only 28% of the time in 60 sessions. Sixty days can only stop it. A yes needs about 250 to 500 sessions, so 1 to 2 years.
- **It was picked as the best of 300 ideas.** A 12-23 lane had already called it fragile for that reason: random picks of the best of 300 looked as good 42 to 62% of the time. Nothing here removes that doubt.

## Rule card
| | |
|---|---|
| When | NQ, a day without a high-impact release. The 09:30 open is at least 10% of a normal day's range (last 20 sessions) away from the last regular close |
| Range | High and low from 09:30 to 10:30 New York |
| Enter | First 5-minute close outside that range **in the direction of the gap**, 10:30 to 15:00, at the next bar's open. One trade a day |
| Stop | The middle of the range, or closer so that 1 micro risks at most $250 |
| Goal | 2 times the distance from that close to the middle of the range. Otherwise out at 15:55 |
| How often | About 1.7 trades a week |

## The checks (1 micro, costs in; 2021-25 / Jan 1 to Dec 17, 2026)
| Check | Result | Passed |
|---|---|---|
| 26 other settings, one change at a time | 26 of 26 made money in both. Range: +$5,374 to +$10,973 / +$2,477 to +$7,316. A 30-minute range lost $1,222 in Jan-Jun 2026 | yes |
| 5-minute candles shifted by 1 to 4 minutes (2026 only) | +$6,124 to +$6,672, against +$6,637 | yes |
| 10 and 15-minute candles, 5 different offsets | +$9,135 to +$10,566 / +$5,956 to +$7,069 | yes |
| Slippage 1 / 2 / 3 ticks a fill | +$9,786, +$9,419, +$9,052 / +$6,637, +$6,548, +$6,459 | yes |
| Fills as bad as ATLAS's measured ones (8 ticks in, 1 out) | +$8,502 / +$6,325 | yes |
| A $250 version that earns in all four periods | Stop moved closer: yes. Skipping: no, it lost $597 in Jul-Dec 2026 | yes |

The 26 settings share most of their trades, so 26 of 26 is one good sign, not 26. **ES agrees only in part:** -$153 in Apr-Dec 2025, +$3,439 in 2026.

## Risk caps
| Most he can lose on a trade | Skip what does not fit | Move the stop closer | Worst drop with the closer stop |
|---|---|---|---|
| $100 | +$1,925 / no trades | +$7,128 / +$2,194 | $1,125 / $940 |
| $150 | +$4,311 / -$113 | +$9,485 / +$7,096 | $979 / $1,099 |
| **$250** | +$7,326 / +$1,121 | **+$9,581 / +$6,721** | $1,166 / $1,469 |
| no limit | | +$9,786 / +$6,637 | $1,213 / $1,821 |

A stop can slip, so a loss can be a little over the limit. $150 looks best, but I would not pick it for that: it is one of six versions tried.

## Evals: one account bought once, followed for a year
Own model. "Back per $1" = average payout $ for each $1 of the fee, before the fee. It assumes the edge is real.

| Account and size | Pass, 2021-25 / 2026 | First payout | Back per $1 of fee |
|---|---|---|---|
| Builder 25K ($63), always 1 micro | 64% / 58% | 31% / 35% | $3.93 / $10.16 |
| **Builder 25K, up to $250, stop moved closer** | 61% / 66% | 35% / 43% | **$6.68 / $12.73** |
| Builder 25K, up to $250, skip | 60% / 41% | 32% / 10% | $4.99 / $0.71 |
| Builder 50K ($91.80), always 1 micro | 39% / 82% | 3% / 60% | $0.15 / $12.66 |
| Builder 50K, up to $250, stop moved closer | 59% / 86% | 12% / 62% | $0.86 / $12.19 |

- Payout averages are $421 / $802 a year on the 25K with the closer stop. Most accounts pay nothing, and a few pay a lot.
- It is slow: about 1.7 trades a week. These runs do not include the slow fills. A 12-23 lane that allowed 60 days for the eval got lower odds.

## The paper test (runs by itself, no orders)
`paper.py` replays each finished day with the closer stop, 1 micro and slow fills, and writes `PAPER.md`. It starts Mon Dec 28. The marks are fixed now:

| After | Stop it at | Yes card at |
|---|---|---|
| 60 sessions | -$771 or worse | not possible |
| 250 sessions | -$613 or worse | +$2,350 or better |
| 500 sessions | +$218 or less | +$2,981 or better |

- A worthless rule would get a yes about 7% of the time. An edge like 2021-25 would get one 66% of the time, and be stopped by mistake 12% of the time.
- The official log from 12-23 (`research/foundry/s-ibext-fwd/forward/`, verdict after 40 trades) keeps running unchanged. This one adds the risk limit and honest fills.
- Tried on Oct 17 to Dec 23: 17 trades, +$3,045. Those days were already used to pick the rule, so that proves the script works, not the rule.

## Yes / no card for the owner
> **Let Claude keep the gap opening-range rule on paper for up to two years?** 1 micro, at most about $250 a trade, no account touched. It costs nothing. **Yes** = the sheet runs every night and Claude speaks up at 60, 250 and 500 sessions. **No** = the sheet is dropped.

## Limits
- All of it repeats days the rule was picked on. No 5-minute NQ data before Oct 2021 is in the repo.
- The rule's settings are the original ones. Nothing was re-tuned. The eval sizes and caps were compared after seeing which rule had survived.
- Shifted 5-minute candles need 1-minute data, which starts Dec 28, 2025.
- Tests: 26 settings, 10 candle versions, 4 slippage levels, 9 cap versions, 30 eval cells, 1 paper design. Plan pushed before the first run (`PREREG.md`). The three-look paper marks were added after the first run showed 60 sessions was too short.

Rerun: `python3 deep.py`, `python3 marks.py`, `python3 paper.py` in this folder (seconds, no network).
