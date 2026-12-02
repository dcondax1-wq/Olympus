# lc_exhaustion_sweep: **NO**

Day range is forecastable (Market Brain 2026-12-02): once the session (18:00 ->) has already travelled k x the 14-day ADR, a new session extreme made at 10:30-11:30 (London close, European desks square up) that closes back inside is a stop run with no room left to extend; fade it. Stop 1 tick beyond the sweep bar's extreme, one target (session midpoint, or 2R).

- Spec `tools/factory/specs/lc_exhaustion_sweep.py` (design hash 2cfac202dbb2, pre-registered variants 4, picked #0 on 2026 Jan-Jun: `{"k": 0.7, "tgt": "mid"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-30, 1324 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 35 | 1.37 | 22.9 | 2.85 | $11,261 | $1,848 | $-3,838 | 28.1 / 45.3 (6.5) | 25.8 / 64.8 |
| 2026 Jul-Nov (check) | 25 | 1.15 | 12.0 | 0.58 | $-1,927 | $-371 | $-2,020 | 0.0 / 43.1 (None) | 10.1 / 78.0 |
| 2021-25 (ref) | 289 | 1.33 | 14.5 | 0.93 | $-3,797 | $-73 | $-19,462 | 24.3 / 72.2 (36.0) | 13.9 / 83.5 |

- Placebo (direction flips, 314 hold-out trades): p 0.4371, Holm-adjusted in batch: 1.0; real hold-out net $-5,724 vs placebo median $-7,081.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.051 / ATLAS 0.331 / BLITZ -0.032; Sharpe 5.75 -> 4.69; net/DD 25.52 -> 23.82
  - CHECK: corr LIT 0.087 / ATLAS -0.119 / BLITZ -0.104; Sharpe 5.42 -> 4.55; net/DD 11.29 -> 7.64
  - REF: corr LIT -0.006 / ATLAS -0.047 / BLITZ -0.082; Sharpe 0.34 -> 0.15; net/DD 0.64 -> 0.19
- Signals 350: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 1, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 (picked) | `{"k": 0.7, "tgt": "mid"}` | 35 | 2.85 | $11,261 |
| 1 | `{"k": 0.7, "tgt": "2r"}` | 35 | 1.59 | $2,368 |
| 2 | `{"k": 0.85, "tgt": "mid"}` | 26 | 3.01 | $8,942 |
| 3 | `{"k": 0.85, "tgt": "2r"}` | 26 | 1.43 | $1,326 |

## Why

- CHECK Jul-Nov fails (net $-1,927, PF 0.58)
- 2021-25 fails (net $-3,797, PF 0.93)
- 1.15 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
