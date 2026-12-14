# Order-flow HUNT pack: in-sample smoke test + the PC's nightly full-year test (night-ofhunt 2026-12-14)

Paper research only. Nothing here trades, sizes, arms, routes or touches live config / control.
Brief: `PRO_METHODS.md`. Rules pre-registered in `DESIGN.md` + `engine/of_hunt.py` (commit ff16cffa7) BEFORE any outcome;
this run: `python -X utf8 research/ofhunt-2026-12-14/run.py` -> `results.json`. DOM: `DOM_SPEC.md`.

## Answer in one paragraph

No profitable order-flow strategy found tonight. Of 17 methods the best order-flow / DOM traders teach, 11 were already tested
here (most graded FAIL on the PC's full tick year), 2 need order-book data we have never recorded (icebergs, DOM pulling /
stacking), and the 6 untested ones were built as exact rules with price-only twins. On every order-flow day the cloud holds
(50 sessions, IN-SAMPLE SMOKE ONLY) **all 6 lost money** (-$111 to -$468 per micro over 10 weeks, PF 0.08-0.79), none passes
an eval at size, and 3 of the 4 price patterns behind them also lose over 2021-25. The real test (the PC's ~200 out-of-sample
sessions) is wired and runs from the first PC update window after landing; expect it to confirm the no.

## Data

