# ATLAS and LIT on ES: does a second market back up the idea?

**No.** The same rules lose on ES again (it was already rejected several times here), and this time we know why: ES has almost no edge **before** costs. Looking for the reason turned up something more important for your money:
**ATLAS's great 2026 depends on where each 5-minute candle starts.** Start the candles 1 to 4 minutes later, same market, same rules, and ATLAS keeps about 40% of its edge.

Paper research only. Nothing live was changed. $250 risk a trade, $1.90 a micro + 1 tick a market fill, 5-minute bars. Rules were written down before each run (PREREG.md, 8 addenda, each written after seeing the earlier parts and marked so).

## What to expect in $ (ATLAS, $250 a trade)
| Measured on | $ a month | What it is |
|---|---|---|
| NQ, 2026 as tested | $2,623 | the headline: 187 trades, $30,419, max drawdown $1,321 |
| NQ, 2026, candles 1-4 minutes later | $786 to $1,235 | same market and rules; max drawdown $3,224 to $4,580 |
| NQ, Oct 2021 to Apr 2025 | $262 | 901 trades, max drawdown $12,244 |
| ES, Apr 2025 to Dec 2026 | -$86 | 416 trades, max drawdown $9,968 |

My reading, not a measurement: plan on roughly **$250 to $1,000 a month** at $250 a trade, not $2,600, until more forward trades say otherwise.
**Updated the same evening:** `research/wave26/s-phase/REPORT.md` measured it for 2021-25 too: about $70 a month in years like those, about $1,400 in a year like 2026. Use those.

## 1. ES as its own stream: no
| Net $ (PF) | 2025 Apr-Dec | 2026 Jan-Jun | Jul 1-Oct 16 | Oct 17-Dec 23 |
|---|---|---|---|---|
| EMA | -$4,440 (0.63) | -$1,201 (0.86) | $2,973 (1.74) | -$2,384 (0.03) |
| MACD | $6,149 (1.58) | -$906 (0.87) | -$1,388 (0.75) | $1,969 (1.76) |
| S/R | $357 (1.04) | $94 (1.02) | -$1,409 (0.69) | -$1,263 (0.50) |
| **ATLAS together** | **-$65 (1.00)** | **-$2,817 (0.86)** | **$2,058 (1.18)** | **-$920 (0.86)** |
| LIT | -$3,666 (0.61) | -$3,200 (0.45) | $2,495 (1.78) | -$831 (0.29) |

- ES data starts April 2025, so there is no 2021-24 check on ES. The second scale for the point limits (0.18 instead of 0.28) gives the same answer: -$185 in all.
- Before costs, ATLAS makes 0.11R a trade on ES (90% range -0.07 to 0.29) against 0.55R on NQ on the same dates. Costs then take 0.13R. Older notes here said costs were the reason; they are only the smaller half.

## 2. Does that count against the NQ edge?
- **Against the 2026-sized edge: yes.** If ES truly had NQ's same-date edge, a result this weak would come up in 0 of 10,000 redraws.
- **Against a small edge: ES cannot tell.** NQ's own 2021 to April 2025 edge was 0.12R, the same size as ES's 0.11R (45 in 100 redraws are this weak or weaker).
- LIT: no edge on either market in this 5-minute version (NQ 0.05R, ES -0.09R). The live LIT uses 1-minute entries, so this says little about it.

## 3. Trading one market on the other's signal
| Signal from -> traded on | PF, Apr 2025 to Dec 2026 | R before costs |
|---|---|---|
| NQ -> NQ | 1.81 | 0.65 |
| NQ -> ES | 1.30 | 0.41 |
| ES -> ES | 1.03 | 0.15 |
| ES -> NQ | 1.01 | 0.04 |

NQ's signals do catch moves of the whole market, but that is not independent proof: ES moves with NQ, so it shares any luck in the picks, and Jul-Oct lost (PF 0.90). ES's signals are worth nothing on either market.
New trades from ES signals on MNQ: -$6,292, worse than random entries on average (p 0.76 for time, 0.52 for side). ES agreeing with an NQ trade tells you nothing: 0.55R with it, 0.55R without.
Skipping an NQ trade when ES last pointed the other way skipped 14 trades: a hair better in three periods, no change in the fourth. The rule asked for better in all, so no.

## 4. Both together at the same total risk
| Builder 25K, Apr 2025 to Dec 2026 | $ a month | Max drawdown | Worst day | Eval passed / failed | Reached first payout |
|---|---|---|---|---|---|
| NQ only, $250 | $1,783 | $3,546 | -$515 | 63% / 34% | 52% |
| NQ $125 + ES $125 | $560 | $4,512 | -$514 | 51% / 47% | 40% |
| NQ $250 + ES $250 | $1,698 | $9,940 | -$1,061 | 39% / 60% | 23% |

