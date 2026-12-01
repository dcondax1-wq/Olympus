# vix_stretch_long: **NO**

After a VIX panic (3 closes >= 5% over its 10-day SMA, or a +15% day) index futures mean-revert up; buying the first close above the 09:30-10:00 range waits for buyers and keeps the stop below the day's low.

- Spec `../night-research/factory-2/specs/vix_stretch_long.py` (design hash f3d22c223a72, pre-registered variants 4, picked #3 on 2026 Jan-Jun: `{"sig": "jump15", "exit": "2r"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $500 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 2 | 0.08 | 100.0 | 99.0 | $1,132 | $186 | $0 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 1 | 0.05 | 0.0 | 0.0 | $-129 | $-25 | $-129 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 19 | 0.09 | 52.6 | 1.34 | $657 | $13 | $-1,412 | 0.0 / 0.0 (None) | 24.4 / 33.2 |

- Placebo (direction flips, 20 hold-out trades): p 0.1956, Holm-adjusted in batch: 0.5448; real hold-out net $528 vs placebo median $-644.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.028 / ATLAS -0.033 / BLITZ 0.006; Sharpe 5.75 -> 5.94; net/DD 25.52 -> 26.4
  - CHECK: corr LIT None / ATLAS None / BLITZ None; Sharpe 5.42 -> 5.42; net/DD 11.29 -> 11.29
  - REF: corr LIT -0.018 / ATLAS -0.011 / BLITZ 0.007; Sharpe 0.34 -> 0.36; net/DD 0.64 -> 0.65
- Signals 31: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 9, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"sig": "stretch3", "exit": "eod"}` | 2 | 0.0 | $-687 |
| 1 | `{"sig": "stretch3", "exit": "2r"}` | 2 | 0.0 | $-687 |
| 2 | `{"sig": "jump15", "exit": "eod"}` | 2 | 99.0 | $1,076 |
| 3 (picked) | `{"sig": "jump15", "exit": "2r"}` | 2 | 99.0 | $1,132 |

## Why

- PICK Jan-Jun not good enough (net $1,132, PF 99.0)
- CHECK Jul-Nov fails (net $-129, PF 0.0)
- 0.05 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 0.5448 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
