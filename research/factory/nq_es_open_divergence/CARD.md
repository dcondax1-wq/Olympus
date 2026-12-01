# nq_es_open_divergence: **NO**

When NQ and ES move apart in the first 25 minutes of RTH (one up, the other flat/down, or a big relative gap), the laggard/leader spread closes; trade NQ toward ES's direction at 09:55 with the stop 1 tick beyond NQ's opening range extreme.

- Spec `tools/factory/specs/nq_es_open_divergence.py` (design hash 631b26288ad0, pre-registered variants 4, picked #2 on 2026 Jan-Jun: `{"bp": 20, "r": 1.5}`)
- Data data/NQ_5m.csv (2021-10-18 -> 2026-11-27, 1323 sessions); costs $1.9/micro RT, entry slip 1 tk, stop/time exit 2 tk, target needs 1 tk through; $250 risk a trade (size follows the stop).

| split | trades | /week | win % | PF | net $ | $/month | max DD | 50K pass / fail % (median sessions) | 25K pass / fail % |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun (pick) | 38 | 1.48 | 26.3 | 0.44 | $-3,345 | $-549 | $-3,548 | 0.0 / 66.4 (None) | 0.0 / 97.7 |
| 2026 Jul-Nov (check) | 45 | 2.08 | 35.6 | 0.68 | $-2,052 | $-399 | $-3,609 | 0.0 / 88.0 (None) | 0.0 / 88.0 |
| 2021-25 (ref) | 39 | 0.18 | 23.1 | 0.35 | $-4,316 | $-83 | $-4,316 | 0.0 / 97.3 (None) | 0.0 / 98.8 |

- Placebo (direction flips, 84 hold-out trades): p 0.6248, Holm-adjusted in batch: 1.0; real hold-out net $-6,367 vs placebo median $-5,867.
- Portfolio (books through 2026-10-16, fixed $250 risk): adds to LIT+ATLAS = **no**
  - PICK: corr LIT 0.024 / ATLAS 0.043 / BLITZ -0.052; Sharpe 5.75 -> 5.05; net/DD 25.52 -> 16.24
  - CHECK: corr LIT 0.022 / ATLAS 0.02 / BLITZ -0.114; Sharpe 5.42 -> 4.16; net/DD 11.29 -> 8.08
  - REF: corr LIT -0.025 / ATLAS -0.018 / BLITZ 0.005; Sharpe 0.34 -> 0.21; net/DD 0.64 -> 0.4
- Signals 132: skipped busy 0, no fill 0, invalid stop/target 1, too wide for the $ risk 9, look-ahead 0.

## Variants (all pre-registered, scored on Jan-Jun only)

| # | params | trades | PF | net $ |
|---|---|---|---|---|
| 0 | `{"bp": 10, "r": 1.5}` | 80 | 0.51 | $-5,962 |
| 1 | `{"bp": 10, "r": 2.5}` | 80 | 0.45 | $-7,445 |
| 2 (picked) | `{"bp": 20, "r": 1.5}` | 38 | 0.44 | $-3,345 |
| 3 | `{"bp": 20, "r": 2.5}` | 38 | 0.32 | $-4,615 |

## Why

- PICK Jan-Jun not good enough (net $-3,345, PF 0.44)
- CHECK Jul-Nov fails (net $-2,052, PF 0.68)
- 2021-25 fails (net $-4,316, PF 0.35)
- placebo p 1.0 (Holm) not < 0.05
- does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)

PAPER RESEARCH ONLY: a PASS is a yes/no card for the owner, never a live change.
