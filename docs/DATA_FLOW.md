# DATA FLOW: every feed from its source to every place that shows it

Owner 12-20: "Make sure all data is getting to the right spots and doing the best it can." (day-1220-dataflow)

Two halves. The **main feeds** table below is written by hand: source -> builder (where it runs) -> file -> who reads it -> max age
(the age `tools/truth_check.py` allows before it flags the file; the CME's shut hours, weekends and full holidays, are added on top
for every feed that moves with the trading week). The **generated** half lists EVERY data file a page of the phone site or the
JARVIS brain (`tools/web_public/jarvis/connect.js`) loads, with its builder: `python -X utf8 tools/data_flow.py --write` keeps it,
`tests/test_data_flow.py` fails when a page loads a file with no row / no builder or a connect.js file is missing.

## Where things run (the runners)

| runner | when | what it runs |
|---|---|---|
| **The PC** (Windows, NinjaTrader) | always while the bot task runs | the bots; the 15-minute status post to ntfy (`tools/pc_report.py`, topic in `status_feed.json`); answers the cloud's data asks outside 01:50-16:00 ET weekdays (`engine/datafeed.py`: day folders = bars + every ledger row + manifest); the PC dashboard |
| **Claude scheduled jobs** (`research/runner/JOBS.md`, one long-lived runner session) | nightly-learning ~20:47 ET, data-catchup 23:23 / 01:23 ET, hub-keeper, agency-nightly 22:13 ET, weekly-learning | `tools/data_pull.py --latest` (PC day folders -> `data/pc_days/`, bars -> `data/*.csv`), `tools/trading_export.py --fetch`, `tools/learn_night.py` (selected steps), the hub builders, `tools/obsidian_brain.py` (vault), then `tools/ship.py` |
| **Cloud hub night** (`tools/hubs/nightly.py`) | after 19:25 ET (hub-keeper job) | pull, the 7 hub builders, grades, leak ledger, Data hubs (gamma, twin_days, crawler, bell, earnings, rates), Spider Picks (`tools/money/portfolio.py` -> `nq/hubs/portfolio.json`), `nq/hubs/index.json` |
| **Site publish** (`tools/build_web_dashboard.py` via `tools/gh_publish.py`) | at every landing / ship + publish | builds `home.json`, `data.json`, `money/*.json`, `day/*.json` and copies `tools/web_public/` to the Pages site |
| **GitHub Actions** (`.github/workflows/*.yml`) | **never on this repo**: Actions only runs workflows of the default branch, and `main` of dcondax1-wq/Olympus is a README (on purpose: the first GitHub account was suspended for automated pushes). The API shows 0 workflows, 0 runs. | cloud-monitor, cronos, datacity, kalshicity, money-engine, pc-watch, scout-wake, chatgpt-guard: their files are kept for reference; the jobs that matter run as Claude scheduled jobs instead |

## The main feeds

