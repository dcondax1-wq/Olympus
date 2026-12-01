# month_end_flow: **NO**

Pension / balanced funds rebalance at month end: after a strong NQ month they sell equities into the last two sessions, after a weak month they buy. Fade the month-to-date move from 13:30 into the close with a stop 1 tick beyond the afternoon extreme.

- Spec `tools/factory/specs/month_end_flow.py` (design hash d94afc2680dc, pre-registered variants 4, picked #1 on 2026 Jan-Jun: `{"th": 0.05, "sess": 2}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 6 | 0.23 | 0.0 | 0.0 | $-1,364 | $-224 | $-1,364 | 0.0 / 0.0 (None) | 0.0 / 65.6 |
| 2026 Jul-Nov (check) | 2 | 0.09 | 0.0 | 0.0 | $-443 | $-86 | $-443 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 34 | 0.16 | 14.7 | 0.59 | $-2,738 | $-53 | $-5,037 | 0.0 / 62.4 (None) | 10.8 / 75.3 |

- Placebo (direction flips, 36 hold-out trades): p 0.6627, Holm-adjusted in batch: 1.0; real hold-out net $-3,181 vs placebo median $-1,296.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.062 / ATLAS 0.033 / BLITZ -0.21; Sharpe 5.75 -> 5.48; net/DD 25.52 -> 20.7
  - CHECK: corr LIT 0.041 / ATLAS -0.048 / BLITZ -0.091; Sharpe 5.42 -> 5.2; net/DD 11.29 -> 10.87
  - REF: corr LIT 0.007 / ATLAS 0.035 / BLITZ 0.004; Sharpe 0.34 -> 0.25; net/DD 0.64 -> 0.44
- Signals 42: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 0, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"th": 0.03, "sess": 2}` | 8 | 0.0 | $-1,852 |
| 1 (picked) | `{"th": 0.05, "sess": 2}` | 6 | 0.0 | $-1,364 |
| 2 | `{"th": 0.03, "sess": 3}` | 10 | 0.0 | $-2,324 |
| 3 | `{"th": 0.05, "sess": 3}` | 8 | 0.0 | $-1,836 |

## Why

- PICK Jan-Jun not good enough (net $-1,364, PF 0.0)
- CHECK Jul-Nov fails (net $-443, PF 0.0)
- 2021-25 fails (net $-2,738, PF 0.59)
- 0.09 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
