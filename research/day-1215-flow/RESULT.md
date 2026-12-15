# Order flow, done the way the pros teach it: RESULT (day-1215-flow, 2026-12-15). Paper research only; nothing trades.

## The answer in one paragraph
I read what Axia, Jigsaw (Peter Davies), Orderflows (Michael Valtos), Trader Dale, Fabio Valentini, Bookmap, the footprint
platforms (ATAS / NinjaTrader) and the academic order-flow papers actually teach: **23 setups** (PLAYBOOK.md). None of these
sources publishes audited results. **15 were already tested here** (PC year or smoke), **5 need the order book we have never
recorded**, and the codable rest became **8 new pre-registered rules**: Jigsaw absorption at a level, classic footprint
absorption, Axia absorption + confirmation, Valtos exhaustion print, Trader Dale volume cluster, Axia absorption pullback, and
the two near-misses **HC and DF rebuilt as complete strategies** with the management the sources teach (half off at +1R, the rest
at break-even, a runner to the next objective). Each rule has a price-only twin. On the 91 real order-flow sessions (IN-SAMPLE
SMOKE, not a verdict), **only HCX made money: +$2,027 per micro, PF 1.77**. That is less than the old 2R version made on the same
days (+$3,545). The rest lost or never fired. Classic absorption fires **0 times**, because on NQ 5-minute bars high volume always
comes with a big range. Order flow explains the bar it happens in (r +0.47) but **not the next bar (r -0.02)**, so it cannot be
traded as a 5-minute forecast. The one money finding is **price-only**. The first-hour trend rule with the taught management
made money **in every year 2021-25 and in both 2026 halves**: 1,121 trades, PF 1.28, **+$21.6k per micro over 5 years**
(~$350/month per micro). But it is thin in 2026 H1 (PF 1.03), its Builder pass rate is a coin flip (25K: 45% pass / 54% fail),
and the management adds no money over 2R. It is a lead, not a rule. The PC grades all 8 rules on its real tick year (Nov 2025 -
Jul 2026, out of sample) from its first update after landing.