Daily results move together only a little (0.15), weekly 0.30. That does not help when the second stream makes nothing. (Every session is a start, so these overlap: read them against each other, not as your odds.)

## 5. The candle test (2026 only: there is no older 1-minute data here)
| ATLAS, NQ 2026 | Net $ | Max drawdown | R before costs | 25K eval passed | First payout |
|---|---|---|---|---|---|
| Normal candles (rebuilt from 1 minute, identical trades) | $30,419 | $1,321 | 0.85 | 83% | 80% |
| 1 minute later | $9,110 | $3,224 | 0.24 | 41% | 21% |
| 2 minutes later | $11,924 | $4,580 | 0.35 | 31% | 22% |
| 3 minutes later | $12,580 | $3,433 | 0.38 | 46% | 30% |
| 4 minutes later | $14,320 | $3,572 | 0.38 | 66% | 46% |

- **Kept: 40%** of the edge before costs. By the wording fixed beforehand that is "partly candle luck".
- **Not the 09:30 open.** With candles that never mix prices from before and after 02:00 or 09:30, it still keeps only 36%.
- **Not tick detail.** Rounding NQ prices as coarsely as ES changes almost nothing ($29,258).
- **By member:** EMA keeps 57% (62% with clean openings), MACD 45% (32%), **S/R nothing** (-9%, 0%).
- **EMA is the sturdier one.** Its live rule beats 84-100% of 1,296 x 16 similar rules in Jan-Jun at every offset. The S/R family is good only on clock candles: the average S/R rule makes 0.38R there and about zero or less on the other four.
- **The gap is where the rules were chosen.** Jan-Jun 0.98R against 0.37R, Jul-Oct 16 0.58R against -0.01R. In the fresh weeks after the rules were picked (Oct 17 to Dec 23) there is no gap: 0.82R against 0.88R. That is good news, but only 32 trades.

### Tuning luck, or do clock candles matter?
| Check | EMA | S/R |
|---|---|---|
| Tune on one candle set, use the same rules on the other four | Tuned on normal candles keeps 48%; tuned on shifted ones 34-58%. **Normal candles are not special: tuning luck** | Tuned on normal candles keeps nothing; tuned on shifted ones -41% to 56%. **Something about clock candles in 2026** |
| The average rule, nothing picked, normal candles | about zero in 2026 | NQ: -0.02R in Oct 2021-Apr 2025, 0.19R in Apr-Dec 2025, 0.41R in Jan-Jun 2026, 0.14R in Jul-Dec 2026. ES: 0.12R / 0.12R / **-0.23R** |

So S/R is not just one lucky setting: nearly the whole family has worked on NQ since April 2025. But it did nothing for the 3.5 years before, and ES lost in the second half of 2026. That looks like a market mood or luck, not a lasting edge.
**MACD: unclear.** Tuned on normal candles its rules keep 47%; tuned on shifted ones 36% to 110% (average 63%). That is one point past the 15-point line set beforehand, on only 13 rules, so it settles nothing.
Its average rule (2,304 rules) is not better on normal candles, lost 0.07R in Oct 2021-Apr 2025 and lost 0.05R in Jul-Dec 2026.

**What it can and cannot prove.** Part of a clock-only effect could be real, since many traders watch clock candles. But ATLAS on normal candles made only 0.12R before costs in 2021 to April 2025. It is not proof that ATLAS is fake: every shifted book still made money in 2026.

## Tried and dropped
Trading only when 2 or more shifted books agree: $9,142 against $30,419, less money in every period. No. Running all five books at a fifth of the risk: half the profit, more drawdown.

## What follows
1. No ES trading. No card for the owner, nothing to switch.
2. Before ATLAS goes back on: repeat part 5 on the 5-year 1-minute history when it arrives from the PC. If the shifted candles also make about 0.1R in 2021-25, size for that.
3. S/R is the member to watch first: it depends on a mood that began around April 2025 and can end. Not a reason to drop it yet (9 fresh trades).

Count: 51 registered variants, plus about 86,000 grid looks in the re-tuning 2,304 in the S/R family average and 11,520 for MACD (never candidates). Survivors: 0. Re-run: `gen.py` for each list, then `study.py`, `addendum.py`, `addendum2.py`, `addendum3.py`, `retune.py`, `mirror.py`, `safe.py`, `srfamily.py`, `macd.py`.
Limits: 5-minute fills on both markets (stop counted first when both are inside one candle); the shifted candles stamped the first 1-4 minutes after 18:00 in the evening halt; with that fixed (s-phase) ATLAS keeps 41% instead of 40%, no conclusion changes; the ATLAS book here is "first two trades a day, one at a time", without LIT's right of way.
