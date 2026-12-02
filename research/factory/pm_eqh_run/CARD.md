# pm_eqh_run: **NO**

Equal highs / lows get run more often than they hold (Market Brain 2026-12-02); when the day's RTH equal highs (lows) are still untaken at 13:30-15:15, the day still has range room to reach them and a 5m bar pushes toward them, price runs the pool. Stop 1 tick beyond the push's structure low (high), one target = the pool (fills only if it trades 1 tick through, i.e. the pool is really run).

- Spec `tools/factory/specs/pm_eqh_run.py` (design hash af11dd8ae879, pre-registered variants 4, picked #2 on 2026 Jan-Jun: `{"tol": 0.06, "minrr": 1.0}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-30, 1324 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 52 | 2.03 | 38.5 | 1.06 | $380 | $62 | $-2,390 | 2.3 / 26.6 (33.0) | 28.9 / 59.4 |
| 2026 Jul-Nov (check) | 46 | 2.11 | 21.7 | 0.57 | $-3,195 | $-616 | $-3,195 | 0.0 / 57.8 (None) | 0.0 / 68.8 |
| 2021-25 (ref) | 483 | 2.22 | 35.4 | 0.86 | $-9,665 | $-187 | $-11,107 | 2.8 / 92.9 (44.5) | 7.5 / 91.9 |

- Placebo (direction flips, 529 hold-out trades): p 0.7146, Holm-adjusted in batch: 1.0; real hold-out net $-12,860 vs placebo median $-9,618.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.062 / ATLAS -0.02 / BLITZ -0.056; Sharpe 5.75 -> 5.67; net/DD 25.52 -> 16.45
  - CHECK: corr LIT -0.052 / ATLAS -0.009 / BLITZ 0.028; Sharpe 5.42 -> 3.98; net/DD 11.29 -> 7.88
  - REF: corr LIT -0.014 / ATLAS -0.034 / BLITZ 0.022; Sharpe 0.34 -> 0.04; net/DD 0.64 -> 0.07
- Signals 581: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 0, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"tol": 0.03, "minrr": 1.0}` | 50 | 0.84 | $-1,080 |
| 1 | `{"tol": 0.03, "minrr": 2.0}` | 42 | 1.01 | $65 |
| 2 (picked) | `{"tol": 0.06, "minrr": 1.0}` | 52 | 1.06 | $380 |
| 3 | `{"tol": 0.06, "minrr": 2.0}` | 43 | 0.99 | $-52 |

## Why

- PICK Jan-Jun not good enough (net $380, PF 1.06)
- CHECK Jul-Nov fails (net $-3,195, PF 0.57)
- 2021-25 fails (net $-9,665, PF 0.86)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
