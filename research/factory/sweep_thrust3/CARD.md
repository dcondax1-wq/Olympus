# sweep_thrust3: **NO**

A 5m bar that takes out the prior 2-hour low (high) and is followed by three consecutive closes up (down) with a total thrust larger than normal shows displacement away from the swept liquidity; enter the thrust's close with the stop 1 tick beyond the sweep extreme.

- Spec `tools/factory/specs/sweep_thrust3.py` (design hash 0280cae6c4d3, pre-registered variants 4, picked #1 on 2026 Jan-Jun: `{"k": 0.6, "r": 3.0}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 37 | 1.45 | 43.2 | 1.1 | $379 | $62 | $-947 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 27 | 1.25 | 29.6 | 0.49 | $-1,520 | $-295 | $-1,847 | 0.0 / 0.0 (None) | 0.0 / 36.1 |
| 2021-25 (ref) | 437 | 2.01 | 40.0 | 0.95 | $-2,423 | $-47 | $-7,708 | 5.2 / 73.8 (246.5) | 18.7 / 77.6 |

- Placebo (direction flips, 464 hold-out trades): p 0.4311, Holm-adjusted in batch: 1.0; real hold-out net $-3,943 vs placebo median $-4,578.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.009 / ATLAS 0.11 / BLITZ -0.167; Sharpe 5.75 -> 5.62; net/DD 25.52 -> 16.2
  - CHECK: corr LIT 0.095 / ATLAS -0.161 / BLITZ -0.072; Sharpe 5.42 -> 4.69; net/DD 11.29 -> 6.69
  - REF: corr LIT -0.052 / ATLAS -0.036 / BLITZ 0.036; Sharpe 0.34 -> 0.27; net/DD 0.64 -> 0.45
- Signals 699: skipped busy 48, no fill 0, invalid stop/target 0, too wide for the $ risk 150, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"k": 0.6, "r": 2.0}` | 37 | 0.92 | $-314 |
| 1 (picked) | `{"k": 0.6, "r": 3.0}` | 37 | 1.1 | $379 |
| 2 | `{"k": 0.9, "r": 2.0}` | 10 | 0.87 | $-86 |
| 3 | `{"k": 0.9, "r": 3.0}` | 10 | 0.87 | $-86 |

## Why

- PICK Jan-Jun not good enough (net $379, PF 1.1)
- CHECK Jul-Nov fails (net $-1,520, PF 0.49)
- 2021-25 fails (net $-2,423, PF 0.95)
- 1.25 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
