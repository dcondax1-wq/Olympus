# pm_room_level_draw: **NO**

Day range is forecastable and which prior levels get taken is forecastable (Market Brain 2026-12-02), direction is not: so trade only TOWARD the nearest untaken level (prior-day high/low, overnight high/low) when the day still has range room (14-day ADR minus range so far) to reach it. At 13:30-15:15 a 5m close beyond the 12:30-13:30 range toward that level starts the draw; stop 1 tick beyond the base range's other side (or its middle), one target = the level.

- Spec `tools/factory/specs/pm_room_level_draw.py` (design hash 9ea6da0db644, pre-registered variants 4, picked #1 on 2026 Jan-Jun: `{"stop": "other", "minrr": 1.5}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-30, 1324 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 7 | 0.27 | 42.9 | 0.85 | $-47 | $-8 | $-316 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2026 Jul-Nov (check) | 5 | 0.23 | 20.0 | 0.08 | $-603 | $-116 | $-655 | 0.0 / 0.0 (None) | 0.0 / 0.0 |
| 2021-25 (ref) | 45 | 0.21 | 35.6 | 0.72 | $-1,106 | $-21 | $-2,266 | 0.0 / 47.3 (None) | 0.0 / 90.0 |

- Placebo (direction flips, 50 hold-out trades): p 0.9142, Holm-adjusted in batch: 1.0; real hold-out net $-1,709 vs placebo median $-139.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.004 / ATLAS -0.035 / BLITZ 0.003; Sharpe 5.75 -> 5.74; net/DD 25.52 -> 25.48
  - CHECK: corr LIT 0.087 / ATLAS 0.077 / BLITZ 0.052; Sharpe 5.42 -> 5.07; net/DD 11.29 -> 10.71
  - REF: corr LIT 0.007 / ATLAS -0.013 / BLITZ 0.01; Sharpe 0.34 -> 0.31; net/DD 0.64 -> 0.55
- Signals 59: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 2, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"stop": "other", "minrr": 1.0}` | 9 | 0.72 | $-171 |
| 1 (picked) | `{"stop": "other", "minrr": 1.5}` | 7 | 0.85 | $-47 |
| 2 | `{"stop": "mid", "minrr": 1.0}` | 12 | 0.16 | $-1,414 |
| 3 | `{"stop": "mid", "minrr": 1.5}` | 10 | 0.19 | $-1,174 |

## Why

- PICK Jan-Jun not good enough (net $-47, PF 0.85)
- CHECK Jul-Nov fails (net $-603, PF 0.08)
- 2021-25 fails (net $-1,106, PF 0.72)
- 0.23 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
