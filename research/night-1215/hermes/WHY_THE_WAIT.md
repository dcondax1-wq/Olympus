# Why the ~2 s entry wait exists (HERMES investigation, 2026-12-15)

## Short answer
The 2.0 s is **not** an order-safety wait. It is the poll alarm: `engine/live.next_wake` wakes the bot at **+2 s and +32 s
after every minute** (`poll_offsets`, default `(2.0, 32.0)`). It was introduced with the LIT live-fills work
(research/writeups/lit-live-fills.md: "poll 2 s after each minute") to replace a 60 s sleep that was not aligned to the minute
(an entry used to go ~95 s late). Its own docstring in engine/fast_entry.py: "+2 s is a safe guess that both are there".

## What the 2 s actually protects (checked one by one)
| Suspected reason | Verdict | Evidence |
|---|---|---|
| **Incomplete bar data** (the closed 1m bar not yet appended) | **YES, the real reason** | LE_BarFeed / LE_Feed append the closed 1m bar (`File.AppendAllText`, not atomic) and write `<ROOT>_1m_open.csv` on the **first trade of the new minute**, which can arrive 0.05 s (RTH) to 0.5 s+ (thin night) after the boundary. Polling before it = no signal this poll |
| **Forming-open missing → different size** | **YES** | LIT sizes from `<ROOT>_1m_open.csv` (the backtest fills at that open). Without it the size comes from the CISD close: 27 of 120 2026 trades would route other micros (lit-live-fills.md) |
| 5m bar at a 5m boundary (ATLAS, LIT 5m) | YES | same append path for `<ROOT>_5m.csv` |
| Half-written lines | already handled elsewhere | `NinjaTraderBars.load` drops a last line without `\n` (2026-11-03); `_1m_open.csv` is swapped atomically (`File.Replace`) |
| Duplicate orders | **NO** | handled by `place_bracket` (one entry per signal in the write-ahead state, `entries_day` hard cap, open-leg / position checks) — nothing time-based |
| Unconfirmed order state / position sync | **NO** | the adapter reads outgoing\\ after sending (`_wait` 50 ms steps, `fill_wait` 6 s, `verify_wait` 4 s) — after the order, not before |
| Bracket races | **NO** | the bracket goes out only after NinjaTrader reports the fill (never a naked stop/limit) |
| Data publication timing (NinjaTrader → file) | YES (= row 1) | first-trade-of-the-minute write |
| An incident that added it | **none found** | the 50-commit clone has no incident; the writeups describe it as a design choice ("by design", latency-2026-11-26.md). The 2026-10-20 rehearsal incident (an OIF read EMPTY by NinjaTrader → entry with no bracket for 94 min) is the reason for write-then-move publishing (`nt_write_mode "move"`), not for the poll offset |

So removing the 2 s blindly is unsafe only for one reason: the bot could decide on a minute whose bar / open is not yet in the
file. Waiting for **the data**, not the clock, keeps every decision identical.

## The safer event-driven alternative
1. **Already built, OFF:** engine/fast_entry.py (2026-11-20) wakes at boundary + 0.15 s and polls once the open file names the
   new minute and the 1m (and 5m) files' **mtime** is after the boundary; at the latest +2 s. Replay: same ledger ON vs OFF on
   2,304 polls; order ~1.8 s sooner.
2. **New tonight, OFF:** `engine/hermes/ready.py` checks the **content** instead of mtimes: the last *complete* line of
   `<ROOT>_1m.csv` is the minute that just closed, `_1m_open.csv` names the new minute, at a 5m boundary the last complete
   5m line is the 5m bar that just closed, and optional partner roots (ES) with a fresh file have their bar too. Every 10 ms,
   ~256 bytes a file, never later than +2 s. It closes the two gaps in the mtime check: a rewrite/trim that touches the file
   without the new bar, and a partner symbol not yet written. Tests: tests/test_hermes_exec.py "ready: ..." (5 checks).
   **Not wired** (the poll loop belongs to the loopspeed / chronos lanes tonight): the lead can make `fast_entry.first_tick_wait`
   call `ready.missing()` in place of its mtime test (one line), or chronos can use it on its new bar path.

## Second, smaller wait found on the order side
`NinjaTraderAdapter.send()` **blocks** until the entry fill and the bracket are confirmed (up to `fill_wait` 6 s + `verify_wait`
4 s). In a poll where LIT and ATLAS (or several accounts) enter in the same minute, the later lane's order waits behind the
earlier lane's fill + bracket confirmation (~0.1-0.3 s on a quick fill, seconds on a slow one). HERMES's `submit_bracket` is
non-blocking (returns once the file is published); the HermesAdapter still waits to keep LiveBot's contract, but on file events
(~10 ms) rather than 50 ms steps. Making the lanes submit first and confirm after (a `send_async` contract) is a LiveBot change
for the lead / loopspeed, not done here.
