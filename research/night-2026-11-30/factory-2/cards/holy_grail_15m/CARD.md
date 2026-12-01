# holy_grail_15m: **WATCH**

After an ADX>30 thrust makes a 20-bar extreme on NQ 15m, the FIRST pullback to the 15m EMA20 is bought/sold back into the trend once price takes out the touch bar; stop 1 tick beyond the pullback extreme.

- Spec `../night-research/factory-2/specs/holy_grail_15m.py` (design hash a42a68c7aa41, pre-registered variants 4, picked #3 on 2026 Jan-Jun: `{"adx": 25, "tgt": "2r"}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $500 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 33 | 1.29 | 51.5 | 1.79 | $4,917 | $807 | $-3,132 | 43.8 / 32.8 (40.5) | 50.8 / 32.8 |
| 2026 Jul-Nov (check) | 19 | 0.88 | 68.4 | 3.73 | $5,565 | $1,082 | $-892 | 63.9 / 0.0 (37.0) | 65.7 / 4.6 |
| 2021-25 (ref) | 279 | 1.28 | 43.0 | 0.95 | $-3,610 | $-70 | $-9,144 | 15.1 / 79.9 (64.0) | 22.2 / 75.9 |

- Placebo (direction flips, 298 hold-out trades): p 0.1816, Holm-adjusted in batch: 0.5448; real hold-out net $1,954 vs placebo median $-5,223.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.159 / ATLAS 0.064 / BLITZ 0.067; Sharpe 5.75 -> 5.81; net/DD 25.52 -> 15.6
  - CHECK: corr LIT -0.025 / ATLAS 0.057 / BLITZ 0.097; Sharpe 5.42 -> 6.47; net/DD 11.29 -> 15.32
  - REF: corr LIT 0.073 / ATLAS -0.012 / BLITZ 0.052; Sharpe 0.34 -> 0.22; net/DD 0.64 -> 0.47
- Signals 354: skipped busy 15, no fill 0, invalid stop/target 0, too wide for the $ risk 8, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"adx": 30, "tgt": "swing"}` | 20 | 1.4 | $1,057 |
| 1 | `{"adx": 30, "tgt": "2r"}` | 23 | 1.16 | $850 |
| 2 | `{"adx": 25, "tgt": "swing"}` | 30 | 1.42 | $1,575 |
| 3 (picked) | `{"adx": 25, "tgt": "2r"}` | 33 | 1.79 | $4,917 |

## Why

- 2021-25 fails (net $-3,610, PF 0.95)
- 0.88 trades/week on CHECK (want 1.5-5, owner 2-4)
- placebo p 0.5448 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
