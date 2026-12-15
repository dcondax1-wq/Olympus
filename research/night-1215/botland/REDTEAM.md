# night-1215-botland: red team of tonight's 11 bot branches (2026-12-15)

Branch `night-1215-botland`, made from `origin/pc` 9f97343c, merged in order: loopspeed, atlase4, pcsilence, selfheal, hermes,
chronos, security, pcsetup, missedledger, payday, datapull. Paper only: nothing armed, no order, no `live_model*.json`, no
sw.js / build_web_dashboard / apps.js. Every branch head matched the sha the lead gave.

## Verdict per branch

| Branch | Verdict | Why (live-money view) | Flag (default) | Its tests on botland |
|---|---|---|---|---|
| loopspeed d9714f7f | **LAND** | Bug fix with tests: ATLAS now runs before the read-only tail (alerts, ES learning, Brain, charts), so its 5m opens stop being probed 49-215 s late. Sizing can only SHRINK (larger of open / price-now distance to the stop); a price past the stop or target = no order; a second 45 s check right before the order can only block. No entry / exit / target rule changed. Deferred tail steps are read-only (ES learning is in `observe` mode, it never sizes). | none (fix) | loopspeed 18/18, atlas_miss 29/29, account_b funded 71/71 / local 28/28, poll_timing 14/15 (same 1 red on pc) |
| atlase4 80a4239e | **LAND (E4 OFF)** | E4 late entry only when `data/account_b.json` (PC-local, gitignored) has `late_entry: {on: true}`; switching on needs the live phrase. Flag OFF = loopspeed byte for byte (its replay test). Only class `AccountB`, never Rapid / lit25 / combo. No half-size code anywhere in the diff. The `atlas_fills` fix is a research tool. | `late_entry` OFF | atlas_e4 36/36, atlas_fills_cap 8/8 |
| pcsilence caef716c | **LAND with fix** | Report keeper can no longer hang or die (temp file instead of a pipe; guard thread). Keeper safe-restart = the phone's restart gates (supervised, every account flat, never 01:50-16:00 ET weekday while running, once per 6 h), the same path the daily update already uses. ARGUS v2 entry gate / rearm gate OFF; v1's NinjaTrader reopen is still owner-OFF and v2 can only add a "no". **Fixed:** the network remedies (`ipconfig /flushdns`, `/renew`, `netsh wlan` connect / off-on) were ON by default on the trading PC: now OFF (shadow: logged as "would fix"). | `LE_NET_FIX` / `data/net_watch_cfg.json {"fix":true}` OFF; `LE_ARGUS_GATE` OFF; `LE_ARGUS2_NOTIFY` OFF; `LE_ARGUS_TASK` OFF | pcsilence 60/60 (55 + 5 new), argus2 114/114, argus 134/134, report_keeper 19/19 |
| selfheal 8c6694c4 | **LAND with fix** | Fewer false "server down" board lines (needs both health routes, the report's record, the heartbeat and a 30 s retry). No new start/stop: tier 4 (trading-process restart) OFF. **Fixed:** it imported `engine.argus.gate`, renamed to `gates.py` in pcsilence's final head (merged clean, but tier 4 could never pass its ARGUS check). | `LE_RECOVERY_T4` / `data/recovery.json` OFF | recovery_ladder 39/39, selfheal_server 24/24, self_heal_pc 96/96, deadman 93/93 |
| hermes 91d6de55 | **LAND (OFF)** | New execution engine only with `{"nt_exec":"hermes"}` / `LE_NT_EXEC=hermes` AND a proven NinjaTrader Sim account; any error = the file bridge as today. Not wired into the poll. | `nt_exec` OFF, Sim only | hermes_exec 61/61, ninjatrader selftest 82/82, fast_entry 21/21 |
| chronos 7a6643f7 | **LAND with fix** | Bar files written exactly as before; the C# journal lines are inside try/catch after each bar append, use NT APIs already in these files. **Fixed:** the Python journal reader (a thread scanning the folder every 20 ms inside the trading process, plus wrappers on poll_once / _sleep_s / lit_live.run) was ON by default on Windows: now OFF like every new behaviour. Event wake was already OFF. | `LE_CHRONOS_TRACE` OFF (was ON on Windows), `LE_CHRONOS_WAKE` OFF | chronos_feed ALL PASS (now in run_area pc) |
| security 21d87ea8 | **LAND** | Update / remote-control source pinned to this repo + branch `pc`. Checked the PC path: `ensure_remote` re-points remote `olympus` to update_source.json's URL (`https://dcondax1-wq@github.com/dcondax1-wq/olympus.git`, accepted) before the trust check, so updates keep flowing. `/api/*` reads need a known Host (localhost / IP / *.ts.net), same rule POSTs already had. `httpx==0.29.0` exists and works with the pinned fastapi 0.142.2 / starlette 1.7.0 (checked in a clean venv), so the PC's pip step will not roll the update back. | none (fixes) | autoupdate_trust 32/32, autoupdate_source 56/56, autorun 100/100, cross_site 22/22, remote_ctl 74/74 |
| pcsetup 55d32595 | **LAND** | Owner-run double-click (menu 47/48); never runs by itself. The daily audit only READS (pc_diag, 1 PowerShell call, `LE_PC_DIAG=0` off). Its flat rule fails closed. Report scrubbed of names / paths. | owner-run only | pc_setup 87/87, win_audit 45/45, pc_dock 43/43, bat_menu 17/18 (same red on pc) |
| missedledger f660548a | **LAND** | Research tool + one nightly command. Public JSON has per-signal $ (same class as trades.json), no ids, no prices, no names. | n/a | missed_ledger ALL PASS, learn_night 64/64 |
| payday 055e2399 | **LAND** | Tools only (forecast, board, truth_check, trades.json by strategy). No account numbers leave `board.py` (checked: no new account-like values in public JSON except the lane name "Rapid EOD 25K #2 (eval)"). `nq/markets_daily.json`, `nq/news_week.json` restored to pc (restore list). | n/a | payday_night 30/30, trading_page 55/55, pillars 109/116 (same 7 red on pc) |
| datapull 6a51e525 | **LAND** | Cloud tools only (catch-up pull, freshness alarm, append-only data commit that never pushes). | n/a | datapull_catchup 52/52 |

Nothing reverted: every branch is safe with the fixes above.

## Fixes made on botland
1. `engine/recovery_ladder.py`: `from .argus.gates import may` (was `.argus.gate`, a file that no longer exists). Commit "botland: recovery_ladder asks engine.argus.gates".
2. `engine/net_watch.py`: `fixes_on()` + `Box.fix`: remedies OFF unless `LE_NET_FIX=1` or `data/net_watch_cfg.json {"fix": true}`; OFF = act "shadow", no ipconfig / netsh. Tests C20, C21, C21b-d in `tests/test_pcsilence.py`.
3. `engine/chronos/__init__.py`: `LE_CHRONOS_TRACE` default OFF on every OS (docs/CHRONOS_FEED.md, server.py doc, test 3a updated).
4. `.gitignore`: `data/net_watch_cfg.json`, `data/recovery.json` (PC-local switches; recovery.json was not ignored).
5. `tests/run_area.py`: `hermes_exec`, `chronos_feed` added to area pc (their branches never registered them); conflicts in run_area.py and test_learn_night.py resolved keeping every entry (payday step before of_learn, missed_ledger after livegap).
6. Restored to origin/pc: `tools/web_public/nq/markets_daily.json`, `tools/web_public/nq/news_week.json` (and `research/lit/live_check.json` after test_lit_live).
7. 8 run_area pc reds the merges caused (all green now):
   - pc_selftest 57/66 -> 66/66 and gh_auth 50/54 -> 54/54: security's trusted-source check met test fakes (a FakeShell with no
     `remote get-url`; gh_auth's local fake GitHub on http://127.0.0.1). The tests now give a trusted URL / trust only their own
     fake repo URL. Product unchanged (the PC's real source is https://...github.com/dcondax1-wq/olympus, token as a header).
   - zeroerr2 38/39 -> 39/39 and live_link 71/72 -> 72/72: security's /api read Host guard refused TestClient's default Host
     "testserver"; the tests now use Host 127.0.0.1:8766 (what the PC's own probes send).
   - selfheal 13/14 -> 14/14: `engine/poll_waterfall.py` (log roll, inside the poll: retry with no sleep) and
     `engine/recovery_ladder.py` use `fsutil.replace` instead of a bare `os.replace`.
   - task_hide 29/30 -> 30/30, no_flash 8/10 -> 9/10 (the 1 left = same as pc): `OlympusArgus` added to `tools/task_audit.py`
     OUR_TASKS and `scripts/no_flash.ps1`.
8. `python tools/bump_versions.py --apply --base origin/pc` bumped `tools/web_public/sw.js` cache le-public-v305 -> v306 (one line,
   the tool's own edit: 3 public JSON files changed). `--check`: ok. Lead: keep or drop as you prefer (sw.js is lead-owned).

## Checks on the merged branch
| Check | botland | origin/pc |
|---|---|---|
| `python -X utf8 -m tests.test_lit_live` (full) | **OK**: day-end 120/120 identical; intraday 9,941 polls / 120 days, 0 differences (+29 on the known day 2026-04-03); LiveBot paper 2/2 entries, 2/2 exits | same (known 04-03) |
| `python -m engine.ninjatrader --selftest` | **PASS 82/82** | |
| `python tests/smoke.py` | **11/11 green** (test_atlas_deep 17/17 now) | |
| `python tests/run_area.py pc` (295 suites, 9,852 checks) | 277/295 first run; after fixes 7-8 the 8 new reds are green -> **285/295**; the 10 still red all fail the same on origin/pc | update_from_zip 1, hermetic 2, trade_watch_atlas 2, no_flash 1, obsidian_brain 1, depthstream 0-check, land_branch 1 (shell.css ?v), bat_menu 1, handsfree 1, tg_pretty 2, brain_xray 1 |
| tickrec 19/20 "nothing imports engine.tickrec" | known pre-existing (lead) | |
| poll_timing 14/15 ("a few file reads once warm") | same 1 red on origin/pc | 14/15 |
| pillars 109/116 | same 7 on origin/pc | 109/116 |
| deadman | 93/93 (with psutil installed here) | 93/93 |
| `bump_versions --check --base origin/pc` / `site_checks.py` | ok / all fine | |
| Branch suites | every number in the table above, all green | |

**Gate:** `python tools/update_gate.py --base origin/pc --candidate HEAD` -> `update gate: SAME  no trade differs on 7680 polls | news window identical on 1448 probes around 10 Tier-1 release(s)` (base 9f97343c04 -> candidate fd4d735a1a, sessions 12-01 .. 12-14). No diff to explain: loopspeed's ATLAS reorder / shrink-only sizing and every OFF flag change no trade on these 10 sessions.

## Owner-only yes/no (nothing here is on)
1. ATLAS E4 late entry (protected LIMIT 45-120 s late): yes/no. On = `python -X utf8 -m engine.account_b --late-entry on` + the live phrase (research says a Sim day first).
2. ATLAS half size: still OFF, untouched tonight.
3. Net watch remedies on the PC (flush DNS / renew / Wi-Fi off-on only when flat): yes/no -> `data/net_watch_cfg.json {"fix": true}`.
4. Make the repo private (security finding 6): GitHub > Settings > Change visibility.

## For the lead (not done here)
- After a week of data: consider `LE_CHRONOS_TRACE=1` on the PC (measure the reader's CPU on the Surface first), then `LE_ARGUS2_NOTIFY`, `LE_ARGUS_GATE`.
- Chronos' `LE_Feed.cs` / `LE_BarFeed.cs` will be copied into NinjaTrader by self-heal's ns_sync after 16:00 ET when flat (existing rule) and compiled by NinjaTrader: watch tomorrow's first bars / the "F5 once" alert.
- datapull: create the `data-catchup` runner triggers (its RESULT.md); security: hidden-bot name in public page code (its finding 5).
