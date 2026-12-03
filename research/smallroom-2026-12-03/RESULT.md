# Small-room Builder 25K eval: RESULT (design: DESIGN.md, committed before the run; run.py -> results.json)

Start: +$882, $618 to pass, $375 room (floor held at +$507), session 20. 2,000 paths x 60 sessions, same paths every row,
costs in. "Dead" = room under the bots' $100 stop line (stuck) + floor touched (0 in every row: sizing never risks past the room).
V_funded = mean owner $ of a funded 25K (Z+A, 6 months): H1 $3,838, H2 $3,300, 2021-25 $217. EV = P(pass) x V - P(fail) x $63.

| span | variant | pass % | dead % | open at 60 % | median sessions to pass | EV $ | vs today (better/worse paths, Holm p) |
|---|---|---|---|---|---|---|---|
| H1 | V0 today | 88.3 | 6.2 | 5.5 | 6 | 3,391 | |
| H1 | V2 1 micro | 87.0 | 6.8 | 6.3 | 7 | 3,337 | 13/41, 0.002 (worse) |
| H1 | V3 LIT only | 87.2 | 3.8 | 9.0 | 9 | 3,349 | 147/169, 0.95 |
| H1 | V4 ATLAS SB-half | 88.3 | 6.2 | 5.5 | 6 | 3,391 | 0/0 (ATLAS is already 1 micro here) |
| H2 | V0 today | 70.8 | 6.5 | 22.7 | 7 | 2,335 | |
| H2 | V2 1 micro | 72.2 | 7.0 | 20.9 | 7 | 2,381 | 60/32, 0.03 |
| H2 | V3 LIT only | 68.5 | 4.5 | 27.1 | 10 | 2,260 | 238/283, 0.29 |
| H2 | V4 ATLAS SB-half | 71.0 | 7.0 | 21.9 | 7 | 2,345 | 13/7, 0.95 |
| 21-25 | V0 today | 32.6 | 51.6 | 15.8 | 9 | 71 | |
| 21-25 | V2 1 micro | 33.2 | 48.9 | 17.9 | 10 | 72 | 86/74, 0.95 |
| 21-25 | V3 LIT only | 28.3 | 45.5 | 26.2 | 12 | 61 | 225/311, 0.002 (worse) |
| 21-25 | V4 ATLAS SB-half | 33.3 | 50.6 | 16.1 | 10 | 72 | 29/15, 0.29 |

V1 SKIP: 0% pass in every span (room only grows by trading; the eval freezes, and MFFU's 7-day rule would need a keep-alive fill).
Sensitivity (results.json): room $250 and room $782 give the same ordering; nothing beats today in all three spans.

VERDICT (pre-registered rule): V2 NO (worse H1, better H2), V3 NO (fewer deaths but fewer passes, worse 2021-25), V4 NO
(no change: ATLAS already trades 1 micro at this room). Keep today's sizing. Nothing live changed.
