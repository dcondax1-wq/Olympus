# f1_williams_vbo: **NO**

A 5m close more than k x the prior RTH range away from the RTH open marks a trend day on NQ; enter that side (first side only, 09:35-12:00) with the stop 1 tick beyond the RTH open and hold to the close (or 3R).

- Spec `../night-research/factory-1/specs/f1_williams_vbo.py` (design hash 65ec65fe1569, pre-registered variants 6, picked #3 on 2026 Jan-Jun: `{"k": 0.5, "exit": "3R"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $1000 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 68 | 2.66 | 55.9 | 1.97 | $14,544 | $2,386 | $-2,660 | 55.5 / 39.8 (13.0) | 36.7 / 59.4 |
| 2026 Jul-Nov (check) | 57 | 2.64 | 42.1 | 1.08 | $1,695 | $330 | $-7,821 | 20.4 / 66.7 (6.0) | 26.9 / 71.3 |
| 2021-25 (ref) | 552 | 2.54 | 52.9 | 1.27 | $50,897 | $983 | $-9,532 | 38.4 / 61.5 (14.0) | 32.4 / 67.5 |

- Placebo (direction flips, 609 hold-out trades): p 0.006, Holm-adjusted in batch: 0.024; real hold-out net $52,592 vs placebo median $718.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.094 / ATLAS -0.03 / BLITZ 0.242; Sharpe 5.75 -> 6.49; net/DD 25.52 -> 15.64
  - CHECK: corr LIT 0.019 / ATLAS -0.016 / BLITZ 0.292; Sharpe 5.42 -> 2.65; net/DD 11.29 -> 3.08
  - REF: corr LIT 0.004 / ATLAS -0.01 / BLITZ 0.217; Sharpe 0.34 -> 1.08; net/DD 0.64 -> 3.38
- Signals 679: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 2, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"k": 0.35, "exit": "close"}` | 96 | 1.24 | $7,757 |
| 1 | `{"k": 0.35, "exit": "3R"}` | 96 | 1.37 | $12,199 |
| 2 | `{"k": 0.5, "exit": "close"}` | 68 | 1.73 | $10,995 |
| 3 (picked) | `{"k": 0.5, "exit": "3R"}` | 68 | 1.97 | $14,544 |
| 4 | `{"k": 0.6, "exit": "close"}` | 55 | 1.23 | $3,071 |
| 5 | `{"k": 0.6, "exit": "3R"}` | 55 | 1.32 | $4,265 |

## Why

- CHECK Jul-Nov fails (net $1,695, PF 1.08)
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
