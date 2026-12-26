# SIMPLE PLAN: fewer files, fewer steps, Claude does more (2026-12-24)

Owner 12-23: "Everything needs to be more simple, I feel like I'm doing too much - files, things should be easier. You should be
able to do and find more work."

**Status 2026-12-26 (checked in the code):** change 4 (one to-do list) and the icon of change 5 (`tools\bat\OLYMPUS.bat`) are built, and of change 1 the export now tries the saved token after the sign-in (`tools/export_all.py`). The rest of the
list is still the plan unless a row says BUILT.

**Where we were on Dec 24:** 70 .bat files (13 at the top of the bot folder, 57 in `tools\bat`; 59 there now), a 55-line "More tools" menu, to-dos in 3 places
(STATE.md "Waiting on the owner", `business/accounts.json` "decisions", `business/decisions.json`), and 2 phone pages (`/pc/`,
`/pc/control.html`) on top of the Board.
**Where we go:** ONE icon on the PC with 5 buttons, ONE list on the phone, and the PC doing its own care. Most of the care already
runs by itself (self-heal, auto-update, weekly clean, disk room, clock, pip). Two things still force the owner to the PC: when
**the bot server is off, Claude is blind** (remote commands only run inside `server.py`), and the **data export needs a GitHub sign-in**.
Fix those two and most of his to-dos go away.

