# NO_CMD_MAP: every PC command step and its phone / Telegram way (night-nocmd, 2026-12-03)

Goal (owner): never open a command prompt or double-click a .bat. Phone ways: **Add account page** (`/add-account/`, PC link or his
private Tailscale link: Add / Remove / Start trading with his typed phrase / Control list), **Phone alerts page** (`/alerts/`),
**Telegram** (`engine/tg_cmd.py`, his private chat only), **Olympus PC page** (control branch, `engine/remote_ctl.py COMMANDS`).
Shared code for the new pieces: `engine/nocmd.py`. Test: `python -X utf8 -m tests.test_nocmd`.

## Only things left on the PC (and why)
| Step | Why it stays |
|---|---|
| FIX_CLOCK.bat once (right-click, Run as administrator) | Windows admin rights. After it, Telegram `/clock sync` and the page's Sync clock re-run the OlympusClock task with no admin |
| First install: SETUP_EVERYTHING / ONE_TIME_SETUP / SETUP_SHORTCUTS / LIVE_LINK (Tailscale) / RESTORE_NEW_PC / MOVE_BOT / FRESH_START | Installs software, needs the owner physically, or admin; done once per PC |
| First alerts setup needs a BotFather token | Done on the phone already (`/alerts/` page, token pasted hidden); no PC step |
| GITHUB_SIGNIN / GITHUB_TOKEN / BACKUP_SETUP / KALSHI_KEY_SETUP / EMAIL_SETUP / POSTCARD_SETUP / CLOUDFLARE_SETUP | Secrets or a sign-in window; a secret is never typed through chat or the repo |
| UPDATE_FROM_ZIP, UNDO_* (UNDO_UPDATE, UNDO_LIVE_LINK, UNDO_PC_TUNE, UNDO_BOTS_BACK, UNDO_PUBLISH_NQ), FIX_CLOCK_OFF | Rescue / uninstall paths for when the bot or GitHub is down (the phone ways need the bot up) |
| NT_OFF_ONEDRIVE, NO_CHART_MODE, SETUP of Windows tasks, CLEAN_PC / CLEAN_STORAGE / MAKE_ROOM / PC_CARE / PC_DOCTOR | Move or clean files on the PC disk, or change Windows settings (MISSING on the phone, not built: not safe to do blind from a phone) |
| tools/bat/ROLL.bat (contract roll, every quarter; the December one is done) | MISSING on the phone: it changes the NinjaTrader chart contract and waits until flat. Do it at the PC when the phone reminds you (a week and a day before the roll) |
| Starting a REAL account | Never remote: the owner types I ACCEPT LIVE RISK himself (the page on his PC or Tailscale link is allowed; Telegram and the control branch refuse) |
| Keep-alive ON | Places real 1-MNQ orders: needs the typed phrase KEEP ALIVE ON on the page; Telegram refuses it |

## Root .bat files
| File | Phone / Telegram way |
|---|---|
| ADD_ACCOUNT.bat | `/add-account/` Add (same `account_cli.add`); control branch `add_account` |
| ALERTS_SETUP.bat | `/alerts/` Connect |
| FIX_CLOCK.bat | PC once (admin); then Telegram `/clock`, page Control > Clock check / Sync clock |
| HEALTH_CHECK.bat | Partial: Telegram `/status`, `/today`, Control > Status. The full green/yellow/red list (`engine.ops_checks`) is MISSING |
| KEEPALIVE_ON.bat | Page Control > Keep-alive ON (typed KEEP ALIVE ON) |
| MONDAY_SETUP / SETUP_EVERYTHING | Update = Telegram `/update`; start = page Start trading (phrase); first-time setup = PC |
| START_BOT.bat / TRADE_HOME 2 / QUICK_ARM / GO_LIVE_EVAL | Page Start trading (his phrase, waits for flat); Sim only via control `start` |
| START_DASHBOARD.bat | Runs by itself at logon; restart = Telegram `/restart` |
| STOP_BOT.bat | Page Control > Stop (when flat) / Flatten / KILL; Olympus PC page (not Telegram by design) |
| TRADE_HOME.bat | Item by item below |
| UPDATE.bat | Telegram `/update` (or `/update force`), page Control > Update now |
| UPDATE_FROM_ZIP.bat | PC only (rescue) |