## Results: IN-SAMPLE SMOKE (91 real order-flow sessions 2026-07-23..11-26, ~18 weeks; all in-sample forever)
All numbers are per 1 micro-equivalent, $2.90 costs in. Scale-out management: real trading needs 2 micros (2x the $).
Stress = minus $2.45 a trade (ATLAS's measured +4.9 ticks of slippage). Halves split at 10-01. Placebo p = share of 2,000 random
same-size picks from all price events with a mean R at least as good. Eval = % pass / % fail over rolling starts at 40% of the
room (the remainder were undecided by the end of the data).

| rule | trades | /wk | win | PF | net $ | $/mo | max DD $ | stress net | halves A / B | price twin (n, PF, $, mean R vs rule) | flow-against (n, $) | placebo p | B25K pass/fail | B50K |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **HCX** first-hour CVD, complete | 39 | 2.1 | 62% | **1.77** | **+2,027** | +483 | -562 | +1,932 | +715 / +1,313 | 54, 1.50, +1,999, 0.08 vs **0.14** | 15, -28 | 0.21 | 11 / 34 | 0 / 0 |
| DFX delta flip, complete | 28 | 1.5 | 46% | 0.56 | -713 | -170 | -1,246 | -782 | -994 / +281 | 33, 0.66, -608, -0.19 vs -0.22 | 5, -44 | 0.78 | 15 / 28 | 15 / 24 |
| AJ Jigsaw 3x volume at a level | 2 | 0.1 | 50% | 0.99 | 0 | 0 | -30 | -5 | -30 / +30 | 88, 0.89, -292 | 86, -189 | 0.37 | - | - |
| AS high vol + small range + delta against | **0** | 0 | - | - | 0 | 0 | 0 | 0 | - | 88, 0.89, -292 | - | - | - | - |
| AK AS + confirmation bar | **0** | 0 | - | - | 0 | 0 | 0 | 0 | - | 66, 0.70, -911 | - | - | - | - |
| EX Valtos exhaustion print | 58 | 3.2 | 48% | 0.61 | -873 | -208 | -971 | -1,015 | -631 / -242 | 69, 0.49, -1,441, -0.25 vs -0.15 | 11, -106 | 0.82 | 11 / 58 | 13 / 55 |
| VC Dale volume cluster (prior POC) | 1 | 0.05 | 0% | 0 | -113 | -27 | -113 | -116 | -113 / 0 | 7, 0.44, -143 | 6, -30 | 0.59 | - | - |
| PB Axia absorption pullback | 27 | 1.5 | 48% | 0.81 | -122 | -29 | -292 | -188 | +1 / -123 | 72, 0.53, -1,089, -0.31 vs -0.13 | 45, -560 | 0.45 | 0 / 60 | 0 / 52 |
| *reference: HC old fixed 2R* | 39 | 2.1 | 62% | 2.34 | +3,545 | +844 | -470 | +3,449 | | | | | | |
| *reference: DF old fixed 2R* | 27 | 1.5 | 37% | 0.99 | -11 | -3 | -1,084 | -77 | | | | | | |

Holm over the 6 rules that fired: every adjusted p = 1.0. Nothing is significant. Order flow beat its own price twin on mean R in
5 of 6 (HCX, EX, PB, AJ, DFX slightly), but only HCX turned that into money. For EX and PB, flow made a losing pattern lose less.

## Results: history 2021-10..2026-12 (TradingView NQ1! 5m, 1,331 sessions; per micro, costs in)
Twins are price only. HCX~ / DFX~ use the calibrated delta proxy (r 0.71 per 5m bar, weaker over the first hour). The absorption,
exhaustion, cluster and pullback flow conditions cannot be built from the proxy.

| rule | 2021 | 2022 | 2023 | 2024 | 2025 | 2021-25 total | 2026 H1 | 2026 H2 |
|---|---|---|---|---|---|---|---|---|
| **HPX** first-hour direction, scale-out, runner to 15:55 | +$551 | +$6,345 | +$3,582 | +$6,092 | +$3,276 | **975 tr, PF 1.31, +$19,846** (stress +$17,457) | 77, 1.03, +$253 | 69, 1.25, +$1,505 |
| HCX~ (+ proxy CVD agrees) | +246 | +5,344 | +2,946 | +5,551 | +3,829 | 900, 1.30, +$17,916 | 68, 1.18, +$1,083 | 63, 1.28, +$1,422 |
| DPX sweep + close back inside | +145 | -290 | -498 | +1,046 | -820 | 567, 0.98, -$418 | 56, 1.90, +$1,746 | 44, 0.71, -$678 |
| DFX~ (+ proxy delta flip) | +236 | +150 | -441 | +1,160 | -1,293 | 536, 0.99, -$188 | 48, 1.79, +$1,400 | 34, 0.54, -$1,020 |
| LT level touch + close back (AJ / AS twin) | -216 | -254 | -1,169 | -820 | -2,449 | 1,050, 0.77, -$4,908 | 120, 0.71, -$1,067 | 115, 0.85, -$560 |
| AKP touch + confirmation | -205 | -1,435 | -3,602 | -1,489 | -1,606 | 921, 0.72, -$8,337 | 96, 0.90, -$335 | 90, 0.74, -$1,031 |
| EXP new extreme + weak close | -173 | +497 | -909 | -1,400 | -825 | 1,003, 0.90, -$2,810 | 109, 0.67, -$1,377 | 96, 0.54, -$1,932 |
| VCP prior-POC first touch (bar POC) | +83 | +107 | -79 | -408 | -892 | 154, 0.65, -$1,189 | 9, 2.69, +$269 | 10, 0.46, -$211 |
| PBP pullback pattern | -246 | -446 | -1,384 | -861 | -1,589 | 923, 0.80, -$4,527 | 98, 0.96, -$136 | 92, 0.73, -$758 |

**What this says:** fading a level ("absorption"), fading a new high or low ("exhaustion") and buying the pullback all lose on
NQ over 5 years as price patterns, by -$2.8k to -$8.3k per micro. On the real flow days the order-flow condition made them lose
less, but nothing turned them into winners. The only family that makes money is the first-hour trend (HC/HP), and on history the
(proxy) flow adds nothing over price alone (mean R +0.10 vs +0.12).

## The one lead: HPX / HCX, the first-hour trend held to the close (post-hoc check: hpx_check.py / hpx_check.json)
Rule: at 10:25, take the direction of 09:30 open to 10:25 close (HCX also needs the first-hour CVD to agree). Enter at 10:30. Stop
1 tick beyond the first-hour range (median ~98-128 pts, ~$200-250 per micro). Take half at +1R, move the rest to break-even, and
hold it to 15:55.

| version | period | trades | /wk | win | PF | net $/micro | $/mo | max DD | B25K pass / fail, median sessions | B50K pass / fail |
|---|---|---|---|---|---|---|---|---|---|---|
| HPX scale-out | 2021-25 | 975 | 4.5 | 57% | 1.31 | +19,846 | +397 | -2,643 | 50% / 49%, 24 | 42% / 55% |
| HPX scale-out | 2026 H1 | 77 | 3.0 | 52% | 1.03 | +253 | +43 | -2,355 | 13% / 58% | 6% / 59% |
| HPX scale-out | 2026 H2 | 69 | 2.9 | 57% | 1.25 | +1,505 | +274 | -824 | 16% / 71% | 0% / 43% |
| HP fixed 2R (same entries) | 2021-25 | 975 | 4.5 | 49% | 1.31 | +22,345 | +447 | -3,042 | 36% / 64%, 17 | 38% / 61% |
| HP fixed 2R | 2026 H1 / H2 | 77 / 69 | 3.0 | 43% / 49% | 0.96 / 1.38 | -344 / +2,572 | | | 14% / 71% ; 27% / 63% | |

Read honestly: this is a real, small, long-lived trend-day edge (all 5 years positive and PF ~1.3), and it is **already in the
book**: HC/HP have been tested 5+ times here (hcmaster 12-09, edge2 11-21, ofcont). Scale-out does not make more money than 2R.
It does cut the drawdown (-$2.6k vs -$3.0k), raise the win rate (57% vs 49%) and lift the 25K pass rate in 2021-25 (50% vs 36%).
It **fails the house bar** (PF >= 1.3 in every period: 2026 H1 is 1.03). Its first-hour stop is wide, so an eval passes in ~24
sessions at best and fails about half the time. **Not a rule. A paper lead the PC year can confirm (HCX row).**

## Survivors
**None passes.** The candidate to watch is **HCX** (and its twin HPX). Everything else is closed: DFX, EX, PB and VC lose. AS
and AK cannot happen on 5m bars, and AJ almost never fires on 5m bars. Those three move to the 1m files (on from tonight) as a new
pre-registration; I'm not tuning them here.

## What arrives from the PC, and when
- From the **first PC update after the lead lands this branch** (weekdays 16:00-17:30 ET), the tick autopilot (after 16:10 ET)
  runs `engine/of_flow_night` on the PC's own summaries: about 330 days, of which about 160 RTH sessions Nov 2025 - Jul 22 2026
  are out of sample. Each kick is at most 150 s, at most 360 s a night, and it resumes from its cache. The first full answer is
  expected the same night or the next.
- The status post gets ext block **`ofw`**: `{"HCX":"F96 1.22 1973 +-y",...}` = verdict, OOS trades, PF, net $ per micro,
  2026 halves, beats its twin. The full numbers are in PC `logs/orderflow/offlow_result.json`. The off switch is `LE_OFFLOW=0`.
- Frozen bar: >= 30 OOS trades, PF >= 1.3, net > 0, stress net > 0, both 2026 halves >= 0, beats its twin, placebo p < 0.10.
  Expected: AJ / AS / AK / VC = W (too few), DFX / EX / PB = F; HCX is the only open question.
- DOM: `engine/dom_detect.py` (iceberg / reload, pull / stack at a level, spoof = big size pulled before price gets there) runs on
  LE_DepthRec files once any exist. **Zero depth days exist**, and the recorder stays OFF until the one-time step below.

## What the owner should decide
1. **Nothing to arm, nothing changes in LIT / ATLAS.** No new order-flow strategy earned money today.
2. **The DOM recorder:** the five book-based setups (icebergs, pulling / stacking, spoofing, breakout into size, offer-pulling
   timing) cannot be tested until the book is recorded, and every day not recorded is lost. One step on the PC after 16:00 ET,
   flat: `python -X utf8 -m engine.wsbrain setup`, then NinjaTrader > NinjaScript Editor > F5.
3. **Wait for `ofw`** (1-2 nights). If HCX passes on the PC year, the next step is a paper / Sim lane for it, not money.

## Files, tests, counts
- Pre-registered first (commit 58e7653c): `DESIGN.md`, `engine/of_flow.py` (sha256 frozen in `engine/of_flow_night.py`).
- Runs: `run.py` -> `results.json`; post-hoc `hpx_check.py` -> `hpx_check.json`; `DATA.md`; `PLAYBOOK.md`.
- Wiring: `engine/of_flow_night.py`, `engine/tickrec.py` hook (own try/except, bounded), `tools/pc_report.py` ext "ofw"
  (OFW_KEYS, <= 200 B guard, first in EXT_TAIL), `tests/run_area.py` (pc area), `tools/module_tags.json`, `docs/ENGINE_MAP.md`.
- Variants: 8 rules + 8 twins, one management each, nothing tuned after the pre-registration. HPX's 2R comparison is post-hoc
  and labelled as such.
- Tests: `tests.test_of_flow` 39/39, `tests.test_dom_detect` 22/22, `test_of_hunt` 42/42, `test_of_new` 38/38 (its EXT_TAIL pin
  now checks the last 3), `test_of_edge` 35/35. `test_module_map` is 3/5, and the same 2 checks fail on base `pc` (untagged
  `engine/argus/*`). `tests/smoke.py` 11/11, `python -m engine.ninjatrader --selftest` rc 0, `test_lit_live --quick` rc 0 (120/120 trades identical). No bot file (server.py, engine/live.py, engine/lit_live.py, engine/ninjatrader.py) imports of_flow / of_flow_night / dom_detect (AST tests).
- Data: the 110 order-flow days were restored from `night-1215-ofdata` into the git-ignored `data/pc_days` and never committed.
  Only backtest tables are in this folder.
