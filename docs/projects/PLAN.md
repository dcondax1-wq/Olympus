# Three projects, Fri 2026-12-25 (owner: "I need them done by 9 pm")

Briefs, in the owner's words: `KALSHI.md` (Kalshi trading system), `NQ_HUB.md` (ATLAS, the NQ research hub), `DATA.md` (Data: the intelligence sanctuary).
Read YOUR brief in full, then this plan, then CLAUDE.md. This plan wins on file names and formats; CLAUDE.md wins on safety.

## Clock (ET)
- 19:20 first push of something that runs. 20:05 last push (working, tested, honest). The lead lands 20:05-20:45 and publishes ~20:50.
- Push early and often to YOUR branch only: `git push https://github.com/dcondax1-wq/Olympus HEAD:refs/heads/<branch>`. Never pc, never main, never control.
- Cut scope, never truth: a missing part shows a calm "not connected yet: needs X" state, never a made-up number.

## Rules for every lane
- Paper only. No order is ever sent, no account armed, no strategy or sizing of LIT / ATLAS (the bots) touched. No engine/, server.py, live_model*.json edits.
- The repo and the site are PUBLIC. Never commit: the owner's name / email / account ids, personal money, calendar or client details, keys, the PC's fills,
  raw ticks, bulk price bars. Derived numbers (one row a session, test results) are fine. Private things stay on the phone (localStorage), read by the page only.
- The hidden paper bot is called "the paper scalper". No real-time NQ price on the public site (delayed 10+ min or the private PC link only).
- Futures data only: `data/NQ_*.csv`, `data/ES_*.csv` (time = UTC epoch s, TradingView exports), never Yahoo or CFD. No paid service, no sign-up, no email.
- A site that answers 403 is off limits. Generic user agent, no personal details in any request. On 429 back off (Kalshi: at most 2 requests a second).
- No GitHub Actions schedules (they are off on this repo on purpose). Background work = a bounded command the lead's scheduled cloud task runs
  (`python -m kalshilab run --minutes 3`, `python -m deepfield run --minutes 6`), plus the page's own Web Worker while it is open, plus an optional PC start file.
- Site = static files under `tools/web_public/` (GitHub Pages, iPhone 16 Pro first: 402x874 @3x; also 1440 wide). Vanilla ES modules, no build step, no CDN:
  that replaces Next.js / FastAPI on purpose (free, opens on his phone, nothing to host). Vendored: `nq/vendor/lightweight-charts.standalone.production.js`,
  `jarvis/three.module.min.js`. Values from files are text (textContent), never markup.
- Look: `<script src=".../renaissance/theme.js?v=3">` in the head (light/dark button on every page; 3D stays dark), no gold (`python tools/gold_scan.py`), no
  purple page background, no Greek look, 44 px taps, 16 px inputs, no sideways scroll, reduced motion respected. A small amber warning mark is allowed.
- Plain words, $ where it matters. Every number carries its source and time. Words for the kind of number: live / recorded / tested / simulated / estimate / yours.
- Tests: one file per lane `tests/test_<lane>.py` (or .mjs), fast (< 60 s), no network. Playwright is installed (see CLAUDE.md), look at your own screenshots at
  402x874 and 1440x900 before the last push and fix what looks poor.
- Only touch your own files (below). Never edit sw.js, rooms.js, tools/build_web_dashboard.py, jarvis/apps.js, olympus.js APPS, home pages: write what the lead must
  wire in `docs/projects/WIRE_<lane>.md` (page, title, one plain line, files to precache, test names, open issues).
- Commit trailer lines: use the ones your own session gives you. No model names in files or commit messages.
- When done send the lead ONE short message (send_message to session_0157vZy9yroQd2RyVxNCbDwo): branch, sha, what works, what does not, three most
  interesting true results. Do not ask questions; decide and write it down.

## 1. KALSHI: package `kalshilab/`, page `tools/web_public/kalshilab/`, docs `docs/kalshilab/`
Existing, read first: docs/KALSHI.md, tools/kalshi_*.py, research/kalshi_*, docs/TESTED_AND_REJECTED.md (grep -i kalshi). Do not change them.
- **k-engine** owns `kalshilab/**` except `kalshilab/strategies/` and `kalshilab/models/`: api client (public read, backoff, freshness), sqlite store under
  `kalshilab/.store/` (gitignored), pricing (fees with the official rounding, both sides from the real book, never the mid), risk engine (percent of equity, fractional /
  uncertainty-adjusted / drawdown-adjusted Kelly, per trade / event / correlated / total caps, zero is allowed, a single contract over budget = skip), paper engine
  (conservative fills, settlement), Monte Carlo, execution engine that is OFF and refuses (dup / stale / max price / exposure guards, emergency stop, audit log, tested
  with a fake client), scanner, exporter, CLI `python -m kalshilab scan|paper|settle|simulate|report|run --minutes N`, README, `.env.example`, requirements.
  Append-only signal ledger `kalshilab/ledger/signals-YYYY-MM.jsonl` (each row holds the hash of the one before). docs/kalshilab/RISK_POLICY.md, PROJECT_STATUS.md, CHANGELOG.md, NEXT_STEPS.md.
