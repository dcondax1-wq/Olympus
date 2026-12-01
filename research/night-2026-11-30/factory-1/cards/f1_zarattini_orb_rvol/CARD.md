# f1_zarattini_orb_rvol: **NO**

The colour of the first RTH 5m bar on NQ carries a direction signal about the size of costs; trading it only on high-relative-volume opens, with a stop no tighter than 0.10 ATR_d and a 10R / hold-to-close exit, keeps the fat right tail that a 2R cap throws away.

- Spec `../night-research/factory-1/specs/f1_zarattini_orb_rvol.py` (design hash 47bcd628d452, pre-registered variants 4, picked #3 on 2026 Jan-Jun: `{"r": 1.15, "floor": 0.1}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $500 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 29 | 1.13 | 34.5 | 0.85 | $-1,144 | $-188 | $-1,998 | 0.0 / 1.6 (None) | 0.8 / 59.4 |
| 2026 Jul-Nov (check) | 33 | 1.53 | 21.2 | 0.69 | $-2,976 | $-579 | $-3,387 | 0.0 / 62.0 (None) | 33.3 / 47.2 |
| 2021-25 (ref) | 239 | 1.1 | 29.3 | 1.32 | $23,209 | $448 | $-7,959 | 41.1 / 57.7 (35.0) | 31.4 / 67.7 |

- Placebo (direction flips, 272 hold-out trades): p 0.1357, Holm-adjusted in batch: 0.3714; real hold-out net $20,233 vs placebo median $6,883.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.017 / ATLAS 0.059 / BLITZ 0.086; Sharpe 5.75 -> 5.16; net/DD 25.52 -> 13.03
  - CHECK: corr LIT -0.067 / ATLAS 0.252 / BLITZ 0.208; Sharpe 5.42 -> 3.36; net/DD 11.29 -> 6.09
  - REF: corr LIT 0.041 / ATLAS -0.073 / BLITZ 0.157; Sharpe 0.34 -> 0.77; net/DD 0.64 -> 2.02
- Signals 302: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 1, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"r": 1.0, "floor": 0.0}` | 64 | 0.88 | $-2,270 |
| 1 | `{"r": 1.0, "floor": 0.1}` | 64 | 0.89 | $-2,025 |
| 2 | `{"r": 1.15, "floor": 0.0}` | 29 | 0.83 | $-1,262 |
| 3 (picked) | `{"r": 1.15, "floor": 0.1}` | 29 | 0.85 | $-1,144 |

## Why

- PICK Jan-Jun not good enough (net $-1,144, PF 0.85)
- CHECK Jul-Nov fails (net $-2,976, PF 0.69)
- placebo p 0.3714 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
