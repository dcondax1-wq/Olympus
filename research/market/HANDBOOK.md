# How NQ moves: the measured handbook (2021-10 to 2026-12)

Every number is **A / B**: A = 2021-10-18 .. 2025-12-31 (1085 days), B = 2026-01-01 .. 2026-12-22 (252 days), with its sample size (n A / B). **Held** = it points the same way in both periods. Source: NQ futures 5-min bars (`data/NQ_5m.csv`), VIX, GEX, the verified CPI / NFP / FOMC / PPI calendar. Re-run: `python -X utf8 research/market/handbook.py && python -X utf8 research/market/render.py` (10 s) -> `handbook.json` (every number) + this page.

Money: 1 MNQ = $2 per point. **ADR** = the average RTH (09:30-16:00) range of the last 20 days; it is **621 pts ($1,242 per MNQ) today**, it was ~235 pts in 2021-25 and ~386 pts on a typical 2026 day. Sizes are in ADR so they stay true as NQ's price moves.

Research only. Trading is OFF. Nothing here is a strategy and nothing was switched on. This extends `research/discretion/ATLAS.md` (gap / open-type / level-touch facts live there and are not repeated) and uses a different split (2021-25 vs 2026).

## The 10 rules (each with its number and its 2026 check)

| # | Rule | Number (A / B) | Held in 2026? |
|---|---|---|---|
| 1 | The day's RTH high or low is almost always set in the first hour. After 10:30, one side is usually done: trade toward the side not yet made, not for a new extreme on both sides. | first hour (09:30-10:30) holds the high or low 78% / 86% (n 1046 / 244); holds BOTH only 3% / 7% | **yes** |
| 2 | The other extreme comes late, not at lunch. A new high or low between 11:00 and 15:00 is rare; the last 30 minutes is the second most likely place. | 15:30-16:00 holds the RTH high 20% / 14%, low 15% / 13%; the lunch session (12:00-13:30) holds the day's high 6% / 7%, low 8% / 5% (n 1046 / 244 days) | **yes** |
| 3 | Never fade a level that an open-drive is running toward. Sweeps of that level fail about 3 times in 4. | sweep of a level in the drive's path, fair reversal 28% / 28% (n 168 / 47) (normal 47% / 52%); 2R win 17% / 15%; expectancy after costs -0.62R / -0.61R per trade | **yes** |
| 4 | A sweep on its own is a coin flip. A 5-min bar that pokes a prior-day / overnight / London / Asia / prior-week level and closes back inside has NO edge by itself: it needs context (rules 3-6). | fair reversal 47% / 52% (n 1674 / 415); entry at the sweep close, stop 1 tick beyond: 1R win 44% / 44%, 2R win 30% / 32% (break-even 33%), -0.20R / -0.10R after costs | **yes** |
| 5 | No sweep fades at lunch (12:00-14:00): reversals there are the weakest of the day. | fair reversal 34% / 38% (n 113 / 26) vs normal 47% / 52% | **yes** |
| 6 | Do not fade an exhausted day. When RTH has already travelled more than 1.1x its normal range, a sweep keeps going more often than it turns. | sweep after > 1.1 ADR used: fair reversal 40% / 37% (n 81 / 19); -0.25R / -0.44R after costs | **yes** |
| 7 | An open-drive (first 30 min opens at one end and closes at the other) is the only pre-10:00 sign that changes the day type: more trend days, almost no reversal days. | after an open-drive: trend day 34% / 28% (n 178 / 39) (normal 27% / 21%), reversal day 3% / 5% (normal 10% / 11%), range day 8% / 5% (normal 15% / 20%) | **yes** |
| 8 | Size the day from yesterday and the overnight. A quiet yesterday or a quiet overnight means a smaller day: shrink targets. The first hour's direction says nothing about the afternoon's. | RTH range after a day < 0.6 ADR: 0.83 / 0.83 (n 157 / 34) ADR; after a small overnight (< 0.45 ADR): 0.77 / 0.83 (n 255 / 23) ADR; after a big overnight: 1.09 / 1.01; rest of day same way as the first hour only 56% / 52% (n 1046 / 244) | **yes** |
| 9 | Thursday is the biggest day of the week; do not assume event days are bigger in 2026. | Thursday RTH range 1.01 / 1.11 (n 205 / 49) ADR; FOMC days 1.27 / 0.94 (n 33 / 8) ADR, CPI days 1.08 / 0.86 (n 48 / 11) ADR, no-event days 0.90 / 0.92 | **yes** |
| 10 | Dec 23-31 is a quiet week: expect about 60% of a normal range and halve targets, but one year in five it breaks that (2024). | Dec 23-31 RTH range 0.63 ADR (n 25 days, 2021-25; 4 of 5 years under 0.8); Dec 1-22 0.92 / 0.77 (n 79 / 16) ADR. At today's ADR (621 pts) that is about 392 pts = $784 per MNQ for the whole RTH session | n/a (no Dec 23-31 in 2026 yet) |

