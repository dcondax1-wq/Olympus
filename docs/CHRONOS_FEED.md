# CHRONOS feed: NinjaTrader -> Python bar delivery (night-1215-chronos)

Not the nightly bar archive (docs/CHRONOS.md, `engine/chronos_hook.py`): this is about **when** a closed bar reaches the bot,
and proving it per event. Numbers: `research/night-1215/chronos/RESULT.md`.

## How a bar travels today (audit)

| Step | Where | When it happens |
|---|---|---|
| 1. Bar closes | CME | the minute boundary |
| 2. NinjaTrader knows it closed | `LE_Feed.cs` `SafeUpdate` (BarsRequest.Update) / `LE_BarFeed.cs` `OnBarUpdate` (Calculate.OnBarClose) | at the **first trade of the next bar**: milliseconds in RTH, can be many seconds in a thin overnight minute |
| 3. Exported | the same call: one line appended to `le_feed\<ROOT>_<N>m.csv` | right after step 2 (no queue, no timer) |
| 4. Python reads it | `engine/live.py` `_sleep_s`: polls at **+2 s and +32 s** after each minute; if the +2 s poll found the 1m bar missing it re-polls when the 1m file's mtime changes, up to +20 s (`_await_nt_bar`) | the next poll slot **after the previous poll has finished** |
| 5. Strategy | `poll_once`: bars merge -> `lit_live.run` (LIT) -> `_route_signals` -> ... -> `_account_b_tick` (ATLAS probes the 5m open; > 45 s old = "late", not probed) | inside that poll |
| 6. Order | `engine/ninjatrader.py`: OIF file written (send), NinjaTrader picks it up (ack), fill | logged per leg (`engine.datapipe.day_fills`) |

What was missing: no timestamp for steps 2-3 at all, no sequence number (a lost bar line was invisible), no record of which
poll first used a bar. Two gaps found in step 4:
* **A busy loop turns into a 62 s check.** If the +2 s poll misses the bar (it landed a moment later) and that poll runs 30 s
  or more, the next slot is +62 s. ATLAS then holds the 5m open as "late". 6 of the 10 holds recovered from 12-14 are exactly
  62 s.
* **A bar landing during a poll waits for +32 s.** `_await_nt_bar` notes the file's mtime *after* the poll; a bar written while
  the poll ran already changed it, so no further change comes and the 20 s watch runs out.

## Options weighed (simplest reliable wins)

| Option | Verdict |
|---|---|
| NinjaScript event-driven export | Already event-driven (step 2-3 run on NinjaTrader's own update). Kept; it now also stamps times. |
| Named pipe | Python needs pywin32/ctypes; a reader that is not connected loses events unless NinjaScript buffers; a blocking write would sit on NinjaTrader's data thread. Rejected. |
| Local socket | Same buffering / reconnect problem plus firewall prompts; the order lane has its own socket work (engine/nt_socket.py). Rejected for bars. |
| Local queue (ZeroMQ / Redis) | New installs on the PC, a service to keep alive. Rejected. |
| **Append-only event file, sequence numbers, line-atomic publication** | **Chosen.** One short line per event after the bar file append; survives a bot restart (the reader replays the day); no new dependency; a lost line shows as a missing number. |
| Independent ingestion worker | A daemon thread in the bot process (a separate process would need IPC again). Measured under real strategy load. |

## The journal (exporter side)

`le_feed\chronos\bars-<UTC yyyyMMdd>-<src>-<run>.csv`, `src` = `feed` (LE_Feed add-on) or `chart-<ROOT>` (an LE_BarFeed
chart). One writer per file; one file per writer start and UTC day; 7 days kept.

```
#chronos v1 seq,run,kind,root,tf,bar_open,o,h,l,c,v,tick_exch_ms,tick_recv_ms,detect_ms,write_ms,note
5,02f3ab5c,bar,MNQ,1,1797306720,110,111,109,110.25,10,1797306780012,1797306780031,1797306780033,1797306780034,
```
* `bar` is written **after** the bar file append, so a reader of the line always finds the bar in the CSV.
* `tick_exch_ms` / `tick_recv_ms`: the next bar's first trade (exchange time, NinjaTrader's hand-over); `detect_ms`: the update
  that closed the bar ran; `write_ms`: the line went to Windows.
* `hist` = a history (re)write (start / re-subscribe / chart takes its files back): no per-bar lines for those bars.
* `hb` every 15 s from the add-on (`connected=`, `problems=`): proves the exporter lives when no bar comes.
* `seq` 1, 2, 3... per run; a folder change (shadow <-> live) starts a new run.
* Off: create `le_feed\chronos_off.txt`. The bar files are byte-for-byte as before either way.

## The reader and the waterfall (Python side, `engine/chronos/`)

* `Ingestor` (thread `chronos-ingest`): every 20 ms reads only what each journal file grew by, complete lines only. Drops a
  duplicate bar (same root/tf/open from any writer; prices changed = also counted as a revision), names every missing seq,
  records a bar not there 20 s after its close (market open) and a heartbeat older than 45 s.
* `hook.install(bot)` (from `server.py` `_chronos_feed`, after the poll timing): wraps the bot **instance** (engine/live.py is
  not changed). Each poll leaves one `poll` row: why (timer / event), start, LIT calc start+end, route start+end, ATLAS
  start+end, end, which bars it saw, the entries it routed.
* Log: `logs/chronos/wf-<UTC day>.jsonl` (bar / poll / gap / stale / silent / hist / start rows). `bot.health["chronos"]` =
  counts + delivery p50/p95.
* Report: `python -X utf8 -m engine.chronos.report --days 7 --fills` (on the PC) prints every segment's p50 / p95 / p99 / max:
  feed, exporter wait for the next trade, exporter write, delivery, Python has it -> poll uses it, LIT calc, poll -> order step,
  bar close -> poll (the check age), order send -> ack, ack -> fill. `--posts DIR` rebuilds late holds from archived PC posts.

## Flags

| Flag | Default | What |
|---|---|---|
| `LE_CHRONOS_TRACE` | OFF (botland red team 12-15: was ON on Windows) | journal reader + waterfall log. Read-only. `1` = on. |
| `LE_CHRONOS_WAKE` | **OFF** | event delivery: the wait for the next poll also ends the moment a new 1m/5m bar line lands (at a 5-minute boundary up to 1 s more for the companion bar); the +2 s timer poll right after an event poll of the same boundary is skipped. The +2 s / +32 s timer stays the fallback; a journal with no line for 3 min = the timer exactly as before. A running poll is never interrupted. |

Duplicate signal processing: the bot already polls the same bars twice a minute and dedupes entries by signal (`seen`,
signatures); an event poll is one more poll of the same kind, never a second order (`engine/fast_entry.py` relies on the same
property: a poll is a pure function of the bars).

## Tests

`python -X utf8 -m tests.test_chronos_feed` (journal, reader faults, hook, report, and with mono the C# 5 compile of LE_Feed.cs +
LE_BarFeed.cs in one assembly via `tests/nt_stub/NtStubsIndicator.cs`, plus the LE_Feed behaviour driver's journal).
Harness: `python -X utf8 -m engine.chronos.sim`.
