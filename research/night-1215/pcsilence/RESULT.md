# PC silence + ARGUS v2: night-1215-pcsilence (2026-12-15)

**In one line:** the PC can still lose its network, but it now notices within ~20 min, tries the fixes a normal (non-admin) user
can run, says when it is back and what fixed it, and every post now carries the numbers that explain the next silence.

## What happened on 12-14 (from the archived posts)

| Time (ET) | What the PC's own log shows |
|---|---|
| 19:15 | last post: bot ON, 5/5 armed, flat, charger plugged in |
| 19:15-22:01 | **no sleep event, no crash**: the PC was awake. No posts from the 15-min task OR the server |
| 22:01-22:03 | the owner's clean restart (Start menu), boot 22:02:54, posts back 22:03:55 |

Both posting paths (the 15-min Windows task and the server's keeper) went quiet together, and a restart fixed it. That fits the
**network dropping out under a running PC** (the audit's all-day "nic" warning: Windows may power off the adapter). No entry
window was open that evening (LIT opens 02:00), so **$0 was lost this time**. The same silence at 02:00-11:00 would cost trades.

## Why nothing noticed (the code gaps found)

1. **"Late" meant "didn't run", not "didn't post".** The report writes `last.json "t"` on every run, even when every post fails.
   The keeper saw a fresh run every 15 min and did nothing. Nothing at all looked at whether posts actually went out.
2. **Nothing tried to fix the network.** The hang guard and dead-man only restart the bot server, which was fine.
3. **The keeper could freeze for good.** It ran the report with `capture_output` + a timeout. If the report opened a program that
   outlives it (self-heal can open NinjaTrader from that run), Python keeps reading the pipe. On Windows that can mean forever.
   Tested here: the old code waits the full timeout (20 s) on a leftover grandchild; the new code returns at once.
4. **A keeper thread that died or hung was never restarted**, and nothing outside could see it.
5. **The posts could not explain a silence.** They had no poll ms, LIT ms, last bot error or last post error.

## What changed (branch night-1215-pcsilence)

| What | File | Effect |
|---|---|---|
| Post health | `tools/pc_report.py` | every run and every 60-s tick records `post_fails`, `post_err` (masked), `post_ok_t` |
| **Net watch** (new) | `engine/net_watch.py` | no good post for 20 min (or 2 failed posts in a row) -> probes 3 IPs + ntfy.sh -> one fix |
| Net watch callers | `pc_report.main` (15-min task, works with the server dead) + report keeper (every 5 min) | they share one state file, so at most one check every 4 min |
| Keeper never hangs | `engine/report_keeper.py` | child output goes to a temp file (no pipe); on a timeout only the child is killed (never NinjaTrader or a server it started) |
| Keeper never dies | same | a tick that raises can't end the loop; heartbeat file `data/pc_report/keeper.json`; a guard starts a fresh loop after 15 min stuck |
| Safe restart | same | stuck again after a restart of the loop -> the same checks as the phone's "restart" (supervised, every account flat, never 01:50-16:00 ET on a weekday while the bot runs, at most once per 6 h) -> exit 75 -> run_bot.ps1 starts it again; arming stays the owner's own auto-resume opt-in |
| Diagnosis in every post | core block `dg` (~150-250 bytes, cut right after `pw` when space is short) | `pm` poll ms, `lm` LIT ms, `pa` poll age, `ce` errors in a row, `e` last bot error, `pf`/`pe` failed posts + last post error, `ka`/`kr` keeper age / revives, `nw` the outage now or the last one in the past 24 h (from, back, cause, how many fixes, last fix) |

What the net watch does, by cause (all without admin rights):

| Probe says | Fix |
|---|---|
| internet + ntfy fine, report not running | runs the report now |
| internet + ntfy fine, posts refused (e.g. rate limit) | nothing; the reason rides the next post |
| internet fine, ntfy.sh down | nothing can be done on the PC; recorded |
| names fail, IPs work | `ipconfig /flushdns` |
| offline, Wi-Fi "disconnected" | `netsh wlan connect` to the profile it last used (stored only on the PC, never posted) |
| offline, Wi-Fi "connected" (1st check) | flushdns + `ipconfig /renew` |
| offline, Wi-Fi "connected" (2nd check) | Wi-Fi off/on **only when every account is flat**; with a trade open, renew only (the stop and target are at the broker) |

Limits: one network fix per 9 min, at most 8 Wi-Fi steps a day. When posts come back: **one** phone line and one Board event,
e.g. "PC posts were silent 19:15-19:52 ET (37 min, offline): Wi-Fi off/on after 2 tries". It never places an order, never
arms, never starts or stops the bot, never asks for admin, never disables the adapter. Off switch: `LE_NET_WATCH=0`.

## Tests

| Suite | Before | After |
|---|---|---|
| `tests.test_pcsilence` (new, in run_area pc) | - | **55/55** |
| `tests.test_report_keeper` | 19/19 | 19/19 |
| `tests/smoke.py` | 10/11 (atlas_deep d: already red on pc, see STATE) | 10/11 (same) |
| `run_area.py pc` (win_scripts skipped as always) | see below | see below |

| `tests.test_argus2` (new, ARGUS v2) | - | **114/114** |
| `tests.test_argus` (v1, moved into the package) | 134/134 | 134/134 |
| guards 82/82, account_b_local 28/28, account_b_funded 71/71, atlas_exec, autorun 100/100, faststart 12/12, rapid_arm 19/19 | green | green |
| `tests.test_lit_live --quick` (live loop = backtest) / `engine.ninjatrader --selftest` | OK / OK | OK / OK |
| `run_area.py pc` (282 suites, win_scripts skipped) | 35 red | the same 35 red, the same counts, 0 new |

The 35 pc reds are all from this container (no `fastapi` here, so 18 suites can't even start) or were already red before tonight.
Each was re-run on the base commit and gave the same counts. Two suites that my first draft broke (argus check "h" and
the self-heal "no bare os.replace" rule) were fixed and are green.

## Risks / for the red team

- **Wi-Fi off/on** is the only new action that touches anything outside the bot. It needs: offline on 2 checks in a row (IPs, DNS
  and ntfy all failing), every account flat (`deadman.flat_reason`: bot files + NinjaTrader's own position files), Windows, and the
  8-a-day cap. If the probe is wrong (e.g. a firewall blocks all 3 IPs AND ntfy), the worst case is a 4-second Wi-Fi blip while flat.
- `netsh wlan` output is parsed by its English labels. On another Windows language the Wi-Fi steps are skipped (flushdns/renew still run).
- `ipconfig /renew` may need admin on some PCs. It's tried, the exit code is logged, and nothing else depends on it.
- **Keeper safe restart:** only fires after the keeper's loop has been stuck twice. It's the same gate the phone's restart already uses.
- No change to `engine/live.py`, the strategy, sizing, `live_model*.json`, `server.py` or anything in `tools/web_public/`.
- Not proven: that the network really was the cause on 12-14. The PC's log rules out sleep and a crash. The next silence will say
  for sure: `dg.nw` + `logs/net_watch.log` record each probe (IPs / DNS / ntfy) and each fix tried.

## Owner (hands only, optional, 1 minute, needs admin)

Device Manager > Network adapters > the Wi-Fi adapter > Power Management > untick "Allow the computer to turn off this
device to save power" > OK. This removes the likeliest cause. The code above covers the rest.


---

# Part 2: ARGUS v2, the reliability subsystem (lead's scope expansion, ASCENDANCY s.4-5)

**In one line:** a separate watchdog now checks 19 parts of the PC (19 subsystems) one by one and keeps one of 10 named states.
It refuses risky automatic steps while positions or stops are uncertain, and writes one shared incident record that every
reliability lane uses. Everything that could block or restart trading ships **OFF**.

## What was built (`engine/argus/`, a package; v1 kept as is inside it)

| Piece | File | What it does |
|---|---|---|
| v1 moved | `engine/argus/__init__.py` (was `engine/argus.py`) | unchanged behaviour (134/134); its state-change log is now `logs/argus/transitions.jsonl` so `incidents.jsonl` holds only the shared schema |
| 19 checks | `beats.py` | one check per subsystem: python process, main loop, NinjaTrader process, broker connection, market-data writer, last tick, last completed bar, data-file times, signal latency (LIT ms), order-ack latency, **position sync** (bot legs vs NinjaTrader's own position files), **protection** (every open leg's stop + target live in NinjaTrader's order files), CPU, memory, disk, network, clock, version, reporting |
| 10 states | `machine.py` | HEALTHY, DEGRADED, ENTRY_BLOCKED, RECOVERY_IN_PROGRESS, DATA_STALE, RECONCILING, CONNECTION_LOST, PROTECTION_UNVERIFIED, POSITION_UNKNOWN, HUMAN_INTERVENTION_REQUIRED. Pure code; every allowed transition listed |
| Incidents | `incidents.py` | the shared append-only schema, used by self-heal too: `write_incident`, `update`, `latest`, `open_incidents`, `summary` |
| Watchdog | `watchdog.py` + `scripts/argus_task.ps1` | runs as its own process, separate from the trading bot; one check a minute at below-normal priority; one incident per episode; one phone line per escalation |
| Gates | `gates.py` | `entry_gate()` for new entries (OFF by default); `may("restart_nt" / "retry_order" / "auto_recover" / "rearm")`, which says no whenever it can't be sure |

## The rules it enforces (from the lead's list)

| Rule | How |
|---|---|
| Stale data -> block new entries | DATA_STALE blocks entries (with the gate on) |
| Unknown position -> block entries, no blind recovery | POSITION_UNKNOWN: no entries, no auto-recovery, no order retry, no NinjaTrader restart |
| Reconnect -> reconcile before re-arming | leaving CONNECTION_LOST / POSITION_UNKNOWN / PROTECTION_UNVERIFIED / HUMAN goes through RECONCILING: 2 checks in a row where positions match and stops are live. Auto-resume asks `may("rearm")` (gate on) |
| Never restart NinjaTrader with a position or protective order unknown | `may("restart_nt")` only when NinjaTrader's OWN files show flat and there's nothing to protect; ARGUS v1's NinjaTrader-open now also asks it |
| No automatic retry may create a duplicate position | an entry NinjaTrader hasn't acknowledged in 30 s = POSITION_UNKNOWN; `may("retry_order")` = no |
| Unresolvable -> escalate | time limits to HUMAN (position unknown 5 min, protection 2 min, or at once if NinjaTrader is down with a position; connection lost 20 min, stale 30 min, reconcile 10 min); one phone line |

## Switches (all OFF by default; the lead or owner turns them on)

| Switch | Effect when on |
|---|---|
| `LE_ARGUS_GATE=1` or `data/argus.json {"gate": true}` | no NEW entries (LIT via `guards.entry_problems`, ATLAS `account_b`, extra accounts `multi_account`) while the state blocks entries; auto-resume waits for `may("rearm")`. If the watchdog is down, nothing is blocked. Exits and stops are never touched |
| `LE_ARGUS2_NOTIFY=1` or `{"notify": true}` | phone lines go out. Until then they're written to `logs/argus/notify_shadow.jsonl` (shadow week) |
| `LE_ARGUS_TASK=1` | the report keeper installs the `OlympusArgus` task (one check a minute). Without it, the 15-minute report runs one check as a fallback |
| `LE_ARGUS2=0` | v2 off |

## Tests: `tests/test_argus2.py` 114/114

Simulated: every state reached from HEALTHY (16 cases), no shortcut out of the 4 blocking states, reconcile counting and reset,
every time limit to HUMAN (and HUMAN never drops back while its cause lasts), 4,000 random checks that never take an illegal
transition and visit all 10 states, the policy per state, 18 check cases, the incident schema, and a full episode on a fake PC
with a fake NinjaTrader folder: stop vanishes -> PROTECTION_UNVERIFIED -> 2 min -> HUMAN (escalated) -> stop back -> RECONCILING
-> 2 checks -> HEALTHY (`verified_ok`, verified_by names the reconcile). Also: the gate on / off / stale watchdog, `may()` saying
no, the auto-resume hook, and v1's NinjaTrader-open hook. One regression test: a v2 file named `gate.py` was hiding v1's
`gate()` function (it would have silently broken v1's recovery check). Renamed to `gates.py`; the test keeps it fixed.

## Risks / for the red team

- **False "position unknown"**: NinjaTrader may show positions the bot never placed (hand trades, a Sim account another tool
  uses). That's why phone lines start in shadow mode and the gate starts OFF. Read `logs/argus/notify_shadow.jsonl` and
  `python -X utf8 -m engine.argus.incidents` after a week, then switch on.
- Position sync compares totals across accounts (bot legs vs NinjaTrader position files), not account by account. Two
  mismatches that cancel out wouldn't be seen.
- Protection is proven from NinjaTrader's order files. With NinjaTrader closed those files are old, so ARGUS goes to HUMAN at
  once when there's a position (it does not trust them).
- New hooks in trading files (`guards.py`, `account_b.py`, `multi_account.py`, `autoresume.py`) are each a few lines, wrapped
  so an error is ignored, and do nothing with the gate off. `lit_live --quick` and the NinjaTrader self-test stay OK.
- Cost on the Surface: one check a minute (a process list, a few small files, one local ping, 0.5 s CPU sample) at
  below-normal priority, in its own process.
