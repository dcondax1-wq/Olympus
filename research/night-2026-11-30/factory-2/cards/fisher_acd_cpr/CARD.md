# fisher_acd_cpr: **WATCH**

Two 5m closes beyond the 15-min opening range plus A (0.10-0.15 daily ATR), on the same side of the prior day's pivot range, mark accepted value and a trend day; hold to the close with the stop past the OR midpoint.

- Spec `../night-research/factory-2/specs/fisher_acd_cpr.py` (design hash bdfd371b99df, pre-registered variants 4, picked #0 on 2026 Jan-Jun: `{"a": 0.1, "gate": "any"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $500 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 76 | 2.97 | 53.9 | 1.25 | $2,496 | $410 | $-1,656 | 20.3 / 0.0 (57.5) | 28.1 / 60.9 |
| 2026 Jul-Nov (check) | 40 | 1.85 | 45.0 | 1.16 | $1,022 | $199 | $-1,586 | 0.0 / 0.0 (None) | 3.7 / 62.0 |
| 2021-25 (ref) | 582 | 2.68 | 48.5 | 1.21 | $21,495 | $415 | $-5,587 | 34.6 / 60.1 (36.0) | 34.2 / 63.0 |

- Placebo (direction flips, 622 hold-out trades): p 0.0359, Holm-adjusted in batch: 0.1436; real hold-out net $22,516 vs placebo median $2,433.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.007 / ATLAS -0.16 / BLITZ 0.42; Sharpe 5.75 -> 5.95; net/DD 25.52 -> 17.93
  - CHECK: corr LIT -0.083 / ATLAS -0.012 / BLITZ 0.424; Sharpe 5.42 -> 4.95; net/DD 11.29 -> 7.23
  - REF: corr LIT 0.0 / ATLAS 0.02 / BLITZ 0.243; Sharpe 0.34 -> 0.81; net/DD 0.64 -> 1.88
- Signals 724: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 26, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 (picked) | `{"a": 0.1, "gate": "any"}` | 76 | 1.25 | $2,496 |
| 1 | `{"a": 0.1, "gate": "narrow"}` | 19 | 2.06 | $2,071 |
| 2 | `{"a": 0.15, "gate": "any"}` | 57 | 0.98 | $-176 |
| 3 | `{"a": 0.15, "gate": "narrow"}` | 14 | 1.14 | $219 |

## Why

- placebo p 0.1436 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
