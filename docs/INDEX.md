# Docs index: which page to trust, and for what

One line for every page in `docs/`. If two pages disagree, this order wins: the code, then `CLAUDE.md`, then `STATE.md`, then the page marked **live**, then the rest.
`tests/test_w26_q_docs.py` fails when a page is missing here, a link is dead, or a command in a **live** page no longer exists.

| Mark | Means |
|---|---|
| **live** | true today; fix it when the code changes |
| **ref** | how a part was built; the design holds, but dates, balances and "next" lines are from the day it was written |
| **made** | written by a tool: rerun the tool, never edit by hand |
| **old** | finished brief, past plan or dated check: read for history, do not follow its steps |

## Start here (any new helper, 5 minutes)

1. `CLAUDE.md`: the hard rules. They win over everything on this page.
2. `STATE.md`: what is live, what waits, what is next (one screen, then the last two days). Older: `docs/STATE_HISTORY.md`.
3. This index: open the one page for your area.
4. Before you build: `git fetch https://github.com/dcondax1-wq/Olympus pc`, work on your own branch, read the area's tests in `tests/run_area.py`.
5. Before you hand in: `python tests/smoke.py`, `python tests/run_area.py <area>`, `python -X utf8 tools/site_checks.py`.

**Now:** strategies are paused by the owner until he says so (dates in `STATE.md`) and only the 7-day keep-alive runs (first hard rule in `CLAUDE.md`). A page here that says "start", "arm" or "go live" was written before that.

## I need to... -> open

| Need | Page |
|---|---|
| know where a page of the phone site lives | [WHERE_EVERYTHING_IS](WHERE_EVERYTHING_IS.md) |
| know what an account may do | [ACCOUNT_RULES](ACCOUNT_RULES.md) |
| know if an idea was tried | [TESTED_AND_REJECTED](TESTED_AND_REJECTED.md), then `python tools/mnemosyne.py search <words>` |
| land a branch, publish the site, test a strategy, "Back - run everything" | the skills `land-helper`, `publish-site`, `strategy-test`, `run-everything` in `.claude/skills/` |
| find a .bat file or its menu number | [BAT_FILES](BAT_FILES.md) |
| know which engine file can touch a trade | [ENGINE_MAP](ENGINE_MAP.md) |
| help the owner when something is red | [TROUBLESHOOTING](TROUBLESHOOTING.md), then [PANIC](PANIC.md) |
| find a number's source | [DATA_FLOW](DATA_FLOW.md) |

## Commands that are safe to run any time (they only read)

```bash
python tools/board.py read                        # accounts, events, owner notes
python tools/run_everything.py                    # the PC's last post and the one next click
python tools/mnemosyne.py search <words>          # was it tried before
python -X utf8 tools/site_checks.py               # cache tags and workers agree
python tools/bump_versions.py --check --base origin/pc
python tests/smoke.py                             # may rewrite data/GEX_1d.csv + tools/web_hub_snapshot.json: git checkout them after
```

Not for a helper: `tools/ship.py` (pushes pc), `tools/gh_publish.py` without `--dry-run` (publishes), anything that sends a PC command.

## 1. Every day

| Page | Mark | What it is |
|---|---|---|
| [WORKFLOWS](WORKFLOWS.md) | **live** | one card: what starts each job, what Claude does, what the owner does |
| [WHERE_EVERYTHING_IS](WHERE_EVERYTHING_IS.md) | **live** | every page of the phone site, by area (copy of `renaissance/rooms.js`, tested) |
| [MORNING_CHAT](MORNING_CHAT.md) | **live** | the first message of each morning's chat |
| [BOARD](BOARD.md) | **live** | the event log the bot, the owner and Claude share; the one to-do list |
| [WAVE_1226](WAVE_1226.md) | **live** | tonight's wave: lanes, rules, hand-in (old after 2026-12-27) |
| [CLAUDE_REFERENCE](CLAUDE_REFERENCE.md) | **ref** | the long reference: read one section, line numbers at its top. Its last section is the brief of Nov 15, kept word for word |
| [STATE_HISTORY](STATE_HISTORY.md) | **old** | older parts of STATE.md, word for word |
| [OWNER_MANUAL](OWNER_MANUAL.md) | **ref** | the owner's manual; balances and "this week" are from Nov 20-22, the emergency cards still hold |

