# Trading report, night of 12-28 (for Tue 2026-12-29)

Owner: "The lit we have is too refined ... we tune our strategies too much ... figure out what we're doing wrong ... learn strategies that are proven to work consistently."
Nine research lanes, one independent re-coding, about 2,000 versions run. Paper only: no order, no live file, no size changed. $ are on 1 MNQ a rule, $1.90 a round trip, entries 4 ticks worse, stops 2 ticks worse.

## What we did wrong
| | Finding | Lane |
|---|---|---|
| 1 | **We fought the move.** Inside the day NQ keeps going more than it turns. Every intraday fade lost in 2021-25; a sweep alone is a coin flip | meanrev, liquidity, discretion |
| 2 | **LIT was judged on two rulers.** 2026 on 1-minute bars, 2021-25 on 5-minute bars. On equal 5-minute bars it makes about nothing in any year (-28 / +151 / -33 a month). Its real 1-minute entry was never tested before 2026 | audit, liquidity |
| 3 | **The nightly idea test was broken:** passes 0% of planted winners and 0 of 10 famous rules, and re-ran the same 800 ideas for weeks | methods |
| 4 | **Old prices are 13 to 34% too high** (points added at each roll), so every percent rule was tested wrong on old years. Three such rejects re-run: still losers | audit, methods |
| 5 | **The luck check was unfair to breakouts** (random trades on the same big days win too). No past winner was thrown out by it, as far as the search shows | momentum, methods |
| 6 | News file has no CPI or jobs days before Oct 2023. LIT, ATLAS and the bot do not read it | check, audit |

## What works best
| Rules, 1 MNQ each | Trades a week | $ a month 2021-25 / 2026 | Worst drop | Fresh 50K eval passes (2021-25 / 2025-26 days) |
|---|---|---|---|---|
| **Book B: big gap + first-hour break + noise area** | 8.5 | +640 / +1,134 | $3,827 | 75% / 54% |
| Noise area alone (published 2024) | 5.6 | +251 / +410 | $2,355 | 60% / 50% |
| Book C: big gap + first-hour break | 2.9 | +388 / +725 | $3,217 | 75% / 66% |
| Noise area + trend-day dip | 6.2 | +388 / +292 then +885 | $3,302 | 66% (all days) |
| LIT as it runs, 5-minute fills everywhere | 2.2 | -28 / +151 then -33 | $3,806 | 3% |

Exact rules: `book/REPORT.md`. After MFFU fees, the split and dead accounts, plan on **$29 to $42 a month** for one 50K on book B at half the measured edge ($130 to $144 at the full edge, minus $16 to $18 at none).

**Not proven.** Chosen after 2026 was seen; about 3 in 10 that luck of picking looks this good; without its 10 best trades of each half 2026 loses; ES lost in 2025 and early 2026; not for a 25K.

## Discretion
Naming the day type at 10:00 was right 39% of the time, no better than shuffled calls. 59 blind practice days: -$520, 26 of 59 right. What helped was the kind of trade (with the break, wide stop, hold to the close), not the reading. Checklist to learn from: `discretion/PLAYBOOK.md`.

## Kalshi
Gold / silver clock unchanged: 303 paper bets since Aug 3, 72% won, +$247 at $2.50; +$37 on the 73 bets since we picked it. Absent in Mar-Jul, so it can switch off. 184 other rules: none added.

## Running from today
- **Paper desk** (`tools/paper_desk.py`): eight frozen lines, first in every nightly report. First look at 60 trades, a verdict at 250.
- **Two sealed exams** (`oldyears/`): LIT on 1-minute bars 2021-25; 15 rules on 2010-2021. They wait for prices from the owner's PC (EXPORT ALL).

## Lanes
`audit` `orb` `momentum` `meanrev` `liquidity` `discretion` `book` `kalshi` `methods` `check` `oldyears`: each has REPORT.md and a rerun command. New house rules for tests: `methods/PROOF_STANDARD.md`.