Labels: **KEEP** = his hands really needed. **MERGE** = goes into the one launcher. **AUTOMATE** = the PC or Claude does it (says how).
**RETIRE** = obsolete or a duplicate (moved to `tools\bat\old\`, not on any screen).

---

## 1. Inventory: every owner touchpoint

### 1a. The 13 files at the top of the bot folder
| File | What it does / when he'd need it | Verdict |
|---|---|---|
| `TRADE_HOME.bat` | the menu (1-15 + M = 55 more) | **MERGE**: becomes the one OLYMPUS icon (below) |
| `START_BOT.bat` | update, open NinjaTrader, start, he types the phrase to arm | **KEEP** as button 1 (the phrase is his by rule) |
| `STOP_BOT.bat` | stops bot + server | **MERGE** into button 2 PAUSE (server stays up, so Claude can still reach the PC); a full stop goes under More |
| `START_DASHBOARD.bat` | the logon autostart target + old LE START icon | **AUTOMATE** (already: Startup shortcut at sign-in); no button |
| `UPDATE.bat` | manual update | **AUTOMATE** (hourly auto-update + Claude's remote `update`); file stays for recovery |
| `HEALTH_CHECK.bat` | green / yellow / red screen | **MERGE** into button 3 CHECK & FIX |
| `MONDAY_SETUP.bat` | weekly: update, clock, START + phrase, alert test | **MERGE** into button 1 (START already does all of it); then **RETIRE** |
| `KEEPALIVE_ON.bat` | 7-day keep-alive on | **RETIRE** (part of the START phrase since 11-23, docs/HANDS_FREE.md) |
| `ADD_ACCOUNT.bat` | new MFFU account, disarmed | **AUTOMATE** (phone PC Control > Add account already does it); file under More |
| `ALERTS_SETUP.bat` | Telegram / Discord, once | **KEEP** once (under More) |
| `FIX_CLOCK.bat` | right-click > Run as administrator, once | **KEEP** once; after that START + self-heal sync the clock |
| `SETUP_EVERYTHING.bat` | recovery from a code zip | **KEEP** (recovery only, under More) |
| `UPDATE_FROM_ZIP.bat` | update when GitHub is down | **KEEP** (recovery only, under More) |

### 1b. The 57 files in `tools\bat`
| Group | Files | What / when | Verdict |
|---|---|---|---|
| Bring the bot back | `BOTS_BACK` | opens NinjaTrader, starts server, paper / auto-resume, keep-alive | **MERGE** into button 1 + **AUTOMATE** (change 2: Claude sends `bots_back`) |
| | `UNDO_BOTS_BACK` | undo of the above | **RETIRE** |
| | `GO_LIVE_EVAL`, `QUICK_ARM` | duplicates of START_BOT / SETUP_EVERYTHING | **RETIRE** (button 1 does it) |
| Switches (phrase) | `LIT_RESUME`, `LATE_ENTRY_ON` | strategy on, he types the phrase | **KEEP** (under More) |
| Switches (no phrase) | `LIT_PAUSE`, `LATE_ENTRY_OFF`, `KEEPALIVE_OFF` | strategy / keep-alive off | **MERGE** under More; **AUTOMATE** where the remote `pause` covers it |
| Disk | `CLEAN_STORAGE`, `MAKE_ROOM` | free disk | **AUTOMATE** (already: self-heal weekly clean + daily `make_room auto` when under 15 GB); the "needs a click" part goes into button 3 |
| PC speed / look | `PC_CARE`, `PC_MAKEOVER`, `PC_SETUP`, `NO_FLASH`, `NT_OFF_ONEDRIVE` | power plan, startup apps, sharp text, Windows settings, hidden tasks, NinjaTrader out of OneDrive | **MERGE** into button 3 (one chain, one Windows Yes) |
| | `CLEAN_PC`, `BOT_LITE` | Surface-era (4 GB) tune / lite mode | **RETIRE** (the Surface is retired; PC_CARE + PC_MAKEOVER replace them) |
| Undo | `UNDO_PC_TUNE`, `UNDO_PC_MAKEOVER`, `UNDO_PC_SETUP`, `FIX_CLOCK_OFF` | put PC changes back | **MERGE** into ONE "Undo PC changes" under More |
| | `UNDO_UPDATE`, `UNDO_LIVE_LINK`, `UNDO_PUBLISH_NQ` | undo zip update / phone link / publish | `UNDO_UPDATE` **KEEP** (recovery, More); the other two **RETIRE** |
| Look / ask | `STATUS`, `PC_DOCTOR`, `WINDOWS_AUDIT` | read-only health cards | **MERGE** into button 3 (and the result goes to the phone post, so no photo) |
| Data | `EXPORT_ALL` | all market data to the private repo; needs a GitHub sign-in | **AUTOMATE** (change 1: saved token; change 2: remote `export`); button 4 until then |
| GitHub | `GITHUB_TOKEN` | save the private-repo token, once | **KEEP** once (the ONE GitHub step) |
| | `GITHUB_SIGNIN` | old sign-in window | **RETIRE** (the token replaces it) |
| Moving PCs | `FRESH_START`, `MOVE_BOT`, `ONE_TIME_SETUP` | Surface -> main PC move (done) | **RETIRE** |
| | `RESTORE_NEW_PC` | disaster recovery | **KEEP** (More) |
| GitHub-ban era | `PUBLISH_NQ`, `CLOUDFLARE_SETUP`, `BACKUP_SETUP` | site / backup without GitHub | **RETIRE** (site publishes from the cloud; Olympus `pc` + the weekly encrypted backup cover it) |
| Phone link | `LIVE_LINK` | Tailscale private link, once | **KEEP** once (needed for Decide taps) |
| NinjaTrader | `NO_CHART_MODE`, `ROLL` | add-on copy / quarterly roll | **AUTOMATE** (self-heal copies add-ons; LE_Feed rolls by date); `ROLL` stays under More as the fallback until the March roll passes by itself |
| Alerts | `ALERTS_ON`, `ALERTS_OFF`, `TEST_ALERT` | alert bus on / off / test | **RETIRE** ON/OFF (menu 5 inside covers them); `TEST_ALERT` **AUTOMATE** (Claude's remote `status` sends a phone notice) |
| Icons | `SETUP_SHORTCUTS` | desktop icons | **MERGE** (it now makes the ONE icon) |
| Business, not trading | `AGENCY_DAY`, `RUN_AGENCY`, `EMAIL_SETUP`, `EMAIL_STOP`, `POSTCARD_SETUP`, `POSTCARD_STOP`, `RUN_MONEY`, `MONEY_INBOX`, `CONNECT_DAY`, `KALSHI_KEY_SETUP`, `KALSHI_LIVE`, `KALSHI_STOP` | agency, money, calendar, Kalshi | move to `tools\bat\business\`, off the trading screen. `KALSHI_LIVE` / `KALSHI_STOP` stay **KEEP** (real money) |

**Count after:** 5 buttons + about 12 under More (Add account, Alerts setup, Keep-alive OFF, LIT resume, Late entry on / off, Full stop,
Undo PC changes, Undo update, Update from zip, Setup everything, Restore new PC, Roll). 12 business files in their own folder.
About 20 files retired.

### 1c. Recurring owner steps (STATE.md, accounts.json, docs)
| Step (source) | Verdict |
|---|---|
| Double-click `BOTS_BACK` before Monday's keep-alive (STATE #1) | **AUTOMATE** (change 2: Claude sends `bots_back` through the control branch; the 15-min PC report task obeys it even with the server off) |
| 1 MNQ in and out by hand when the bot is off on a last day (STATE #1) | **AUTOMATE** (same: bot back = keep-alive runs) |
| `EXPORT_ALL` + GitHub sign-in (STATE #2) | **AUTOMATE** (change 1: saved token; the hourly export hook then finishes by itself) |
| NinjaTrader 1-minute exports NQ 2021-25, MCL / MGC (STATE #3) | **AUTOMATE** (EXPORT_ALL's history add-on already asks NinjaTrader for the NQ / ES 1-minute history; add MCL, MGC, CL, GC, RTY, YM to its list) |
| `engine.ofgitpush --signin` (STATE #3) | **AUTOMATE** (same saved token) |
| TradingView CL1! GC1! ... exports, upload to a branch (STATE #3) | **RETIRE** (NinjaTrader history via the export replaces them; futures data either way) |
| Obsidian on the iPhone (STATE #4) | **RETIRE** unless he wants it (the brain is on the site) |
| Make the Olympus repo private + add it to the cloud environment (STATE #4) | **KEEP** once (2 taps on the phone, links in part 4) |
| Yes / no cards (STATE #5, decisions.json) | **KEEP** (his decisions) but in ONE place (change 4) |
| Ask MFFU support (STATE #5 f) | **KEEP** (his account); Claude drafts the message, he pastes |
| accounts.json "decisions": Telegram setup; brokerage / tax pot / HSA | **KEEP** (life admin), moved into the one list; the accounts.json field goes |
| Arming phrase at START | **KEEP** (hard rule) |
| NinjaTrader: click Connections, Reload NinjaScript (run-everything) | **KEEP** today; **AUTOMATE** later (change 9) |
| NinjaScript F5 once for a new add-on (HANDS_FREE) | **KEEP** (rare; NinjaTrader allows no other way) |
| MFFU payout requests, buying evals | **KEEP** (money, his login) |
| "Back - run everything" message | **AUTOMATE** (change 8: Claude runs it itself Sunday evening and only messages the clicks left) |
| Weekly disk clean | **AUTOMATE** (already: self-heal) |
| Token renewal once a year | **KEEP** (calendar reminder) |

---

## 2. The target: his whole world

### On the PC: ONE desktop icon, "OLYMPUS"
One window with 5 big buttons + More. Works with the bot off (a PowerShell window, no server needed).

| Button | What it runs | Replaces |
|---|---|---|
| **1 TRADING ON** | START_BOT's flow: update, NinjaTrader open, server, his phrase arms the opted-in accounts, keep-alive on. While trading is paused (now, to 01-05) it runs the BOTS_BACK path instead: no phrase, keep-alive only | START_BOT, BOTS_BACK, MONDAY_SETUP, KEEPALIVE_ON, GO_LIVE_EVAL, QUICK_ARM, TEST_ALERT |
| **2 PAUSE** | the same pause the phone sends (no new entries; asks "keep-alive on? Y/N"). Server + NinjaTrader stay up, so Claude can still check and update | STOP_BOT (full stop moves to More) |
| **3 CHECK & FIX PC** | STATUS + HEALTH_CHECK + WINDOWS_AUDIT (read), then the safe fixes in one go after hours: CLEAN_STORAGE + MAKE_ROOM's click part, PC_CARE, clock sync, NO_FLASH, NinjaTrader out of OneDrive, PC_SETUP. One Windows Yes. Skips what ran in the last 30 days. Ends with one line, sent to the phone too | 13 files |
| **4 SEND DATA** | EXPORT_ALL (shows "sent / X% / queued"). After change 1 it is automatic and the button only shows progress | EXPORT_ALL, GITHUB_SIGNIN |
| **5 HELP** | packs PC_DOCTOR's answer + the last log lines into the PC's phone post and the Board, so Claude reads it. No photo | PC_DOCTOR, "send Claude a photo" |
| More | the ~12 rare ones above | the 55-line list |

### On the phone: ONE page, the Board (`https://dcondax1-wq.github.io/board/`, live over the PC link)
- Top: **To do** (max 5, each with its one button / link) and **Decide** cards (Yes / No / Later), from ONE file `decisions.json`.
- Below: the 5 accounts, money, 7-day clocks, PC green / red.
- Commands stay where they are: Telegram `/status /pause /resume /update /restart`, or just tell Claude.
- STATE.md becomes Claude-only. The `/pc/` page shows the same 5 buttons, nothing else.

---

## 3. The 10 changes, ranked (owner work removed per hour of build)

Note: any change outside `tools/web_public/`, `docs/`, `research/`, `tests/` makes the PC restart the bot at its next update, so
those land after 16:00 ET, flat. "Red-team" = a second helper tries to break it before landing.

| # | Change | Files | Risk | Test |
|---|---|---|---|---|
| 1 | **Export with the saved token, no sign-in.** `export_all` tries the PC's saved token (`engine/gh_auth`, `%LOCALAPPDATA%\Olympus\github_token.txt`) before Git Credential Manager; the hourly hook then finishes alone. Owner's part: edit his token once on the phone (part 4). ~1 h | `tools/export_all.py`, `docs/EXPORT_ALL.md`, `docs/GO_PRIVATE.md`, `tests/test_export_all.py` | no bot code; after-hours landing (tools/ restarts the bot) | `python -X utf8 -m tests.test_export_all` (fake token + fake API: token used, never logged, falls back to GCM) |
| 2 | **Claude can wake the PC with the bot off.** The 15-min `OlympusPCReport` task (runs with the server off) reads the control branch for 3 new commands: `bots_back` (start server + NinjaTrader exactly like BOTS_BACK / the auto-resume: only accounts he already opted in, after hours, flat), `export`, `clean` (`make_room auto` now). Needs his yes first (it brings the keep-alive on real accounts back). ~4 h | `tools/pc_report.py`, `engine/remote_ctl.py` (shared id / ts / once-only checks), `engine/deadman.py` (reuse the start), `docs/REMOTE_CONTROL.md`, `tests/test_bots_back.py`, `tests/test_remote_ctl.py` | **touches the bot start path**: after-hours landing + red-team; never arms anything new, never orders | the two tests with a fake control branch; then live on a weekend: server stopped, send `status`, see the phone notice |
| 3 | **PAUSE instead of STOP.** The big off button = remote-style pause (keep-alive Y/N); server + NinjaTrader stay up. Full stop only under More. ~1.5 h | `STOP_BOT.bat` (or a new `PAUSE.bat`), `scripts/trade_home.ps1`, `engine/trade_home.py`, `engine/entry_pause.py` (reuse only) | bot control: after-hours landing + red-team (pause only ever blocks entries) | `tests/test_handsfree.py`, `tests/test_bat_menu.py`, `python tests/run_area.py pc` |
| 4 | **One to-do list. BUILT 2026-12-25** (`todo` in decisions.json; accounts.json "decisions" is now a copy). `decisions.json` gets `kind: todo / decide` + a `button` line; STATE's "Waiting on the owner" and accounts.json "decisions" move in; the Board shows To do + Decide at the top; `board.py read` prints it. ~2 h | `tools/web_public/business/decisions.json`, `business/decide.js`, `tools/web_public/board/index.html`, `tools/board.py`, `tools/web_public/business/accounts.json` (drop "decisions") | site + Claude tools only, no restart | `python -X utf8 -m tests.test_decide`, `tests.test_board` (`python tests/run_area.py board`) |
| 5 | **ONE desktop icon, 5 buttons.** A big-button window (`scripts/olympus_home.ps1`, WinForms) over the same actions TRADE_HOME calls; `make_shortcuts.ps1` puts ONE "OLYMPUS" icon and removes LE START / LE STOP BOT. ~3 h | new `tools\bat\OLYMPUS.bat`, new `scripts/olympus_home.ps1`, `engine/trade_home.py` (button map), `scripts/make_shortcuts.ps1`, `docs/BAT_FILES.md`, `tests/test_bat_menu.py` | no bot logic (calls the existing files); after-hours landing | `tests/test_bat_menu.py` (every button opens a file that exists) + a `-WhatIf` run that prints each button's action. **Built 2026-12-24** as a console menu: `tools\bat\OLYMPUS.bat` -> `scripts/olympus_menu.ps1` (`-DryRun` prints each button's files), icon `scripts/olympus_shortcut.ps1` ("OLYMPUS PC": a plain "OLYMPUS" would clash with the "Olympus" site icon), guard `tests/test_olympus_menu.py` |
| 6 | **Retire ~20 files, move 12 business files.** To `tools\bat\old\` and `tools\bat\business\`; More shrinks to ~12. ~1.5 h | `tools/bat/*`, `engine/trade_home.py` MORE_TOOLS, `docs/BAT_FILES.md`, `tests/test_bat_menu.py`, any doc / message naming them | wide but text-only; after-hours landing | `tests/test_bat_menu.py` (no code or doc names a moved file) |
| 7 | **CHECK & FIX PC chain.** One script runs the existing ones in order with their own `-Yes` / `-DryRun`, one Windows Yes, after hours only, result line into the phone post. ~2 h | new `scripts/fix_my_pc.ps1`, new `tools/bat/FIX_MY_PC.bat`, `tools/pc_report.py` (one result field) | Windows settings only (each part has its undo file); no bot code | `tests/test_pc_care.py`, `test_clean_storage.py`, `test_make_room.py`, `test_pc_makeover.py` + a new check that the chain calls each part with `-DryRun` |
| 8 | **Claude does "run everything" by itself.** A Sunday ~17:30 ET scheduled task: Claude runs `tools/run_everything.py`, sends `update` / `status`, and messages him ONLY the clicks left (often none). ~0.5 h | `.claude/skills/run-everything/SKILL.md`, one scheduled task | none (read + allowed remote commands) | fire it once by hand and read the message |
| 9 | **Every bot message names the one icon, or says "Claude will do it".** Today pc_report / deadman / self-heal name ~15 different bats. ~2 h | `tools/pc_report.py`, `engine/deadman.py`, `engine/self_heal.py`, `engine/ops_checks.py`, `engine/autoupdate.py` (text only) | bot-adjacent text: after-hours landing | `python tests/run_area.py pc` |
| 10 | **NinjaTrader reconnect without his clicks.** After his yes (a) (ARGUS reopens NinjaTrader when flat), a small NinjaScript add-on asks each saved connection to connect at start and reloads the feed scripts. NinjaTrader allows this from an add-on but it is not tested on his PC yet. ~3 h + one test night | new add-on next to `LE_Feed` / `LE_TickRec`, `engine/self_heal.py` (copy it), `engine/argus` (reopen gate) | **live path (NinjaTrader)**: after-hours landing + red-team + one paper night | the add-on's status line in the PC post; run-everything shows "connected" without a click |

---

## 4. The 3 biggest blockers to "Claude does it, not the owner"

| Blocker | Why it stops Claude | The one-time step that removes it |
|---|---|---|
| **A. The PC is out of reach when the bot is off** | Remote commands only run inside the bot server. When he stops the bot (as on 12-23), Claude can't start it, export or clean. Claude also can't open a PC session from this chat (the trust card's yes was not counted) | (1) In a NEW Claude chat, when the card "use your computers" appears, tap **Allow** in the Claude app on his phone. (2) On the PC: Claude desktop app > Settings > Claude Code > Remote Control: keep the bot folder listed, app starts with Windows. (3) Then change 2 above, so even without a PC session the 15-min task obeys `bots_back` |
| **B. The GitHub sign-in for the export** | The export asks Git Credential Manager; on 12-23 GitHub refused the saved sign-in, so it waits for him at the PC | On the phone: (1) create the empty private repo **olympus-data** at https://github.com/new (Private) if it does not exist (Claude can also send him the "new repository" card). (2) https://github.com/settings/personal-access-tokens > the "Olympus PC" token > Edit > Repository access: add **olympus-data** > Contents: **Read and write** > Save. Editing keeps the same token, so nothing changes on the PC if the token is already saved there. If it was never saved: OLYMPUS > More > GitHub token, paste once. Then change 1 |
| **C. NinjaTrader needs his hands to reopen and connect** | Self-heal reopens NinjaTrader only while the bot should run; ARGUS's own reopen waits for his yes (a); his NinjaTrader has no "Connect on startup", so after a reopen someone clicks Connections | (1) Reply **"yes (a)"** to the open card (ARGUS may reopen a closed NinjaTrader, flat only). (2) Windows auto sign-in once: Windows key + R > `netplwiz` > untick "Users must enter a user name and password" (docs/PC_ALWAYS_ON.md step 2), so a reboot comes back by itself. (3) Then change 10 for the connect click |

Also one tap for safety (STATE #4): make the code repo private at https://github.com/dcondax1-wq/Olympus/settings > Danger Zone >
Change visibility > Private (the PC keeps updating through the saved token; check docs/GO_PRIVATE.md step 2 first).

**Never automated, by rule:** the live phrase, arming, real orders, MFFU payout clicks, buying evals, strategy yes / no.