## 2. Accounts and MFFU rules

| Page | Mark | What it is |
|---|---|---|
| [ACCOUNT_RULES](ACCOUNT_RULES.md) | **live** | every MFFU rule for every account, from `research/lit/mffu_rules.json` |
| [NEW_ACCOUNT](NEW_ACCOUNT.md) | **ref** | add any new account in 3 steps (it lands not armed) |
| [ADD_ACCOUNT](ADD_ACCOUNT.md) | **ref** | how copy trading adds an account to the fleet |
| [ADD_RAPID_25K](ADD_RAPID_25K.md) | **ref** | add a Rapid EOD 25K in 5 steps |
| [RAPID_EOD_SETUP](RAPID_EOD_SETUP.md) | **ref** | Rapid EOD 25K / 50K: rules the bot keeps |
| [RAPID50K_PLAYBOOK](RAPID50K_PLAYBOOK.md) | **ref** | Rapid EOD 50K numbers and day one; not one of our five accounts |
| [FUNDED_25K_PLAYBOOK](FUNDED_25K_PLAYBOOK.md) | **ref** | what changed when ATLAS's 25K was funded (Nov 17 numbers) |
| [LIT25_FUNDED](LIT25_FUNDED.md) | **ref** | Zlarior on a funded 25K: built, off |
| [MORE_ACCOUNTS](MORE_ACCOUNTS.md) | **ref** | one signal, many accounts: how it works |
| [ACCOUNT_4](ACCOUNT_4.md) | **ref** | a LucidPro 50K that copies Zlarior: built, off |
| [LUCID_SETUP](LUCID_SETUP.md) | **ref** | the second firm's setup page: off |
| [FIRM2_RULES](FIRM2_RULES.md) | **old** | other firms' rules, read Dec 2: check again before use |
| [MFFU_SUPPORT_ASKS](MFFU_SUPPORT_ASKS.md) | **old** | questions drafted for MFFU support on Dec 2 |
| [MFFU_RULES_RECHECK_2026-11-26](MFFU_RULES_RECHECK_2026-11-26.md) | **old** | dated check of the rules |
| [MFFU_RULES_RECHECK_2026-12-02](MFFU_RULES_RECHECK_2026-12-02.md) | **old** | dated check of the rules |

## 3. The bots

| Page | Mark | What it is |
|---|---|---|
| [PLAYBOOK](PLAYBOOK.md) | **ref** | how each bot trades, in trader's words, with rule ids. Exact rules: `STRATEGY.md` + `live_model.json` |
| [TESTED_AND_REJECTED](TESTED_AND_REJECTED.md) | **live** | every idea that failed, with numbers. Add, never rewrite |
| [ENGINE_MAP](ENGINE_MAP.md) | **made** | every engine file and whether it can touch a trade (`python tools/module_map.py --write`) |
| [NEW_STRATEGY](NEW_STRATEGY.md) | **ref** | from research lane to a switch the owner turns; proof rules now = skill `strategy-test` |
| [FAILURE_MODES](FAILURE_MODES.md) | **ref** | what the bot does when an order, NinjaTrader or the PC fails mid-trade |
| [FAILURE_MAP](FAILURE_MAP.md) | **ref** | the live chain, link by link, and what catches each break |
| [RISK_REGISTER](RISK_REGISTER.md) | **made** | the rare big risks, one by one (`python tools/risk_register.py --write` from `research/ops/risks.json`) |
| [SELF_HEAL](SELF_HEAL.md) | **ref** | what the PC fixes by itself |
| [ZEUS_LAB](ZEUS_LAB.md) | **ref** | nightly idea tests; nothing changes without a yes |
| [ZEUS_FEATURES](ZEUS_FEATURES.md) | **ref** | what serious bots have against what ours has (Nov 18) |
| [ZEUS_BRAIN](ZEUS_BRAIN.md) | **ref** | the generated Obsidian vault |
| [LEARN_LOOP](LEARN_LOOP.md) | **ref** | the nightly learning job |
| [OF_LANE](OF_LANE.md) | **ref** | order-flow paper lane on a Sim account: off |
| [OTHER_MARKETS](OTHER_MARKETS.md) | **ref** | LIT on gold, crude and Russell: how to test it |
| [ROLL_DEC_2026](ROLL_DEC_2026.md) | **old** | the December roll, done Dec 10. Same steps for March (menu M -> 15) |
| [BLITZ_GO_LIVE](BLITZ_GO_LIVE.md) | **old** | plan for the paper scalper's own account: never switched on |

