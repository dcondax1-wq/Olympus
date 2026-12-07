# POSEIDON order flow: why the data is stuck, and the edge so far (night-of 2026-12-07)

Paper research only. Nothing here trades, arms, sizes or touches a live file.

## In one table

| what | result |
|---|---|
| Why no order-flow days reach the cloud | **PC side.** The PC has never pushed to the Olympus repo (no `of-store` branch, no PC-written branch at all): its git road is OFF until the owner's one GitHub sign-in. The ntfy road sent 0 pages / 0 "held" lines in ntfy's 12 h cache (250 msgs a day go to status posts; the PC is now off at weekends, when the budget used to be free). |
| What the PC holds | 319 tick days, 2025-11-28 .. 2026-12-04, no holes (its own 12-06 16:42 ET post) |
| Owner's one line (PC, Olympus folder, evening, bot flat) | `python -X utf8 -m engine.ofgitpush --signin` |
| Fixed without the owner | The PC now runs the full-year test ITSELF each night on its own 319 days and puts the answer in its core status post (`ods`, ~140 bytes). The yes/no reaches the cloud even with no sign-in, the first night after this lands and the PC updates. |
| Edge on the 53 cloud days (costs in, 1 micro) | 9 trades, 1.05/week, PF 5.0, **+$3,223** ($1,624/month), max DD -$625. Without the best trade +$1,663; without the best two +$831. |
| Verdict | **NOT YET.** Holds up after real costs and real stops, but all 9 trades sit inside the days the lead was found on. The pre-registered year test decides (30+ out-of-sample trades, PF >= 1.3, beats plain Drive-T, both 2026 halves >= $0). |

## 1. Diagnosis: which side, which step

| road | state | evidence (2026-12-07 ~02:40 UTC) |
|---|---|---|
| git (`engine/ofgitpush`, PC -> branch `of-store`) | never ran | `git ls-remote` dcondax1-wq/Olympus: no `of-store`, and no branch the PC writes (`data`, `pc-data`, `heartbeat` all absent). Switch OFF until `--signin`; the PC reads the public repo anonymously, so it has no push sign-in. |
| ntfy last call (`engine/ofbackfill`) | starved | data topic: 0 signed "bf" pages, 0 held lines in ntfy's 12 h cache. Status posts use most of the 250/day; the last call keeps only what is left in the final hour, flat only; PC off Fri-Sun. |
| cloud harvest (`tools/of_backfill.py`) | worked; message misleading | polling works (HTTP 200). "the PC's ntfy reset is not known yet" printed in EVERY fresh session (the value lived in a gitignored local file). **Fixed:** shows the estimated 00:00 UTC reset (19:00 ET; pages 18:00-19:00 ET; harvest by 21:00 ET). |
| PC status post | tick-count block `tr` is cut from every post | the 2-part ext is full (`tr, pr, bf, glog, bx, upd, tpa ...` listed as "cut" on 12-06). So the new `ods` line rides the CORE post and is the first thing trimmed when space runs out (never a money line). |

`python tools/of_backfill.py --status` now prints a `diagnosis` block: git branch present?, ntfy pages / held lines, the PC's `ods` verdict, and the owner's one line only while it is still needed.

## 2. The edge on the data we have (53 tick days = 43 full RTH sessions, Sep 28 - Nov 25 2026)

Rule frozen before this run (`engine/of_drivestack.py`): 09:30-10:00 drive >= 0.15 x ATR14 (Drive-T); count drive bars with a stacked imbalance (3+ levels at 3:1, min 5 contracts) with the drive minus against it; trade only when > 0. Entry at the 10:00 open; stop 1 tick beyond the drive's opposite extreme; ONE target (walk-forward pick from 1/1.5/2/3R or none), else out at 15:55. Costs $1.90 a round trip + 1 tick slippage each side = $2.90 a trade. A bar touching both stop and target = the stop.

