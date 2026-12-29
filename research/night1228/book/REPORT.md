# The book: which one to three simple rules trade about daily, and what do they pay? (lane `book`, 2026-12-28)

**Answer: three opening rules together trade 4 to 5 times a week and made about $575 a month in 2021-25 and $815 a month in 2026 on 1 MNQ each, on paper at real fills.**
It is the best small book found here and it passed every mark fixed before the run. **It is not proven:** the rules came off an old shelf of about 130, and picking three from that many can look this good by luck. Paper first, no account yet.

$ are simulated on NQ futures bars: 1 MNQ a signal, $1.90 a round trip, entries 4 ticks worse, stops 2 ticks worse. "2026" runs to Dec 22.

## The three best books
| | **A. Three opening rules** (picked by the rule fixed in advance) | B. Swap the third for the noise-area rule (seen after the run) | C. The first two only |
|---|---|---|---|
| Rules | Big gap + First-hour break + Open drive | Big gap + First-hour break + Noise area | Big gap + First-hour break |
| Trades a week / days with a trade | **4.4** / 63% | **8.5** / 77% | 2.9 / 48% |
| Wins | 49% | 38% | 51% |
| Profit factor 2021-25 / 2026 | 1.43 / 1.33 | 1.36 / 1.39 | 1.47 / 1.49 |
| **$ a month 2021-25 / 2026** | **+574 / +814** | +652 / +1,218 | +400 / +808 |
| 2026 Jan-Jun / Jul-Dec, total $ | +2,742 / +6,714 | +3,450 / +10,698 | +2,032 / +7,358 |
| Middle month 2021-25 / 2026 | +378 / +445 | +481 / +1,281 | +145 / +702 |
| Losing months 2021-25 / 2026 | 15 of 51 / 4 of 12 | 16 of 51 / 3 of 12 | 17 of 51 / 3 of 12 |
| Worst drop | $3,434 | $3,827 | $3,217 |
| Worst fills (8 in, 4 out), total 2021-25 / 2026 | +26,381 / +8,910 | +27,754 / +12,970 | +18,488 / +8,987 |
| Fresh 50K eval passes, days like 2021-25 / 2025-26 | 77% / 56% | 75% / 55% | 76% / 69% |
| Middle time to pass, trading days | 77 / 44 | 65 / 35 | 112 / 66 |
| First payout within a year | 53% / 33% | 53% / 30% | 38% / 46% |

For scale, the noise-area rule alone: +251 / +410 a month, eval 60% / 50%, first payout 13% / 17%.
By year, book A: 2022 +10,951, 2023 **+1,321**, 2024 +8,977, 2025 +7,493. 2023 shows what a dull year looks like: about $110 a month, and half the months lost.

## Exact rules (New York time, 5-minute NQ bars, 1 MNQ, everything out at 15:55, no half days)
"Normal range" = average 09:30-16:00 high minus low of the last 20 days. ATR = average true range of the last 14 cash sessions.
1. **Big gap (O5, Dalton).** Trade only if the 09:30 open is at least half an ATR from yesterday's cash close. At 10:00: price above the open = buy, below = sell. Stop 1 tick beyond the other end of the 09:30-10:00 range. No target. 1.2 trades a week.
2. **First-hour break with the gap (IBX, Dalton).** The open is at least 10% of a normal range from yesterday's close, and it is not a Fed / CPI / jobs day. Take the first 5-minute close outside the 09:30-10:30 range **in the gap's direction**, 10:30 to 15:00, at the next bar. Stop at the middle of that range, target 2 times that distance. 1.7 a week.
3. **Open drive (OD, Dalton).** At 09:45 price is at least 10% of a normal range from the open and never went more than 5% of it the other way. Go with it. Stop 1 tick beyond the 09:30-09:45 range, target 2 times the risk. 1.5 a week.
4. **Noise area (book B only):** exactly `research/noise27`, rule P. 5.6 a week.
One account: signals on the same side add up, a signal against an open trade is skipped. In five years that happened once in book B and never in book A.

