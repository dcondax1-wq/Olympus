# s-volbreak result (wave 2, 2026-12-22): swing 0 STRONG / 0 WATCH / 6 FAIL; single-session (MFFU) 0 / 0 / 6 (part 2 below)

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

---

# Part 2 (PREREG2 `e2c99411`, lead's follow-up): single CME session forms that fit MFFU: 0 STRONG, 0 WATCH, 6 FAIL

Same 6 rules, but one CME session only: orders live from the 18:00 ET open through the next RTH day, flat 16:05 ET, never
over a weekend, so **these fit every MFFU account**. 18 new variants, **36 for the lane** (DSR uses 36).

| id | rule | net $ 2021-25 / 26H1 / Jul-Oct16 / fresh | PF | $/mo by period | max DD 2021-25 | tr/wk | p side / time | DSR | ES 2025 | nbrs 2021-25 | 50K / 25K pass (40d) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WVBD | 18:00 open +/- 0.5 x prior session range, stop at the open, flat 16:05 | +6,963 / +3,934 / +3,008 / +4,482 | 1.07 / 1.22 / 1.28 / 1.63 | 138 / 662 / 848 / 2,201 | 6,596 | 3.6 | **0.025 / 0.035** | 0.26 | -3,191 | +3,832 / +12,472 | 48% (13%) / 33% (29%) | FAIL |
| NR7D | NR7 break next session | +5,556 / -3,353 / +1,313 / -540 | 1.26 / 0.29 / 2.25 / 0.65 | 110 / -564 / 370 / -265 | 6,010 | 0.7 | 0.44 / 0.29 | 0.05 | +1,046 | +4,841 / +5,571 | 36% (1%) / 36% (10%) | FAIL |
| IDNR4D | ID/NR4 break next session | +3,408 / -834 / +1,685 / -2,113 | 1.42 / 0.0 / 6.85 / 0.0 | 68 / -140 / 475 / -1,037 | 3,033 | 0.3 | 0.22 / 0.26 | 0.05 | +2,087 | +1,928 / +1,896 | 64% (0%) / 63% (8%) | FAIL |
| NR4D | NR4 break next session | +5,758 / -1,993 / -675 / -2,324 | 1.16 / 0.73 / 0.81 / 0.38 | 114 / -335 / -190 / -1,141 | 4,662 | 1.2 | 0.49 / 0.49 | 0.02 | -375 | +3,795 / +2,383 | 46% (1%) / 37% (17%) | FAIL |
| ATRCD | EMA20 +/- 2 ATR10 signal, one session | -11,878 / +4,684 / -2,872 / -3,245 | 0.69 / 1.73 / 0.21 / 0.45 | | | | 0.82 / 1.0 | 0.00 | -1,001 | -12,158 / -11,783 | | FAIL |
| KC10D | Keltner 10-day signal, one session | -13,388 / -1,658 / -1,791 / -1,045 | 0.85 / 0.89 / 0.80 / 0.88 | | | | 0.67 / 1.0 | 0.00 | -4,047 | -10,963 / -11,127 | | FAIL |

Corr with live LIT / ATLAS: all within +/-0.04.

**Closest (WVBD), plain words:** made money in every period, both placebos pass (p 0.025 / 0.035), both neighbours make money,
no month over 18% of profit, ~3.6 trades a week, MFFU-legal. It fails on: PF only 1.07 in 2021-25 (STRONG needs 1.15, WATCH
1.10), deflated Sharpe 0.26 after 36 variants, and ES lost -$3,191 (Apr-Dec 2025). 2025 lost -$2.6k; 2026 made +$11.4k, so most of
its money is recent. By the pre-registered rules it is a FAIL; it is the one rule in this family worth the lead's eye if
the foundry wants a forward-paper "near-WATCH" list. Eval odds (open losses not modelled): 50K 48% (13% within 40 days), 25K
33% (29% within 40 days).

Re-run part 2: `python -X utf8 research/foundry/s-volbreak/run.py --set 2` (`--tf 1m` when the NT 1m history lands).
