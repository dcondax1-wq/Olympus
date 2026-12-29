# Independent check of the book lane (branch night-1228-book, commit 31bb1bcc), 2026-12-28

**The numbers are real: rebuilt from the words with separate code, every one of the 2,580 different trades matches to the cent once two readings and the news list are set as in their code.**
**The book is not good enough to buy an account for yet.** Book A carries a rule that makes nothing in 2026. Books B and C pass my marks, but picking luck is not ruled out, ES does not back them, and at half the edge a 50K passes 4 to 5 times in 10.

$ = 1 MNQ a signal on NQ futures bars, $1.90 a round trip, 4 ticks worse in, 2 on stops, to Dec 22 2026. Paper only.

## Verdicts (marks written in PLAN.md before any run, applied by `verdict.py`)
| | Verdict | Mine 2021-25 / Jan-Jun / Jul-Dec 2026 | Theirs | Why |
|---|---|---|---|---|
| O5 big gap | **WEAKER** | +9,855 / **-390** / +3,563 | +11,013 / -197 / +3,563 | loses in Jan-Jun; a coin flip for the side does as well 12 times in 100 |
| IBX first-hour break | **HOLDS** | +8,882 / +2,227 / +3,300 | +8,889 / +2,229 / +3,796 | passes every mark; coin flip under 1 in 1,000 |
| OD open drive | **BROKEN** | +8,201 / +710 / **-932** | +8,687 / +710 / -644 | 2026 is -$222 or +$66 depending on how one sentence is read: nothing there. Not a code bug |
| Noise area | **HOLDS** | +12,506 / +1,418 / +3,340 | the same | but one bar late keeps only a third (+5,834 of +17,264) |
| **Book A** (O5+IBX+OD) | **WEAKER** | +26,938 / +2,548 / +5,931 | +28,590 / +2,742 / +6,714 | misses one mark by a hair (2026 is 10.3% under theirs, limit 10%); every other mark passes |
| **Book B** (O5+IBX+noise) | **HOLDS** | +31,294 / +3,255 / +10,203 | +32,459 / +3,450 / +10,698 | passes every mark; seen after the run, as they say |
| **Book C** (O5+IBX) | **HOLDS** | +18,737 / +1,837 / +6,863 | +19,902 / +2,032 / +7,358 | passes every mark |

HOLDS means the past result is right and survives the attacks. It does not mean the edge is proven.

## Corrected numbers (their readings, news list put right: use these)
| | $ a month 2021-25 / 2026 | Profit factor | Worst drop | 2022 / 23 / 24 / 25 / 26 | Worst fills, 3 periods | One bar late, 3 periods |
|---|---|---|---|---|---|---|
| A | +542 / +747 | 1.43 / 1.31 | $3,434 | +10,556 / +1,125 / +8,977 / +7,493 / +8,959 | +25,829 / +2,485 / +5,920 | +23,571 / +2,439 / +5,265 |
| B | +617 / +1,138 | 1.36 / 1.37 | $3,827 | +12,745 / +3,229 / +10,466 / +5,564 / +13,651 | +27,202 / +2,831 / +9,634 | +20,919 / +3,329 / +7,898 |
| C | +374 / +741 | 1.47 / 1.44 | $3,217 | +7,477 / +784 / +7,249 / +4,249 / +8,893 | +17,937 / +1,831 / +6,651 | +17,619 / +2,386 / +6,307 |

$ a month here divides by every cash session of the period; their report counts slightly fewer months in 2021-25, so its +574 is +553 on my count.

## Trade by trade
| | Same trade, my first reading | Same to the cent | With their readings |
|---|---|---|---|
| O5 | 300 of their 311, 1 only mine | 300 | 311 of 311 |
| IBX | 446 of 446, 3 only mine | 398 | 446 of 446 |
| OD | 375 of 375, 8 only mine | 375 | 375 of 375 |
| Noise (own code) | 1,448 of 1,448; 1 skipped in the book | 1,448 | the same |
| Book A / Book B | | | 1,132 of 1,132 / 2,205 of 2,205 |

**Sentences that leave room, and what they are worth (all years, 1 MNQ):**
1. *"average ... of the last 20 days"*, *"last 14 cash sessions"*: their code counts half days, the words do not say. O5 +$1,351 (11 trades), OD +$774 (8 trades). This alone flips the sign of OD in 2026.
2. *"it is not a Fed / CPI / jobs day"*: the code skips every row marked high in `data/news/events.csv`. See bug 1.
3. *"target 2 times that distance"*: from the close of the signal bar, not from the entry. 48 trades differ, $8 in total.

Over all 32 mixes of the readings, book A makes +24,161 to +28,590 in 2021-25 and +6,524 to +9,456 in 2026; B +11,504 to +14,148 and C +6,746 to +9,390 in 2026. No mix turns any book negative in any of the three periods. **Their reading sits near the top of the range; the lowest one still makes money.**

