# Order-flow CONTINUATION pack: in-sample smoke test + the PC's nightly full-year test (day-ofcont 2026-12-09)

Paper research only. Nothing here trades, sizes, arms, routes or touches live config / control.
Rules pre-registered in `DESIGN.md` (commit 7676ef0ce) BEFORE any run; code `engine/of_cont.py` (frozen, sha256 in
`engine/of_cont_night.FROZEN_SHA`); this run `python -X utf8 research/ofcont-2026-12-09/run.py <days>` -> `results.json`.

## Data

No `of-store` branch exists on the Olympus repo (the PC has still never pushed its year). The cloud's order-flow days are the
53 real tick-summary days of branch `of-days` (`research/orderflow/real_days`, 2026-09-27..11-26), the same set every earlier
order-flow study (of2, POSEIDON) used: **44 full RTH sessions (2026-09-28..11-26), ~8.8 weeks.**

## IN-SAMPLE SMOKE TEST ONLY (53 days: far too few for any verdict; all of them are in-sample forever)

Per micro (MNQ, $2/pt), $2.90 a trade, 2R or out at 15:55; 1 NQ = 10x. "Flow-against" = the twin's trades the flow condition
threw away. Placebo p = share of 2,000 random same-size picks from the twin's trades with mean R >= the candidate's.

| rule | trades | /week | PF | net $ | $/month | max DD | win | mean R | price-only twin (trades, PF, net $, mean R) | flow-against $ | placebo p |
|---|---|---|---|---|---|---|---|---|---|---|---|
| IB  range break on strong delta   | 5 | 0.57 | 0.61 | -180 | -88  | -264 | 20% | -0.43 | 26, 1.14, +207, +0.03 | +386 (21) | 0.67 |
| SG  sweep-and-GO                  | 8 | 0.91 | 1.35 | +211 | +104 | -329 | 38% | +0.10 | 10, 1.11, +78, -0.13  | -134 (2)  | 0.02* |
| OD  drive, first pullback         | 4 | 0.45 | 4.72 | +501 | +247 | -135 | 50% | +0.47 | 13, 1.04, +49, -0.10  | -453 (9)  | 0.35 |
| TD  noon trend day                | 2 | 0.23 | 2.24 | +221 | +109 | -178 | 50% | +0.49 | 12, 0.47, -736, -0.50 | -957 (10) | 0.08 |
| AC  afternoon trend to the close  | 4 | 0.45 | 1.19 | +25  | +12  | -132 | 50% | +0.15 | 10, 1.64, +255, -0.00 | +231 (6)  | 0.36 |
| VW  VWAP pullback with the flow   | 5 | 0.57 | 0.17 | -224 | -110 | -269 | 20% | -0.49 | 14, 0.18, -525, -0.67 | -302 (9)  | 0.26 |

\* SG keeps 8 of its twin's 10 trades: 45 possible picks, so 0.02 is the smallest p it can have. Not evidence.

What it says (and does not): 2-8 trades each, so every number above is noise-sized. Flow beat price alone on mean R in 5 of 6
(IB the exception: the breaks done on strong delta were the losers). The price-only continuation twins are mostly flat or losing
here, like the already-rejected ORB / IB / drive / momentum rules. Trade counts came in BELOW the 1-4 a week aimed at
(0.2-0.9): the flow conditions are strict. Not tuned (pre-registered): at these rates the PC's ~219 out-of-sample sessions give
~10-40 trades each, so TD (and maybe OD / AC) may stay "too few" (W) on the year. A looser version would be a new
pre-registration, not an edit.

## PENDING PC VERDICT

Nothing goes to `docs/TESTED_AND_REJECTED.md` yet: the PC decides. From the first PC auto-update after this lands (weekdays
16:00-17:30 ET), the tick autopilot (after 16:10 ET) runs `engine/of_cont_night.pc_nightly` right after `engine/of_cands`, on the
PC's own summary year (~313 tick days, ~263 RTH sessions to 12-07, ~219 outside the 53-day sample).
Frozen bar (DESIGN.md): outside the sample, >= 30 trades, PF >= 1.3, net > 0, both 2026 halves >= 0, AND mean R beats the
price-only twin -> PASS (a lead for the quant bar: PF >= 1.15 every period, placebo p < 0.05, DSR >= 0.95, Holm over 6),
else FAIL; < 30 trades = W. Full per-rule numbers (twin, flow-against, placebo, halves): PC `logs/orderflow/ofcont_result.json`.

How it shows: status post CORE, inside `ods`, key **`k`** (<= 160 bytes; ~159 with a normal year):
`"k":{"s":263,"IB":"F96 1.22 1973 +-y",...}` = verdict P/F/W + out-of-sample trades, PF, net $ per micro, halves (Jan-Jun,
Jul-Dec: + / - / . too few), y/n beats its price-only twin. While computing: `"p":[done,total]`. It is the FIRST thing the core
drops when the post is too big (before of_cands' `c`) and the LAST put back. Phone: nq/orderflow.html, card "Order-flow strategy
test (PC, full year)", 6 "Continuation: ..." rows after the of_cands rows.

## Red team (bot-side code on the live PC)

| risk | finding / fix |
|---|---|
| slow / hang the server or recorder | Runs only in the tick autopilot (its own scheduled process, `python -m engine.tickrec autopilot`), never in server.py or the recorder loop; only outside 09:25-16:10 ET weekdays; each kick <= 150 s and <= 360 s per ET night, ending >= 15 min before 02:00 ET (same seconds_left margin as of_cands). Whole 53-day run 1.1 s on the cloud (a year ~6 s); chunks of 20 days, deadline checked between chunks. |
| raise | Everything inside one try/except -> `{"ran": False, "error": ...}`; the tickrec hook has its own try too. Damaged cache / tiny / state files are rebuilt (tested). |
| writes outside logs/ | Only `logs/orderflow/ofcont_{result,tiny,state,cache}.json` (atomic tmp + engine/fsutil.replace). Tested: the folder holds exactly those 4. Reads summaries only, never ticks, never control/command.json or live config. Imports nothing that can trade (ast test). |
| status post overflow | tiny fitted to <= 160 B (drops l, t, v, s, then each cell's PF, then the last cells; "p" never cut); pc_report re-checks <= 200 B and drops a fat / damaged file; `_fit_core` drops `ods.k` first, `_refill` puts it back last and only if it fits. Not in core_sig / fingerprint: no extra posts. |
| break of_cands' frozen verdicts / cache | of_cands.py, of_candidates.py, of_strat.py untouched; own cache and files; test_of_cands 37/37, test_of_strat 37/37, test_of_drivestack 30/30 unchanged. |
| frozen file silently changed | the runner REFUSES to run when sha256(engine/of_cont.py) != FROZEN_SHA (computed on LF text, so a Windows CRLF checkout still matches - found in this red team: without it the PC would have refused every night). The cache is keyed on both frozen shas. |
| off switch | `LE_OFCONT=0`. |
| phone | `ofcModel` shows the rows when only `k` exists; malformed cells are skipped (`ofkCell` -> null). The lead must bump `sw.js` (helpers may not) so phones fetch the new orderflow.js. |
| also fixed | `engine/deadman.py` had no row in tools/module_tags.json (test_module_map failed on base); tagged pc-report, ENGINE_MAP regenerated. |

## Could not do

- No full-year run in the cloud: the year is only on the PC (no `of-store`). Placebo / DSR / Holm on the year are for the cloud
  once the year arrives (`ofcont_result.json` already carries the placebo p per rule).
- 2021-25 check impossible (no order flow before the PC's tick year), so even a PASS stays a paper lead.