| book (1 MNQ) | trades | /week | PF | net $ | $/month | max DD | avg risk |
|---|---|---|---|---|---|---|---|
| **POSEIDON drive-stack** | 9 | 1.05 | 5.02 | **+3,223** | +1,624 | -625 | $582 |
| Drive-T, no flow gate | 16 | 1.86 | 1.74 | +1,788 | +901 | -950 | $536 |
| Drive-T, flow AGAINST the drive | 7 | 0.81 | 0.11 | **-1,435** | -723 | -1,482 | $478 |
| flow gate, no 0.15 ATR filter | 22 | 2.56 | 2.21 | +3,069 | +1,546 | -789 | $367 |
| drive-stack, target 1R / 1.5R / 2R / 3R / none | 9 | 1.05 | 4.3 / 4.5 / 5.0 / 4.9 / 4.9 | +2,644 .. +3,223 | | -625 | |
| Drive-T as tested 12-04 (0.6 ATR stop, no gate) | 16 | 1.86 | 2.13 | +2,171 | +1,094 | -550 | $739 |

Robustness: halves (to/from Oct 27) 5 trades +$1,758 / 4 trades +$1,465. A random gate with the same day count earns as much 2.5% of the time (p 0.025), still inside the discovery sample, so not independent proof. Target choice does not matter (PF 4.3-5.0 for every target); the walk-forward target never left its 2R default (warm-up 10 > 9 trades), so it is tested for real only on the year. Eval fit: average risk $582 a micro = 1 micro at most on a Builder 50K ($2,000 drawdown); ~$1,600/month on 1 micro would pass $3,000 in ~2 months - on 9 trades, a hint, not a plan.

With LIT / ATLAS (their 49 trades in the same weeks): 6 of the lane's 9 days also had a LIT/ATLAS trade; on those days 5 of 7 LIT/ATLAS trades were the OPPOSITE way; daily R rank correlation +0.13 (close to independent); on shared days lane +2.1R, LIT/ATLAS -0.3R. Because it often points the other way it must run on its OWN account (as Drive-T on 12-04), never on the LIT/ATLAS accounts.

## 3. The full-year test is one command

- Cloud, the moment the data lands: `python -X utf8 tools/of_oos_night.py --pull --force` (restores `of-store` + `of-days` into `data/pc_days`, runs lane A AND the drive-stack check, writes `research/orderflow/oos/result.json` + `drivestack.json`). The nightly cloud run (`tools/learn_night.py` step `oos`) now includes the drive-stack check whenever new days come in.
- The PC: `engine/tickrec.autopilot` runs `engine/of_drivestack.pc_nightly` once a day outside 09:25-16:10 ET (again when new summary days are built): reads `logs/datapipe/days` (~8 s for a year; only the drive bars' footprint), writes `logs/orderflow/drivestack_{result,tiny,state}.json` + the paper forward log `drivestack_paper.jsonl` (one row per session from 2026-12-07, never twice). Status post: `ods = {v: W/P/F, sd: summary days, s: sessions, n, pf, net, pm, dd (out-of-sample, per micro), fn/fnet (forward paper)}`. `LE_OFDRIVESTACK=0` = off.
- Verdict rule (in code before any out-of-sample day): weak < 30 out-of-sample trades; PASS = PF >= 1.3, net > $0, beats plain Drive-T's mean R, both 2026 halves >= $0; else FAIL. The 53 discovery days never count.

## 4. Paper lane

No Sim-account lane yet, on purpose: the edge has not survived out-of-sample. The PC keeps a paper forward log only (no orders, no account) from 2026-12-07. If the year test says PASS, next is a Sim lane on the existing OF lane framework (`engine/of_lane.py`), with the owner's yes.

## Files

`engine/of_drivestack.py` (rule, year test, PC nightly, paper log); hook in `engine/tickrec.py` (autopilot); `tools/pc_report.py` (`ods` in CORE_KEYS, dropped first by `_fit_core`); `tools/of_backfill.py` (`diagnose`, `lastcall_line`); `tools/of_oos_night.py` (`--pull`, `drivestack`); `tests/test_of_drivestack.py` (30 checks, pc area). Research: `drive_stack.py` (books, permutation, overlap), `drive_stack_result.json` (every trade + session), `lit_atlas_sep_nov.json` (the 49 LIT/ATLAS trades used for the overlap).
