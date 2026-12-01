# overnight_inventory_fade: **NO**

A one-sided overnight (18:00-09:25 ET) move that ends near its extreme leaves globex inventory that day traders unload at 09:30; when the first RTH 5m bar closes against the overnight direction, fade it with the stop 1 tick beyond that bar.

- Spec `tools/factory/specs/overnight_inventory_fade.py` (design hash 6448804ed16e, pre-registered variants 4, picked #3 on 2026 Jan-Jun: `{"k": 0.8, "r": 2.5}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 4 | 0.16 | 25.0 | 0.72 | $-167 | $-27 | $-405 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 5 | 0.23 | 40.0 | 1.56 | $321 | $62 | $-227 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 22 | 0.1 | 13.6 | 0.24 | $-2,814 | $-54 | $-2,814 | 0.0 / 50.8 (None) | 0.0 / 77.4 |

- Placebo (direction flips, 27 hold-out trades): p 0.8723, Holm-adjusted in batch: 1.0; real hold-out net $-2,493 vs placebo median $-1,267.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.047 / ATLAS 0.008 / BLITZ -0.244; Sharpe 5.75 -> 5.72; net/DD 25.52 -> 22.24
  - CHECK: corr LIT 0.001 / ATLAS 0.074 / BLITZ -0.235; Sharpe 5.42 -> 5.34; net/DD 11.29 -> 9.5
  - REF: corr LIT -0.001 / ATLAS -0.045 / BLITZ 0.01; Sharpe 0.34 -> 0.26; net/DD 0.64 -> 0.47
- Signals 36: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 5, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"k": 0.4, "r": 1.5}` | 17 | 0.49 | $-1,245 |
| 1 | `{"k": 0.4, "r": 2.5}` | 17 | 0.7 | $-734 |
| 2 | `{"k": 0.8, "r": 1.5}` | 4 | 0.43 | $-340 |
| 3 (picked) | `{"k": 0.8, "r": 2.5}` | 4 | 0.72 | $-167 |

## Why

- PICK Jan-Jun not good enough (net $-167, PF 0.72)
- 2021-25 fails (net $-2,814, PF 0.24)
- 0.23 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
