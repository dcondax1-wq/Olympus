# ORB grid + ATLAS member ideas (2026-12-07): results

Paper research only. No live file changed. Pre-registered in DESIGN.md (1fce2ebe0) before any run.
Picked on Jan-Jun 2026 only, checked on Jul-Nov 2026 and 2021-25. $ at $500 risk a trade, costs in
($2.90/micro RT + 1 tick each side), NQ futures 5m bars only.

## The answer in one screen ($ a month: Jan-Jun / Jul-Nov 2026 / 2021-25)

| what | result | $ a month |
|---|---|---|
| Best classic ORB: 15-min range, 5m close outside by 10:30, stop other side, 1.5R | NO: every year 2021-25 up, Jul-Nov 2026 PF 0.64 | +$859 / -$999 / +$557 |
| Same + gap agrees (best confirmation) | NO: loses Jul-Nov and 2025; placebo p 0.06, DSR 0.32 | +$1,100 / -$497 / +$283 |
| ES agrees / prior-day trend / VIX 15-30 / opening volume 1.5x | NO: every one loses Jul-Nov | Jul-Nov -$244 to -$1,110 |
| Stop-order breakout entry | NO: loses every period | all negative |
| Best entry time | 15-min range, 09:45-10:30; window to 11:30 worse 8/9 | - |
| Best stop / target | other side of range, 1.5R; bar stops and swing trail lose | - |
| ATLAS EMA, S/R: 1h trend, 5m close confirm, wide-OR skip, VIX band | NO: nothing beats live on Jan-Jun | $0 |
| ATLAS MACD: skip when yesterday's VIX < 15 | Nearest miss: beats live all 3 periods (placebo p 0.012) but Holm 0.19 fails; floor 17 worse than live | +$232 / +$156 / +$532 vs live MACD |

Bottom line: no ORB passes, no EMA or S/R idea passes. MACD VIX floor 15 = paper shadow only, re-check after ~3 months forward.
Builder 50K, ATLAS 25K funded, Rapid 25K EOD unchanged.

## Part A: ORB (47 variants; orblib.py, run_a.py, results_a.json, trades_final_orb.csv)

A1 entry x range x window (18; stop mid, 2R): stop-order break PF 0.77-0.91 Jan-Jun, 2021-25 -$22k..-$144k; 5m close
outside PF 1.05-1.20, pick 15-min/10:30 PF 1.20 (Jul-Nov -$5,477, 2021-25 +$4,676); retest PF 0.98-1.15.

A2 stops x targets (24), best Jan-Jun target per stop:

| stop | target | Jan-Jun PF / $mo | Jul-Nov $mo | 2021-25 $mo |
|---|---|---|---|---|
| other side (pick) | 1.5R | 1.32 / +$859 | -$999 | +$557 |
| range middle | 1.5R | 1.22 / +$912 | -$1,056 | -$70 |
| breakout-bar extreme | 3R | 1.03 / +$207 | -$1,189 | -$84 |

Other-side stop: every target 1R..hold made +$18k-36k 2021-25 and lost $3.9k-7.2k Jul-Nov 2026. Median stop 101 pts.

A3 confirmations on the A2 pick:

| confirmation | tr/wk | Jan-Jun PF / $mo | Jul-Nov PF / $mo | 2021-25 PF / $mo |
|---|---|---|---|---|
| none | 4.6 | 1.32 / 859 | 0.64 / -999 | 1.16 / 557 |
| C1 ES same side (ES from 2025-04) | 3.6 | 1.38 / 779 | 0.76 / -500 | 1.17 / 563 |
| C2 opening volume 1.5x | 0 | - | 0.42 / -240 | 0.78 / -10 |
| C3 gap agrees (picked) | 2.7 | 1.82 / 1,100 | 0.60 / -497 | 1.16 / 283 |
| C4 prior close vs 20-day avg | 2.0 | 1.75 / 750 | 0.81 / -244 | 1.36 / 566 |
| C5 VIX 15-30 | 4.4 | 1.31 / 793 | 0.56 / -1,110 | 1.17 / 424 |

C3 checks: stress Jul-Nov -$2,523; placebo p 0.063; DSR (N 47) 0.32; Builder 25K 2-week pass 6% / 0.2% / 0.2%. REJECTED.

## Part B: ATLAS members (15 variants; run_b.py, results_b.json; run_c.py, results_c.json)

MACD VIX floor: drops 122 of 393 trades (110 after VIX < 15 lost $28.9k; 12 after > 30 +$297).
By year live -> floor: 2021 +2.7k -> +3.3k, 2022 +5.2k -> +4.4k, 2023 -17.1k -> +1.7k, 2024 -3.5k -> 0.0k,
2025 +2.9k -> +7.4k, 2026 +23.4k -> +25.6k. Random-skip p 0.012, sign-flip 0.013, Holm (15) 0.19 FAIL.
Floor 14 = live in 2026, 17 = worse: knife edge (same as the rejected ATLAS-wide VIX < 15 skip of 11-18 / 11-24).
ATLAS book $mo live -> floor: 8,018 -> 8,251 / 3,592 -> 3,748 / -1,565 -> -1,033.
25K eval 2-week pass: 51.7 -> 52.1 / 26.2 -> 27.2 / 19.5 -> 19.3%.
EMA / S/R: 1h EMA50 trend, 5m close confirm, wide-OR skip, VIX band: none beats live on Jan-Jun.

## Limits
5m bars only (1m from 2025-12); in-bar order unknown (stop first); volume jumps after 2026-10; 5m-confirm keeps live stop/exit levels.
