# Lane factory-2 result (2026-12-01): 4 pro-trader setups through the strategy factory. 0 PASS, 2 WATCH, 2 NO.

Pre-registered in `DESIGN.md` (written before the run). Harness `tools/factory/run.py` unchanged, run via `run_f2.py` (OUT_DIR ->
`cards/`, so nothing was written into the shared checkout; `git status` there is clean). Batch `night-f2`, Holm across 4 specs.
NQ 5m 2021-10-18 -> 2026-11-27 (1,323 sessions), VIX daily from 2021-10-15. $500 risk a trade, size follows the stop, costs in.
Look-ahead check: 0 trips on all 4 specs (no spec fixes needed).

| idea (picked variant) | Jan-Jun $/mo | Jul-Nov $/mo | 2021-25 $/mo | PF (H1 / H2 / 21-25) | trades/wk (Jul-Nov) | max DD (H1 / H2 / 21-25) | Holm p | verdict |
|---|---|---|---|---|---|---|---|---|
| 8. Fisher ACD + pivot range (A 0.10, any day) | +$410 | +$199 | +$415 | 1.25 / 1.16 / 1.21 | 1.85 | -$1,656 / -$1,586 / -$5,587 | 0.14 | WATCH (Holm, does not add) |
| 5. Raschke Holy Grail 15m (ADX 25, 2R) | +$807 | +$1,082 | -$70 | 1.79 / 3.73 / 0.95 | 0.88 | -$3,132 / -$892 / -$9,144 | 0.54 | WATCH by harness, NO by owner rule (loses 2021-25) |
| 6. Brooks H2/L2 5m (15/20, trend-high target) | +$708 | -$1,099 | +$30 | 1.57 / 0.44 / 1.02 | 1.81 | -$1,540 / -$5,729 / -$10,506 | 0.54 | NO |
| 7. Connors VIX stretch day-2 long (jump15, 2R) | +$186 | -$25 | +$13 | 99 (2 tr) / 0 (1 tr) / 1.34 | 0.05 | $0 / -$129 / -$1,412 | 0.54 | NO |

## What it means
- **Fisher ACD** is the only one that makes money in all three periods with the rule picked on Jan-Jun (+$410 / +$199 / +$415 a month
  at $500 risk, 2-3 trades a week), survives +1 tick each side (+$394 / +$189 / +$395), and beats direction-flip placebo raw
  (p 0.036). It fails because: Holm p 0.14 (4 ideas tested), it does NOT add to LIT+ATLAS (Jul-Nov net/DD 11.3 -> 7.2), BLITZ
  correlation 0.42 (same morning-breakout days), MFFU evals are poor (Jul-Nov 50K: 0% pass in the window, too slow at ~$200/month;
  25K: 62% fail), 2025 lost -$3.3k, and the neighbour variant A = 0.15 loses both 2026 halves (knife edge on A). Narrow-CPR gate:
  best Jan-Jun PF (2.06) but Jul-Nov -$2,105 (PF 0.25) - the "pivot boss" trend-day gate did not hold.
- **Holy Grail**: the Jan-Jun pick (ADX 25, 2R) loses 2021-25 (-$3.6k, 2024 -$5.2k), < 1 trade a week. Paper lead only: the
  ADX 30 versions are positive in all three periods (swing target PF 1.40 / 1.61 / 1.39, 2R PF 1.16 / 1.29 / 1.32) but at
  0.6-0.9 trades a week and only +$140-215 a month; choosing them now would be post-hoc.
- **Brooks H2**: Jan-Jun +$708/mo, Jul-Nov -$1,099/mo (PF 0.44); every variant loses Jul-Nov and 2024-25. Rejected.
- **VIX stretch**: signal days match the brief (stretch3 0.64/wk 2021-25), but the stop below the RTH low on panic days is
  usually too wide for $500 risk at 1+ micro (5 of 7 Jan-Jun entries skipped) and 2026 has only 19 signal days in total: 3 trades
  in 2026, nothing provable. 2021-25 +$13-26/month. Rejected as a stand-alone; untestable as an add-on at this size.

## Files
`DESIGN.md`, `specs/*.py`, `run_f2.py`, `extra.py` (all variants x splits, +1 tick, per year, VIX census) -> `extra.json`,
`cards/<spec>/CARD.md|card.json|trades.csv`, `cards/_batch/night-f2.md|.json` (ready TESTED_AND_REJECTED lines for the 2 NOs).