| feed | source | builder (where it runs) | file | read by | max age |
|---|---|---|---|---|---|
| PC status (balances, room, today, last fill, bot light) | the PC's bots + NinjaTrader | `tools/pc_report.py` (PC, every ~15 min) -> ntfy topic (kept 12 h) | the topic named in `status_feed.json` (no file) | every account page via `pc_feed.js`, `ren-live.js`, Board, JARVIS; `tools/truth_check.py` = THE truth | 20 min |
| Live trades per account | the PC's ledgers (`engine/datapipe.py` day folders) | `tools/data_pull.py --latest` (runner nightly) -> `data/pc_days/<day>/trades.jsonl.gz` (gitignored) -> `tools/trading_export.py --fetch` (runner nightly step 6: asks the PC again for a missing / mid-session / incomplete day, `tools/live_trades.fetch_days`) | `trading/trades.json` (+ `pc_truth`: the PC's balance per eval account) | Trading, NQ pages (x-ports, brain, journal edge), Odeon, livegap, the vault, truth_check | 3 days after the PC's newest fill (truth_check compares the file's newest LIVE day with the PC's own last fill day) |
| Paper twin | the cloud's paper twin (`research/odeon/cloud_trades.json`) | `tools/trading_export.py` | `trading/trades.json` (src paper) | Trading | with trades.json |
| Backtests | TradingView NQ1! exports in `data/` | `research/lab/backtest_live.json`, `research/second/*_best.json` -> `tools/trading_export.py` | `trading/trades.json` (src backtest) | Trading, Odeon | at each research change |
| NQ bars | the PC's NinjaTrader charts | `tools/data_pull.py --latest` + `--commit-data` (runner nightly, data-catchup) | `data/NQ_1m.csv`, `NQ_5m`, `ES_5m` (+ 15m, 1h) | every builder below | 3 sessions (`tools/data_health.py`) |
| The data hubs (dayplan, news, liquidity, twins, intermarket, orderflow, edge) | `data/` bars, news, the PC's order flow | `tools/hubs/build_<id>.py` (cloud hub night) | `nq/hubs/<id>.json` + `nq/hubs/index.json` | Market Brain (`nq/market.html`, `marketcore.js`), NQ 3D (`x-core.js`), Data page, JARVIS (`connect.js`) | 30 h |
| Order flow | the PC's tick recorder (`engine/tickrec.py`, `engine/ofsum.py`) | ntfy pages (`tools/of_backfill.py`) or branch `of-store` (`engine/ofgitpush.py`, **OFF**) -> `tools/hubs/build_orderflow.py` | `nq/hubs/orderflow.json` | Market Brain, JARVIS, Order flow page | 30 h. **Stuck at 2026-11-26**: branch `of-store` does not exist on dcondax1-wq/Olympus (checked 12-20) because the PC's push was never switched on. Every place that shows it says its age (JARVIS: "Old: this read is N days old ... Read it as history"; Market Brain: STALE chip; truth_check: a warn naming the fix). **Owner's one step at the PC (once):** `python -X utf8 -m engine.ofgitpush --signin` (STATE.md "Waiting on the owner"). |
| Data hubs of the Data page (gamma, twin_days, crawler, bell, earnings, rates) | SqueezeMetrics GEX, NQ 15m bars, SEC / Fed / Treasury, the PC's overnight bars | `tools/hubs/gamma_build.py`, `twin_days_build.py`, `crawler_build.py`, `bell_build.py`, `earnings_build.py`, `rates_build.py` (cloud hub night; crawler / earnings / rates also in the runner nightly step 6) | `nq/hubs/<id>.json` | Data page (`renaissance/data.html`), the Renaissance hub pages, JARVIS | 30 h (earnings, rates: 3 days) |
| Spider calls + grades (night-1221) | the crawler's spiders (SEC, Fed, Treasury, BLS, CFTC positioning, Form 4 insider buys, CBOE put/call, the VIX term gauge; histories cached in `research/spiders/cache/`) + NQ futures daily closes | `tools/hubs/spider_calls.py` right after `crawler_build.py` (cloud hub night step datahubs; runner nightly step 6): dated calls -> `research/spiders/calls.jsonl` (append-only), graded when each horizon ends -> `research/spiders/grades.json` | `nq/hubs/spider_signals.json` (open calls, each spider's n / hits / hit rate / weight, up to 3 lessons; fixture `tools/hubs/fixtures/spider_signals.sample.json`) | Scout page Grades sheet (`renaissance/hubs/s_grades.js`), the Portfolio card | 30 h |
| Spider Picks (Home's Spider Picks card, owner 12-21) | the spiders' graded signals (`nq/hubs/spider_signals.json`), the stock lab (`money/stock_factors.json`), the earnings / rates / intermarket / research / edge / crawler hubs, NQ/ES futures exports in data/, stock closes from Tiingo's free API (the proxy adds the key; none = price pending; never Yahoo) | `tools/money/portfolio.py` (cloud hub night, last data hub; runner nightly step 6) | `nq/hubs/portfolio.json` (picks with % levels, the background proof; percentages only) | Spider Picks page (`renaissance/portfolio.html`), Home's Spider Picks card (`renaissance/pfcard.js`) | 30 h |
| Stock picks + their proof (night-1221-stocklab) | Tiingo daily adjusted prices (free key via the proxy), SEC companyfacts / submissions / Form 4 data sets | `tools/stocks/nightly.py` (runner nightly step 6; also step 4c of `tools/hubs/nightly.py`); one-time history: `python -m tools.stocks.prices --backfill`; caches in `data/stocks_cache/` (gitignored) | `nq/hubs/stock_factors.json`, `research/stocks/RESULT.md`, `research/stocks/lab_result.json`, `research/stocks/picks_log.jsonl` | Home "Spider Picks" card (branch night-1221-portfolio) | 30 h (status `pending_prices` until Tiingo answers) |
| Hub scorecard | the hubs' calls vs the next session | `tools/hubs/grade_all.py` (cloud hub night) | `nq/hubs/today_grade.json`, `nq/hubs/scores.json` | Market Brain grade card, JARVIS | 30 h (scores: 8 days) |
| Edge light | the newest bars + the stored runs | `tools/edge_health.py` (learn_night `edge` step, runner nightly step 6) | `edge.json` | edge chip on every page, Board | 30 h + shut hours |
| Pre-market brief | bars, news, calendar | `tools/premarket_brief.py` (runner nightly step 6) | `nq/brief.json` | NQ, Helios, JARVIS | 26 h + shut hours |
| Payday forecast | the board + the plan | `tools/money/payday_plan.py` -> `tools/nqdash_export.py` (learn_night `payday`) | `business/payday.json` | MFFU center, Brain, JARVIS | 8 days |
| Board + accounts | the PC's board events (`data/board/shared.jsonl` on the PC) + the plan | `tools/board.py publish` | `board/board.json`, `business/accounts.json` | Board, Accounts, MFFU, the vault | at each publish |
| Planned PC-off days | the owner's word | hand (copy of `research/livegap/pc_off.json`) | `pc_off.json` | `ren-live.js` (grey "PC off (your choice)") | - |
| ZEUS Brain vault | trades.json, board.json, reviews, research write-ups | `tools/obsidian_brain.py` (runner nightly step 7 since 12-20; before: only at landings) | `vault/ZEUS Brain/` (Days, Weeks, Months, Accounts, Strategies ...) | the owner's Obsidian (phone notes repo), the vault's 3D web | newest Day note 30 h + shut hours |
| Home / money / day | the PC post, the plan, the planner | `tools/build_web_dashboard.py` (site publish) | `home.json`, `data.json`, `money/*.json`, `day/*.json` (built at publish, not in the repo) | Home, Gate, Glance, JARVIS | 6 h (home), 26 h (data) |

## Known gaps (12-20)

- **Live trades 12-16..12-18 (fixed 12-20).** The PC had them (three ATLAS MACD stop-outs on 12-17, -$98.90 on each of Zlarior 50K,
  Zlarior 25K #2 and ATLAS 25K; 12-16 and 12-18 were planned PC-off days with no trades), but the runner's `data/pc_days/2026-12-17`
  folder did not, and nothing refreshed it: step 6's `trading_export.py --fetch` still did `git fetch olympus data`, a branch that does
  not exist. `--fetch` now re-asks the PC for any of the last 5 finished sessions that is missing, mid-session or lacks a fill the PC
  reports. truth_check judged the file by the data branch's newest folder (12-17) instead of its newest live trade (12-15); it now
  compares the newest LIVE day with the PC's last fill day.
- **ZEUS Brain vault** was only rebuilt at landings (the nightly skips learn_night's `brain` step); now step 7 rebuilds it nightly.
- **GitHub Actions** never run here (see runners). Nothing depends on them today; do not re-enable without the owner (an automated
  push on the default branch is the pattern the first account was suspended for).
- **Order flow** waits for the owner's one-time sign-in (above).
- **Files only GitHub Actions / CRONOS write** (so nothing refreshes them; last change 12-09 / 12-10): `aegis/data/health.json`,
  `ares/jarvis.json`, `atlas/jarvis.json`, `fates/fates.json`, `hermes/jarvis.json`, `kalshicity/whatif.json`, `odeon/trades_lite.json`,
  `prometheus/forge.json`, `prometheus/jarvis.json`, `tree/jarvis.json`. The lead decides: a runner job for the CRONOS tasks
  (`python -m tools.cronos.run`), or the pages say "research snapshot of <date>".

<!-- data_flow.py: generated below, do not edit by hand (python -X utf8 tools/data_flow.py --write) -->

## Every data file a page loads (generated)

345 files. Builder = the script that writes it (found by search); where = the runner that starts that builder (blank = by hand / a helper session: no schedule names it). Pages = up to 3 readers.

| file (site path) | builder | where it runs | read by |
|---|---|---|---|
| `aegis/data/health.fixture.json` | hand: test fixture (the page's demo state) | - | nq/stratcard.js |
| `aegis/data/health.json` | `tools/strategy_health.py` | GitHub Actions (NOT running: workflows only run from main) | nq/stratcard.js |
| `aegis/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | aegis/aegis.js |
| `agency/audit/audits.json` | `tools/site_audit.py` | - | jarvis/reach.js |
| `agency/audit/summary.json` | `engine/fill_audit.py`, `tools/site_audit.py` | PC | jarvis/answers.js |
| `agency/call_fixture.json` | `agency/pricebook.py` | - | agency/call.js |
| `agency/callrules.json` | `tools/dial_sheet.py`, `tools/web_leads.py` | - | agency/call.js, agency/leads/audit.js, agency/leads/top100.js +5 |
| `agency/callscript.json` | `agency/pricebook.py` | - | agency/call.js, jarvis/answers.js, jarvis/book.js +3 |
| `agency/demos/climate/credits.json` | hand: hand-written: the sample's picture credits | - | agency/demos/climate/index.html |
| `agency/demos/pipes/credits.json` | hand: hand-written: the sample's picture credits | - | agency/demos/pipes/index.html |
| `agency/demos/summary.json` | `tools/agency_demos_build.py`, `tools/agency_site.py` | - | jarvis/answers.js, jarvis/reach-facts.js, jarvis/reach.js +1 |
| `agency/expert/playbook.json` | hand: hand-written agency content | - | agency/expert/expert.js, jarvis/biz.js, jarvis/book.js +1 |
| `agency/expert/summary.json` | hand: hand-written agency content | - | jarvis/answers.js |
| `agency/factory/engine-data.json` | `agency/multisite.py` | - | agency/factory/make.js |
| `agency/factory/samples.json` | hand: hand-written: 9 made-up clients to try the site maker with | - | agency/factory/make.js, jarvis/reach.js |
| `agency/factory/sites.json` | `tools/postcards.py`, `tools/world_build.py` | PC | agency/factory/index.html, jarvis/reach.js |
| `agency/fixture.json` | `agency/pricebook.py` | - | agency/agency.js, agency/offers/offers.js |
| `agency/hq_data.json` | `agency/hq_data.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | agency/hq.js |
| `agency/leads.json` | `tools/web_leads.py` | - | agency/agency.js, agency/call.js, agency/offers/offers.js +2 |
| `agency/leads/checked.json` | `tools/bizpack_list.py` | - | agency/leads/leads.js, jarvis/reach.js |
| `agency/leads/leads.json` | `tools/web_leads.py` | - | agency/leads/leads.js, agency/outreach/outreach.js, jarvis/answers.js +2 |
| `agency/leads/summary.json` | `agency/autopilot/run.py`, `tools/web_leads.py` | PC | jarvis/answers.js, jarvis/anywhere-source.js, jarvis/know.js +6 |
| `agency/leads/top100.json` | `agency/leads_top.py` | - | agency/hq.js, agency/leads/audit.js, agency/leads/top100.js +1 |
| `agency/live/looks/words.json` | `agency/golive/__main__.py` | - | agency/live/show.js |
| `agency/nightly/data.json` | `agency/nightly/callgate.py`, `agency/nightly/hold.py` | - | agency/nightly.js |
| `agency/offers/book.json` | `agency/client_book.py`, `agency/pricebook.py`, `agency/proposal.py` | - | agency/offers/close.js |
| `agency/offers/closing.json` | `agency/proposal.py` | - | agency/offers/close.js |
| `agency/offers/offers.json` | `agency/bot.py` | - | agency/offers/offers.js, agency/ops/ops.js, agency/outreach/outreach.js +11 |
| `agency/offers/sample.json` | hand: hand-written: one made-up client for the closing room's practice | - | agency/offers/close.js |
| `agency/ops/services.json` | `agency/makers/registry.py`, `agency/deliver.py` | - | agency/ops/ops.js, jarvis/reach.js |
| `agency/outreach/scripts.json` | `agency/autopilot/run.py` | PC | agency/outreach/outreach.js |
| `agency/portal/book.json` | `agency/client_book.py` | - | agency/hq.js, agency/intake/intake.js, agency/portal/client.js +2 |
| `agency/portal/calllist.json` | `agency/dnc_scrub.py`, `agency/trade_scripts.py`, `tools/bizpack_list.py` | - | agency/leads/top100io.js, agency/portal/portal.js, jarvis/reach-facts.js |
| `agency/portal/checked.json` | `agency/leads_top.py`, `tools/bizpack_list.py`, `tools/first_calls.py` | - | agency/portal/portal.js |
| `agency/portal/portal.json` | `agency/portal.py` | - | agency/intake/intake.js, agency/outreach/outreach.js, agency/portal/portal.js +1 |
| `agency/portal/price.json` | `agency/pricebook.py` | - | agency/portal/portal.js, jarvis/bizpack/core.js, jarvis/book.js +2 |
| `agency/portal/scripts.json` | `agency/trade_scripts.py` | - | jarvis/book.js |
| `agency/sections.json` | hand: hand-written agency content | - | agency/hq.js, agency/portal/desk.js |
| `agency/showcase/brand.json` | `agency/config.py`, `tools/agency_site.py` | - | agency/launch/404.html, agency/launch/contact.html, agency/launch/faq.html +10 |
| `agency/sites/index.json` | `agency/autopilot/run.py`, `agency/hq_data.py`, `tools/postcards.py` | PC; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | agency/outreach/outreach.js, jarvis/answers.js |
| `apollo/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | apollo/apollo.js |
| `arbiter/fixture.json` | `tools/jarvis_search_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | arbiter/arbiter.js |
| `archive/fixture.json` | `tools/herald_build.py`, `tools/jarvis_search_build.py`, `tools/olympus_map_build.py` | site publish: tools/build_web_dashboard.py | archive/archive.js |
| `archive/index.json` | `tools/ergasterion_build.py`, `tools/jarvis_search_build.py`, `tools/world_build.py` | site publish: tools/build_web_dashboard.py | archive/archive.js, archive/index.html, cities/hellas-data.js +7 |
| `arena/events.json` | `tools/arena/build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | arena/main.js, arena/sources.js, cities/datasets.js +1 |
| `arena/rules.json` | `tools/arena/score.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | arena/main.js, arena/sources.js |
| `ares/jarvis.json` | `tools/ares_plutus_build.py`, `tools/athena_build.py`, `tools/cronos/run.py` | GitHub Actions (NOT running: workflows only run from main) | ares/ares.js |
| `ares/rules.json` | `tools/ares_plutus_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | ares/ares.js, ares/arescore.js, zenith_money.js |
| `argo/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | argo/argo.js |
| `athena/drills.json` | `tools/athena_drills.py` | - | athena/athena.js |
| `athena/jarvis.json` | `tools/athena_build.py`, `tools/pantheon/build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | athena/athena.js |
| `athena/library.json` | `tools/athena_build.py`, `tools/obsidian_pack.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | athena/athena.js, cities/datasets.js |
| `atlas/jarvis.json` | `tools/ares_plutus_build.py`, `tools/biz_publish.py`, `tools/fates/build.py` | GitHub Actions (NOT running: workflows only run from main) | atlas/atlas.js |
| `board/board.json` | `tools/board.py` | GitHub Actions (NOT running: workflows only run from main); PC; cloud runner: research/runner/JOBS.md (Claude scheduled jobs); site publish: tools/build_web_dashboard.py | board/board.js, board/index.html, business/decide.js +32 |
| `board/fixture.json` | `tools/jarvis_search_build.py`, `tools/obsidian_sync.py`, `tools/pinakes_build.py` | PC; site publish: tools/build_web_dashboard.py | board/board.js |
| `brain/fixture.json` | `tools/obsidian_sync.py` | PC | brain/brain.js, pillars/data.js |
| `brain/learn.json` | `tools/build_brain_learn.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | brain/brain.js, brain/braincore.js, brain/learned.js +7 |
| `bridge/deliveries.json` | `tools/bridge_sync.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | bridge/index.html |
| `bridge/jobs.json` | `tools/bridge_jobs_build.py` | - | bridge/index.html |
| `bridge/status.json` | `tools/bridge_sync.py` | site publish: tools/build_web_dashboard.py | bridge/index.html, inbox/inbox.js |
| `business/accounts.json` | `tools/board.py` | GitHub Actions (NOT running: workflows only run from main); PC; cloud runner: research/runner/JOBS.md (Claude scheduled jobs); site publish: tools/build_web_dashboard.py | board/board.js, brain/brain.js, business/accounts.js +24 |
| `business/atlas_only.json` | `tools/money/atlas_only.py` | - | business/accounts.js, business/business.js, business/dashkit.js +7 |
| `business/dash.json` | `tools/money/dash_build.py` | PC | business/dashkit.js, business/lab.js, jarvis/biz.js +4 |
| `business/decisions.json` | `engine/blitz_grad.py`, `engine/combo50k.py`, `engine/fleet_mgr.py` | PC | business/decide.js, business/plan.html, business/plan.js +17 |
| `business/fixture.json` | `tools/biz_publish.py` | - | business/business.js |
| `business/fleet_plan.json` | `tools/money/fleet_months.py` | - | business/businesscore.js, business/decide.js, business/ninety.js +2 |
| `business/forecast.json` | `tools/build_money_health.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs); site publish: tools/build_web_dashboard.py | business/mffu.js, jarvis/book.js, nq/accounts.js +1 |
| `business/goals.json` | `tools/money/goals_build.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | business/accounts.js, business/business.js, business/dashkit.js +18 |
| `business/handclose.json` | `tools/handclose_cost.py` | PC | business/handclose.html, main.js, nq/hccards.js |
| `business/lab.json` | `tools/learn_night.py`, `tools/world_build.py`, `tools/zeus_lab.py` | PC; cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | business/dashkit.js, business/lab.js, cities/world/ow-main.js |
| `business/pass.json` | `engine/pass_protocol.py` | PC | business/pass.js |
| `business/payday.json` | `tools/nqdash_export.py` | PC; cloud night: tools/learn_night.py; site publish: tools/build_web_dashboard.py | brain/brain.js, business/mffu.js, gate/arenas.js +9 |
| `business/plan.json` | `tools/money/fleet_plan.py`, `tools/money/money_plan.py` | - | business/plan.js, jarvis/anywhere-source.js, jarvis/book.js +6 |
| `business/shadow.json` | `tools/build_web_dashboard.py` | GitHub Actions (NOT running: workflows only run from main); PC; site publish: tools/build_web_dashboard.py | business/shadow.html, renaissance/intel/hubs/strategies.js, renaissance/intel/hubs/trading-hq.js |
| `business/week.json` | `tools/weekly_review.py` | PC; site publish: tools/build_web_dashboard.py | business/week.js, renaissance/intel/metrics.js |
| `business/work.json` | `agency/pricebook.py`, `tools/intel_build.py`, `tools/obsidian_world.py` | cloud night: tools/learn_night.py | business/work.js, jarvis/book.js |
| `chronos/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | chronos/chronos.js |
| `chrysos/fixture.json` | `tools/herald_build.py`, `tools/jarvis_search_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | chrysos/chrysos.js, cities/athens-villages.js |
| `cities/athens-fixture.json` | hand: test fixture | - | cities/athens-data.js, cities/athens-villages.js |
| `cities/brain-data.json` | `tools/build_brain_hub.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | cities/brain.js, cities/mind/mind.js |
| `cities/cities.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | cities/app.js, cities/atlas-entry.js, observatory/app.js |
| `cities/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | cities/app.js, cities/atlas-entry.js |
| `cities/hellas-builders.json` | hand: hand-written city content | - | cities/hellas-data.js |
| `cities/hellas-fixture.json` | hand: test fixture | - | cities/hellas-data.js |
| `cities/hub-data.json` | `tools/build_research_hub.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | cities/hub.js |
| `cities/jarvis.json` | `tools/cities_card.py` | - | jarvis/apps.js |
| `cities/lab-data.json` | `tools/build_strategy_lab.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | cities/hub-lab.js, cities/mind/mind.js |
| `cities/world/world.json` | `tools/world_build.py` | - | cities/world/index.html, cities/world/ow-main.js |
| `clio/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | clio/clio.js |
| `clio/hub.json` | `tools/research_hub.py` | cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | clio/clio.js, gate/omega-home.js, omega/athena.js +2 |
| `clio/jarvis.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | clio/index.html |
| `colosseum/extra.json` | `tools/colosseum_build.py` | - | colosseum/colosseum.js, colosseum/index.html |
| `colosseum/fixture.json` | hand: test fixture | - | colosseum/colosseum.js |
| `compass/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | compass/compass.js |
| `datacity/city.json` | `tools/world_build.py` | - | cities/datasets.js, cities/hellas-data.js, datacity/city.js +1 |
| `datacity/fixture.json` | `tools/datacity/report.py` | - | cities/athens-villages.js, datacity/city.js, datacity/map.html |
| `datacity/jarvis.json` | `tools/cronos/registry.py` | - | datacity/city.js, observatory/app.js |
| `datacity/plugins.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | datacity/data.js |
| `deepfield/data/skeptic.json` | hand: python -m deepfield run (deepfield/engine/export.py) | - | jarvis/reach.js |
| `deepfield/data/status.json` | `tools/intel_build.py` | - | jarvis/reach.js |
| `delphi/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | delphi/delphi.js |
| `demeter/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | demeter/demeter.js |
| `dionysus/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, dionysus/dionysus.js |
| `edge.json` | `tools/edge_health.py` | PC; cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | board/index.html, business/mffu.html, cities/world/ow-main.js +21 |
| `epilogue/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | epilogue/epilogue.js |
| `ergasterion/builders.json` | `tools/jarvis_search_build.py`, `tools/people_build.py` | site publish: tools/build_web_dashboard.py | ergasterion/ergasterion.js, ergasterion/ergasterioncore.js, jarvis/brain.js +4 |
| `ergasterion/fixture.json` | `tools/herald_build.py`, `tools/jarvis_search_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | ergasterion/ergasterion.js |
| `ergasterion/lessons.json` | `tools/ergasterion_build.py` | site publish: tools/build_web_dashboard.py | olympus/people-core.js, olympus/people-data.js |
| `ergasterion/queue.json` | `tools/build_web_dashboard.py`, `tools/ergasterion_build.py` | GitHub Actions (NOT running: workflows only run from main); PC; site publish: tools/build_web_dashboard.py | ergasterion/ergasterion.js, ergasterion/ergasterioncore.js, olympus/people-core.js +3 |
| `fates/fates.json` | `tools/site_refresh.py`, `tools/fates/build.py` | GitHub Actions (NOT running: workflows only run from main) | cities/datasets.js, fates/fates.js, omega/reactor.js |
| `fates/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | fates/fates.js |
| `fates/jarvis.json` | `tools/site_refresh.py` | - | hermes/data.js, jarvis/copilot.js, jarvis/jdata.js |
| `forum/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | forum/forum.js |
| `gallery/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | gallery/gallery.js |
| `gate/launch_day.json` | `tools/launch_day.py`, `tools/launch_card.py` | PC | gate/launch.js |
| `harmonia/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | harmonia/harmonia.js |
| `helios/fixture.json` | `tools/jarvis_search_build.py`, `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | helios/helios.js |
| `hephaestus/data.json` | `tools/hephaestus_build.py` | - | cities/datasets.js, ergasterion/ergasterion.js, ergasterion/ergasterioncore.js +3 |
| `hephaestus/fixture.json` | `tools/hephaestus_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | hephaestus/hephaestus.js |
| `hephaestus/jarvis.json` | `tools/hephaestus_build.py`, `tools/people_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | gate/gate.js |
| `hera/fixture.json` | `tools/herald_build.py`, `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, hera/hera.js |
| `herald/edition.json` | `tools/herald_build.py` | site publish: tools/build_web_dashboard.py | herald/herald.js, herald/index.html |
| `herald/editions/index.json` | `tools/herald_build.py` | site publish: tools/build_web_dashboard.py | herald/herald.js |
| `herald/fixture.json` | `tools/herald_build.py` | site publish: tools/build_web_dashboard.py | herald/herald.js |
| `hermes/demo.json` | `tools/hermes/build.py` | - | cities/athens-villages.js, hermes/data.js |
| `hermes/jarvis.json` | `tools/athena_build.py`, `tools/cronos/site.py`, `tools/hermes/build.py` | GitHub Actions (NOT running: workflows only run from main) | hermes/app.js |
| `hermes/wrapped.json` | `tools/hermes/__init__.py`, `tools/hermes/build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, hermes/data.js |
| `hestia/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | hestia/hestia.js |
| `hub/help.json` | hand: hand-written help text | - | hub/help.js |
| `hub/steps.json` | hand: hand-written setup steps | - | hub/steps.js, jarvis/biz.js |
| `hub/whatsnew.json` | hand: hand-written (what's new, written at each landing) | - | hub/whatsnew.js |
| `inbox/jarvis.json` | `tools/athena_build.py`, `tools/bridge_sync.py` | site publish: tools/build_web_dashboard.py | inbox/index.html |
| `jarvis/agents-now.json` | `tools/jarvis_search_build.py` | site publish: tools/build_web_dashboard.py | jarvis/brain.js, jarvis/skills3.js |
| `jarvis/bizpack/calllist.json` | `tools/bizpack_list.py` | - | jarvis/bizpack/core.js, jarvis/reach.js |
| `jarvis/fixit_feed.json` | `tools/jarvis_inbox.py` | - | jarvis/fixit.js |
| `jarvis/meaning-ask.json` | `tools/obsidian_parts.py` | - | jarvis/chain.js |
| `jarvis/meaning-vecs.json` | `tools/obsidian_parts.py` | - | jarvis/meaning-phone.js |
| `jarvis/search-index.json` | `tools/jarvis_search_build.py` | site publish: tools/build_web_dashboard.py | jarvis/answers.js, jarvis/brain.js, jarvis/jdata.js +4 |
| `jarvis/strategy-facts.json` | `tools/jarvis_facts_build.py` | site publish: tools/build_web_dashboard.py | jarvis/anywhere-point.js, jarvis/book.js, jarvis/brain.js +4 |
| `jarvis/voices/clips.json` | hand: tools/jarvis_voice/make_clips.mjs (the spoken clips, made once per voice) | - | jarvis/reach.js |
| `journal/edge.json` | `tools/journal_edge_build.py` | - | journal/edge.js |
| `journal/fixture.json` | `tools/biz_publish.py`, `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | journal/journal.js |
| `kairos/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | kairos/kairos.js |
| `kalshi/cloud_paper.json` | `tools/kalshi_cloud.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/book.js, jarvis/reach-facts.js, jarvis/reach.js +3 |
| `kalshi/k8.json` | `tools/kalshi_k8_feed.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | dionysus/dionysus.js, gate/gate.js, gate/omega-home.js +3 |
| `kalshi/rewards.json` | `tools/kalshi_rewards_paper.py` | PC | kalshi/kalshi.js, widget/olympus-widget.js |
| `kalshicity/edges.json` | `tools/jarvis_search_build.py`, `tools/pinakes_build.py`, `tools/verify_live.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, cities/hellas-data.js, dionysus/dionysus.js +7 |
| `kalshicity/fixture.json` | `tools/kalshi_demo.py` | - | kalshicity/kalshicity.js |
| `kalshicity/hypotheses.json` | `tools/world_build.py` | - | kalshicity/kalshicity.js |
| `kalshicity/learned.json` | `tools/kalshicity_learned.py` | - | dionysus/dionysus.js, jarvis/index.html, jarvis/jdata.js +4 |
| `kalshicity/learning_log.json` | `tools/verify_live.py` | - | inbox/inbox.js, jarvis/index.html, jarvis/jdata.js +2 |
| `kalshicity/ledger.json` | `tools/kalshi_scan.py`, `tools/money/sibyl_results.py` | GitHub Actions (NOT running: workflows only run from main); PC; site publish: tools/build_web_dashboard.py | jarvis/jdata.js |
| `kalshicity/suggestions.json` | `tools/kalshi_suggestions_build.py` | - | cities/hellas-data.js, dionysus/dionysus.js, sibyl/sibyl.js |
| `kalshicity/whatif.json` | `tools/kalshi_whatif.py` | GitHub Actions (NOT running: workflows only run from main) | dionysus/dionysus.js |
| `kalshilab/data/paper.json` | `research/wave26/s-orbdeep/paper.py` | - | jarvis/reach.js |
| `kalshilab/data/scan.json` | `tools/intel_build.py` | - | jarvis/reach.js |
| `kalshilab/data/state.json` | `tools/intel_build.py` | - | jarvis/anywhere-source.js, jarvis/reach.js |
| `kratos/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | kratos/kratos.js |
| `kronos/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, kronos/kronos.js |
| `labyrinth/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | labyrinth/labyrinth.js |
| `ledger/fixture.json` | `agency/pricebook.py`, `tools/biz_publish.py`, `tools/kalshi_demo.py` | - | cities/athens-villages.js, ledger/ledger.js |
| `ledger/rules.json` | `tools/ledger_rules.py` | - | aegis/aegis.js, argo/argo.js, compass/compass.js +20 |
| `lyceum/fixture.json` | `tools/herald_build.py`, `tools/jarvis_search_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | lyceum/lyceum.js |
| `memelab/data/money.json` | hand: the Meme lab's paper answer (memelab/, no wallet, no real money) | - | jarvis/reach.js |
| `memelab/data/paper.json` | `research/wave26/s-orbdeep/paper.py` | - | jarvis/reach.js |
| `memelab/data/tests.json` | `research/blitz/learn.py` | cloud night: tools/learn_night.py | jarvis/reach.js |
| `mercury/fixture.json` | `tools/herald_build.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, mercury/mercury.js |
| `mint/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, jarvis/home-data.js, mint/mint.js |
| `mintcity/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | mintcity/mintcity.js |
| `moirai/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | moirai/moirai.js |
| `nemesis/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | nemesis/nemesis.js |
| `nike/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | nike/nike.js |
| `nq/bias.json` | `tools/bias_build.py` | cloud night: tools/learn_night.py | jarvis/reach.js, nq/biascard.js, nq/x-market.js +1 |
| `nq/brief.json` | `tools/premarket_brief.py` | PC; cloud runner: research/runner/JOBS.md (Claude scheduled jobs); site publish: tools/build_web_dashboard.py | brain/brain.js, gate/arenas.js, gate/omega-home.js +35 |
| `nq/core.json` | `tools/core_build.py` | PC; cloud night: tools/learn_night.py | nq/x-core.js, renaissance/dataroom/core.js |
| `nq/data_health.json` | `tools/data_brain_build.py`, `tools/intel_build.py`, `tools/intel_ops_build.py` | - | jarvis/book.js, jarvis/reach-facts.js, jarvis/reach.js +10 |
| `nq/dataroom.json` | `tools/dataroom_build.py` | - | jarvis/anywhere-source.js, jarvis/reach.js, jarvis/visuals.js +9 |
| `nq/december.json` | `tools/december_plan.py` | - | nq/december.js, nq/x-market.js, nq/x-ports.js +1 |
| `nq/district.json` | `tools/core_build.py` | PC; cloud night: tools/learn_night.py | nq/x-core.js |
| `nq/dol_hub.json` | `tools/dol_hub_export.py` | - | nq/dol.js |
| `nq/econ_calendar.json` | `tools/econ_calendar.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | gate/omega-home.js, nq/markets.js, nq/mktcore.js +11 |
| `nq/execlab.json` | `tools/execlab.py` | - | renaissance/intel/hubs/trading-performance.js |
| `nq/fixture.json` | `tools/olympus_map_build.py`, `tools/pantheon/build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | board/payready_mount.js, nq/index.html, nq/nq.js +2 |
| `nq/holdclose_table.json` | `engine/holdclose.py`, `research/holdclose/build_table.py` | PC | main.js, nq/hccards.js |
| `nq/howto.json` | `tools/nq_howto_build.py` | - | nq/index.html, nq/nq.js, nq/v5.html |
| `nq/hubs/auctions.json` | `tools/hubs/auctions_build.py` | - | jarvis/reach.js |
| `nq/hubs/barrel.json` | `tools/hubs/barrel_build.py` | - | jarvis/reach.js |
| `nq/hubs/bell.json` | `tools/hubs/bell_build.py`, `tools/hubs/crawler_build.py` | GitHub Actions (NOT running: workflows only run from main); cloud night: tools/hubs/nightly.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/connect.js, jarvis/reach.js, renaissance/data.js |
| `nq/hubs/bigmoney.json` | `tools/hubs/bigmoney_build.py` | - | jarvis/reach.js |
| `nq/hubs/brain_summary.json` | `tools/learn_night.py`, `tools/obsidian_world.py` | PC; cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/book.js, jarvis/connect.js, jarvis/reach.js +3 |
| `nq/hubs/bubble.json` | `tools/hubs/bubble_build.py` | - | jarvis/reach.js |
| `nq/hubs/canyon.json` | `tools/hubs/canyon_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/chips.json` | `tools/hubs/chips_build.py` | - | jarvis/reach.js |
| `nq/hubs/closemath.json` | `tools/hubs/closemath_build.py` | - | jarvis/reach.js |
| `nq/hubs/crawler.json` | `tools/hubs/crawler_build.py`, `tools/obsidian_world.py` | GitHub Actions (NOT running: workflows only run from main); cloud night: tools/hubs/nightly.py; cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/book.js, jarvis/connect.js, jarvis/reach-facts.js +4 |
| `nq/hubs/cryptopulse.json` | hand: tools/hubs/cryptopulse_build.py (tools/hubs/nightly.py) | - | jarvis/reach.js |
| `nq/hubs/daydna.json` | `tools/hubs/daydna_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/dayplan.json` | `tools/hubs/build_dayplan.py` | - | jarvis/anywhere-source.js, jarvis/book.js, jarvis/coach/coach.js +9 |
| `nq/hubs/dollar.json` | hand: tools/hubs/dollar_build.py (tools/hubs/nightly.py) | - | jarvis/reach.js |
| `nq/hubs/earnings.json` | `tools/hubs/earnings_build.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/anywhere-source.js, jarvis/book.js, jarvis/connect.js +8 |
| `nq/hubs/economy.json` | hand: tools/hubs/economy_build.py (tools/hubs/nightly.py) | - | jarvis/reach.js |
| `nq/hubs/edge.json` | `tools/hubs/build_edge.py` | - | jarvis/book.js, jarvis/connect.js, jarvis/reach.js |
| `nq/hubs/engine.json` | `tools/hubs/engine_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/evals.json` | `tools/hubs/evals_build.py` | - | jarvis/reach.js |
| `nq/hubs/events.json` | `tools/hubs/events_build.py` | - | jarvis/anywhere-source.js, jarvis/book.js, jarvis/reach-facts.js +9 |
| `nq/hubs/expiry.json` | `tools/hubs/expiry_build.py` | - | jarvis/reach.js |
| `nq/hubs/fedvoice.json` | `tools/hubs/fedvoice_build.py` | - | jarvis/reach.js |
| `nq/hubs/flood.json` | `tools/hubs/flood_build.py` | - | jarvis/reach.js |
| `nq/hubs/gamma.json` | `tools/hubs/gamma_build.py` | cloud night: tools/hubs/nightly.py | jarvis/anywhere-source.js, jarvis/book.js, jarvis/coach/coach.js +12 |
| `nq/hubs/graveyard.json` | `tools/hubs/graveyard_build.py` | - | jarvis/reach.js |
| `nq/hubs/headlines.json` | `tools/hubs/headlines_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/index.json` | `tools/hubs/nightly.py` | cloud night: tools/hubs/nightly.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/biz.js, jarvis/connect.js, jarvis/reach.js +3 |
| `nq/hubs/insiders.json` | `tools/hubs/insiders_build.py` | - | jarvis/reach.js, renaissance/hubs/s_insiders.js |
| `nq/hubs/intermarket.json` | `tools/hubs/build_intermarket.py` | - | jarvis/book.js, jarvis/connect.js, jarvis/reach-facts.js +7 |
| `nq/hubs/liq_walls.json` | `tools/hubs/liq_walls_build.py` | - | jarvis/book.js, jarvis/reach.js |
| `nq/hubs/liquidity.json` | `tools/hubs/build_liquidity.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/anywhere-source.js, jarvis/book.js, jarvis/coach/coach.js +12 |
| `nq/hubs/localmap.json` | `tools/hubs/localmap_build.py` | - | jarvis/reach.js |
| `nq/hubs/magnets.json` | `tools/hubs/magnets_build.py` | - | jarvis/reach.js |
| `nq/hubs/margin.json` | `tools/hubs/margin_build.py` | - | jarvis/reach.js |
| `nq/hubs/mood.json` | `tools/hubs/mood_build.py` | - | jarvis/reach.js, renaissance/hubs/s_mood.js, renaissance/hubs/strip.js |
| `nq/hubs/newbiz.json` | `tools/hubs/newbiz_build.py` | - | jarvis/reach.js |
| `nq/hubs/news.json` | `tools/hubs/build_news.py` | - | jarvis/book.js, jarvis/connect.js, jarvis/reach.js +2 |
| `nq/hubs/nqbeat.json` | `tools/hubs/heartbeat_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/oddsboard.json` | `tools/hubs/oddsboard_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/opening.json` | `tools/hubs/opening_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/orderflow.json` | `tools/hubs/build_orderflow.py` | - | jarvis/anywhere-source.js, jarvis/book.js, jarvis/coach/coach.js +4 |
| `nq/hubs/overnight.json` | `tools/hubs/overnight_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/portfolio.json` | `tools/money/portfolio.py` | cloud night: tools/hubs/nightly.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/anywhere-source.js, jarvis/book.js, jarvis/reach.js +2 |
| `nq/hubs/power.json` | `tools/hubs/power_build.py` | - | jarvis/reach.js |
| `nq/hubs/rates.json` | `tools/hubs/rates_build.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/anywhere-source.js, jarvis/book.js, jarvis/connect.js +9 |
| `nq/hubs/release.json` | `tools/hubs/release_build.py` | - | jarvis/reach.js |
| `nq/hubs/research.json` | `tools/hubs/research_build.py` | - | jarvis/book.js, jarvis/reach-facts.js, jarvis/reach.js +11 |
| `nq/hubs/river.json` | `tools/hubs/river_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/roundnum.json` | `tools/hubs/roundnum_build.py` | - | jarvis/reach.js |
| `nq/hubs/scores.json` | `tools/brain_accuracy.py` | - | jarvis/book.js, jarvis/connect.js, jarvis/reach-facts.js +4 |
| `nq/hubs/seasons.json` | `tools/hubs/seasons_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/hubs/shortside.json` | `tools/hubs/shortside_build.py` | - | jarvis/reach.js, renaissance/hubs/s_shortside.js |
| `nq/hubs/skyline.json` | `tools/hubs/skyline_build.py` | - | jarvis/reach.js |
| `nq/hubs/spider_signals.json` | `tools/hubs/spider_calls.py` | cloud night: tools/hubs/nightly.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/book.js, jarvis/reach.js |
| `nq/hubs/stock_factors.json` | `tools/stocks/common.py` | - | jarvis/book.js |
| `nq/hubs/storm.json` | `tools/hubs/storm_build.py` | - | jarvis/reach.js |
| `nq/hubs/stress.json` | `tools/hubs/stress_build.py` | - | jarvis/reach.js |
| `nq/hubs/terrain.json` | `tools/hubs/nightly.py`, `tools/hubs/terrain_vol_build.py`, `tools/intel_build.py` | cloud night: tools/hubs/nightly.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/anywhere-source.js, jarvis/book.js, jarvis/reach.js +4 |
| `nq/hubs/tide.json` | `tools/hubs/tide_build.py` | - | jarvis/reach.js |
| `nq/hubs/titans.json` | `tools/hubs/titans_build.py` | - | jarvis/reach.js |
| `nq/hubs/today_grade.json` | `tools/hubs/grade_all.py` | cloud night: tools/hubs/nightly.py | jarvis/book.js, jarvis/connect.js, jarvis/reach.js +4 |
| `nq/hubs/trades.json` | `tools/hubs/trades_build.py` | - | jarvis/reach.js |
| `nq/hubs/tradesky.json` | `tools/hubs/tradesky_build.py` | - | jarvis/reach.js |
| `nq/hubs/twin_days.json` | `tools/hubs/twin_days_build.py` | - | jarvis/book.js, jarvis/connect.js, jarvis/reach.js +5 |
| `nq/hubs/twins.json` | `tools/hubs/build_twins.py` | - | jarvis/book.js, jarvis/connect.js |
| `nq/hubs/vol.json` | `tools/hubs/terrain_vol_build.py`, `tools/intel_build.py`, `tools/intel_ops_build.py` | cloud night: tools/hubs/nightly.py | jarvis/anywhere-source.js, jarvis/book.js, jarvis/coach/coach.js +12 |
| `nq/hubs/wall.json` | `tools/hubs/wall_build.py` | - | renaissance/data.html, renaissance/intel/wall.js |
| `nq/hubs/wallet.json` | `tools/hubs/wallet_build.py` | - | jarvis/reach.js |
| `nq/hubs/web.json` | `tools/hubs/web_build.py` | - | jarvis/reach.js, renaissance/hubs/s_web.js, renaissance/hubs/strip.js |
| `nq/hubs/worldclock.json` | `tools/hubs/worldclock_build.py` | - | jarvis/reach.js, renaissance/hubs/strip.js |
| `nq/liquidity_draws.json` | `tools/liquidity_draws.py` | - | nq/x-market.js, renaissance/dataroom/core.js |
| `nq/lit_regime.json` | `tools/lit_regime.py` | cloud night: tools/learn_night.py | jarvis/coach/coach.js, nq/lit_regime.js, nq/terminal.js +3 |
| `nq/markets_daily.json` | `tools/nqdash_export.py` | PC; cloud night: tools/learn_night.py; site publish: tools/build_web_dashboard.py | jarvis/talk.js, jarvis/visuals.js, nq/markets.js +7 |
| `nq/missed_ledger.json` | `tools/learn_night.py`, `tools/missed_ledger.py` | PC; cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/book.js, jarvis/coach/coach.js, jarvis/coach/lessons.js +5 |
| `nq/news_week.json` | `tools/nqdash_export.py` | PC; cloud night: tools/learn_night.py; site publish: tools/build_web_dashboard.py | jarvis/act.js, jarvis/biz.js, jarvis/book.js +26 |
| `nq/of_days.json` | `tools/build_of_days.py` | - | nq/orderflow-live.js, nq/terminal.js, omega/cortex.js +5 |
| `nq/of_room.json` | `tools/build_of_room.py` | cloud night: tools/learn_night.py | jarvis/reach.js, nq/nqchart.js, nq/orderflow.js +6 |
| `nq/of_strip.json` | `tools/build_of_room.py` | cloud night: tools/learn_night.py | nq/chartdata.js, nq/nqchart.js, nq/orderflow-live.js +6 |
| `nq/payfan.json` | `tools/payfan_build.py` | cloud night: tools/learn_night.py | nq/payfan.js |
| `nq/payfan_paths.json` | `tools/payfan_build.py` | cloud night: tools/learn_night.py | nq/x-core.js, renaissance/dataroom/core.js |
| `nq/plan12.json` | `research/handoff/2026-11-27/night-nq-accounts/make_plan12.py` | - | nq/accounts.js |
| `nq/ports.json` | `tools/nq_ports.py` | cloud night: tools/learn_night.py | nq/ports.js, nq/story.js, nq/x-journal.js +4 |
| `nq/replay/index.json` | `tools/build_replay.py`, `tools/data_brain_build.py`, `tools/mockups_build.py` | cloud night: tools/learn_night.py | jarvis/coach/coach.js, jarvis/reach.js, nq/chartdata.js +7 |
| `nq/roi.json` | `tools/roi_build.py` | cloud night: tools/learn_night.py | jarvis/book.js, nq/accounts.js, nq/roi.js +1 |
| `nq/roi_ledger.json` | `tools/roi_build.py` | cloud night: tools/learn_night.py | nq/roiledger.js, nq/x-accounts.js, renaissance/intel/hubs/_names.js +3 |
| `nq/strategies.json` | `tools/olympus_map_build.py` | - | nq/strategies.js |
| `nq/strats/atlas.json` | hand: tools/build_strats.py (one file per strategy, the name is built at run time) | - | jarvis/coach/coach.js |
| `nq/strats/lit.json` | `tools/build_strats.py` | cloud night: tools/learn_night.py | jarvis/coach/coach.js |
| `nq/thoughts/index.json` | `tools/nq_thoughts.py` | cloud night: tools/learn_night.py | nq/story.js |
| `nq/threads.json` | `tools/threads_build.py` | - | renaissance/data.html, renaissance/data.js, renaissance/intel/metrics.js +1 |
| `nq/trainer/index.json` | `tools/replay_build.py` | - | jarvis/reach.js, nq/trainer.js |
| `nq/updates.json` | `tools/gh_publish.py` | GitHub Actions (NOT running: workflows only run from main); cloud night: tools/hubs/nightly.py; site publish: tools/build_web_dashboard.py | gate/omega-home.js, nq/x-updates.js, omega/briefing.js +6 |
| `nq/week_review.json` | `tools/week_review.py`, `tools/fates/live.py` | cloud night: tools/learn_night.py | business/mffu.js, jarvis/act.js, jarvis/anywhere-source.js +26 |
| `nq/weekahead.json` | `tools/weekahead.py` | cloud night: tools/learn_night.py | nq/weekahead.js, nq/x-market.js, nq/x-ports.js |
| `nq/worlds_bars.json` | `tools/worlds_bars.py` | - | nq/lab-fx10-hero3d.html, nq/x-worlds-landm.js, omega/tradedata.js |
| `nq/x-brain-demo.json` | hand: demo data (shown only when the real file is missing) | - | nq/x-brain-mini.js, nq/x-brain.js |
| `nq/x-perf.fixture.json` | hand: test fixture | - | nq/x-perf.js |
| `nq/x-system-demo.json` | hand: demo data (shown only when the real file is missing) | - | nq/x-system.js, nq/x-updates.js |
| `odeon/trades.json` | `tools/odeon_export.py`, `tools/pinakes_build.py` | GitHub Actions (NOT running: workflows only run from main); site publish: tools/build_web_dashboard.py | apollo/apollo.js, apollo/index.html, brain/brain.js +34 |
| `odeon/trades_lite.json` | `tools/odeon_export.py` | GitHub Actions (NOT running: workflows only run from main) | compass/compass.js, jarvis/jdata.js, journal/edge.js +4 |
| `oikos/fixture.json` | `tools/jarvis_search_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | oikos/oikos.js |
| `olympus/people.json` | `tools/build_web_dashboard.py`, `tools/people_build.py` | GitHub Actions (NOT running: workflows only run from main); PC; site publish: tools/build_web_dashboard.py | jarvis/brain.js, jarvis/jdata.js, olympus/people-data.js +1 |
| `olympus/polis-demo.json` | `tools/polis_build.py` | site publish: tools/build_web_dashboard.py | olympus/polis-life-lab.html, olympus/polis-life.js, polis/index.html |
| `olympus/polis.json` | `tools/polis_build.py` | site publish: tools/build_web_dashboard.py | olympus/polis-life-lab.html, olympus/polis-life.js, polis/index.html |
| `olympus/sla.json` | `tools/build_web_dashboard.py` | GitHub Actions (NOT running: workflows only run from main); PC; site publish: tools/build_web_dashboard.py | gate/omega-home.js, olympus/asof.js, omega/briefing.js +2 |
| `omega/data/atomic.json` | `research/atomic/experiments.py`, `research/atomic/report.py` | - | omega/cortex.js |
| `omega/data/backlog.json` | `tools/intel_build.py`, `tools/omega/backlog_build.py` | - | gate/omega-home.js, omega/briefing.js, omega/omega.js |
| `omega/data/nemesis.json` | `research/atomic/round2.py` | - | omega/hades.js |
| `omega/data/shipped.json` | `tools/intel_build.py` | - | omega/omega.js |
| `oracle/demo_day.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | oracle/demo.js |
| `oracle/prophecy.json` | `tools/oracle_prophecy_stats.py` | - | observatory/app.js, oracle/data.js |
| `pantheon/fixture.json` | `tools/pantheon/build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | pantheon/pantheoncore.js |
| `pantheon/jarvis.json` | `tools/site_refresh.py` | - | pantheon/pantheon.js |
| `pantheon/pantheon.json` | `tools/site_refresh.py` | - | cities/datasets.js, datacity/city.js, forum/forum.js +5 |
| `pantheon/states.json` | `tools/site_refresh.py` | - | cities/datasets.js |
| `pc_off.json` | `tools/money/goals_build.py`, `tools/run_everything.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | board/board.js, business/mffu.js, jarvis/book.js +21 |
| `pheme/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | pheme/pheme.js |
| `pheme/stats.json` | `tools/pheme_build.py` | - | pheme/index.html, pheme/pheme.js |
| `pillars/pillars-data.json` | `tools/build_pillars.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | brain/brain.js, pillars/data.js, pillars/pillars.js +1 |
| `pinakes/catalog.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | pinakes/index.html, pinakes/pinakes.js |
| `pinakes/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | pinakes/pinakes.js |
| `planner/fixture.json` | `tools/biz_publish.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | planner/planner.js |
| `plutus/jarvis.json` | `tools/ares_plutus_build.py`, `tools/athena_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | gate/gate.js, plutus/plutus.js |
| `plutus/plans.json` | `tools/money_scoreboard.py`, `tools/obsidian_pack.py`, `tools/verify_live.py` | - | cities/datasets.js, plutus/plutus.js, plutus/plutuscore.js +1 |
| `plutus/roadmap.json` | `tools/money_roadmap.py` | - | cities/athens-villages.js, demeter/demeter.js, hera/hera.js +3 |
| `pnyx/fixture.json` | `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | pnyx/pnyx.js |
| `polis/fixture.json` | `tools/herald_build.py` | site publish: tools/build_web_dashboard.py | polis/polis.js, polis/poliscore.js |
| `polis/jarvis.json` | `tools/herald_build.py` | site publish: tools/build_web_dashboard.py | polis/polis.js |
| `prometheus/forge.json` | `tools/prometheus/forge.py` | GitHub Actions (NOT running: workflows only run from main) | cities/datasets.js, ergasterion/ergasterion.js, ergasterion/ergasterioncore.js +4 |
| `prometheus/jarvis.json` | `tools/prometheus/forge.py` | GitHub Actions (NOT running: workflows only run from main) | prometheus/forge.js |
| `push_relay.json` | `engine/push.py`, `tools/pinakes_build.py` | PC; site publish: tools/build_web_dashboard.py | alerts.js, jarvis/push-sw.js, jarvis/push-ui.js +1 |
| `pythia/events.json` | `tools/money/pythia_dates.py` | - | cities/athens-villages.js, helios/helios.js, helios/riskweek.js +9 |
| `pythia/fixture.json` | `tools/herald_build.py`, `tools/jarvis_search_build.py`, `tools/olympus_map_build.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, pythia/pythia.js |
| `renaissance/agency_bot.json` | `agency/bot.py` | - | agency/hq.js, jarvis/anywhere-source.js, jarvis/book.js +14 |
| `renaissance/databrain.json` | `tools/data_brain_build.py` | - | jarvis/reach.js, renaissance/data.js, renaissance/intel/mind.js |
| `renaissance/hubs/giant/brain.json` | `tools/obsidian_parts.py` | - | jarvis/reach.js |
| `renaissance/hubs/worldland.json` | hand: Natural Earth 1:50m land (public domain), simplified once; it never changes | - | renaissance/hubs/s_worldclock.js |
| `renaissance/intel/data/trade-events.json` | hand: tools/intel_trade_build.py | - | renaissance/intel/hubs/_trade.js |
| `renaissance/intel/data/trade-form.json` | hand: tools/intel_trade_build.py | - | renaissance/intel/hubs/_trade.js |
| `renaissance/intel/events.json` | `tools/intel_build.py` | - | renaissance/intel/core.js, renaissance/intel/metrics.js, renaissance/intel/mind.js +1 |
| `renaissance/intel/registry.json` | `tools/obsidian_parts.py`, `tools/intel_build.py` | - | jarvis/reach.js, renaissance/intel/core.js, renaissance/intel/observatory.js +1 |
| `renaissance/intel/sources.json` | `tools/intel_build.py` | - | renaissance/intel/core.js, renaissance/intel/landing.js, renaissance/intel/metrics.js +1 |
| `renaissance/kgraph.json` | `tools/kgraph_build.py` | - | renaissance/brainview.html, renaissance/brainview.js, renaissance/data.js +8 |
| `renaissance/trading_state.json` | `tools/intel_build.py`, `tools/payfan_build.py` | cloud night: tools/learn_night.py | business/mffu.js, jarvis/book.js, jarvis/reach-facts.js +12 |
| `research/foundry/leaderboard.json` | `tools/hubs/graveyard_build.py`, `research/foundry/s-gatecheck/gatecheck.py`, `tools/foundry/run.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | jarvis/anywhere-source.js, jarvis/book.js, jarvis/know.js +8 |
| `research/hub.json` | `tools/research_hub.py`, `tools/world_build.py` | cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | cities/world/ow-main.js, jarvis/book.js, jarvis/reach-facts.js +11 |
| `sibyl/fixture.json` | `tools/jarvis_search_build.py`, `tools/olympus_map_build.py`, `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | cities/athens-villages.js, sibyl/sibyl.js |
| `sibyl/suggestions_fixture.json` | hand: test fixture | - | sibyl/sibyl.js |
| `status_feed.json` | `tools/pc_report.py (PC: the topic names; posts go to ntfy)` | PC | aegis/ops.js, board/board.js, brain/brain.js +76 |
| `stoa/fixture.json` | `tools/pinakes_build.py` | site publish: tools/build_web_dashboard.py | stoa/stoa.js |
| `symposium/fixture.json` | hand: test fixture | - | symposium/symposium.js |
| `trading/bands.json` | `tools/build_money_health.py` | cloud runner: research/runner/JOBS.md (Claude scheduled jobs); site publish: tools/build_web_dashboard.py | trading/health.js |
| `trading/fixture.json` | `tools/biz_publish.py`, `tools/herald_build.py`, `tools/olympus_map_build.py` | site publish: tools/build_web_dashboard.py | trading/index.html, trading/trading.js |
| `trading/leaks.json` | `tools/hubs/nightly.py`, `tools/leak_ledger.py` | cloud night: tools/hubs/nightly.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | renaissance/dataroom/core.js, trading/trading.js |
| `trading/trades.json` | `tools/trading_export.py` | cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | business/mffu.js, jarvis/anywhere-source.js, jarvis/book.js +38 |
| `tree/demo.json` | `tools/strategytree/demo.py` | - | tree/app.js |
| `tree/jarvis.json` | `agency/publish.py`, `tools/athena_build.py`, `tools/cronos/run.py` | GitHub Actions (NOT running: workflows only run from main) | tree/app.js |
| `tree/tree.json` | `tools/strategytree/__main__.py`, `tools/strategytree/report.py` | - | cities/datasets.js, tree/app.js |
| `why/why.json` | `tools/learn_night.py`, `tools/win_loss_anatomy.py` | PC; cloud night: tools/learn_night.py; cloud runner: research/runner/JOBS.md (Claude scheduled jobs) | trading/index.html, trading/trading.js, why/index.html +1 |
| `world/fixture.json` | hand: test fixture | - | world/worlddata.js |

### Loaded by a page but not a file in the repo

Built at publish time (home.json, data.json, money/*, day/*, me/*: tools/build_web_dashboard.py / the PC's publish), fetched from a branch at publish (cronos/status.json), a phone-only cache, or a model file of the voice engine. Listed so a dead link is seen.

- `../alerts.json` (cities/athens-data.js, cities/athens-villages.js)
- `../app/file.json` (pinakes/pinakescore.js)
- `../cronos/status.json` (argus/argus.js, ergasterion/ergasterion.js)
- `../data.json` (ares/ares.js, argus/argus.js)
- `../datacity/discoveries.json` (hermes/data.js)
- `../day/day.json` (jarvis/jdata.js, olympus/day.js)
- `../day/inbox.json` (olympus/day.js, planner/planner.js)
- `../home.json` (aegis/aegis.js, ares/aresdesk.js)
- `../kalshi.json` (cities/datasets.js, dionysus/dionysus.js)
- `../me/health.json` (jarvis/jdata.js)
- `../money/arbiter.json` (arbiter/arbiter.js, olympus/people-core.js)
- `../money/chrysos.json` (chrysos/chrysos.js, cities/athens-villages.js)
- `../money/household.json` (jarvis/jdata.js, oikos/household.js)
- `../money/index.json` (cities/athens-data.js, cities/athens-villages.js)
- `../money/mercury.json` (cities/athens-villages.js, mercury/mercury.js)
- `../money/oikos.json` (oikos/oikos.js, olympus/people-core.js)
- `../money/scoreboard.json` (ledger/ledger.js)
- `../money/sibyl.json` (cities/athens-villages.js, dionysus/dionysus.js)
- `../money/sibyl_forward.json` (dionysus/dionysus.js, sibyl/sibyl.js)
- `../money/truth.json` (business/business.js, ledger/ledger.js)
- `../writeups/index.json` (clio/clio.js)
- `./business.json` (business/business.js)
- `./dev-data.json` (fx/dev.html)
- `./dev-runs.json` (fx/dev.html)
- `./file.json` (pinakes/pinakescore.js)
- `./history.json` (renaissance/livechart/kit.js)
- `./my_leads.json` (agency/agency.js)
- `./sky.json` (polis/polis.js)
- `accounts.json` (renaissance/intel/hubs/_names.js)
- `bars.json` (nq/chartzoom.js)
- `brain_summary.json` (renaissance/hubs/s_obsidian.js, renaissance/hubs/s_scout.js)
- `clips.json` (jarvis/voice-studio.js)
- `crawler.json` (renaissance/hubs/s_web3d.js)
- `cronos/status.json` (ergasterion/ergasterioncore.js, olympus/people-core.js)
- `data.json` (home_feed.js, main.js)
- `data/econ_calendar.json` (omega/equinox.js)
- `data/queue.json` (renaissance/intel/hubs/quant-research.js)
- `data/status.json` (renaissance/intel/hubs/quant-research.js)
- `data/strategies.json` (renaissance/intel/hubs/strategies.js)
- `data/unknown.json` (renaissance/intel/hubs/market-discoveries.js)
- `day/day.json` (jarvis/jdata.js)
- `deep-field-research.json` (deepfield/pages/analyst.js)
- `deepfield-research-backup.json` (deepfield/pages/settings.js)
- `dev-runs.json` (fx/devshot.js)
- `events.json` (datacity/arena/main.js)
- `features.json` (deepfield/core/exp.worker.js)
- `giant/brain.json` (renaissance/hubs/giant/mind.js)
- `handoff/agents_now.json` (ergasterion/ergasterioncore.js, olympus/people-core.js)
- `holo.json` (holo.js)
- `holo_hist.json` (holo.js)
- `home.json` (compass/compass.js, ergasterion/ergasterioncore.js)
- `index.json` (nq/brainnow.js, nq/todaycard.js)
- `intake.json` (agency/ads/pack.js)
- `intel.json` (intel.js)
- `intel/events.json` (renaissance/intel/hubs/olympus-activity.js)
- `jarvis.json` (hub/hub.js, jarvis/apps.js)
- `kalshi.json` (cities/datasets.js, cities/world/ow-main.js)
- `kgraph.json` (renaissance/intel/hubs/_names.js)
- `kit.json` (kalshi/kalshi.js)
- `lab_pc.json` (business/lab.js)
- `lead.json` (renaissance/dataroom/panels.js)
- `learned.json` (hub/zeus.js)
- `levels.json` (renaissance/dataroom/s_pulse.js)
- `liquidity.json` (nq/x-ports.js)
- `live_model.json` (ai.js)
- `live_model_lit.json` (prometheus/forge.js)
- `livechart/today.json` (renaissance/livechart/page.js)
- `me/health.json` (jarvis/jdata.js, jarvis/skills.js)
- `me/me.json` (gate/gate.js, hub/me.js)
- `mnemosyne-journal.json` (journal/journal.js)
- `money/household.json` (jarvis/jdata.js, jarvis/skills.js)
- `money/index.json` (compass/compass.js, jarvis/jdata.js)
- `money/scoreboard.json` (gate/gate.js, hub/hub.js)
- `money/truth.json` (gate/omega-home.js, jarvis/now.js)
- `nightly/data.json` (agency/live/row.js)
- `nq-now-cache.json` (widget/nq-now.js)
- `nq/x.json` (renaissance/intel/hubs/ops-kit.js)
- `olympus-observatory-review.json` (observatory/app.js)
- `olympus-requests.json` (symposium/symposium.js)
- `olympus-widget-cache.json` (widget/olympus-widget.js)
- `optional.json` (nq/hero3d.js)
- `pinakes-views.json` (pinakes/pinakes.js)
- `push_key.json` (main.js)
- `replay/index.json` (deepfield/core/feed.js)
- `research/flowbase/KNOWLEDGE.json` (renaissance/intel/hubs/_names.js, renaissance/intel/hubs/discoveries.js)
- `research/lab/edge_health.json` (renaissance/intel/hubs/_names.js)
- `research/leaks/ledger.json` (renaissance/intel/hubs/_names.js)
- `research/learn/brain_state.json` (renaissance/intel/hubs/_names.js)
- `research/learn/insights.json` (pillars/pillars.js)
- `research/learn_queue.json` (renaissance/intel/hubs/_names.js, renaissance/intel/hubs/research-hq.js)
- `research/lit/mffu_rules.json` (mind/starter/starter_pack.js)
- `research/mind/example.json` (olympus/people-core.js)
- `research/mnemosyne/registry.json` (renaissance/intel/hubs/_names.js, renaissance/intel/hubs/olympus-evolution.js)
- `research/ops/perf_budget.json` (renaissance/intel/hubs/system-health.js)
- `research/ops/risks.json` (renaissance/intel/hubs/system-health.js)
- `research/props/roadmap.json` (plutus/roadmapfallback.js)
- `roi.json` (renaissance/intel/hubs/_names.js)
- `rules.json` (datacity/arena/main.js)
- `sessions.json` (deepfield/core/exp.worker.js)
- `shingles.json` (agency/demos/storm/roof.js, agency/f/kit/storm/roof.js)
- `sky.json` (polis/polis.js, polis/poliscore.js)
- `summary.json` (agency/hq.js, renaissance/agency-show.js)
- `tape.json` (agency/demos/decks/decks.js, agency/f/kit/decks/decks.js)
- `tools/web_public/aegis/data/coverage.json` (aegis/ops.js)
- `tools/web_public/aegis/data/market_state.json` (aegis/ops.js)
- `tools/web_public/athena/library.json` (mind/starter/starter_pack.js)
- `tools/web_public/plutus/plans.json` (mind/starter/starter_pack.js)
- `trades.json` (nq/x-features.js, nq/x-ports.js)
- `updates.json` (renaissance/intel/hubs/_names.js)
- `x.json` (datacity/data.js)

<!-- data_flow.py: generated above -->