- **k-edge** owns `kalshilab/strategies/`, `kalshilab/models/`, `research/kalshilab/`, docs/kalshilab/RESEARCH.md, STRATEGIES.md, BACKTEST_RESULTS.md, EXECUTIVE_SUMMARY.md,
  VALIDATION_PLAN.md. Deliverables 1, 2 (10+ strategies ranked), 3, 6, 7, and real historical tests on real Kalshi history (settled markets + candlesticks) with fees: weather
  highs vs NWS / station climate reports, ladder and range consistency, favorite-longshot bias by category and price, maker vs taker. Chronological split, count every variant.
- Interface: `class Strategy: id, name, level; def scan(self, ctx) -> list[Signal]`; `Signal` = dict with the opportunity keys below (price in dollars 0-1). `ctx.api`, `ctx.now`, `ctx.store`.
- **k-dash** owns `tools/web_public/kalshilab/**`. Reads `data/*.json` beside it (and the newer copy from
  `https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/tools/web_public/kalshilab/data/<file>`). His own balance is typed on the phone (`localStorage 'kalshilab.equity'`)
  and only turns percents into $ there.
- `data/state.json` {v, at, mode:"paper", live:false, sources:[{id,name,ok,at,note}], policy:{...percents}, account:{start:100, equity, cash, deployed, realized, unrealized, dd, maxDd}}
- `data/scan.json` {at, scanned:{events,markets,books}, rejected:{reason:n}, opportunities:[{id,ticker,event,title,contract,side,price,fair,lo,hi,breakeven,gross,fee,slip,net,roi,
  maxLoss,maxGain,riskPct,liq,closes,settles,strategy,level,decision:"PAPER"|"WATCH"|"PASS",why,evidence,fails,maxPrice,order,cancel,source}]}
- `data/paper.json` {positions:[], trades:[], equity:[[t,eq]], byStrategy:{}, byCategory:{}, stats:{}} · `data/strategies.json` {strategies:[{id,name,rank,level,hypothesis,edge,evidence,
  data,risk,capital,scale,competition,fails,verdict,numbers:{}}]} · `data/calib.json` {bins:[{p,n,won,lo,hi}],byCategory:{}} · `data/sims.json` {policies:[{id,name,median,p5,p10,p90,p95,dd:{10:,25:,50:,75:,90:},ruin,double}],note}

## 2. DEEP FIELD, the NQ research hub (was ATLAS in the brief): package `deepfield/`, page `tools/web_public/deepfield/`, docs `docs/deepfield/`
On screen: "Deep Field" (owner 2026-12-25: not ATLAS). ATLAS is only his bot. Folder names stay deepfield until the lead renames them at landing. Existing, read first: research/kit (use it: fills, costs, stats,
placebo, deflated Sharpe), research/foundry, docs/TESTED_AND_REJECTED.md, research/flowbase/KNOWLEDGE.json, tools/mnemosyne.py. Never present an old rejected idea as new.
Colors: the brief's palette. Fonts: Inter + JetBrains Mono with system fallbacks.
- **a-engine** owns `deepfield/engine/`, `deepfield/__main__.py`, `deepfield/memory/`: hypothesis grammar, research queue (priority, dedupe by hash, budgets), experiment runner, Strategy
  DNA (parts, mutation, crossover, ancestry, complexity penalty), The Skeptic (placebo, drop-one-part, sub-periods, costs x2, Holm / deflated Sharpe with the TRUE count of tries,
  written assessment), protected holdout (2026-07 on, looked at once a strategy, logged), journal, knowledge graph, follow-up questions. Memory = append-only JSONL. Run it for real for
  as long as time allows and commit the results: hundreds of real experiments, all counted.
- **a-market** owns `deepfield/market/`: the session table (one row per NQ session 2021-10 on), feature dictionary, similar days without look-ahead, regimes found by statistics (GMM /
  HMM), The Unknown (anomaly miner with multiple-test control), morning briefing, economic events, data health, CSV import.
- `data/features.json` {features:[{id,label,unit,knownAt:"09:30"|"10:00"|"16:00"...,how}]} and `data/sessions.json` {cols:[ids], rows:[[...]]} (date first). `knownAt` stops look-ahead.
- Experiment spec (same in Python and JS, pinned by a golden test in `data/golden_exp.json`): {id, q, where:[{f,op:">"|"<"|">="|"<="|"=="|"in",v}], outcome:{f,stat:"mean"|"median"|"prob",op?,v?},
  by?:f, from?, to?}. Result: {n, base:{n,val}, val, diff, ci:[lo,hi], p, years:[{y,n,val}], verdict:"no edge"|"weak"|"holds up"|"too few"}; ci = 2,000 bootstrap draws, seed 7, p = 2,000 shuffles.