## 4. The trading PC

| Page | Mark | What it is |
|---|---|---|
| [BAT_FILES](BAT_FILES.md) | **live** | every .bat, where it is, its menu number (tested) |
| [AUTO_UPDATE](AUTO_UPDATE.md) | **live** | how new code reaches the PC and when it never does |
| [REMOTE_CONTROL](REMOTE_CONTROL.md) | **live** | the commands the PC accepts from the phone, and what it refuses |
| [TROUBLESHOOTING](TROUBLESHOOTING.md) | **live** | the top 15 problems and the fix |
| [PANIC](PANIC.md) | **live** | the flat-now buttons and what to do in each emergency |
| [PC_DOCTOR](PC_DOCTOR.md) | **live** | why the phone hears nothing from the PC |
| [PC_SETUP](PC_SETUP.md) | **ref** | the one-click Windows settings (menu M -> 47) |
| [PC_WATCH](PC_WATCH.md) | **ref** | the push when the PC goes silent: built, NOT running (needs a file on `main`) |
| [PC_DATA_DOCK](PC_DATA_DOCK.md) | **ref** | what the PC should push to branch `pc-data`; that branch does not exist (Dec 26) |
| [HANDS_FREE](HANDS_FREE.md) | **ref** | what comes back by itself after a restart. His NinjaTrader has no "Connect on startup" (12-21): that step does not apply |
| [NO_CMD_MAP](NO_CMD_MAP.md) | **ref** | every PC step and its phone way |
| [PC_ALWAYS_ON](PC_ALWAYS_ON.md) | **ref** | sleep, power cuts, Windows updates |
| [ARGUS](ARGUS.md) | **ref** | the PC health watch |
| [HERMES](HERMES.md) | **ref** | the NinjaTrader -> Python bar bridge |
| [CHRONOS](CHRONOS.md) | **ref** | the PC's bar archive |
| [CHRONOS_FEED](CHRONOS_FEED.md) | **ref** | when a closed bar reaches the bot |
| [EXPORT_FROM_MACBOOK](EXPORT_FROM_MACBOOK.md) | **ref** | only if the slow-trend answer is ever wanted: the 10 daily price files from TradingView on the MacBook, for the new-markets test |
| [EXPORT_ALL](EXPORT_ALL.md) | **ref** | one click: all market data to the private repo |
| [DATA_PIPE](DATA_PIPE.md) | **ref** | PC days -> Claude, and the nightly review |
| [BRAIN_FEED_PC](BRAIN_FEED_PC.md) | **ref** | the bot-brain block in the PC report |
| [BOTLIGHT](BOTLIGHT.md) | **live** | the green / red light on the site |
| [SIMPLE_PLAN](SIMPLE_PLAN.md) | **ref** | the plan to cut the owner's steps, with what is still open |
| [DISASTER_RECOVERY](DISASTER_RECOVERY.md) | **ref** | get everything back if GitHub or the PC is gone |
| [FAILOVER](FAILOVER.md) | **ref** | a second machine: design only, not built |
| [SETUP_EVERYTHING](SETUP_EVERYTHING.md) | **ref** | recovery from a code zip |
| [MOVE_TO_MAIN_PC](MOVE_TO_MAIN_PC.md) | **old** | the move from the Surface, done |
| [ONE_TIME_SETUP](ONE_TIME_SETUP.md) | **old** | the Surface's last visit |
| [PC_PERFORMANCE](PC_PERFORMANCE.md) | **old** | speed advice for the 4 GB Surface; the bot runs on the main PC now |
| [PC_OFF_PLAN](PC_OFF_PLAN.md) | **ref** | why no free machine can run NinjaTrader |
| [BOTS_BACK](BOTS_BACK.md) | **ref** | bring the bots back without GitHub (`tools/bat/BOTS_BACK.bat`; it never arms a real account) |
| [NQ_BOT_BACK](NQ_BOT_BACK.md) | **old** | the same week's notes, Nov 12 |
| [DAILY_CHECKLIST](DAILY_CHECKLIST.md) | **ref** | the long daily list; WORKFLOWS is the short one. Holiday table runs to Jan 18 |
| [AUTOPILOT](AUTOPILOT.md) | **ref** | which manual steps are automatic |

