# vwap_fade: **NO**

A 5m bar that pokes outside the RTH VWAP +-k sd band and the next close back inside is a failed extension; fade it to VWAP with the stop 1 tick beyond the poke's extreme.

- Spec `tools/factory/specs/vwap_fade.py` (design hash 7bc4734573b4, pre-registered variants 4, picked #0 on 2026 Jan-Jun: `{"k": 2.0, "max_day": 1}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 89 | 3.48 | 32.6 | 0.87 | $-1,660 | $-272 | $-4,550 | 13.3 / 50.0 (25.0) | 26.6 / 53.9 |
| 2026 Jul-Nov (check) | 74 | 3.43 | 45.9 | 1.13 | $1,027 | $200 | $-2,583 | 0.0 / 47.2 (None) | 13.9 / 55.6 |
| 2021-25 (ref) | 807 | 3.71 | 41.3 | 0.8 | $-21,254 | $-411 | $-24,038 | 6.4 / 89.7 (34.5) | 11.9 / 86.8 |

- Placebo (direction flips, 881 hold-out trades): p 0.8483, Holm-adjusted in batch: 0.8483; real hold-out net $-20,227 vs placebo median $-12,795.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.033 / ATLAS 0.033 / BLITZ 0.075; Sharpe 5.75 -> 4.97; net/DD 25.52 -> 14.31
  - CHECK: corr LIT -0.107 / ATLAS -0.056 / BLITZ -0.074; Sharpe 5.42 -> 4.88; net/DD 11.29 -> 7.19
  - REF: corr LIT 0.046 / ATLAS 0.014 / BLITZ -0.069; Sharpe 0.34 -> -0.25; net/DD 0.64 -> -0.31
- Signals 983: skipped busy 0, no fill 2, invalid stop/target 2, too wide for the $ risk 9, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 (picked) | `{"k": 2.0, "max_day": 1}` | 89 | 0.87 | $-1,660 |
| 1 | `{"k": 2.5, "max_day": 1}` | 41 | 0.68 | $-1,829 |
| 2 | `{"k": 2.0, "max_day": 2}` | 143 | 0.78 | $-4,649 |
| 3 | `{"k": 2.5, "max_day": 2}` | 53 | 0.57 | $-3,224 |

## Why

- PICK Jan-Jun not good enough (net $-1,660, PF 0.87)
- 2021-25 fails (net $-21,254, PF 0.8)
- placebo p 0.8483 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
