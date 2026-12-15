# Night 1215 lane "inventory": the permanent system inventory (ASCENDANCY section 2)

Branch `night-1215-inventory`. No bot, strategy, sizing, arming, `tools/web_public/`, `sw.js` or live-config change.

## What was built
| File | What it is |
|---|---|
| `tools/inventory_build.py` | Rebuilds the inventory. `--refresh` first re-reads the live truth: the PC's own ntfy posts (code version, accounts, lanes, warnings), GitHub (PC version vs `pc`, Actions, branches) and the live site (every route's HTTP status). `--check` = the guard. |
| `docs/SYSTEM_INVENTORY.md` | Human version: a "truth in one table", class counts per section, accounts, then all 15 sections with evidence + date. |
| `research/inventory/inventory.json` | Machine version: 1,666 items, each with one class + evidence. |
| `research/inventory/curated.json` | Hand-checked facts the code can't show (what each bot is, the owner's open steps, known failures). |
| `research/inventory/cloud_jobs.json` | Snapshot of Claude's scheduled tasks (names, schedules, last run; no ids). |
| `research/inventory/facts.json` | The live facts from the last `--refresh` (lane names only, account ids masked). |
| `tests/test_inventory.py` (area `inventory`) | Fails when a new route, bot, Windows task or GitHub workflow has no inventory entry, or a new order-sending module has no curated line. 18/18. |

Classes used: Operational / Deployed / Tested / Implemented / Blocked / Unverified / Requires authorization. A page is never called Operational because its HTML exists.

## What the audit found (checked 2026-12-14 22:42 ET)
| Finding | Evidence | Money / risk |
|---|---|---|
| **The PC runs old code**: `b581a45` (12-13 20:14 ET), 125 commits behind `pc`. The 12-14 night landing (bot light PC side, order-flow nightly grading, state pulse) is NOT on the PC. | PC post `ck.up.v`; posts have no `nx` field | It missed Monday's 16:00 update window (self-heal "could not fix" 16:32, PC silent 19:15-22:03). Next window today 16:00-17:30 ET. |
| **Rapid accounts**: 3 bought, 2 trade. `rapid` ($25,256) + `rapid2` ($24,892) are armed. `rapid3` (bought 12-03, $97.20) has **no bot slot**; NinjaTrader shows one extra account with no slot and no balance (masked) - almost surely it. | roi_ledger.json vs PC posts `ar` + `nt.a` | $97.20 eval paid for, earning nothing; its 7-day clock/inactivity rules may run. |
| **Board is stale on Rapids**: shows ONE "Rapid EOD 25K, PLAN ONLY"; `rapid2`/`rapid3` are not on the board at all. | board.py read vs PC posts | Owner sees the wrong account count. Fix = `business/accounts.json` (web_public: lead lands tonight). |
| **AETHER (preview) link on the More tab is a 404 live**: `aether` is missing from the site build list in `tools/build_web_dashboard.py` (lead-only file). | live site HTTP 404; renaissance/more.html links it | One broken button. One-word fix for the lead. |
| **7 GitHub Actions workflows have never run** (cloud-monitor, pc-watch, cronos, datacity, kalshicity, money-engine, chatgpt-guard): the repo's default branch is `main`, which has no workflows. | GitHub API: 0 workflows registered, 0 runs | Any doc that says "pc-watch watches the PC" is wrong; the Claude scheduled tasks (hourly health watch, PC silent watch) are the real watchers and they fire. |
| **Order-flow Sim lane is skipped**: "Sim account missing in NinjaTrader" (Sim102). | PC post `ck.og` | 0/30 graduation trades can ever happen until Sim102 exists. |
| **pc-data branch doesn't exist** on the Olympus remote (the PC's nightly raw-evidence dock). | git ls-remote | Cloud replays rely on ntfy only. Unverified why (PC-side log). |
| NinjaTrader "Connect on startup" still OFF; ARGUS warnings `nic` + `onedrive`; 5-minute opens checked up to 231 s late (max 45 s). | PC posts | Late checks skip entries; restarts don't reconnect. |
| 248 test files are in no `run_area` area and not in smoke: no gate ever runs them. | tests/run_area.py | Silent rot risk (listed in inventory.json, kind `test`, class Implemented). |
| The PC's own board copy (`ext brd`) still holds November numbers (Zlarior $49,193, ATLAS "PASSED $26,946"). | PC post ext | Display only; the site uses NinjaTrader balances. |

Live and fine: LIT on Zlarior 50K ($51,565, $1,435 to pass), ATLAS 25K funded ($635 of MFFU's $0-based balance, $715 to the $1,350 first-payout mark), Zlarior 25K #2, Rapid, Rapid #2: all armed, server + NinjaTrader up, ARGUS HEALTHY; phone site live = repo (le-public-v299), 101 of 104 routes answer 200 (the 3: aether broken, mind PC-only by design, fx/dev.html unpublished dev page); 9 enabled Claude scheduled tasks fire.

## Lead: to land
1. Merge `night-1215-inventory`; add `aether` to the app list in `tools/build_web_dashboard.py` (fixes the 404).
2. Fix `business/accounts.json` Rapid rows (rapid live, rapid2 add, rapid3 "bought, no PC slot").
3. Owner (hands): ADD_ACCOUNT for the 3rd Rapid (or say it was never activated); add Sim102 in NinjaTrader; default branch -> `pc` or delete the dead workflows.

Keep it current: `python tools/inventory_build.py --refresh` after a landing (about 1 min; reruns only changed branches), and refresh `research/inventory/cloud_jobs.json` from `list_triggers` when scheduled tasks change.