## What it pays through MFFU, not on paper
One slot, a dead account bought again at once, 80% split, first payout at the minimum, stop after payout 4. $ a month after fees, first year, days like 2021-25 / 2025-26:
| Book | Account | Edge as tested | **Half of it (plan on this)** | No edge |
|---|---|---|---|---|
| A | Builder 50K | +101 / +141 | **+19 / +42** | -17 / -14 |
| A | Builder 25K | +115 / +130 | **+30 / +42** | -20 / -24 |
| B | Builder 50K | +134 / +158 | +31 / +49 | -16 / -15 |
| B | Builder 25K | +124 / +53 | +37 / -18 | -21 / -64 |
| C | Builder 50K | +31 / +103 | -2 / +27 | -16 / -14 |

- **1 MNQ on each of three rules is big for a $2,000 loss limit now.** With swings like 2025-26 the middle year has a drop of about $3,170, and 9 years in 10 have one over $2,000. Expect to lose accounts even if the edge is real.
- His 50K eval at +$1,238 (balance from the noise27 file): book A passes 78% / 63%, book C 80% / 71%, noise alone 76% / 57%; with no edge at all 37%. The 25K #2 passes 14 to 34% with any of these books.

## The lead's pair: noise area + first-hour break, 1 MNQ each (Addendum 1, plan pushed before the run)
**Good on paper, but it missed its mark: with the first-hour break's edge cut in half, the pair is not clearly better than noise alone.** Book A stays the pick.
| | Noise alone | **Pair** | Pair, break's edge halved | Pair, break = luck |
|---|---|---|---|---|
| 50K eval passes, days like 2021-25 / 2025-26 | 60 / 50% | 74 / 57% | 65 / **47%** | 55 / 38% |
| 50K first payout | 13 / 17% | 42 / 31% | 31 / 21% | 21 / 13% |
| 50K $ a month after fees | +1 / +8 | +50 / +88 | +27 / +47 | +10 / +18 |
| 25K eval passes | 57 / 39% | 55 / 42% | 49 / 37% | 43 / 31% |

- Rebuilt here from the written rules: 7.3 trades a week, wins 37%, profit factor 1.30 / 1.43, **+$430 / +$928 a month**, worst drop $2,768 (the orb lane had $2,577). The two were never open against each other.
- By year: 2022 +9,802, 2023 +3,580, 2024 +5,095, 2025 +2,814, 2026 Jan-Jun +3,647, Jul-Dec +7,136. Losing months 19 of 51 / 3 of 12. Worst month -$1,919 (2026).
- Attacks (2021-25 / Jan-Jun / Jul-Dec): worst fills +17,260 / +3,125 / +6,677; one bar late +12,229 / +3,391 / +5,100; without its 10 best trades +16,457 / +2,204 / +1,677. All 12 nearby settings made money in all three. **ES loses in two of three: -418 / -1,024** / +3,032.
- Why take it seriously anyway: on 50K days like 2021-25 it beats noise alone even at half edge. Why not yet: on days like 2025-26 it passes less often (47% against 50%).

**Entry bar, both readings** (stop and target live inside it, as here / not checked before the next bar), total 2021-25, 2026: pair +21,395, +10,783 / +20,682, +9,889. Book A +28,589, +9,456 / +28,858, +9,421. Book B +32,408, +14,148 / +31,955, +13,220. Same sign in every period, so nothing here lives on that trap.

## Prop-side rules: none earned a place
| Tried on book A | What happened (first payout, 2021-25 / 2025-26) | Verdict |
|---|---|---|
| Size 2 MNQ a rule on the 50K | 53 / 33% falls to 31 / 20%. Average money rises (+249 / +272 a month) because a dead account costs only $92; with no edge that is about $0 | 1 MNQ until the edge is proven |
| Stop for the day after losing $100 to $600 | $100: 61 / 32%. The rest: nothing | No daily stop needed |
| Stop after winning $150 to $800 | Nothing: winners run to the close, so the day is over anyway | No |
| At most 1 trade a day | 25K: 30 / 19% rises to 45 / 23%, money falls (+115 / +130 to +108 / +100). At most 2: no gain in 2025-26 | No |
| Skip trades risking over $200 | 25K: 39 / 50%, but money halves and Jul-Dec 2026 goes from +$6,714 to -$177 | No: it throws away the days that pay |

