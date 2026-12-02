# lc_room_level_draw: **NO**

Day range is forecastable and which prior levels get taken is forecastable (Market Brain 2026-12-02), direction is not: so trade only TOWARD the nearest untaken level (prior-day high/low, overnight high/low) when the day still has range room (14-day ADR minus range so far) to reach it. At 10:30-11:30 (the London close) a 5m close beyond the 09:30-10:30 initial-balance range toward that level starts the draw; stop 1 tick beyond the base range's other side (or its middle), one target = the level.

- Spec `tools/factory/specs/lc_room_level_draw.py` (design hash 7b50219ef2ca, pre-registered variants 4, picked #1 on 2026 Jan-Jun: `{"stop": "other", "minrr": 1.5}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-30, 1324 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 1 | 0.04 | 0.0 | 0.0 | $-28 | $-5 | $-28 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 0 | 0.0 | - | - | $0 | $0 | $0 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 13 | 0.06 | 30.8 | 0.45 | $-571 | $-11 | $-822 | 0.0 / 0.0 (None) | 0.0 / 0.0 |

- Placebo (direction flips, 13 hold-out trades): p 0.8323, Holm-adjusted in batch: 1.0; real hold-out net $-571 vs placebo median $-114.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.023 / ATLAS 0.026 / BLITZ 0.02; Sharpe 5.75 -> 5.75; net/DD 25.52 -> 25.2
  - CHECK: corr LIT None / ATLAS None / BLITZ None; Sharpe 5.42 -> 5.42; net/DD 11.29 -> 11.29
  - REF: corr LIT 0.017 / ATLAS -0.056 / BLITZ 0.001; Sharpe 0.34 -> 0.32; net/DD 0.64 -> 0.61
- Signals 17: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 3, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"stop": "other", "minrr": 1.0}` | 2 | 0.0 | $-225 |
| 1 (picked) | `{"stop": "other", "minrr": 1.5}` | 1 | 0.0 | $-28 |
| 2 | `{"stop": "mid", "minrr": 1.0}` | 9 | 0.63 | $-439 |
| 3 | `{"stop": "mid", "minrr": 1.5}` | 6 | 0.25 | $-737 |

## Why

- PICK Jan-Jun not good enough (net $-28, PF 0.0)
- CHECK Jul-Nov fails (net $0, PF None)
- 2021-25 fails (net $-571, PF 0.45)
- 0.0 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
