# Multi-market + factory batch, 2026-11-30 (research only, nothing live touched)

**Bottom line: 0 of 9 ideas pass. No ES stream. No factory PASS and no WATCH.**

## Job 1: ATLAS members on ES (MES)
ES history that exists: 5m bars 2025-04-14 -> 2026-11-26 (no ES 1m; no 2021-24). So the "old years" check is only 2025-04..12.
LIT on ES not retested (rejected 2026-11-26). Pre-registered: DESIGN.md (commit 6b15253ba) before the run. $250 risk, MES $5/pt, $1.90 RT, 1 tick slip each side (stress +1 tick).
Variants: stop-range scale k 0.28 / 0.40 / 0.60 (all 9 member x k variants lost or broke even on Jan-Jun; k picked on Jan-Jun net only).

| member (picked k) | Jan-Jun 2026 | Jul-Nov 2026 | 2025-04..12 |
|---|---|---|---|
| EMA (0.28) | 62 tr, 2.4/wk, PF 0.86, -$1,235 (-$208/mo), DD -$4,272 | 46 tr, PF 1.23, +$1,333 (+$272/mo) | 91 tr, PF 0.63, -$4,490 |
| MD (0.28) | 38 tr, 1.5/wk, PF 0.86, -$932 (-$157/mo), DD -$4,044 | 37 tr, PF 1.19, +$1,395 | 62 tr, PF 1.58, +$6,149 |
| SR (0.40) | 47 tr, 1.8/wk, PF 1.01, +$97 (+$16/mo) | 36 tr, PF 0.51, -$3,019 (-$616/mo) | 60 tr, PF 1.12, +$1,030 |
| all 3 together | 5.7/wk, PF 0.91, -$2,071 (-$348/mo), DD -$5,126 | 5.6/wk, PF 0.98, -$291, DD -$6,388 | PF 1.09, +$2,688 (+$312/mo), DD -$8,622 |
| all 3, stress (+1 tick) | PF 0.82, -$4,276 | PF 0.90, -$2,141 | PF 0.95, -$1,699 |

Correlation of daily $ with the NQ books (books end 2026-10-16): all 3 vs LIT -0.04 / +0.32 / -0.08 (Jan-Jun / Jul-Oct / 2025), vs ATLAS +0.11 / -0.07 / +0.18. Low, but there is nothing to diversify with: adding the ES stream to LIT+ATLAS makes Jan-Jun net $32.8k -> $30.7k, DD -$1.3k -> -$2.5k; Jul-Oct net $11.9k -> $11.8k, DD -$1.1k -> -$3.8k; 2025 net +$2.7k but DD -$7.3k -> -$11.9k.
Verdict: NO (fails the Jan-Jun gate for every member; Jul-Nov wins are one member each and not repeated). Matches the 2026-11-20 finding (PF 0.60-0.84). Files: `analysis.txt`, `gen.py`, `analyze.py`, `out/`.

## Job 2: factory batch `multimarket-2026-11-30` (8 new specs, NQ 5m, costs in, pick Jan-Jun, check Jul-Nov, ref 2021-25)
Full report: `research/factory/_batch/multimarket-2026-11-30.md`; cards in `research/factory/<name>/CARD.md`.

| spec | Jan-Jun net / PF | Jul-Nov net / PF | 2021-25 net / PF | trades/wk (Jul-Nov) | Holm p | verdict |
|---|---|---|---|---|---|---|
| vwap_reclaim_am (first-2h VWAP reclaim) | +$4,897 / 1.84 | +$299 / 1.04 | +$3,958 / 1.04 | 2.64 | 0.78 | NO |
| value_area_reentry (prior-day value area) | -$75 / 0.93 | -$213 / 0.72 | +$8,252 / 1.50 | 0.42 | 0.50 | NO |
| overnight_inventory_fade (09:30) | -$167 / 0.72 | +$321 / 1.56 | -$2,814 / 0.24 | 0.23 | 1.0 | NO |
| nq_es_open_divergence | -$3,345 / 0.44 | -$2,052 / 0.68 | -$4,316 / 0.35 (ES only 2025-04+) | 2.08 | 1.0 | NO |
| sweep_thrust3 (3-bar thrust after sweep) | +$379 / 1.10 | -$1,520 / 0.49 | -$2,423 / 0.95 | 1.25 | 1.0 | NO |
| monday_weekend_gap | -$142 / 0.12 | -$218 / 0.64 | -$2,576 / 0.43 | 0.19 | 1.0 | NO |
| month_end_flow | -$1,364 / 0.0 | -$443 / 0.0 | -$2,738 / 0.59 | 0.09 | 1.0 | NO |
| midday_range_break | -$291 / 0.93 | -$492 / 0.85 | +$9,320 / 1.22 | 1.71 | 0.048 | NO |

Nearest misses (still NO): vwap_reclaim_am strong in Jan-Jun, then dies (PF 1.04 in both Jul-Nov and 2021-25, placebo p 0.13, does not add to LIT+ATLAS). midday_range_break wins 2021-25 (placebo p 0.006) but loses both 2026 halves. Not worth a paper watch.
Not run (already rejected): failed initial-balance breakout (edge-hunt lane A, 2026-11-22).
Notes: month_end_flow first run tripped the look-ahead check from a spec guard bug (`len(ix) < 2`); fixed to `< 1` and rerun, design unchanged. value_area_reentry reads the prior day's bars via `core.sessions`. Holm is over these 8 only. Books cache ends 2026-10-16.

## Decision card for the owner
Nothing to decide. No ES trading, no new strategy. TESTED_AND_REJECTED has 9 new dated lines.