## 5. Alerts

| Page | Mark | What it is |
|---|---|---|
| [NOTIFY_MAP](NOTIFY_MAP.md) | **ref** | every phone message, its one sentence, and the duplicate rules |
| [ALERTS](ALERTS.md) | **ref** | turn phone alerts on in a minute |
| [NOTIFICATIONS](NOTIFICATIONS.md) | **ref** | web push on the iPhone, long version |
| [TRADE_ALERTS](TRADE_ALERTS.md) | **ref** | what each trade alert says and when |

## 6. The phone site: structure and look

| Page | Mark | What it is |
|---|---|---|
| [OLYMPUS_MAP](OLYMPUS_MAP.md) | **made** | every app folder, its files, feeds and tests (`python tools/olympus_map_build.py`) |
| [DATA_FLOW](DATA_FLOW.md) | **made** | every feed from source to page; the lower half is written by `python -X utf8 tools/data_flow.py --write` |
| [SYSTEM_INVENTORY](SYSTEM_INVENTORY.md) | **made** | everything that exists and its state on Dec 16 (`python tools/inventory_build.py`) |
| [DESIGN_SYSTEM](DESIGN_SYSTEM.md) | **ref** | shared tokens and parts. The look itself is decided in CLAUDE.md "Olympus look" |
| [OLYMPUS_DESIGN](OLYMPUS_DESIGN.md) | **ref** | kit history and performance budgets |
| [OLYMPUS_FX](OLYMPUS_FX.md) | **ref** | effects library |
| [OLYMPUS_RENDER](OLYMPUS_RENDER.md) | **ref** | the 3D render core |
| [OLYMPUS_SFX](OLYMPUS_SFX.md) | **ref** | sound and haptics |
| [SOUND_API](SOUND_API.md) | **ref** | the sound engine's functions |
| [OLYMPUS_PERF](OLYMPUS_PERF.md) | **ref** | speed and battery rules |
| [OLYMPUS_A11Y](OLYMPUS_A11Y.md) | **ref** | readability layer |
| [OLYMPUS_SAFARI](OLYMPUS_SAFARI.md) | **ref** | iPhone Safari traps |
| [ASSETS_LICENSES](ASSETS_LICENSES.md) | **live** | where every sound, font and picture came from |
| [LIVE_DASHBOARD](LIVE_DASHBOARD.md) | **ref** | the private live link on the iPhone |
| [HOSTING](HOSTING.md) | **old** | Netlify notes; the site is on GitHub Pages now (skill `publish-site`) |
| [HOSTING_OPTIONS](HOSTING_OPTIONS.md) | **old** | other hosts, from memory |
| [RELEASE_CHECK](RELEASE_CHECK.md) | **ref** | checks before a zip; a normal landing uses skill `land-helper` |
| [CRONOS](CRONOS.md) | **ref** | the nightly refresh job |
| [PRIVACY](PRIVACY.md) | **live** | what may never reach the public site |
| [PRIVACY_FINDINGS](PRIVACY_FINDINGS.md) | **ref** | what the git history still holds (Dec 2) |
| [GO_PRIVATE](GO_PRIVATE.md) | **ref** | how to make the repo private: still open |
| [ME_HUB](ME_HUB.md) | **ref** | the Me page's data |
| [PERSONA_API](PERSONA_API.md) | **ref** | the "talk to a worker" kit |
| [CONNECT_DAY](CONNECT_DAY.md) | **ref** | calendars, weather and shifts into the planner |
| [NEW_APPS_WIRING](NEW_APPS_WIRING.md) | **old** | wiring list for apps of Nov 9; today = land-helper "Wiring a new app" |
| [OLYMPUS_IA_V2](OLYMPUS_IA_V2.md) | **old** | the nine hubs (Nov 14); replaced by seven areas |
| [OLYMPUS_NAV](OLYMPUS_NAV.md) | **old** | find-anything design (Nov 15) |
| [ORGANIZATION](ORGANIZATION.md) | **old** | the four doors (Nov 18); replaced by seven areas |
| [DESIGN_AGORA](DESIGN_AGORA.md) | **old** | the retired Greek look: do not use |
| [POLIS_25](POLIS_25.md) | **old** | the retired Greek look |
| [POLIS_KIT](POLIS_KIT.md) | **old** | the retired Greek look |
| [ZENITH_COMPARISON](ZENITH_COMPARISON.md) | **old** | dashboard comparison, Nov 3 |
| [ASCEND_AUDIT](ASCEND_AUDIT.md) | **old** | site audit, Dec 9 |
| [ASCENSION](ASCENSION.md) | **old** | concept map, Dec 7 |
| [ASCENDANCY](ASCENDANCY.md) | **old** | the owner's directive of Dec 14, word for word |
| [PANTHEON](PANTHEON.md) | **ref** | free market data sources by name |

