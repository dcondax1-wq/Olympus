# Why LIT wins and why it loses (Tue 2026-12-29, LIT exactly as the bot trades it, 1 MNQ, real fills, nothing tuned)

**Answer: LIT does not call the turn better than chance. It wins when the turn becomes a day-long run to the target, and that happened about twice as often as chance in 2026 and no more than chance in 2021-25.
The best evidence we have says LIT was fitted to 2026. It is a hint, not a verdict: the real 1-minute prices of 2021-25 are still missing.**

## 2026, real minutes: 134 trades, +$6,305
| How it ended | Trades | Money |
|---|---|---|
| Ran to the target | 25 | +$10,596 |
| Still up at the close | 9 | +$1,458 |
| Went our way, came back to breakeven | 39 | -$74 |
| Cut after 15 minutes | 15 | -$791 |
| Full stop | 46 | -$4,883 |

One trade in four pays for everything. The best 10 trades make $6,328, so the other 124 together make nothing.

## The two steps of a trade, against twins (same clock time, stop and target 1-20 sessions later, both sides)
| | 1. Goes +1R before the stop | 2. From there, reaches the target |
|---|---|---|
| Jan-Jun 2026 (rules picked here) | 59% (twins 46%) | 32% (17%) |
| Jul-Dec 2026 | **44% (45%): a coin flip** | **42% (20%)**, 10 of 24, luck about 1 in 90 |
| 2021-25, made-up minutes | 46% (45%): a coin flip | **15% (18%): chance** |
| 2026, the same kind of made-up minutes | 46% (45%) | 33% (18%) |

## Made-up minutes (each 5-minute bar cut into five with the shape of a real 2026 window)
- **The method failed its own check, so 2021-25 is a hint only:** on 2026 it gives $3,372 on average (5% to 95%: $1,569 to $5,114), the truth is $6,305. It closes 46% of the gap, the plan asked for 50%. The real result beats 299 of 300 fresh versions: the real minutes hold something extra, or 2026 was lucky or fitted.
- 2021-25: **-$5,180, -$100 a month, all 100 versions lose**; 2022 +$396, 2023 -$2,147, 2024 -$297, 2025 -$1,990.
- If real minutes added as much a trade as in 2026 (+$22), 2021-25 would be about +$220 a month; scaled to the smaller stops of those years, about +$110. So the honest range is **-$100 to +$220 a month**.
- With the same kind of minutes in both periods 2026 makes +$25 a trade and 2021-25 loses $7. So missing minutes do not explain the difference between the periods. The days do.

## The 1-minute entry against the 5-minute one, same 2026 days (+$6,305 against +$854)
67 setups taken by both: +$2,794 against +$1,599 (enters 6.6 points better, 6 minutes earlier, stop 6.6 points smaller). 67 setups only the 1-minute entry took: +$3,511, of which five trades +$2,930. 16 only the 5-minute one took: -$745.

## Is it just a wild market?
Partly. Quarters with a bigger daily range did better (link 0.62, luck 0.003), but that is mostly 2026 itself (0.35 before it). NQ moved 514 points a day in Apr-Jun 2025 and LIT lost $945; 444 in Jan-Mar 2022 and it lost $450.

## What it means
1. The entry has been polished for months. The entry is not where the money is.
2. Nothing here is a filter or a new rule, and none is proposed.
3. Decided by real 2021-25 minutes (read below): exam B (`research/night1228/oldyears/exam_b.py`) on the owner's own export.
4. Big gap + first-hour break made money in 2021-25 as well as in 2026 (`research/litcombo29`), so they stand ahead of LIT for the practice slot.

## Answer on real 1-minute prices, 2021-25: FAIL (12-29 12:00 PM ET, `PREREG_OUTSIDE.md` first, one reading)
Owner said yes to one free outside NQ file, private, for this question only. Check first: on 169 days of 2026 it gives the same result as our own minutes ($5,850 against $5,865, 98 of 104 trades identical). It covers 1,053 of 1,084 sessions of Oct 2021 - Dec 2025.
| 1 MNQ, real fills | Trades | Net | Up months |
|---|---|---|---|
| 2022 | 170 | +$1,822 | 8 of 12 |
| 2023 | 176 | -$2,320 | 3 of 12 |
| 2024 | 180 | +$2,458 | 7 of 12 |
| 2025 | 161 | -$2,241 | 3 of 12 |
| **All, Oct 2021 - Dec 2025** | **726** | **-$1,054, about -$21 a month** | 22 of 51 |
- Profit factor 0.95, worst drop $3,565, 12% of trades win, $5,974 lost without the ten best trades. Entering one minute later: -$2,523.
- Money above zero: luck 63%. Better than random twins: luck 43%. The 1-minute entry is not better than the 5-minute one over these years (-$598).
- So 2026 (+$6,305) was a good year for it, not proof. **LIT as it runs has no proven edge; it stays off.** The hint from the made-up minutes (-$100 a month) was too dark, the hope of +$220 was wrong too.
- The poster of the file names no origin, so exam B on the owner's own export can still confirm it. No change of any rule is proposed.

Files: `PREREG.md` (before the run), `run.py`, `results.json`; `extra.py`, `extra.json` (after it: twins for 2021-25, 300 fresh versions); `PREREG_OUTSIDE.md`, `outside.py`, `outside.json` (totals only, the file itself is private). About 134 + 657 trades looked at, 0 versions of LIT tried.
