# PROJECT ASCEND: audit of Olympus (2026-12-09, branch day-ascend-home, base pc 9a7a3a06a)

Read from the code, not guessed. The data ages come from the **published** site (the local Pages clone, last publish 2026-12-09 02:41 UTC),
measured against 2026-12-09 06:00 UTC by the newest date field inside each JSON. "no date" = the file has no date field (look at its
`upto` / the source instead). Re-run: `scratchpad/ascwork/inv2.py <worktree> <pages clone>` (one-off script, not in the repo).

## 1. Top findings (read this first)

| # | Finding | Where | Fix (who) |
|---|---|---|---|
| 1 | **Home showed a big red number.** "Net so far" (−$91.80, 34 px, red) led the Financial overview, while the only cash out is eval fees (money invested in the business). No real trading loss exists: trading happens on MFFU sim/eval accounts. | `renaissance/home.html` + `ren-live.js` | Fixed in this branch (Obsidian 2.0 Home, section 2) |
| 2 | **"Recurring $0/mo" was hard-coded**, not data (`ren-live.js flat(): f['money.recurring'] = '$0'`). The Agency tile ("5 demo sites ready", a 2 % meter) and the opener's "Mercury $0 / mo" door are hard-coded too. | `renaissance/ren-live.js`, `home.html`, `index.html` | Home: fixed (subscriptions now "entered by you" or "none entered"). Opener door: still static (true today, $0) |
| 3 | **Since 2026-12-08 ~70 old app folders are hidden.** `olympus/gate-nav.js` sends every app outside KEEP (`renaissance nq journal ledger planner jarvis business oracle settings kalshi agency alerts widget pc`) to `renaissance/home.html`; only `?stay=1` opens them. Their tests still run (webdriver is exempt), so a green suite says nothing about what the owner sees. | `olympus/gate-nav.js` line 21 | Lead: decide per app (merge / delete from tests / keep hidden). Table in section 2 |
| 4 | **The Mercury agency page is static.** Every number on `renaissance/agency.html` is embedded in the HTML from a 20-business SAMPLE list (14 Nov), labeled "sample / forecast" (honest), but nothing updates and there are no real leads, clients or revenue anywhere in the published site (`agency/my_leads.json` is gitignored, PC-only). | `renaissance/agency.html` | Mercury helper (gap list, section 4) |
| 5 | **Name clash:** "Mercury" is the agency brand (Renaissance) AND the old prop-firm deal watcher app `mercury/` (`money/mercury.json`, 29 d old). | `gate-catalog.js` R + `mercury/` | Lead: rename the deal watcher "Deals" in the catalog |
| 6 | **Two planners with two task stores:** `renaissance/planner.html` (`localStorage ren.planner.tasks`) and `planner/` (`planner.agora.v2` + `planner.today.v1` ...). A task added in one never shows in the other. The old planner's PC files `day/day.json` + `day/inbox.json` are **not published** (404). | `renaissance/planner.html`, `planner/plannercore.js` | Planner helper: one store (section 4) |
| 7 | **Stale trade history:** `odeon/trades.json` stops at **2026-10-28** (42 days). Apollo, Kratos, Kronos, Nemesis, Labyrinth, Epilogue, Compass, Hestia, Lyceum, Brain, Pillars and the journal's fallback read it. `trading/trades.json` is current (11 live trades to 2026-12-03). | build / `tools/` odeon builder | Lead: point readers at `trading/trades.json` or rebuild odeon |
| 8 | **Stale published files the kept pages still read:** `ledger/rules.json` 52 d (built 2026-10-18: lists only the 50K and ATLAS 25K, no Rapid accounts), `plutus/roadmap.json` 35 d (ledger, demeter, hera), `pythia/events.json` 29 d (old planner, helios, hub: the risk calendar), `business/accounts.json` 19 d, `board/board.json` 19 d, `research/hub.json` 11 d (built 2026-11-28). | see inventory | Lead / builders |
| 9 | **404s on every load:** root `kalshi.json` (12 readers: ledger, kalshi, widget, dionysus, inbox, tyche, stoa, polis, hermes, ergasterion, cities...), `money/scoreboard.json` (ledger, old gate), `money/household.json` (oikos), `alerts.json` (cities, stoa), `writeups/index.json` (clio). Harmless (pages fall back) but they cost a round trip each on a phone. | build | Lead: publish or drop the fetch |
| 10 | **The cloud `home.json` says "PC SILENT"** (the cloud cannot see the PC; `live.pc_verdict.code = SILENT`, `board.trades = []`). Pages are right only because `pc_feed.js` overlays the PC's ntfy post. Any page that reads `home.json` without `home_feed.js` / `pc_feed.js` shows the bot as silent. `nq/updates.json` also warns "Site file not refreshed: home (oldest 6.1 h)". | `home.json`, `home_feed.js` | Known; keep every new page on `ren-live.js` / `pc_feed.js` |
| 11 | **No personal-finance data exists in the repo:** no job income, no personal expenses, no subscriptions, no bills, no savings. `research/business/payouts.csv` is empty (0 payouts received), 1 confirmed expense ($91.80) + 4 drafts ($300.40) waiting for the owner. | `research/business/*.csv`, `money/truth.json` | Section 2 page: owner enters it, stored on the phone, labeled "entered by you" |
| 13 | **An account id is published:** `trading/trades.json` (public) names one live trade's account `Account acctb25k_...` (Dec 2, the 25K #2 slot id) in its `an` field. CLAUDE.md: account ids are private. The new Activity Center never shows it (`actcore.js acctName`), but the file itself still carries it. | `tools/live_trades.py` -> `trading/trades.json` | Lead: map unknown account ids to a plain name in the builder |
| 14 | **`trading/trades.json` lags the PC:** its live rows stop at 2026-12-03 while the PC's live report already has Dec 4 and Dec 8 trades. Pages that read only the file miss recent trades (Activity merges both and de-duplicates). | build / data branch upload | Lead: check the daily upload |
| 12 | **"Structural Alpha" and "Project Mercury" reports do not exist** anywhere: `git grep -i` over the full tracked tree at HEAD (including the sparse-excluded `research/handoff/` and `research/runs/`), every local Olympus branch and the published Pages repo: 0 hits. "Mercury" only appears as the deal watcher app and the agency brand name. | - | The owner must paste or upload them if he wants them used |

