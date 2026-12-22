# Foundry wave 2, lane s-vwap: RESULT (2026-12-22)

**Plain words: 0 of 6 VWAP strategies make money. 0 STRONG, 0 WATCH, 6 FAIL.** Every one
loses over 2021-25 on NQ and loses on ES 2025. The only one that looks good in 2026 (A2, anchored VWAP from yesterday's low / high
as support / resistance: 2026 PF 1.26, +$4,895) lost $35,487 over 2021-25 at $250 a trade, so it is the same "2026-only" trap as
LIT. The anchored-VWAP breaks (A1, A3) are coin flips (PF 0.98-1.01 over 2021-25): no edge after costs. The VWAP band fade and the
trend-day pullback lose again, as in every earlier test.

PREREG commit `74335410` (before any run). 18 variants (6 x main + 2 neighbours) + 6 1m-VWAP re-runs = 24 runs. $250 risk a trade,
size follows the stop, $1.90 + 1 tick every fill, flat 15:55 ET (fits every MFFU account; nothing holds overnight).
ES exists only from 2025-04-14, so "ES 2025" = 2025-04-14..12-31.

## Main parameter sets (the verdict)
| id | strategy | trades/wk | PF 21-25 / 26H1 / Jul-Oct / fresh | $/month same | max DD 21-25 | ES 2025 | placebo side / time | DSR | 50K / 25K / Rapid pass | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| V1 | VWAP pullback on a trend day (one-sided first hour) | 0.3 | 0.56 / 0.94 / 0.00 / - | $-112 / $-13 / $-431 / $173 | $5,751 | $-1,688 | 0.7463 / 0.8905 | 0.0 | 0% / 1% / 1% | FAIL |
| V2 | VWAP 2-SD band re-entry fade | 4.61 | 0.83 / 0.62 / 0.61 / 2.37 | $-563 / $-1,137 / $-1,185 / $2,237 | $29,119 | $-7,289 | 0.005 / 0.3731 | 0.0001 | 16% / 20% / 2% | FAIL |
| A1 | AVWAP from prior-day high/low: acceptance break | 3.25 | 0.98 / 0.98 / 0.90 / 0.99 | $-37 / $-31 / $-169 / $-24 | $11,930 | $-4,704 | 0.1791 / 0.3731 | 0.0157 | 19% / 28% / 26% | FAIL |
| A2 | AVWAP from prior-day low/high: support/resistance hold | 3.19 | 0.71 / 1.12 / 1.39 / 1.45 | $-703 / $203 / $688 / $613 | $40,807 | $-10,549 | 0.7363 / 0.7662 | 0.0 | 5% / 14% / 13% | FAIL |
| A3 | AVWAP from overnight high/low: acceptance break | 4.59 | 1.00 / 1.01 / 1.35 / 0.42 | $-14 / $21 / $746 / $-2,133 | $11,762 | $-5,322 | 0.2836 / 0.2289 | 0.0194 | 24% / 28% / 24% | FAIL |
| A4 | AVWAP from overnight low/high: support/resistance hold | 4.43 | 0.85 / 0.69 / 0.83 / 0.38 | $-465 / $-869 / $-456 / $-2,042 | $33,825 | $-6,355 | 0.9303 / 0.9652 | 0.0 | 7% / 17% / 15% | FAIL |

## Sensitivity (never used to pick) and the 1m second check
| id | down: PF / net 2021-25 | up: PF / net 2021-25 | 2026 combined PF / net | 1m-VWAP 2026 check PF / net |
|---|---|---|---|---|
| V1 | {'W': 30} 0.77 / $-5,508 | {'W': 90} 0.62 / $-2,628 | 0.56 / $-1,253 | 0.81 / $-478 |
| V2 | {'k': 1.5} 0.80 / $-29,997 | {'k': 2.5} 0.71 / $-38,759 | 0.80 / $-6,408 | 0.79 / $-7,703 |
| A1 | {'R': 1.5} 1.03 / $3,060 | {'R': 3.0} 1.04 / $4,448 | 0.96 / $-834 | 0.94 / $-1,174 |
| A2 | {'R': 1.5} 0.70 / $-33,289 | {'R': 3.0} 0.78 / $-28,056 | 1.26 / $4,895 | 1.13 / $2,681 |
| A3 | {'R': 1.5} 0.99 / $-769 | {'R': 3.0} 1.05 / $7,396 | 0.95 / $-1,570 | 0.92 / $-2,670 |
| A4 | {'R': 1.5} 0.81 / $-26,611 | {'R': 3.0} 0.91 / $-14,553 | 0.67 / $-10,943 | 0.65 / $-12,150 |