## 7. JARVIS

| Page | Mark | What it is |
|---|---|---|
| [JARVIS_ANYWHERE](JARVIS_ANYWHERE.md) | **ref** | the small JARVIS orb on every page |
| [JARVIS_FULL](JARVIS_FULL.md) | **ref** | how JARVIS is built: packs, replies, visuals, hard lines |
| [JARVIS_ROOM](JARVIS_ROOM.md) | **ref** | the JARVIS page: one look, the violet reactor, and which file does what |
| [JARVIS_API](JARVIS_API.md) | **ref** | the module functions |
| [JARVIS_PROOF](JARVIS_PROOF.md) | **ref** | the exam scores, question by question |
| [JARVIS_BOOK_BRIEF](JARVIS_BOOK_BRIEF.md) | **ref** | the book of facts and the meaning finder |
| [JARVIS_SENSES](JARVIS_SENSES.md) | **ref** | eyes and voice |
| [JARVIS_DEEP](JARVIS_DEEP.md) | **ref** | JARVIS on Claude, in the Claude app |
| [JARVIS_DESK_INSTALL](JARVIS_DESK_INSTALL.md) | **live** | Put JARVIS on the MacBook, six steps |
| [CALLS](CALLS.md) | **ref** | what each app allows for calls and messages, per device |
| [JARVIS_ANYWHERE](JARVIS_ANYWHERE.md) | **ref** | the JARVIS button on every page: how it loads and why |
| [JARVIS_OBSIDIAN](JARVIS_OBSIDIAN.md) | **ref** | notes in JARVIS |
| [JARVIS_APPS](JARVIS_APPS.md) | **ref** | plug an outside dashboard in |
| [JARVIS_OLD_LOOK](JARVIS_OLD_LOOK.md) | **old** | the retired look |
| [JARVIS_COMPARISON](JARVIS_COMPARISON.md) | **old** | hub apps compared, Nov 3 |
| [OBSIDIAN](OBSIDIAN.md) | **ref** | the brain vault on the iPhone |
| [OBSIDIAN_SYNC](OBSIDIAN_SYNC.md) | **ref** | how the PC writes the vault |

## 8. Data, charts and market research

| Page | Mark | What it is |
|---|---|---|
| [ORDER_FLOW_BASE](ORDER_FLOW_BASE.md) | **made** | 587 order-flow claims with their proof level |
| [FLOWBASE_1225](FLOWBASE_1225.md) | **old** | the brief behind it |
| [NQ_PRICE_TRUTH](NQ_PRICE_TRUTH.md) | **ref** | which NQ price is shown where, and how old it is |
| [CHART_LIVE_LINK](CHART_LIVE_LINK.md) | **ref** | the live price link; needs one bot restart when flat |
| [CHART_LIVE_REDTEAM](CHART_LIVE_REDTEAM.md) | **ref** | its attack test |
| [CHART_1225](CHART_1225.md) | **old** | the chart brief of Dec 25 |
| [BRIEF](BRIEF.md) | **ref** | the premarket brief's JSON |
| [HUBS_NIGHTLY](HUBS_NIGHTLY.md) | **ref** | nightly refresh of the market hubs |
| [HUBS_PRESESSION](HUBS_PRESESSION.md) | **ref** | the pre-session refresh |
| [deepfield/ENGINE](deepfield/ENGINE.md) | **live** | Deep Field: how the research engine works |
| [deepfield/MARKET](deepfield/MARKET.md) | **live** | Deep Field: the market data files |

## 9. Kalshi (paper only)

