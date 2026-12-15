# Project HERMES (execution engine): result, night 2026-12-15

Branch `night-1215-hermes`. Everything new is **OFF by default and Sim-only**. No live file, live model or live config changed.

## For the owner (one minute)
| What | Result |
|---|---|
| Why entries wait ~2 s | It is the bot's poll alarm (+2 s after each minute), a guess that NinjaTrader has written the closed bar and the new minute's open. It does **not** protect against duplicate orders, brackets or position sync (those have their own guards). Full trail: `WHY_THE_WAIT.md` |
| Safer replacement for the wait | `engine/hermes/ready.py`: waits for the **data** (checks what is in the files, every 10 ms), never later than today's +2 s. Built + tested, not wired (the poll loop is another lane's tonight) |
| New order engine (HERMES) | Every order has an id, a journal record written before it is sent, and explicit states (INTENDED → RESERVED → SUBMITTED → ACKNOWLEDGED → PARTIALLY FILLED → FILLED → PROTECTED, or CANCELLED / REJECTED / UNKNOWN / RECONCILED). Stop + target go in on the **first** fill, even a partial one |
| Can a retry double a position? | No. HERMES never re-sends an entry. A duplicate fill from NinjaTrader's side is caught (position bigger than our orders) and flattened. Tested |
| Tests | 60/60 new checks on a simulated NinjaTrader; existing NinjaTrader self-test 82/82, socket 20/20, fast-entry 21/21 |
| $ | Speed: ~1.8 s sooner per entry once the ready gate is wired (worth $0 to ~$160/month per the 2026-11-20 study; ATLAS's 10-16-tick fills are where it shows). Safety: fewer ways to end up unprotected or double-sized |

## What changed (files)
- `engine/hermes/` (new package): `states.py` (states + allowed transitions), `journal.py` (fsynced JSONL intent records, torn-line
  safe, compaction via temp + `os.replace`), `core.py` (the executor), `adapter.py` (HermesAdapter = LiveBot contract), `ready.py`
  (bar-ready gate), `sim.py` (simulated NinjaTrader with faults).
- `engine/nt_socket.py` `make_adapter`: +9 lines. `{"nt_exec": "hermes"}` or `LE_NT_EXEC=hermes` **and** a Sim account → HermesAdapter;
  anything else (or any HERMES error) → the file bridge exactly as today. HermesAdapter refuses non-Sim accounts a second time.
- `tests/test_hermes_exec.py` (new; `tests/test_hermes.py` is the retired Wrapped app's suite, untouched).
- **No edit** to `engine/live.py`, `engine/ninjatrader.py`, `live_model*.json`, `tools/web_public/`, sw.js, build script, apps tables.

## How HERMES works
- **Ids:** order ids `LE<entry_t>H<lane><nonce><role>` (E entry, S1/T1 stop/target, O1 OCO, X close), used once ever (journal check).
  OIF names `oif_le_hm_<lane>_<order id>_<ms>_<seq>.txt`. Signal id `<lane>:<account>:<entry_t>`, strategy id, lane + NT account,
  instrument/contract, intended/actual qty + price, stop, target, reserved/submitted/consumed/ack/fill/protected times, NT state,
  error history, state history: all on the record.
- **Durable first:** signal marked used + record RESERVED (fsync) before the file exists; then write temp in `le_outbox\` (same
  volume), fsync, move into `incoming\` without ever replacing a file.
- **Truth = outgoing\ only.** The incoming file disappearing sets `consumed_at`, nothing else. Ack/fill/reject only from
  `<ORDER ID>.txt`; flat only from a `*_Position.txt` that exists and says FLAT (a missing file proves nothing).
- **Faults handled (each tested):** duplicate signal (also after restart), duplicate delivery (overfill → flatten), partial fills
  (protect k at once, CHANGE qty as fills grow), rejected entry (signal freed), rejected stop (flatten), NinjaTrader not reading
  (withdrawn after 4 s → proof it never ran), read-but-silent (UNKNOWN after 10 s, entries blocked; a late report revives it),
  disconnect during submission, process restart after submission / after fill / between publish and journal, stop-modify
  ignored (alert, old stop kept) or killed (flatten), target-modify killed (stop kept, owner told), OCO fired and OCO not fired
  (HERMES cancels after 5 s), adopt an open protected position on restart, hand position (entries blocked), NinjaTrader restart
  wiping outgoing (UNKNOWN until a FLAT file or `confirm_flat`).
- Kept from the file bridge: every entry gate (kill switch, session hours, CME holidays, throttle, size caps, roll guard, hand
  NQ position, all-connections-down, daily entry cap), the flat-time sweep, the account kill. The stop is never cancelled before
  FLAT is confirmed (CLOSEPOSITION only, NinjaTrader cancels working orders itself).

## Tests run (this container)
| Suite | Result |
|---|---|
| `python -X utf8 -m tests.test_hermes_exec` (new) | **61/61** |
| `python -m engine.ninjatrader --selftest` | 82/82 |
| `python -m engine.nt_socket --selftest` | 20/20 |
| `python -X utf8 -m tests.test_fast_entry` | 21/21 |
| `python tests/smoke.py` | 10/11: `test_atlas_deep` 16/17 fails **identically on the untouched base** (not this branch) |
| `python -X utf8 -m tests.test_lit_live` (full) | **OK**: day-end 120/120 identical; intraday 9,941 polls 0 differences (+29 on the known day 2026-04-03); LiveBot paper 2/2 entries, 2/2 exits |
| account B suites | funded 72/72, local 29/29, min_room 21/21, start 32/32; `test_second_account_b` 4 FAIL (ema_lon_vix research-trade checks 2026-10-02 / 08-19) **identical on the untouched base e1e51dfc** (pre-existing, not this branch) |

## Risks / limits (honest)
- v1 routes **micro MARKET entries only**: no scale-in adds (refused, `route_adds = False`), no minis split, no limit entries.
- HermesAdapter.send still waits (event-driven) for fill + protection to keep LiveBot's contract; the order-side gain is small.
  The real latency win is the ready gate (needs wiring) and a future non-blocking `send_async` across lanes (LiveBot change).
- The outgoing order file has no price: a CHANGE counts as taken when NinjaTrader rewrites the report with a live state. If
  Tradovate rejects a CHANGE but leaves the order Working with its old price and rewrites the file, HERMES would read it as
  taken. PC checklist item 8-9.
- UNKNOWN blocks entries until a FLAT position file or the owner's confirm: safe, but can cost a trade after a NinjaTrader restart.
- Name clash: `docs/HERMES.md` (12-10 bar bridge proposal) and `tools/hermes/` (Wrapped app) also say HERMES. This one is
  `engine/hermes/` (execution).

## Needs the PC / Sim to verify
`PC_CHECKLIST.md` (16 items: ORDER ID reuse, PARTFILLED format, OCO after one member dies, stop CHANGE through the market on
Tradovate, CHANGE confirmation, CLOSEPOSITION spelling, position file after FLAT / after a NinjaTrader restart, latency).
Switch on for a Sim week only: account cfg `{"nt_account": "Sim101", "nt_exec": "hermes"}`.

## Timing fields (lead + chronos, 2026-12-15)
`Hermes.fill_row(entry_id)` gives one row per entry under the names datapipe / chronos join on (unix **seconds**, like
fills.jsonl.gz; chronos's waterfall is ms): entry_t / signal_t, decision_t, send_t, consumed_t, ack_t, fill_t, exch_fill_t,
quote_at_send, filled_qty, fill_px, model_px, reject_reason, exit_order, exit_send_t, exit_fill_px, exit_fill_t, exit_filled,
commission_usd, acct_pnl_usd. decision_t / quote_at_send come from the intent (the caller passes them). exch_fill_t,
commission_usd and acct_pnl_usd are None: the ATI files have no exchange time, commission or account P&L. Not yet fed into
datapipe (HERMES is OFF); the lead wires it when HERMES runs on Sim.