## TRADE_HOME menu
| Item | Phone / Telegram way |
|---|---|
| 1 Status | `/status`, `/today`, page Control > Status |
| 2 Start bot | Page Start trading (phrase) |
| 3 / k Keep-alive ON / OFF | Page Control (ON needs phrase); OFF also Telegram `/keepalive off` |
| 4 Add an account | `/add-account/` |
| 5 Phone alerts | `/alerts/`; Telegram `/alerts on\|off\|test` |
| 6 Stop bot | Page Control > Stop / Flatten / KILL |
| 7 Update | `/update` |
| 8 Daily routine | Status + Start + Keep-alive + Test alert, each above |
| 9 Fix the clock | Sync clock (page, `/clock sync`); one-time admin part on the PC |
| 10 Health check | Partial (see HEALTH_CHECK) |
| 11 Phone link, 12 Backup, 13 PC care, 14 Free disk, 15 Make room, d | PC only (see top) |
| M More tools | PC only except the ones listed here |
| T Test all alerts | `/alerts test`, page Control > Test alert, `/alerts/` Test |
| P I took a payout | Telegram `YES P7` for a detected Rapid payout (`engine/payout_detect`); other payouts MISSING |
| R Contract roll | MISSING (PC, see top) |
| F Finish setup tonight | PC (phrase typed there) |
| (list / remove accounts) | `/accounts`, `/remove <n>` + `/removeyes`; page "The bot knows" with Remove buttons |

## tools/bat (the rest)
ALERTS_ON / ALERTS_OFF: page Control, Telegram `/alerts on|off`. KEEPALIVE_OFF: page Control, `/keepalive off`. TEST_ALERT: `/alerts test`.
STATUS: `/status`. FIX_CLOCK_OFF, GITHUB_*, BACKUP_SETUP, BOTS_BACK, PUBLISH_NQ, BOT_LITE, CLEAN_*, MAKE_ROOM, MOVE_BOT, FRESH_START,
RESTORE_NEW_PC, ONE_TIME_SETUP, SETUP_SHORTCUTS, LIVE_LINK, NT_OFF_ONEDRIVE, NO_CHART_MODE, PC_CARE, PC_DOCTOR, ROLL, UNDO_*: PC only (top
table). Agency, postcard, email, money, Kalshi (AGENCY_DAY, RUN_AGENCY, EMAIL_*, POSTCARD_*, CONNECT_DAY, MONEY_INBOX, RUN_MONEY, KALSHI_*):
side businesses, not the trading bot; PC / secrets, left alone.

## `python -m engine...` steps the owner is told to run
| Step (docs / STATE / say-strings) | Phone way |
|---|---|
| `engine.accounts add` | `/add-account/`; `engine.accounts list` = `/accounts`; `engine.accounts remove` = `/remove`, page Remove (Start page already had `accounts/remove`; the new one also refuses while a trade is open) |
| `engine.accounts lucid-ok` | MISSING (a written yes from Lucid; records only) |
| `engine.keepalive --on/--off all` | page Control / `/keepalive off` |
| `engine.ninjatrader --start`, `engine.go --step`, `--allow-account`, `--confirm-reset` | Page Start trading / Start page (phrase); allow-list is done by Add |
| `engine.ninjatrader --selftest` | developer check, not an owner step |
| `engine.autoupdate --pull/--enable/--connect` | `/update`; enable/connect = PC once |
| `engine.alert_check --test` | `/alerts test` |
| `engine.account_b --to-funded`, `engine.lit25 --funded`, `engine.rapid --to-funded`, `engine.eval_life --to-funded` | Start page "funded" tap (`/api/next/start/accounts/funded`, `onboard`), already on the phone app |
| `engine.eval_life --payout`, `engine.account_b --payout`, `engine.rapid --payout`, `--anchor` | Partly: detected Rapid payouts by Telegram YES; manual payout / anchor entries MISSING |
| `engine.fleet`, `engine.multi_account --set`, `engine.second --route`, `engine.combo50k`, `engine.account_c`, `engine.of_lane --sim`, `engine.tickrec`, `engine.phone_safety`, `engine.msg_throttle`, `engine.datapipe`, `engine.ofgitpush`, `engine.kalshi_*`, `engine.firms`, `engine.rapid --status` | Developer / one-off setup steps; Claude runs them or the Start page does. `of_lane` / `blitzlane` already on Telegram |

## Built tonight
Telegram: `/accounts`, `/remove <n>` then `/removeyes`, `/keepalive [status|off]`, `/alerts [on|off|test]`, `/clock [status|sync]`.
Page `/add-account/`: Remove button per account (refused while a trade or armed setup is open), a Control list (status, update, restart,
pause, resume, flatten, stop, kill, keep-alive off / on with phrase, alerts test / on / off, clock check / sync). Nothing arms or starts.

## No console flashes (night-noflash 2026-12-05)
Telegram `/flash` lists our scheduled tasks (program, hidden or FLASH); `/flash fix` switches ours to a hidden launch (engine/task_hide,
also once a day by itself from the bot server). Any python process that imports engine gets engine/nowindow (git.exe and friends never open
a window). One-shot on the PC: tools/bat/NO_FLASH.bat (menu M -> 45; Run as administrator only when it says [ADMIN]).
