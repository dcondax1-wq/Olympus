# The book: which one to three simple rules trade about daily, and what do they pay? (lane `book`, 2026-12-28, corrected the same night)

**Answer: two opening rules plus the noise-area rule (book B) trade about 8 times a week, on 3 days out of 4, and made about $640 a month in 2021-25 and $1,130 a month in 2026 on 1 MNQ each, on paper at real fills.** The two opening rules alone (book C) trade 3 times a week: $390 and $725 a month.
**Neither is proven.** The rules came off an old shelf of about 130, and picking a few from that many can look this good by luck. ES does not back them. Paper first, no account yet.

$ are simulated on NQ futures bars: 1 MNQ a signal, $1.90 a round trip, entries 4 ticks worse, stops 2 ticks worse. "2026" runs to Dec 22.

**What changed after the independent check (branch `night-1228-check`, all 2,580 trades match to the cent when the rules are read the way the code reads them):**
- **My error: the news days were wrong.** The first-hour break must skip Fed, CPI and jobs days. The repo's news file has no CPI or jobs days before Oct 2023, marks 9 other days high from Oct 2026, and also lacks CPI on 2026-10-14 (found here, the check missed it). 17 trades the rule forbids are out, 3 it allows are in. Each book loses $1,560 in total, about 3 to 5%. The right list is `news_days.csv`; the shared file is untouched.
- **Books B and C are now the main ones.** My rule fixed in advance still picks book A (with the open drive), but the check calls the open drive broken in 2026 and A weaker, and holds B and C. Moving to B and C is a choice made after seeing 2026, so count it as one more reason for caution.

## The books
| | **B. Big gap + First-hour break + Noise area** | **C. Big gap + First-hour break** | A. Big gap + First-hour break + Open drive (for the record) |
|---|---|---|---|
| Trades a week / days with a trade | **8.5** / 77% | **2.9** / 48% | 4.3 / 63% |
| Wins | 38% | 50% | 49% |
| Profit factor 2021-25 / 2026 | 1.36 / 1.36 | 1.47 / 1.42 | 1.43 / 1.29 |
| **$ a month 2021-25 / 2026** | **+640 / +1,134** | **+388 / +725** | +562 / +731 |
| 2026 Jan-Jun / Jul-Dec, total $ | +3,450 / +9,731 | +2,032 / +6,391 | +2,742 / +5,747 |
| By year 2022 / 23 / 24 / 25, total $ | +12,745 / +3,229 / +10,466 / +5,564 | +7,477 / **+784** / +7,249 / +4,249 | +10,556 / +1,125 / +8,977 / +7,493 |
| Middle month 2021-25 / 2026 | +462 / +1,281 | +147 / +702 | +378 / +445 |
| Losing months 2021-25 / 2026 | 16 of 51 / 3 of 12 | 17 of 51 / 3 of 12 | 14 of 51 / 4 of 12 |
| Worst month / worst drop | -$1,380 / $3,827 | -$1,068 / $3,217 | -$1,270 / $3,434 |
| Worst fills (8 in, 4 out), total 2021-25 / 2026 | +27,202 / +11,997 | +17,937 / +8,014 | +25,829 / +7,937 |
| Fresh 50K eval passes, days like 2021-25 / 2025-26 | 75% / 54% | 75% / 66% | 77% / 54% |
| Middle time to pass, trading days | 66 / 36 | 115 / 69 | 79 / 44 |
| First payout within a year | 53% / 28% | 36% / 43% | 52% / 30% |

For scale, the noise-area rule alone: +251 / +410 a month, worst drop $2,355, eval 60% / 50%, first payout 13% / 17%.
A dull year looks like 2023: C made $784 with 7 losing months of 12, B $3,229 with 5.

