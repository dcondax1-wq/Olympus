# SELF-HEAL: what the PC fixes by itself, and what it tells you about

Owner, 2026-11-20: "Fix, and have something that will auto fix." and "Save room for my PC, we need everything to run perfect."

**You do nothing.** Once an hour the 15-minute PC report task (OlympusPCReport) runs the self-heal (`engine/self_heal.py`).
It fixes the faults below by itself, writes one log line per fix, and tells you only when it could NOT fix something:
ONE Board event and ONE phone alert ("PC self-heal: needs you"), at most once a day per fault.
It never starts, stops, arms or routes the bot, never writes an order, never runs inside the live loop or the bot server.

## Fixed by itself

| Fault | What it does |
|---|---|
| A stale git lock (`.git/index.lock` ...) left by a killed git: every later update fails | Deletes it when it is 10+ minutes old and no git is running |
| A file in the update's way (git: "untracked files would be overwritten") | Cleared by the auto-update itself, right before its merge (redteam 2026-11-20): same bytes as the update's: removed; different: moved to `logs/self_heal/keep-<time>/` (your copy kept); put back when the merge still fails or is rolled back. The hourly run only names it (a file removed an hour or a trading day before the update that brings it back could break the running bot) |
| A bot-made file (cache, VIX / GEX data, check reports) the last update tripped on | Copied to `keep-<time>/`, then put back to the committed version (the bot rewrites it anyway) |
| (both rows above) | First a snapshot commit of the file at `refs/olympus/self-heal` (as the auto-update's connect does). Get one back: `git checkout refs/olympus/self-heal -- <file>` |
| A bot order file NinjaTrader never processed (it was closed) | Withdrawn after 2 minutes (copy in `logs/self_heal/oif/`), so it can never fill late. The adapter's own rule, also when no bot runs |
| `logs/supervisor.pid` naming a process that is gone or another program (after a crash / restart) | Deleted (STOP_BOT would otherwise wait for, then stop, that program) |
| A Python package from requirements.txt missing | Installed, only after 16:00 ET on weekdays (or the weekend) and with no trade open |
| The PC clock 2+ seconds off internet time | `w32tm /resync` (Windows' own clock sync) |
| (every row that changes the bot's folder or clock: the update, the pid file, the clock) | Never while a trade may be open on ANY account (LIT's files + every `data/ninjatrader_state*.json` bracket: ATLAS, the extra accounts, the Rapid lanes); the update rows never 01:50-16:00 ET on a weekday (redteam 2026-11-20) |
| Disk: the weekly clean (and at once when under 10 GB free) | Removes only old files that rebuild or are rotation output (below) |
| Disk: the order-flow tick clean (day-pcdisk 2026-12-01), nightly after the close, flat only | `data/ticks` days older than 3 days keep the NQ rows only (ES is never read; ~half the bytes); `data/depth` over 60 days goes; tick days over 400 days go (newest 70 never); under 5 GB free: the oldest days past 270 + stored raw `le_ticks` csv over 2 days. `python -X utf8 -m engine.tick_retention` = dry run. |

The weekly clean (outside 01:50-16:00 ET on weekdays): dated logs and old `.gz` logs after 30 days (the order audit after 365),
old code zips `OLYMPUS_BACKUP_*.zip` after 14 days (the newest 2 stay), `backups\le-*.zip` after 14 days (the newest 3 stay),
`reports\tmp` after 7 days, the replay cache `research\runs\_cache` after 14 days, Python caches of deleted files or another
Python version, NinjaTrader's own `log` / `trace` text files after 14 days, test leftovers in TEMP after 2 days.
**Never touched:** `data\` (trades, journal, state, bars), `live_model*.json`, `second_model.json`, notes, `.env*`, your copies
(`logs\connect-*`, `logs\self_heal\keep-*`), NinjaTrader's database / workspaces / templates, any file git tracks except the
bot-made ones listed in `engine/generated_files.py`. tools/bat/CLEAN_STORAGE.bat stays the big manual clean (Windows junk too).

## Tells you (it could not fix)

| You get | Do this |
|---|---|
| "update blocked by a local change in X" (a hand edit of a tracked file, or a `data\` file the update also brings) | Send Claude that line: keep or drop it |
| "the bot server does not answer while it should run" (Board only: the 15-minute report already pushes "bot down"; night-1215: only after both health routes on the supervisor's port stay silent over a 30 s retry, the report run did not see it answer in the last 10 min, its own heartbeat is not fresh, and it is not starting / update-restarting (then a 90 s start window, an info line only). The 12-14 16:32 ET false alarm is replayed in tests/test_selfheal_server.py) | Usually nothing: the dead-man restart below brings it back when flat. Its "NOT restarted" / "FAILED" line: double-click tools/bat/BOTS_BACK.bat (a real account is never armed by it) |
| "only X GB free after the clean" | Double-click tools/bat/CLEAN_STORAGE.bat (dry run first) |
| "pip could not install ..." | `python -m pip install -r requirements.txt` |
| "Windows did not sync the clock" | Windows Settings > Time & language > Date & time > Sync now |
| "a stale git lock / order file could not be deleted" | Restart the PC once |

## Dead-man restart (day-deadman, 2026-12-08: the server was down 07:36 ET all day, nothing brought it back)

The supervisor (`scripts/run_bot.ps1`) only restarts a server that EXITS, the hang guard is started BY the server, and Telegram
/restart + the auto-update live INSIDE it. So the 15-minute report task (`tools/pc_report.py`, the one process that stays alive)
now runs `engine/deadman.py` after every report run:

| Seen | Done |
|---|---|
| The server does not answer (`/api/health/alive`, 2 tries) on 2 report runs in a row, at least 4 min apart | the checks below |
| `data/autostart.json` missing, `logs/supervisor.stop` there, STOP_BOT's marker `logs/stop_bot.json` (or the supervisor's own "stop" line) newer than its last start, or the PC restarted since that start | nothing, no line (a STOP stays stopped; `-KeepAutostart`, i.e. UPDATE / START's restart, holds 1 h; after a reboot the logon / unlock task LiquidityEngine decides) |
| A trade may be open on ANY account (`autoupdate.files_flat_reason`, as hang_guard) | nothing; ONE phone line "NOT restarted"; retried every 15 min once flat |
| No live supervisor, but a `server.py` of this folder still runs off the port | nothing (never a second bot); ONE line |
| No live supervisor (`logs/supervisor.pid` gone / dead / another program) | a hung python on the port is killed first, then `scripts/run_bot.ps1` is started hidden (the same start as START BOT / BOTS_BACK). The server's auto-resume then follows your existing opt-in: a paper / Sim bot comes back, a real eval only with `--enable-auto-resume`. Nothing here arms, types a phrase or places an order; run_bot.ps1 refuses a second copy (mutex + port) |
| A live supervisor, no hang guard running | a python holding the port that does not answer: killed (the supervisor restarts it); a server child that never opened the port in 5 min: killed; a supervisor with no server and a log silent 10 min (stuck): restarted; a crash-at-start loop: reported only |
| A running hang guard / anything it cannot read (psutil) | left alone |
| Run by the server's own report keeper (`--by keeper`, a child in the server's tree) or a dry run | never runs |

**BOTS_BACK / GO_LIVE_EVAL / START (same day):** the owner ran BOTS_BACK + GO_LIVE_EVAL and the bot still did not come back:
a frozen python server still LISTENED on port 8766 and/or an old supervisor held run_bot.ps1's mutex, so the new run_bot.ps1
exited silently while BOTS_BACK said "starting". Now `tools/bots_back.py --clear-frozen` (BOTS_BACK step 3) and
`engine/go.start_server` (START BOT, GO_LIVE_EVAL part 2) call `engine/deadman.clear_frozen` first: when neither health route
answers and every account is flat, the run_bot.ps1 PowerShells, the python on the port and any server.py of this folder are
stopped (never one younger than 3 min, never another program, `data/autostart.json` kept = STOP_BOT -KeepAutostart), then the
start goes on. A trade that may be open / another program on the port / a process it cannot read = a `[FIX]` line and no start;
a server that still does not answer after the 2-minute wait = a `[FIX]` line (never a false OK). The dead-man finds a supervisor
by its command line too (no pid file), so it never starts beside one that still holds the mutex.

Limits: at most 3 actions in 2 h (hang_guard's kills count) and 5 a day, then ONE line "down again: NOT restarted". One phone
line per action (alert_bus, else ntfy). Off: `LE_DEADMAN=0`. State `data/deadman.json`, log `logs/deadman.log` (gitignored).
`python -X utf8 -m engine.deadman` shows the state; `--why` the line below.

**The why line:** while the server is down the core status post carries `reporter.why` (<= 200 chars): the supervisor's exit
codes (`exit 0xC000013A after 12s (x3)`), the last error line of `logs/server-*.log`, the hang stack's top frame, how long the log
has been quiet, the supervisor's state and the dead-man's last action. Masked: a path keeps only its file name, no user / PC name,
no email, digit runs of 5+ become `#`, then `tools/site_privacy`'s masks and the post's own privacy pass.
Tests: `python -X utf8 -m tests.test_deadman` (area `pc`).

## Check it

- PC DOCTOR shows a **HEAL** line (what it fixed this week, what needs you).
- The PC report carries one ext line `sh` (public: no folder, no name): "Self-heal: all fine · fixed 2 this week · 45 GB free ·
  bot folder 3.1 GB (data 1.20, runs 0.25, logs 0.10) · last clean freed 0.40 GB". The pages merge it (pc_feed.js); a card that
  shows `sh.line` is the lead's wiring.
- By hand: `python -X utf8 tools/pc_doctor.py --heal` (dry run, changes nothing), `... --heal --apply` (fix now),
  `python -X utf8 -m engine.self_heal --clean` (the weekly clean's dry run), `--sizes` (what grows), `--status`.
- Off: set `LE_SELF_HEAL=0`. Files (gitignored): `logs/self_heal/` (state.json, tiny.json, heal-YYYYMM.log, keep-*, oif/).
- Tests: `python -X utf8 -m tests.test_self_heal_pc` (temp folders and temp git repos; area `pc`).

## Git weight every PC clone carries (proposal, nothing moved yet; history is never rewritten)

Tracked files are 789 MB, the git pack 667 MB. Not read by any code on the PC:

| What | Size | Proposal |
|---|---:|---|
| `docs/shots/` (238 test screenshots) | 54 MB | move to an archive branch, restore line in docs/ARCHIVE.md (as night-clean did) |
| `research/handoff/2026-11-18`, `2026-11-19` (72 pictures + an mp4) | 27 MB | same; .gitignore the hand-off media |
| `research/lab/chart_examples/` + `research/study/*.png` | 18 MB | same |
| `research/design/` (icon sources and previews) | 9 MB | same |
| duplicates (datacity/city.json x2, fx.js x2, tree.json x2, icons x2) | 7 MB | keep one copy, the build copies it |
| `research/runs/` (2,345 backtest runs) | 246 MB | keep the few the live bot reads (lit_live, lit_2wk_rec, the live variants); the run library to its own branch the dashboard fetches on demand |

History (measured 2026-11-20): the pack holds 266 MB for today's files and **394 MB of old versions only** (old hand-off
pictures 204 MB, old docs/shots 81 MB, old web builds 46 MB, old research/lab 20 MB). History is never rewritten; the PC can
drop its own copy of it with a shallow clone (`git fetch --depth=200 olympus pc`, then `git gc --prune=now`; the auto-update
deepens by itself when it needs more). Never automatic: the lead decides, then one line for the owner.


## Auto-park (day-zerotouch2, 2026-11-24: the PC's update was stuck from 21:30 on one hand-edited file)

A local edit of a tracked file the update rewrites no longer blocks the update: `engine/self_heal.park_local` runs
`git stash push -m "auto-park <date> <files>" -- <only those files>`, writes `logs/self_heal/parked.jsonl` + `parked.json`, puts
`pk` in the feed's sh block, sends ONE phone line ("Parked a local edit to X so the update could install; nothing lost: git
stash list") and the update goes on. It runs inside the server's own daily / hourly update and the phone's Update now
(`engine/autoupdate.run_update` park=True, after its window + flat checks), and in self-heal's hourly run. Never parked (they
still alert "needs you"): second_model.json, live_model*.json, data/, journals and everything `never()` protects. Never weekdays
01:50-16:00 ET, never with a trade open. A manual UPDATE.bat / START pull does not park. Get an edit back: `git stash list`,
`git stash show -p stash@{0}`, `git stash pop`. Tests: tests/test_zerotouch2.py a.

## Auto room (day-autoroom 2026-12-02)

The owner has no time for PC steps. When the bot's drive has under 15 GB free (or under 10 % of the drive), once a day, on weekdays
from 17:05 ET (after the MFFU halt; a run must also end before 01:50 ET) or any time at the weekend, and only with every account flat,
the hourly self-heal starts `tools/make_room.py auto` as a detached, idle-priority child (background CPU and disk priority, 20-minute
budget, one at a time: `logs/self_heal/room.json.lock`). It:

1. cleans what needs no administrator: the self-heal clean, pip and npm caches, TEMP files older than 7 days;
2. moves only what is safe with the bot RUNNING to the other INTERNAL disk (fixed, NTFS, SATA / NVMe ..., never USB or unknown) at
   `<disk>\LE_STORAGE`, a junction at the old path: `research\runs\_cache`, `backups`, `logs` sub-folders untouched 7+ days and not this month's
   (never `logs\self_heal`, `logs\connect-*`, never `research\runs` itself: git tracks it). Copy -> check -> rename -> junction -> delete;
   any error puts it back. A folder already moved is skipped;
3. `git gc` (no `--prune=now`), only with no git running.

Ticks, depth, order flow, all of `logs`, NinjaTrader's history, hibernation and the Windows cleanup are listed as "needs a click"
(TRADE HOME d after 5 PM with the bot stopped and NinjaTrader closed). The next hourly run reads `logs/self_heal/room.json`: the "sh"
line starts "auto room 3.0->10.4 GB free, moved 6.1 GB to D:" (field `rm`), and ONE phone line a day says "PC freed 7.4 GB by itself
(moved 6.1 GB to D:)" when it freed or moved 1 GB+. When under 2 GB stays free and it could not fix, it sends ONE disk alert naming the click.
Tests: tests/test_make_room.py part g.

### A moved code folder put back (tracked_link)

MAKE ROOM before f3c16671 (2026-12-02 16:56 ET) could move `research\runs`, where git tracks ~2,300 files; a junction there can stop
the auto-update. Every hourly run looks for a link / junction in the bot folder (3 levels, never through a link) that holds git-tracked
files and, weekdays after 17:05 ET (ending before 01:50) or at the weekend, with no trade open, starts the same idle child
(`make_room.py auto --mode repair`, 20-minute budget, at most once an hour) to put the real folder back: copy back (stops at the
deadline) -> check count + size -> link off -> rename into place -> check; any error = the link exactly as it was. The copy on the other disk is deleted only under `LE_STORAGE`.
The "sh" line starts "put research/runs back" (field `tl`) for a week; if it cannot (too little room, the other disk missing) it is a
"needs you" item ("a code folder is a link to another disk"), one alert a day.

### Red team 2026-12-02 (day-autoroom3)

- Never a put-back or move inside the trading day: the hourly run only reports; the idle child starts only when it can also END
  before 01:50 ET (a 01:45 start is refused), and its copies stop at the 20-minute deadline (rolled back).
- A run killed between its steps (reboot, Task Scheduler, Ctrl+C) is put right at the start of the next run (`recover`):
  `<src>.le_old` without `<src>` -> renamed back; `<src>.le_old` next to a working link -> the duplicate deleted; `<link>.le_back`
  with the link still there -> deleted (runs again); without the link -> renamed into place (it was checked); a half copy in
  `LE_STORAGE` of a folder still in place -> deleted. Never deleted: a folder a junction points at, or one holding it, or the only copy.
  A Ctrl+C / SystemExit inside a move or put-back rolls back first, then goes on up.
- A junction whose disk is gone (off, unplugged, BitLocker-locked after a reboot) is a NEEDS YOU item ("dangling": turn the disk
  on / unlock it, then restart the PC), one alert a day.
- Nothing the bot writes during the session moves by itself: `logs` sub-folders only when untouched 7+ days AND not this month's.

### Re-check 2026-12-02 (day-autoroom4): never the only copy

`recover()` deletes ONLY a provable duplicate: every file of the leftover must exist in the folder in use at the same relative path
with the same size (an old copy: the same or bigger; a half put-back: the same or bigger in the target), compared file by file,
never by totals. A folder reached through a junction (LE_STORAGE\bot\logs\2026-10 after a click-move of the whole logs) is the
same folder, never a half copy, and nothing inside or holding a junction target is ever deleted. In doubt both stay and the line
says "kept: check" -> ONE NEEDS YOU item ("a moved folder's leftover was kept (nothing deleted)"). Tests: tests/test_make_room.py part j.

### Re-check 2 2026-12-02 (day-autoroom5): identical, not bigger

An old copy (`.le_old`) is deleted only when every file in it is IDENTICAL in the folder in use: same relative path, same size AND
the same modified time (copy2 keeps the time, so a line appended or a same-size rewrite on either side after the copy differs). In
doubt: KEPT (needs you). MAKE ROOM's own 'late' step compares each old file with a snapshot taken before the copy: a file changed only
on the old side is copied over (a same-size rewrite too); a file changed on BOTH sides is never overwritten and the old folder stays
(KEPT). Tests: tests/test_make_room.py part k.

## Tiered recovery ladder (night-1215-selfheal, `engine/recovery_ladder.py`)

One fault = one walk up the ladder, cheapest first; success ONLY after a verify (fresh heartbeat / bar / answer, positions
reconciled), never because something "ran" or "started".

| Tier | What | Gate |
|---|---|---|
| 1 retry | a lightweight operation again (a probe, a post) | max 6 an hour per subsystem |
| 2 reconnect | a reporting / data component | max 4 an hour |
| 3 restart worker | an isolated NON-execution worker | max 3 an hour |
| 4 safe restart (trading) | the trading process, after reconciling broker state | **OFF** unless `LE_RECOVERY_T4=1` or `data/recovery.json {"tier4": true}`; and every account flat by the files (or the caller's proof); max 2 an hour |
| 5 escalate | the phone | one line per subsystem per hour |

Tier 4 also asks ARGUS v2 (`engine.argus.gate.may("auto_recover")`, fails closed). After a failed attempt the (subsystem, tier)
cools down 60 s, 120 s, 240 s ... (max 1 h); a verified success clears it. Every walk is ONE incident written through ARGUS v2's
writer (`engine/argus/incidents.py`): "open" when the walk starts (ARGUS v2 shows RECOVERY_IN_PROGRESS), then the same id with
the final result (a crashed walk still closes it as failed). Schema tiers: ladder 1-2 -> 1, 3 -> 2, 4 -> 3, 5 -> 4 (human); each
action's "do" keeps the ladder tier ("T3 ..."). Fields (`logs/argus/incidents.jsonl`, the shared schema: id, t_fail, t_detect, subsystem, what,
detected_by, state_before, state_after, tier, actions, result verified_ok|failed|escalated, verified_by, data_lost,
opportunity_missed, positions_affected, human_needed, logs). Wired today: self-heal's server check (tier 1 re-probe, tier 4 =
the dead-man's guarded restart behind the flag, tier 5 = the board line; the report keeps the one "bot down" push) and the
dead-man restart (verified_ok once the server answers again, escalated on open / limit / port / failed). Last walks:
`python -X utf8 -m engine.recovery_ladder`. Tests: `tests/test_recovery_ladder.py`, `tests/test_selfheal_server.py`.
