# vwap_reclaim_am: **NO**

After NQ spends several 5m closes on the wrong side of the RTH VWAP in the first two hours, the first close back through VWAP is the market accepting the opening-drive side again; trade the reclaim with the stop 1 tick beyond the pullback extreme.

- Spec `tools/factory/specs/vwap_reclaim_am.py` (design hash bc3880890561, pre-registered variants 4, picked #1 on 2026 Jan-Jun: `{"n": 3, "r": 2.5}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 62 | 2.42 | 46.8 | 1.84 | $4,897 | $803 | $-1,106 | 35.9 / 0.0 (51.0) | 46.9 / 21.1 |
| 2026 Jul-Nov (check) | 57 | 2.64 | 36.8 | 1.04 | $299 | $58 | $-1,654 | 0.0 / 0.0 (None) | 12.0 / 55.6 |
| 2021-25 (ref) | 776 | 3.57 | 36.5 | 1.04 | $3,958 | $76 | $-6,289 | 22.4 / 62.2 (73.0) | 23.2 / 74.7 |

- Placebo (direction flips, 833 hold-out trades): p 0.1297, Holm-adjusted in batch: 0.7782; real hold-out net $4,257 vs placebo median $-3,619.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT -0.003 / ATLAS 0.003 / BLITZ -0.005; Sharpe 5.75 -> 6.33; net/DD 25.52 -> 25.98
  - CHECK: corr LIT 0.142 / ATLAS -0.04 / BLITZ -0.038; Sharpe 5.42 -> 4.53; net/DD 11.29 -> 7.6
  - REF: corr LIT -0.001 / ATLAS 0.013 / BLITZ 0.017; Sharpe 0.34 -> 0.42; net/DD 0.64 -> 1.07
- Signals 1023: skipped busy 0, no fill 0, invalid stop/target 0, too wide for the $ risk 128, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"n": 3, "r": 1.5}` | 62 | 1.52 | $2,878 |
| 1 (picked) | `{"n": 3, "r": 2.5}` | 62 | 1.84 | $4,897 |
| 2 | `{"n": 6, "r": 1.5}` | 33 | 1.01 | $31 |
| 3 | `{"n": 6, "r": 2.5}` | 33 | 0.94 | $-247 |

## Why

- CHECK Jul-Nov fails (net $299, PF 1.04)
- 2021-25 fails (net $3,958, PF 1.04)
- placebo p 0.7782 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
