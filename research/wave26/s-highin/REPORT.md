# s-highin (wave 12-26, second round): is the day's high or low already in?

Research only, recorded NQ 5-minute bars, 1,290 full days 2021-10-18 to 2026-12-22. Nothing live changed, no card. PREREG 62b9a10f, ADDENDUM 2334c80f.

## In plain words
- **By 11:00 the day's high or low is already in on 86% of days** (one or both, 09:30-16:00); by 10:00 62%, by noon 94%. Which of the two it is, the clock does not say.
- **Distance says far more than the clock.** One "normal further move" (the average move still to come at that minute over the last 20 days) away from the high, the high has held
  roughly 55 to 70% of the time at any hour. A quarter to half a normal move away, it was beaten about 3 times in 4.
- **The odds are honest.** Learned on 2021-24 and checked on 2025-26: when they say 85%, it happened 86% of the time.
- **But it is arithmetic, not an edge.** Random prices with the same rhythm give the same odds: of 89 clock-and-distance cells, 0 differ from coin flips (average gap 1.8 points).
- **As an exit for ATLAS it fails:** 9 tries, 0 pass. Use it to read the chart calmly, not to trade.

## By the clock (regular session)
| time | high in | low in | one or both | both | random prices, one side | ES, one side |
|---|---|---|---|---|---|---|
| 10:00 | 30% | 33% | 62% | 0% | 30% | 30% |
| 10:30 | 39% | 44% | 80% | 4% | 41% | 39% |
| 11:00 | 44% | 51% | 86% | 9% | 47% | 46% |
| 11:30 | 49% | 56% | 91% | 14% | 52% | 52% |
| 12:00 | 53% | 60% | 94% | 19% | 56% | 57% |
| 12:30 | 56% | 63% | 96% | 24% | 60% | 61% |
| 13:00 | 59% | 67% | 97% | 28% | 63% | 65% |
| 13:30 | 62% | 70% | 98% | 34% | 67% | 68% |
| 14:00 | 65% | 73% | 98% | 40% | 70% | 72% |
| 14:30 | 69% | 76% | 99% | 46% | 74% | 76% |
| 15:00 | 74% | 80% | 100% | 55% | 79% | 80% |
| 15:30 | 81% | 85% | 100% | 66% | 84% | 86% |

The low is in a little more often than the high because NQ rose over these years. The 18:00-16:00 day is in `facts.json`.

## By distance: how often the high so far held to 16:00 (the low works the same way)
Distance = (high so far - price) / normal further move.
| time | under 0.1 | 0.1-0.25 | 0.25-0.5 | 0.5-0.75 | 0.75-1 | 1-1.5 | 1.5-2 | over 2 |
|---|---|---|---|---|---|---|---|---|
| 10:00 | 3% | 12% | 26% | 42% | 52% | 65% | 74% | - |
| 11:00 | 4% | 12% | 25% | 41% | 56% | 69% | 81% | 92% |
| 12:00 | 4% | 11% | 28% | 46% | 55% | 70% | 82% | 92% |
| 13:00 | 4% | 12% | 27% | 41% | 57% | 72% | 85% | 93% |
| 14:00 | 5% | 11% | 27% | 42% | 58% | 70% | 84% | 95% |
| 15:00 | 6% | 13% | 27% | 45% | 59% | 73% | 84% | 97% |

"-" = too few days. Counts per cell are in `facts.json`; the small file for the chart is `tools/web_public/nq/highin.json`.

## Which facts help (error on months not used for learning; lower is better)
| | clock only | + distance | + range so far against normal | + trend or balance |
|---|---|---|---|---|
| 2025 | 0.2106 | 0.1456 | 0.1416 | 0.1407 |
| 2026 Jan-Jun | 0.2051 | 0.1179 | 0.1166 | 0.1165 |
| 2026 Jul-Dec | 0.2032 | 0.1367 | 0.1337 | 0.1336 |

Distance cuts the error by 31 to 43%. Range so far helps a little in 2025 and Jul-Dec 2026, but Jan-Jun 2026 is not clear of luck, so by the plan it does not count.
Trend or balance adds next to nothing.

## The 9 ATLAS exits ($250 a trade, change in $ against today: 2021-25 / Jan-Jun / Jul-Oct 16 / Oct 17-Dec 22 2026)
Today's: net 19,000 / 21,326 / 4,884 / 5,000, PF 1.13 / 3.06 / 2.18, worst drawdown 12,810, ES -1,650.
| when the high on the goal side is probably in | change $ | PF | max DD $ | trades changed | luck (family p) | ES $ |
|---|---|---|---|---|---|---|
| out, 80% sure | -1,486 / -1,592 / -204 / +666 | 1.13 / 3.08 / 2.24 | 12,198 | 165 | 0.992 | 1,364 |
| out, 90% sure | -170 / -893 / -528 / +176 | 1.13 / 3.16 / 2.04 | 12,123 | 99 | 0.987 | 1,068 |
| out, 95% sure | +726 / +836 / -376 / -124 | 1.14 / 3.28 / 2.07 | 12,663 | 59 | 0.75 | -551 |
| out if at +1R or more, 80% sure | -748 / -992 / +14 / +635 | 1.12 / 3.0 / 2.18 | 11,631 | 54 | 0.98 | -601 |
| out if at +1R or more, 90% sure | -1,480 / -1,224 / +76 / -116 | 1.12 / 2.95 / 2.19 | 12,371 | 32 | 1.0 | -801 |
| out if at +1R or more, 95% sure | +1,067 / +214 / +58 / -116 | 1.14 / 3.09 / 2.19 | 11,842 | 20 | 0.284 | -1,427 |
| goal pulled in to that high, 80% sure | -804 / -412 / +0 / +0 | 1.12 / 3.02 / 2.18 | 12,702 | 12 | 1.0 | -1,830 |
| goal pulled in to that high, 90% sure | -415 / -412 / +0 / +0 | 1.13 / 3.02 / 2.18 | 12,883 | 8 | 1.0 | -1,650 |
| goal pulled in to that high, 95% sure | -72 / +0 / +0 / +0 | 1.13 / 3.06 / 2.18 | 12,883 | 2 | 0.999 | -1,650 |

Closest: out at +1R or more when 95% sure, +$1,067 / +$214 / +$58, but only 20 trades in five years, luck 0.284. Not real enough. With s-exit that makes 65 ATLAS exit tries tonight, 0 passes.
The full MFFU eval and payout run was not made for these nine: none passed. Only one gained in all three periods, and it failed the luck test.

## How sure
- The model used for the exits learned only from earlier days, refit every quarter from July 2022; before that the trades are as today.
- ES starts April 2025 (418 days) and moves with NQ, so it is only a partly independent check.
- Per cell the coin-flip check can miss a gap of a few points. A large habit would have shown.
- Half days are left out. The first run had a bug (every probability 0); it was found, fixed and is noted in ADDENDUM.md.

Re-run: `python -X utf8 research/wave26/s-highin/highin.py facts | exits | habit | table`; test `python -X utf8 -m tests.test_w26_s_highin`.
