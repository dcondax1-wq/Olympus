# Live loop speed: ATLAS stops missing its own 5-minute opens (night-1215-loopspeed)

Branch `night-1215-loopspeed`. Paper and test only: no live config, no `live_model*.json`, no web pages touched.

## The problem in plain words
ATLAS (account B, the funded 25K) only enters within 45 s of a 5-minute open. On the PC the loop was slow, so many opens
were first looked at 49-215 s late and held "too late": 59 times on 12-10, 11 times on 12-14. Each missed open is a
research trade that never happens. For scale: the 11-27 10:10 S/R LONG that ATLAS's funded 25K skipped paid +$304 on
1 micro on the other accounts.

Why it was late: in each poll, ATLAS ran **last**, after slow read-only work (ES learning bars, Bot Brain, alerts,
charts). When that work ran long, the poll pushed past the next +2 s / +32 s wake and the 5m open's first poll came a
minute late. Every 5 minutes the ES learning refresh (a full ES bar merge) landed exactly on the 5m-open poll.

## What changed
| What | Before | Now |
|---|---|---|
| Order of work in a poll | LIT route, guards, life, **alerts**, save, account C, Rapid, **ES learning, Bot Brain**, second route, **ATLAS**, fleet... | LIT route, guards, life, save, account C, Rapid, second route, **ATLAS**, fleet, keep-alive, then the read-only tail |
| Slow read-only work (alerts, ES learning, Brain, "your call", paper twins, charts) | ran every poll, however long | runs only if it fits before the next scheduled poll; else waits (forced after 5 min, never across a 5m open) |
| ATLAS sizing | from the open's stop distance | from the LARGER of the open's distance and the latest price's distance (size can only shrink); price past stop/target = no order |
| Time check | at the poll's start only | again right before the order: later than 45 s = no order, reason saved |
| Timings | poll_ms, lit_ms | per-step ms + deferred steps (`health.poll.steps`), ATLAS's last 12 opens (`age_s`, `probe_s`, `send_s`), the chronos waterfall (below) |

No entry, exit or target rule changed. LIT still decides and routes first; ATLAS still reads LIT's fresh state for the
no-hedging rule (so it cannot move before LIT's run).

Files: `engine/live.py` (poll_once laps + reorder, `_tail_step`, `_Laps`), `engine/account_b.py` (`size_risk`, send-time
check, probe timings), `engine/accounts.py` (`poll_steps_block`, `waterfall_block`), new `engine/poll_waterfall.py`,
new `tests/test_loopspeed.py` (in run_area pc + nq), `tests/test_poll_timing.py` (alerts now after the save),
`research/night-1215/loopspeed/replay_timing.py`.

## Chronos waterfall (lead's ask)
Every poll appends one row to `logs/chronos/poll_timing.jsonl` (real bot; rolls at 20 MB): poll start, the 5m open
(bar completion), NinjaTrader 5m/1m file mtime, then seconds after the poll start for bars read, LIT calc start/end,
LIT routed, ATLAS done, poll end; and for ATLAS's open: probe, model start/end, order prepared, handed to the adapter
(ack/fill: hermes). p50/p95 over the last 200 open polls go in the le-live post (`health.poll.waterfall`).
`python -m engine.poll_waterfall` prints the summary from the file.

## Real numbers from a replay (cloud, wall clock, 2 whole sessions 08:00-16:00, 1,920 polls, 192 5m opens)
| Stage at a 5m open | p50 | p95 | Target |
|---|---|---|---|
| Bars read + merged | 55 ms | 64 ms | |
| LIT strategy calc | 69 ms | 80 ms | < 100 ms: **met** |
| ATLAS model run (second.run) | 183 ms | 208 ms | < 100 ms: **missed** |
| Poll start -> ATLAS done | 438 ms | 511 ms | |
| Whole poll | 442 ms | 516 ms | |

Also found: 118 ms (p50) between LIT's run and its routing (`lit_misc`: eval clock, broker balance, events, hand-close,
combo sync, price limit), on LIT's own order path. Next speed win; not touched tonight (LIT path, needs its own proof).
The PC is far slower than the cloud (Surface 2026-10-25: 32 s polls); the le-live steps will show where, after one day.

## Tests (before = pc a0e7a3bd, after = this branch)
| Test | Before | After |
|---|---|---|
| test_lit_live (live loop = backtest) | 9,941 polls / 120 days, 0 differences (+29 on known day 04-03) | identical: 0 differences (+29 on 04-03) |
| smoke | 10/11 (test_atlas_deep red, already red on pc per STATE) | 10/11, same one |
| ninjatrader --selftest | pass | pass |
| test_atlas_miss | 29/29 | 29/29 |
| account B funded / local / min_room / start / account_box | 71/71, 28/28, 21/21, 32/32, 41/41 | same |
| test_second_account_b --quick | 45/47 (10-02 EMA: research $ +1,159.54 vs +1,176.69 booked) | 45/47, the same two |
| test_atlas_exec | OK | OK |
| test_poll_timing | 14/15 ("other threads" check, already red) | 14/15, same one (order expectation updated: alerts after the save) |
| test_loopspeed (new) | n/a | 18/18 |

Full test_second_account_b (~85 min) not run to the end on either side (my 15-min timeout); the quick run is identical.

## Risks
- If the PC's slow part is the bars fetch or LIT's own run (both still before ATLAS), this does not fully fix it. The
  new step timings in le-live will say so after one trading day.
- On a slow PC, "setup armed" pushes, AI watch and narrator lines can wait up to 5 minutes (only when they do not fit).
- `poll_ms` now excludes the alerts (they moved after the save); the fast alarm's limit only gets looser.
- Merge with `day-latefix`: one conflict in `engine/account_b.py`. Keep this branch's lines and call
  `self.size_risk(t, d, risk, px, late_px)`; latefix's own `risk_sz` block becomes redundant.
- ATLAS on the 50K combo (`engine/combo50k.py`, OFF) keeps its old sizing.
