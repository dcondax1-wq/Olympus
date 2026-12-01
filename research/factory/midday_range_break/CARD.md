# midday_range_break: **NO**

After a directional morning (09:30-11:30), the 11:30-13:00 lunch range is a pause; a 5m close beyond it in the morning's direction between 13:00 and 15:00 restarts the trend. Stop 1 tick beyond the lunch range's other side or its midpoint; target in R.

- Spec `tools/factory/specs/midday_range_break.py` (design hash 2a7055ddecf5, pre-registered variants 4, picked #3 on 2026 Jan-Jun: `{"stop": "mid", "r": 2.5}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 50 | 1.95 | 38.0 | 0.93 | $-291 | $-48 | $-1,545 | 0.0 / 0.0 (None) | 1.6 / 32.8 |
| 2026 Jul-Nov (check) | 37 | 1.71 | 35.1 | 0.85 | $-492 | $-96 | $-1,315 | 0.0 / 0.0 (None) | 0.0 / 35.2 |
| 2021-25 (ref) | 471 | 2.17 | 46.3 | 1.22 | $9,320 | $180 | $-2,893 | 37.7 / 47.5 (148.5) | 29.3 / 59.9 |

- Placebo (direction flips, 508 hold-out trades): p 0.006, Holm-adjusted in batch: 0.048; real hold-out net $8,828 vs placebo median $-4,087.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.038 / ATLAS 0.041 / BLITZ 0.273; Sharpe 5.75 -> 5.57; net/DD 25.52 -> 19.54
  - CHECK: corr LIT -0.083 / ATLAS 0.183 / BLITZ 0.303; Sharpe 5.42 -> 5.03; net/DD 11.29 -> 9.52
  - REF: corr LIT 0.002 / ATLAS -0.043 / BLITZ 0.235; Sharpe 0.34 -> 0.6; net/DD 0.64 -> 1.4
- Signals 592: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 34, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"stop": "other", "r": 1.5}` | 21 | 0.66 | $-539 |
| 1 | `{"stop": "other", "r": 2.5}` | 21 | 0.64 | $-567 |
| 2 | `{"stop": "mid", "r": 1.5}` | 50 | 0.83 | $-696 |
| 3 (picked) | `{"stop": "mid", "r": 2.5}` | 50 | 0.93 | $-291 |

## Why

- PICK Jan-Jun not good enough (net $-291, PF 0.93)
- CHECK Jul-Nov fails (net $-492, PF 0.85)
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
