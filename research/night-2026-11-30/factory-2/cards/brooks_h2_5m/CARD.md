# brooks_h2_5m: **NO**

In a clean 5m NQ trend (rising EMA20, most closes above it) the second leg of a two-legged pullback near the EMA20 (Brooks H2/L2, strong signal bar) resumes the trend; stop 1 tick beyond the pullback extreme.

- Spec `../night-research/factory-2/specs/brooks_h2_5m.py` (design hash 5945784dbf7c, pre-registered variants 4, picked #1 on 2026 Jan-Jun: `{"n": 15, "tgt": "high"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $500 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 53 | 2.07 | 67.9 | 1.57 | $4,315 | $708 | $-1,540 | 44.5 / 0.0 (63.0) | 46.1 / 39.8 |
| 2026 Jul-Nov (check) | 39 | 1.81 | 41.0 | 0.44 | $-5,650 | $-1,099 | $-5,729 | 0.0 / 63.9 (None) | 0.0 / 95.4 |
| 2021-25 (ref) | 381 | 1.75 | 58.8 | 1.02 | $1,554 | $30 | $-10,506 | 11.3 / 86.2 (36.0) | 18.7 / 79.0 |

- Placebo (direction flips, 420 hold-out trades): p 0.4631, Holm-adjusted in batch: 0.5448; real hold-out net $-4,097 vs placebo median $-5,034.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.259 / ATLAS 0.092 / BLITZ -0.017; Sharpe 5.75 -> 5.63; net/DD 25.52 -> 16.94
  - CHECK: corr LIT 0.082 / ATLAS 0.109 / BLITZ 0.058; Sharpe 5.42 -> 2.75; net/DD 11.29 -> 2.98
  - REF: corr LIT -0.012 / ATLAS 0.008 / BLITZ 0.074; Sharpe 0.34 -> 0.3; net/DD 0.64 -> 0.61
- Signals 494: skipped busy 20, no fill 0, invalid stop/target 0, too wide for the $ risk 1, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"n": 15, "tgt": "2r"}` | 47 | 1.07 | $804 |
| 1 (picked) | `{"n": 15, "tgt": "high"}` | 53 | 1.57 | $4,315 |
| 2 | `{"n": 12, "tgt": "2r"}` | 54 | 0.91 | $-1,198 |
| 3 | `{"n": 12, "tgt": "high"}` | 58 | 1.12 | $1,186 |

## Why

- CHECK Jul-Nov fails (net $-5,650, PF 0.44)
- 2021-25 fails (net $1,554, PF 1.02)
- placebo p 0.5448 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
