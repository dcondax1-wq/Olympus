# Factory round 3 (2026-12-02): 0 of 6 pass. Nothing to propose.

PAPER RESEARCH ONLY. No live file, strategy or sizing touched. Pre-registration: `PREREG.md` (commit 231eb463, pushed
before any P&L run). Batch: `research/factory/_batch/factory3-2026-12-02.md`; cards `research/factory/<name>/CARD.md`;
extras `extra.json` (`python tools/factory3_extra.py <names>`).

Goal: add 2-4 trades/week on hours LIT/ATLAS leave empty (London close 10:30-11:30, NY afternoon 13:30-15:30, Sunday
18:00), built on Market Brain facts (range room, untaken levels, equal highs run, gap-to-settle by size), not direction.
NQ 5m futures, $250 risk, size follows a 1-tick-beyond-structure stop, one target, $1.90/micro + slippage; picked on
2026 Jan-Jun, checked Jul-Nov 2026 and 2021-25, placebo + Holm over 6.

## Money first ($ at $250 risk a trade)

| family | window ET | trades/wk (Jul-Nov) | $/month Jan-Jun / Jul-Nov / 2021-25 | PF J-J / J-N / 21-25 | net $ Jul-Nov | max DD 2021-25 | stress net Jul-Nov / 21-25 | Holm p | verdict |
|---|---|---|---|---|---|---|---|---|---|
| pm_eqh_run | 13:30-15:15 | 2.11 | +$62 / -$616 / -$187 | 1.06 / 0.57 / 0.86 | -$3,195 | -$11,107 | -$3,361 / -$12,297 | 1.0 | NO |
| pm_room_level_draw | 13:30-15:15 | 0.23 | -$8 / -$116 / -$21 | 0.85 / 0.08 / 0.72 | -$603 | -$2,266 | -$610 / -$1,186 | 1.0 | NO |
| lc_room_level_draw | 10:30-11:30 | 0.00 | -$5 / $0 / -$11 | 0.00 / - / 0.45 | $0 | -$822 | $0 / -$603 | 1.0 | NO |
| lc_exhaustion_sweep | 10:30-11:30 | 1.15 | +$1,848 / -$371 / -$73 | 2.85 / 0.58 / 0.93 | -$1,927 | -$19,462 | -$2,030 / -$6,159 | 1.0 | NO |
| pm_exhaustion_sweep | 13:30-15:25 | 0.87 | +$20 / -$447 / -$125 | 1.03 / 0.37 / 0.85 | -$2,321 | -$15,488 | -$2,453 / -$8,881 | 1.0 | NO |
| sunday_gap_settle | Sun 18:15 -> 02:00 | 0.18 | +$14 / -$180 / -$26 | 1.08 / 0.00 / 0.87 | -$934 | -$5,445 | -$963 / -$1,940 | 1.0 | NO |

Raw placebo p (direction flips, hold-outs): 0.71 / 0.91 / 0.83 / 0.44 / 0.80 / 0.27: no family beats coin-flip sides.

## Not "more of LIT/ATLAS", but no money either

Daily-$ correlation with LIT / ATLAS on every split is within -0.16..+0.11 (one exception: lc_exhaustion_sweep vs
ATLAS +0.33 in Jan-Jun). So these really are new hours, they just do not make money.

## 25K eval (rolling MFFU Builder 25K, a new eval every session; books end 2026-10-16)

| family | alone: pass % J-J / J-N / 21-25 | on the ATLAS 25K as a third bot: pass % (ATLAS alone 90.6 / 70.5 / 31.8) | fail % (ATLAS alone 2.3 / 0.0 / 66.4) |
|---|---|---|---|
| pm_eqh_run | 29.7 / 0.0 / 7.8 | 85.2 / 29.5 / 28.8 | 7.0 / 30.8 / 70.8 |
| pm_room_level_draw | 0 / 0 / 0 | 90.6 / 59.0 / 30.5 | 2.3 / 16.7 / 68.9 |
| lc_room_level_draw | 0 / 0 / 0 | 90.6 / 70.5 / 30.8 | 2.3 / 0.0 / 67.3 |
| lc_exhaustion_sweep | 28.1 / 14.1 / 23.2 | 79.7 / 85.9 / 29.1 | 13.3 / 0.0 / 69.1 |
| pm_exhaustion_sweep | 7.8 / 0.0 / 26.4 | 81.2 / 42.3 / 30.3 | 11.7 / 28.2 / 68.9 |
| sunday_gap_settle | 0 / 0 / 22.9 | 91.4 / 70.5 / 32.4 | 1.6 / 0.0 / 66.8 |

Only lc_exhaustion_sweep lifts the ATLAS 25K in Jul-Oct (70.5 -> 85.9%), but it loses money there and in 2021-25 and
lowers Jan-Jun (90.6 -> 79.7%): luck of timing, not an edge. Every other family lowers or leaves the pass rate.

## What we learned
1. The forecastable facts do not turn into entries. "Equal highs get run" is true, but by the afternoon entry (after a
   push toward them, 1R+ away) the run pays less than the stop costs: PF 0.57 Jul-Nov, 0.86 over 5 years.
2. "Range room used up" does not make a sweep of the day's extreme reversible: London close and afternoon fades both
   lose on the hold-outs (Jan-Jun's +$11k London-close pick was 35 trades and gone in Jul-Nov).
3. The level-draw-with-room rule (untaken PDH/PDL/ON H/L inside remaining ADR, 1-1.5R away) almost never fires
   (0-0.3 a week): by the time the base range breaks, the nearest untaken level is either out of room or too close.
   Not re-tuned after seeing this (that would be fishing).
4. Sunday gap to settle: 0.2 trades a week and loses after costs; the 91% small-gap fill is too small to pay the stop.

Verdict: nothing for the owner to switch on. Keep LIT + ATLAS as they are. The empty hours stay empty.
