"""Run the right test suites for one area, one at a time (job 23, 2026-11-04).

    python tests/run_area.py jarvis|olympus|zenith|kalshi|cities|nq|pc|all [options]
    python tests/run_area.py --list                    the areas and their suites
    python tests/run_area.py jarvis --only hub,home    only suites whose name contains one of these
    python tests/run_area.py pc --skip a,b             leave these suites out (default: win_scripts; --skip '' runs it)
    options: --budget SEC      per-suite time budget (default 900; the slow browser suites get 3x); over it the suite's OWN process group
                               is stopped and the row says TIMEOUT
             --gate N          wait until the 1-minute load average is below N before each suite (default 2 x cpus; 0 = no gate)
             --gate-wait SEC   the longest wait at the gate (default 300): then it runs anyway and the row says "ran loaded",
                               or with --strict it is skipped ("machine too loaded")
             --fast            BK_FAST=1: browser suites open contexts at scale 1 with reduced motion (tests/browser_kit.py)
             --skip-load R     a browser suite exits with a SKIP when load per cpu is above R (BK_MAX_LOAD)
Writes scratch/results/<area>-<time>.json and .md (a table: suite, passed, failed, seconds, state) and prints it.
Faster landing (day-quality round 2, 2026-11-20):
             --changed BASE    only the suites that read a file changed since BASE (tests/suite_map.py: imports + path strings; a
                               file no suite maps, or a shared kit file, runs the whole area), the skipped ones are printed with why
             --jobs N          plain suites N at once (default cpus-1); browser suites stay one at a time in their own lane
             --shard K/N       only every Nth suite, starting at the Kth: one big run split over N machines (wave 12-26)
             --no-lock         do not take /tmp/olympus_browser.lock (--lock PATH, --lock-wait SEC 2400); by default the runner takes it
                               ONLY around each browser suite, so no outer `flock` is needed (an outer one is recognised, no deadlock)
Safe next to other agents: it runs ONE browser suite at a time, never lists or signals any process but its own child, and the child
inherits no secrets beyond the environment it already had.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CPUS = os.cpu_count() or 1

# the area map (CLAUDE_REFERENCE "One chat": the tests to run per thing); fast and node-only suites first, the slow browser ones last
AREAS = {
    "jarvis": ["jarvis_system", "jarvis_assistant", "jarvis_obsidian", "jarvis_modes", "jarvis_brain", "jarvis_skills", "jarvis_tools", "jarvis_apps", "jarvis_core",
               "jarvis_speech", "jarvis_voice", "jarvis_talk", "jarvis_bots", "jarvis_engines", "jarvis_transitions", "sync_truth", "jarvis_classic", "jarvis_classic_home", "jarvis_home", "jarvis_hub", "phone_e2e"],
    "olympus": ["olympus_sfx", "sfx_engine", "sfx_lab", "olympus_fx", "olympus_kit", "olympus_render", "olympus_themes", "app_intro", "warp", "oracle_page", "odeon_page", "fates", "arena",
                "argus_page", "ares_page", "athena_page", "chronos_page", "forum_page", "hephaestus_page", "hermes", "labyrinth_page", "nemesis_page",
                "plutus_page", "prometheus", "tyche_page", "pantheon", "mind_page", "datacity", "clio_page", "research_hub", "dash3d", "stage3d"],
    "zenith": ["hidden_bots", "zenith_shell", "zenith_pages", "zenith_pro", "zenith_mode", "atlas_ui", "blitz_tab", "planner_addons", "ui_polish", "phone_e2e", "feed_accounts"],
    "kalshi": ["kalshi_edges", "kalshi_red_team", "kalshi_research", "kalshi_publish", "kalshi_guard", "kalshi_live", "kalshi_clock", "kalshi_vm_update", "kalshi_rewards_paper", "kalshi_best_shot", "kalshi_page", "kalshicity_page"],
    "cities": ["world_build", "cities_page", "kalshicity_page", "datacity", "world_page"],
    "nq": ["lit_live", "risk_monitors", "no_yahoo", "risk_invariants", "mffu_rules", "holidays", "holiday_replay", "guards", "sizing_caps", "second", "eval_lifecycle", "lifecycle", "live_board", "live_publish", "mffu_view", "heartbeat",
           "lit_scale_in", "lit_learn", "learn_loop", "zeus_lab", "setup_grade", "other_markets", "keepalive", "rehearse_caps"],
    "pc": ["autoupdate_source", "pc_doctor", "obsidian_sync", "autorun", "update_from_zip", "pc_publish", "pc_publish_cloudflare", "gh_publish", "cloudflare_setup", "public_build_privacy", "bots_back", "report_keeper", "state_pulse", "hermetic", "trade_watch_atlas", "setup_everything", "calendar_sync", "me_hub", "live_link", "roll_now", "pc_guard", "launch_kit", "second_backup", "clean_pc", "clean_storage", "lite", "win_scripts", "fresh_start", "pc_health", "pc_selftest", "pc_silent", "notify", "pc_command_center", "one_time_setup", "board", "phone_safety", "kalshi_live", "kalshi_clock", "datapipe", "datafeed", "risk_monitors", "pc_bars", "lucid_rt"],
    "agency": ["agency", "agency_billing", "cold_calls", "agency_storefront", "agency_upsells", "biz_models"],
    "privacy": ["public_build_privacy", "private_link", "repo_secrets", "phone_safety"],       # team Q2 2026-11-14, docs/PRIVACY.md
    "money": ["money_machines", "digital_products", "money_door", "payout_plan", "payout_coach", "biz_models", "business_pages", "mffu_center", "business_goals", "weekly_review", "money_plan", "combo_account"],
    "trading": ["trading_page", "edge_chip", "pc_bars", "nq_chart"],                                                      # the Trading page (tools/web_public/trading/, 2026-11-17)
    "fleet": ["fleet_mffu", "copy_accounts", "firms", "fleet", "rapid", "rapid25", "news_official", "accounts_cli", "onboard", "cross_hedge"],                 # team E 2026-11-16: copy accounts + firm rules
    "board": ["board", "payout_coach", "bots_back", "live_link", "edge_chip", "zeus_hub", "help_page", "decide"],                                       # night-board 2026-11-17: the Board (docs/BOARD.md)
    "journal": ["journal_edge", "journal_build", "journal_page", "kronos_page", "apollo_page", "kratos_page", "kairos_page", "odeon_page"],   # night-botgap 2026-11-18: the trade-journal apps + Mnemosyne's "The bot's edge"
}
AREAS["pc"] += ["w26_trading_off", "w26_rt_bot_monday", "w26_q_monday", "keepalive_pause"]   # wave 12-26: his "no trades at all" survives a power cut (trading_off.json), the Monday keep-alive rehearsal
AREAS["pc"].append("srvflag")   # f1-srvflag 2026-12-02: a running bot never posted as "server down" (tools/pc_report.server_up / ck)
AREAS["fleet"].append("roomtext")   # f1-roomtext 2026-12-03: extra accounts' shown room / balance follow NinjaTrader
AREAS["fleet"].append("extra_guards"); AREAS["nq"].append("extra_guards")   # night-1217: extra accounts obey the pause / remote-flatten day / 1m late limit; an account kill lasts its trading day
AREAS["factory"] = ["factory"]   # empire-factory 2026-11-30: the strategy factory (tools/factory, research/factory/SPEC.md)
AREAS["inventory"] = ["inventory"]   # night-1215-inventory: the permanent system inventory (tools/inventory_build.py, docs/SYSTEM_INVENTORY.md); fails on a new route / bot / task without an entry
# audit D6 (2026-11-22): the PC self-test's suites that sat in no area (cloud landings never ran them)
AREAS["pc"] += ["start_api", "launch_checklist", "nt_outgoing", "nt_exec_audit", "selfheal", "ops", "run_switch", "new_accounts", "go",
                "nt_roll_guard", "broker_balance", "eval_fix", "fsutil", "account_rename", "tick_retention"]
AREAS["olympus"] += ["d_core", "d_ops", "d_trade", "d_biz"]   # the Data hubs (12-25); node: test_d_mind.mjs, test_observatory.mjs
AREAS["memelab"] = ["w26_m_" + x for x in ("cap", "desk", "data", "odds", "safe", "tests", "paper", "attention", "guard")]
AREAS["kalshilab"] = ["kalshilab", "k_edge", "k_dash", "w26_k_cap", "w26_k-size", "w26_k_red", "w26_k_weather", "w26_k-index", "w26_k-econ", "w26_k-crypto", "w26_k_struct", "w26_k_maker", "w26_k-bias", "w26_k_floor", "w26_v-paper", "kalshi29_oldbot"]; AREAS["deepfield"] = ["a_engine", "a_market", "a_analyst"]   # node: test_a_shell.mjs, test_a_pages.mjs
AREAS["money"] += ["widget", "money_dash"]      # night-revamp-dash 2026-11-20: the Scriptable widget + Glance page (tools/web_public/widget/)
AREAS["money"].append("ren_skin")      # day-skin-money 2026-12-15: the Renaissance skin on the old AGORA-shell pages (tools/build_skin.py, tools/web_public/renaissance/skin/)
AREAS["olympus"].append("olympus_shell")  # night-revamp-main 2026-11-20: the main pages: no sideways scroll, nothing under the bottom bar, keys above the home bar (tools/olympus_shell_audit.py)
AREAS["agency"].append("web_expert")       # team web-expert 2026-11-20: agency/expert/ (the playbook, the 5-tap diagnosis) + Jarvis 'web' answers
AREAS["jarvis"].append("jarvis_shortcuts")  # team JARVIS 2026-11-20: the Siri / Shortcuts page + the "Add to Home Screen" hint
AREAS["jarvis"].append("jarvis_fx")  # owner 2026-11-20 "3D, effects, no gold": jfx.css / jfx.js, the switcher without gold
AREAS["jarvis"].append("jarvis_money_answers")  # lead QA 2026-11-21: the 60 money questions, live + PC-silent
AREAS["jarvis"].append("jarvis_daytruth")       # h7-voice 2026-12-02: "how did we do today" = NinjaTrader's numbers (bots.js ntDay + Siri shortcut)
AREAS["jarvis"].append("jarvis_hud")      # night-jarvis 2026-12-13: the HUD (core, rings, live arcs) on /jarvis/ and the JARVIS tab, reduced motion, ?q=
# 2026-12-30, one JARVIS: node tests/test_jarvis_reactor.cjs, test_jarvis_notes.cjs (his Obsidian in Settings; real browsers), node tests/test_jarvis_vault.mjs
AREAS["jarvis"].append("jarvis_30")   # team wave 12-25 (t-jarvis): 30 likely questions answered while the PC is off
AREAS["jarvis"].append("jarvis_answers")  # night-jarvis 2026-12-13: the 189-question bank (both pages, the exact number + an Open <page> link, >= 95%)
AREAS["olympus"].append("pulse")         # day-arenas 2026-11-20: the shared prop-trader cards in the main apps (olympus/pulse.js), CLS 0, light + dark
AREAS["olympus"].append("button_robot")  # team 1225: the robot that taps every control (tools/button_robot.py)
AREAS["olympus"].append("no_greek_theme")  # day-skin-shell 2026-12-15: no Greek serif / ornaments / purple on the owner's pages (static, seconds)
AREAS["olympus"].append("entry_pause_view")  # day-1222-f-truth: the owner's entry pause on every page (pc_feed.js ep, bot light, Live, Accounts)
AREAS["nq"].append("entry_pause_view")
AREAS["olympus"].append("theme_switch")    # lead 2026-12-17: the light / dark button on every page (renaissance/theme.js) + neon purple twins fresh (static, seconds)
AREAS["olympus"].append("no_gold")        # day-1219-gold: no gold on any page the owner can reach (tools/gold_scan.py, dark + light, browser ~10 min)
AREAS["olympus"].append("dash_intros")   # owner 2026-12-17: the Trading / Planner / JARVIS tab intros (renaissance/intro.js + intros/)
AREAS["olympus"].append("motion_once")   # fix wave 12-22 f-motion: once per app open (renaissance/once.js; browser ~1 min)
AREAS["olympus"].append("open_film")   # owner 2026-12-17: his picked film on every open (home.html #forge; a saved copy in le-film-v1; the animated copy when video is refused; browser, ~40 s)
AREAS["olympus"].append("home_a")   # owner 2026-12-25 "Put Mountain live": Home = the Mountain (renaissance/home.html + home-a.js/css); classic Home = today.html (node + browser, ~1 min)
AREAS["olympus"] += ["data_home", "hearts"]    # home wave 12-25: the Data tab; JARVIS thinking + shapes, the website melt (tests/test_hearts.py runs the browser and node suites)
AREAS["olympus"].append("rooms_map")   # owner 2026-12-19 "table contents": THE ONE MAP (renaissance/rooms.js) - every app page one home, Home's Everything drawn from it (static, < 1 s)
AREAS["olympus"].append("personal")   # owner 2026-12-19: Home's 7th card, Personal (renaissance/personal.*: shifts -> Planner, bills, dates, lock, backup; static + browser ~1 min)
AREAS["olympus"].append("no_old_nav")   # day-1218-oldstuff (owner 12-18 "get rid of all this old stuff"): no way from the current app into an old screen; JARVIS = more.html (voice, ?ask=); old shells forward a person (browser, ~2 min)
AREAS["jarvis"].append("jarvis_chain")    # owner 12-19 "I want jarvis back": the JARVIS tab's AI brain (jarvis/chain.js: answers -> biz -> brain + smart mode on his own free key; browser, fake Groq, ~1 min)
AREAS["olympus"].append("jarvis_chain")
AREAS["olympus"].append("archive_banners")  # day-archive 2026-11-20: the "Archived · data <date>, N days old -> live app" strip on every archived page (tools/archive_banners.py)
AREAS["stocks"] = ["stocks"]   # night-1221-stocklab: the stock proof machine (tools/stocks, research/stocks/RESULT.md), fixture, ~15 s
AREAS["olympus"].append("olympus_nav")     # day-a11y 2026-11-21 ORGANIZE: link crawler (no 404), every app <= 2 taps from Home, Home > arena > app on every page, retired -> replacement
AREAS["olympus"].append("home_six")        # day-a11y 2026-11-22: the app opens on the 6 main dashboards (gate/), More hides the rest, the installed app's launch lands on Home
AREAS["olympus"].append("dash3d")         # night-dash3dB 2026-12-07: the 3D dashboards (olympus/dash3d*.js: Data City, the Websites funnel, the arena ring, the header emblem) + jarvis/home-motion.js
AREAS["olympus"].append("aegis_research")  # night-d-ops 2026-12-10: The Audit + Ops & Data pages (tools/web_public/aegis/audit.html, ops.html)
AREAS["olympus"].insert(0, "site_sweep")  # night-siteqa 2026-11-20: every href / src of the main pages + doors.js points at a real file (no browser, 1 s); its own line
AREAS["pc"].append("disk_clean")        # night-clean 2026-11-19: the weekly container clean (tools/disk_clean.py); its own line, no clash with the pc list
AREAS["pc"].append("run_everything")    # owner 2026-12-20 "one message that will run everything again": tools/run_everything.py (PC post -> accounts, data, THE next click) + .claude/skills/run-everything
AREAS["pc"].append("lit_pause")         # owner 2026-12-21 "Make that change": LIT paused in shadow (engine/lit_pause.py, data/lit_pause.json; LIT_PAUSE / LIT_RESUME.bat)
AREAS["pc"].append("pc_makeover")       # owner 2026-12-20 "laggy ... background ... font ... fix it all": scripts/pc_makeover.ps1 + tools/bat/PC_MAKEOVER.bat (static checks)
AREAS["pc"].append("big_clean")       # owner 2026-12-25 "clean my pc" + "Install it": scripts/big_clean.ps1 and scripts/desk/ (static; the real runs are on GitHub's Windows)
AREAS["pc"].append("make_room")       # day-makeroom 2026-12-02: MAKE ROOM (tools/make_room.py, scripts/make_room.ps1, TRADE HOME 15)
AREAS["pc"].append("account_box")     # 2026-11-20: the Add account box (engine/account_box.py, /add-account/); its own line
AREAS["pc"].append("phone_link")      # 2026-11-20: the bot server's own private Tailscale port :8444 (engine/phone_link.py)
AREAS["pc"] += [m for m in ("start_api", "launch_checklist", "nt_outgoing", "nt_exec_audit", "selfheal", "ops", "run_switch",
                             "new_accounts", "go", "nt_roll_guard", "broker_balance", "eval_fix", "fsutil", "account_rename")
                 if m not in AREAS["pc"]]   # night-startfix 2026-11-22 (audit Package D): the PC self-test's suites, run at landing too
AREAS["pc"].append("pc_dock")     # wave-datadock 2026-12-02: PC -> branch pc-data (engine/pc_dock.py, tools/pc_data.py)
AREAS["pc"] += ["argus", "win_audit"]   # night-argus 2026-12-10: ARGUS health state (engine/argus.py), the read-only Windows audit
AREAS["pc"].append("pc_setup")      # night-pcsetup 2026-12-15: the one-click PC fixer (tools/pc_setup.py, tools/bat/PC_SETUP.bat, M -> 47)
AREAS["pc"].append("pc_dock_bars")   # e5-datapath 2026-12-02: a pc-data day imports into data/ (rows + chart contract in the dock manifest)
AREAS["pc"] += ["task_audit"]   # night-tasks 2026-11-23: one report runner (tools/task_audit.py, pc_report's 5-min gap)
AREAS["pc"] += ["nowindow", "no_flash", "task_hide"]   # night-noflash 2026-12-05: no console flashes (engine/nowindow auto, tools/bat/NO_FLASH.bat, engine/task_hide)
AREAS["pc"].append("brain_feed")    # day-brain-feed 2026-11-24: the Brain app feed on the PC report (engine/brain_feed.py, ext block bf)
AREAS["pc"] += ["arm_report", "arm_rt"]   # day-armfix 2026-11-22 + red team 2026-11-23: START summary, ATLAS funded rename (keeps every number)
AREAS["pc"] += ["nt_socket", "le_bridge_cs"]   # big-execution 2026-11-26: socket order bridge prototype (paper only; engine/nt_socket.py + ninjatrader/LE_Bridge.cs)
AREAS["pc"].append("self_heal_pc")    # night-selfheal 2026-11-20: the PC self-heal (engine/self_heal.py, docs/SELF_HEAL.md); its own line
AREAS["pc"].append("selfheal_server")  # night-1215-selfheal: no false "bot server does not answer" (12-14 replay + truly dead)
AREAS["pc"].append("recovery_ladder")  # night-1215-selfheal: tiered recovery 1-5, verify-before-success, budgets, cooldowns, tier 4 flag OFF
AREAS["pc"].append("deadman")         # day-deadman 2026-12-08: the dead-man restart from the 15-minute report (engine/deadman.py)
AREAS["pc"].append("pcsilence")
AREAS["pc"].append("argus2")          # night-1215 ARGUS v2: beats, 10-state machine, shared incidents, watchdog, gates (engine/argus/)       # night-pcsilence 2026-12-15: post health, net watch, keeper beat/revive (engine/net_watch.py)
AREAS["pc"].append("listener_guard")  # night-pcfix 2026-12-10: the web port never dies silently (selector loop, engine/listener_guard.py)
AREAS["pc"].append("combo_tag")       # night-pcfix 2026-12-10: ATLAS combo trades on the 50K keep their strategy on the board (not "LIT")
AREAS["pc"].append("halfday_guard")   # night-pcfix 2026-12-10: the half-day halt backstop from outside the server (engine/halfday_guard.py)
AREAS["pc"].append("slot_quarantine") # night-pcfix 2026-12-10: an account NinjaTrader never answers = one line + one alert (blocking only with LE_SLOT_QUARANTINE=block; engine/slot_quarantine.py)
AREAS["pc"].append("nt_problem_mask") # night-pcfix 2026-12-10: the order-problem line masks the account Name as a whole word only
AREAS["pc"].append("remote_ctl")
AREAS["pc"].append("remote_remove")    # owner 2026-12-13: the phone / cloud "remove" of a Rapid EOD slot (engine/remote_ctl._remove)
AREAS["pc"].append("gh_auth")         # day-privaterepo 2026-12-02: the private-repo token (engine/gh_auth.py, docs/GO_PRIVATE.md)      # night-phonectl 2026-11-20: phone remote through the backup repo (olympus/control, engine/remote_ctl.py)
AREAS["pc"] += ["trading_home"]   # 2026-11-22: TRADE_HOME.bat menu (engine/trade_home.py), add-account prices, nq/trading_home.html at 390x844
AREAS["pc"] += ["nqops", "pc_always_on"]   # day-nqops 2026-11-21: Sunday/daily preflight, cloud pre-open push, the MFFU 7-day clock (engine/preflight.py, engine/clock7.py, nq/clock7.js); the PC always-on tool (tools/pc_always_on.py)
AREAS["pc"].append("ready")         # day-ready 2026-11-22: READY / NOT READY self-check (engine/readiness.py, tools/ready_check.py, the "rd" status block)
AREAS["pc"].append("ready_rt")      # red team 2026-11-23: start hook never blocks, read-only, no spam, no false NOT READY
AREAS["pc"].append("lucid")         # day-nqdash3 2026-11-22: the second firm, LucidPro 50K OFF by default (engine/account_cli lucidpro50k, docs/LUCID_SETUP.md)
AREAS["agency"].append("web_offers")
AREAS["agency"].append("web_outreach")
AREAS["agency"].append("agency_autopilot")
AREAS["agency"].append("postcards")       # day-a11y 2026-11-20: personalised postcards (tools/postcards.py, tools/bat/POSTCARD_SETUP.bat), a fake Lob   # day-a11y 2026-11-20: the PC email autopilot (agency/autopilot/, tools/bat/EMAIL_SETUP.bat), fake Gmail, never the network   # day-a11y 2026-11-20: the Website Factory outreach + close kit (agency/outreach/)
AREAS["agency"].append("web_portal")      # day-a11y 2026-11-21: the CALLER PORTAL (agency/portal/ + agency/portal.py): the human cold caller's list, rules, log
AREAS["agency"].append("site_quality")    # day-a11y 2026-11-22: the 150 concept sites on the call sheet (names, trade, call link, 44 px, photos), the premium top 20
AREAS["trading"].append("panelfx")      # day-a11y 2026-11-20: the effects layer on Trading / Business / Planner (trading/panelfx.js)   # day-web-offers 2026-11-20: Agency Offers (agency/offers/): packages, proposal, terms, invoices + retainers, goal
AREAS["pc"].append("obsidian_brain")    # night-obsidian 2026-11-20: ZEUS Brain, the generated Obsidian vault (tools/obsidian_brain.py, vault/); its own line
AREAS["pc"].append("vault_map")         # owner 2026-12-30: the private map of all notes for the second brain (tools/vault_map.py). Browser: node tests/test_second_brain.cjs + node tests/test_brain_money.cjs
AREAS["pc"].append("obsidian_push")     # day-1215-obsidian: ZEUS Brain to the private obsidian-vault repo the iPhone clones + the owner's phone notes back (tools/obsidian_push.py)
AREAS["pc"].append("obsidian_world")    # day-1220-brain: markets (Scout + hubs), findings, business notes + brain_summary.json (tools/obsidian_world.py)
AREAS["pc"].append("two_claudes")       # 2027-01-02: the link between the owner's two Claude accounts (tools/two_claudes.py): letters, job claims, one ship / publish at a time
AREAS["pc"].append("obsidian_claude")   # night-1225: Claude's side of the private vault (tools/obsidian_claude.py) + the new parts in ZEUS Brain (tools/obsidian_parts.py)
AREAS["pc"].extend(["obsidian_chat", "core_journal", "pocket_private"])     # night-1229: every Claude Code chat -> his private vault (tools/obsidian_chat.py, the hooks), the shared scrub (tools/obsidian_text.py), the journal (core/journal.py). Browser: node tests/test_os_journal.cjs (renaissance/os/journal.js + the Obsidian screen)
AREAS["pc"].append("tickrec_cs")       # day-ofprogram 2026-11-23: LE_TickRec.cs backfill (mcs + fake history server) + autopilot
AREAS["pc"].append("pull_robust")     # h5-pullrobust 2026-12-02: data_pull --nightly / --live-only (the PC chart posts -> data/pc_live), pull_status.json
AREAS["pc"].append("datapull_catchup")   # night-1215-datapull: --catchup (late answers, open-ask reuse), --commit-data, bars_fresh
AREAS["journal"].append("execlab")   # night-1215-execlab: real fills vs backtest (tools/execlab.py, nq/execlab.json)
AREAS["nq"].append("datahealth_page")   # h5-datahealth 2026-12-02: tools/data_health.py --page + nq/datahealth.html (browser part 390 + 1440)
AREAS["nq"].append("econ_calendar")   # h5-newscal 2026-12-02: tools/econ_calendar.py + the NQ home News today strip (browser part 390 + 1440)
AREAS["nq"].append("motion3d")   # day-olymp3d 2026-12-07: nq/motion3d.js count-up 3D numbers, bars, activity strip, reduced motion
AREAS["olympus"].append("oly_perf")    # day-olyperf 2026-12-07: OlyPerf governor (olympus/perf.js tier full/lite/off, one shared loop, gl budget)
AREAS["olympus"].append("olyfx")       # day-olyfx 2026-12-07: the shared MOTION3D kit (olympus/motion3d.js, iPhone size)
AREAS["olympus"].append("olympus_org") # day-olyorg 2026-12-07: 8 groups, hub/map.html, gate-nav g17 breadcrumbs, OLYMPUS OS boot
AREAS["olympus"].append("ascend_home") # day-ascend-home 2026-12-09: Obsidian 2.0 Home, money center + Project Freedom, Activity Center (renaissance/)
AREAS["olympus"].append("ascend_planner")  # day-ascend-planner 2026-12-09: PROJECT MOMENTUM planner (renaissance/planner.html + plan*.js, one task store)
AREAS["olympus"] += ["w26_p_cap", "w26_p_week", "w26_p_look", "w26_p_auto"]   # wave 12-26: the planner's parts (renaissance/plx/): the group, one whole week by touch, the look, the day plan (browser, ~4 min); node: test_node_suites.py planner
AREAS["olympus"].append("planner_pro")     # night-planner 2026-12-13: executive Planner + light/dark switch (renaissance/planner.html, plan.css)
AREAS["olympus"].append("ren_intro")     # night-d-intro 2026-12-10: the opener film (<= 2.2 s, once per launch) + the RIGHT NOW money line + Ops pill (renaissance/pulse.*)
AREAS["olympus"].append("dash_entry")    # day-w1211-dash-entry 2026-12-11: every way in lands on Home (renaissance/home.html) + iPhone full screen (manifest, hint)
AREAS["olympus"].append("fast_tabs")     # 12-13 night: instant tab switches (ren-live kept copy, the site worker on Olympus pages, the cross-fade)
AREAS["olympus"].append("thermo")        # 12-13 night: payout thermometer v2 (tags never overlap, right step words, liquid on the scale)
AREAS["olympus"].append("agency_calm")   # 12-13 night: the Agency has no effects; its assistant box asks JARVIS
AREAS["money"].append("ascend_home")   # the same suite: the money buckets never mixed, Freedom from real income only
AREAS["money"].append("portfolio")   # owner 2026-12-21: the paper portfolio (tools/money/portfolio.py -> nq/hubs/portfolio.json), its page + Home card + Chart button (static, few s)
AREAS["olympus"].append("ascend_bots") # day-ascend-bots 2026-12-09: PROJECT ASCEND 3.7 Bots HQ + 3.8 MFFU center (renaissance/bots.html, mffu.html, hqcore.js)
AREAS["trading"].append("ascend_bots") # the same suite: live trades only, no slot id in trading/trades.json (tools/live_trades + trading_export)
AREAS["fleet"].append("ascend_bots")   # the same suite: MFFU rules = mffu_rules.json, payout checks, keep-alive clocks
AREAS["olympus"].append("ren_trading") # day-trading2w 2026-12-10: Trading "Two bots, two words" (renaissance/trading.html + twowords.js/css, ren-live.js model.cards)
AREAS["olympus"].append("dataroom"); AREAS["trading"].append("dataroom")   # night-1217-dataroom: the NQ bot's full-screen live data scenes (renaissance/dataroom.*, tools/dataroom_build.py)
AREAS["olympus"].append("brainview")   # day-brainview 2026-12-14: 3D Brain view of the vault (renaissance/brainview.*), linked from Data (owner yes 12-16)
AREAS["trading"].append("ren_trading") # the same suite: the five words from the PC's live report, $ lines, yesterday from the PC's "yd" (night-ydtruth: balance-based, never the trade lists)
AREAS["fleet"].append("aegis_reserve")   # night-aegis-fleet 2026-12-10: AEGIS risk-reservation check (research only, not wired)
AREAS["nq"].append("hub_news")          # brain-news 2026-12-02: news reaction hub (tools/hubs/build_news.py + grade_news.py -> nq/hubs/news.json); its own line
AREAS["pc"].append("chronos")          # night-chronos 2026-12-10: the archive (tools/chronos.py, engine/chronos_hook.py, LE_HistoryGuard.cs)
AREAS["pc"].append("export_all")       # day-1221-exportall: EXPORT_ALL.bat (tools/export_all.py, engine/export_hook.py, tools/data_pull_private.py, LE_HistoryGuard bulk mode)
AREAS["pc"].append("tickrec")          # day-orderflow 2026-11-23: read-only tick recorder (engine/tickrec.py, ninjatrader/LE_TickRec.cs, OFF)
AREAS["pc"].append("wsbrain")          # day-wsbrain 2026-12-07: Wall Street pack (engine/xmkt.py), LE_DepthRec.cs + engine/depthrec.py, Market Brain brief (engine/wsbrain.py, nq/wsbrief.js)
AREAS["pc"].append("tickrec_auto_rt")   # red team 2026-11-23: no autopilot start 01:40-16:05 ET, study stopped before 02:00, an unfinished study never counts
AREAS["nq"].append("nq_live")           # day-livedash 2026-11-26: the NQ live screen (nq/live.html + livecore.js); its own line
AREAS["nq"].append("nq_home")           # night-nq-home 2026-11-27: Trading Home launcher tiles + PC Health page (nq/pchealth*); its own line
AREAS["nq"].append("nq_ready")          # day-readyboard 2026-12-01: the Ready board (nq/ready*: BLITZ + POSEIDON graduation, take-profit tally); its own line
AREAS["nq"].append("nq_playbook")       # h7-playbook 2026-12-02: "What to do when..." (nq/playbook*: 8 owner cards + the PC's one ask); its own line
AREAS["nq"].append("hub_edge")            # brain-edge 2026-12-02: the `edge` hub (tools/hubs/build_edge.py + grade_edge.py, research/edge-context-2026-12-02); its own line
AREAS["nq"].append("nq_dol")            # day-dolhub 2026-12-01: the Draws hub (nq/dol*: liquidity pool ladder, draw exits vs live, what gets hit); its own line
AREAS["nq"].append("markets1229")       # night-1228-n2-markets: slow trend on 12 markets + gold / oil by day, the import (research/markets1229, ~1 min)
AREAS["nq"].append("other_markets_battery")   # night-1217-edge-tests: the AMT / TPO / xmarket rule battery on other markets (tools/other_markets_battery.py, ~20 s)
AREAS["nq"].append("market_page")       # brain-page 2026-12-02: the Market Brain (nq/market*: 7 hubs, bias, levels ladder, How sure is it?; marketcore.js + Jarvis "what to expect")
AREAS["nq"].append("brain_live")        # brain-live 2026-12-02: Market Brain LIVE (nq/brainnow.*: range used, called levels hit, news countdown, gap; marketcore live(); tools/hubs/grade_all.py -> today_grade.json); its own line
AREAS["nq"].append("nq_today")          # f2-command 2026-12-03: the TODAY command card on the NQ home (nq/todaycore.js + todaycard.*)
AREAS["nq"].append("hub_liquidity")     # brain-liquidity 2026-12-02: Market Brain hub `liquidity` (tools/hubs/build_liquidity.py + grade, no-look-ahead); its own line
AREAS["nq"].append("hub_twins")          # brain-twins 2026-12-02: the Twins hub (tools/hubs/twins.py analog memory, no-future-trades / bars check); its own line
AREAS["nq"].append("nq_alerts")         # h7-alertlog 2026-12-02: the Alerts Center (nq/alerts*: last 50 bot notices, filter chips); its own line
AREAS["nq"].append("nq_strategies")     # day-strathub 2026-12-02: the Strategies hub (nq/strategies*: one card per strategy, live $ from the PC post, research numbers); its own line
AREAS["nq"].append("lit_setups_learn")  # day-litlearn 2026-11-26: LIT learns from live (tools/lit_setups_learn.py, --nightly --litlearn); its own line
AREAS["nq"].append("why_page")          # night-anatomy 2026-11-18: why we win / lose (tools/win_loss_anatomy.py, tools/web_public/why/); its own line
AREAS["nq"].append("learn_night")       # night-learnloop 2026-11-19: ZEUS learned (engine/zeus_learn.py) + tools/learn_night.py + metals feed + speed; its own line
AREAS["nq"].append("forward_paper")     # big-forward 2026-11-26: tools/forward_paper.py (watched leads scored on new sessions); its own line
AREAS["nq"].append("nq_nav")            # night-nq-nav 2026-11-27: shared NQ dock + PC pill (nq/nqnav.js)
AREAS["nq"].append("nq_of")             # night-nq-of 2026-11-27: the order-flow room (nq/orderflow.*)
AREAS["nq"].append("nq_week")           # day-weekreview 2026-11-27: Week in Review (nq/week.*, tools/week_review.py); its own line
AREAS["nq"].append("accounts_gauge")    # t-accounts 2026-12-25: the account gauges + the last real report (nq/accounts_gauge.*, renaissance/hqcore.js)
AREAS["nq"].append("nq_chart_pro")      # night-nq-chart 2026-11-27: chart levels / sweeps / honest age
AREAS["nq"] += ["nq_rtchart", "tickstream"]   # day-ascend-chart 2026-12-09: NQ ticks page + price truth (nq/rtchart.*, tickagg.js, pricetruth.js) + the PC tick stream (engine/tickstream.py)
AREAS["nq"] += ["nq_markets", "depthstream"]   # day-ascend-mkt 2026-12-09: Markets (nq/markets.*, mktcore.js, markets_daily.json) + POSEIDON lab (nq/poseidon-lab.*, oflab.js) + the PC book stream / markets snapshot (engine/depthstream.py, engine/marketsnap.py)
AREAS["pc"].append("depthstream")   # the same red team on the PC side
AREAS["nq"].append("hub_dayplan")       # brain-dayplan 2026-12-02: hub dayplan (tools/hubs/build_dayplan.py: London + NY day plan, walk-forward scored, no look-ahead)
AREAS["nq"].append("liquidity_draws")   # w8-liquidity 2026-12-03: tools/liquidity_draws.py (pool odds by 16:00 ET, no look-ahead, interpolated + stale-paused odds); its own line
AREAS["nq"].append("hubs_nightly")   # e5-nightly 2026-12-02: tools/hubs/nightly.py (pull + 7 hubs + grade -> scores.json + index; never touches trading)
AREAS["nq"].append("hub_gamma_build")   # day-1219-hubs: the Data hubs' builders (tools/hubs/gamma_build.py -> nq/hubs/gamma.json, twin_days_build.py -> twin_days.json)
AREAS["nq"].append("spiders_learn")     # night-1221-spiders: 4 new spiders + the calls -> log -> grade -> spider_signals.json loop
AREAS["nq"].append("crawler_build")     # owner 12-19 Scout, the crawler: tools/hubs/crawler_build.py -> nq/hubs/crawler.json (offline fixtures)
AREAS["nq"].append("scout_obsidian")    # day-1220-scout: THE OBSIDIAN replaces the honeycomb vault on hub 08 (stone, sheet, brain summary, spider schedule); SLOW browser
AREAS["nq"].append("hubs_presession")   # e5-presession 2026-12-02: tools/hubs/presession.py (cloud day plan at 01:55 / 09:25 ET from the PC chart posts; never touches trading)
AREAS["nq"].append("nq_live_trades")    # night-nq-live 2026-11-27: live trades page (nq/live.*)
AREAS["pc"].append("of_conflog")        # night-of-conflog 2026-11-27: per-trade order-flow confluence log (engine/of_conflog.py)
AREAS["pc"].append("missed_alarm")      # night-missedalarm 2026-11-27: one "not armed" line a day + ~$ size hint (engine/live_guard)
AREAS["pc"].append("atlas_armed")       # night-atlasarmed 2026-11-27: AccountB.info carries "armed" (readiness)
AREAS["nq"].append("december_plan")    # night-of-december 2026-11-27: tools/december_plan.py -> nq/december.json + docs/DECEMBER_PLAN.md
AREAS["nq"].append("of_ladder")         # night-of-ladder 2026-11-27: tools/of_ladder.py (order flow lane A gate ladder, research/evalplan/ladder.json)
AREAS["nq"].append("combo_50k")         # night-combolive 2026-11-19: ATLAS + Zlarior on ONE 50K (engine/combo50k.py, OFF) + its LiveBot parity replay
AREAS["pc"].append("learn_night")       # the same suite: the PC side (data pipe hook, status ext "zl", datafeed metals, the 15-minute report's imports)
AREAS["kalshi"].append("kalshi_adapt")  # night-kadapt 2026-11-19: the K8 weekly re-test (engine/kalshi_adapt.py, tools/kalshi_adapt.py); its own line
AREAS["money"].append("tax_ledger")   # day-batch7 2026-11-26: payouts + fees per account per month for the accountant (tools/tax_ledger.py)
AREAS["money"].append("money_ideas")   # night-moneyideas 2026-11-20: money book + Kalshi bankroll ladder (tools/money/money_book.py, kalshi_bankroll.py); its own line
AREAS["money"].append("fleet_months")  # day-fleet 2026-11-20: the whole fleet month by month to Jun 2027 (tools/money/fleet_months.py, business/fleet_plan.json); its own line
AREAS["money"].append("fleet_90day")   # day-fleet 2026-11-21: the 90-day scale plan + its 3 purchase cards (tools/money/fleet_90day.py); its own line
AREAS["pc"].append("kalshi_adapt")      # the same suite: the PC half (pc_weekly, clock_adapt.json, the ZEUS learned line)
AREAS["kalshi"].append("kalshi_k8_monday")  # night-kalshi8 2026-11-20: the $55 rule, the edge tests, the Nov 16-19 dry run (research/kalshi_k8_monday/); its own line
AREAS["kalshi"].append("kalshi_k8_dash")    # day-kalshi 2026-11-20: the K8 day dashboard (Kalshi page K8 card + Dionysus "K8 today"; node Playwright); its own line
AREAS["kalshi"].append("kalshi_k8_day")  # day-kalshi 2026-11-20: Monday rehearsal, every stop on $55, restarts, no order without key + phrase; its own line
AREAS["kalshi"] += ["dionysus_page", "dionysus_merge"]  # day-kalshi 2026-11-20: Dionysus absorbs Kalshi City + Sibyl as plain cards (node Playwright); its own line
AREAS["kalshi"].append("kalshi_cloud")  # day-kalshicloud 2026-12-10: the K8 clock bets in PAPER from a cloud session, no PC (tools/kalshi_cloud.py); its own line
AREAS["nq"].append("live_gap_proposal")  # night-litmore 2026-11-19: live vs backtest gap + the fill_audit "no record" proposal (tools/live_gap_proposal.py); its own line
AREAS["nq"] += ["nq_live_reliability", "fast_entry"]   # night-nqlive 2026-11-20: missed-trade alarms + audit fixes, poll-on-tick (OFF); own line
AREAS["nq"] += ["faults"]; AREAS["pc"] += ["faults"]   # night-faults 2026-11-23: fault injection (feed file, order file, state files, lanes, disk, internet)
AREAS["pc"] += ["nq_live_reliability", "account_b_min_room"]   # the same suite (fast alarm, autoupdate flat, datafeed gaps) + ATLAS min_room CLI
AREAS["nq"].append("fill_cost")          # night-atlasfills 2026-11-20: "real slippage so far" per bot (tools/fill_cost.py + learn_night card)
AREAS["nq"].append("market_learn")       # day-marketlearn 2026-11-24: shared Market Learn (engine/market_learn.py, tools/market_learn_weekly.py); its own line
AREAS["nq"].append("batch5")             # day-batch5 2026-11-26: health bands + forecast shape
AREAS["nq"].append("paper_desk")          # night-1228 2026-12-28: THE PAPER DESK (tools/paper_desk.py, research/paper_desk/): every frozen paper rule, one table; its own line
AREAS["nq"].append("ideamill")            # day-ideamill 2026-11-25: the idea mill (tools/ideamill.py, research/ideamill/grammar.py)
AREAS["nq"].append("nq_speed")            # night-nq-speed 2026-11-27: nq/nqfeed.js, the shared PC feed loader (one fetch, cache, cross-tab)
AREAS["nq"].append("goals_model"); AREAS["trading"].append("goals_model")   # night-nq-main 2026-11-27: ONE goals model (nq/goals_model.js)
AREAS["nq"].append("nq_plan")   # night-nq-main 2026-11-27: the battle plan + alert history (nq/plancore.js, plan.js)
AREAS["nq"].append("nq_brief")   # night-nq-main 2026-11-27: BRIEF ME (nq/briefcore.js, briefme.js) + SUNLIGHT MODE (nq/sun.css)
AREAS["nq"].append("nq_december")   # night-nq-main 2026-11-27: the December card (nq/decore.js, december.js; nq/december.json from tools/december_plan.py)
AREAS["nq"].append("nq_tour")   # night-nq-main 2026-11-27: the first-visit tour (nq/tour.js)
AREAS["nq"].append("nq_qa2")   # night-nq-main 2026-11-27: QA second sweep (dock row, London now, half-day sentence, replay fold, pillar Ready)
AREAS["nq"].append("nq_appqa2")   # day-appqa2 2026-12-01: the fast post (no accounts[]) -> Rapid / 25K #2 numbers, trading day, journal dedupe, chart fills
AREAS["nq"].append("nq_ports")   # day-nqports 2026-11-27: market ports (tools/nq_ports.py -> nq/ports.json; nq/portscore.js, ports.js)
AREAS["nq"].append("nq_story")   # day-nqports 2026-11-27: TODAY'S STORY (nq/storycore.js, story.js, story.html + the hero line)
AREAS["nq"].append("atlas2")              # day-atlas2 2026-11-26: ATLAS v2 at real fills (research/atlas2/atlas2.py: switch, fixed scoring, gate)
AREAS["nq"].append("atlas_exec"); AREAS["pc"].append("atlas_exec")   # big-atlasfill 2026-11-26: ATLAS fast lane (engine/atlas_exec.py, OFF, Sim only)
# night-webpush 2026-11-19: Olympus phone notifications from the PC (engine/push.py: own key, relay intake, phone first / ntfy backup;
# docs/NOTIFICATIONS.md); the browser half (the card, the button, push-sw.js) runs with the jarvis suites
AREAS["pc"] += ["push", "webpush"]
AREAS["jarvis"].insert(AREAS["jarvis"].index("jarvis_classic"), "jarvis_push")
# night-fitperf 2026-11-19: edge to edge on the iPhone Home Screen app (dock, app frames, host badge, phantom keyboard) + the start memo; its own line
AREAS["jarvis"].append("fit_edge")
AREAS["pc"].append("trade_alerts")    # night-tradealerts 2026-11-20: entry + exit alerts on every account route (tests/test_trade_alerts.py); its own line
AREAS["board"].append("phone_fit")    # night-tradealerts 2026-11-20: ZEUS / MFFU / Trading / Board at 390 + 430 px with the iPhone safe areas (browser); its own line
AREAS["board"].append("steps_page")   # night-ownersteps 2026-11-20: hub/steps.html "Your steps" (browser part under the lock); its own line
AREAS["olympus"].append("home_fx")          # night-effects 2026-11-20: the living hero on the Gate + Doors (tests/test_home_fx.py)
AREAS["olympus"].append("supercore")        # day-supercore 2026-12-03: the Home's opening film (olympus/supercore.js, tests/test_supercore.py)
AREAS["olympus"].append("btn3d")            # night-fx3d 2026-12-07: the global 3D buttons / cards / ambient layer (olympus/btn3d.js, tests/test_btn3d.py)
AREAS["nq"].append("nqdeep")                # night-nqdash2 2026-11-20: Trading deep dive / MFFU payout ranges / NQ news week
AREAS["money"].append("business_taxes")
AREAS["money"].append("account_rules")   # day-taxes 2026-11-20: bot constants = research/lit/mffu_rules.json (docs/ACCOUNT_RULES.md)   # day-taxes 2026-11-20: Taxes page + keep-the-most waterfall (tools/money/keep_most.py)
AREAS["board"].append("owner_manual")  # day-manual 2026-11-20: hub/manual.html + docs/OWNER_MANUAL.md (browser part under the lock); its own line
AREAS["olympus"].append("nav_search")     # day-manual NAV 2026-11-20: 67 plain phrasings -> the right place first (olympus/gate-catalog.js findAll); node only
AREAS["board"].append("nav_pages")       # day-manual NAV 2026-11-20: hub help/steps/manual/zeus/doors: Home first, the OLYMPUS look, 390 px (browser part under the lock)
AREAS["agency"].append("web_hub")         # day-web-hub 2026-11-20: the Website Business HQ on agency/index.html (browser part under the lock)
AREAS["pc"].append("land_branch")       # 2026-11-20: the lead's landing tool (tools/land_branch.py: preview, merge, known conflicts, fix-ups, plan); its own line
AREAS["olympus"].append("node_suites")    # day-quality 2026-11-20: the 29 tests/*.mjs no Python suite ran (tests/test_node_suites.py), by part
AREAS["cities"].append("node_suites")
AREAS["pc"].append("site_checks")         # day-quality 2026-11-20: tools/site_checks.py (Kalshi cache = css/js ?v, worker tags, launcher drift, generated gap) + self_heal 'site'
AREAS["olympus"].append("site_checks")
AREAS["pc"].append("run_area_fast")       # day-quality round 2: --changed mapper (tests/suite_map.py), parallel lanes, the per-suite browser lock
AREAS["privacy"].append("status_sign")   # day-security 2026-11-20: signed status posts + no future-dated post (tests/test_status_sign.py); its own line
AREAS["board"].append("status_sign")
AREAS["pc"] += ["status_sign", "pc_report_sign", "push_pairing", "datafeed_sign", "nqbars_sign"]   # day-security2 2026-11-20: W3 W4 W6 W7; its own line
AREAS["privacy"] += ["pc_report_sign", "push_pairing", "datafeed_sign", "nqbars_sign"]
AREAS["nq"].append("nqbars_sign")
AREAS["pc"].append("autoupdate_paths")   # updategate 2026-11-20: site-only updates never restart the bot, import check, crash-loop rollback; its own line
AREAS["pc"].append("pc_watch")            # day-quality round 3: the cloud PC watch (.github/workflows/pc-watch.yml, docs/PC_WATCH.md)
AREAS["nq"].append("data_health")      # day-brief 2026-11-20: data health + the ES feed (MES with MNQ) in the live engine
AREAS["olympus"].append("perf_sweep")      # day-quality Olympus v2: tools/perf_sweep.py (phone sweep + offline pass, budgets tools/perf_budgets.json)
AREAS["privacy"].append("scrub_cache")      # day-quality 2026-11-20: site_privacy.scrub's clean-file cache (warm build 67 s -> 29 s)
AREAS["olympus"].append("offline_apps")    # day-quality Olympus v2: every visible app opens offline after one visit (browser)
AREAS["olympus"].append("sw_pages")        # 12-18: the site worker opens every page newest first (owner saw a stale unstyled Home)
for _a in ("pc", "nq"):                   # wf-atlas-start 2026-11-20: ATLAS without a start day = a plain problem + push, never a TypeError
    if "account_b_start" not in AREAS[_a]:
        AREAS[_a].append("account_b_start")
# suites too long for one budget run BY PARTS, each its own row and budget (night team D 2026-11-16: the whole kit walk, every app +
# power + tiers + more in one browser, is the longest browser suite); a part is "<suite>:<label>" = python -m tests.test_<suite> <args>
PARTS = {"olympus_kit": [("a", ["datacity", "mind", "tree"]), ("b", ["oracle", "odeon", "fates"]), ("c", ["hermes", "prometheus", "tyche"]),
                         ("power", ["power", "tiers"]), ("more", ["more"])]}
PARTS["combo_50k"] = [("sep", ["--seg", "2026-09-02"]), ("oct", ["--seg", "2026-10-02", "--scenario"])]   # night-combolive: one eval segment each
AREAS["nq"] += ["combo_25k", "combo25_rt"]   # day-combo25 2026-11-23 + red team: ATLAS + Zlarior on the 25K #2 (OFF), parity replay, switch writer, keep-alive lane
AREAS["nq"].append("time_size")   # day-sbhalf 2026-11-25: ATLAS x0.5 outside SB hours on the Builder eval combo lanes (OFF)
AREAS["nq"] += ["alloc_cards", "lit25_replay"]   # day-alloc 2026-11-26: card 2 (lit25 --on phrase) + card 3 (atlas_from_et) + the lit25 Sim replay
PARTS["combo_25k"] = [("sep", ["--seg", "2026-09-02"]), ("oct", ["--seg", "2026-10-02"])]   # day-combo25: one eval segment each
AREAS["fleet"].append("rapid_launch")       # day-rapid 2026-11-20: Rapid EOD 25K launch check (tools/money/rapid25_launch.py)
AREAS["fleet"] += ["rapid_blitz", "rapid_blitz_rt"]     # day-rapidsize 2026-11-23 + red team: BLITZ on the Rapid EOD 25K eval (OFF until --blitz on + phrase)
AREAS["fleet"].append("find_money_rapidpass")   # find-money 2026-12-02: a Rapid eval trades on to MFFU's 30% best-day pass line
AREAS["nq"].append("blitz_learn")      # day-blitz150 2026-11-24: BLITZ learns from its mistakes (research/blitz/learn.py; research + reporting only)
AREAS["nq"].append("blitz_learn_rt")   # red team 2026-11-23: a BLITZ fix needs >= 10 removed fresh trades (no pass on 3)
for _a in ("fleet", "pc"):                  # fix-trade 2026-11-21: an added Rapid / account armed by Start trading's phrase (engine/go.py)
    if "rapid_arm" not in AREAS[_a]:
        AREAS[_a].append("rapid_arm")
SLOW = {"olympus_shell", "fit_edge", "jarvis_hub", "phone_e2e", "olympus_kit", "olympus_themes", "olympus_render", "zenith_mode", "ui_polish", "datacity", "jarvis_home"}
# find-tests 2026-12-02: the whole routed-second-strategy check ran > 50 min in one row (its part a alone replays lit_live --days --bot);
# by parts: a (route off + the lit_live day-end / LiveBot replay, ~9 min), b1 / b2 (the 7 EMA days, 3-5 min a day), c (MACD / S/R days),
# de (a failing second strategy + restart)
PARTS["second_route"] = [(k, [f"--part={k}"]) for k in ("a", "b1", "b2", "c", "de")]
AREAS["nq"].append("second_route")      # ATLAS's routed entries / exits through the PC bot: in the nq landing, by parts
SLOW.add("second_route")
SLOW.add("jarvis_answers")   # night-jarvis 2026-12-13: 189 questions on two pages in a browser (~6 min)
SLOW.add("no_gold")   # day-1219-gold: every reachable page twice in a browser
SLOW.add("lit_live")   # night-reds 2026-11-22: the whole replay (9,923 intraday polls) takes ~15-25 min, so 900 s cut it off as "93 failed"; alone it is OK
BUDGETS = {"lit25_replay": 2400}   # f2-pcreds 2026-12-03: suites that need their own floor (seconds), whatever --budget is: the lit25 Sim replay needs ~2,400 s (red-team diagnosis 2026-12-03; 900 s cut it off)


def budget_for(n: str, base: float) -> float:
    """the time budget of suite n: base (x3 for the slow browser suites), never under its own floor in BUDGETS"""
    return max(base * (3 if n in SLOW else 1), BUDGETS.get(n, 0))


AREAS["agency"].append("web_audit")         # day-web-audit 2026-11-20: tools/site_audit.py (prospect phone audit -> agency/audit/)


AREAS["pc"].append("atlas_miss")         # day-atlasmiss 2026-11-27: B's silent skips get a reason, the stuck-record self-heal, status "ab"; its own line
AREAS["pc"].append("moneyaudit_bot")     # day-moneyaudit 2026-11-27: every ATLAS lane in the feed / day folders / trade_watch; its own line
AREAS["pc"].append("nt_state_save")      # red team #47 2026-11-27: the NinjaTrader state save fsync + .bak + skip-unchanged; its own line
AREAS["pc"].append("atlas_e4")           # night-1215 atlase4: ATLAS E4 protected late entry (built OFF), flag OFF = pre-E4 replay; its own line
AREAS["pc"].append("atlas_fills_cap")    # night-1215 atlase4: tools/atlas_fills.units() caps a unit's loss at its stop; its own line
AREAS["pc"].append("pchealth_df")        # day-quick2 2026-11-28: PC health shows the data channel (df) + ATLAS funded record (ab); its own line
# Retired suites (lead 2026-11-23): never run by an area, always NAMED with the reason (never a silent skip)
RETIRED = {"live_dryrun": "the retired 'engine' model (live_model.json runs LIT): LIT's live loop = backtest is tests.test_lit_live"}


# find-tests 2026-12-02: a cloud box without the PC's packages turned 5 suites red that were fine (holidays, live_board,
# eval_lifecycle: fastapi; poll_speed: psutil + matplotlib; the Python browser suites: playwright). Say so up front, so a red
# row from a missing package is never read as a bot bug. Nothing is skipped: the suites still run and still fail.
NEEDED = (("fastapi", "requirements.txt (engine/pcdash_api: holidays, live_board, eval_lifecycle, ...)"),
          ("psutil", "requirements.txt (the background worker's nice / priority: poll_speed)"),
          ("numba", "pip install numba (not in requirements.txt; the fast scalp kernels: the ATLAS funded switches, the scalp suites)"),
          ("matplotlib", "the trade pictures (engine/trade_chart: poll_speed, chart suites)"),
          ("playwright", "the Python browser suites (pip install playwright==<the node playwright's version>)"))


def missing_modules() -> list:
    import importlib.util
    out = []
    for mod, why in NEEDED:
        try:
            if importlib.util.find_spec(mod) is None:
                out.append((mod, why))
        except (ImportError, ValueError):
            out.append((mod, why))
    return out


REST_NOT = {"win_scripts": "it starts the PC's Windows scripts: never run on a cloud box (CLAUDE.md)"}


def rest_suites() -> list:
    """`run_area.py rest`: every tests/test_*.py that no area names (267 on 2026-12-26), so a suite can go red without anyone seeing
    it only until the next `rest` run. Read from the folder: a new suite is in it the day it is written. Not part of `all`."""
    named = {n.split(":")[0] for v in AREAS.values() for n in v}
    have = {f[5:-3] for f in os.listdir(os.path.join(ROOT, "tests")) if f.startswith("test_") and f.endswith(".py")}
    return sorted(have - named - set(RETIRED) - set(REST_NOT))


def suites_for(area: str) -> list:
    if area == "rest":
        return rest_suites()
    names = []
    for a in (AREAS if area == "all" else [area]):
        for n in AREAS[a]:
            if n not in names:
                names.append(n)
    out = [n for n in names if os.path.isfile(os.path.join(ROOT, "tests", f"test_{n}.py")) and n not in RETIRED]
    if area == "all":
        out.sort(key=lambda n: (n in SLOW,))                     # stable: the fast ones first, the slow browser ones last
    return out


def load1() -> float:
    try:
        return os.getloadavg()[0]
    except OSError:
        return 0.0


def gate(limit: float, wait: float) -> str:
    """'' = went through calm, 'loaded' = waited the whole time and goes on, 'wait Ns' = waited then calm"""
    if limit <= 0 or load1() < limit:
        return ""
    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(5)
        if load1() < limit:
            return f"waited {time.time() - t0:.0f}s"
    return "loaded"


def count(text: str):
    ok = len(re.findall(r"^\[PASS\]", text, re.M))
    bad = len(re.findall(r"^\[FAIL\]", text, re.M))
    if not ok and not bad:                                         # another style of report: "NN passed", "NN/MM", "ALL PASS"
        m = re.findall(r"(\d+)\s*/\s*(\d+)(?:\s+(?:passed|checks|PASS|ALL PASS))?", text)
        if m:
            a, b = m[-1]
            ok, bad = int(a), max(0, int(b) - int(a))
        else:
            m = re.findall(r"(\d+) passed(?:, (\d+) failed)?", text)
            if m:
                ok, bad = int(m[-1][0]), int(m[-1][1] or 0)
    return ok, bad


def run_one(name: str, budget: float, env: dict, args=()) -> dict:
    t0 = time.time()
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-m", f"tests.test_{name.split(':')[0]}", *args], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, errors="replace", start_new_session=True)
    state = ""
    try:
        out, _ = p.communicate(timeout=budget)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGTERM)                       # only the group this runner started
        except OSError:
            pass
        try:
            out, _ = p.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
            out, _ = p.communicate()
        state = "TIMEOUT"
    secs = time.time() - t0
    ok, bad = count(out or "")
    if not state:
        if p.returncode == 77 or "SKIP: machine too loaded" in (out or ""):
            state = "SKIP (machine too loaded)"
        elif p.returncode == 0:
            state = "PASS"
        else:
            state = "FAIL"
    return {"suite": name, "passed": ok, "failed": bad, "seconds": round(secs, 1), "state": state, "exit": p.returncode,
            "tail": "\n".join((out or "").strip().splitlines()[-12:]), "fails": [ln[:240] for ln in (out or "").splitlines() if ln.startswith("[FAIL]")][:8]}


def run_all(names: list, a, env: dict, jobs: int) -> list:
    """Plain suites on `jobs` workers; browser suites (tests/suite_map.is_browser) one at a time in their own lane, each under the
    browser lock (taken per suite, so other helpers' browser runs interleave; an outer flock of this process tree is recognised).
    The load gate applies to the browser lane only. Rows come back in the area's order."""
    import threading
    from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import browser_lock
    import suite_map
    tasks = []                                            # (index, suite, part name, args, browser)
    for n in names:
        br = suite_map.is_browser(n)
        for label, args in PARTS.get(n, [("", [])]):
            tasks.append((len(tasks), n, f"{n}:{label}" if label else n, args, br))
    out = [None] * len(tasks)
    say = threading.Lock()

    def report(i, r):
        out[i] = r
        with say:
            print(f"  {r['suite']}: {r['state']} {r['passed']} ok / {r['failed']} bad in {r['seconds']}s"
                  + (f" ({r['note']})" if r.get("note") else ""), flush=True)
            for f in r["fails"][:3]:
                print("     " + f, flush=True)

    def plain(t):
        i, n, nm, args, _br = t
        report(i, run_one(nm, budget_for(n, a.budget), env, args))

    def browser_lane(ts):
        for i, n, nm, args, _br in ts:
            g = gate(a.gate, a.gate_wait)
            if g == "loaded" and a.strict:
                report(i, {"suite": nm, "passed": 0, "failed": 0, "seconds": 0, "state": "SKIP (machine too loaded)", "exit": None, "tail": "", "fails": []})
                continue
            try:
                if a.no_lock:
                    r = run_one(nm, budget_for(n, a.budget), env, args)
                    how = "off"
                else:
                    t0 = time.time()
                    with browser_lock.hold(a.lock, a.lock_wait) as how:
                        waited = time.time() - t0
                        r = run_one(nm, budget_for(n, a.budget), env, args)
                    if waited >= 5:
                        g = (g + "; " if g else "") + f"lock wait {waited:.0f}s"
            except TimeoutError as e:
                r = {"suite": nm, "passed": 0, "failed": 0, "seconds": 0, "state": "SKIP (browser lock busy)", "exit": None, "tail": str(e), "fails": []}
            if g:
                r["note"] = "ran loaded" if g == "loaded" else g
            report(i, r)

    br_tasks = [t for t in tasks if t[4]]
    pl_tasks = longest_first([t for t in tasks if not t[4]])
    lane = threading.Thread(target=browser_lane, args=(br_tasks,), daemon=True)
    lane.start()
    if jobs <= 1:
        for t in pl_tasks:
            plain(t)
    else:
        with ThreadPoolExecutor(max_workers=jobs) as ex:
            list(ex.map(plain, pl_tasks))
    lane.join()
    return [r for r in out if r is not None]


TIMES_FILE = os.path.join(ROOT, "tests", "suite_times.json")


def known_seconds() -> dict:
    """suite (or suite:part) -> seconds of its last good run: tests/suite_times.json (committed seed), then every
    scratch/results/*.json on this machine, newest wins. Used ONLY to order the plain lane (h8-testspeed 2026-12-02)."""
    secs = {}
    try:
        secs.update(json.load(open(TIMES_FILE, encoding="utf-8")).get("seconds", {}))
    except (OSError, ValueError):
        pass
    res = os.path.join(ROOT, "scratch", "results")
    try:
        files = sorted((f for f in os.listdir(res) if f.endswith(".json")), key=lambda f: os.path.getmtime(os.path.join(res, f)))
    except OSError:
        files = []
    for f in files:
        try:
            for r in json.load(open(os.path.join(res, f), encoding="utf-8")).get("rows", []):
                if r.get("state") == "PASS" and r.get("seconds"):
                    secs[r["suite"]] = float(r["seconds"])
        except (OSError, ValueError, AttributeError):
            continue
    return secs


def longest_first(tasks: list) -> list:
    """Plain tasks longest known time first (LPT): a 10-minute suite that starts last no longer runs alone at the end while
    the other workers sit idle. Unknown suites count as 30 s; ties keep the area's order. Same suites, same checks, only the order."""
    secs = known_seconds()
    return sorted(tasks, key=lambda t: (-secs.get(t[2], secs.get(t[1], 30.0)), t[0]))


def table(rows: list) -> str:
    w = max([len(r["suite"]) for r in rows] + [5])
    lines = [f"| {'suite':<{w}} | passed | failed | seconds | state |", f"|{'-' * (w + 2)}|-------:|-------:|--------:|-------|"]
    for r in rows:
        lines.append(f"| {r['suite']:<{w}} | {r['passed']:>6} | {r['failed']:>6} | {r['seconds']:>7} | {r['state']}{(' (' + r['note'] + ')') if r.get('note') else ''} |")
    tot = sum(r["seconds"] for r in rows)
    lines.append(f"| {'TOTAL':<{w}} | {sum(r['passed'] for r in rows):>6} | {sum(r['failed'] for r in rows):>6} | {tot:>7.0f} | "
                 f"{sum(1 for r in rows if r['state'] == 'PASS')}/{len(rows)} suites pass |")
    return "\n".join(lines)
AREAS["board"].append("payready"); AREAS["trading"] += ["payready", "nq_desk", "trading_merged", "alert_audit"]   # nqdash3 2026-11-20: payout readiness, the NQ desk, the merged Odeon / Why cards, the alert audit; its own line
AREAS["trading"] += ["nq_goals", "nq_brain"]   # day-nqdash3 v4 2026-11-20: the NQ money goals strip, the numbers card, the 3D price landscape (tools/web_public/nq/nqgoals.js, nqland.js)
AREAS["pc"].append("alert_audit"); AREAS["pc"].append("ntfy_budget")   # 2026-11-20 ntfy cap: tools/pc_report.py ext_hash + ntfy_quota
AREAS["pc"].append("fastpost")              # day-fastpost 2026-11-30: event posts + the RTH cadence (tools/pc_report.py --tick)
AREAS["trading"].append("truth_check"); AREAS["board"].append("truth_check")   # Olympus 2 data truth (tools/truth_check.py, age.js), offline
AREAS["nq"].append("premarket_brief")       # day-brief 2026-11-20: nq/brief.json contract + pre-registered bias (tools/premarket_brief.py)
AREAS["money"].append("week_more")          # day-brief 2026-11-20: weekly review round 2 (twins, best/worst, K8, calendar, weekend)
AREAS["privacy"].append("cross_site")   # day-security 2026-11-20: the bot server refuses POSTs from other web sites (engine/cross_site.py)
AREAS["pc"].append("cross_site")
AREAS["pc"].append("redteam2_live")       # day-redteam2 2026-11-20: half-day halt alarm + TRADE HAS NO STOP alarm (engine/fast_alarm.py)
AREAS["pc"].append("alert_bus")         # day-alerts 2026-11-21: engine/alert_bus.py (Telegram / Discord first, ntfy + Web Push fallbacks)
AREAS["pc"].append("noleak")           # day-noleak 2026-11-26: only the owner's PC posts to the real phone channels (engine/pc_identity.py)
AREAS["privacy"].append("noleak")
AREAS["board"].append("noleak")
AREAS["pc"].append("noleak_rt"); AREAS["privacy"].append("noleak_rt")   # red team 2026-11-26: the real PC never goes dark (fail-open on Windows)
AREAS["pc"].append("guard2")           # day-guard2 2026-11-26: risk-distance alarms, signed status feed + key rotation, /today
AREAS["board"].append("guard2")
AREAS["privacy"].append("guard2")
AREAS["pc"].append("alert_drill")       # day-alerts 2026-11-21: end-to-end alert drill (telegram / ntfy / off set-ups)
AREAS["pc"].append("alerts_box")        # alerts-phone 2026-11-21: /alerts/ = ALERTS_SETUP Telegram from the phone (engine/alerts_box.py); its own line
AREAS["pc"].append("alerts_start_code")   # day-security3 2026-11-21: the /alerts/ page's one-time START code; its own line
AREAS["pc"].append("alert_map")         # night-notify 2026-11-22: every critical event has a zero-setup phone route (engine/alert_map.py), digest, de-dup
AREAS["pc"].append("alert_proof")       # night-alertproof 2026-11-23: every critical alert reaches the phone with zero setup, once per channel
AREAS["pc"].append("alertproof_rt")     # red team 2026-11-23: the readiness 'told' de-dupe never swallows a new clock episode
AREAS["pc"].append("payout_autopilot")   # night-payout 2026-11-22: payout ready after the close, the Builder #5 guard, the Rapid $10k day, TRADE_HOME P
AREAS["pc"].append("payout_card")   # h2-payoutcard 2026-12-02: ATLAS funded payout from NinjaTrader's cash, one alert + one Decide card
AREAS["pc"].append("pass_protocol")   # h2-passprotocol 2026-12-02: eval pass protocol, the passed-eval guard, business/pass.html (browser part)
AREAS["pc"].append("nt_recon")   # h2-reconcile 2026-12-02: nightly NinjaTrader-vs-bot reconciliation (snapshot before the roll, one alert > $5, 30 days)
AREAS["pc"].append("payfirst")           # night-payfirst 2026-11-23: ATLAS's first payout at MFFU's minimum (owner), then the normal plan
AREAS["pc"].append("payout_rt")         # red team 2026-11-23: the #5 guard per funded account, the count per account, #4 checks MFFU
AREAS["pc"].append("rapid50k_onboard")   # night-r50k 2026-11-23: buy the Rapid EOD 50K -> one tap, slot rapid2, keep-alive key rapid2, $165
AREAS["pc"].append("rules_watch")         # night-rulewatch 2026-11-23: MFFU help pages vs mffu_rules.json, daily, alert on a real change
AREAS["pc"].append("fleet_mgr")           # night-fleetmgr 2026-11-23: one alert per account change with the next money move (advice only), the Fleet line
AREAS["pc"].append("daily_brief")         # night-brief 2026-11-23: ONE 07:30 brief (<= 8 lines) + ONE evening message (digest merged)
AREAS["pc"].append("package_b")         # audit 2026-11-22 package B: every critical alarm reaches the phone
AREAS["pc"].append("notify_rt")         # red team 2026-11-23: no hourly update-alert storm, subscribe reminder, never blocks, ALERTS_OFF
AREAS["privacy"] += ["alerts_start_code", "cross_site"]
AREAS["nq"].append("redteam2_live")
AREAS["pc"].append("redteam2_wires")      # day-redteam2 2026-11-20: L2 rapid._other_names covers the extra accounts
AREAS["agency"].append("web_research")   # day-web-research 2026-11-20: the website-business research (RESEARCH.md, writeup, offers.json); its own line
AREAS["agency"].append("web_demos")      # day-web-demos 2026-11-20: the 4 sellable 3D website demos + gallery (tools/web_public/agency/demos/); its own line
AREAS["olympus"].append("site_refresh")   # day-archive 2026-11-20: tools/site_refresh.py, the CRONOS-era builders at site-build time (never fatal); its own line
AREAS["olympus"].append("nqfx")           # day-arenas 2026-11-20: the NQ dashboard effects kit (olympus/nqfx.js, nqvault3d.js, nqfx-lab.html); its own line


AREAS["agency"].append("web_leads")  # day-web-leads 2026-11-20: OpenStreetMap lead finder + agency/leads/ phone list (tools/web_leads.py); its own line


AREAS["agency"].append("web_showcase")   # day-web 2026-11-20: the owner's agency website (tools/web_public/agency/showcase/)
AREAS["zenith"].append("zenith_settle")  # day-arenas 2026-11-20: Home start-up without jumps (zenith_settle.js, home.json first, the NQ strip slot)
AREAS["olympus"].append("dashfx")        # day-arenas 2026-11-20: the dashboard FX layer (olympus/dashfx.js + dashfx.css, dashfx-lab.html); its own line
AREAS["cities"].append("brain_hub")       # day-brain4 2026-11-22: the giant research brain (cities/brain.html); its own line
AREAS["cities"].append("mind_brain")      # day-mind 2026-11-23: the 3D Strategy Brain (cities/mind/: a lobe per strategy, step chains, trade timelines)
AREAS["cities"].append("pillars")         # day-pillars 2026-11-24: the FOUR PILLARS page (pillars/), the Brain regroup, the Hub filter
AREAS["nq"].append("pillars")             # day-pillars 2026-11-24: the NQ page strip + header link
AREAS["nq"].append("brain_app")           # day-brain-app 2026-11-24: THE BRAIN (brain/: 6 regions, next trade, 3D chart, thinking, learning, today $)
AREAS["nq"].append("brain_learned")       # big-learnview 2026-11-26: brain/learned.html (What the bots learned: lessons, tests next, ideas on trial)
AREAS["nq"].append("nq_brain_mind")       # night-nq-brain 2026-11-27: the NQ Brain mind layer (nq/brainmind.js: thinking now, setup pipeline, ideas on trial, ...)
AREAS["nq"].append("replay")                # night 2026-11-27: the NQ Replay Theater (nq/replay.html + tools/build_replay.py)
AREAS["nq"].append("nq_replay")             # day-replay 2026-12-02: the "Your real trades" card (nq/replaytrades.js + replaycore.js): every account's $ + the what-if
AREAS["nq"].append("setup_score")         # big-setupscore 2026-11-26: engine/setup_score.py (LIT "similar setups" line, display only)
AREAS["pc"].append("tickrec_tiny")        # day-pillars 2026-11-24: engine.tickrec.tiny / write_tiny (the order-flow pillar line)
AREAS["pc"].append("ofready")             # day-ofready 2026-11-24: engine/ofsum.py day summaries + research/orderflow/of_battery.py (synthetic only)
AREAS["pc"].append("oflearn")             # day-oflearn 2026-11-26: DESIGN3 v3 features + nightly learner, proven on of_sim planted ticks (synthetic only, ~5 min)
AREAS["pc"].append("of_send")             # day-ofmax 2026-11-26: the owner's one order-flow line, rehearsed end to end (fake ntfy)
AREAS["pc"].append("of_asks")             # night-of-asks 2026-11-27: one order-flow ask a night across cloud sessions; the PC skips duplicates
AREAS["pc"].append("of_backfill")         # night-of-backfill 2026-11-27: the order-flow year by ntfy's own count (fake ntfy + fake git)
AREAS["pc"].append("of_gitpush")          # wave-ofgit 2026-12-02: the order-flow year by git (branch of-store, fake remote)
AREAS["pc"].append("of_drivestack")       # night-of 2026-12-07: POSEIDON drive-stack rule + PC nightly verdict ("ods" core) + transport diagnosis
AREAS["pc"].append("of_cands")            # day-ofstrat 2026-12-07: the PC's nightly order-flow strategy test (of2 candidates + TRIDENT, "ods" -> "c")
AREAS["pc"].append("of_cont")             # day-ofcont 2026-12-09: the order-flow CONTINUATION pack (6 rules + price-only twins) + PC nightly ("ods" -> "k")
AREAS["pc"].append("of_edge")             # wave1211 of-edge 2026-12-10: order flow at LIT / ATLAS backtest entries + 6 HC / DF variants, PC nightly (ext "ofe")
AREAS["pc"].append("of_hunt")             # night-ofhunt 2026-12-14: 6 practitioner order-flow / footprint rules + price twins, PC nightly (ext "ofh")
AREAS["pc"].append("of_new")              # night-1215-ofnew: 4 order-flow SKIP rules on the frozen LIT / ATLAS ledger, PC nightly (ext "ofn")
AREAS["pc"].append("of_flow")             # day-1215-flow: 8 taught order-flow / footprint setups (scale-out) + price twins, PC nightly (ext "ofw")
AREAS["pc"].append("dom_detect")          # day-1215-flow: DOM detectors (iceberg reload, pull / stack, spoof) on the LE_DepthRec format, synthetic
AREAS["pc"].append("of_strat")            # day-ofstrat 2026-12-07: TRIDENT rules on synthetic tick days (SPEC.md, paper, OFF)
AREAS["pc"].append("of_lastcall")         # day-335-ofyear 2026-12-01: standing order + last call before ntfy's reset, OFP2, cloud harvest
AREAS["pc"].append("of_paper")            # day-oflearn 2026-11-26: the Order Flow pillar PAPER bot (engine/of_paper.py; synthetic live CSVs, ~4 min)
AREAS["pc"].append("of_paper_rt")   # red team 2026-11-26: the paper child BELOW_NORMAL
AREAS["pc"].append("of_paper_e5")   # night-of-paperv2 2026-11-27: the E5 second fill (DESIGN_paper_v2.md)
AREAS["pc"].append("of_lane")             # night-of-lane 2026-11-27: the order-flow LANE on Sim101, OFF (engine/of_lane.py; fake NinjaTrader, ~6 min)
AREAS["pc"].append("livefp")             # day-livefp 2026-11-27: GET /api/live/footprint (private), the BELOW_NORMAL builder
AREAS["pc"].append("livefp_rt")          # red team #44: replaced file restarts, a stuck child is killed, data/livefp/ ignored
AREAS["pc"].append("of_lane_ready")       # night-of-lane-ready 2026-11-27: /oflane Telegram, the 09:20 runner, Sim102 -> Sim101 fallback, the card (fake TG / NT, ~5 s)
AREAS["pc"].append("blitz_paper")          # day-blitzready 2026-11-27: the BLITZ paper lane (never an order), paper = backtest, the kick, p4 BLITZ = paper (~30 s)
AREAS["pc"].append("blitz_paper_rt")   # red team #40: one BLITZ paper runner (OS lock), nothing that can trade is imported
AREAS["pc"].append("of_lane_ready_rt")    # red team #34 2026-11-27: one runner (OS lock), no start from 16:00, never a real account, /oflane owner-only, Sim101 only when free (~10 s)
AREAS["pc"].append("oflane_kill")         # day-oflane-kill 2026-11-30: PAUSE + phone FLATTEN reach the POSEIDON Sim lane
AREAS["pc"].append("blitz_lane")           # day-blitz-sim 2026-12-01: BLITZ Sim practice lane (Sim only) + graduation tracker (fake NinjaTrader)
AREAS["pc"].append("killdrill_gaps")      # team-killdrill 2026-11-28: the 2 emergency-path gaps (now closed)
AREAS["pc"].append("hygiene")             # day-hygiene 2026-11-28: test-written result files never ship; POSEIDON oos runs nightly
AREAS["pc"].append("of_dryrun")            # day-ofready2 2026-11-27: the Monday DRY RUN on replayed REAL days (fake NT + Telegram, ~9 min; SKIP without data/pc_days)
AREAS["pc"].append("answerfix")           # day-answerfix 2026-11-28: the ntfy day cap kept for the status (backfill reserve), the data channel health in the core
AREAS["pc"].append("oflane_privacy_rt")   # red team #38: no account name / id in the lane refusal words
AREAS["pc"].append("of_monfix")           # night-of-monfix 2026-11-27: lane A prior day = last RTH file; Sunday evening joins the overnight
AREAS["pc"].append("of_daycap")            # night-of-daycap 2026-11-27: the lane's max_per_day entry cap (default 1 = the tested first-of-day book; ~4 min)
AREAS["pc"].append("of_grad")             # day-of-ready 2026-12-01: POSEIDON graduation (engine/of_grad, tools/of_graduate, ck.og; ~2 s)
AREAS["nq"].append("of_grad")             # the same suite: the cloud tracker + the Decide card
AREAS["pc"].append("payout_engine")       # big-payout 2026-11-26: read-only payout planner, /today, the Money tile
AREAS["pc"].append("today_merge_rt")   # red team 2026-11-26: one /today (guard2 + big-payout), key line last
AREAS["pc"].append("ofreal")              # big-ofreal 2026-11-26: tools/of_realday_verdict.py + tools/build_of_room.py (sim pulled days, ~1 min)
AREAS["pc"].append("ofpipe")              # big-ofpipe 2026-11-26: OF paper state PC -> cloud (ext "ofp" + the of answer) + oflive.setup_of
AREAS["cities"].append("research_hub2")   # night-hub2 2026-11-22: the Research Hub (cities/hub.html, data tools/build_research_hub.py); its own line
AREAS["cities"].append("strategy_lab")    # day-mind 2026-11-23: Strategy Lab data (tools/build_strategy_lab.py) + the Research Hub tab
AREAS["olympus"].append("brain3d")       # day-arenas 2026-11-21: the bot brain in 3D (olympus/brain3d.js + brain3d-scene.js, brain3d-lab.html); its own line
AREAS["olympus"].append("freshness")   # day-ascA 2026-12-07: freshness SLA table (tools/freshness.py, olympus/sla.json) + the as-of expiry chips (olympus/asof.js)
AREAS["olympus"].append("module_map")   # day-ascA 2026-12-07: engine module tags (tools/module_map.py, docs/ENGINE_MAP.md)
AREAS["olympus"].append("data_catalog")   # day-ascA 2026-12-07: GAIA data catalog (tools/data_catalog.py, docs/data_catalog.json)
AREAS["olympus"].append("risk_register")   # day-ascA 2026-12-07: PANDORA tail-risk register (research/ops/risks.json, docs/RISK_REGISTER.md)
AREAS["olympus"].append("missed_audit")   # day-ascA 2026-12-07: missed-trade ledger (tools/missed_audit.py, research/lab/missed.json)
AREAS["olympus"].append("compliance_audit")   # day-ascA 2026-12-07: prop-rule compliance ledger (tools/compliance_audit.py, research/lab/compliance/)
AREAS["olympus"].append("perf_budget")   # day-ascA 2026-12-07: phone performance budget (tools/perf_budget.py, research/ops/perf_budget.json)

AREAS["agency"].append("site_factory")   # day-cities3 2026-11-21: Website Factory (tools/site_factory.py -> agency/f/<id>/ + agency/factory/)
AREAS["agency"].append("agency_nightly") # 2026-12-26: the nightly website maker (agency/nightly/): five checked draft websites a night
AREAS["agency"].append("agency_golive")  # 2026-12-27: from yes to live (agency/golive/, tools/web_public/agency/live/)
AREAS["agency"].append("factory2")       # day-cities3 2026-11-21: agency launch site, client delivery, first 100 calls
AREAS["agency"].append("dnc_scrub")      # day-caller2 2026-11-21: the free National DNC scrub before any dial (agency/dnc_scrub.py)
AREAS["agency"].append("intake_page")      # day-caller2 2026-11-21: the client intake page (mailto only)
AREAS["nq"].append("shadow_leads")      # day-edge2 2026-11-21: paper-lead shadow log, observe only
AREAS["nq"].append("reconcile_live")      # day-atlasedge 2026-11-21: live vs model reconciliation
AREAS["agency"].append("leads_overture")  # day-cities3 2026-11-21: Overture website check of the leads (fixture parquet)

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("area", nargs="?", choices=sorted(list(AREAS) + ["all", "rest"]))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="win_scripts", help="suites to leave out, comma list of exact names (default win_scripts: never in a cloud run)")
    ap.add_argument("--budget", type=float, default=900)
    ap.add_argument("--gate", type=float, default=2.0 * CPUS)
    ap.add_argument("--gate-wait", type=float, default=300)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--skip-load", type=float, default=0)
    ap.add_argument("--changed", default="", metavar="BASE", help="only the suites that read a file changed since BASE (tests/suite_map.py)")
    ap.add_argument("--shard", default="", metavar="K/N", help="only every Nth suite of the list, starting at the Kth (one run split over N machines)")
    ap.add_argument("--jobs", type=int, default=max(1, CPUS - 1), help="plain (non-browser) suites at once (default cpus-1; 1 = the old serial run)")
    ap.add_argument("--no-lock", action="store_true", help="do not take the browser lock around browser suites")
    ap.add_argument("--lock", default="/tmp/olympus_browser.lock")
    ap.add_argument("--lock-wait", type=float, default=2400)
    a = ap.parse_args(argv)
    if a.list or not a.area:
        for k in list(AREAS) + ["all", "rest"]:
            print(f"{k:8} {', '.join(suites_for(k))}")
        for n, why in RETIRED.items():
            print(f"RETIRED  {n}: {why}")
        return 0
    names = suites_for(a.area)
    for mod, why in missing_modules():
        print(f"WARNING: Python package '{mod}' is not installed here: suites that need it fail for that reason, not a bot bug "
              f"({why}). Fix: python -m pip install -r requirements.txt matplotlib", flush=True)
    for n, why in RETIRED.items():
        if a.only and n in a.only or a.area == "all":
            print(f"RETIRED {n}: {why} (python -X utf8 -m tests.test_{n} still runs it by hand)", flush=True)
    if a.only:
        keys = [k.strip() for k in a.only.split(",") if k.strip()]
        names = [n for n in names if any(k in n for k in keys)]
    skip = {k.strip() for k in a.skip.split(",") if k.strip()}
    names = [n for n in names if n not in skip]
    env = dict(os.environ)
    if a.fast:
        env["BK_FAST"] = "1"
    if a.skip_load:
        env["BK_MAX_LOAD"] = str(a.skip_load)
    if a.changed:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import suite_map
        plan = suite_map.select(names, suite_map.changed_since(a.changed))
        if plan["fallback"]:
            print(f"--changed {a.changed}: {plan['fallback']}", flush=True)
        else:
            print(f"--changed {a.changed}: {len(plan['run'])} of {len(names)} suites read a changed file", flush=True)
            for n, why in plan["skipped"].items():
                print(f"  skip {n}: {why}", flush=True)
            for n in plan["run"]:
                print(f"  run  {n}: reads {plan['why'][n]}", flush=True)
        names = plan["run"]
    if a.shard:
        k, n = (int(x) for x in a.shard.split("/"))
        if not 1 <= k <= n:
            ap.error("--shard K/N: K from 1 to N")
        names = sorted(names)[k - 1::n]
    rows = []
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    jobs = max(1, a.jobs)
    print(f"area {a.area}: {len(names)} suites, load {load1():.1f} on {CPUS} cpus, budget {a.budget:.0f}s each (slow browser suites x3), "
          f"{jobs} plain suite(s) at once, browser suites one at a time{'' if a.no_lock else ' under ' + a.lock}", flush=True)
    rows = run_all(names, a, env, jobs)
    out = os.path.join(ROOT, "scratch", "results")
    os.makedirs(out, exist_ok=True)
    md = table(rows)
    with open(os.path.join(out, f"{a.area}-{stamp}.json"), "w", encoding="utf-8") as fh:
        json.dump({"area": a.area, "at": stamp, "cpus": CPUS, "rows": rows}, fh, indent=1)
    with open(os.path.join(out, f"{a.area}-{stamp}.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# {a.area} {stamp}\n\n{md}\n")
    print("\n" + md + f"\n\nwritten: scratch/results/{a.area}-{stamp}.json / .md")
    return 0 if all(r["state"] == "PASS" for r in rows) else 1


# (night-cleanup 2026-11-22: these lines used to sit below the __main__ block, so run_area.py never ran them)
AREAS["agency"].append("pricebook")      # day-caller2 2026-11-21: one price book, checked everywhere (agency/pricebook.py --check)
AREAS["agency"].append("agency_dashboard")   # night-1217-agency: the tab before 12-28 on the bot's real agency_bot.json (renaissance/agency-all.html + agencybot*.js; browser part)
AREAS["agency"].append("agency_one")       # night-1228-ag-page: the Agency tab, one trade and the first client (renaissance/agency.html + agency-one*.js; browser part = tests/test_agency_one.cjs)
AREAS["agency"].append("agency_bot")       # night-1217-agency: the nightly agency bot (agency/bot.py: leads -> site check -> score -> drafts -> pipeline, never sends)
AREAS["agency"].append("agency_focus")     # night-1228-ag-kit: one trade near home (agency/focus.py) + the roofing kit and its papers
AREAS["agency"].append("trade_scripts")   # day-caller2 2026-11-22: per-trade call scripts
AREAS["money"].append("money_pipeline")     # day-a11y 2026-11-22: the MONEY PIPELINE (business/pipeline.html + agency/pipeline.py) + the Corvette fund
AREAS["pc"] += ["clockfix"]        # 2026-11-22: FIX_CLOCK.bat + OlympusClock task + the schtasks fallback (engine/go.sync_clock, self_heal.fix_clock)
AREAS["nq"] += ["live_vs_bt"]   # night-livevsbt 2026-11-23: daily live vs backtest drift check (read-only), one phone line + one brief line
AREAS["nq"] += ["news_week"]   # night-newsweek 2026-11-23: Thanksgiving week calendar + exact blackout windows
AREAS["pc"] += ["bat_menu", "context_refresh"]   # night-cleanup 2026-11-22: TRADE_HOME = the one front door (tools/bat/), CBOE / GEX / 1d refresh
AREAS["pc"].append("bat_shortcuts")     # red team 2026-11-23: a shortcut to a moved .bat follows it to tools/bat (once a day, the 15-minute report)
AREAS["pc"] += ["zerotouch"]      # night-zerotouch 2026-11-22: START phrase = keep-alive consent, MONDAY_SETUP.bat, recovery matrix, NinjaTrader reopen
AREAS["pc"].append("zerotouch_rt")      # red team 2026-11-23: an old explicit keep-alive OFF sticks, NinjaTrader reopen back-off, no-console start
AREAS["pc"] += ["zerotouch2", "zerotouch2_rt"]   # day-zerotouch2 2026-11-24 + red team: auto-park, phone inbox (newest by time), PC checklist
AREAS["pc"].append("handsfree")
AREAS["nq"] += [x for x in ("leak_ledger",) if x not in AREAS["nq"]]   # find-leak-ledger 2026-12-02: live vs backtest $ per bucket
AREAS["pc"].append("ops2")   # day-ops2 2026-11-26: hands-free roll (LE_Feed shadow), OneDrive / clock in START, backup + restore sandbox   # day-handsfree 2026-11-25: Telegram commands, writers sandbox (git status stays clean), NinjaScript sync, reboot chain
AREAS["pc"].append("ops2_rt"); AREAS["pc"].append("le_feed_hub_rt")   # red team 2026-11-26: gappy shadow never verifies, backups disarmed, LE_FeedHub heartbeat
AREAS["pc"].append("zeroerr2")   # big-zeroerr2 2026-11-26: hang guard (a hung server restarted when flat in < 5 min), the sweep's clusters
AREAS["pc"].append("hang_guard_rt")   # red team 2026-11-26: every account flat, python-only kill, no restart loop
AREAS["pc"].append("flat_stuck_rt")   # red team #23: 30 h of 'not flat' = one 'update stuck' line naming the leftover file
AREAS["pc"].append("handsfree_rt")   # red team 2026-11-25: forwarded Telegram = no command, force-park receipt names strategy files
AREAS["nq"] += ["roll_dec_audit", "nt_roll_guard", "dec_roll", "roll"]
AREAS["nq"].append("rollfix")   # day-rollfix 2026-12-14: the roll step NinjaTrader left in its own history (engine/pcbars.roll_repair)   # night-roll 2026-11-23: the December roll (ROLL.md): audit with fakes + the three roll suites (were in no area)
AREAS["nq"].append("roll_rt")           # red team 2026-11-23: TRADE_HOME R reports what tools/bat/ROLL.bat found (exit 2 = not now)
AREAS["nq"].append("roll_levels")   # night-1215 rolllevels: after a roll every LIT / ATLAS level is on one contract (pcbars.roll_repair at the source)
AREAS["nq"].append("contracts")   # night-1215 contract management (engine/contracts.py): names, calendar, raw<->adjusted, guard, next roll
AREAS["pc"] += ["post_update_check"]   # night-verify 2026-11-23: the read-only check after an update restart, one phone message
AREAS["nq"] += ["k7proof"]   # night-k7proof 2026-11-23: the 7-day keep-alive on all 4 MFFU accounts (calendars, Thanksgiving, PC off, consent, clock)
AREAS["nq"] += ["k7proof_rt"]   # red team night-k7proof: per-slot Rapid keys keep the START summary, phone clock and BLITZ-free lists right
AREAS["pc"] += ["monday", "mondaysim_rt"]   # night-mondaysim 2026-11-23 + red team: UPDATE.bat exit 0/1/2 read right (MONDAY, TRADE_HOME 7), START always runs
AREAS["pc"] += ["rollback_world"]   # night-rollback 2026-11-23: a bad landing rolls itself back (health / import / crash loop), temp git world
AREAS["pc"] += ["rollback_rt"]      # red team night-rollback: owner / 16:00 restarts never roll a good update back, no good/bad loop, never mid-trade

AREAS["pc"].append("faststart")   # night-faststart 2026-11-23: START BOT looks sooner and more often (same limits), on a fake clock
AREAS["pc"].append("faststart_rt")   # red team 2026-11-23: stop_server keeps its old limit on a slow-answering server; checklist only after the bot start
AREAS["pc"] += ["ship_vault"]   # night-reds2 2026-11-23: ship.py rebuilds + commits a stale generated vault/ before the push
AREAS["pc"] += ["ship_blitz"]; AREAS["privacy"].append("ship_blitz")   # night-shipfix 2026-12-10: ship.py rebuild -> hide -> check once (no BLITZ loop), public copies BLITZ-free

AREAS["pc"].append("add_account")   # night-addacct 2026-11-23: TRADE_HOME 4 = Name -> guessed plan -> HELD -> paper check; ADD_ACCOUNT.bat 6 = Lucid

AREAS["pc_care"] = ["pc_care", "bat_menu", "fresh_start"]   # night-secps 2026-11-23: STATUS / PC_CARE / CLEAN_STORAGE run a site download only on a pinned sha256
AREAS["pc_care"].append("olympus_menu"); AREAS["pc"].append("olympus_menu")   # owner 12-23 "more simple": ONE icon, 5 buttons (tools/bat/OLYMPUS.bat -> scripts/olympus_menu.ps1, static)
AREAS["pc"] += ["startmsg"]   # night-startmsg 2026-11-23: START BOT's exit codes + its [FIX] reason in TRADE_HOME 2 / 8 and MONDAY SETUP
AREAS["nq"] += ["tgweek"]   # night-tgweek 2026-11-23: Thanksgiving week (calendar, update windows, 'half day, closes 13:15' wording)
AREAS["pc"] += ["k7cloud"]   # night-k7cloud 2026-11-23: the cloud warns 'PC looks off: <account> must trade by <date>' (tools/pc_silent_check.k7_step)
AREAS["pc"] += ["alert_test"]   # day-notify 2026-11-23: the cloud "Send me a test alert" (tools/alert_test.py) + its read-back receipt; fakes only

AREAS.setdefault("faults", [])
AREAS["faults"] += [x for x in ("state_safe", "multi_account") if x not in AREAS["faults"]]   # night-statesafe 2026-11-23: a damaged state file never means a clean day
AREAS["nq"].append("state_safe")
AREAS["faults"].append("state_safe_rt"); AREAS["nq"].append("state_safe_rt")   # red team: .bak is a copy (no false pause), a real loss lock replaces a damaged-state pause

AREAS["nq"].append("accounts_screen"); AREAS["pc"].append("accounts_screen")   # day-accounts 2026-11-23: nq/accounts.html (one card per account + 7-day clock) + the new Rapid's keep-alive end to end + cloud K7 fixes

AREAS["pc"].append("remote_notice")     # day-notifyfix 2026-11-23: a remote command's phone notice goes through every channel; its receipt rides the feed ("rc")
AREAS["nq"].append("chaos_live"); AREAS["pc"].append("chaos_live")   # day-zeroerr 2026-11-24: failure map chaos harness (engine/live_guard + fast_alarm stop_missing)
AREAS["pc"].append("live_guard_rt")   # red team 2026-11-24: an account the owner disabled never gets MISSED TRADE / NOT READY

AREAS["nq"].append("ledgerfix"); AREAS["pc"].append("ledgerfix")   # day-ledgerfix 2026-11-24: no order for an un-routed model entry of an ended session / a flat broker; no row before an account's eval start (+ repair); armed record
AREAS["nq"].append("ledgerfix_rt"); AREAS["pc"].append("ledgerfix_rt")   # red team 2026-11-24: a future eval_start never drops a held position's exit or today's real closes

AREAS["nq"].append("setup_progress"); AREAS["pc"].append("setup_progress")   # day-closer 2026-11-25: setup progress pushes (engine/setup_progress.py, read-only)
AREAS["nq"].append("setup_progress_rt"); AREAS["pc"].append("setup_progress_rt")   # red team 2026-11-25: no re-send on a moving EMA, ATLAS cap 8
AREAS["nq"].append("nt_transport_rt")   # red team 2026-11-26: a live account never gets the socket transport

AREAS["nq"].append("trade_cards"); AREAS["pc"].append("trade_cards")   # day-cards 2026-11-26: Telegram trade cards (chart PNG), 16:20 day summary, Friday week report
AREAS["nq"].append("trade_cards_rt"); AREAS["pc"].append("trade_cards_rt")   # red team 2026-11-26: long captions never cut, NT files only when needed
AREAS["pc"].append("buy_gate"); AREAS["money"].append("buy_gate")   # big-shadow 2026-11-26: shadow eval + buy gate (display only)
AREAS["pc"].append("buy_gate_rt")   # red team 2026-11-26: bg < 400 B, a damaged verdict shows nothing

AREAS["nq"].append("fill_log"); AREAS["pc"].append("fill_log")   # day-zeroerr 2026-11-26: every real fill (entry + exit, every lane) in fills.jsonl.gz, BLITZ paper rows, extra accounts in the day summary
AREAS["pc"].append("of_asks_rt")   # red team #29: one 'of' answer per answering night, bf never swallowed

AREAS["nq"].append("nq_accounts_night")   # night-nq-accounts 2026-11-27: premium account cards + business view (web only)
AREAS["nq"].append("vault_never_blank"); AREAS["olympus"].append("vault_never_blank")   # QA #3 night-nq-accounts: the payout vault is never a blank box
AREAS["nq"].append("evalroi"); AREAS["money"].append("evalroi")   # day-evalroi 2026-11-27: nq/roi.html eval economics
AREAS["pc"].append("tg_pretty")   # day-tgpretty 2026-11-27: short emoji Telegram alerts, the chart after the text, /preview
AREAS["pc"].append("insta_card")   # day-insta 2026-11-27: the green-day 1080 x 1350 Insta card after the day summary, /insta
AREAS["pc"].append("tg_pretty_rt")   # red team #39: Sim Funded is never paper; a Telegram skip / hold still reaches ntfy + the app

AREAS["pc"].append("thoughtlog")   # day-thoughtlog 2026-11-27: every bot's thoughts of the day -> the day zip (engine/thoughtlog.py)
AREAS["pc"].append("thoughtlog_rt")   # red team #43: always scrubbed, 45-day prune

AREAS["nq"].append("livechart")   # day-livechart 2026-11-27: the live chart (overlays, ticker, replay, private-link poll, footprint lane)
AREAS["nq"].append("ofstrip")   # day-ofroom2 2026-11-27: the footprint heat strip (nq/ofstrip.js)
AREAS["nq"].append("sharecard")   # day-sharecard 2026-11-27: the Insta card (nq/share.html)
AREAS["money"].append("nq_now"); AREAS["nq"].append("nq_now")   # day-widget 2026-11-27: the NQ NOW Scriptable widget + Siri

AREAS["nq"].append("nq_brainview")   # day-brains 2026-11-27: the strategy brains (nq/brainviewcore.js, brainview.js, brains.html)
AREAS["nq"].append("bots_path")        # t-bots 2026-12-24: the decision path (renaissance/bots-path.js) + the calm PC-off states of Live / PC Health (node only)
AREAS["olympus"].append("bots_path")   # the same suite: renaissance/bots.html shows it first
AREAS["pc"].append("brain_xray")   # day-brains-feed 2026-11-27: the brain x-ray ext block "bx" (engine/brain_xray.py)

AREAS["pc"].append("msg_style")   # day-notify2 2026-11-30: ONE 2-line message style on every channel (Telegram, ntfy, the app)
AREAS["pc"].append("notify2_rt")    # red team #51: per-account topic gate, no "flat time passed" = passed, prices kept
AREAS["nq"] += [x for x in ("handclose", "handclose_extras") if x not in AREAS["nq"]]   # day-handclose(-extras) 2026-11-30/12-01: hand closes booked
AREAS["nq"] += [x for x in ("handclose_cost", "holdclose_cards") if x not in AREAS["nq"]]   # night-holdclose 2026-12-07: Hold or close? + Missed $ + payout rings (nq/hcmodel.js, engine/holdclose.py, pc_report "hd")
AREAS["nq"] += [x for x in ("hand_move",) if x not in AREAS["nq"]]   # find-leak-handmove2 2026-12-02: a target pulled in by hand booked at its fill
AREAS["pc"].append("notify_audit")  # day-notify-fix 2026-12-01: every push kind through the real bus on all 4 channels, one sentence, no dupes
AREAS["nq"].append("tpalert")      # day-tpalert 2026-12-01: the "your call" alert at +2.5R and turning (engine/tp_alert.py), read-only
AREAS["nq"].append("pnl_page")   # h6-pnlcal 2026-12-02: nq/pnl.html P&L calendar page (pnlcore.js, pnl.js)
AREAS["nq"].append("payouts_page")   # h6-payouts 2026-12-02: nq/payouts.html payout tracker (payoutscore.js, payouts.js)
AREAS["nq"].append("roi_ledger"); AREAS["money"].append("roi_ledger")   # h6-roi 2026-12-02: nq/roi.html accounts ledger (roi_ledger.json, roiledger.js)
AREAS["pc"] += [m for m in ("nt_money", "push_retry", "nt_truth", "of_grad", "webpush") if m not in AREAS["pc"]]   # day-autotruth 2026-12-01: NinjaTrader money on the board, Web Push retry, ck.og always

AREAS["privacy"].append("privacy_sweep")   # h8-privacy 2026-12-02: fast git grep / ripgrep gate, no real key / webhook / webmail / MFFU id / owner name / phone in any tracked file
AREAS["privacy"].append("no_blitz_public"); AREAS["zenith"].append("no_blitz_public")
AREAS["privacy"].append("public_post_ids"); AREAS["pc"].append("public_post_ids"); AREAS["privacy"].append("no_real_last4")   # lead 2026-12-03: no account last-4 / id on the PUBLIC post (site_privacy.no_last4)   # fix-blitzpublic 2026-12-03: no hidden bot (BLITZ) on the public site

AREAS["nq"].append("orderflow_live")   # h8-ofpage 2026-12-02: Order Flow Live (nq/orderflow-live.*, oflivecore.js, tools/build_of_days.py -> nq/of_days.json)
AREAS["nq"].append("quant_terminal")   # night-1221-quantview: the Quant Terminal (nq/terminal.*, tqcore.js): static + node + browser 1920x1080 / 402x874 / light / mocked live link (~1 min)
AREAS["nq"].append("trainer")   # night-1221-replay: the Replay Trainer (nq/trainer.*, trainercore.js, nq/trainer/): static + node + browser 402x874 / 1920x1080 (~40 s)
AREAS["fleet"] += [x for x in ("rapid25_pair",) if x not in AREAS["fleet"]]   # wave-newaccts 2026-12-02: a 2nd Rapid EOD 25K, named apart everywhere


AREAS["pc"].append("nt_flatten_pending_fill")   # find-bot 2026-12-02: a flatten while the entry fill is unreported never leaves a naked position
AREAS["fleet"].append("hedge_unconfirmed_close")   # find-bot 2026-12-02: an unconfirmed close of an extra account still blocks the other side
AREAS["nq"].append("find_money_passtext")   # find-money 2026-12-02: the 50K pass push points to the one-tap Start page
AREAS["fleet"].append("rapid3")   # find-money-rapid3 2026-12-02: three Rapid EOD accounts at once (data/rapid3.json)
AREAS["pc"].append("find_money_combofunded")   # find-money 2026-12-02: the combo switch never stops silently at the move to funded
AREAS["fleet"].append("find_money_paylines")   # find-money 2026-12-02: ATLAS first payout line + the Rapid 30% pass line
AREAS["fleet"].append("find_money_bestday")   # find-money 2026-12-02: one push when a Rapid eval day moves the 30% pass line
AREAS["nq"].append("hub_orderflow")   # brain-orderflow 2026-12-02: order-flow brain hub (tools/hubs/of_brain.py, build_orderflow.py, grade_orderflow.py -> nq/hubs/orderflow.json)
AREAS["pc"].append("nt_withdrawn_entry")   # find-bot 2026-12-02: a withdrawn entry that may still run blocks a 2nd entry (no double size)
AREAS["pc"] += ["nt_withdrawn_late_report", "stale_closing_alert"]   # find-bot-stalealert 2026-12-02: a late withdrawn report is closed; a stuck close alerts once
AREAS["pc"].append("nt_late_fill_shared")   # find-bot-stalealert3 2026-12-03: a late fill never closes another lane's trade
AREAS["pc"].append("nt_add_withdrawn")   # find-bot 2026-12-02: a withdrawn scale-in add that ran anyway grows the bracket
AREAS["pc"].append("safety_flat_gaps")   # find-bot 2026-12-02: wall-clock flat nets: early close, failing poll, leg tick error
for _a in [a for a in AREAS if "account_b_start" in AREAS[a]]:   # find-bot 2026-12-02: ATLAS restored with an open trade but not started = loud
    AREAS[_a].append("atlas_unmanaged")
AREAS["pc"].append("nt_modify_entry")   # find-bot 2026-12-02: a stop move for one entry never moves another entry's stop
AREAS["pc"].append("nt_kill_suffix")   # find-bot 2026-12-02: the account kill names an extra contract like every other close
AREAS["pc"].append("roll_leftover")   # find-bot 2026-12-02: after the roll, a position on the old contract is never invisible
AREAS["pc"].append("roll_eve")   # e3-rolleve 2026-12-03: roll eve safety net (engine/roll_auto.eve_check: LE_Feed not verified by 18:00 ET -> TRADE HOME R push)
AREAS["nq"].append("hub_intermarket")   # brain-intermarket 2026-12-02: Market Brain hub `intermarket` (tools/hubs/build_intermarket.py + grade, no-look-ahead checks)
AREAS["fleet"].append("update_gate_news")   # e3-gatenews 2026-12-03: update gate news part (funded Rapid news-window probe, research/speed/news_probe.py)
AREAS["fleet"].append("rapid_blitz_cap")   # e4-blitzcap 2026-12-02: BLITZ on the Rapid: the 30% best-day cap holds for the 20R target (OCO limit at the cap price)
AREAS["pc"].append("blitz_grad_g2")   # e4-gradgate 2026-12-02: BLITZ 2-look graduation gate g2 behind a switch (night-blitz2: default is now g3)
AREAS["pc"].append("blitz_grad_g3")   # night-blitz2 2026-12-07: the sound BLITZ graduation gate g3 (default): bootstrap PF lower bound, account max loss, forward = backtest, proof protocol
AREAS["privacy"].append("public_lane_label")   # e4-publabel 2026-12-02: the hidden lane is "LAB" in the public status post (ck.pl), never its name


AREAS["pc"].append("nt_shared_close")   # e7 2026-12-02: a no-bracket exit never blind-closes another lane's trade on a shared account
AREAS["pc"].append("nt_alert_mask")   # e7 2026-12-02: the adapter's phone alerts carry ...last4, never the full account Name
AREAS["pc"].append("nt_mini_size")   # e7 2026-12-02: a hand NQ mini (= 10 MNQ, any month) blocks the bot's entry / add on that account
AREAS["pc"].append("nt_history_persist")   # e7 2026-12-02: the adapter's retired legs (exit fills) survive a restart
AREAS["pc"].append("nt_modify_reset")   # e7 2026-12-02: a stop move after a NinjaTrader restart is never booked as working
AREAS["fleet"].append("payout_detect")   # e2-paydetect 2026-12-03: a Rapid funded payout from NinjaTrader's cash drop, asked once (engine/payout_detect)
AREAS["nq"].append("prop_cards")   # e6-prop 2026-12-03: Payout readiness card ("pr") on NQ Accounts + the red order-problem banner ("op" < 24 h) on the NQ home
AREAS["nq"].append("rapid_slots_e6")   # e6-rapid23 2026-12-03: the 2nd / 3rd Rapid EOD 25K named + their own cards on every page, money_audit / livegap / truth_check know them
AREAS["nq"].append("livegap_daily")
AREAS["nq"].append("missed_ledger")       # night-1215-missedledger: every backtest signal -> taken / why not + $      # night-livegap 2026-12-10: the nightly live-vs-twin audit (account by key, COMBO / ONE_POSITION / UNSEEN / SIZE_TWIN)
AREAS["nq"].append("nq_walk390")   # e6-walk 2026-12-03: every NQ page at 390 px with 3 Rapids + a passed 50K (no overflow, counts, passed card)
AREAS["nq"] += [x for x in ("dash_design", "dash_system", "dash_chart", "dash_accounts", "dash_perf", "dash_cockpit", "dash_journal") if x not in AREAS["nq"]]   # DASH v5 2026-12-03: lab pages nq/lab-<lane>.html (x-<lane>.js/.css); nq/index.html untouched

AREAS["nq"].append("dash_core")   # DASH v7 2026-12-03: the Core supercomputer (nq/x-core.js, lab-core.html, core.json from tools/core_build.py)

AREAS["money"].append("payout_minfirst")   # e6-minfirst 2026-12-03: the first payout at MFFU minimum ($250 at $1,350) until payout #1, then the max
AREAS["kit"] = ["research_kit", "registry", "mc_engine", "bayes_edge", "decay"]   # day-ascC 2026-12-07: research/kit + research/registry + decay bands (~30 s, no data needed)
AREAS["kit"].append("atomic")                # night-omega-research 2026-12-07: Atomic Edge framework (research/atomic/, synthetic, < 1 s)
AREAS["olympus"] += ["omega_vault", "omega_vault2", "omega_trade", "omega_trade2", "omega_brain", "omega_home"]   # Project Omega 2026-12-08: the Immersive screens (omega/)
AREAS["factory"].append("registry")          # day-ascC 2026-12-07: tools/factory/run.py --registry appends one row per card
AREAS["pc"] += ["history_scan", "roll_report", "state_budget"]   # day-ascD 2026-12-07: secrets/PII history scan, Dec 10 roll report, STATE size tool
AREAS["pc"].append("session_coach")   # owner 2026-12-19 "a little Claude bot that tells me when we should switch chats": tools/session_coach.py (UserPromptSubmit hook, .claude/settings.json; static, < 2 s)
AREAS["pc"].append("cronos")                  # day-ascD 2026-12-07: CRONOS cloud revive (--seed-url, published:true)
AREAS["olympus"].append("olyworld")           # day-olyworld 2026-12-07: Olympus HQ world/ + OlyWorld.hero (tests/test_olyworld.py)
AREAS["money"].append("money_truth")         # day-ascB 2026-12-07: money/truth.json (CHARON), Home money line, Money Truth page
AREAS["olympus"].append("money_truth")
AREAS["olympus"].append("art_pages")       # day-art 2026-12-07: painted Home, HQ City + rooms, Money Truth skin
AREAS.setdefault("research", []).append("athena")   # night-athena 2026-12-10: ATHENA market-state DB + CHRONOS coverage (tools/athena_db.py, research/athena/)
AREAS.setdefault("nq", []).append("import_roll")   # night-athena 2026-12-10: data/import_futures.py roll (pending Dec 2026 roll, measured gap only)

AREAS["pc"].append("hermes_check")           # night-hermes 2026-12-10: tools/hermes_check.py, the read-only bar-feed audit (docs/HERMES.md)
AREAS["oracle"] = ["strategy_health", "mnemosyne", "prometheus_nightly"]   # night-prometheus 2026-12-10: ORACLE health (aegis/data/health.json), MNEMOSYNE memory, PROMETHEUS nightly; its own line
AREAS["oracle"] += ["feed_archive", "claude_watch", "cronos"]   # night-prometheus round 2: ntfy feed archive, watch's landed checks + --archive-dir, CRONOS card-less ORACLE task; its own line
AREAS["oracle"].append("datapull_catchup")   # night-1215-datapull: the watch's data:bars alarm line (tools/bars_fresh)
AREAS["oracle"] += ["brain_accuracy"]   # night-prometheus round 3: Market Brain accuracy (aegis/data/brainacc.json), offline ~1 s; its own line

AREAS["pc"] += ["of_hc", "poseidon_eval", "of_lane_hd"]   # w1211 of-live: live HC / DF parity (~5 s), POSEIDON eval lane OFF (~5 s), HC / DF on the Sim lane (~10 min)
AREAS["nq"] += ["poseidon_eval", "poseidon_live"]                  # w1211: the eval-lane suite + the real-LiveBot rehearsal (8 days, ~7 min)
AREAS["pc"] += ["atlas_shield", "exec_failures"]   # w1211 botland: ATLAS shield PAPER shadow (account_b / combo25 hook) + NinjaTrader failure drills (_never_listed) were in no area
AREAS["nq"] += ["atlas_shield"]
AREAS["pc"] += ["w1211_combo"]   # w1211 botland: the four branches' report blocks in one post (ab.sw + yd + ofl/hd + ofe)
AREAS["olympus"].append("botlight")      # night-botlight 2026-12-13: the bot light pill on every Olympus page (renaissance/botlight.js; browser, fake ntfy)
AREAS["pc"].append("botlight_pc")        # night-botlight: nx / nc / stop, light posts on change, the stopping post, board read's BOT LIGHT line
AREAS["board"].append("botlight_pc")
AREAS["olympus"].append("pc_off_site")    # lead 12-18: planned PC-off days read grey "PC off (your choice)" (pc_off.json site copy = research/livegap copy)

AREAS["olympus"] += ["jarvis_deep"]   # 12-20 JARVIS Deep (Claude-app page, deep brain) + AETHER retired (redirect only); static + node, ~5 s
AREAS["jarvis"].append("jarvis_deep")
AREAS["jarvis"].append("jarvis_connect")    # JARVIS Phase 2 (12-20): connect.js, the new parts with their sources (node, ~5 s)
AREAS["jarvis"].append("jarvis_inbox")      # JARVIS Phase 3 (12-20): fixit.js (the bot light's checks in plain words) + the free phone->Claude inbox (node + python, ~3 s)
AREAS["olympus"].append("kgraph")   # day-kgraph 2026-12-14: the Knowledge Graph (renaissance/graph.html + kgraph.json from tools/kgraph_build.py; browser, ~2 min)
SLOW.add("kgraph")
AREAS["olympus"].append("weekly_command")  # day-wcmd 2026-12-14: Weekly Command planner (renaissance/planner.html + wc*.js, refs 01-04; browser)
AREAS["olympus"].append("wc_depts")        # day-wcmd 2026-12-14: Weekly Command Tasks / Goals (ref 05) / More + 12 departments (wctasks/wcgoals/wcmore.js; browser)
AREAS["kalshi"].append("kalshi_health")  # night-1215-kalshi: K8 cloud paper gaps + incident log + http retries (tools/kalshi_health.py); its own line
AREAS["pc"].append("loopspeed"); AREAS["nq"].append("loopspeed")   # night-1215-loopspeed: ATLAS probes its open before the read-only work, budgeted tail
SLOW.add("weekly_command")
SLOW.add("wc_depts")
AREAS["olympus"].append("planner_ribbon")  # t-planner 12-25: the day ribbon (drag / swipe / add / undo by touch) + his old save survives it; browser, ~25 s

AREAS["pc"].append("of1m")                 # night-1215-ofdata: engine/of1m (1-minute order flow, OFF) + datafeed "of1m" asks + data_pull --of-harvest

AREAS["olympus"].append("obsidian_pack")   # q-tests 2026-12-26: it sat in no area, so nobody saw it go red (27 notes behind)
for _a in ("jarvis", "olympus", "nq"):       # q-tests 2026-12-26: the causes behind the ten red suites, checked in under a second
    AREAS[_a].append("w26_q_tests")
for _a, _s in (("olympus", "links"), ("olympus", "charts"), ("money", "money"), ("board", "docs"), ("privacy", "privacy")):   # 12-26: the quality lanes' own checks
    AREAS[_a].append("w26_q_" + _s)
AREAS["pc"].append("autoupdate_trust")   # security 2026-12-15: the PC only takes code from the trusted repo + release branch
AREAS["money"].append("payday_night"); AREAS["board"].append("payday_night")   # night-payday 12-15: nightly payday forecast, every PC account on the board, truth pr rows

AREAS["pc"].append("hermes_exec")   # botland 12-15: night-1215-hermes execution engine (OFF, Sim only) was not registered
AREAS["pc"].append("chronos_feed")  # botland 12-15: night-1215-chronos bar-feed journal + hook (trace OFF) was not registered

AREAS.setdefault("research", []).extend(["w26_placebo", "w26_s-bars", "w26_s-btc", "w26_s-days", "w26_s-decay", "w26_s-lit", "w26_s-own", "w26_s-range", "w26_s-search", "w26_s-search2", "w26_s-swing", "w26_s_all", "w26_s_allfive", "w26_s_book", "w26_s_entry", "w26_s_es", "w26_s_exit", "w26_s_fillcost", "w26_s_highin", "w26_s_mix", "w26_s_nightly", "w26_s_orbdeep", "w26_s_phase", "w26_s_prop", "w26_s_rangegate", "w26_s_redteam", "w26_s_relearn", "w26_s_stress", "w26_s_truth"])   # strategy wave 12-26 (research/wave26/): each lane's own check, no browser, 1 to 40 s each
AREAS.setdefault("research", []).append("regime_trend")   # day-1215-regime-trend: ODR + quiet overnight paper module (OFF, not wired) = backtest
AREAS["research"].append("discretion_grade")   # day-1222-discretion: daily pre-open plan -> 1m grader -> scorecard (tools/discretion/, research/discretion/journal/; paper only, ~1 s)
AREAS["olympus"].append("data_hubs")   # day-1218-hubs: the 4 Data hubs (renaissance/hubs/, 3D, market + research files only; browser, ~1 min)
AREAS["olympus"] += ["hub_strip", "rates_hub"]   # day-1220-hubs-rates: the shared strip on all 10 Data hubs + Rates & Fed page parts (browser)

AREAS["money"].append("money_live"); AREAS["board"].append("money_live")   # day-1218-moneylive: money pages = the board's numbers (no Nov 17 hole), PC last report when silent


AREAS["olympus"].append("depth")   # (was below the main call, so it never ran; moved up day-1219-newhubs) day 2026-12-18: renaissance/depth.js, 3D settle + press on six dashboards, no colour (browser, ~30 s)
AREAS["olympus"].append("motion_everywhere")   # 2027-01-01 "Move every page": renaissance/motion.js first on every page (the browser half: node tests/test_motion_everywhere.cjs)
AREAS["olympus"].append("late_slide")   # 2027-01-01: a page that takes longer than 4 s is shown without its slide and that is no page error (renaissance/theme.js)
AREAS["olympus"].append("feel")   # t-feel 2026-12-25: page-to-page + back motion, scroll place, press, sheets that follow the finger, the bottom bar
AREAS["nq"] += ["earnings_build", "rates_build"]   # day-1219-newhubs: data hubs 09 Earnings radar + 10 Rates & Fed builders (offline fixtures)
AREAS["trading"].append("data_flow"); AREAS["board"].append("data_flow")   # day-1220-dataflow: every page data file has a builder row in docs/DATA_FLOW.md + the PC-days refresh (tools/data_flow.py, live_trades.fetch_days)
AREAS["nq"] += ["terrain_vol_build"]   # day-1220-hubs-terrain: hubs 01 Market terrain + 02 Volatility weather builder (+ their page parts)
AREAS["kit"].append("edge_alarm")   # day-1220-quant-edge: the bots' own-results edge alarm (tools/quant/edge_alarm.py, edge_health own_alarm; ~2 s, no data)
AREAS["kit"] += ["quant_events", "quant_markets", "quant_money_plan"]   # day-1220 quant lanes: events study, markets pipeline, January money plan (offline, seconds)
AREAS["kit"] += ["true_levels", "refresh_backtests"]   # day-1220-quant-levels: true (unadjusted) levels kit + roll-aware LIT/ATLAS refresh parity
AREAS["foundry"] = ["fleet29", "foundry"]; AREAS["kit"].append("foundry")   # day-1221-f-foundry: harness 1m / order-flow additions (old results identical), tools/foundry/run.py merge + wave-wide correction, the research/foundry page (~1 min)
AREAS["foundry"].append("foundry_forward")   # day-1221-f-forward: forward paper log of the 4 near-misses (frozen-rule hashes, start-day filter, fixture bars; ~10 s)
AREAS["foundry"].append("foundry_forward2")   # night-1222-s-trend: wave 2 forward paper log (C8s Turtle 1h session form + WVBD; frozen-rule hashes, start-day filter, fixture bars; ~5 s)
AREAS["nq"].append("f7_paper")   # day-1221-f7track: F7 VIX1D/VIX overnight long PAPER ledger (tools/f7_paper.py; parity with study1221, pending, idempotent; ~2 s, real data/, no network)
AREAS["nq"] += ["chartdata", "chartlink"]   # night-1225-chart-live: the chart's one data source + the private price link (engine/chartlink.py; g = Chromium, e / f = the real server.py)

# JARVIS to full potential (owner 2026-12-25): the AI with tools, what he asks JARVIS to do, every dashboard by name, pictures, eyes + voice, the button on every page, follow-ups, the exam, the page itself
AREAS["jarvis"] += ["jarvis_agent", "jarvis_act", "jarvis_reach", "jarvis_anywhere", "jarvis_full"]
AREAS["olympus"] += ["jarvis_anywhere", "jarvis_full"]

# marketing agency wave 12-26: one client from the intake to the finished files, and each service's own suite. Node: w26_a_node (all the .mjs), browser: node tests/test_w26_a_oneclient.cjs
AREAS["agency"] += ["w26_a_all", "w26_a_node", "w26_a-sales", "w26_a_demos1", "w26_a_demos2", "w26_a_factory", "w26_a_hq", "w26_a_leads", "w26_a_ops", "w26_a_seo", "w26_a_site", "w26_v_client", "w26_ag_showcase"]


if __name__ == "__main__":
    sys.exit(main())
