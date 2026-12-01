# f3_school_run: **NO**

Skipping the first 15 minutes of opening noise and trading the first break of the 09:45 5m bar's range (09:50 bar if the 09:45 bar is tiny) catches the morning trend leg with a stop a third of an ORB30 stop.

- Spec `../night-research/factory-3/specs/f3_school_run.py` (design hash f53eb5b1471f, pre-registered variants 3, picked #1 on 2026 Jan-Jun: `{"exit": "close", "cpr": false}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 94 | 3.67 | 35.1 | 1.23 | $2,479 | $407 | $-3,399 | 8.6 / 59.4 (48.0) | 39.1 / 50.0 |
| 2026 Jul-Nov (check) | 68 | 3.15 | 26.5 | 0.93 | $-588 | $-114 | $-3,021 | 0.9 / 39.8 (25.0) | 15.7 / 60.2 |
| 2021-25 (ref) | 1026 | 4.72 | 33.5 | 1.21 | $27,628 | $534 | $-10,837 | 48.4 / 47.0 (31.0) | 38.2 / 58.7 |

- Placebo (direction flips, 1094 hold-out trades): p 0.022, Holm-adjusted in batch: 0.088; real hold-out net $27,040 vs placebo median $5,368.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.017 / ATLAS 0.042 / BLITZ 0.16; Sharpe 5.75 -> 5.7; net/DD 25.52 -> 17.06
  - CHECK: corr LIT 0.013 / ATLAS 0.041 / BLITZ 0.53; Sharpe 5.42 -> 4.6; net/DD 11.29 -> 5.98
  - REF: corr LIT -0.011 / ATLAS -0.011 / BLITZ 0.147; Sharpe 0.34 -> 0.9; net/DD 0.64 -> 1.65
- Signals 1315: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 127, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"exit": "2R", "cpr": false}` | 94 | 1.21 | $2,109 |
| 1 (picked) | `{"exit": "close", "cpr": false}` | 94 | 1.23 | $2,479 |
| 2 | `{"exit": "2R", "cpr": true}` | 29 | 1.24 | $721 |

## Why

- CHECK Jul-Nov fails (net $-588, PF 0.93)
- placebo p 0.088 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
