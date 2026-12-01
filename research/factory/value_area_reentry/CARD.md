# value_area_reentry: **NO**

When NQ opens the RTH session outside the prior day's 70% value area and the first 5m close back inside it confirms acceptance, price tends to travel to the far side of the value area (Market Profile 80% rule); stop 1 tick beyond the day's extreme so far.

- Spec `tools/factory/specs/value_area_reentry.py` (design hash c4e0319118da, pre-registered variants 4, picked #0 on 2026 Jan-Jun: `{"tgt": "far", "until": 690}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 10 | 0.39 | 40.0 | 0.93 | $-75 | $-12 | $-984 | 0.0 / 0.0 (None) | 0.0 / 37.5 |
| 2026 Jul-Nov (check) | 9 | 0.42 | 55.6 | 0.72 | $-213 | $-41 | $-346 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 220 | 1.01 | 56.8 | 1.5 | $8,252 | $159 | $-1,071 | 53.7 / 19.5 (313.0) | 65.2 / 21.3 |

- Placebo (direction flips, 229 hold-out trades): p 0.0719, Holm-adjusted in batch: 0.5033; real hold-out net $8,040 vs placebo median $2,189.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.083 / ATLAS -0.089 / BLITZ 0.065; Sharpe 5.75 -> 5.72; net/DD 25.52 -> 22.64
  - CHECK: corr LIT -0.153 / ATLAS 0.088 / BLITZ -0.079; Sharpe 5.42 -> 5.32; net/DD 11.29 -> 11.51
  - REF: corr LIT 0.001 / ATLAS 0.023 / BLITZ 0.017; Sharpe 0.34 -> 0.57; net/DD 0.64 -> 1.41
- Signals 378: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 139, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 (picked) | `{"tgt": "far", "until": 690}` | 10 | 0.93 | $-75 |
| 1 | `{"tgt": "far", "until": 840}` | 10 | 0.93 | $-75 |
| 2 | `{"tgt": "poc", "until": 690}` | 8 | 0.67 | $-245 |
| 3 | `{"tgt": "poc", "until": 840}` | 8 | 0.67 | $-245 |

## Why

- PICK Jan-Jun not good enough (net $-75, PF 0.93)
- CHECK Jul-Nov fails (net $-213, PF 0.72)
- 0.42 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 0.5033 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