## Exact rules (New York time, 5-minute NQ bars, 1 MNQ, everything out at 15:55)
"Normal range" = average 09:30-16:00 high minus low of the last 20 sessions. ATR = average true range of the last 14 sessions (09:30-16:00).
**Half days:** never trade on one. But they do count: a short session is one of the 20 (or 14) in both averages, and the day after it, "yesterday's close" is that short session's last price. Leaving them out of the averages changes 11 big-gap trades (-$1,351 in total) and 8 open-drive trades (-$774), by the check's count.
1. **Big gap (O5, Dalton).** Trade only if the 09:30 open is at least half an ATR from yesterday's cash close. At 10:00: price above the open = buy, below = sell. Stop 1 tick beyond the other end of the 09:30-10:00 range. No target. 1.2 trades a week.
2. **First-hour break with the gap (IBX, Dalton).** The open is at least 10% of a normal range from yesterday's close, and it is not a Fed decision, CPI or jobs-report day (`news_days.csv`; no other news counts). Take the first 5-minute close outside the 09:30-10:30 range **in the gap's direction**, 10:30 to 15:00, at the next bar. Stop at the middle of that range. Target: 2 times the distance from the signal bar's close to the stop, measured from that close. 1.7 a week.
3. **Noise area (NOISE, book B only):** exactly `research/noise27`, rule P. 5.6 a week.
4. **Open drive (OD, book A only).** At 09:45 price is at least 10% of a normal range from the open and never went more than 5% of it the other way. Go with it. Stop 1 tick beyond the 09:30-09:45 range, target 2 times the risk. 1.5 a week.

One account: signals on the same side add up, a signal against an open trade is skipped. In five years that happened once in book B and never in A or C.

## What it pays through MFFU, not on paper
One slot, a dead account bought again at once, 80% split, first payout at the minimum, stop after payout 4. **$ a month after fees**, first year, days like 2021-25 / 2025-26:
| Book | Account | Edge as tested | **Half of it (plan on this)** | No edge | Eval passes, as tested / half |
|---|---|---|---|---|---|
| **B** | Builder 50K | +130 / +144 | **+29 / +42** | -16 / -18 | 75, 54% / 51, 36% |
| **B** | Builder 25K | +122 / +45 | **+36 / -21** | -21 / -64 | 54, 33% / 38, 25% |
| **C** | Builder 50K | +28 / +88 | **-3 / +19** | -15 / -15 | 75, 66% / 47, 46% |
| **C** | Builder 25K | +72 / +73 | **+16 / +11** | -15 / -28 | 60, 46% / 41, 33% |
| A | Builder 50K | +95 / +127 | +17 / +38 | -17 / -15 | 77, 54% / 51, 38% |
| A | Builder 25K | +112 / +120 | +29 / +38 | -20 / -25 | 56, 44% / 39, 34% |

- **B belongs on a 50K, not a 25K.** On a 25K in 2025-26 days it passes 1 time in 3, and at half the edge it loses money.
- **C is the calmer one:** best payout odds in 2025-26 days, but slow (69 to 115 trading days to pass) and it earns little.
- **1 MNQ on each rule is big for a $2,000 loss limit now.** With swings like 2025-26 the middle year has a drop of about $3,380 for B and $2,290 for C; a year with a drop over $2,000 comes 9 times in 10 for B and 6 in 10 for C. Expect to lose accounts even if the edge is real.
- His 50K eval at +$1,238 (balance from the noise27 file): B passes 76% / 55%, C 80% / 69%, noise alone 76% / 57%; with no edge at all 30 to 38%. The 25K #2 passes 14 to 34% with any of these books.

## The lead's pair: noise area + first-hour break, 1 MNQ each (Addendum 1, plan pushed before the run)
**Good on paper, but it missed its mark, and misses it again with the right news days:** with the first-hour break's edge cut in half, the pair is not clearly better than noise alone.
| | Noise alone | **Pair** | Pair, break's edge halved | Pair, break = luck |
|---|---|---|---|---|
| 50K eval passes, days like 2021-25 / 2025-26 | 60 / 50% | 74 / 55% | 65 / **46%** | 56 / 38% |
| 50K first payout | 13 / 17% | 41 / 29% | 30 / 20% | 21 / 13% |
| 50K $ a month after fees | +1 / +8 | +44 / +75 | +25 / +42 | +10 / +16 |
| 25K eval passes | 57 / 39% | 55 / 41% | 49 / 36% | 43 / 32% |