| Page | Mark | What it is |
|---|---|---|
| [kalshilab/EXECUTIVE_SUMMARY](kalshilab/EXECUTIVE_SUMMARY.md) | **live** | what the lab found, one page |
| [kalshilab/PROJECT_STATUS](kalshilab/PROJECT_STATUS.md) | **live** | what runs |
| [kalshilab/RISK_POLICY](kalshilab/RISK_POLICY.md) | **live** | the limits, enforced in `kalshilab/risk.py` |
| [kalshilab/VALIDATION_PLAN](kalshilab/VALIDATION_PLAN.md) | **live** | how the one lead idea gets proven |
| [kalshilab/STRATEGIES](kalshilab/STRATEGIES.md) | **made** | ideas ranked (`research/kalshilab/gen.py`) |
| [kalshilab/BACKTEST_RESULTS](kalshilab/BACKTEST_RESULTS.md) | **made** | test numbers (`research/kalshilab/gen.py`) |
| [kalshilab/RESEARCH](kalshilab/RESEARCH.md) | **ref** | how Kalshi works, read Dec 25 |
| [kalshilab/NEXT_STEPS](kalshilab/NEXT_STEPS.md) | **ref** | what to do next |
| [kalshilab/CHANGELOG](kalshilab/CHANGELOG.md) | **live** | versions |
| [KALSHI](KALSHI.md) | **ref** | the clock-bet bot; its "live from Nov 23" plan did not become the rule: Kalshi is paper only today |
| [KALSHI_MONDAY](KALSHI_MONDAY.md) | **old** | checklist for a start on Nov 23 |
| [KALSHI_GO_LIVE](KALSHI_GO_LIVE.md) | **old** | rules for the retired crypto bot |
| [KALSHI_VM_UPDATE](KALSHI_VM_UPDATE.md) | **old** | the retired server bot |
| [KALSHI_PUBLISH](KALSHI_PUBLISH.md) | **old** | the retired feed |
| [KALSHI_STOP_LIST](KALSHI_STOP_LIST.md) | **old** | the retired bot's losing bets, with counts |
| [KALSHI_PLANNER_COMPARISON](KALSHI_PLANNER_COMPARISON.md) | **old** | app comparison, Nov 3 |
| [KALSHICITY](KALSHICITY.md) | **ref** | the 3D city page |

## 9b. Meme coins (paper only)

| Page | Mark | What it is |
|---|---|---|
| [memelab/RULES](memelab/RULES.md) | **ref** | the rules of the house, with every source (`memelab/guard/rules.json`) |
| [memelab/RED_TEAM](memelab/RED_TEAM.md) | **ref** | how a result gets attacked before anyone believes it (`memelab/guard/redteam.py`) |

## 10. Agency and money

| Page | Mark | What it is |
|---|---|---|
| [AGENCY](AGENCY.md) | **ref** | the website machine, start to finish |
| [AGENCY_BOT](AGENCY_BOT.md) | **ref** | the nightly lead finder |
| [AGENCY_STOREFRONT](AGENCY_STOREFRONT.md) | **ref** | the agency's own site and the website grader |
| [AGENCY_UPSELLS](AGENCY_UPSELLS.md) | **ref** | monthly add-ons |
| [AGENCY_CONTENT](AGENCY_CONTENT.md) | **ref** | social posts and client reports |
| [AGENCY_BUSINESS_SETUP](AGENCY_BUSINESS_SETUP.md) | **ref** | business basics and a 30-day plan |
| [agency/OPERATIONS](agency/OPERATIONS.md) | **made** | the steps, times and prices of every service (`python -m agency.deliver --docs`) |
| [agency/AGREEMENT](agency/AGREEMENT.md) | **ref** | contract template: a lawyer must read it first |
| [COLD_CALLING_RULES](COLD_CALLING_RULES.md) | **ref** | US calling rules in plain words: check again before calling |
| [HUMAN_CALLER](HUMAN_CALLER.md) | **ref** | paying someone to call |
| [EMAIL_AUTOPILOT](EMAIL_AUTOPILOT.md) | **ref** | drafts and sending limits; nothing goes out unless the owner types its phrase |
| [BUSINESS](BUSINESS.md) | **ref** | every money idea beside trading |
| [BUSINESS_LISTING_KIT](BUSINESS_LISTING_KIT.md) | **made** | eight digital products, ready to upload |
| [BUSINESS_TRACKER](BUSINESS_TRACKER.md) | **ref** | the tracker's fields |
| [GIG_PACK](GIG_PACK.md) | **made** | eight fixed-price gigs |
| [MONEY_MACHINE](MONEY_MACHINE.md) | **ref** | the paper money scanners |
| [MONEY_MACHINES](MONEY_MACHINES.md) | **ref** | more of them |
| [CONNECT_MONEY](CONNECT_MONEY.md) | **ref** | bank files on the PC, private |
| [LEDGER](LEDGER.md) | **ref** | the ledger page |
| [DECEMBER_PLAN](DECEMBER_PLAN.md) | **old** | December's money plan, made Nov 27 |

