# monday_weekend_gap: **NO**

Monday's 09:30 open that gaps from Friday's RTH close by a meaningful share of ATR fills more often than weekday gaps because weekend news is already priced in the Sunday session; once the first 30 minutes stop extending the gap, fade toward Friday's close.

- Spec `tools/factory/specs/monday_weekend_gap.py` (design hash 2848077dbdfc, pre-registered variants 4, picked #0 on 2026 Jan-Jun: `{"g": 0.1, "stop": "range"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 2 | 0.08 | 50.0 | 0.12 | $-142 | $-23 | $-162 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 4 | 0.19 | 25.0 | 0.64 | $-218 | $-42 | $-407 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 33 | 0.15 | 33.3 | 0.43 | $-2,576 | $-50 | $-2,823 | 0.0 / 16.0 (None) | 0.0 / 86.1 |

- Placebo (direction flips, 37 hold-out trades): p 0.9661, Holm-adjusted in batch: 1.0; real hold-out net $-2,794 vs placebo median $-227.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.064 / ATLAS 0.023 / BLITZ 0.037; Sharpe 5.75 -> 5.73; net/DD 25.52 -> 25.41
  - CHECK: corr LIT 0.025 / ATLAS 0.008 / BLITZ 0.002; Sharpe 5.42 -> 5.35; net/DD 11.29 -> 9.77
  - REF: corr LIT -0.019 / ATLAS 0.013 / BLITZ 0.053; Sharpe 0.34 -> 0.27; net/DD 0.64 -> 0.48
- Signals 52: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 13, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 (picked) | `{"g": 0.1, "stop": "range"}` | 2 | 0.12 | $-142 |
| 1 | `{"g": 0.25, "stop": "range"}` | 1 | 0.0 | $-162 |
| 2 | `{"g": 0.1, "stop": "bar1"}` | 2 | 0.12 | $-142 |
| 3 | `{"g": 0.25, "stop": "bar1"}` | 1 | 0.0 | $-162 |

## Why

- PICK Jan-Jun not good enough (net $-142, PF 0.12)
- CHECK Jul-Nov fails (net $-218, PF 0.64)
- 2021-25 fails (net $-2,576, PF 0.43)
- 0.19 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
