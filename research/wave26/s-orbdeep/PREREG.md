# s-orbdeep: pre-registration (written before the first run of this lane, Sat 2026-12-26)

**Question.** The one trade rule that stood in the red team: is it robust enough to earn a paper test, and what must 60 days of paper show? Research only.
Known already (same day, `research/wave26/s-redteam`): the base result, 240 neighbours, 1 to 3 ticks, and that caps with skipping hurt 2026. So those are repeats, not proof.
There is no untouched data before Dec 17, 2026.

## Rule card (base)
Not on a day with a high-impact release. Gap = 09:30 open minus the last regular-session close, at least 10% of the average day range of the last 20 sessions.
Range = high and low 09:30-10:30 New York. First 5-minute close beyond it in the gap's direction, 10:30 to 15:00, enter at the next bar's open.
Stop = the middle of the range. Goal = 2 times the distance from that close to the middle. Out at 15:55. One trade a day. Costs $1.90 a micro + 1 tick a fill. **1 micro** is the base size here.

Periods: A1 2021-10-18..2023, A2 2024-25, B1 2026 Jan-Jun, B2 2026 Jul 1..Dec 17. ES where it exists.

## Tests
1. **Neighbours, one knob at a time (26):** range length 30 45 50 55 65 70 75 90 min; gap 0 .05 .15 .20 .30; stop at 25% / 75% / far side of the range; goal 1 1.5 2.5 3 R / none; last entry 12:00 13:00 14:00; out 15:00 15:30.
2. **Shifted candles:** 2026 from 1-minute bars: 5-minute closes shifted 0-4 minutes. 2021-26 from 5-minute bars: 10-minute closes at 2 offsets, 15-minute at 3. The range stays 09:30-10:30.
3. **Slippage a fill:** 1, 2, 3 ticks, and the measured ATLAS fills (8 on entry, 1 on exit).
4. **Risk caps $100, $150, $250:** (a) skip a trade that does not fit; (b) shrink: the stop moves nearer so 1 micro risks the cap, goal price unchanged. Against no cap.
5. **Evals:** Builder 25K ($63) and 50K ($91.80), own model from the red team, 252 sessions, blocks of 5 days, 2,000 runs, by period: pass, first payout, and payout $ per $1 of fee. Sizes: 1 micro flat, cap $250 skip, cap $250 shrink, 20% / 40% of the room.
6. **Paper test:** the pass mark that a no-edge copy (random side, same days) passes at most 10% of the time in 60 sessions, and how often a true edge of the 2021-25 size passes it. Then the number of sessions for 80%.

## Verdict fixed now
**ROBUST** = all of: at least 21 of 26 neighbours make money in all four periods taken as A1+A2 and B1+B2 both > 0; every shifted version > 0 in 2021-25 and in 2026; > 0 in 2021-25 and in 2026 at 3 ticks
and at the measured fills; at least one $250-capped version > 0 in A1, A2, B1 and B2. Otherwise **FRAGILE**, with the failing lines named.
A paper test is proposed either way only as a yes / no. No live change can come out of this lane.
