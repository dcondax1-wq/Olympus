# wide_overnight_mid_revert: **NO**

A wide overnight range (>= k x daily ATR) that leaves the 09:30 open in its top / bottom quarter is stretched globex inventory; once RTH closes a 5m bar back through the 09:30 open (09:45-11:00), price tends to rotate to the overnight midpoint.

- Spec `tools/factory/specs/wide_overnight_mid_revert.py` (design hash 44a4d2ebda3a, pre-registered variants 4, picked #2 on 2026 Jan-Jun: `{"k": 0.9, "tgt": "mid"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-12-04, 1328 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 5 | 0.2 | 80.0 | 7.03 | $1,325 | $217 | $-220 | 0.0 / 0.0 (None) | 7.8 / 0.0 |
| 2026 Jul-Nov (check) | 9 | 0.41 | 11.1 | 0.41 | $-887 | $-171 | $-1,493 | 0.0 / 0.0 (None) | 0.0 / 41.3 |
| 2021-25 (ref) | 32 | 0.15 | 62.5 | 2.78 | $3,830 | $74 | $-453 | 27.6 / 0.0 (815.0) | 66.5 / 0.0 |

- Placebo (direction flips, 41 hold-out trades): p 0.0858, Holm-adjusted in batch: 0.1716; real hold-out net $2,942 vs placebo median $793.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.072 / ATLAS -0.031 / BLITZ -0.055; Sharpe 5.75 -> 5.99; net/DD 25.52 -> 26.55
  - CHECK: corr LIT -0.085 / ATLAS 0.042 / BLITZ -0.013; Sharpe 5.42 -> 5.15; net/DD 11.29 -> 8.36
  - REF: corr LIT 0.157 / ATLAS 0.022 / BLITZ -0.006; Sharpe 0.34 -> 0.45; net/DD 0.64 -> 0.96
- Signals 65: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 19, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"k": 0.6, "tgt": "mid"}` | 16 | 1.75 | $948 |
| 1 | `{"k": 0.6, "tgt": 2.0}` | 16 | 1.09 | $180 |
| 2 (picked) | `{"k": 0.9, "tgt": "mid"}` | 5 | 7.03 | $1,325 |
| 3 | `{"k": 0.9, "tgt": 2.0}` | 5 | 6.66 | $1,245 |

## Why

- CHECK Jul-Nov fails (net $-887, PF 0.41)
- 0.41 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 0.1716 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
