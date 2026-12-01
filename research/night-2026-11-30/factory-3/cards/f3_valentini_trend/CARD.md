# f3_valentini_trend: **NO**

Once NQ is accepted outside the prior day's 70% value area (2 closes, volume on the break), the first shallow pullback that holds outside value continues toward the prior day's extreme (auction out of balance).

- Spec `../night-research/factory-3/specs/f3_valentini_trend.py` (design hash 0b2daeeb2eea, pre-registered variants 2, picked #1 on 2026 Jan-Jun: `{"vol_gate": false}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 75 | 2.93 | 26.7 | 1.02 | $259 | $42 | $-4,646 | 10.2 / 50.8 (17.0) | 13.3 / 85.2 |
| 2026 Jul-Nov (check) | 66 | 3.06 | 27.3 | 0.95 | $-566 | $-110 | $-4,254 | 10.2 / 45.4 (33.0) | 9.3 / 81.5 |
| 2021-25 (ref) | 662 | 3.05 | 20.2 | 0.47 | $-63,954 | $-1,236 | $-63,954 | 0.0 / 98.8 (None) | 0.5 / 99.1 |

- Placebo (direction flips, 728 hold-out trades): p 0.9581, Holm-adjusted in batch: 1.0; real hold-out net $-64,520 vs placebo median $-53,176.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.066 / ATLAS 0.113 / BLITZ 0.178; Sharpe 5.75 -> 5.16; net/DD 25.52 -> 15.34
  - CHECK: corr LIT -0.015 / ATLAS 0.178 / BLITZ 0.183; Sharpe 5.42 -> 3.68; net/DD 11.29 -> 5.42
  - REF: corr LIT -0.037 / ATLAS -0.028 / BLITZ -0.017; Sharpe 0.34 -> -1.45; net/DD 0.64 -> -0.91
- Signals 809: skipped busy 0, no fill 0, invalid stop/target 1, too wide for the $ risk 5, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"vol_gate": true}` | 72 | 0.91 | $-1,051 |
| 1 (picked) | `{"vol_gate": false}` | 75 | 1.02 | $259 |

## Why

- PICK Jan-Jun not good enough (net $259, PF 1.02)
- CHECK Jul-Nov fails (net $-566, PF 0.95)
- 2021-25 fails (net $-63,954, PF 0.47)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