- 7.3 trades a week, wins 37%, profit factor 1.30 / 1.38, **+$418 / +$845 a month**, worst drop $2,768 (the orb lane had $2,577 on the old news list). Never open against each other.
- By year: 2022 +9,408, 2023 +3,385, 2024 +5,095, 2025 +2,814, 2026 Jan-Jun +3,647, Jul-Dec +6,169. Losing months 19 of 51 / 3 of 12. Worst month -$1,919 (2026).
- Attacks (2021-25 / Jan-Jun / Jul-Dec): worst fills +16,709 / +3,125 / +5,704; one bar late +11,581 / +3,391 / +4,053. All 12 nearby settings made money in all three. **ES loses in two of three: -418 / -1,024** / +2,666.

**Entry bar, both readings** (stop and target live inside it, as here / not checked before the next bar), total 2021-25, 2026: B +31,818, +13,181 / +31,365, +12,253. C +19,312, +8,423 / +19,534, +8,389. Pair +20,805, +9,816 / +20,091, +8,922. Same sign in every period, so nothing here lives on that trap.

## Prop-side rules: none earned a place
| Tried (B and C) | What happened (first payout on the 50K, 2021-25 / 2025-26) | Verdict |
|---|---|---|
| Size 2 MNQ a rule on the 50K | B: 53 / 28% falls to 29 / 8%. C: 36 / 43% to 36 / 20%. Average money can rise (C +28 / +88 to +155 / +168) because a dead account costs only $92 | 1 MNQ until the edge is proven |
| Stop for the day after losing $100 to $600 | $100: B 61 / 22%, C 38 / 40%. The rest: nothing | No daily stop needed |
| Stop after winning $150 to $800 | Almost nothing: winners run to the close, so the day is over anyway | No |
| Fewer trades a day | B, at most 4: 57 / 30%, about $10 a month more. At most 2: 56 / 15% | No: a $10 gain picked from a table is noise |
| Skip trades risking over $200 | B: 42 / 21%. C: 5 / 2%, and C loses Jul-Dec 2026 (-$563) | No: it throws away the days that pay |

## Is it real?
| Check | Book B | Book C |
|---|---|---|
| Same entries, random side | does as well fewer than 1 in 1,000; 2026 alone under 1 in 100 | fewer than 1 in 1,000; 2026 alone 3 in 100 |
| **Every trade moved 1 to 20 sessions later**, same clock time, random side (moved trades average $1 to $2 before costs, so the test is fair) | fewer than 1 in 1,000; 2026 alone under 1 in 100 | fewer than 1 in 1,000; 2026 alone 2 in 100 |
| **Without the 10 best trades of each period** (2021-25 / Jan-Jun / Jul-Dec) | +21,494 / **-4,902 / -502** | +11,143 / **-4,620 / -2,147** |
| Without the 10 best trades of all five years | +27,181 / -555 / +4,464 | +16,244 / -531 / +1,013 |
| One bar late | +22,057 / +3,425 / +7,205 | +17,619 / +2,386 / +5,736 |
| **ES, 1 MES** (Apr-Dec 2025 / Jan-Jun / Jul-Dec 2026) | **-605 / -1,704** / +4,079 | **-400 / -155** / +3,729 |

- **2026 hangs on a few big days.** Taking 10 trades out of each half of 2026 is harsh (1 trade in 23 for B in Jan-Jun, 1 in 8 for C), but it turns both halves negative in both books.
- **Luck of picking**, tested on the walk that picked A: with 16 no-edge rules on the table it looks as good in both periods 1 time in 100. With the old shelf of 128 no-edge rules, **about 1 time in 3** (6 in 10 on the total; harsh, it treats all 128 as unrelated). The check puts B and C at 2 to 4 in 100 against every pair or trio of the 16.
- **Picked every half-year from the past only**, 2023-26: +$22,350 = $466 a month, worst drop **$8,049**. Three random rules from my list: +$17,602.

