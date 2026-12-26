---
title: NQ range forecast (2026-12-26) - tomorrow's high-to-low is guessed 12% better than the 20-day average the evening before, 18% at 02:00; no use of it makes ATLAS more money
family: second
date: 2026-12-26
status: rejected as a trading rule, kept as information (tools/range_forecast.py). second_model.json, account B, live_model*.json, sizing untouched.
summary: Walk-forward ridge on the range's own memory, VXN / VIX, weekday and release days. Average miss 119 points against 135 for the 20-day mean over 1,004 unseen days (02:00 update 110, 09:29 update 98); the site's existing model also misses by 119. 11 pre-registered uses for ATLAS (goal distance, size, stop room): 0 pass. Goal from the forecast +$4,835 / -$759 / -$587, luck 25 in 100.
runs: none (research/wave26/s-range/forecast.json, money.json)
---

# Tomorrow's NQ range can be forecast. It does not make ATLAS more money.

| Question | Answer |
|---|---|
| Can tomorrow's high-to-low be guessed better than "the last 20 days' average"? | **Yes, a bit.** Known the evening before, it misses by 119 points instead of 135 (12% better); known at 02:00 by 110 (18%), at 09:29 by 98 (27%) |
| Does it say up or down? | No |
| Does it make ATLAS more money as goal, size or stop check? | **No.** 0 of 11 ways pass. Nothing changes live |
| What he gets | One nightly number: `python tools/range_forecast.py`. For Mon Dec 28: about **382 points** (usual 694), between 245 and 612 on 80 of 100 days. It was made without the Dec 24 session, which is not in the data yet |
| Your steps | None |

NQ futures 5-minute bars, 1,004 days nobody's model had seen (Nov 2022 to Dec 22 2026), refit each month on the past only.

## The forecast
| Average miss, points | 20-day average | Evening before | At 02:00 | At 09:29 |
|---|---|---|---|---|
| 2022-25 | 116 | 100 | 93 | 84 |
| Jan-Jun 2026 | 167 | 156 | 143 | 124 |
| Jul-Dec 2026 | 217 | 197 | 179 | 157 |
| **All** | **135** | **119 points** | **110 points** | **98 points** |

- **The pass mark was missed at night, met at 02:00.** The evening number is better in all three periods and overall (luck under 1 in 2,000), but in each 2026 half alone luck is
  still 7 to 9 in 100. The 02:00 and 09:29 numbers are clear in every period (under 1 in 100). Part of their gain is plain: some of the day has already happened.
- **It is no better than the model the site already has** (119 against 119 points). What is new is the 02:00 and 09:29 update, the cash-session number, and an honest band.
- When it says "small day" (the lowest fifth), the day is 0.76 of usual and only 6 in 100 are big days. When it says "big day" (the top fifth), 1.32 of usual and 38 in 100 are big (a big day = 1.3 x usual).
- **What moves it most:** the options market's own number (VXN) first, the VIX curve next. A jobs day adds about 27%, a Fed day 22%, an inflation day 11%; a half day takes off 34%, a Monday 8%.
- Its 80% band really held 74 days in 100 over all years and 80 in 100 in both 2026 halves, so the page text prints the measured share.
- The 09:30-16:00 range alone is harder: 11% better overall, only 1% in Jan-Jun 2026.

## What it is worth to ATLAS ($ change against live, $250 a trade, costs in: 2021-25 / Jan-Jun 2026 / Jul-Dec 2026)
| Use | $ | Verdict |
|---|---|---|
| Goal distance from the forecast instead of VIX | +4,835 / -759 / -587 | No: loses both 2026 halves; shuffled days do as well in 25 of 100 tries |
| same, goal 20% nearer | +2,010 / -1,914 / +462 | No |
| same, goal 25% further | +4,194 / -122 / +841 | No |
| The nearer of the two goals | +2,820 / +214 / -27 | No |
| Goal from the plain 20-day average (the control) | +401 / +224 / +492 | Helps in all three but by about $18 a month; shuffled goals manage "all three" 26 times in 100 |
| Bigger size on big days | -2,860 / +416 / -218 | No |
| Smaller size on big days | +1,370 / +2,528 / +2,308 | No: luck 22 in 100, it risks more money in total, drawdown $12,620 -> $14,785, and with heavy fills 2021-25 gets worse |
| Skip the tightest fifth of stops for the day's size | +1,093 / -7,485 / -2,941 | No (10% and 30% cut-offs lose 2026 too) |
| Skip the widest fifth | -1,139 / -931 / -215 | No |

ATLAS's stops run from about 4% to 20% of the day's expected range, and no part of that span is clearly better: $32 / $59 / $48 / $17 / $35 a trade from tightest to widest fifth.
The live goal already follows VIX, which is the biggest part of this forecast. That is why knowing the range a little better adds so little.

Evals and first payouts were not simulated: nothing passed, so there is nothing to put on an account.

## Good uses that need no rule
- Plan the day: a 250-point goal is normal on a 700-point day and a stretch on a 380-point one.
- After 09:29, compare the range already made with the forecast: when the day has spent it, more is unusual.

## Checks
- Rules and forecast code committed before any score (28e16e8f). 8 forecast models and 11 money variants, all shown or in the json files.
- No peeking: future bars blown up threefold from the clock time on, the day's forecast does not move (`tests/test_w26_s-range.py`).
- ATLAS rebuilt here = the stored live route on every EMA (656) and MACD (400) trade.
- Limits: money tests start with the first forecast (Nov 2022); 2026 is 180 trades. The gauges stop at the evening close, so an overnight shock only shows at 02:00.

Run again: `score.py` (6 s), `money.py` (20 s), `money.py luck` (1 min).