## 2. Inventory

### 2a. The live front door (since 2026-12-08: "the new Olympus as everything")

| Department | Page | Theme | Data | State |
|---|---|---|---|---|
| Opener | `renaissance/index.html` | Obsidian (silver) | `ren-live.js` | Works; Mercury door "$0 / mo" static |
| **Olympus Home** | `renaissance/home.html` | Obsidian, now **Obsidian 2.0** (violet/gold, this branch) | `ren-live.js` (home.json + PC ntfy post + `money/truth.json` + `business/decisions.json` + `nq/news_week.json` + PC 5-min bars) | Before: works, red net figure, hard-coded "Recurring $0". After: section 2 |
| **NQ Galaxy** | `renaissance/trading.html` | Galaxy (`galaxy.css`) | `ren-live.js`; chart = PC signed 5-min bars, else `nq-snapshot.js` (TradingView export, last bar Thu Dec 3, labeled "cloud copy") | Works; chart has no trade markers / levels (the old `nq/` chart has them) |
| **Planner** | `renaissance/planner.html` | Zen (`zen.css`) | `ren-live.js` events (high-impact news + 7-day clocks) + `localStorage ren.planner.tasks` | Partial: no published schedule, tasks on one phone only |
| **Mercury agency** | `renaissance/agency.html` | Modern (`modern.css`) | embedded numbers from a 20-lead SAMPLE list | Static (finding 4) |
| **JARVIS** | `renaissance/more.html` | Obsidian | `ren-live.js` canned answers (status, money, next event...) -> full `jarvis/` for anything else | Works, narrow |
| New (this branch) | `renaissance/money.html` | Obsidian 2.0 | `money/truth.json` + owner entries on the phone | Personal finance + Project Freedom |
| New (this branch) | `renaissance/activity.html` | Obsidian 2.0 | `trading/trades.json` (live only), `nq/updates.json`, `research/hub.json`, `business/decisions.json`, `money/truth.json`, `ren-live.js` | Activity Center |

Other front doors still in the tree: root `index.html` (Zenith, redirects to `renaissance/`), `gate/` (old Home + `gate/omega-home.*` Immersive Home,
both redirect), `world/` (Olympus HQ 3D, no nav script, reads `research/hub.json`), `hub/` (group pages + map, redirect), `omega/*.html` (17 Immersive
screens, no index; Midas vault duplicates the money truth).