- **a-shell** owns `deepfield/index.html`, `app.js`, `ui.css`, `core/store.js`, `core/chart.js` and pages `command.js lab.js library.js datacenter.js settings.js` under `tools/web_public/deepfield/pages/`.
  Router by hash (`#/command`). A page module: `export default { id, title, mount(el, ctx), unmount() }`, ctx = {store, go(hash), ask(text), exp}. Push the shell in the first 25 minutes.
- **a-pages** owns pages `evolution.js market.js memory.js replay.js unknown.js skeptic.js graph.js journal.js inbox.js` (replay and chart bars: reuse the site's existing replay data, add no bulk bars).
- **a-analyst** owns `core/exp.js` + `core/exp.worker.js` (the same experiment engine in the browser over sessions.json, plus the phone's own research loop while the page is open, saved in
  IndexedDB), `core/analyst.js` + `pages/analyst.js` (questions in plain words -> spec -> run -> chart -> save -> follow-ups; works with no AI key; if a key exists in localStorage 'jarvis.smart' use jarvis/
  chain.js's provider code read-only), `core/import.js` (CSV of 1m/5m bars -> session rows, stays on the phone), `deepfield/inbox.py` (arXiv + public sources -> data/inbox.json with citations).
- Other data files: `status.json` {at, state, lastRun, counts, running:[], next:[]} · `experiments.json` {total, items:[last 400]} · `strategies.json` {items:[{id,name,status,dna,parents,children,stats,
  equity:[…≤120 points],dd,by:{year,regime},skeptic,why}]} · `queue.json` · `journal.json` {items:[{at,kind,title,text,ref}]} · `skeptic.json` · `graph.json` {nodes,links} · `unknown.json` ·
  `similar.json` · `regimes.json` · `briefing.json` · `datacenter.json` · `inbox.json`. All under `tools/web_public/deepfield/data/`.

## 3. DATA, the intelligence sanctuary: `tools/web_public/renaissance/intel/`, `data.html`, `hub.html`, `observatory.html`
In the brief "ATLAS" means the whole app: on screen it is Olympus. Keep the ten hubs, the Data room, the bell, the intro film and the living thread field working. Look: the Data page's own
obsidian look (black, neon purple as light only, one accent a category), different layouts per hub. The phone's private stores: planner `ren.planner.v2`, money `ren.money.v1`, personal
`ren.personal.v1`, agency `agency.crm.v1`, `agency.calls.v1`, `agency.offers.v1`, goals `argo.goals.v1`, journal `journal.v1`, JARVIS `jarvis.assistant.v1` (read their owners' code; read only).
- **d-core** owns `intel/registry.json` (every hub of the brief: {id,cat,name,line,layout,state:"live"|"partial"|"needs"|"planned",needs,metrics:[],module}), `intel/core.js`, `intel/core.css`,
  `tools/intel_build.py` -> `intel/events.json` (typed event history from the site's own files and git) + `intel/sources.json` (freshness of every file), `data.html/.js/.css` landing (briefing on top, categories, live
  previews, search, favorites, pins, rearrange; views: gallery, compact, executive, live activity, map, my workspace), `hub.html` + `hub.js` (one shell for every hub: range picker, compare, sources drawer, pin,
  note, ask). Push core.js and hub.html in the first 25 minutes.
- core.js: `await core.metric(id)` -> {id,label,value,unit,at,source,how,kind,private,series?}; `core.define(id,def)`; `core.events({from,to,kind,area})`; `core.sources()`; `core.prefs` (favorites, pins,
  order, notes in localStorage 'intel.v1'); `core.range`; `core.fmt`. A hub module `intel/hubs/<id>.js`: `export default { id, preview(el, core), mount(el, ctx), unmount() }`, ctx = {core, range, ask, go}.
- **d-view** owns `observatory.html`, `intel/observatory.js/.css`: the living 3D map (WebGL), Olympus in the middle, the areas, their hubs, links that are real data flows from registry + sources, status by light,
  zoom, tap to enter, time scrub from events.json. A signature piece.
- **d-ops** owns hubs of categories 1, 2 and 7. **d-trade** owns category 3 (from nq/*.json, business/*.json, research/, board.json). **d-biz** owns categories 4, 5, 6 and the Future simulator (68).
- **d-mind** owns 63-67, 69: connections (correlation with sample size, never cause), opportunity radar, anomalies, bottlenecks, priority engine, executive read; briefings (morning, evening, week, month) in
  `intel/briefs.js`; the ask bar `intel/ask.js` on every hub (answers from core first, then JARVIS's chain.js; "build me a dashboard of X, Y" makes a workspace). Private facts never leave the phone.
- Deep, real hubs first; a hub with no data yet gets an honest "needs X" page with what it will show. Say how many are live / partial / waiting.
