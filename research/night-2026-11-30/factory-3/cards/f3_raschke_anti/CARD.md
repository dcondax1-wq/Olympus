# f3_raschke_anti: **NO**

When the slow stochastic line (%D) trends and the fast line (%K) pulls back toward it for 2 bars then hooks, the with-trend pullback resumes; a break of the hook bar's high/low catches a short leg (Raschke Anti).

- Spec `../night-research/factory-3/specs/f3_raschke_anti.py` (design hash aa98715788b4, pre-registered variants 2, picked #0 on 2026 Jan-Jun: `{"exit": "60m"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 44 | 1.72 | 43.2 | 1.06 | $173 | $28 | $-1,246 | 0.0 / 0.0 (None) | 0.0 / 30.5 |
| 2026 Jul-Nov (check) | 41 | 1.9 | 56.1 | 2.77 | $4,393 | $854 | $-830 | 20.4 / 0.0 (79.5) | 77.8 / 0.0 |
| 2021-25 (ref) | 596 | 2.74 | 44.0 | 0.96 | $-1,953 | $-38 | $-6,859 | 16.3 / 79.4 (99.0) | 20.1 / 78.1 |

- Placebo (direction flips, 637 hold-out trades): p 0.3234, Holm-adjusted in batch: 0.9702; real hold-out net $2,441 vs placebo median $-337.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.08 / ATLAS -0.047 / BLITZ 0.059; Sharpe 5.75 -> 5.77; net/DD 25.52 -> 24.59
  - CHECK: corr LIT -0.09 / ATLAS 0.248 / BLITZ 0.23; Sharpe 5.42 -> 5.82; net/DD 11.29 -> 14.26
  - REF: corr LIT 0.032 / ATLAS -0.018 / BLITZ 0.037; Sharpe 0.34 -> 0.26; net/DD 0.64 -> 0.43
- Signals 772: skipped busy 1, no fill 0, invalid stop/target 0, too wide for the $ risk 90, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 (picked) | `{"exit": "60m"}` | 44 | 1.06 | $173 |
| 1 | `{"exit": "1.5R"}` | 44 | 1.01 | $31 |

## Why

- PICK Jan-Jun not good enough (net $173, PF 1.06)
- 2021-25 fails (net $-1,953, PF 0.96)
- placebo p 0.9702 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
