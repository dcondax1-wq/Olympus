# OLYMPUS map

**How Olympus is organized (2026-12-07 day-olyorg, owner: "very unorganized, I don't know where anything is").** One structure, everywhere:

1. **Home** (`gate/`, where the Olympus app opens), top to bottom: **search** (apps, the pages inside apps, plain actions), **Right now** (the bots
   in a trade / live and flat / off, today's $, the next payout; `gate/home3.js`), **Your shortcuts** (the six places opened most: Bots & accounts,
   NQ chart, Every trade, Accounts & payouts, Market Brain, Jarvis) and then **the 8 groups** as big cards: **Trading**, **Money**, **Markets & Brain**,
   **Kalshi**, **Jarvis**, **Cities & Research**, **Websites**, **Settings & Help**. A card opens its main page, has at most 2 short links and an
   "All N in <group>" link to the group page `hub/arena.html?a=<id>` (every live app and every page inside, grouped), so **every app is at most 2
   taps from Home** and the owner's 10 most-used places are 1 tap (`tests.test_olympus_org`). **Where is everything?** (`hub/map.html`, one tap from
   Home and from Go to) draws every group as an island with every app and page inside, then one A to Z list with search, from the catalog only.
   A fresh launch of the installed app always lands on Home: the Jarvis page (where the owner's icon was saved) sends a launch there, once per launch.
2. **Every page has the same way back:** `Home > group > app` at the top (plain names, not Greek ones), plus "Go to" (search, also as `> payouts`
   command style; Where is everything?; then the same 8 groups). One tap on Home goes Home.
   It comes from `olympus/gate-nav.js`, loaded by the AGORA shell (`agora-ui.js`), by the a11y kit (`a11y.js`) or directly; the public client pages
   (agency demos, audits, showcase, factory, caller portal, concept sites) never get it. The NQ app keeps its own bottom tab bar.
3. **Retired apps redirect** to their replacement (`?stay=1` keeps the old page; nothing is deleted). Table below.
4. **One place per fact:** every account, its payout and its 7-day clocks live on **My MFFU Accounts** (`business/mffu.html`); Ledger keeps the real cash.
   A page that repeats one of them shows a "Main copy" chip linking there.

The groups (ARENAS), the pages inside apps (SPOTS), the 10 most-used places (TOP), the retired list and the fact owners are DATA in `tools/web_public/olympus/gate-catalog.js` (ARENAS, SPOTS, TOP, REPLACE, FACTS). **This file is generated:
`python tools/olympus_map_build.py` (do not edit by hand; `tests.test_olympus_map` fails when it is stale).** The link crawler and the nav checks:
`tests.test_olympus_nav`.

Data: apps only read published JSON (and bundled `fixture.json` / demo fallbacks). No app places orders. Look: OLYMPUS NIGHT (`docs/DESIGN_AGORA.md`).

## The arenas (the 8 groups)

| Group | Front page (the Home card) | Live apps | Pages inside | Its page |
|---|---|---|---|---|
| **Trading** | Bots right now (`nq/`) | 15 | 19 | `hub/arena.html?a=nq` |
| **Money** | All my businesses (`business/`) | 7 | 7 | `hub/arena.html?a=money` |
| **Markets & Brain** | Market Brain (`nq/market.html`) | 5 | 8 | `hub/arena.html?a=markets` |
| **Kalshi** | Kalshi bot (`kalshi/`) | 3 | 1 | `hub/arena.html?a=kalshi` |
| **Jarvis** | Jarvis (`jarvis/`) | 4 | 0 | `hub/arena.html?a=jarvis` |
| **Cities & Research** | Cities and Hellas (`cities/`) | 7 | 6 | `hub/arena.html?a=data` |
| **Websites** | Website business (`agency/`) | 1 | 2 | `hub/arena.html?a=agency` |
| **Settings & Help** | - | 10 | 9 | `hub/arena.html?a=else` |

## The 10 most-used places (one tap from Home)

| # | Place | Opens |
|---|---|---|
| 1 | Bots & accounts | `nq/` |
| 2 | NQ chart (the one chart, Quant Terminal) | `nq/terminal.html` |
| 3 | Every trade | `trading/` |
| 4 | Accounts & payouts | `business/mffu.html` |
| 5 | Market Brain | `nq/market.html` |
| 6 | Jarvis | `jarvis/` |
| 7 | Kalshi | `kalshi/` |
| 8 | Bot brains | `nq/brains.html` |
| 9 | Cities | `cities/world/index.html` |
| 10 | Settings | `settings/` |

## Pages inside apps (SPOTS: on the group pages, the map and in search)

| Page | Group | Path | What is there |
|---|---|---|---|
| NQ chart (Quant Terminal) | Trading | `nq/terminal.html` | THE one chart (owner 12-21): candles, footprint, CVD, profile, DOM, tape, heatmap, quant strip (replay on the site, live on the PC link); Home's Chart button opens it |
| Live trades | Trading | `nq/live.html` | Where each open trade is at right now |
| NQ accounts wall | Trading | `nq/accounts.html` | Each account: balance, room left, today |
| Strategies | Trading | `nq/strategies.html` | LIT, ATLAS and the others: live $ against the backtest |
| P&L calendar (NQ) | Trading | `nq/pnl.html` | Every trading day, in $ |
| Week in review | Trading | `nq/week.html` | The week’s trades and what they taught |
| Replay theater | Trading | `nq/replay.html` | Replay any past trading day |
| Ready board | Trading | `nq/ready.html` | Each paper bot’s progress to going live |
| Order flow | Trading | `nq/orderflow.html` | POSEIDON: the order-flow bot |
| PC status (ZEUS) | Trading | `hub/zeus.html` | When the PC last reported, each account, the big buttons |
| Portfolio | Money | `renaissance/portfolio.html` | Paper portfolio of 4-8 research ideas from the graded spiders, vs QQQ, percentages only (research, not advice; `tools/money/portfolio.py` -> `money/portfolio.json`); Home's Portfolio card opens it |
| My MFFU Accounts | Money | `business/mffu.html` | Every account, payout and 7-day clock: the main copy |
| Payout tracker | Money | `nq/payouts.html` | Each payout: asked, paid, next |
| Payout coach | Money | `business/accounts.html#coach` | What you can ask MFFU for, and when |
| Decide cards | Money | `business/plan.html#decide` | The yes / no questions waiting for you |
| Taxes | Money | `business/taxes.html` | The 30% tax pot and the next due date |
| Eval economics | Money | `nq/roi.html` | What each eval cost and returned |
| Market Brain | Markets & Brain | `nq/market.html` | The market today: bias, levels, the Wall Street brief |
| Bot brains | Markets & Brain | `nq/brains.html` | Every bot’s brain: what it sees and waits for |
| Bias machine | Markets & Brain | `nq/bias.html` | Up or down today, and why |
| Draws | Markets & Brain | `nq/dol.html` | Where NQ wants to go: the liquidity pools |
| What the bots learned | Markets & Brain | `brain/learned.html` | The lessons the bots took from their trades |
| Kalshi K8 today | Kalshi | `kalshi/index.html#k8d` | Today’s gold and silver clock bets |
| The world city | Cities & Research | `cities/world/index.html` | Every idea tested, as a 3D city |
| Website pipeline | Websites | `business/pipeline.html` | Leads and deals, stage by stage |
| Caller portal | Websites | `agency/portal/index.html` | The cold-call list and script |
| PC health | Settings & Help | `nq/pchealth.html` | Is the PC well: disk, clock, feeds |
| Alerts center | Settings & Help | `nq/alerts.html` | Which phone alerts are on |
| Owner manual | Settings & Help | `hub/manual.html` | Who is who, a normal day, every word explained |
| How do I...? | Settings & Help | `hub/help.html` | Plain steps: payout, taxes, restart, pause |
| Emergency steps | Settings & Help | `hub/manual.html#sos` | PC off, stuck trade, disconnected: 3 steps each |
| Set up your iPhone | Settings & Help | `hub/setup.html` | Home Screen icons, the widget, notifications |
| What’s new | Settings & Help | `hub/whatsnew.html` | What changed, newest first |
| Your steps | Settings & Help | `hub/steps.html` | What you still have to do, in order |
| Gateway (More) | Settings & Help | `omega/gateway.html` | Search every Omega world and every app; favorites and recent |
| Development Center | Cities & Research | `omega/omega.html` | The 500-item Omega plan: every item, its status and evidence |
| Titan cockpit | Trading | `omega/titan.html` | The NQ cockpit: the live chart, the bots and each account’s room |
| Capital District | Trading | `omega/capital.html` | Every account as a tower: balance, room left, today |
| Wall of Screens | Trading | `omega/wall.html` | Every live number on one wall, each with its age |
| Hades stress lab | Trading | `omega/hades.html` | How tough are the bots: worse fills, late entries, missed trades |
| Aegis risk | Trading | `omega/aegis.html` | Room to each max-loss floor, exposure, open trades |
| The Audit | Trading | `aegis/audit.html` | Real checks of the bots: the Dec 9 autopsy, LIT baseline, regime, fleet exposure, strategy health |
| Ops & Data | Cities & Research | `aegis/ops.html` | The PC right now (ARGUS), data archive coverage (CHRONOS), market state (ATHENA) |
| Trade autopsy | Trading | `omega/autopsy.html` | Every finished real trade, opened up |
| Mirror: live vs twin | Trading | `omega/mirror.html` | Real trades next to the backtest twin on the same days |
| Midas vault | Money | `omega/midas.html` | Real money in separate boxes: paid, spent, net, open sim profit |
| Zenith briefing | Markets & Brain | `omega/briefing.html` | The morning briefing in one screen |
| Equinox sessions | Markets & Brain | `omega/equinox.html` | Asia, London, New York and the news calendar in NY time |
| Athena archive | Cities & Research | `omega/athena.html` | Every research finding, decision and rejected idea |
| Prometheus brain | Markets & Brain | `omega/prometheus.html` | The central brain in 3D: each part lit only by a fresh file |
| Poseidon ocean | Trading | `omega/poseidon.html` | Order flow as an ocean: volume pools, delta, the daily tide |
| Genesis lab | Cities & Research | `omega/genesis.html` | Every experiment as a map: what was tried and what it found |
| Reactor | Cities & Research | `omega/reactor.html` | The research engine: what ran overnight and what each job made |

## Retired: where each old app sends you now

Retired apps are not on Home, in search or in A to Z. Their old links open the replacement (`?stay=1` keeps the old page).

| Retired | Opens |
|---|---|
| Arbiter (`arbiter`) | All my businesses (`business`) |
| Arena (`arena`) | Day and week plan (`planner`) |
| Argo (`argo`) | 12-month money plan (`hera`) |
| Atlas (`atlas`) | Where is everything? (hub/map.html) (`map`) |
| atlascity (`atlascity`) | Cities and Hellas (`cities`) |
| Bridge (`bridge`) | Jarvis (`jarvis`) |
| Chronos (`chronos`) | Bots right now (`nq`) |
| Data City (`datacity`) | Cities and Hellas (`cities`) |
| Delphi (`delphi`) | Morning briefing (`helios`) |
| Ergasterion (`ergasterion`) | Jarvis (`jarvis`) |
| Agora Gallery (`gallery`) | Settings (`settings`) |
| Harmonia (`harmonia`) | Your real money (`ledger`) |
| Hephaestus (`hephaestus`) | Everything we tested (`archive`) |
| Herald (`herald`) | Morning briefing (`helios`) |
| Hermes (`hermes`) | Your real money (`ledger`) |
| Hestia (`hestia`) | What to do next (`compass`) |
| Kairos (`kairos`) | Bots right now (`nq`) |
| Kalshi City (`kalshicity`) | Kalshi desk (`dionysus`) |
| Lyceum (`lyceum`) | Day and week plan (`planner`) |
| Mind (`mind`) | Jarvis (`jarvis`) |
| Mint (`mint`) | All my businesses (`business`) |
| Mint City (`mintcity`) | Cities and Hellas (`cities`) |
| Nike (`nike`) | Day and week plan (`planner`) |
| Observatory (`observatory`) | Everything we tested (`archive`) |
| Pheme (`pheme`) | Risk calendar (`pythia`) |
| Plutus (`plutus`) | 12-month money plan (`hera`) |
| Polis (`polis`) | Cities and Hellas (`cities`) |
| Stoa (`stoa`) | What to do next (`compass`) |
| Symposium (`symposium`) | Jarvis (`jarvis`) |

## Archived: the Archive door (`hub/arena.html?a=archive`)

Not on Home, in search (their words find the page that holds them now) or in A to Z. Unlike retired apps they do NOT redirect: every old link still opens the page. The door also lists every retired app (opened with `?stay=1`). Evidence: `research/handoff/2026-11-26/site5/ARCHIVE_LIST.md`.

| Archived | Its content lives on |
|---|---|
| Forum (`forum`) | Morning briefing (`helios`) |
| Epilogue (`epilogue`) | Trade journal (`journal`) |
| Apollo (`apollo`) | Trade journal (`journal`) |
| Kratos (`kratos`) | Trade journal (`journal`) |
| Nemesis (`nemesis`) | Trade journal (`journal`) |
| Labyrinth (`labyrinth`) | Rules and risk calculator (`pnyx`) |
| Why (`why`) | Every trade (`trading`) |
| Sibyl (`sibyl`) | Kalshi desk (`dionysus`) |
| Demeter (`demeter`) | Risk guard (`aegis`) |
| Athena (`athena`) | Everything we tested (`archive`) |
| Colosseum (`colosseum`) | Everything we tested (`archive`) |

## One place per fact

| Fact | The one place | Also shown on (a 'Main copy' chip links back) |
|---|---|---|
| Accounts | My MFFU Accounts (`business/mffu.html`) | aegis, board, demeter, fates, hera, ledger, nq, today, trading, widget |
| Payouts | My MFFU Accounts (`business/mffu.html`) | board, chrysos, demeter, hera, ledger, nq, trading, widget |
| 7-day clocks | My MFFU Accounts (`business/mffu.html`) | aegis, board, nq |

## Merged earlier: where a folded app's content lives now

| Old app | Now on | What is there |
|---|---|---|
| Ares | nq/#gateCard | NQ page: GO / WAIT / HALT per account |
| Kairos | nq/#dayCard | NQ page: the bots' day strip (windows, now line, trades) |
| Chronos | nq/#pastCard | NQ page: the last 8 trading days, each opens its replay |
| Odeon | trading/#reelsCard | Trading: 8 trade reels, live first |
| Why | trading/#whyCard | Trading: why trades win and lose, per bot |
| Sibyl | dionysus/ | Kalshi desk: paper picks |
| Kalshi City | dionysus/ | Kalshi desk: the edges map |
| Apollo | journal/ | Journal: the week review |
| Epilogue | journal/ | Journal: the week in 60 seconds |
| Kratos | journal/ | Journal: habits and what they cost |
| Nemesis | journal/ | Journal: losing trades |
| Pythia | helios/ | Morning brief: the market-risk calendar, next 5 days |
| Delphi | helios/ | Morning brief: the plan and go / no-go |
| Forum | helios/ | Morning brief: the market morning notes |
| Plutus | hera/ | Payout plan |
| Argo | hera/ | Payout plan |
| Labyrinth | pnyx/ | Rules and size calculator: eval sizing |

## Pages inside the NQ app (home buttons)

| Page | Where | What is there |
|---|---|---|
| Ready | nq/ready.html | NQ home "Ready" button: BLITZ (bzl) + POSEIDON (ck.og) progress to graduation, take-profit tally (tpa); `tests.test_nq_ready` |
| Draws | nq/dol.html | NQ home "Draws" button: where NQ wants to go (liquidity pools + chance), draw exits vs live $/month, what gets hit; reads `nq/dol_hub.json`; `tests.test_nq_dol` |
| Strategies | nq/strategies.html | NQ home "Strategies" button: one card per strategy (LIT, ATLAS EMA/MACD/S/R, BLITZ, POSEIDON): live $ week/month from the PC post, backtest $/month, win rate, best hours, state, last 5 trades; reads `nq/strategies.json`; `tests.test_nq_strategies` |

## Every app

| App (id) | Arena | Group | What it is | Data it reads | Test |
|---|---|---|---|---|---|
| Aegis (`aegis`) | Trading | trading | Risk guard: drawdown left, a full-stop what-if, when | `fixture.json`, `../home.json`, `../ledger/rules.json` | `tests.test_aegis_page` |
| Apollo (`apollo`) | Trading | trading | Your weekly review and the one rule for | `fixture.json`, `../odeon/trades.json` | `tests.test_apollo_page` |
| Ares (`ares`) | Trading | trading | The war room: GO, WAIT or HALT | `../data.json`, `jarvis.json`, `rules.json`, `../home.json` | `tests.test_ares_page` |
| Argus (`argus`) | Trading | trading | The hundred eyes: what to fix | bundled fixture / its own files | `tests.test_argus_page` |
| Board (`board`) | Trading | trading | What the bot, you and Claude know: accounts | `board.json`, `../business/accounts.json`, `fixture.json`, `../nq/fixture.json` | `tests.test_board` |
| Chronos (`chronos`) (retired) | Trading | trading | Time and the session clock | `../odeon/trades.json`, `fixture.json` | `tests.test_chronos_page` |
| Demeter (`demeter`) | Trading | trading | Account health: drawdown dials, payout rules | `fixture.json`, `../home.json`, `../ledger/rules.json`, `../plutus/roadmap.json` | `tests.test_demeter_page` |
| Epilogue (`epilogue`) | Trading | life | Your week in 60 seconds: the Sunday review | `fixture.json`, `../home.json`, `../odeon/trades.json`, `../money/index.json` | `tests.test_epilogue_page` |
| Fates (`fates`) | Trading | trading | Pass odds for each eval | `fixture.json` | `tests.test_fates` |
| Mnemosyne (`journal`) | Trading | trading | A 10-second trade journal: what your habits cost | `edge.json`, `../trading/trades.json`, `../odeon/trades_lite.json`, `../odeon/trades.json`, `fixture.json`, ... | `tests.test_journal_page` |
| Kairos (`kairos`) (retired) | Trading | trading | The right moment: the bots' day on a | `fixture.json`, `../odeon/trades.json`, `../home.json` | `tests.test_kairos_page` |
| Kratos (`kratos`) | Trading | trading | Discipline score 0-100 per day: plan, stop, size | `fixture.json`, `../odeon/trades.json` | `tests.test_kratos_page` |
| Kronos (`kronos`) | Trading | money | The calendar of money: daily P&L, best weekday | `fixture.json`, `../odeon/trades_lite.json`, `../odeon/trades.json` | `tests.test_kronos_page` |
| Labyrinth (`labyrinth`) | Trading | trading | The risk maze: size your eval | `../odeon/trades.json`, `../home.json`, `fixture.json` | `tests.test_labyrinth_page` |
| Moirai (`moirai`) | Trading | trading | The three fates: pass, bust and time of | `fixture.json`, `../ledger/rules.json` | `tests.test_moirai_page` |
| Nemesis (`nemesis`) | Trading | trading | The fallen trades: what went wrong | `../odeon/trades.json`, `../home.json`, `fixture.json` | `tests.test_nemesis_page` |
| NQ (`nq`) | Trading | trading | The NQ bots, right now: status, drawdown left | `../home.json`, `../business/accounts.json`, `../business/payday.json`, `../business/forecast.json`, `plan12.json`, ... | `tests.test_nq_page` |
| Odeon (`odeon`) | Trading | trading | Every trade, replayed in 3D | `trades.json` | `tests.test_odeon_page` |
| Four Pillars (`pillars`) | Trading | trading | LIT, ATLAS, ORDER FLOW: status, accounts, edge, next | `pillars-data.json`, `../home.json`, `../business/accounts.json`, `../business/payday.json`, `../odeon/trades.json` | `tests.test_pillars` |
| Pnyx (`pnyx`) | Trading | money | Prop-firm rules and risk calculator: stop to micros | `fixture.json`, `../home.json`, `../ledger/rules.json` | `tests.test_pnyx_page` |
| Trading (`trading`) | Trading | trading | Every trade: today, calendar, stats, payout rules | `../status_feed.json`, `../why/why.json`, `../odeon/trades.json`, `leaks.json`, `../home.json`, ... | `tests.test_trading_page` |
| War Room (`warroom`) | Trading | trading | Every NQ bot, every step, live: what it | bundled fixture / its own files | `tests.test_warroom` |
| Why (`why`) | Trading | trading | Why our trades win and lose, per bot | `why.json` | `tests.test_why_page` |
| Zenith (`zenith`) | Trading | trading | NQ bots · Zlarior · ATLAS | data.json, home.json, live.json (the bot feeds) | `tests.test_zenith_mode` |
| Arbiter (`arbiter`) (retired) | Money | money | Paper-only spreads and funding: net yearly return after | `fixture.json`, `../money/arbiter.json` | `tests.test_arbiter_page` |
| Arena (`arena`) (retired) | Money | life | Olympian ranks: XP for discipline | `rules.json`, `events.json` | `tests.test_arena` |
| Argo (`argo`) (retired) | Money | money | The voyage: your money goals as islands, honest | `fixture.json`, `../home.json`, `../ledger/rules.json` | `tests.test_argo_page` |
| Money (`business`) | Money | money | Every money model: next step, what is missing | `accounts.json`, `../home.json`, `business.json`, `fixture.json`, `dash.json`, ... | `tests.test_business` |
| Chrysos (`chrysos`) | Money | money | Prop-firm fleet planner: fees against payouts, break-even (estimate) | `fixture.json`, `../money/chrysos.json` | `tests.test_chrysos_page` |
| Harmonia (`harmonia`) (retired) | Money | money | The balance: what leans on the NQ bots | `fixture.json`, `../home.json`, `../money/index.json` | `tests.test_harmonia_page` |
| Hera (`hera`) | Money | money | The 12-month money plan, payouts, what to buy | `../business/fleet_plan.json`, `fixture.json`, `../plutus/roadmap.json`, `../home.json` | `tests.test_hera_page` |
| Hermes (`hermes`) (retired) | Money | money | OLYMPUS Wrapped: your money | `jarvis.json`, `wrapped.json`, `demo.json`, `../fates/jarvis.json`, `../datacity/discoveries.json` | `tests.test_hermes` |
| Ledger (`ledger`) | Money | money | Your real money: fees, payouts, net profit | `../home.json`, `rules.json`, `fixture.json`, `../plutus/roadmap.json`, `../money/scoreboard.json`, ... | `tests.test_ledger_page` |
| Lyceum (`lyceum`) (retired) | Money | life | The school: daily rules quiz, ranks, habits costing | `fixture.json`, `../odeon/trades.json`, `../home.json` | `tests.test_lyceum_page` |
| Mercury (`mercury`) | Money | money | Deal watcher: sales, codes, free resets, rule changes | `fixture.json`, `../money/mercury.json` | `tests.test_mercury_page` |
| Mind (`mind`) (retired) | Money | life | Your vault as a living 3D brain | bundled fixture / its own files | `tests.test_mind_page` |
| Mint (`mint`) (retired) | Money | money | The money machine: five streams, one honest estimate | `fixture.json`, `../money/index.json` | `tests.test_mint_page` |
| Nike (`nike`) (retired) | Money | life | The trophy hall: milestones and wins from real | `fixture.json`, `../home.json`, `../ledger/rules.json`, `../odeon/trades.json`, `../kalshicity/edges.json` | `tests.test_nike_page` |
| Oikos (`oikos`) | Money | money | The household: where money leaks, tax set-aside, buckets | `../money/household.json`, `fixture.json`, `../money/oikos.json`, `../ledger/rules.json`, `oikos-${S.today}.json` | `tests.test_oikos_page` |
| Plutus (`plutus`) (retired) | Money | money | The money plan: accounts and payouts | `../data.json`, `jarvis.json`, `plans.json` | `tests.test_plutus_page` |
| Widget (`widget`) | Money | money | Your accounts as an iPhone widget + the | bundled fixture / its own files | `tests.test_widget` |
| The Brain (`brain`) | Markets & Brain | trading | Every bot as one 3D brain: next trade | `learn.json`, `fixture.json` | `tests.test_brain` |
| Delphi (`delphi`) (retired) | Markets & Brain | trading | The oracle's briefing: plan, target, go / no-go | `fixture.json`, `../home.json`, `../ledger/rules.json` | `tests.test_delphi_page` |
| Forum (`forum`) | Markets & Brain | trading | Morning briefing at the real NY hour | `../pantheon/pantheon.json`, `../home.json`, `fixture.json` | `tests.test_forum_page` |
| Helios (`helios`) | Markets & Brain | trading | The morning briefing: today, drawdown, deals, plan | `../nq/brief.json`, `fixture.json`, `../pythia/events.json`, `../home.json`, `../money/index.json` | `tests.test_helios_page` |
| Herald (`herald`) (retired) | Markets & Brain | life | The daily paper: who built what, the day | `edition.json`, `editions/index.json`, `fixture.json`, `editions/${date}.json` | `tests.test_herald_page` |
| Oracle (`oracle`) | Markets & Brain | trading | The market radar, live | bundled fixture / its own files | `tests.test_oracle_page` |
| Pantheon (`pantheon`) | Markets & Brain | trading | The data gods: rates, liquidity, fear | `jarvis.json`, `pantheon.json`, `fixture.json` | `tests.test_pantheon` |
| Pheme (`pheme`) (retired) | Markets & Brain | trading | The word on the street: releases, and NQ's | `fixture.json`, `stats.json` | `tests.test_pheme_page` |
| Pythia (`pythia`) | Markets & Brain | trading | The risk calendar: the next 14 days, and | `fixture.json`, `events.json`, `../home.json` | `tests.test_pythia_page` |
| Dionysus (`dionysus`) | Kalshi | kalshi | The Kalshi desk: guard, what-if, scan. Suggestions only | `fixture.json`, `../kalshicity/edges.json`, `../kalshicity/whatif.json`, `../kalshi/k8.json`, `../kalshicity/learned.json`, ... | `tests.test_dionysus_page` |
| Kalshi (`kalshi`) | Kalshi | kalshi | Kalshi bot · from your PC | bundled fixture / its own files | `tests.test_kalshi_page` |
| Kalshi City (`kalshicity`) (retired) | Kalshi | kalshi | The Kalshi bot's edges as a night city | `fixture.json`, `edges.json`, `learning_log.json`, `hypotheses.json`, `learned.json` | `tests.test_kalshicity_page` |
| Sibyl (`sibyl`) | Kalshi | kalshi | Prediction-market edges after fees: paper picks, ruin odds | `fixture.json`, `../money/sibyl.json`, `../money/sibyl_forward.json`, `../kalshicity/suggestions.json`, `suggestions_fixture.json` | `tests.test_sibyl_page` |
| Tyche (`tyche`) | Kalshi | kalshi | The Kalshi bets as a 3D fortune wheel | bundled fixture / its own files | `tests.test_tyche_page` |
| Bridge (`bridge`) (retired) | Jarvis | trading | Link ChatGPT: 3 steps, live job status | `status.json`, `jobs.json`, `deliveries.json` | `tests.test_bridge_page` |
| Compass (`compass`) | Jarvis | trading | The next best action: at most five things | `fixture.json`, `../home.json`, `../money/index.json`, `../ledger/rules.json`, `../odeon/trades_lite.json`, ... | `tests.test_compass_page` |
| Ergasterion (`ergasterion`) (retired) | Jarvis | trading | The workshop: every AI worker, what it does | `builders.json`, `fixture.json`, `queue.json`, `../home.json`, `../money/index.json`, ... | `tests.test_ergasterion_page` |
| Hestia (`hestia`) (retired) | Jarvis | trading | Today at home: what to do right now | `fixture.json`, `../home.json`, `../odeon/trades.json` | `tests.test_hestia_page` |
| Inbox (`inbox`) | Jarvis | life | Everything that needs a look, in one place | bundled fixture / its own files | `tests.test_inbox_page` |
| Planner (`planner`) | Jarvis | life | Day and week plan: session windows, tasks, habits | `../pythia/events.json`, `../home.json`, `../day/day.json`, `../day/inbox.json`, `fixture.json` | `tests.test_planner_page` |
| Stoa (`stoa`) (retired) | Jarvis | trading | The colonnade: what needs you right now | `fixture.json`, `../home.json`, `../money/index.json`, `../alerts.json` | `tests.test_stoa_page` |
| Symposium (`symposium`) (retired) | Jarvis | life | Meet everyone who works for you, and talk | `fixture.json` | `tests.test_symposium_page` |
| Archive (`archive`) | Cities & Research | data | The library of everything we ever tested, searchable | `fixture.json`, `index.json` | `tests.test_archive_page` |
| Athena (`athena`) | Cities & Research | data | The library: strategy, rules, quiz | `jarvis.json`, `library.json`, `drills.json` | `tests.test_athena_page` |
| Data City (`cities`) | Cities & Research | data | The 3D city of everything: every app, every | `brain-data.json`, `lab-data.json`, `hub-data.json`, `fixture.json` | `tests.test_cities_page` |
| Clio (`clio`) | Cities & Research | data | The research library: every study in plain words | `fixture.json`, `../writeups/index.json`, `hub.json`, `../data.json` | `tests.test_clio_page` |
| Colosseum (`colosseum`) | Cities & Research | data | Where strategies fight: seven rounds on real stored | `extra.json`, `fixture.json`, `../archive/index.json`, `../home.json` | `tests.test_colosseum_page` |
| Data City (`datacity`) (retired) | Cities & Research | data | Every combo tested, as a city | `fixture.json`, `city.json`, `jarvis.json`, `../data.json`, `../pantheon/pantheon.json` | `tests.test_datacity` |
| Hephaestus (`hephaestus`) (retired) | Cities & Research | trading | The forge: tune the dials | `data.json`, `fixture.json` | `tests.test_hephaestus_page` |
| Mint City (`mintcity`) (retired) | Cities & Research | money | The five money machines as a marble city | `fixture.json`, `../money/index.json` | `tests.test_mintcity_page` |
| Observatory (`observatory`) (retired) | Cities & Research | trading | Data health and research evidence | bundled fixture / its own files | covered by `tests.test_olympus_kit` |
| Pinakes (`pinakes`) | Cities & Research | data | The catalogue: browse and query every table OLYMPUS | `catalog.json`, `fixture.json`, `pinakes-views.json` | `tests.test_pinakes_page` |
| Polis (`polis`) (retired) | Cities & Research | life | The city of OLYMPUS: every app a building | `../olympus/polis.json`, `../olympus/polis-demo.json`, `fixture.json`, `../home.json`, `../kalshi.json`, ... | `tests.test_polis_page` |
| Prometheus (`prometheus`) | Cities & Research | data | The Forge: strategies tested | `jarvis.json`, `forge.json` | `tests.test_prometheus` |
| Daphne (`tree`) | Cities & Research | data | The strategy tree search | `jarvis.json`, `tree.json` | `tests.test_strategytree` |
| Websites (`agency`) | Websites | web | Website business HQ: next step, leads, audits, 3D | `fixture.json`, `my_leads.json`, `leads.json`, `callrules.json`, `callscript.json`, ... | `tests.test_agency` |
| Atlas (`atlas`) (retired) | Settings & Help | life | A fast map of every Olympus dashboard | bundled fixture / its own files | `tests.test_atlas2` |
| Agora Gallery (`gallery`) (retired) | Settings & Help | life | Every 3D shape of the Agora on a | `fixture.json` | covered by `tests.test_olympus_kit` |
| Settings (`settings`) | Settings & Help | life | Look, voice, storage and the tour | bundled fixture / its own files | `tests.test_settings_page` |

80 apps. Rebuild the registry list after editing `jarvis/apps.js` or `olympus.js`: `python tools/apps_list_build.py`; recount: `python tools/apps_list_build.py --check`.

## Where the organizing code lives

| Piece | File | Test |
|---|---|---|
| The arenas, retired -> replacement, one place per fact, every app's plain name and hub | `tools/web_public/olympus/gate-catalog.js` (ARENAS, REPLACE, FACTS, R) | `tests.test_olympus_nav`, `tests.test_gate_page`, `tests.test_hubs` |
| The breadcrumb Home > arena > app, Go to, the retired redirect, the Main copy chips | `tools/web_public/olympus/gate-nav.js` (loaded by `agora-ui.js`, `a11y.js` or the page) | `tests.test_olympus_nav` |
| The group pages | `tools/web_public/hub/arena.html` + `arena.js` + `arena.css` | `tests.test_olympus_nav` |
| Where is everything? (the map) | `tools/web_public/hub/map.html` + `map.js` + `map.css` | `tests.test_olympus_org` |
| Home: search, Right now, the shortcuts, the 8 group cards | `tools/web_public/gate/index.html`, `gate/home3.js`, `gate/arenas.js`, `gate/gate.js` | `tests.test_olympus_org`, `tests.test_gate_page`, `tests.test_home_six` |
| The hubs (an older grouping; their tabs still show in search) | `tools/web_public/hub/` | `tests.test_hubs` |
| App registry (Jarvis switcher, launcher) | `tools/web_public/jarvis/apps.js` -> `olympus/apps-list.js` | `tests.test_apps_list` |
| The four doors (2026-11-18; hidden on Home since the arenas, kept for old links) | `tools/web_public/olympus/doors.js`, `hub/doors.html` | `tests.test_apps_list` (part d) |
| This map | `tools/olympus_map_build.py` -> `docs/OLYMPUS_MAP.md` | `tests.test_olympus_map` |