Weak members, plainly:
- **Big gap's direction is not proven:** a coin flip at 10:00 on those days does as well 9 times in 100 (2026 alone 26 in 100), and it lost $197 in Jan-Jun 2026. Much of its money comes from a tight stop on big days.
- **Noise area needs prompt entries:** one bar late keeps $6,947 of $17,264.
- **First-hour break** is the strongest of the four, and was once the best of about 300 tries.
- **Open drive made $66 in all of 2026** (Jul-Dec -$644). A random side does as well 72 times in 100 there. Dropped from the main books.

Results of the other 12 rules, year by year, are in `results.json`. Rejected again at real fills: 5-minute opening range (2026 -$1,896), prior-day sweep (-$2,196 / -$4,767), gap fill (-$8,093 in 2021-25).

## The biggest lesson
**Different simple ideas beat more tuning.** All 11 settings tried next to the big gap, first-hour break and open drive made money in 2021-25. In 2026 only the first-hour break held up in both halves (5 of 5 settings). For the big gap I moved only the gap size: both settings lost in Jan-Jun. For the open drive I moved the 10% move and the target: all four lost in Jul-Dec. **That is not every setting:** the check moved the open drive's 5% limit (+1,448 and +1,881 in Jul-Dec) and the big gap's 10:00 decision by 5 minutes (+679 and +1,560 in Jan-Jun) and those made money. A result that flips on such small moves is noise, so none of them is a better setting.
A second and third rule did more: first-payout odds on the 50K went from 8% (big gap alone) to 36% (C) to 53% (B) on 2021-25 days. On 2025-26 days the third rule lowered them (43% to 28%).
Choosing *which* rules by their record added little over drawing them at random from a decent list. So: a few plain rules, small size, no more searching.

## What it would take
A paper log starts with Dec 29 (`forward.py`): **books B and C are the main ones, A runs for the record.** Stop lines: B -$4,400, C -$3,700, A -$3,950. It was frozen earlier tonight and **frozen again after the news fix, before the first counted day**; the news list is now part of the frozen fingerprint. It is checked: run on Oct-Dec 2026 it gives the book's trades to the cent. It moves only when it is run on fresh price data.
If the edge is as tested, B needs about 540 trades (15 months) and C about 230 (18 months) for a coin-toss chance of clear proof; at half the edge 5 to 6 years. They can fail much sooner.
Faster: older NQ / ES 5-minute futures history (2015-2021) would test these exact rules on days nobody here has seen. That is the one thing that could settle it in a night.

## Honest limits
- 2026 has been looked at many times, and I knew the old 2026 results of the named rules before choosing the list. Book B was seen after the first run (the correlation limit was 0.30; first-hour break and noise area sit at 0.32).
- News days: all 56 Fed dates 2021-2027 match federalreserve.gov. The 48 added CPI / jobs days come from the check's copy of the official schedule (the site refuses automated reads from here); 46 of them could be measured and all show a jump in 08:30 volume. Dates after today can still move.
- 5-minute bars: when stop and target fall in one bar the stop is taken. Entry cost is the noise27 figure, not measured on these rules. No futures market other than NQ and ES is in the repo.
- If ATLAS or LIT ever run beside a book, 78 of 1,272 ATLAS trades and 33 of 631 LIT trades were open against book B at the same moment (C: 66 and 25). MFFU bans that across all his accounts.
- Checks that held: the noise rule reproduces noise27 to the dollar (+$17,264); entries match the old lanes' stored trades and the red team's separate code; 900 signals unchanged with the future scrambled; the account model agrees with two others within about a point.

**Versions tried: 150** (16 rules, 48 settings next to them, 9 books, 1 walk-forward, 63 prop-side cells, the pair and its 12 neighbours), plus a map of all 560 three-rule mixes (65% of them made money in 2021-25 and both halves of 2026). The rerun with the right news days changed no rule.
Rerun: `python -X utf8 research/night1228/book/all.py` (about 2 minutes). Trades: `trades_N3.csv` (book B), `trades_B2.csv` (book C), `trades_B3.csv` (book A), `trades_PAIR.csv`. In the files N3 = B, B2 = C, B3 = A.
