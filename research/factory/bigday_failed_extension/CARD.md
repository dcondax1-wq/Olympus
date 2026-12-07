# bigday_failed_extension: **NO**

After an outsized RTH range day (>= g x the 20-day median range) the next morning tends to balance inside it: a push beyond the big day's RTH high / low that closes back inside on 5m is trapped breakout flow; fade it with the stop 1 tick beyond the push extreme.

- Spec `tools/factory/specs/bigday_failed_extension.py` (design hash 05f55d2d5ac0, pre-registered variants 4, picked #2 on 2026 Jan-Jun: `{"g": 1.8, "tgt": "mid"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-12-04, 1328 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 2 | 0.08 | 0.0 | 0.0 | $-242 | $-40 | $-242 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 2 | 0.09 | 0.0 | 0.0 | $-430 | $-83 | $-430 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 20 | 0.09 | 10.0 | 0.3 | $-2,473 | $-48 | $-2,719 | 0.0 / 44.3 (None) | 0.0 / 69.2 |

- Placebo (direction flips, 22 hold-out trades): p 0.8643, Holm-adjusted in batch: 0.8643; real hold-out net $-2,903 vs placebo median $-1,955.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.018 / ATLAS -0.06 / BLITZ 0.092; Sharpe 5.75 -> 5.71; net/DD 25.52 -> 25.33
  - CHECK: corr LIT 0.029 / ATLAS -0.085 / BLITZ -0.162; Sharpe 5.42 -> 5.33; net/DD 11.29 -> 11.1
  - REF: corr LIT 0.02 / ATLAS 0.022 / BLITZ 0.048; Sharpe 0.34 -> 0.26; net/DD 0.64 -> 0.49
- Signals 43: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 19, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"g": 1.5, "tgt": "mid"}` | 6 | 0.0 | $-1,043 |
| 1 | `{"g": 1.5, "tgt": 2.5}` | 6 | 0.0 | $-1,043 |
| 2 (picked) | `{"g": 1.8, "tgt": "mid"}` | 2 | 0.0 | $-242 |
| 3 | `{"g": 1.8, "tgt": 2.5}` | 2 | 0.0 | $-242 |

## Why

- PICK Jan-Jun not good enough (net $-242, PF 0.0)
- CHECK Jul-Nov fails (net $-430, PF 0.0)
- 2021-25 fails (net $-2,473, PF 0.3)
- 0.09 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 0.8643 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
