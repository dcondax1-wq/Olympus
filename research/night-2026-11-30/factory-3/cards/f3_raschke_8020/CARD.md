# f3_raschke_8020: **NO**

After an 80-20 one-way RTH day, a next-morning push beyond that day's extreme that fails back inside the range is exhaustion; fading it to the prior midpoint pays.

- Spec `../night-research/factory-3/specs/f3_raschke_8020.py` (design hash aabc05ce8d61, pre-registered variants 2, picked #1 on 2026 Jan-Jun: `{"tgt": "2R"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 7 | 0.27 | 28.6 | 0.56 | $-404 | $-66 | $-542 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 2 | 0.09 | 0.0 | 0.0 | $-287 | $-56 | $-287 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 82 | 0.38 | 37.8 | 0.87 | $-1,209 | $-23 | $-2,265 | 0.0 / 12.2 (None) | 3.0 / 67.1 |

- Placebo (direction flips, 84 hold-out trades): p 0.6527, Holm-adjusted in batch: 1.0; real hold-out net $-1,496 vs placebo median $-550.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.052 / ATLAS 0.011 / BLITZ -0.005; Sharpe 5.75 -> 5.67; net/DD 25.52 -> 23.11
  - CHECK: corr LIT None / ATLAS None / BLITZ None; Sharpe 5.42 -> 5.42; net/DD 11.29 -> 11.29
  - REF: corr LIT -0.067 / ATLAS -0.013 / BLITZ 0.054; Sharpe 0.34 -> 0.3; net/DD 0.64 -> 0.57
- Signals 116: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 25, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"tgt": "mid"}` | 7 | 0.05 | $-1,090 |
| 1 (picked) | `{"tgt": "2R"}` | 7 | 0.56 | $-404 |

## Why

- PICK Jan-Jun not good enough (net $-404, PF 0.56)
- CHECK Jul-Nov fails (net $-287, PF 0.0)
- 2021-25 fails (net $-1,209, PF 0.87)
- 0.09 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
