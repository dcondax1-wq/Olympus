# pm_exhaustion_sweep: **NO**

Day range is forecastable (Market Brain 2026-12-02): once the session (18:00 ->) has already travelled k x the 14-day ADR, a new session extreme made at 13:30-15:25 (NY afternoon) that closes back inside is a stop run with no room left to extend; fade it. Stop 1 tick beyond the sweep bar's extreme, one target (session midpoint, or 2R).

- Spec `tools/factory/specs/pm_exhaustion_sweep.py` (design hash 743dd16f4766, pre-registered variants 4, picked #2 on 2026 Jan-Jun: `{"k": 1.0, "tgt": "mid"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-30, 1324 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 24 | 0.94 | 12.5 | 1.03 | $124 | $20 | $-3,319 | 3.1 / 68.0 (38.5) | 7.8 / 78.9 |
| 2026 Jul-Nov (check) | 19 | 0.87 | 15.8 | 0.37 | $-2,321 | $-447 | $-3,012 | 0.0 / 75.2 (None) | 0.0 / 93.6 |
| 2021-25 (ref) | 225 | 1.03 | 16.9 | 0.85 | $-6,486 | $-125 | $-15,488 | 22.0 / 74.7 (41.0) | 23.2 / 74.2 |

- Placebo (direction flips, 244 hold-out trades): p 0.7984, Holm-adjusted in batch: 1.0; real hold-out net $-8,807 vs placebo median $-2,237.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.05 / ATLAS -0.155 / BLITZ -0.107; Sharpe 5.75 -> 5.59; net/DD 25.52 -> 17.2
  - CHECK: corr LIT 0.105 / ATLAS 0.06 / BLITZ -0.129; Sharpe 5.42 -> 4.55; net/DD 11.29 -> 6.18
  - REF: corr LIT -0.03 / ATLAS -0.001 / BLITZ -0.135; Sharpe 0.34 -> 0.14; net/DD 0.64 -> 0.19
- Signals 269: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 1, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"k": 0.85, "tgt": "mid"}` | 30 | 0.95 | $-278 |
| 1 | `{"k": 0.85, "tgt": "2r"}` | 30 | 0.67 | $-1,567 |
| 2 (picked) | `{"k": 1.0, "tgt": "mid"}` | 24 | 1.03 | $124 |
| 3 | `{"k": 1.0, "tgt": "2r"}` | 24 | 0.47 | $-2,331 |

## Why

- PICK Jan-Jun not good enough (net $124, PF 1.03)
- CHECK Jul-Nov fails (net $-2,321, PF 0.37)
- 2021-25 fails (net $-6,486, PF 0.85)
- 0.87 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