The 1m check (VWAP / anchored VWAP from minute bars, fills on 1m, 2026 only) agrees with the 5m run: same signs, A2 shrinks
(+$2,681), V2 / A4 lose more. Nothing changes when the VWAP is built from 1m instead of 5m.

## Why each failed
- **V1 VWAP pullback on a trend day (one-sided first hour)**: 2021-10..2025-12 PF 0.56 net -5638.0; 2026H1 PF 0.94 net -77.0; 2026Jul1-Oct16 PF 0.0 net -1529.0; FRESH Oct17-Dec17 PF None net 352.0; placebo side p 0.7463; placebo time p 0.8905; DSR 0.0; ES 2025 net -1688.0; neighbour {'W': 30} 2021-25 net -5508.0; neighbour {'W': 90} 2021-25 net -2628.0; top month share None.
- **V2 VWAP 2-SD band re-entry fade**: 2021-10..2025-12 PF 0.83 net -28403.0; 2026H1 PF 0.62 net -6760.0; 2026Jul1-Oct16 PF 0.61 net -4204.0; placebo time p 0.3731; DSR 0.0001; ES 2025 net -7289.0; neighbour {'k': 1.5} 2021-25 net -29997.0; neighbour {'k': 2.5} 2021-25 net -38759.0; top month share None.
- **A1 AVWAP from prior-day high/low: acceptance break**: 2021-10..2025-12 PF 0.98 net -1851.0; 2026H1 PF 0.98 net -186.0; 2026Jul1-Oct16 PF 0.9 net -599.0; FRESH Oct17-Dec17 PF 0.99 net -49.0; placebo side p 0.1791; placebo time p 0.3731; DSR 0.0157; ES 2025 net -4704.0; top month share None.
- **A2 AVWAP from prior-day low/high: support/resistance hold**: 2021-10..2025-12 PF 0.71 net -35487.0; 2026H1 PF 1.12 net 1207.0; placebo side p 0.7363; placebo time p 0.7662; DSR 0.0; ES 2025 net -10549.0; neighbour {'R': 1.5} 2021-25 net -33289.0; neighbour {'R': 3.0} 2021-25 net -28056.0; top month share None.
- **A3 AVWAP from overnight high/low: acceptance break**: 2021-10..2025-12 PF 1.0 net -695.0; 2026H1 PF 1.01 net 126.0; FRESH Oct17-Dec17 PF 0.42 net -4345.0; placebo side p 0.2836; placebo time p 0.2289; DSR 0.0194; ES 2025 net -5322.0; neighbour {'R': 1.5} 2021-25 net -769.0; top month share None.
- **A4 AVWAP from overnight low/high: support/resistance hold**: 2021-10..2025-12 PF 0.85 net -23477.0; 2026H1 PF 0.69 net -5165.0; 2026Jul1-Oct16 PF 0.83 net -1618.0; FRESH Oct17-Dec17 PF 0.38 net -4159.0; placebo side p 0.9303; placebo time p 0.9652; DSR 0.0; ES 2025 net -6355.0; neighbour {'R': 1.5} 2021-25 net -26611.0; neighbour {'R': 3.0} 2021-25 net -14553.0; top month share None.

## Re-run
`python -X utf8 research/foundry/s-vwap/run.py` (5m verdict + the 1m-VWAP check; the 1m check covers 2021-25 automatically once
the PC's 1-minute history is in data/nt_hist). `python research/foundry/s-vwap/write_result.py` rebuilds this file.
