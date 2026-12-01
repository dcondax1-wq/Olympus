# f1_williams_oops: **NO**

An RTH open outside yesterday's RTH range that trades back inside it (first 5m close back through the prior low/high by 11:30) is a failed gap; trade toward the gap fill with the stop 1 tick beyond the day's extreme.

- Spec `../night-research/factory-1/specs/f1_williams_oops.py` (design hash 2081b27277a5, pre-registered variants 4, picked #2 on 2026 Jan-Jun: `{"g": 0.1, "tgt": "fill"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $1000 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 9 | 0.35 | 55.6 | 0.64 | $-921 | $-151 | $-1,805 | 0.0 / 14.1 (None) | 0.0 / 32.0 |
| 2026 Jul-Nov (check) | 5 | 0.23 | 80.0 | 10.75 | $1,646 | $320 | $-169 | 0.0 / 0.0 (None) | 89.8 / 0.0 |
| 2021-25 (ref) | 93 | 0.43 | 71.0 | 1.49 | $8,323 | $161 | $-2,385 | 44.4 / 42.9 (127.0) | 42.5 / 54.9 |

- Placebo (direction flips, 98 hold-out trades): p 0.1238, Holm-adjusted in batch: 0.3714; real hold-out net $9,969 vs placebo median $2,792.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.025 / ATLAS 0.058 / BLITZ 0.006; Sharpe 5.75 -> 5.41; net/DD 25.52 -> 21.88
  - CHECK: corr LIT -0.283 / ATLAS 0.022 / BLITZ 0.022; Sharpe 5.42 -> 5.4; net/DD 11.29 -> 11.15
  - REF: corr LIT -0.018 / ATLAS -0.034 / BLITZ 0.019; Sharpe 0.34 -> 0.56; net/DD 0.64 -> 1.44
- Signals 139: skipped busy 0, no fill 0, invalid stop/target 31, too wide for the $ risk 1, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"g": 0.0, "tgt": "fill"}` | 22 | 0.32 | $-5,544 |
| 1 | `{"g": 0.0, "tgt": "2R"}` | 28 | 0.84 | $-1,937 |
| 2 (picked) | `{"g": 0.1, "tgt": "fill"}` | 9 | 0.64 | $-921 |
| 3 | `{"g": 0.1, "tgt": "2R"}` | 12 | 0.52 | $-2,059 |

## Why

- PICK Jan-Jun not good enough (net $-921, PF 0.64)
- 0.23 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 0.3714 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
