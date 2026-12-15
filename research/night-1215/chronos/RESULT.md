# CHRONOS: bar-feed failures (night-1215-chronos, 2026-12-15)

Paper only. No strategy, sizing, arming or live-config change. Event delivery ships behind `LE_CHRONOS_WAKE` (default OFF).
Detail: `docs/CHRONOS_FEED.md`. Raw harness output: `sim_result.json`.

## In one line
The bar itself is not what's slow. The late checks come from a busy bot loop, plus a timer that waits for its next slot.
The new journal measures every step on the PC; the opt-in event wake removes most of the timer wait.

## What the 12-14 "too late" holds were (reconstructed from the 80 archived PC posts, the cloud's only record)
| | Count | Money |
|---|---|---|
| Holds recovered (PC said 11-12 that day) | 10 | - |
| Outside every ATLAS member's hours (no trade possible) | 8 | $0 |
| ... of which the bot restart at 22:03 ET (first poll after start, 231 s) | 1 | $0 |
| Exactly 62 s (the "+2 s missed, poll ran 30 s+, next slot +62 s" fingerprint) | 6 | - |
| Inside a member window: 10:15 ET (MACD/S-R, 68 s), 11:25 ET (S-R, 83 s) | 2 | unknown: no MISSED line on the board; the cloud's bars end Fri 12-11, so I could not replay them |

12-10 (59 holds) is not in the archive (ntfy keeps 12 h; the cloud copy began 12-14). The PC's own logs are needed for it.
A hold is not a missed trade: 8 of 10 could never have traded.

## Root causes found (code audit + model)
1. **A slow poll turns into a 62 s check.** If the +2 s poll misses the bar and runs 30 s or more, the next slot is +62 s, past ATLAS's 45 s limit.
   The model gives 0.08% late at normal poll lengths, 5.7% at 31 s and 13.8% at 45 s, all at 62 s, the same fingerprint as the PC.
2. **A bar that lands during a poll waits until +32 s.** `_await_nt_bar` reads the file's mtime after the poll, so it misses the change.
3. Exporter: a bar is written at the next bar's first trade. That takes milliseconds in RTH and up to tens of seconds in a thin overnight minute. Unchanged, because closing on a timer would change the bars the backtest uses.

## Measured (this cloud container, 4 CPUs; the PC is slower and must be measured there)
| What | Target | Result |
|---|---|---|
| Exporter -> Python delivery, 1,432 bars, real LIT calc running on 2 threads | p95 < 500 ms | **p50 13 ms, p95 25 ms, p99 32 ms, max 100 ms** |
| Lost lines identified | all | **8 of 8 injected**, each by sequence number |
| Duplicates processed twice | 0 | **0** (8 injected dup lines + 239 lines re-read after a file rewrite, all dropped) |
| Half-written lines / writer restart / file rewrite | handled | 8/8, 1/1, 1/1, 0 errors |
| Silent exporter recorded | yes | 1 silent + 1 back row for a 3 s stall |
| Stale bar recorded | yes | unit test: one row 20 s after the close, once |
| LIT strategy calculation | p95 < 100 ms | **p50 8.8 ms, p95 58.5 ms** |
| ATLAS calculation (3 members, once per 5m open per ATLAS account) | p95 < 100 ms | **p50 123 ms, p95 127 ms: MISSES the target** (loopspeed lane) |
| Broker send -> ack -> fill | measured separately | not here: comes from the PC's order logs in the report (12-09 autopsy: ack <= 0.25 s, fill 0.08-1.36 s) |

Check age at the 5-minute open (model: 6,000 minutes, first trade from real NQ 1m volume, the delivery measured above):
| Poll length | Today (timer) p50 / p95 / late | Event wake p50 / p95 / late |
|---|---|---|
| 2 s | 2.0 s / 32 s / 0.08% | 0.25 s / 4.3 s / 0% |
| 15 s | 2.0 s / 32 s / 0.08% | 0.25 s / 17.8 s / 0.08% |
| 31 s | 2.0 s / 62 s / 5.7% | 0.76 s / 32.5 s / **0%** |
| 45 s | 2.0 s / 62 s / 13.8% | 0.62 s / 47.2 s / 6.4% |
The event wake removes the 62 s cliff up to about 30 s polls. Past that, only a faster loop helps.

## Built (branch night-1215-chronos)
* `ninjatrader/LE_Feed.cs`, `LE_BarFeed.cs`: an append-only journal `le_feed\chronos\bars-<day>-<src>-<run>.csv`. Each bar gets a sequence number,
  the next trade's exchange and receipt times, the exporter detect time and the write time. The bar files are unchanged. To turn it off, create `le_feed\chronos_off.txt`.
  Both files compile together as C# 5 against stubs (new `tests/nt_stub/NtStubsIndicator.cs`). The HERMES stage-2 diff still applies.
* `engine/chronos/`: the reader thread (20 ms), the waterfall log `logs/chronos/wf-<day>.jsonl` and a hook on the bot instance (engine/live.py is not edited).
  The hook stamps poll wake, start, LIT calc, route, ATLAS and end. Also: the report (`python -X utf8 -m engine.chronos.report --days 7 --fills`, `--posts DIR`) and the harness (`python -X utf8 -m engine.chronos.sim`).
* `server.py`: `_chronos_feed()` after `_poll_timing()`. Tracing is ON on Windows (`LE_CHRONOS_TRACE=0` turns it off); the wake is OFF.
* Tests: `tests.test_chronos_feed` 41/41. Also passing: LE_Feed C# test, hermes check, `tests.test_lit_live` (9,941 polls, 0 differences), NT selftest (exit 0).
  Smoke 10/11: `test_atlas_deep` 16/17 is the same on the base commit (not this lane).

## Needs the PC (cannot be measured here)
1. The new .cs files land and NinjaTrader compiles them (after 16:00 ET, flat). Then a week of runs fills every column. Real p50/p95 per step comes from `engine.chronos.report --days 7 --fills`.
2. Lead wire: put `bot.health["chronos"]` (counts + delivery p50/p95) into a PC post, so the cloud sees it without the logs.
3. Real poll length on the PC at the boundaries, to confirm the 30 s+ cause (`health.poll_stages` already has it, but no post carries it).
4. Turn on `LE_CHRONOS_WAKE=1` only after the lead's red team and one week of trace data.