### 2b. Every app folder (`tools/web_public/<id>/index.html`)

"kept" = in gate-nav KEEP, the owner can open it. "hidden" = opens HQ unless `?stay=1`. Data column = published file : age (MISSING = 404 on the
published site; a few MISSING entries are PC-only endpoints `/api/site/*`, export file names or localStorage names the regex caught).
Tests: `tests/test_<id>_page.py` or the row in `docs/OLYMPUS_MAP.md`; `python tests/run_area.py olympus` runs most of them.

| App | Title | State | Data it reads (published age) |
|---|---|---|---|
| `aegis/` | Aegis | hidden: opens HQ (?stay=1 keeps) | home.json:0d, ledger/rules.json:52d |
| `agency/` | Websites · Agency | kept (own page) | /summary.json:MISSING |
| `apollo/` | Apollo | hidden: opens HQ (?stay=1 keeps) | odeon/trades.json:no date |
| `arbiter/` | Arbiter | retired, redirects | money/arbiter.json:29d |
| `archive/` | Archive | hidden: opens HQ (?stay=1 keeps) | index.json:19d |
| `arena/` | ARENA | retired, redirects | events.json:0d, rules.json:no date |
| `ares/` | Ares | hidden: opens HQ (?stay=1 keeps) | data.json:0d, home.json:0d, jarvis.json:36d, rules.json:no date |
| `argo/` | Argo | retired, redirects | home.json:0d, ledger/rules.json:52d |
| `argus/` | Argus | hidden: opens HQ (?stay=1 keeps) | cronos/status.json:0d, data.json:0d, home.json:0d |
| `athena/` | Athena | hidden: opens HQ (?stay=1 keeps) | drills.json:no date, jarvis.json:36d, library.json:no date |
| `atlas/` | Atlas · Olympus | retired, redirects | home.json:0d, jarvis.json:unreadable |
| `atlascity/` | ATLAS Strategy City · OLYMPUS | retired, redirects | home.json:0d |
| `board/` | Board | hidden: opens HQ (?stay=1 keeps) | business/accounts.json:19d, edge.json:1d, nq/fixture.json:no date, status_feed.json:no date, board.json:19d, fixture.json:21d |
| `brain/` | The Brain | hidden: opens HQ (?stay=1 keeps) | business/accounts.json:19d, business/payday.json:2d, home.json:0d, nq/brief.json:-0d, odeon/trades.json:no date, pillars/pillars-data.json:14d, status_feed.json:no date, brain/learn.json:no date |
| `bridge/` | Bridge · OLYMPUS | retired, redirects | deliveries.json:no date, jobs.json:no date, status.json:0d |
| `business/` | Business | kept (own page) | board/board.json:19d, business/decisions.json:2d, edge.json:1d, home.json:0d, status_feed.json:no date, accounts.json:19d, business/decisions.json:2d, business/fleet_plan.json:18d |
| `chronos/` | Chronos | retired, redirects | odeon/trades.json:no date, fixture.json:no date |
| `chrysos/` | Chrysos | hidden: opens HQ (?stay=1 keeps) | money/chrysos.json:29d |
| `cities/` | OLYMPUS Cities | hidden: opens HQ (?stay=1 keeps) | alerts.json:MISSING, archive/index.json:19d, arena/events.json:0d, athena/library.json:no date, chrysos/fixture.json:29d, data.json:0d, datacity/city.json:29d, datacity/fixture.json:29d |
| `clio/` | Clio | hidden: opens HQ (?stay=1 keeps) | data.json:0d, writeups/index.json:MISSING, jarvis.json:39d |
| `colosseum/` | Colosseum | hidden: opens HQ (?stay=1 keeps) | archive/index.json:19d, home.json:0d, extra.json:19d |
| `compass/` | Compass | hidden: opens HQ (?stay=1 keeps) | home.json:0d, ledger/rules.json:52d, money/index.json:0d, odeon/trades.json:no date, odeon/trades_lite.json:no date, home.json:0d, ledger/rules.json:52d, money/index.json:0d |
| `datacity/` | Olympus Data City | retired, redirects | data.json:0d, pantheon/pantheon.json:0d, x.json:MISSING |
| `delphi/` | Delphi | retired, redirects | home.json:0d, ledger/rules.json:52d |
| `demeter/` | Demeter | hidden: opens HQ (?stay=1 keeps) | home.json:0d, ledger/rules.json:52d, plutus/roadmap.json:35d |
| `dionysus/` | Dionysus | hidden: opens HQ (?stay=1 keeps) | kalshi.json:MISSING, kalshi/k8.json:19d, kalshicity/edges.json:35d, kalshicity/learned.json:no date, kalshicity/suggestions.json:no date, kalshicity/whatif.json:35d, money/sibyl.json:30d, money/sibyl_forward.json:no date |
| `epilogue/` | Epilogue | hidden: opens HQ (?stay=1 keeps) | home.json:0d, money/index.json:0d, odeon/trades.json:no date |
| `ergasterion/` | Ergasterion | retired, redirects | cronos/status.json:0d, hephaestus/data.json:35d, home.json:0d, kalshi.json:MISSING, money/index.json:0d, prometheus/forge.json:21d, builders.json:28d, cronos/status.json:0d |
| `fates/` | FATES | hidden: opens HQ (?stay=1 keeps) | status_feed.json:no date, fates.json:0d, fixture.json:36d |
| `forum/` | Forum | hidden: opens HQ (?stay=1 keeps) | home.json:0d, pantheon/pantheon.json:0d, fixture.json:no date |
| `gallery/` | Agora Gallery | retired, redirects | bundled / none |
| `gate/` | Olympus | hidden: opens HQ (?stay=1 keeps) | /api/site/launch.json:MISSING, /api/site/live.json:MISSING, business/decisions.json:2d, business/payday.json:2d, clio/hub.json:11d, edge.json:1d, gate/launch_day.json:no date, hephaestus/jarvis.json:35d |
| `harmonia/` | Harmonia | retired, redirects | home.json:0d, money/index.json:0d |
| `helios/` | Helios | hidden: opens HQ (?stay=1 keeps) | home.json:0d, money/index.json:0d, nq/brief.json:-0d, pythia/events.json:29d |
| `hephaestus/` | Hephaestus | retired, redirects | data.json:35d, fixture.json:35d |
| `hera/` | Hera | hidden: opens HQ (?stay=1 keeps) | business/fleet_plan.json:18d, home.json:0d, plutus/roadmap.json:35d |
| `herald/` | Herald | retired, redirects | edition.json:-0d |
| `hermes/` | HERMES · OLYMPUS Wrapped | retired, redirects | datacity/discoveries.json:no date, fates/jarvis.json:0d, kalshi.json:MISSING, demo.json:39d, jarvis.json:0d, wrapped.json:0d |
| `hestia/` | Hestia | retired, redirects | home.json:0d, odeon/trades.json:no date |
| `hub/` | Olympus hub | hidden: opens HQ (?stay=1 keeps) | edge.json:1d, pythia/events.json:29d, help.json:19d, home.json:0d, jarvis.json:MISSING, kalshi.json:MISSING, learned.json:MISSING, me/me.json:MISSING |
| `inbox/` | Inbox | hidden: opens HQ (?stay=1 keeps) | bridge/status.json:0d, kalshi.json:MISSING, kalshicity/learning_log.json:no date, /jarvis.json:MISSING, jarvis.json:39d |
| `jarvis/` | Jarvis | kept (own page) | agency/expert/playbook.json:19d, board/board.json:19d, business/accounts.json:19d, business/dash.json:0d, business/decisions.json:2d, business/payday.json:2d, cities/jarvis.json:35d, day/day.json:MISSING |
| `journal/` | MNEMOSYNE | kept (own page) | odeon/trades.json:no date, odeon/trades_lite.json:no date, status_feed.json:no date, trading/trades.json:no date, mnemosyne-journal.json:MISSING |
| `kairos/` | Kairos | retired, redirects | home.json:0d, odeon/trades.json:no date |
| `kalshi/` | Kalshi | kept (own page) | kalshi.json:MISSING, status_feed.json:no date, k8.json:19d, kit.json:no date, rewards.json:21d |
| `kalshicity/` | Kalshi City | retired, redirects | kalshi.json:MISSING, edges.json:35d, fixture.json:36d, hypotheses.json:35d, learned.json:no date, learning_log.json:no date |
| `kratos/` | Kratos | hidden: opens HQ (?stay=1 keeps) | odeon/trades.json:no date |
| `kronos/` | Kronos | hidden: opens HQ (?stay=1 keeps) | odeon/trades.json:no date, odeon/trades_lite.json:no date |
| `labyrinth/` | Labyrinth | hidden: opens HQ (?stay=1 keeps) | home.json:0d, odeon/trades.json:no date, fixture.json:no date |
| `ledger/` | Ledger | kept (own page) | home.json:0d, kalshi.json:MISSING, money/scoreboard.json:MISSING, plutus/roadmap.json:35d, fixture.json:no date, rules.json:52d |
| `lyceum/` | Lyceum | retired, redirects | home.json:0d, odeon/trades.json:no date |
| `mercury/` | Mercury | hidden: opens HQ (?stay=1 keeps) | money/mercury.json:29d |
| `mind/` | OLYMPUS Mind | retired, redirects | bundled / none |
| `mint/` | Mint | retired, redirects | money/index.json:0d |
| `mintcity/` | Mint City | retired, redirects | money/index.json:0d |
| `moirai/` | Moirai | hidden: opens HQ (?stay=1 keeps) | ledger/rules.json:52d |
| `nemesis/` | Nemesis | hidden: opens HQ (?stay=1 keeps) | home.json:0d, odeon/trades.json:no date, fixture.json:no date |
| `nike/` | Nike | retired, redirects | home.json:0d, kalshicity/edges.json:35d, ledger/rules.json:52d, odeon/trades.json:no date |
| `nq/` | NQ | kept (own page) | board/board.json:19d, brain/learn.json:no date, business/accounts.json:19d, business/forecast.json:12d, business/goals.json:16d, business/handclose.json:no date, business/payday.json:2d, edge.json:1d |
| `observatory/` | Observatory · OLYMPUS | retired, redirects | arena/events.json:0d, cities/cities.json:no date, datacity/jarvis.json:0d, kalshicity/learning_log.json:no date, oracle/prophecy.json:no date, olympus-observatory-review.json:MISSING |
| `odeon/` | Odeon | hidden: opens HQ (?stay=1 keeps) | trades.json:no date |
| `oikos/` | Oikos | hidden: opens HQ (?stay=1 keeps) | ledger/rules.json:52d, money/household.json:MISSING, money/oikos.json:0d |
| `oracle/` | OLYMPUS Oracle | kept (own page) | status_feed.json:no date, data.json:0d, demo_day.json:no date, home.json:0d, prophecy.json:no date |
| `pantheon/` | Pantheon | hidden: opens HQ (?stay=1 keeps) | fixture.json:36d, jarvis.json:0d, pantheon.json:0d |
| `pc/` | Start the bot on this PC | kept (own page) | status_feed.json:no date |
| `pheme/` | Pheme | retired, redirects | stats.json:29d |
| `pillars/` | The Four Pillars | hidden: opens HQ (?stay=1 keeps) | brain/fixture.json:15d, brain/learn.json:no date, business/accounts.json:19d, business/payday.json:2d, home.json:0d, nq/brief.json:-0d, odeon/trades.json:no date, status_feed.json:no date |
| `pinakes/` | Pinakes | hidden: opens HQ (?stay=1 keeps) | app/file.json:MISSING, catalog.json:-0d, pinakes-views.json:MISSING |
| `planner/` | Planner | kept (own page) | day/day.json:MISSING, day/inbox.json:MISSING, home.json:0d, pythia/events.json:29d |
| `plutus/` | Plutus | retired, redirects | data.json:0d, jarvis.json:36d, plans.json:35d, research/props/roadmap.json:MISSING, roadmap.json:35d |
| `pnyx/` | Pnyx | hidden: opens HQ (?stay=1 keeps) | home.json:0d, ledger/rules.json:52d |
| `polis/` | Polis | retired, redirects | ergasterion/queue.json:2d, home.json:0d, kalshi.json:MISSING, olympus/people.json:19d, olympus/polis-demo.json:28d, olympus/polis.json:-0d, ergasterion/queue.json:2d, fixture.json:no date |
| `prometheus/` | The Forge | hidden: opens HQ (?stay=1 keeps) | forge.json:21d, jarvis.json:0d, live_model_lit.json:MISSING |
| `pythia/` | Pythia | hidden: opens HQ (?stay=1 keeps) | home.json:0d, events.json:29d |
| `renaissance/` | Olympus | kept (own page) | business/decisions.json:2d, home.json:0d, money/truth.json:0d, nq/news_week.json:1d, status_feed.json:no date |
| `settings/` | Settings | kept (own page) | jarvis.json:39d |
| `sibyl/` | Sibyl | hidden: opens HQ (?stay=1 keeps) | kalshicity/suggestions.json:no date, money/sibyl.json:30d, money/sibyl_forward.json:no date |
| `stoa/` | Stoa | retired, redirects | alerts.json:MISSING, home.json:0d, kalshi.json:MISSING, money/index.json:0d |
| `symposium/` | Symposium | retired, redirects | olympus-requests.json:MISSING |
| `trading/` | Trading | hidden: opens HQ (?stay=1 keeps) | business/accounts.json:19d, edge.json:1d, home.json:0d, ledger/rules.json:52d, nq/fixture.json:no date, odeon/trades.json:no date, status_feed.json:no date, why/why.json:20d |
| `tree/` | DAPHNE | hidden: opens HQ (?stay=1 keeps) | demo.json:no date, jarvis.json:0d, tree.json:36d |
| `tyche/` | OLYMPUS Tyche | hidden: opens HQ (?stay=1 keeps) | kalshi.json:MISSING |
| `warroom/` | War Room | hidden: opens HQ (?stay=1 keeps) | home.json:0d, nq/brief.json:-0d, pillars/pillars-data.json:14d, status_feed.json:no date |
| `why/` | Why | hidden: opens HQ (?stay=1 keeps) | why.json:20d |
| `widget/` | Olympus Widget | kept (own page) | home.json:0d, kalshi.json:MISSING, kalshi/rewards.json:21d, nq-now-cache.json:MISSING, nq/ports.json:6d, olympus-widget-cache.json:MISSING, status_feed.json:no date |
| `world/` | Olympus HQ | no nav script | research/hub.json:11d, home.json:0d, research/hub.json:11d, world/fixture.json:2d |

