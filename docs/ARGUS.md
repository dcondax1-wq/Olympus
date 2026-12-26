# ARGUS: the PC health watch (owner guide)

night-argus 2026-12-10. Code: `engine/argus/__init__.py` (v1; was `engine/argus.py` until 2026-12-15), `tools/win_audit.py`, `tools/bat/WINDOWS_AUDIT.bat`. Tests: `tests/test_argus.py`,
`tests/test_win_audit.py` (area `pc`).

**Why.** On Dec 9 NinjaTrader closed at ~20:10 ET and the bots were blind for 2 hours; later (20:43-22:35 ET) the price stood
still at 26796.5 after NinjaTrader said it had reconnected, and only a NinjaTrader restart fixed it. Until now the PC report had one
light per problem. ARGUS keeps **separate signals** and folds them into **one state with a cause**, logs every change, and counts
the day's outage minutes.

**What it never does.** ARGUS only watches and reports. It never starts, stops, arms or routes a bot, never sends an order, never
closes or restarts a running NinjaTrader, never touches protective stops. Its one action (opening a CLOSED NinjaTrader) is **OFF**
until you switch it on, and even then it only acts when every account is proven flat with no working order.

## The states (what the phone shows, what you do)

| State | Means | You |
|---|---|---|
| HEALTHY | bars fresh, NinjaTrader up and connected, bot server answering | nothing |
| DEGRADED | something is late or low (bars a bit late, disk, clock, accounts file stopped) | look when convenient |
| DATA_STALE | no fresh bars (cause says why) | wait: ARGUS escalates if it lasts |
| ORDER_CONNECTION_LOST | NinjaTrader's connection file says DISCONNECTED | after 20 min it asks you |
| RECOVERY_PENDING | NinjaTrader closed 10+ min; ARGUS will open it at the next 15-min check (switch on) | nothing |
| RECOVERING | ARGUS opened NinjaTrader, waiting up to 10 min for bars | nothing |
| RECONCILING | bars are back; waiting for the bot's own heartbeat to confirm | nothing |
| TRADING_BLOCKED | in entry hours the bot server does not answer / the bot is stopped | the dead-man (engine/deadman.py) restarts a frozen server when flat |
| HUMAN_ACTION_REQUIRED | no safe automatic path: the why says exactly what to do | do what it says |

Causes: `data` (no bars, reason unknown), `frozen` (see below), `nt` (NinjaTrader process gone), `order_conn`, `python` (bot server),
`bot`, `storage`, `clock`.

**Market clock (New York time, DST safe).** The 17:00-18:00 ET break, the weekend (Fri 17:00 -> Sun 18:00) and CME holidays never
count as stale; after a reopen the age counts from 18:00. Bars are judged by the hour: weekdays 08:00-16:15 ET late > 90 s /
stale > 180 s; 03:00-08:00 ET late > 150 s / stale > 300 s; other open hours late > 300 s / stale > 600 s.

**FROZEN FEED (the Dec 9 20:43 case).** NinjaTrader runs, its connection file says CONNECTED, and its own 1-minute bar file has no
new bar for more than 5 minutes (any open hour): cause `frozen`, DATA_STALE at once, HUMAN_ACTION_REQUIRED after 10 minutes. ARGUS
does not close NinjaTrader itself. Its 15-minute check names the safe move in the why and the incident log:
"SAFE to restart NinjaTrader by hand now (File > Exit, open it again): every account flat, no working order", or "do NOT restart
NinjaTrader yet: <why>" (an open position, a working order, files it cannot read).

## The status post and the incident log

