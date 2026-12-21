# Foundry lane ORB: result (2026-12-21)

**0 survivors of 10.** Every published opening-range / session breakout loses in at least one 2026 period on NQ.
PREREG 54fe96c06 (committed before any run). 30 variants (10 x main + 2 neighbours), NQ + ES 5m, $250 risk a trade,
$1.90 + 1 tick every fill. Code `orb_run.py`, numbers `results.json`, log `run_5m.log`.

Closest: **Fisher ACD "A" trade** (OR 09:30-09:45, A = 10% of the 30-day range, 5m close beyond, stop the OR's other
side, hold to 15:55). Real signal (placebo p 0.005 / 0.005, every year 2021-26 positive, both neighbours +$22k), but
**loses Jul-Oct 2026 (-$2,637, PF 0.73)**, ES 2025 loses (-$830), DSR 0.66, 4.25 trades a week, 50K eval passes 12%
in 40 sessions (5.7% for 2026 starts). Not a strategy for the evals as is.

## Main set, NQ (net $ at $250 risk; $/month)

| id | 2021-25 | 2026 H1 | 2026 Jul-Oct | FRESH Oct17-Dec17 | ES 2025 | placebo side / time | DSR | why it fails |
|---|---|---|---|---|---|---|---|---|
| ACDA Fisher A | PF 1.26, +$22,669 ($449/mo) | 1.19, +$2,194 | **0.73, -$2,637** | 1.51, +$3,268 | -$830 | 0.005 / 0.005 | 0.66 | Jul-Oct loses, ES loses, DSR, 4.25/wk |
| DUAL Dual Thrust | 1.56, +$11,850 | **0.88, -$458** | **0.42, -$990** | 1.58, +$1,480 | +$372 | 0.010 / 0.015 | 0.42 | both 2026 halves lose; 1.2/wk; 25K eval 0.2% |
| ACDC Fisher C | 1.27, +$3,937 | 1.10, +$196 | 1.73, +$726 | 3.10, +$1,843 | +$886 | 0.12 / 0.02 | 0.23 | H1 PF < 1.15, placebo side, 0.75/wk |
| ZBA5 Zarattini 5-min | 1.07, +$13,433 | **0.73, -$5,682** | 1.24, +$2,664 | **0.76, -$2,054** | -$3,393 | 0.43 / 0.52 | 0.05 | H1 + fresh lose, = random |
| LOR London 30-min | **0.93, -$10,787** | 1.08, +$1,315 | 1.10, +$967 | 1.27, +$1,502 | -$4,548 | 0.32 / 0.26 | 0.00 | 2021-25 loses |
| ASIA Asia->London | **0.96, -$3,362** | **0.81, -$3,408** | 1.07, +$604 | 1.20, +$1,136 | -$4,272 | 0.50 / 0.42 | 0.00 | loses 2 periods |
| FIVE 1st 5-min break | **0.97, -$4,709** | **0.80** | **0.82** | **0.69** | -$4,859 | 0.82 / 0.76 | 0.00 | loses everywhere |
| CRAB Crabel stretch | **0.55, -$74,649** | **0.47** | **0.36** | **0.26** | -$6,832 | 1.0 / 1.0 | 0.00 | loses everywhere (see 5m note) |
| NR7 Crabel NR7 | **0.65** | **0.38** | **0.00** | **0.00** | -$1,534 | 0.96 / 0.99 | 0.00 | loses everywhere |
| IDNR4 Crabel ID/NR4 | **0.34** | **0.00** | **0.00** | 0.47 | +$1,025 | 0.98 / 1.0 | 0.00 | loses everywhere, 0.3/wk |

Prop fit (40-session eval from every day 2021-26, 50K / 25K pass %): ACDA 12 / 26, ZBA5 20 / 23, LOR 10 / 23, others 0-19.
Correlation with live LIT / ATLAS days: all within -0.05..+0.19 (uncorrelated, but no money to add).
Max month share: ACDA 0.23, DUAL 0.25, ACDC 0.30 (fine); the rest lose overall.

## The 5-minute fill question (why the 1-minute data matters, and why it cannot save these)
Pre-registered rule: on a stop-order fill bar the stop counts as hit if the bar reaches it (worst case). For the Crabel
family this is brutal (the 09:30 bar always trades through the open, which is the stop). A DIAGNOSTIC upper bound
(`ORB_FILLBAR=best`: stop ignored on the fill bar, never the verdict) still fails every strategy in a 2026 period:
CRAB best case 2021-25 PF 1.25 / H1 1.09 / Jul-Oct **0.85** / fresh 0.99; FIVE best case loses all four; NR7 / IDNR4 lose
all of 2026. The 1-minute bars that exist (NQ from 2025-12-28) agree: CRAB H1 -$216, Jul-Oct -$3,276 (PF 0.70), fresh
-$3,379. So the 5-year 1-minute history can move these numbers but cannot turn any into a survivor; re-run anyway:

    python -X utf8 research/foundry/orb/orb_run.py --tf 1m      # reads data/nt_hist/NQ_1m.csv, ES_1m.csv (else data/)

## Already rejected, not re-run
ORB 15 / 30 (all entries / stops / targets, 2026-12-07 grid, lane A 11-22, EMPIRE 11-30, F1 12-21), IB breakout / IB
extension / failed-IB fade (11-22, 11-23), overnight-range break (11-30), London 02:00->09:30 extension fade (11-17).

## Variant count
30 (NQ). The ES runs are the same 30 rules on a second market, not extra selection.
