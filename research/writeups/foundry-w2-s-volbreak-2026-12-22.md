# s-volbreak result (wave 2, 2026-12-22): 0 STRONG, 0 WATCH, 6 FAIL

**Plain words:** the swing (multi-day) forms of the classic volatility breakouts do not make money on NQ now. Only one,
Williams' volatility breakout with his "first profitable open" exit, made real money in 2021-25 (+$19.5k, ~$387/month at
$250 a trade), and its neighbours agree, but it lost in 2026 H1 (-$2.4k) and in the fresh Oct 17-Dec 17 window (-$545),
lost on ES (-$4.5k Apr-Dec 2025), and its side placebo is p 0.11. Every rule here holds overnight / over weekends, so none
could run on an MFFU account anyway (intraday only, flat 16:10 ET). Nothing goes to live or to forward paper.

PREREG `5b53cf56` (committed before any run). Variants: **18** (6 rules x main + 2 neighbours). NQ 5m, costs in ($1.90 a
micro round trip + 1 tick every fill), $250 risk a trade (size follows the stop; wide daily stops = 1 micro, over-risk shown as is).

| id | rule | net $ 2021-25 / 26H1 / Jul-Oct16 / fresh | PF | $/mo 2021-25 | max DD 2021-25 | tr/wk | p side / time | DSR | ES 2025 | nbrs 2021-25 | 50K / 25K pass (40d) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WVB | Williams open +/- 0.5 x prior range, stop at open, exit first profitable open | +19,543 / -2,448 / +2,733 / -545 | 1.20 / 0.87 / 1.25 / 0.93 | +387 | 3,511 | 3.5 | 0.11 / 0.04 | 0.36 | -4,515 | +16,757 / +17,467 | 39% (14%) / 43% (32%) | FAIL |
| NR4S | Crabel NR4 break, hold 3 sessions | +3,084 / -1,731 / +160 / -1,181 | 1.06 / 0.79 / 1.04 / 0.86 | +61 | 7,561 | 0.9 | 0.37 / 0.72 | 0.03 | -3,453 | +1,656 / -699 | 26% (7%) / 28% (22%) | FAIL |
| NR7S | Crabel NR7 break, hold 3 sessions | +1,905 / -2,021 / +1,196 / -646 | 1.06 / 0.38 / 1.93 / 0.80 | +38 | 8,298 | 0.6 | 0.25 / 0.62 | 0.04 | -3,384 | -231 / +1,392 | 34% (4%) / 42% (20%) | FAIL |
| KC10 | Keltner 1960 10-day rule (daily) | -3,150 / +811 / -2,090 / -5,544 | 0.92 / 1.12 / 0.27 / 0.05 | -62 | 6,879 | 0.5 | 0.40 / 1.0 | 0.01 | -4,429 | -5,116 / -3,212 | 29% (10%) / 43% (25%) | FAIL |
| IDNR4S | ID/NR4 break, hold 3 sessions | -3,585 / -1,028 / +2,103 / -3,663 | 0.76 / 0.0 / 28 / 0.0 | -71 | 7,593 | 0.25 | 0.83 / 0.81 | 0.00 | -1,300 | -576 / -3,276 | 11% (0%) / 21% (6%) | FAIL |
| ATRC | EMA20 +/- 2 ATR10 channel (daily) | -11,028 / +5,419 / -1,881 / -7,447 | 0.51 / 4.42 / 0.0 / 0.0 | -219 | 11,657 | 0.2 | 0.81 / 1.0 | 0.00 | -909 | -11,962 / -12,440 | 12% (3%) / 19% (9%) | FAIL |

Correlation with live LIT / ATLAS daily $: all within +/-0.04 (unrelated, but no money). prop_note on every row: needs
overnight + weekend holds: no MFFU account allows it. Eval odds are hypothetical (closed-trade P&L on the exit day; the open
overnight loss an MFFU trailing drawdown would see is not modelled).

## Closest 3 and why they failed
1. **WVB** (Williams swing): the only real 2021-25 edge in this family (PF 1.20, 760 trades, time placebo p 0.04, both
   neighbours +$16.8k / +$17.5k), but 2022 + 2025 made 91% of it, 2026 is flat (-$260 on the year, PF 0.99), ES loses, side
   placebo p 0.11, DSR 0.36. Same story as LIT in reverse: a past regime, not a current edge.
2. **NR4S**: tiny 2021-25 profit (PF 1.06), loses 2026 H1 and fresh; the 4-session neighbour loses.
3. **NR7S**: PF 1.06 2021-25, loses 2026 H1 (PF 0.38) and fresh; the 2-session neighbour loses; 2025 alone -$5.1k.

Note: KC10 and ATRC size by the 09:30 open vs the signal-day extreme, so a gap open next to the stop gives a big size (one
62-micro / 38-micro trade) - that is the pre-registered rule, kept as is; their losses do not depend on those trades.

## Re-run
`python -X utf8 research/foundry/s-volbreak/run.py` (5m, ~35 s) / `--tf 1m` when the NT 1-minute history is built.