## 3 surprises

1. 2026 is an overnight market. Asia (18:00-02:00) made the day's high on 28% of days and the low on 31% in 2026, against 16% / 21% in 2021-25. The overnight range is now 89% of the RTH range (was 66%), and RTH takes out BOTH overnight sides only 16% of days (was 28%). Not a data artifact: before the PC data seam (Jan 1 - Oct 16 2026, n 199) Asia held 26% / 32%.
2. A liquidity sweep is not a reversal signal by itself. Measured fairly (0.25 ADR each way from the sweep bar's close), it reverses 47% / 52% (n 1674 / 415), a coin flip, and the plain sweep-close entry loses -0.20R / -0.10R a trade after costs in both periods. The context decides: a sweep of a level an open-drive is heading toward reverses only 28% / 28% (-0.62R / -0.61R), the most stable number in the study.
3. Before 10:00 you cannot read the day type from the usual inputs. Overnight range, gap, VIX, GEX, prior-day type, weekday and news days each moved the odds of a trend / reversal / range day in one period but not the other. Only the open type held (open-drive: trend 34% / 28% vs 27% / 21%). The size of the day is far more predictable than its shape.

## 1. Session anatomy (the full 18:00-17:00 day)

Days with the whole session: n 1046 / 244. Full-day range median 292 pts / 514 pts; RTH range median 236 pts / 386 pts ($471 / $772 per MNQ). RTH covers 86% / 76% of the full range.

| Session (ET) | Its range as a share of the day's range (median) | Its range in points | Holds the day's HIGH | Holds the day's LOW | Same in both? |
|---|---|---|---|---|---|
| Asia 18:00-02:00 | 28% / 43% | 80 / 226 | 16% / 28% | 21% / 31% | no |
| London 02:00-08:00 | 35% / 38% | 98 / 192 | 12% / 10% | 13% / 12% | **yes** |
| NY pre-market 08:00-09:30 | 24% / 24% | 68 / 118 | 7% / 6% | 6% / 3% | **yes** |
| NY AM 09:30-12:00 | 63% / 61% | 179 / 307 | 24% / 22% | 24% / 24% | **yes** |
| Lunch 12:00-13:30 | 30% / 26% | 85 / 135 | 6% / 7% | 8% / 5% | **yes** |
| NY PM 13:30-16:00 | 40% / 28% | 111 / 154 | 24% / 19% | 20% / 14% | no |
| After close 16:00-17:00 | 12% / 12% | 34 / 66 | 12% / 9% | 9% / 10% | **yes** |

Plain reading: **NY AM (09:30-12:00) is the engine room**: it covers ~60% of the whole day's range and makes the high or low on about 1 day in 4. Lunch is dead (5-8%). The big change in 2026 is **Asia**: it now makes ~30% of the day's extremes (was 16-21%) and its range nearly tripled in points, so overnight levels matter more than they used to.

**Where the RTH high and low form (30-min bucket, share of days)**

| Bucket | High A / B | Low A / B |
|---|---|---|
| 09:30 | 30% / 32% | 32% / 37% |
| 10:00 | 9% / 10% | 10% / 14% |
| 10:30 | 6% / 4% | 6% / 8% |
| 11:00 | 4% / 7% | 4% / 6% |
| 11:30 | 3% / 6% | 5% / 2% |
| 12:00 | 3% / 4% | 4% / 2% |
| 12:30 | 3% / 2% | 4% / 4% |
| 13:00 | 3% / 3% | 3% / 3% |
| 13:30 | 3% / 5% | 4% / 3% |
| 14:00 | 4% / 2% | 4% / 1% |
| 14:30 | 6% / 3% | 4% / 2% |
| 15:00 | 7% / 7% | 5% / 4% |
| 15:30 | 20% / 14% | 15% / 13% |

**First hour vs the rest of the day**

| Fact | A / B | Held |
|---|---|---|
| First hour holds the RTH high or low | 78% / 86% (n 1046 / 244) | yes |
| First 30 min holds the high or low | 61% / 68% (n 1046 / 244) | yes |
| First hour holds BOTH (never broken later) | 3% / 7% (n 1046 / 244) | yes |
| First-hour range as a share of the RTH range (median) | 59% / 67% (n 1046 / 244) | yes |
| Last hour (15:00-16:00) holds the high or low | 47% / 38% (n 1046 / 244) | yes |
| 10:30-16:00 moves the same way as the first hour | 56% / 52% (n 1046 / 244) | yes, it is ~a coin flip in both |
| RTH takes out BOTH overnight sides | 28% / 16% (n 1046 / 244) | no: halved in 2026 |
| RTH stays inside the overnight range | 3% / 7% (n 1046 / 244) | doubled in 2026 |
| Overnight range / RTH range (median) | 66% / 89% (n 1046 / 244) | no: overnight is much bigger in 2026 |

## 2. Day types and what you can know before 10:00

- **trend**: |close-open| >= 60% of the RTH range and the close within 15% of the extreme in that direction
- **reversal**: first extreme (high or low) made before 12:00, >= 35% of the range from the open, and the close >= 25% of the range on the OTHER side of the open
- **double**: 09:30-11:30 range and 13:00-16:00 range overlap by <= 10% of the day's range (two separate areas), not trend / reversal
- **range**: |close-open| <= 25% of the range and the close in the middle half of the range
- **normal**: everything else

| Type | Share of days A / B | RTH range when it happens (ADR) | $ at today's ADR |
|---|---|---|---|
| trend | 27% / 21% (n 1026 / 244) | 1.08 / 1.09 | 675 pts = $1,350 |
| reversal | 10% / 11% (n 1026 / 244) | 0.88 / 0.94 | 566 pts = $1,132 |
| double | 7% / 9% (n 1026 / 244) | 1.20 / 1.22 | 751 pts = $1,502 |
| range | 15% / 20% (n 1026 / 244) | 0.77 / 0.79 | 484 pts = $968 |
| normal | 41% / 39% (n 1026 / 244) | 0.85 / 0.90 | 542 pts = $1,083 |

**Before 10:00: each input vs the day type** (share of days; **bold** = moved the same way in both periods by 5+ points; normal rates in the header)

| Known before 10:00 | n A / B | trend (27%/21%) | reversal (10%/11%) | range (15%/20%) | RTH range (ADR) |
|---|---|---|---|---|---|
| big ON (>0.75 ADR) | 315 / 156 | 25% / 20% | 8% / 12% | 15% / 21% | **1.09 / 1.01** |
| mid ON | 456 / 65 | 28% / 18% | 10% / 9% | 15% / 17% | 0.89 / 0.85 |
| small ON (<0.45 ADR) | 255 / 23 | 27% / 30% | 9% / 13% | 15% / 17% | **0.77 / 0.83** |
| flat open (+/-0.08 ADR) | 181 / 26 | 26% / 19% | 12% / 15% | 18% / 19% | 0.90 / 1.03 |
| gap down | 154 / 29 | 27% / 17% | 10% / 17% | 12% / 10% | 0.82 / 0.91 |
| gap down big (<-0.25 ADR) | 249 / 73 | 24% / 19% | 6% / 11% | 15% / 26% | 0.96 / 1.06 |
| gap up | 154 / 31 | 24% / 23% | 10% / 6% | 12% / 19% | 0.88 / 0.83 |
| gap up big (>0.25 ADR) | 288 / 85 | 31% / 24% | 10% / 9% | 15% / 18% | 0.96 / 0.90 |
| open above PDH | 234 / 55 | 26% / 22% | 9% / 11% | 15% / 22% | 0.90 / 0.81 |
| open below PDL | 168 / 55 | 22% / 29% | 7% / 7% | 14% / 20% | 0.96 / 1.06 |
| open inside prior range | 624 / 134 | 29% / 17% | 10% / 13% | 15% / 19% | 0.92 / 0.97 |
| VIX high (top third) | 329 / 91 | 26% / 26% | 10% / 14% | 14% / 24% | 0.98 / 0.98 |
| VIX low (bottom third of 1y) | 404 / 76 | 26% / 13% | 9% / 13% | 16% / 13% | 0.88 / 0.85 |
| VIX mid | 293 / 77 | 30% / 22% | 9% / 5% | 13% / 21% | 0.94 / 0.96 |
| GEX high (top third) | 427 / 52 | 24% / 17% | 8% / 6% | 17% / 19% | 0.87 / 0.94 |
| GEX low (bottom third of 1y) | 296 / 115 | 29% / 22% | 10% / 14% | 12% / 19% | 1.02 / 0.94 |
| GEX mid | 303 / 77 | 29% / 22% | 11% / 10% | 14% / 21% | 0.89 / 0.91 |
| CPI/NFP/FOMC day | 126 / 30 | 28% / 20% | 6% / 17% | 17% / 27% | 1.09 / 0.93 |
| no major event | 900 / 214 | 27% / 21% | 10% / 10% | 14% / 19% | 0.90 / 0.93 |
| prior day double | 75 / 22 | 24% / 27% | 1% / 27% | 20% / 9% | 0.95 / 0.91 |
| prior day normal | 412 / 92 | 26% / 12% | 11% / 11% | 16% / 24% | 0.90 / 0.91 |
| prior day range | 147 / 46 | 31% / 33% | 11% / 6% | 11% / 15% | 0.97 / 0.94 |
| prior day reversal | 95 / 26 | 30% / 23% | 12% / 8% | 10% / 15% | 0.89 / 0.89 |
| prior day trend | 266 / 51 | 28% / 24% | 8% / 8% | 15% / 24% | 0.92 / 1.01 |
| open type OA | 422 / 98 | 24% / 18% | 12% / 17% | 19% / 22% | 0.88 / 0.90 |
| open type OD | 178 / 39 | **34% / 28%** | **3% / 5%** | **8% / 5%** | 0.94 / 1.13 |
| open type ORR | 68 / 15 | **19% / 7%** | 9% / 7% | 15% / 7% | 0.89 / 0.91 |
| open type OTD | 358 / 92 | 28% / 23% | 10% / 8% | 12% / 25% | 0.98 / 0.90 |
| first 30 big (>0.40 ADR) | 506 / 169 | 29% / 22% | 10% / 11% | 14% / 18% | **1.05 / 1.04** |
| first 30 mid | 406 / 66 | 25% / 18% | 9% / 14% | 14% / 20% | **0.83 / 0.79** |
| first 30 min small (<0.25 ADR) | 114 / 9 | 25% / 22% | 7% / 0% | 18% / 44% | 0.65 / 0.54 |
| Fri | 204 / 47 | 28% / 19% | 8% / 15% | 14% / 17% | 0.95 / 0.94 |
| Mon | 192 / 47 | 23% / 19% | 14% / 6% | 18% / 15% | 0.82 / 0.97 |
| Thu | 205 / 49 | 31% / 22% | 11% / 10% | 11% / 22% | **1.01 / 1.11** |
| Tue | 214 / 51 | 25% / 22% | 7% / 12% | 14% / 28% | 0.90 / 0.86 |
| Wed | 211 / 50 | 28% / 22% | 8% / 12% | 16% / 16% | 0.95 / 0.90 |

Plain reading: **the shape of the day is mostly unknowable at 10:00; its size is not.** Only the open type moves the trend / reversal odds in both periods. The size inputs that held: a small overnight -> a smaller day, a big overnight or a big first 30 minutes -> a bigger day, and (section 4) a small yesterday -> a small today. VIX / GEX / gap / news / prior-day type: not stable for the day type.

**Prior day -> today** (share of days, A / B): a range day is followed by a trend day 31% / 33% (normal 27% / 21%) - same side in both, but under 5 points in A, so not counted as held.

## 3. Levels: how often they react, how far, and when a sweep reverses (the LIT question)

First RTH touch of each level from inside (opened beyond it = skipped). **Fair race** = from the touch bar's close, does price move 0.25 ADR back inside before 0.25 ADR beyond (a coin flip is 50%; 0.25 ADR = 155 pts = $311 today). **Sweep bar** = trades beyond and closes back inside. **Break bar** = closes beyond. Reaction = median move in the next 60 min, in ADR.

| Level | Touched | Sweep bar -> fair reversal | Break bar -> fair go | Back inside 60 min | Beyond 60 min |
|---|---|---|---|---|---|
| Prior-day high | 40% / 43% | 44% / 58% (n 127 / 33) | 49% / 49% (n 138 / 39) | 0.18 / 0.21 | 0.16 / 0.20 |
| Prior-day low | 37% / 32% | 46% / 32% (n 119 / 22) | 47% / 66% (n 173 / 35) | 0.22 / 0.25 | 0.22 / 0.33 |
| Prior close | 62% / 51% | 43% / 49% (n 272 / 53) | 46% / 36% (n 323 / 64) | 0.22 / 0.25 | 0.21 / 0.20 |
| Overnight high | 64% / 55% | 47% / 43% (n 268 / 54) | 51% / 48% (n 330 / 63) | 0.20 / 0.23 | 0.18 / 0.18 |
| Overnight low | 60% / 54% | 46% / 56% (n 270 / 69) | 52% / 36% (n 312 / 58) | 0.22 / 0.28 | 0.22 / 0.20 |
| London high | 66% / 65% | 42% / 60% (n 210 / 57) | 48% / 47% (n 275 / 64) | 0.19 / 0.27 | 0.19 / 0.20 |
| London low | 63% / 61% | 46% / 49% (n 247 / 65) | 52% / 51% (n 258 / 57) | 0.21 / 0.27 | 0.21 / 0.23 |
| Asia high | 62% / 54% | 52% / 58% (n 177 / 48) | 45% / 50% (n 219 / 38) | 0.22 / 0.25 | 0.18 / 0.21 |
| Asia low | 59% / 51% | 48% / 47% (n 183 / 47) | 48% / 40% (n 220 / 48) | 0.22 / 0.25 | 0.20 / 0.24 |
| Prior-week high | 20% / 14% | 45% / 18% (n 65 / 11) | 53% / 27% (n 57 / 11) | 0.16 / 0.18 | 0.14 / 0.13 |
| Prior-week low | 13% / 15% | 38% / 83% (n 47 / 12) | 50% / 41% (n 58 / 17) | 0.21 / 0.26 | 0.23 / 0.22 |
| Round 100 above the open | 73% / 81% | 45% / 45% (n 333 / 83) | 54% / 47% (n 356 / 106) | 0.20 / 0.27 | 0.20 / 0.24 |
| Round 100 below the open | 72% / 83% | 49% / 49% (n 334 / 85) | 52% / 50% (n 379 / 111) | 0.21 / 0.26 | 0.23 / 0.25 |
| IB high (after 10:30) | 62% / 58% | 42% / 48% (n 225 / 52) | 54% / 48% (n 284 / 66) | 0.14 / 0.15 | 0.14 / 0.14 |
| IB low (after 10:30) | 58% / 49% | 48% / 51% (n 245 / 39) | 50% / 45% (n 289 / 62) | 0.17 / 0.21 | 0.16 / 0.16 |

All levels: sweep bar -> fair reversal 46% / 50% (n 3122 / 730); break bar -> fair go 50% / 46% (n 3671 / 839). RTH open and VWAP retests: see ATLAS section 3 (open retouched 83% / 79%, VWAP 93% / 94%, both reject ~50%).

Plain reading: **no level is magic.** At every level a sweep bar and a break bar are both close to 50/50 from their close. Price typically travels ~0.2 ADR each way in the next hour (124 pts = $248 today), so there is room either way, but no free direction.

**When does a sweep reverse?** External levels only (prior day, overnight, London, Asia, prior week), n 1674 / 415 sweeps. The R test = enter at the sweep bar's close, stop 1 tick beyond its extreme (median stop 22 pts / 39 pts), target 2R; costs $3.50 a round trip.

| Condition at the sweep | Fair reversal A / B | 2R win A / B | Expectancy after costs (R) | Held |
|---|---|---|---|---|
| all sweeps | 47% / 52% (n 1674 / 415) | 30% / 32% | -0.20 / -0.10 | base |
| time: 09:30-10:30 | 48% / 52% (n 1243 / 317) | 30% / 32% | -0.21 / -0.10 | no |
| time: 10:30-12:00 | 48% / 53% (n 249 / 62) | 39% / 35% | 0.01 / -0.08 | no |
| time: 12:00-14:00 | 34% / 38% (n 113 / 26) | 21% / 34% | -0.53 / -0.05 | **yes** |
| time: 14:00-16:00 | 46% / 80% (n 69 / 10) | 32% / 27% | -0.18 / -0.26 | no |
| range used: 0.5-0.8 ADR used | 55% / 54% (n 351 / 104) | 31% / 33% | -0.20 / -0.11 | no |
| range used: 0.8-1.1 ADR used | 38% / 57% (n 138 / 49) | 34% / 42% | -0.12 / 0.18 | no |
| range used: <0.5 ADR used | 46% / 51% (n 1104 / 243) | 30% / 31% | -0.21 / -0.13 | no |
| range used: >1.1 ADR used | 40% / 37% (n 81 / 19) | 28% / 21% | -0.25 / -0.44 | **yes** |
| poke size: poke 0.02-0.05 ADR | 44% / 49% (n 604 / 139) | 26% / 31% | -0.31 / -0.14 | no |
| poke size: poke 0.05-0.10 ADR | 50% / 56% (n 275 / 73) | 38% / 33% | 0.08 / -0.05 | no |
| poke size: poke <0.02 ADR | 49% / 51% (n 693 / 166) | 31% / 32% | -0.22 / -0.14 | no |
| poke size: poke >0.10 ADR | 41% / 60% (n 102 / 37) | 28% / 40% | -0.19 / 0.16 | no |
| VIX: VIX high | 48% / 59% (n 544 / 150) | 34% / 31% | -0.09 / -0.13 | no |
| VIX: VIX low | 47% / 51% (n 685 / 131) | 26% / 32% | -0.37 / -0.11 | no |
| VIX: VIX mid | 46% / 46% (n 445 / 134) | 34% / 34% | -0.09 / -0.05 | no |
| open: no open-drive | 49% / 54% (n 1460 / 355) | 32% / 34% | -0.17 / -0.06 | no |
| open: open-drive AWAY from the level | 63% / 77% (n 46 / 13) | 42% / 62% | 0.15 / 0.82 | no |
| open: open-drive TOWARD the level | 28% / 28% (n 168 / 47) | 17% / 15% | -0.62 / -0.61 | **yes** |
| direction: level against the day's move | 48% / 47% (n 678 / 156) | 30% / 28% | -0.20 / -0.21 | no |
| direction: level on the side price is moving (with the day) | 46% / 55% (n 996 / 259) | 31% / 35% | -0.20 / -0.03 | no |
| other side: other side already taken | 48% / 59% (n 508 / 102) | 32% / 29% | -0.18 / -0.24 | no |
| other side: other side not taken | 47% / 50% (n 1166 / 313) | 30% / 34% | -0.21 / -0.05 | no |
| level: Asia | 51% / 53% (n 351 / 95) | 33% / 31% | -0.14 / -0.15 | no |
| level: London | 45% / 55% (n 451 / 121) | 29% / 31% | -0.25 / -0.14 | no |
| level: overnight | 47% / 51% (n 528 / 121) | 30% / 34% | -0.19 / -0.05 | no |
| level: prior day | 46% / 47% (n 237 / 55) | 32% / 36% | -0.16 / 0.00 | no |
| level: prior week | 43% / 52% (n 107 / 23) | 26% / 30% | -0.33 / -0.18 | no |
| news: event day | 52% / 64% (n 203 / 59) | 29% / 44% | -0.25 / 0.28 | no |
| news: normal day | 46% / 50% (n 1471 / 356) | 31% / 30% | -0.20 / -0.16 | no |

Two-condition search (best by A, shown on B; ~200 pairs tried, so expect a few lucky ones):

- VIX high & poke 0.05-0.10 ADR: fair reversal 55% / 61% (n 101 / 23), 0.40R / 0.54R after costs. **Candidate only**: found by searching, needs the full strategy-test protocol.
- AVOID 09:30-10:30 & open-drive TOWARD the level: fair reversal 27% / 25% (n 142 / 40), -0.60R / -0.68R.
- AVOID open-drive TOWARD the level & other side not taken: fair reversal 25% / 25% (n 133 / 40), -0.76R / -0.60R.
- AVOID open-drive TOWARD the level & VIX low: fair reversal 20% / 36% (n 73 / 14), -0.85R / -1.07R.
- AVOID <0.5 ADR used & open-drive TOWARD the level: fair reversal 18% / 19% (n 110 / 32), -0.80R / -0.68R.
- AVOID open-drive TOWARD the level & level against the day's move: fair reversal 4% / 8% (n 45 / 13), -0.96R / -1.05R.

Plain reading (the LIT question): **a sweep reverses when the market is not driving into it.** The one context that held hard in both periods is the open-drive: sweeps of levels the drive is heading toward fail ~3 in 4, sweeps of levels behind the drive reverse 63% / 77% (small sample). Lunch sweeps and sweeps on an already-exhausted day are worse than normal. This mechanical 5-min sweep entry is not LIT (LIT adds the VIX target band, sessions and its own filters), but it says the sweep itself carries no edge: any edge LIT has must come from the filters around it.

## 4. Volatility: weekday, month, events, holidays

| Weekday | RTH range (ADR) A / B | RTH range (% of price) |
|---|---|---|
| Mon | 0.82 / 0.97 (n 192 / 47) | 1.08% / 1.30% |
| Tue | 0.90 / 0.86 (n 214 / 51) | 1.16% / 1.25% |
| Wed | 0.95 / 0.90 (n 211 / 50) | 1.20% / 1.31% |
| Thu | 1.01 / 1.11 (n 205 / 49) | 1.36% / 1.49% |
| Fri | 0.95 / 0.94 (n 204 / 47) | 1.26% / 1.38% |

| Month | RTH range (ADR) A / B | RTH range (% of price) |
|---|---|---|
| 01 | 1.06 / 1.01 (n 81 / 20) | 1.28% / 1.03% |
| 02 | 0.93 / 1.08 (n 77 / 19) | 1.25% / 1.61% |
| 03 | 0.92 / 0.99 (n 87 / 22) | 1.46% / 1.51% |
| 04 | 0.97 / 0.83 (n 82 / 21) | 1.47% / 1.19% |
| 05 | 0.78 / 1.10 (n 86 / 20) | 1.19% / 1.31% |
| 06 | 0.90 / 1.07 (n 81 / 21) | 1.16% / 1.79% |
| 07 | 0.93 / 0.83 (n 81 / 22) | 1.03% / 1.52% |
| 08 | 0.89 / 0.64 (n 89 / 21) | 1.20% / 0.93% |
| 09 | 0.89 / 0.96 (n 82 / 21) | 1.07% / 0.87% |
| 10 | 0.95 / 0.99 (n 89 / 22) | 1.16% / 1.14% |
| 11 | 0.97 / 1.13 (n 87 / 19) | 1.15% / 2.15% |
| 12 | 0.86 / 0.77 (n 104 / 16) | 1.07% / 1.93% |

| Event day | RTH range (ADR) A / B | Full-day range (x 20-day avg) |
|---|---|---|
| cpi | 1.08 / 0.86 (n 48 / 11) | 1.13 / 0.79 |
| nfp | 1.03 / 0.94 (n 46 / 11) | 1.08 / 1.10 |
| fomc | 1.27 / 0.94 (n 33 / 8) | 1.21 / 1.00 |
| ppi | 0.93 / 1.04 (n 47 / 12) | 0.92 / 1.15 |
| none | 0.90 / 0.92 (n 855 / 203) | 0.90 / 0.93 |

| VIX at the prior close | RTH range (% of price) A / B | RTH range (ADR) |
|---|---|---|
| VIX 0-15 | 0.89% / 0.89% (n 251 / 19) | 0.88 / 0.83 |
| VIX 15-20 | 1.13% / 1.29% (n 403 / 165) | 0.93 / 0.92 |
| VIX 20-25 | 1.41% / 1.71% (n 208 / 37) | 0.86 / 0.97 |
| VIX 25-35 | 1.99% / 1.69% (n 156 / 22) | 1.01 / 0.94 |
| VIX 35-99 | 3.08% / 2.55% (n 8 / 1) | 1.42 / 1.06 |

Plain reading: VIX sets the size in **% of price** (VIX 15-20 -> ~1.1-1.3%, 25-35 -> ~1.7-2.0%), but relative to the 20-day ADR it changes little (the ADR already knows). Event days were bigger in 2021-25 (FOMC 1.27 ADR) and are **not** in 2026.

| Window | RTH range (ADR) A / B |
|---|---|
| Dec 23-31 | 0.63 / - (n 25 / 0) |
| Dec 1-22 | 0.92 / 0.77 (n 79 / 16) |
| Jan 1-5 | 1.02 / 1.32 (n 12 / 2) |
| Thanksgiving week (Mon-Fri) | 1.10 / 1.06 (n 15 / 3) |
| July 1-7 | 0.87 / 0.59 (n 13 / 4) |
| Day after a big day (> 1.5 ADR) | 1.08 / 0.99 (n 125 / 34) |
| Day after a small day (< 0.6 ADR) | 0.83 / 0.83 (n 157 / 34) |

**Dec 23-31, every year in the data** (half days 12-24 marked; type and size on the RTH session)

| Year | Days | Median RTH range (ADR) | Up days | Dec 23 open -> last close |
|---|---|---|---|---|
| 2021 | 6 | 0.52 | 2 | +0.70% |
| 2022 | 5 | 0.74 | 3 | +0.18% |
| 2023 | 4 | 0.53 | 2 | +0.05% |
| 2024 | 6 | 1.09 | 4 | -1.69% |
| 2025 | 6 | 0.52 | 3 | -0.71% |

| Day | RTH range (pts) | x ADR | Type | Close vs open |
|---|---|---|---|---|
| 2021-12-23 Thu | 180 | 0.55 | normal | +0.54% |
| 2021-12-27 Mon | 219 | 0.68 | trend | +1.05% |
| 2021-12-28 Tue | 156 | 0.49 | normal | -0.52% |
| 2021-12-29 Wed | 162 | 0.52 | range | -0.04% |
| 2021-12-30 Thu | 156 | 0.52 | reversal | -0.23% |
| 2021-12-31 Fri | 150 | 0.53 | reversal | -0.41% |
| 2022-12-23 Fri | 187 | 0.74 | reversal | +0.56% |
| 2022-12-27 Tue | 160 | 0.63 | trend | -0.90% |
| 2022-12-28 Wed | 238 | 0.95 | reversal | -0.89% |
| 2022-12-29 Thu | 215 | 0.85 | normal | +1.00% |
| 2022-12-30 Fri | 170 | 0.72 | trend | +0.76% |
| 2023-12-26 Tue | 106 | 0.60 | normal | +0.37% |
| 2023-12-27 Wed | 72 | 0.41 | reversal | +0.12% |
| 2023-12-28 Thu | 81 | 0.47 | normal | -0.28% |
| 2023-12-29 Fri | 169 | 1.01 | normal | -0.35% |
| 2024-12-23 Mon | 300 | 1.10 | reversal | +0.58% |
| 2024-12-24 Tue (half day) | 250 | 0.93 | short | +0.92% |
| 2024-12-26 Thu | 206 | 0.77 | range | +0.19% |
| 2024-12-27 Fri | 364 | 1.35 | normal | -0.60% |
| 2024-12-30 Mon | 318 | 1.16 | double | +0.01% |
| 2024-12-31 Tue | 306 | 1.08 | trend | -1.01% |
| 2025-12-23 Tue | 192 | 0.58 | trend | +0.62% |
| 2025-12-24 Wed (half day) | 108 | 0.35 | short | +0.26% |
| 2025-12-26 Fri | 101 | 0.33 | reversal | -0.12% |
| 2025-12-29 Mon | 171 | 0.59 | range | +0.13% |
| 2025-12-30 Tue | 126 | 0.46 | normal | -0.06% |
| 2025-12-31 Wed | 248 | 0.93 | trend | -0.84% |

Plain reading: the last week of the year runs at ~0.6 of a normal range in 4 of 5 years (n 25 days). 2024 was the exception (a big sell-off week). No reliable Santa drift: Dec 23 open -> year-end close was +0.7%, +0.2%, +0.1%, -1.7%, -0.7% (3 small ups, 2 bigger downs). For 2026 (ADR 621 pts) a 0.6-ADR day is ~373 pts = $745 per MNQ.

**ADR by year (median RTH range):** 2021 237 pts ($474, 1.18%), 2022 290 pts ($580, 1.72%), 2023 186 pts ($373, 1.04%), 2024 224 pts ($449, 1.03%), 2025 270 pts ($540, 1.10%), 2026 386 pts ($772, 1.34%)

## How this was measured

- One script, `research/market/handbook.py`, 5-min NQ bars, ET clock, trading day 18:00-17:00. Half days (< 70 RTH bars) are left out of the anatomy and day-type tables. Round numbers use true (not back-adjusted) prices.
- Context is from the day before (VIX close, GEX), so everything in section 2 is knowable before the open (open type at 10:00).
- Held = same direction vs the normal rate in both periods by >= 5 points with n >= 15 each. B is one year (about 245 days): small cells (n < 30) are shown but should be read as hints.
- Data seam: after 2026-10-16 the bars come from the PC's MNQ chart (same price, slightly wider wicks; `data/SEAMS.md`). Volume is used only inside one day (VWAP).