The PC status post (`le-live`, core) carries `reporter.ag` (~150 bytes; the lead's phone card reads it):

| key | value |
|---|---|
| `s` / `c` / `f` | state, cause, since (unix s) |
| `ss` | session kind: liquid, london, quiet, break, weekend, holiday |
| `g` | `[nt, b1, b5, ac, cn, hb, dk, ck]`: NinjaTrader process 1/0, seconds since the last 1m / 5m bar closed, age of the last account update (accounts.csv), connection 1/0, bot heartbeat age, free GB, clock drift s (null = unknown) |
| `d` | `[seconds without fresh bars today, incidents today, {cause: n}]` (the trading day starts 18:00 ET) |
| `r` | auto-recovery switch 1/0 |
| `w` | the Windows audit's short line: the checks that need a look (`sleep,nic`) or `ok` |

The running version is not repeated here: `ck.up` (engine/pc_checklist) already posts it with its pending-update flag; ARGUS writes
it into each incident line. Files (gitignored): `logs/argus/state.json`, `logs/argus/transitions.jsonl` (was incidents.jsonl until 2026-12-15; every state change + every
recovery decision, capped). On the PC: `python -X utf8 -m engine.argus` (the state now), `--incidents 20` (the last ones).

## Auto-recovery (OFF by default)

- On: `python -X utf8 -m engine.argus --recover on` (writes `data/argus.json`). Off / rollback: `--recover off`, or delete
  `data/argus.json`. `LE_ARGUS_RECOVER=0` forces it off; `LE_ARGUS=0` turns ARGUS off entirely.
- With it off, the same check runs as a shadow: "would open NinjaTrader" goes to the incident log once per outage.
- It only **opens** NinjaTrader.exe (never restarts, never kills), only from the 15-minute report task (never the bot server's
  keeper), only when ALL hold: the market is open; NinjaTrader's process has been gone with bars stale for 10+ min; the bot is meant
  to run (autostart on, no STOP, not stopped on purpose); Windows + NinjaTrader.exe present; the restart budget holds (2 opens an
  hour, 4 a day, self-heal's opens included, then HUMAN_ACTION_REQUIRED); and every account is proven flat: the bot's own files,
  NinjaTrader's position files, no working order file (every file read), and NinjaTrader's last account snapshot (written within
  5 min of the last minute ARGUS saw it running, at most 6 h ago, every unrealized P&L exactly 0, Sim accounts included). Anything
  unknown = no action, and the why says which.
- Red team 2026-12-10: "NinjaTrader is gone" needs a clean tasklist answer (a failed tasklist = unknown = no action); ARGUS opens
  it at normal priority (not the report task's below-normal) and that report run then ends without the Windows audit.
- After opening: RECOVERING up to 10 min, then RECONCILING until the bot confirms fresh bars. If NinjaTrader runs but sends no bars
  (a log-in window), HUMAN_ACTION_REQUIRED says so.

## NinjaTrader: the one-time settings (so a reopen comes back by itself)

1. **Connect on startup.** NinjaTrader > Connections > Configure > your MFFU connection (and the data connection if separate) >
   tick **Connect on startup**, save the password there > OK. (MONDAY_SETUP prints whether it is on.) His NinjaTrader has no such menu (owner 12-15, 12-21): click the
   connection by hand after a restart (or `tools/bat/PC_SETUP.bat`, item `ntauto`, sets it in NinjaTrader's config file while it is closed).
2. **NinjaTrader's own log-in.** If NinjaTrader asks for its own account log-in when it starts, tick "Remember me" / save the
   password. ARGUS never types a password or touches a log-in window; with a prompt up it will report "NinjaTrader runs but sends
   no bars".
3. **A light production workspace.** Close every other workspace (Control Center > Workspaces). New > Chart: **MNQ** (front month),
   **5 Minute**; right-click the chart > Indicators > add **LE_BarFeed** > OK. Control Center > Workspaces > **Save As**
   `LE_Production`. Keep only this workspace open: NinjaTrader reopens the workspaces that were open when it closed, with the chart
   and LE_BarFeed in it.
4. **Check it once (only when every account is flat and no order is working):** File > Exit, then open NinjaTrader. Within 2-3
   minutes the connection turns green by itself and the MNQ 5-minute chart with LE_BarFeed is back. Then on the PC:
   `python -X utf8 -m engine.argus` shows HEALTHY (or RECONCILING for a minute) with fresh bars.

## Windows audit (read only)

Double-click `tools\bat\WINDOWS_AUDIT.bat` (TRADE HOME > M > 46), or `python -X utf8 tools/win_audit.py`. It also runs once a day
from the 15-minute report, never 01:50-16:00 ET on a weekday (`LE_WIN_AUDIT=0` = off). It changes nothing; it prints one line per
check and the fix for each that needs a look, and saves `logs/argus/win_audit.json` for the status line `w`.

| check | needs a look when | fix |
|---|---|---|
| sleep | the PC sleeps / hibernates on AC power | Settings > System > Power: Never when plugged in (or `tools/pc_always_on.py --apply` as Administrator) |
| update | Windows' active hours do not cover the bots' 01:50-16:00 ET, or a restart is waiting | Windows Update > Advanced options > Active hours: 1 AM to 7 PM (Eastern); restart yourself on Saturday |
| nic | "Allow the computer to turn off this device" is on, or Wi-Fi only | Device Manager > Network adapters > Power Management: untick it; a cable if you can |
| disk | under 10 GB free (bad under 2 GB) | `tools\bat\MAKE_ROOM.bat` |
| time | drift over 2 s, no internet time source, no sync for 7 days | `FIX_CLOCK.bat` (as Administrator) |
| onedrive | the bot folder, its data or Documents\NinjaTrader 8 is inside OneDrive | `tools\bat\NT_OFF_ONEDRIVE.bat`, `tools\bat\MOVE_BOT.bat` |

Anything Windows refuses to show without Administrator is reported "unknown", never "ok".

## The status post's extras (lead 2026-12-10)

`pr` (payout readiness: the phone's payout card) now rides right after `k7` in the ext posts, trimmed to what the cards read;
before it was cut from 15 of 15 ext posts on Dec 9. Blocks the 2 ext parts cut whole (upd, sh, hd, ...) ride a **rotating 3rd ext
part** on every 3rd ext post. ntfy day (weekday, worst case): 110 core + 60 ext (8 rotating) + 24 chart + 24 events + 8 answers =
226 <= 230, + 12 kept for trade alerts = 238 <= 250 (tests/test_fastpost.py d).


## ARGUS v2 (night-1215): the independent watchdog, one beat per subsystem, 10 states, shared incidents

Code: `engine/argus/` (`beats.py`, `machine.py`, `incidents.py`, `watchdog.py`, `gates.py`), `scripts/argus_task.ps1`.
Tests: `tests/test_argus2.py` (area `pc`). v1 above keeps running unchanged inside the 15-minute report.

**Runs outside the bot.** The Windows task `OlympusArgus` (`scripts/argus_task.ps1`; the report keeper installs it only with
`LE_ARGUS_TASK=1`) runs `python -m engine.argus.watchdog --loop 285` every 5 minutes: one look every 30 s, a fresh process each
time. The 15-minute report task also runs one look as a fallback. It imports nothing of the trading process and only writes
`logs/argus/` (`v2_state.json`, `watchdog.json`, `incidents.jsonl`, `notify_shadow.jsonl`).

**One beat per subsystem** (`ok` / `BAD` / `?` unknown): python_proc, main_loop, nt_proc, broker_conn, data_conn, last_tick,
last_bar, data_files, signal_latency, order_ack, position_sync, protection, cpu, memory, disk, network, clock, version, reporting.
`python -X utf8 -m engine.argus.watchdog --status` prints them.

**States** (worst first) and what each allows:

| State | New entries | Auto recovery | NinjaTrader restart | Order retry |
|---|---|---|---|---|
| HUMAN_INTERVENTION_REQUIRED | no | no | no | no |
| POSITION_UNKNOWN (bot vs NinjaTrader disagree, state unreadable with a position, entry not acknowledged) | no | no | no | no |
| PROTECTION_UNVERIFIED (open position, stop / target not proven live) | no | no | no | no |
| CONNECTION_LOST | no | yes | only if NinjaTrader's own files are flat | yes |
| RECONCILING (after any of the four above) | no | no | flat only | no |
| DATA_STALE | no | yes | flat only | yes |
| RECOVERY_IN_PROGRESS (another lane's open recovery incident) | no | yes | flat only | yes |
| ENTRY_BLOCKED (server / loop down in the session, signal too old) | no | yes | flat only | yes |
| DEGRADED (cpu, memory, disk, network, clock, reporting, ticks) | yes | yes | flat only | yes |
| HEALTHY | yes | yes | flat only | yes |

Controlled transitions: worse is always allowed; out of the four blocking states only to RECONCILING (or another blocking state);
out of RECONCILING only after 2 looks in a row where positions agree, every open leg has a live stop and target, no entry is
unacknowledged and the broker link is up; unproven for 10 min -> HUMAN. Time limits to HUMAN: position unknown 5 min, protection
unverified 2 min (at once if NinjaTrader is closed / disconnected with a position), connection lost 20 min, data stale 30 min.

**Incidents** (`engine/argus/incidents.py`, the schema every reliability lane writes): one JSON per line in
`logs/argus/incidents.jsonl`, append-only, the last line per `id` wins: `{id, t_fail, t_detect, subsystem, what, detected_by,
state_before, state_after, tier, actions, result: verified_ok|failed|escalated|open, verified_by, data_lost, opportunity_missed,
positions_affected, human_needed, logs, t_end}`. `verified_ok` without `verified_by` is stored as `failed`.
`python -X utf8 -m engine.argus.incidents --open`.

**Switches (all OFF by default):**
- `LE_ARGUS_GATE=1` or `data/argus.json {"gate": true}`: the entry gate. No NEW entry (LIT `guards.entry_problems`, ATLAS,
  extra accounts) while the state blocks entries. A stale look (watchdog down) never blocks. Exits / stops are never touched.
- `LE_ARGUS2_NOTIFY=1` or `{"notify": true}`: phone lines (HUMAN, an open position with unverified protection, back to healthy).
  Until then they go to `logs/argus/notify_shadow.jsonl` (shadow week first: NinjaTrader may hold positions the bot never placed).
- `LE_ARGUS_TASK=1`: the keeper installs the `OlympusArgus` task. `LE_ARGUS2=0`: v2 off entirely.
- `engine.argus.gates.may("restart_nt" | "retry_order" | "auto_recover" | "rearm")`: always on, fails closed; recovery lanes call it.