## Bugs to fix (I changed nothing in their files)
1. **The news list is wrong for the rule, at both ends.** `data/news/events.csv` has no CPI or jobs days before October 2023, so 16 trades the rule forbids were taken (+$594). From October 2026 it marks 9 more days as high (Fed minutes, ISM, ADP, GDP ...), so 3 allowed trades were skipped (saved $496). Total: book profit about $1,090 too high (3%). The paper log going forward will skip about twice as many days as the test did. The 48 missing dates (BLS schedule pages for 2021, 2022, 2023) are in `sim.py`; other work that uses this file has the same hole.
2. **"Without the 10 best trades" takes out 10 over all five years, not 10 in each period.** The report does not say so. Taking 10 out of each period (harsh, about 1 trade in 10 in 2026), Jan-Jun / Jul-Dec become A -4,423 / -3,023, B -5,096 / -31, C -4,814 / -1,675.
3. **"Every setting of the open drive lost in Jul-Dec" is only true for the settings they moved.** Moving the 5% limit to 2.5% or 10% gives +1,448 / +1,881 there; deciding the big gap at 9:55 or 10:05 makes money in Jan-Jun (+679 / +1,560). That is noise, not a better setting: do not tune to it.

My own mistake, found by the comparison: I first let book B take a trade against one still open in the same bar (2024-11-06 10:30, -$51). Theirs was right, mine is fixed. `mine_B.csv` is the file as first saved, before that fix.

## Attacks
| Attack | Result |
|---|---|
| Prices in % | none used: gaps, ranges and stops are points. With the contracts' raw prices on roll days A is +26,583 / +2,285 / +5,917, C +18,382 / +1,574 / +6,848 |
| Roll days, day after a half day | 20 trades +$1,185; 33 trades +$265 (day after a roll: 11 trades -$932): nothing hangs on them |
| Missing bars | none: 1,290 full sessions have all 78 bars, 47 half days are out, the 15 weekdays without a session are holidays |
| Entry bar, friendly or harsh | same result: no bar holds both stop and target. No stop in the entry bar: A +$241. 1-minute bars in 2026: all 231 trades end the same |
| Coin flip for the side, same times | as good, all years: A and B under 1 in 1,000, C 1 in 1,000. 2026 alone: A 11 in 100, B under 1, C 4 |
| Random time and side, same days | A, B, C under 1 in 1,000 (2026 alone: A 2 in 100, C 1, B under 1) |
| All trades moved 1 to 20 days later, before costs | average A +$794, B +$2,644, C +$1,482 against real +$42,037 / +$55,868 / +$31,597. Near zero as it should be; none of the 20 moves comes close (best +$17,826) |
| 23 settings one step away | all 23 make money in 2021-25. In 2026: big gap 5 of 5, first-hour break 9 of 9, **open drive 2 of 9** |
| **ES, 1 MES** (2025 / Jan-Jun / Jul-Dec 2026) | A **-927 / -197** / +2,465; B **-1,466 / -2,375** / +3,344; C **-670 / -178** / +3,542 |
| Look into the future | later bars turned to junk: 0 of 1,133 signals moved |
| Opposite sides at once | never in A or C. Once in five years in B, and the skip rule catches it |

**Is holding both sides allowed on MFFU? No**, not on one account, NQ and MNQ count as one, and across his own accounts must be treated as banned too (`research/lit/mffu_rules.json`). The three opening rules never clash: a stop always sat before the other side's entry. Up to 3 MNQ are open together on the same side (14 days in five years). LIT or ATLAS beside a book would clash; I did not recount their 99 and 29.

## Fresh Builder 50K, my own account model (10,000 one-year paths, corrected news list)
| Eval passes / first payout within a year, in 100 | Days like 2021-25 | Days like 2025-26 | Theirs |
|---|---|---|---|
| A as tested | 76 / 50 | 52 / 28 | 77 / 53, 56 / 33 |
| B as tested | 74 / 51 | 53 / 26 | 75 / 53, 55 / 30 |
| C as tested | 73 / 32 | 64 / 40 | 76 / 38, 69 / 46 |
| **A, B, C with half the edge** | 49 / 19, 47 / 19, 42 / 10 | 38 / 15, 37 / 12, 46 / 20 | - |
| A, B, C with no edge | 23 / 4, 21 / 4, 16 / 2 | 25 / 7, 24 / 4, 26 / 7 | - |

Their account numbers hold, mine are 1 to 6 points lower. On book A two days of 2025-26 were more than $1,000 down at some moment (worst $1,551), which stops the day there.

## Good enough?
My line written before the run (HOLDS, and passes clearly more often than with no edge) is met by **B and C, not by A**. I still say **paper only**, because that line does not cover how the rules were chosen:
- Strength by day: A 3.8, B 3.8, C 3.6, first-hour break alone 3.0. Allowing for every pair or trio from their list of 16, luck does as well 2 to 4 times in 100. Allowing for the old shelf of 128, nothing is proven. Their own softer test says 1 in 4.
- ES, the only other market on file, loses in 2025 and in Jan-Jun 2026 for all three books.
- 2023 made $784 to $3,229; half of 2026's profit came on 3 or 4 days out of 140 to 200.

**If one book goes on paper: C, or C plus the noise rule (that is B). Drop the open drive.** C has the best payout odds in 2025-26 days. This is a view after seeing 2026, not a proof.

## Not checked
25K accounts, $ a month after fees, the prop-side rules, their half-year walk-forward, their picking-luck test, his running accounts, `forward.py`, and anything they added after 31bb1bcc.

**Runs: about 70** (2 full readings, 9 single readings, 32 mixes that overlap them, 2 entry-bar, 7 fill and lateness, 23 neighbours, 1 ES, 1 corrected), none used to pick a setting.
Rerun: `git fetch origin night-1228-book && python -X utf8 research/night1228/check/all.py` (25 seconds). Files: `sim.py` (simulator), `compare.py`, `attack_a/b/c.py`, `corrected.py`, `verdict.py`.
