# s-range: is tomorrow's NQ range predictable, and is it worth money? (written BEFORE any run, 2026-12-26)

Research only: engine/, live models, sizing and arming are read only. No orders.

## Known before (not new evidence)
The intermarket hub's ridge model already forecasts the next range a little better than the 20-day mean (error 116 vs 131 points, 12-02). 12-21
study1221: 13 of 20 gauges predict range, none direction; range-forecast breakouts and fades lost. s-days (tonight): no day type is worth
sitting out, big or small. Volatility-tilted sizes for the fleet were rejected 11-30. New here: a model of the range's own memory
(day / week / month, Corsi's HAR) that is updated at 02:00 and 09:29 with the range already made, and its use as ATLAS's goal, size and stop check.

## Forecast (code: `tools/range_forecast.py`, committed with this file)
Session = CME day 18:00-17:00; sessions without a cash session dropped, half days kept and flagged. Two targets: the full session's high minus low
and the 09:30-15:59 high minus low, points. y = log(range / mean of the prior 20). Ridge (penalty 5 on standard scores, never tuned), refit each month on
the past only, at least 250 sessions, so forecasts start about Nov 2022.
- M1 memory: yesterday, 5-day mean, over the 20-day mean; 20-day over its 250-day median. M2 = M1 + VXN one-day move and VIX, VIX change, VIX/VIX3M.
  M3 = M2 + Monday, Friday, CPI, jobs, PPI, Fed day, half day, day next to a holiday. All known at the prior evening.
- M4 = M3 + range and move made 18:00-01:59 against their own 20-day means. M5 = M3 + the same for 18:00-09:29. A forecast is never below the range already made.
- Compared with: mean of the last 20 (main), yesterday, the VXN one-day move times its past ratio, and the hub's model (same dates).
- Scores: mean error in points, share of days closer than the 20-day mean, share inside the 80% band (band from past errors), in 2022-25, 2026 Jan-Jun, 2026 Jul-Dec 22.
  p from 2,000 block draws (10 sessions) of the daily error gap. **Works = M3 has a smaller error than the 20-day mean in all three periods, p < 0.05.**

## Money (F = M4's full-session forecast, known at 02:00, before ATLAS's first entry; whole live ATLAS book as in atlas-levels / s-days, $250 a trade, costs A and B)
Before the first forecast everything stays live. Periods 2021-25, 2026 Jan-Jun, 2026 Jul 1-Dec 22.
- **Goal.** EMA and MACD aim at the 18:00 open plus / minus the VIX one-day move (banked at 8R, entry needs 1.5R). G1: that move = c x F, c = past mean(VIX move)
  / past mean(F), so the average goal is as far as today's and only the DAY differs. Neighbours 0.8c and 1.25c. G2: the nearer of G1 and the VIX goal. Control G0:
  the 20-day mean in place of F.
- **Size.** S1: $250 x clip(F / 20-day mean, 0.5, 1.5) (more on big days). S2: $250 x clip(20-day mean / F, 0.5, 1.5) (less on big days).
- **Stop room.** T1: skip a trade whose stop is in the smallest 20% of (stop / F) among past trades (100 past trades needed). Neighbours 10%, 30%. T2: skip the
  largest 20%. The stop itself stays 1 tick past the sweep.
Count: 11 money variants, 5 models x targets (8).
- Luck: G1 against 300 books whose day factors (goal move / VIX move) are slid in time inside each period; S by sliding F / mean 2,000 times; T by dropping the same number of random trades per period 2,000 times.

## Verdict (fixed now)
YES card only if a variant has more net $ than live in all three periods at costs A and B, luck p < 0.05 / 11 (Bonferroni), its neighbours better in 2021-25 too.
A useful forecast without a money rule is still delivered, as information: "a normal day is X, tomorrow looks like Y".
