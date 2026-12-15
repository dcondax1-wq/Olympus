# Night 2026-12-15 — false "Self-heal could not fix: the bot server does not answer" (branch night-1215-selfheal)

## What happened on 2026-12-14
- 16:32 ET the board said: "Self-heal could not fix: the bot server does not answer while it should run".
- The PC's own status posts (public ntfy topic, fetched tonight) say the server was UP the whole time:
  16:03 up, 16:20 up, **16:35 up**, 16:51 up ... No restart, no crash around 16:32.
- Cause: self-heal had its OWN weak probe: only the sync route `/api/health/ping`, 4 s timeout, 2 tries 3 s apart, on PORT only.
  The 15-minute report dropped exactly that probe on 12-02 (f1-srvflag: a busy server misses it) and uses the async
  `/api/health/alive` + an 8 s ping + the bot's own heartbeat. Self-heal never got that fix, so a busy moment = "down".
- Money impact: none (a board line only; the phone push for "bot down" comes from the report, which was right). The cost is trust:
  a false alarm teaches you to ignore the real one.

## What changed (engine/self_heal.py, fix_server -> server_check)
"Down" now needs ALL of these, checked in this order:
1. Neither health route answers: `/api/health/alive` (4 s) then `/api/health/ping` (8 s), on the supervisor's own port
   (its log line "starting; port N") and on PORT.
2. The report run did NOT see the server answer in the last 10 min (`data/pc_report/last.json`; self-heal runs at the end of
   that same run, so on 12-14 it would have read "up, 95 s ago" and stayed quiet).
3. The server's own heartbeat (`logs/pc_hb/heartbeat.json`) is not fresh — unless the report's probe has failed 5+ min
   (a hung server keeps its heartbeat thread beating: then the heartbeat does NOT count, same rule as the report).
4. A 30 s retry window (a probe every 5 s; the probes' own time counts) still gets no answer.
5. Not starting: a supervisor start or update restart (code 75) under 3 min ago gets a 90 s start window; still silent = an
   "info" line ("starting, looked at again next hour; the dead-man watches every 15 min"), no alarm. A crash loop
   (2+ "server exited" in 10 min) is never "starting".
- When the server really is dead, the alarm fires **in the same hourly run as before** (now after up to ~30 s of retries),
  same text, same BOTS_BACK step, one board event a day, still no second phone push. Nothing else changed: no start, stop, arm,
  order or live config touched.

## Part 2 (lead's scope add, ASCENDANCY section 7): tiered recovery ladder — `engine/recovery_ladder.py`
- Tier 1 retry -> tier 2 reconnect -> tier 3 restart a NON-execution worker -> tier 4 safe restart of the trading process ->
  tier 5 phone. Cheapest first; stops at the first VERIFIED success.
- **Success only after a verify()** (fresh heartbeat / bar / answer, positions reconciled). "It ran" or "it started" never counts;
  a step with no verify is never trusted; verify is polled for the step's window (a start that needs 10 s is fine).
- Budgets per subsystem per hour: tier 1 = 6, tier 2 = 4, tier 3 = 3, tier 4 = 2. Out of budget = skipped, the ladder climbs.
- Cooldown after a failure: 60 s, 120 s, 240 s ... max 1 h, per (subsystem, tier); a verified success clears it.
- **Tier 4 is OFF by default** (`LE_RECOVERY_T4=1` or `data/recovery.json {"tier4": true}` turns it on) and even then only when
  every account is flat by the files (fails closed). Never a blind restart, never arms, never an order, never a live phrase.
- Phone: one line per subsystem per hour.
- Every walk = ONE line in `logs/argus/incidents.jsonl` in the shared schema (ARGUS's own writer + trim; same path).
- Wired now: (1) self-heal's server check: a re-probe that answered = tier-1 verified_ok; "down" = tier 4 (skipped while the
  flag is off) then tier 5 = the same board line as before (no extra phone push: the report already pushes "bot down").
  (2) the existing dead-man restart (`engine/deadman.py`, unchanged behaviour): now writes verified_ok only once the server
  answers again after its restart, and escalated on open trade / restart limit / port taken / failed restart.
- ARGUS v2 integration (lead relay 04:00): merged night-1215-pcsilence @70ab6730 (clean merge). The ladder now writes through
  `engine.argus.incidents.write_incident` ("open" at the start -> ARGUS v2 RECOVERY_IN_PROGRESS, then the same id closed;
  a crashed walk closes as failed), maps tiers to the schema (ladder 1-2 -> 1, 3 -> 2, 4 -> 3, 5 -> 4) and subsystems
  (server -> python_proc, report -> reporting ...), and tier 4 additionally needs `engine.argus.gate.may("auto_recover")`.
- Not done (honest): tiers 2-3 have no live callers yet (the report post retry, feed reconnect, worker restarts would be the
  next wiring); the framework + tests are ready for them. The dead-man restart itself is still ON as before (owner-approved
  12-08); only the NEW tier-4 path is flagged off.

## Tests
- New `tests/test_recovery_ladder.py` (in `run_area.py pc`): 39/39 (after the ARGUS v2 merge; ARGUS's own test_argus2 109/0, test_pcsilence 56/0, test_argus 134/0 on the merged branch) — every tier, verify-before-success, budget, cooldown, cap,
  escalation once an hour, tier 4 off / not flat / on+flat, the flag file and env, the self-heal + dead-man incident wiring.
- `tests.test_deadman`: the same 2 checks (j15, k1: psutil in this cloud box) fail before AND after my change; none new.
- New `tests/test_selfheal_server.py` (in `run_area.py pc`): 24 checks. 12-14 replay = NO alarm; busy then answers = nothing;
  fresh heartbeat = no alarm, hung (probe failing 700 s) = alarm; update restart = start window, crash loop = alarm;
  **truly dead = alarm in the same run within 30 s, one board event, no push**; stale report record never vouches;
  the real HTTP probe (alive route, closed port fast, supervisor's port).
- Same new tests on the OLD code: 8/17 pass, the 12-14 replay FAILS (the false alarm is reproduced).
- `tests.test_self_heal_pc`: 96/96 before, 96/96 after.
- `tests/smoke.py`: 10/11 before and after (the one red, `test_atlas_deep` 16/17, fails the same on the untouched base: not this lane).
- `run_area.py pc` (8,409 checks): 249/282 suites pass. All 33 red suites fail the same on the untouched base commit
  a0e7a3bd (Windows-only / cloud-box causes: 0-check crashes, psutil, ports); none of them touches self-heal or the ladder.
  The 3 suites of this lane (self_heal_pc 96/96, selfheal_server 24/24, recovery_ladder 34/34) are green.

## Risks
- A server that dies in the few minutes between the report's probe and self-heal's check is vouched for by the report
  record (< 10 min) for that one run: its board line then comes at the next hourly run. The report's own "bot down" push and
  the dead-man restart (every 15 min) are unchanged, so nothing real is missed.
- A hung server probe can now take up to ~55 s of the hourly self-heal (before: ~11 s). Only when the server looks down.
- `tools/make_room.py` uses `ping_server(tries=1, timeout=3)`: it now also tries `/alive` first (4 s): a running bot is found more
  reliably, at most 4 s longer.