- 53 real tick-summary days of branch `of-days` (2026-09-27..11-26) + 7 December days the PC sent (12-03..12-11), bars + footprint.
  **50 RTH sessions 2026-09-28..12-10, ~10 weeks**; 2026-12-11 dropped by the frozen thin-session guard (median bar volume 126
  vs 2,784-11,682 on every other day: the Dec->Mar roll inside the PC's file while it was asleep).
- Every one of these days is in-sample forever (DESIGN.md: several rules use hints found on them).

## IN-SAMPLE SMOKE TEST ONLY (50 sessions: far too few for any verdict)

Per micro (MNQ $2/pt; 1 NQ = 10x), $2.90 a trade, 2R or out at 15:55. Halves split at 2026-11-02. Twin = the same price event
without the flow condition. Pool = every price event as if taken; placebo p = share of 2,000 random same-size picks from the pool
with mean R >= the candidate's.

| rule | trades | /week | PF | net $ | $/month | max DD | win | mean R | halves A / B $ | price twin (n, PF, net $, mean R) | flow-against (n, net $) | placebo p | Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AB absorption at the extreme (footprint) | 7 | 0.7 | 0.49 | -215 | -93 | -420 | 29% | -0.19 | -315 / +99 | 34, 1.01, +15, +0.10 | 27, +7 | 0.56 | 1.0 |
| DE delta climax + reversal bar | 9 | 0.9 | 0.79 | -111 | -48 | -411 | 33% | -0.04 | -258 / +147 | 40, 0.96, -103, +0.07 | 31, +47 | 0.56 | 1.0 |
| SZ stacked-imbalance zone retest | 9 | 0.9 | 0.43 | -153 | -66 | -199 | 33% | -0.10 | -57 / -95 | 19, 0.28, -406, -0.53 | 10, -253 | 0.047 | 0.28 |
| VB VWAP 2-sd absorption fade | 15 | 1.5 | 0.62 | -233 | -101 | -296 | 27% | -0.22 | -135 / -98 | 31, 0.75, -365, -0.16 | 16, +401 | 0.69 | 1.0 |
| PD prior-session delta trapped at the open | 4 | 0.4 | 0.77 | -130 | -56 | -558 | 25% | -0.17 | +252 / -382 | 13, 0.51, -864, -0.33 | 9, -734 | 0.33 | 1.0 |
| LV developing-profile LVN pullback (Valentini) | 10 | 1.0 | 0.08 | -468 | -203 | -468 | 10% | -0.77 | -290 / -178 | 25, 0.58, -511, -0.34 | 15, -1 | 0.98 | 1.0 |

What it says (and does not): 4-15 trades each = noise-sized; nothing here is a verdict. But nothing even LOOKS good: every
candidate is negative overall, only AB, DE and PD have one positive half (and lose overall), and flow beat its own price twin on
mean R in only 2 of 6 (SZ, PD); for AB, DE, VB and LV the order-flow condition picked WORSE trades than price alone. SZ is the one
"flow picks better than chance" reading (p 0.047, Holm 0.28): it turns a terrible price pattern (pool -0.58R) into a slightly
losing one (-0.10R) - still a loser. VB's flow-against trades (+$401) beat its flow trades (-$233): the "absorbed push" read was
backwards here, the same thing the 12-02 / 12-07 studies found (NQ tends to continue with the flow, not reverse on it).
Combined pack: -$1,310 per micro in 10 weeks.

Trades / week: 0.4-1.5 each (the owner wants 2-4); all six together ~5.4 a week.

## Money and eval speed (smoke, size follows the stop at 40% of the room, rolling starts on each of the 50 sessions)

| rule | Builder 50K pass / fail / undecided | Builder 25K | Rapid EOD 25K |
|---|---|---|---|
| AB | 0 / 0 / 100% | 0 / 0 / 100% | 0 / 0 / 100% |
| DE | 0 / 0 / 100% | 0 / 16 / 84% | 0 / 16 / 84% |
| SZ | 0 / 0 / 100% | 0 / 0 / 100% | 0 / 0 / 100% |
| VB | 0 / 0 / 100% | 0 / 12 / 88% | 0 / 12 / 88% |
| PD | 0 / 0 / 100% | 0 / 0 / 100% | 0 / 0 / 100% |
| LV | 0 / 16 / 84% | 0 / 30 / 70% | 0 / 30 / 70% |

0% of starts pass any eval within the 10 weeks; "undecided" = too few trades to reach +$1,500 / +$3,000 either way; fail includes
"stuck" (room under $100: the 40% sizing never quite breaches, the bot stops). Days to pass: none.

## 2021-25 context: the price patterns alone (no order flow exists before the PC's year)

TradingView NQ1! 5m bars 2021-10-18..2026-12-03, 1,324 sessions, same mechanics, per micro:

| price twin | 2021-25 trades, PF, net $ | 2022 / 2023 / 2024 / 2025 PF | 2026 H1 | 2026 H2 (to 12-03) |
|---|---|---|---|---|
| AP new extreme, weak close (fade) | 1,006, 0.95, -$1,862 | 1.10 / 0.90 / 0.86 / 0.99 | 0.88, -$614 | 0.63, -$1,793 |
| DP new extreme + reversal bar (fade) | 1,046, 0.89, -$5,562 | 0.92 / 0.80 / 0.79 / 1.09 | 0.71, -$2,214 | 0.97, -$199 |
| BP VWAP 2-sd rejection (fade) | 863, 0.88, -$3,444 | 0.91 / 0.77 / 0.95 / 0.89 | 0.73, -$1,179 | 0.84, -$621 |
| PP opening 30-min drive (with it) | 659, 1.19, +$10,150 | 1.21 / 1.12 / 1.38 / 1.18 | 0.99, -$44 | 0.73, -$1,133 |

The three fade patterns lose in 2021-25 and in both 2026 halves: for AB / DE / VB to work, order flow would have to turn a
5-year loser into a winner, and in-sample it made them worse. PP (the 30-minute opening drive, 2R) earned in 2022-25 (~$2,700 a
year per micro) but loses in both 2026 halves - the same family already rejected (15-minute drive 1.03 / 0.95 / 1.09, wave1211;
POSEIDON / OD on the PC year), so it is not a new lead; PD's flow condition on top of it lost in-sample (4 trades).

## PENDING PC VERDICT (the real test)

Nothing goes to `docs/TESTED_AND_REJECTED.md` yet: the PC decides (frozen bar, DESIGN.md). From the first PC auto-update after
this lands (weekday 16:00-17:30 ET), the tick autopilot (after 16:10 ET) runs `engine/of_hunt_night.pc_nightly` right after
of_edge, on the PC's own summaries (~325 summary days, ~258-267 RTH sessions to 12-11, ~200 outside 2026-09-27..12-11).
Frozen bar: >= 30 out-of-sample trades, PF >= 1.3, net > 0, both 2026 halves >= 0, mean R > the price twin, pool placebo p < 0.10
-> PASS (a lead only: Holm, eval speed at size, a paper month, the owner's yes/no); else FAIL; < 30 trades = W.
At 0.4-1.5 trades a week, ~40 weeks out of sample give ~16-60 trades each: PD (~16) and maybe AB / DE / SZ may stay W.

How it shows: the status post ext block **`ofh`** (<= 160 B, after every other ext block, leftover room, else the rotating part):
`"ofh":{"s":265,"o":205,"dp":0,"AB":"F41 0.92 -310 -+n",...}` = sessions, out-of-sample sessions, days with a DOM file, then per
rule verdict P/F/W + out-of-sample trades, PF, net $ per micro, halves (Jan-Jun, Jul-Dec: + / - / . too few), y/n beats its twin.
While computing: `"p":[done,total]`. Full numbers (twins, halves, placebo, Holm): PC `logs/orderflow/ofhunt_result.json`.
Cloud read: `python tools/board.py read` or `tools.board.fetch_lite()["ofh"]`.

## Red team (bot-side code on the live PC)

| risk | finding / fix |
|---|---|
| slow / hang the server or recorder | Runs only in the tick autopilot (its own scheduled process), never in server.py or the recorder; only outside 09:25-16:10 ET weekdays; <= 150 s a kick, <= 360 s an ET night, ends >= 15 min before 02:00 ET (same margin as of_cont / of_edge); chunks of 20 day files, deadline checked between chunks; the cloud runs 60 days in ~2 s (a year ~10-20 s on the PC, footprint included) |
| raise | everything in one try/except -> {"ran": False, "error"}; the tickrec hook has its own try too; a damaged cache / state is rebuilt (tested); a broken days folder -> ran False |
| writes outside logs/ | only `logs/orderflow/ofhunt_{result,tiny,state,cache}.json` (atomic tmp + fsutil.replace); tested: exactly those 4 |
| reads | summaries only (bars + footprint), never ticks, never control/command.json or live config; imports of_candidates / of_cands only (ast test: nothing that can trade; server / live / lit_live / ninjatrader never import it) |
| status post overflow | tiny fitted to <= 160 B (drops v, o, s, dp, then each cell's PF, then the last cells; "p" never cut); pc_report keeps only OFH_KEYS and drops a file > 200 B; ext TAIL (before "ofe"): never moves another block; its progress "p" is not news (no extra ntfy posts) |
| other packs' frozen verdicts | of_cands / of_cont / of_edge files and caches untouched (own cache keyed on the frozen sha); test_of_edge's tail assertion updated to "ofe is last" |
| frozen file silently changed | the runner REFUSES to run when sha256(engine/of_hunt.py, LF text) != FROZEN_SHA (CRLF checkout still matches; tested) |
| off switch | `LE_OFHUNT=0` |
| live accounts | none: no account, no order, no Sim lane - research numbers only |

## Could not do

- No full-year run in the cloud: the year is only on the PC (no `of-store`). 2021-25 order flow does not exist.
- No DOM test: 0 depth days anywhere (`DOM_SPEC.md`: the recorder is built and OFF; it needs `python -X utf8 -m engine.wsbrain setup`
  + one NinjaScript F5 on the PC; 4 depth tests are pre-registered for when >= 60 sessions exist).
- No phone row yet (nq/orderflow.js shows ods "k"/"c" rows; an "ofh" row is a lead's choice and needs a sw.js bump).