## 11. Longer programs

| Page | Mark | What it is |
|---|---|---|
| [omega/README](omega/README.md) | **ref** | Project Omega: start page of that folder |
| [omega/PRODUCTION_BOUNDARIES](omega/PRODUCTION_BOUNDARIES.md) | **ref** | what research may never touch |
| [omega/SESSION_HANDOFF](omega/SESSION_HANDOFF.md) | **ref** | how to continue Omega |
| [omega/OMEGA_MASTER_PLAN](omega/OMEGA_MASTER_PLAN.md) | **ref** | the plan (hours are estimates) |
| [omega/CURRENT_PRIORITIES](omega/CURRENT_PRIORITIES.md) | **old** | snapshot of Dec 7 |
| [omega/DEVELOPMENT_BACKLOG](omega/DEVELOPMENT_BACKLOG.md) | **made** | 512 objectives (`docs/omega/backlog_src.py`) |
| [omega/RESEARCH_REGISTRY](omega/RESEARCH_REGISTRY.md) | **made** | 40 research programs, none run by it (`docs/omega/research_src.py`) |
| [omega/EXPERIMENT_HISTORY](omega/EXPERIMENT_HISTORY.md) | **made** | index of real experiments |
| [omega/INCIDENT_HISTORY](omega/INCIDENT_HISTORY.md) | **ref** | real incidents to Dec 7 |
| [omega/MODEL_REGISTRY](omega/MODEL_REGISTRY.md) | **ref** | every fitted model and its status |
| [omega/STRATEGY_REGISTRY](omega/STRATEGY_REGISTRY.md) | **ref** | every strategy tried |
| [omega/DESIGN_SYSTEM](omega/DESIGN_SYSTEM.md) | **old** | Omega's own look |
| [omega/VISUAL_ASSET_LIBRARY](omega/VISUAL_ASSET_LIBRARY.md) | **ref** | its artwork files |
| [omega/TEST_RESULTS](omega/TEST_RESULTS.md) | **old** | an empty form |
| [projects/PLAN](projects/PLAN.md) | **old** | the three projects of Dec 25 |
| [projects/KALSHI](projects/KALSHI.md) | **old** | the owner's Kalshi brief, word for word |
| [projects/NQ_HUB](projects/NQ_HUB.md) | **old** | the owner's NQ hub brief (now Deep Field) |
| [projects/DATA](projects/DATA.md) | **old** | the owner's Data brief |
| [projects/WIRE_a-analyst](projects/WIRE_a-analyst.md) | **old** | hand-in note |
| [projects/WIRE_a-engine](projects/WIRE_a-engine.md) | **old** | hand-in note |
| [projects/WIRE_a-market](projects/WIRE_a-market.md) | **old** | hand-in note |
| [projects/WIRE_a-pages](projects/WIRE_a-pages.md) | **old** | hand-in note |
| [projects/WIRE_a-shell](projects/WIRE_a-shell.md) | **old** | hand-in note |
| [projects/WIRE_d-biz](projects/WIRE_d-biz.md) | **old** | hand-in note |
| [projects/WIRE_d-core](projects/WIRE_d-core.md) | **old** | hand-in note |
| [projects/WIRE_d-mind](projects/WIRE_d-mind.md) | **old** | hand-in note |
| [projects/WIRE_d-ops](projects/WIRE_d-ops.md) | **old** | hand-in note |
| [projects/WIRE_d-trade](projects/WIRE_d-trade.md) | **old** | hand-in note |
| [projects/WIRE_d-view](projects/WIRE_d-view.md) | **old** | hand-in note |
| [projects/WIRE_k-dash](projects/WIRE_k-dash.md) | **old** | hand-in note |
| [projects/WIRE_k-edge](projects/WIRE_k-edge.md) | **old** | hand-in note |
| [projects/WIRE_k-engine](projects/WIRE_k-engine.md) | **old** | hand-in note |
| [perf/VISUAL_QUALITY_GAP](perf/VISUAL_QUALITY_GAP.md) | **ref** | why the visuals looked flat, measured |
| [perf/PERF_BEFORE](perf/PERF_BEFORE.md) | **old** | phone lag before Dec 7 |
| [perf/PERF_AFTER](perf/PERF_AFTER.md) | **old** | phone lag after |
| [perf/JVCLEAN_1215](perf/JVCLEAN_1215.md) | **old** | one fix, measured |