## Is it real?
| Check | Book A | Book B |
|---|---|---|
| Random side, or random time and side, same days, stops and exits | beats them more than 999 times in 1,000 (2026 alone: random side does as well 8 in 100) | more than 999 in 1,000 (2026: under 1 in 100) |
| **Every trade moved 1 to 20 sessions later**, same clock time, random side (20,000 draws; moved trades average $1 to $2 before costs, so the test is fair) | does as well fewer than 1 in 1,000; 2026 alone 2 in 100 | fewer than 1 in 1,000; 2026 alone under 1 in 100 |
| Without the 10 best trades (2021-25 / Jan-Jun / Jul-Dec) | +25,522 / +180 / +1,334 | +27,772 / **-555** / +5,431 |
| One bar late | +24,220 / +2,439 / +5,742 | +22,706 / +3,425 / +8,252 |
| Picked without looking at 2026 | the same three rules | - |
| **Luck of picking**, 16 rules on the table | no-edge rules look as good in both periods 1 time in 100 | |
| **Luck of picking**, the old shelf of 128 | **1 time in 4** (1 in 2 on the total). Harsh, because it treats all 128 as unrelated | |
| **Picked every half-year from the past only**, 2023-26 | +$21,899 = $456 a month, worst drop **$8,049**. Three random rules from my list: +$17,821 | |
| **ES, 1 MES** (Apr-Dec 2025 / Jan-Jun / Jul-Dec 2026) | **-529 / -80** / +3,125 | **-605 / -1,704** / +4,445 |

Weak members, plainly: **Open drive made $66 in all of 2026** (Jul-Dec -$644). **Big gap's direction is not proven:** a coin flip at 10:00 on those days does as well 9 times in 100; much of its money comes from a tight stop on big days. Moved to later days, big gap alone does as well 12 in 100 in 2026, open drive 50 in 100, noise area 7 in 100, first-hour break 1 in 100. The first-hour break was once the best of about 300 tries.
Results of the other 12 rules, year by year, are in `results.json`. Rejected again at real fills: 5-minute opening range (2026 -$1,896), prior-day sweep (-$2,196 / -$4,767), gap fill (-$8,093 in 2021-25).

## The biggest lesson
**Different simple ideas beat more tuning.** All 11 nearby settings of rules 1 to 3 made money in 2021-25. In 2026 only the first-hour break held up in both halves (5 of 5 settings); every setting of the big gap lost in Jan-Jun and every setting of the open drive lost in Jul-Dec. No tuning fixes that; a second and third rule carried it. Going from one rule to three took first-payout odds on the 50K from 8% to 38% to 53% (2021-25 days).
But choosing *which* rules by their record added little over drawing them at random from a decent list. So: a few plain rules, small size, no more searching.

## What it would take
A frozen paper log starts with Dec 29 (`forward.py`, both books, stop lines -$3,950 and -$4,400). If the edge is as tested, 270 trades (about 14 months) are needed for a coin-toss chance of clear proof; at half the edge about 4 to 5 years. It can fail much sooner. The pair needs no log of its own: both its rules are in book B's log, trade by trade.
Faster: older NQ / ES 5-minute futures history (2015-2021) would test these exact rules on days nobody here has seen. That is the one thing that could settle it in a night.

## Honest limits
- 2026 has been looked at many times, and I knew the old 2026 results of the named rules before choosing the list. Book B was seen after the run (the correlation limit was 0.30; first-hour break and noise area sit at 0.32).
- In 2025-26 conditions book C has better payout odds than A. The rule fixed in advance used 2021-25 days only, so A stays the pick.
- 5-minute bars: when stop and target fall in one bar the stop is taken. Entry cost is the noise27 figure, not measured on these rules. No other futures market is in the repo.
- If ATLAS or LIT ever run beside a book, 99 of 1,272 ATLAS trades and 29 of 631 LIT trades were open against book A at the same moment. MFFU bans that across all his accounts.
- Checks that held: the noise rule reproduces noise27 to the dollar (+$17,264); entries match the old lanes' stored trades and the red team's separate code; 900 signals unchanged with the future scrambled; the account model agrees with two others within about a point.

**Versions tried: 150** (16 rules, 48 settings next to them, 9 books, 1 walk-forward, 63 prop-side cells, the pair and its 12 neighbours), plus a map of all 560 three-rule mixes (65% of them made money in 2021-25 and both halves of 2026; book A ranks in the top 16% / 29%).
Rerun: `python -X utf8 research/night1228/book/all.py` (about 2 minutes). Trades: `trades_B3.csv` (book A), `trades_N3.csv` (book B), `trades_PAIR.csv`. In the files A = B3, B = N3, C = B2.
