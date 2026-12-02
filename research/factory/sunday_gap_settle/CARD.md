# sunday_gap_settle: **NO**

Gaps back to the prior settle are forecastable by size (Market Brain 2026-12-02: < 0.1 ADR 91% fill, 0.25-0.5 ADR 46%). At the Sunday 18:00 reopen, a gap of g x ADR from Friday's 16:00 settle that has not filled after the first 15 / 30 minutes is faded back to the settle. Stop 1 tick beyond the gap-side extreme of the Sunday open so far, one target = Friday's settle, time exit 02:00 ET (before LIT's London window).

- Spec `tools/factory/specs/sunday_gap_settle.py` (design hash 822952b47df3, pre-registered variants 4, picked #0 on 2026 Jan-Jun: `{"g": [0.05, 0.25], "bars": 3}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-30, 1324 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 6 | 0.23 | 16.7 | 1.08 | $88 | $14 | $-673 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 4 | 0.18 | 0.0 | 0.0 | $-934 | $-180 | $-934 | 0.0 / 0.0 (None) | 0.0 / 8.3 |
| 2021-25 (ref) | 62 | 0.29 | 27.4 | 0.87 | $-1,347 | $-26 | $-5,445 | 34.0 / 41.6 (195.0) | 16.4 / 63.8 |

- Placebo (direction flips, 66 hold-out trades): p 0.2695, Holm-adjusted in batch: 1.0; real hold-out net $-2,280 vs placebo median $-3,863.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.004 / ATLAS -0.065 / BLITZ -0.067; Sharpe 5.75 -> 5.73; net/DD 25.52 -> 22.58
  - CHECK: corr LIT 0.092 / ATLAS 0.046 / BLITZ -0.037; Sharpe 5.42 -> 5.03; net/DD 11.29 -> 10.62
  - REF: corr LIT 0.001 / ATLAS -0.024 / BLITZ 0.077; Sharpe 0.34 -> 0.3; net/DD 0.64 -> 0.52
- Signals 72: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 0, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 (picked) | `{"g": [0.05, 0.25], "bars": 3}` | 6 | 1.08 | $88 |
| 1 | `{"g": [0.05, 0.25], "bars": 6}` | 7 | 0.67 | $-357 |
| 2 | `{"g": [0.1, 0.5], "bars": 3}` | 9 | 0.03 | $-1,478 |
| 3 | `{"g": [0.1, 0.5], "bars": 6}` | 8 | 0.22 | $-966 |

## Why

- PICK Jan-Jun not good enough (net $88, PF 1.08)
- CHECK Jul-Nov fails (net $-934, PF 0.0)
- 2021-25 fails (net $-1,347, PF 0.87)
- 0.18 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
