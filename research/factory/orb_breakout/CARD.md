# orb_breakout: **NO**

The first 5m close outside the NY opening range (09:30) starts a trend leg; stop 1 tick beyond the breakout bar's other extreme, one target in R.

- Spec `tools/factory/specs/orb_breakout.py` (design hash edbbe88caec0, pre-registered variants 4, picked #3 on 2026 Jan-Jun: `{"or_min": 30, "r": 3.0}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 109 | 4.26 | 33.9 | 1.22 | $3,305 | $542 | $-2,322 | 19.5 / 53.9 (68.0) | 28.1 / 64.1 |
| 2026 Jul-Nov (check) | 80 | 3.7 | 27.5 | 1.01 | $124 | $24 | $-2,781 | 2.8 / 26.9 (30.0) | 14.8 / 65.7 |
| 2021-25 (ref) | 967 | 4.45 | 27.3 | 0.89 | $-16,475 | $-318 | $-19,415 | 5.1 / 91.4 (22.0) | 16.0 / 83.6 |

- Placebo (direction flips, 1047 hold-out trades): p 0.3992, Holm-adjusted in batch: 0.7984; real hold-out net $-16,351 vs placebo median $-18,634.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.191 / ATLAS -0.189 / BLITZ 0.028; Sharpe 5.75 -> 6.39; net/DD 25.52 -> 23.58
  - CHECK: corr LIT 0.119 / ATLAS -0.062 / BLITZ 0.22; Sharpe 5.42 -> 3.73; net/DD 11.29 -> 4.45
  - REF: corr LIT -0.041 / ATLAS 0.039 / BLITZ 0.11; Sharpe 0.34 -> -0.14; net/DD 0.64 -> -0.22
- Signals 1180: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 24, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"or_min": 15, "r": 2.0}` | 115 | 0.98 | $-339 |
| 1 | `{"or_min": 15, "r": 3.0}` | 115 | 0.96 | $-685 |
| 2 | `{"or_min": 30, "r": 2.0}` | 109 | 1.12 | $1,634 |
| 3 (picked) | `{"or_min": 30, "r": 3.0}` | 109 | 1.22 | $3,305 |

## Why

- CHECK Jul-Nov fails (net $124, PF 1.01)
- 2021-25 fails (net $-16,475, PF 0.89)
- placebo p 0.7984 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