## 12. Finished briefs, checks and past plans

| Page | Mark | What it is |
|---|---|---|
| [OLD_README_2026-10](OLD_README_2026-10.md) | **old** | the README until Dec 26: the first strategy and the first live path |
| [WORKLIST](WORKLIST.md) | **old** | 25 jobs ranked on Dec 2 |
| [GO_LIVE_TONIGHT](GO_LIVE_TONIGHT.md) | **old** | the first go-live, Oct 18 |
| [TONIGHT_EVAL](TONIGHT_EVAL.md) | **old** | Nov 12 |
| [LAUNCH_DAY](LAUNCH_DAY.md) | **old** | Nov 16 |
| [PLAN_SUNDAY](PLAN_SUNDAY.md) | **old** | Nov 25-29 |
| [TONIGHT_2026-12-03](TONIGHT_2026-12-03.md) | **old** | adding two Rapids |
| [CHATGPT_WEEKEND_PROMPT](CHATGPT_WEEKEND_PROMPT.md) | **old** | a weekend's work for ChatGPT |
| [NIGHT_BRIEF](NIGHT_BRIEF.md) | **old** | Nov 10 |
| [NIGHT_2026-11-10](NIGHT_2026-11-10.md) | **old** | what that night built |
| [QA_2026-11-03](QA_2026-11-03.md) | **old** | code check |
| [QA_ROUND6](QA_ROUND6.md) | **old** | site check, Nov 11 |
| [ERROR_SWEEP_2026-11-26](ERROR_SWEEP_2026-11-26.md) | **old** | errors in the PC's own reports |
| [ARCHIVE](ARCHIVE.md) | **ref** | files moved out of the repo and where they went |
| [DESIGN_WAVE_1222](DESIGN_WAVE_1222.md) | **old** | wave brief |
| [FIX_WAVE_1222](FIX_WAVE_1222.md) | **old** | wave brief |
| [HOME_WAVE_1225](HOME_WAVE_1225.md) | **old** | wave brief |
| [TEAM_WAVE_1225](TEAM_WAVE_1225.md) | **old** | wave brief |

## 13. Archive (`docs/archive/`)

Finished pages that nothing else points at. A page moves here only when no code, test, .bat, site page or other doc names it.

| Page | Mark | What |
|---|---|---|
| [AGORA_AUDIT](archive/AGORA_AUDIT.md) | **old** | audit of the retired look |
| [BLITZ_BOUNDARY_REVIEW_2026-11-04](archive/BLITZ_BOUNDARY_REVIEW_2026-11-04.md) | **old** | dated code review |
| [PHONE_FIT_AUDIT](archive/PHONE_FIT_AUDIT.md) | **old** | phone-fit check, Nov 10 |
| [QA_NIGHT](archive/QA_NIGHT.md) | **old** | site check, Nov 10 |

## Outside docs/

| Page | Mark | What |
|---|---|---|
| `STRATEGY.md` | **live** | LIT's exact rules |
| `AGENTS.md` | **ref** | the short version for other AI agents |
| `BLITZ_STRATEGY.md` | **ref** | the paper scalper's rule |
| `LEAD_WIRES.md` | **old** | wiring notes for the lead |
| `AUDIT.md`, `FINAL_REPORT.md`, `PC_OFF_SETUP.md` | **old** | Dec 7 site audit; the Oct 17 strategy (replaced by LIT); the first PC-off setup (retired repo) |
| `TICKS_HOWTO.md` | **ref** | getting tick data from NinjaTrader |
| `research/writeups/INDEX.md` | **live** | every study write-up |
| `handoff/CODEX_RUNBOOK.md` | **ref** | how ChatGPT / Codex works in this repo |