Not an app folder but on the site: `omega/` (17 screens: titan, capital, wall, hades, aegis, autopsy, mirror, midas, briefing, equinox, athena,
prometheus, poseidon, genesis, reactor, gateway, omega plan; each number from a published file with its age), `olympus/` (shared kit:
gate-nav, gate-catalog, truth.js, moneytruth.js), `research/hub.json`, `money/*.json` (build output, gitignored: truth, index, oikos, arbiter,
chrysos, mercury, sibyl, sibyl_forward).

### 2c. Data sources (where numbers come from)

| Source | Built by | Read through | Fresh? |
|---|---|---|---|
| PC live report (every 15 min, signed, via ntfy) | `tools/pc_report.py` on the PC | `pc_feed.js` (`fetchLatest`, `overlayHome`), `home_feed.js` (fetch overlay for old apps), `ren-live.js` | Live when the PC is up |
| `home.json`, `data.json` | `tools/build_web_dashboard.py` (cloud) | almost every app | Cloud copy: PC SILENT, no trades (finding 10) |
| `money/truth.json` (paid / spent / open sim / ESTIMATES, never summed) | `tools/money/truth_build.py --live` at build | `olympus/moneytruth.js`, `ren-live.js` | 2026-12-08 15:35 ET |
| `research/business/payouts.csv`, `expenses.csv`, `expenses_draft.csv` | owner / Claude by hand | truth_build | payouts empty; 4 drafts $300.40 open |
| `business/decisions.json` (36 items, 12 open, each with `recommend` + `recommend_why`) | Decide pipeline | business/plan.html#decide, Home | 2026-12-07 |
| `nq/updates.json` (Claude's watch lines) | claude watch | nq/, Home (new) | 2026-12-09 02:41 UTC |
| `nq/news_week.json` (high-impact calendar) | build | ren-live events | current week |
| `trading/trades.json` (309 rows: 295 backtest, 11 live, 3 paper) | build | trading/, journal/, Activity (live rows only) | live rows to 2026-12-03 |
| `odeon/trades.json` | odeon builder | 12 old apps | **stops 2026-10-28** |
| `research/hub.json` (live 2, decide 11, lead 49, rejected 137) | `build_research_hub` | world/, cities/, Activity | 2026-11-28 |

## 3. Information architecture: the 5 departments and where each Ascend feature goes

Rule: one place per fact (gate-catalog FACTS), no new app folders; new screens live inside `renaissance/` next to their department.

| Department | Owns | Ascend feature -> page | Merge / retire |
|---|---|---|---|
| **Olympus Home** (`renaissance/home.html`) | the 6 questions at a glance, money summary, decisions, activity | Financial overview redesign -> **home.html** (done). Personal finance command center + Project Freedom -> **`renaissance/money.html`** (new, one page: sections Overview / Income / Spending / Bills & tax / Goals / Freedom). Activity Center -> **`renaissance/activity.html`** (new; Home shows the newest 4) | `omega/midas.html` (same 4 boxes) and `oikos/` (household + tax pot, its `money/household.json` is 404) fold into money.html. `ledger/` stays the receipt-level book (fees, payouts, taxes) and money.html links to it; `business/mffu.html` stays the one place for accounts and payouts |
| **NQ Galaxy** (`renaissance/trading.html`) | bots, accounts, chart, trades | NQ chart upgrade -> trading.html (port the `nq/` chart's trade markers + levels) | `trading/`, `omega/titan.html`, `nq/live.html` overlap; keep `nq/` as the deep tool page |
| **Planner** (`renaissance/planner.html`) | schedule, tasks, routines, deadlines | planner upgrade -> planner.html | migrate `planner/` (`planner.agora.v2`) tasks into one store; retire `planner/` behind a redirect once migrated |
| **Mercury** (`renaissance/agency.html`) | the website agency: leads, pipeline, clients, revenue | Mercury upgrade -> agency.html (live from a leads/pipeline JSON) | `agency/` stays the tool kit (demos, portal, call script); `business/pipeline.html` merges into agency.html; rename the old `mercury/` deal watcher |
| **JARVIS** (`renaissance/more.html`) | ask, search, settings, every tool | recommendations shown on Home come from `business/decisions.json` `recommend`; more.html keeps the search / tool list | `jarvis/` = full JARVIS (kept) |

## 4. Gaps for the rest of Ascend (so the next helpers start fast)

**Planner**
- No published plan data: `day/day.json` + `day/inbox.json` are 404; the Renaissance planner shows only high-impact news, the 7-day clocks and a fixed 9:30-16:00 "cash session" row.
- Two task stores (finding 6). Proposal: keep `ren.planner.tasks` shape `[{text, done}]`, add `id`, `due` (YYYY-MM-DD), `prio` (1-3), `dept`; migrate `planner.agora.v2` once. Home already reads `ren.planner.tasks` (open, not done, due today or undated first).
- The owner's job hours are unknown: add a "my work schedule" entry so the planner can place trading checks / Mercury calls around it.
- `pythia/events.json` (risk calendar) is 29 days old; `nq/news_week.json` is the fresh one.

**Mercury agency**
- No real data at all: 0 clients, $0 revenue (STATE: "$0 earned so far"), no real leads published. `renaissance/agency.html` embeds numbers from 20 SAMPLE leads (honestly labeled). Needs a real `agency/pipeline.json` (lead name hidden or initials only, stage, last contact, value quoted) built from the PC's private `agency/my_leads.json`, and a revenue entry path that feeds `money.html` (income source "Mercury agency": the money page already has the field, "entered by you").
- `agency/config.json` (name, city, phone) still unfilled by the owner (STATE "Business" line).
- The hypothetical forecasts ($48,960 "if all 20 sample leads signed") must never feed Home totals or Freedom; money.html lists "agency forecasts" under "Not counted".

**NQ chart**
- `renaissance/chart.js` is a tiny SVG candle chart: no trade entry/exit markers, no stops/targets, no sweep levels, no ES. The good chart is in `nq/index.html#chartCard` (trades on it) + `liveviewchart.js` / `tradechart.js`.
- Live bars only when the PC posts its signed bars (`nq/nqbars.js`); otherwise the Dec 3 TradingView snapshot (labeled). Futures data only (CLAUDE.md): never Yahoo.
- Trades for markers: `trading/trades.json` `src: live` rows (entry `t`/`e`, exit `xt`/`x`, stop `s`, target `tg`).

**Home / money (left after this branch)**
- Real income sources are empty today: payouts.csv has no row; when ATLAS's first payout lands, a row there is all it takes (money.html, Home and Freedom read it through truth.json).
- The 4 draft expenses ($300.40) still wait for the owner's yes/no; until then Home shows them as "waiting for your yes", never in the confirmed total.
- Phone-only storage: owner entries live in this phone's browser (export / import JSON on money.html). A synced store would need the PC board (`tools/board.py note`) or a private repo file: owner decision.
