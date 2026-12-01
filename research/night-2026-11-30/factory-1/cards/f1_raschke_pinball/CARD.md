# f1_raschke_pinball: **NO**

After 2-day momentum exhaustion (LBR/RSI = RSI(3) of the 2-day RTH close change < 30 or > 70) the next session's break of its first-hour range in the reversal direction (10:30-13:00) carries to the close.

- Spec `../night-research/factory-1/specs/f1_raschke_pinball.py` (design hash 679f0133b5da, pre-registered variants 4, picked #1 on 2026 Jan-Jun: `{"lo": 30, "hi": 70, "exit": "2R"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $1000 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 18 | 0.7 | 61.1 | 1.91 | $2,277 | $374 | $-736 | 36.7 / 0.0 (90.0) | 71.9 / 1.6 |
| 2026 Jul-Nov (check) | 17 | 0.79 | 29.4 | 0.5 | $-2,001 | $-389 | $-2,690 | 0.0 / 49.1 (None) | 0.0 / 73.1 |
| 2021-25 (ref) | 165 | 0.76 | 50.9 | 1.1 | $4,228 | $82 | $-6,688 | 11.3 / 84.0 (51.0) | 25.6 / 73.9 |

- Placebo (direction flips, 182 hold-out trades): p 0.5729, Holm-adjusted in batch: 0.5729; real hold-out net $2,227 vs placebo median $3,593.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.012 / ATLAS 0.054 / BLITZ 0.039; Sharpe 5.75 -> 5.85; net/DD 25.52 -> 22.97
  - CHECK: corr LIT 0.051 / ATLAS 0.062 / BLITZ 0.087; Sharpe 5.42 -> 4.5; net/DD 11.29 -> 3.65
  - REF: corr LIT -0.016 / ATLAS 0.014 / BLITZ 0.139; Sharpe 0.34 -> 0.41; net/DD 0.64 -> 0.8
- Signals 202: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 2, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"lo": 30, "hi": 70, "exit": "close"}` | 18 | 1.87 | $2,165 |
| 1 (picked) | `{"lo": 30, "hi": 70, "exit": "2R"}` | 18 | 1.91 | $2,277 |
| 2 | `{"lo": 25, "hi": 75, "exit": "close"}` | 13 | 1.48 | $735 |
| 3 | `{"lo": 25, "hi": 75, "exit": "2R"}` | 13 | 1.48 | $735 |

## Why

- CHECK Jul-Nov fails (net $-2,001, PF 0.5)
- 0.79 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 0.5729 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
