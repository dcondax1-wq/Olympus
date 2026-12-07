# Olympus backlog (generated: do not edit; edit BACKLOG.json, then `python research/backlog/render.py`)

213 items, created 2026-12-07. Status: proposed 213.
touches_live 7 (each needs the owner's yes + a red-team), needs_owner 27, cloud_only 172 (nothing needed from the owner, nothing live). How it is kept: `research/backlog/README.md`. Proposed order: `research/backlog/QUEUE.md`.

## Counts by area and priority

| Area | P0 | P1 | P2 | P3 | Total |
|---|---|---|---|---|---|
| quant | 1 | 19 | 9 | 2 | 31 |
| fin-infra | 2 | 12 | 10 | 1 | 25 |
| ux | 2 | 3 | 12 | 3 | 20 |
| reliability | 2 | 6 | 8 | 1 | 17 |
| data | 1 | 4 | 8 | 1 | 14 |
| gfx | 0 | 1 | 6 | 6 | 13 |
| testing | 0 | 5 | 7 | 1 | 13 |
| automation | 0 | 2 | 9 | 1 | 12 |
| security | 2 | 3 | 6 | 1 | 12 |
| trading-intel | 0 | 4 | 5 | 3 | 12 |
| ai | 1 | 5 | 3 | 1 | 10 |
| perf | 0 | 2 | 6 | 2 | 10 |
| arch | 0 | 5 | 4 | 0 | 9 |
| innovation | 0 | 1 | 4 | 3 | 8 |
| world | 0 | 1 | 2 | 4 | 7 |
| **all** | **11** | **73** | **99** | **30** | **213** |

## P0 and P1 items

| Id | P | Title | Area | Concept | Effort | Live | Owner | Depends on | Done when |
|---|---|---|---|---|---|---|---|---|---|
| ASC-001 | P0 | One money truth file: realized payouts / open account profit / projections / eval spend | fin-infra | CHARON | M | - | - | - | truth.json builds in a cloud run; test_numbers_audit asserts the 4 pages read only truth.json for money, every projec... |
| ASC-002 | P0 | Backfill the eval expense ledger with every purchase since 2026-10-18 | fin-infra | CHARON | S | - | Confirm the drafted purchase list (dates, prices, any resets) in on... | - | expenses.csv lists every account in business/accounts.json with a price; tests/test_business.py checks count >= accou... |
| ASC-024 | P0 | Bayesian edge tracker per strategy (live + forward trades, backtest prior) | quant | ORACLE | M | - | - | ASC-031 | Simulation test: from 2026 trades the posterior stays > 0 in >= 95% of runs; switching to 2021-25 trades crosses belo... |
| ASC-072 | P0 | Jarvis 'what are the agents doing' answers carry the date and refuse stale lists | ai | ARIADNE | S | - | - | - | With the bundled Nov 11 file the answer contains 'as of 2026-11-11' and not 'working now'; with a fresh fixture it li... |
| ASC-088 | P0 | Freshness SLA for every dataset and published JSON, with alarms | data | ARGUS | S | - | - | - | Against the live site today it lists fates, pantheon, prometheus, tree, archive, colosseum, brain/learn, kalshi/k8, n... |
| ASC-097 | P0 | Revive the nightly refresh (CRONOS): runs from a Claude scheduled task or the PC, publishes to the site | reliability | REACTOR | M | - | - | - | cronos/status.json on the live site shows published true and today's date for each nightly task; tests.test_cronos gr... |
| ASC-098 | P0 | Expiry on every published number: grey 'as of' after its SLA | ux | ARIADNE | M | - | - | ASC-088 | Crawler lists 0 data cards without an asof chip; a fixture older than SLA renders grey. |
| ASC-099 | P0 | Publish the real nq/strategies.json (or hide the Strategies page) - SAMPLE since 12-01 | reliability | TITAN | S | - | - | ASC-097 | Live nq/strategies.json has sample:false and asof today; tests.test_nq_strategies green. |
| ASC-123 | P0 | Make the home repo private (verified PUBLIC today) and sign the PC in | security | CITADEL | S | - | Flip the repo to private on github.com, then run GITHUB_SIGNIN.bat ... | ASC-124 | gh api repos/<owner>/Olympus --jq .visibility == private; the PC posts an update receipt after the flip. |
| ASC-124 | P0 | Pre-private secrets / PII scan of the full git history | security | CITADEL | S | - | - | - | Report lists 0 unrotated live secrets; the scan is reproducible with one command. |
| ASC-184 | P0 | One real-money line on Home: paid / spent / net / open (from the money truth) | ux | CHARON | S | - | - | ASC-001, ASC-002 | Fixture truth renders the line exactly; stale truth greys it. |
| ASC-003 | P1 | Payout receipt flow: requested -> approved -> received, synced PC -> cloud | fin-infra | CHARON | M | - | When money lands: text /paid <amount> (once per payout). | ASC-001 | A fixture payout goes PC ledger -> data branch -> payouts.csv -> truth.json -> Ledger in tests/test_payout_receipts.p... |
| ASC-005 | P1 | Payout eligibility v2: show the binding MFFU condition and a date distribution per funded account | fin-infra | AMALTHEA | M | - | - | ASC-027 | pr block carries bind for each fixture state in tests/test_payout_ready.py; payout_dates.json has p25/p50/p75 dates; ... |
| ASC-006 | P1 | ATLAS first payout $1,350 vs $1,600: one decision card with MC evidence | fin-infra | METIS | S | - | Yes/no: first ATLAS payout at $1,350 or $1,600. | ASC-031 | decisions.json has the card with EV, p(blow while waiting) and $ timing for both choices; the answer lands in the dec... |
| ASC-007 | P1 | Account health in plain units: room = N average losses, breach odds in 10 sessions | fin-infra | AEGIS | M | - | - | ASC-027 | Fixture tests: room $1,000 with avg loss $400 -> 2.5; breach odds file present with asof; page hides odds when older ... |
| ASC-008 | P1 | Fleet correlated exposure: $ lost if every open position hits its stop at once | fin-infra | AEGIS | S | - | - | - | With 3 fixture open trades the cx block equals the hand-computed sum; push fires once above 50% and not again within ... |
| ASC-010 | P1 | Survival odds from the REAL live trade distribution (Bayesian blend with the backtest prior) | fin-infra | MULTIVERSE | M | - | - | ASC-027, ASC-024 | Unit test: with 0 live trades the result equals the backtest MC within 1 pt; with 50 synthetic bad trades the pass od... |
| ASC-012 | P1 | Scaling readiness gate: evidence thresholds before buying more accounts | fin-infra | ODYSSEY | M | - | Approve the thresholds once (one card). | ASC-024, ASC-001 | tests/test_buy_gate.py covers each threshold; the gate JSON names its inputs and their asof; owner approval recorded ... |
| ASC-013 | P1 | Per-trade prop-rule compliance ledger with near-miss counts | fin-infra | ASTRAEA | M | - | - | - | Fixture day with an opposite-side overlap -> violation row; with best day 48% of cycle -> near miss; tests/test_compl... |
| ASC-015 | P1 | MEDUSA: fleet-wide freeze with verified receipts + a monthly Sim drill | fin-infra | MEDUSA | M | YES | Yes to the change (touches the execution path) and to a monthly Sim... | - | tests/test_phone_safety.py: fake NT with 3 accounts, one stuck order -> receipt names it and retries; drill log resea... |
| ASC-016 | P1 | One account registry schema replacing business.json / accounts.json / data/*.json duplicates | fin-infra | NEXUS | L | - | - | - | registry_diff reports 0 conflicts on a fixture; business/accounts.json is generated from the registry; tests/test_reg... |
| ASC-021 | P1 | Keep Kalshi paper money out of prop money everywhere | fin-infra | CHARON | S | - | - | - | With kalshiAll = 16.62 paper the break-even 'back' equals real payouts only. |
| ASC-023 | P1 | PANDORA tail-risk register: firm rule change, payout denial, automation ban, data outage | fin-infra | PANDORA | S | - | - | - | risks.json validates (>= 10 risks, each with a response); the monthly report lists changes. |
| ASC-025 | P1 | P(2026-like vs 2021-25-like) from the strategies' own outcomes (not market features) | quant | PROTEUS | M | - | - | ASC-024 | On held-out sequences the weight passes 0.8 on 2021-25 data within N trades (N reported) and stays < 0.5 on 2026 H2 i... |
| ASC-026 | P1 | Strategy decay detection with SPRT / CUSUM and known error rates | quant | CASSANDRA | S | - | - | ASC-024 | Simulated tests: expectancy halved -> flagged within the stated N in >= 80% of runs; unchanged -> false-alarm rate <=... |
| ASC-027 | P1 | One shared eval-path Monte Carlo engine (block bootstrap, live sizing, real rules) | quant | MULTIVERSE | L | - | - | ASC-034 | Golden test: the 12-07 payodds table reproduced within 2 pts from the shared engine; old MCs call it; tests/test_mc_e... |
| ASC-028 | P1 | Calibrate pass / payout / breach odds against resolved accounts (Brier score) | quant | CASSANDRA | S | - | - | ASC-027 | Fixture with 10 resolved forecasts -> exact Brier; every odds producer writes to the log (test). |
| ASC-029 | P1 | Slippage model from real fills, fed back into the research costs | quant | HERMES | M | - | - | ASC-092, ASC-034 | slippage.json has n per bucket and CI; a report shows LIT / ATLAS $/month at old vs real costs for both 2026 halves a... |
| ASC-030 | P1 | Cost-realism audit: every research script uses one costs module | quant | DIKE | S | - | - | - | The test passes on maintained paths; a list of legacy exceptions lives in the test with a reason each. |
| ASC-031 | P1 | Re-run the money studies on data through Dec 4 (the Oct-Nov drought included) | quant | MULTIVERSE | M | - | - | ASC-087 | REPORT.md has old vs new numbers side by side; site cards show the new data_to. |
| ASC-032 | P1 | Experiment registry (JSONL): every experiment as a structured row | quant | ATHENA | M | - | - | - | Validator passes; a factory run in tests appends exactly one valid row; duplicate ids rejected. |
| ASC-033 | P1 | Backfill the registry from TESTED_AND_REJECTED.md and the factory cards | quant | ATHENA | M | - | - | ASC-032 | Coverage >= 90%; spot-check 20 random rows against the source text (recorded in the report). |
| ASC-034 | P1 | Promote the 12-07 quant harness to research/kit with tests (sim, DSR, Holm, placebo, bootstrap) | quant | DAEDALUS | M | - | - | - | Kit tests green; factory core imports sim from the kit; a doc page research/kit/README.md. |
| ASC-035 | P1 | Forward bands: live and forward results drawn inside the backtest's expected fan | quant | JANUS | S | - | - | ASC-027 | JSON has quantiles for N = 1..100; the page marks the live line red when below p10. |
| ASC-036 | P1 | HADES stress windows: the current fleet replayed over the worst 2021-25 periods | quant | HADES | M | - | - | ASC-027 | Report lists >= 5 windows with the selection rule stated before the run; numbers reproduce from a seed. |
| ASC-038 | P1 | NEMESIS battery: placebo, time-shift, sign-flip, bar perturbation, look-ahead cut on every PASS/WATCH | quant | NEMESIS | M | - | - | ASC-034 | A planted look-ahead strategy fails the battery in tests; a random strategy fails placebo; a clean fixture passes. |
| ASC-039 | P1 | Sample-size planner: how many live trades until 2026-like and 2021-25-like can be told apart | quant | SISYPHUS | S | - | - | ASC-034 | Unit test: identical distributions -> 'cannot tell'; far-apart ones -> small N; JSON published. |
| ASC-040 | P1 | Holdout vault: register a future data slice no study may read before a date | quant | NEMESIS | S | - | - | ASC-034 | Loading a sealed week raises; after the date (mocked clock) it loads. |
| ASC-041 | P1 | Global multiple-testing budget: judge any 'pass' against all variants ever tried | quant | SISYPHUS | S | - | - | ASC-033 | Fixture registry with 1,000 trials lowers DSR as expected; validator requires dsr_program for PASS. |
| ASC-051 | P1 | ATHENA search: 'did we test X?' answered from the registry with the row and its link | ux | ATHENA | M | - | - | ASC-033 | tests/test_archive_page.py runs the 30 questions; hit rate printed and >= 90%. |
| ASC-052 | P1 | Pre-flight duplicate check before any research run | quant | ATHENA | S | - | - | ASC-033 | Test: an ORB spec matches the 12-07 ORB grid row; with --new-angle it runs and records the reason. |
| ASC-053 | P1 | Reliability score per finding (0-100) | quant | ATHENA | S | - | - | ASC-032, ASC-054 | Fixture rows score as hand-computed; changing one input changes the score by its weight. |
| ASC-054 | P1 | Replication step: an independent helper re-implements every PASS/WATCH from the SPEC only | quant | NEMESIS | M | - | - | ASC-032, ASC-034 | Compare script passes on identical trade lists and flags a 1-bar offset; the registry row records the result. |
| ASC-056 | P1 | SISYPHUS research spend ledger and stop rules per family | innovation | SISYPHUS | S | - | - | ASC-032 | Family with 60 variants and 0 passes shows PAUSED; a new spec in it needs new_angle. |
| ASC-057 | P1 | MNEMOSYNE decision log: every owner yes/no with evidence, expected $ and realized $ later | ai | MNEMOSYNE | S | - | - | - | Import produces rows for every closed Decide card; the follow-up fills a fixture's realized $. |
| ASC-062 | P1 | SPARTA paper league: every paper lane scored on the same forward metrics with pre-registered gates | trading-intel | SPARTA | M | - | - | - | sparta.json lists every lane with n and asof; a lane without data says 'no data since X'. |
| ASC-063 | P1 | Missed-trade ledger with $ by reason (feed stale, disarmed, room, hedge block, PC off) | trading-intel | JANUS | M | - | - | - | Fixture day with a FEED STALE block yields one missed row with reason 'feed_stale' and the twin's $. |
| ASC-064 | P1 | JANUS per-trade card: model price vs fill, slippage $, latency, exit difference | trading-intel | JANUS | M | - | - | - | Fixture trade decomposes into entry / exit / size parts that sum to the difference (to the cent). |
| ASC-068 | P1 | Dec 10 roll verification: first sessions on the new contract checked end to end | reliability | HORAE | S | - | - | - | Fixture with an old-contract order is flagged; a clean fixture says VERIFIED. |
| ASC-071 | P1 | PROMETHEUS daily intelligence report: only registered evidence, every claim linked, confidence stated | ai | PROMETHEUS | L | - | - | ASC-001, ASC-024, ASC-088 | tests/test_prometheus_report.py: every line has src + asof; a stale input (> SLA) is printed as 'stale since X', neve... |
| ASC-073 | P1 | Real AI activity ledger: each helper session's task, branch, result and status | ai | AGON | S | - | - | - | Ledger validator; Jarvis answer on a fixture lists the 3 open rows with their start times. |
| ASC-074 | P1 | Jarvis cites source file and age for every number it says | ai | ARIADNE | M | - | - | - | 40/40 answers include a source and an age; stale ones carry 'stale'. |
| ASC-075 | P1 | Move Jarvis smart-mode provider keys out of plain localStorage | security | CITADEL | S | - | - | - | Node test: after save, localStorage holds ciphertext only; wrong passcode fails; session mode keeps nothing after rel... |
| ASC-077 | P1 | Brain 'what it learned' rebuilt nightly and shown with its age | ai | REACTOR | S | - | - | ASC-097 | Freshness test passes on the published site; page shows the date. |
| ASC-080 | P1 | Test: any page that says 'learned' shows inputs, n, date and the metric that changed | testing | ARIADNE | S | - | - | - | Test passes after pages are fixed; a planted unlabelled claim fails it. |
| ASC-083 | P1 | GAIA data catalog: one manifest of every dataset (coverage, gaps, source, checksum, freshness) | data | GAIA | M | - | - | - | Manifest lists NQ 5m/1m, ES, VIX/VXN/GEX/COT, ticks, books with coverage; a missing file is reported, not crashed. |
| ASC-087 | P1 | Rebuild the factory books cache to the latest data and schedule it weekly | data | GENESIS | S | - | - | - | Books last day >= newest NQ export - 7 days (printed by books.py); tests.test_factory green. |
| ASC-092 | P1 | Fills dataset: every live fill with model price, sent_at, fill time and slippage | data | HERMES | S | - | - | - | Fixture day with 2 fills -> 2 rows with all fields; no account ids beyond last4. |
| ASC-096 | P1 | Roll back-adjustment audit: TradingView vs NinjaTrader basis after the Dec roll | data | HORAE | S | - | - | ASC-068 | Report shows offset, overlap bars and 0 mismatches beyond 1 tick after adjustment. |
| ASC-100 | P1 | Root-cause the 08:30-08:45 ET FEED STALE flapping (LE_BarFeed late 1-minute bars) | reliability | ARGUS | M | YES | Yes to the fix (live data path); F5 in NinjaScript if the .cs changes. | - | Report with the timeline; after the fix the readiness log shows no FEED STALE between 08:25 and 09:00 for 10 sessions. |
| ASC-101 | P1 | HYPNOS: a safe mid-week update path for eval bots when the PC is off on weekends | reliability | HYPNOS | M | YES | Yes to letting eval bots update after the close on weekdays. | - | Simulation tests: update applies when flat after 16:05, refuses with an open position or a gate DIFF. |
| ASC-102 | P1 | Fix Remote Control not_available so Claude can run PC steps | reliability | HERACLES | S | - | Update the Claude desktop app on the PC and re-share the bot folder. | - | list_computer_folders shows the folder as usable; a read-only command runs. |
| ASC-105 | P1 | ASCLEPIUS incident registry and post-mortems (hangs, silences, stops) | reliability | ASCLEPIUS | S | - | - | - | Backfill has >= 8 incidents with root causes; validator requires fix or 'open'. |
| ASC-108 | P1 | NEXUS: verify every data branch / store the site and research rely on exists and is fresh | reliability | NEXUS | S | - | - | - | Report lists every store with status; tests with a fake remote list. |
| ASC-110 | P1 | Site publish verification: crawl after each publish and check every JSON's age | testing | ARGUS | S | - | - | ASC-088 | Run against a fixture site tree with one stale file flags it. |
| ASC-112 | P1 | HERACLES owner-labor ledger: every hands step, its minutes, its age, and an automation plan | automation | HERACLES | S | - | - | - | Report lists every open step with age; validator requires a plan field. |
| ASC-115 | P1 | STATE.md compaction: keep it under 20 KB automatically (older dated sections to STATE_HISTORY) | automation | DAEDALUS | S | - | - | - | STATE.md under 20 KB; history file contains every moved line (diff test); smoke includes the budget test. |
| ASC-125 | P1 | Crawl the public site for the owner's name, email, full account ids or private topics | security | CITADEL | S | - | - | - | Run on a fixture site with a planted email flags it; the real run report is committed masked. |
| ASC-130 | P1 | 2FA and recovery checklist for GitHub, MFFU, Telegram, email, Tailscale | security | CITADEL | S | - | Turn on 2FA and save recovery codes for 5 accounts (one sitting). | - | Board shows the checklist complete. |
| ASC-134 | P1 | Known reds burn-down: Data City 3, test_lit_oif 117/120, cities_page 6, jarvis_hub 260/262, no_blitz_public | testing | DAEDALUS | M | - | - | - | run_area for nq, cities, jarvis, lit shows 0 unexplained reds; quarantine list file with reasons. |
| ASC-135 | P1 | Import-graph guard: research / display modules are never imported by the live loop | testing | CERBERUS | S | - | - | ASC-145 | Planting an import of engine.wsbrain in engine/live.py fails the test. |
| ASC-136 | P1 | Freshness contract test: every published JSON has built/asof and an SLA entry | testing | ARIADNE | S | - | - | ASC-088 | Test passes; a planted JSON without built fails. |
| ASC-144 | P1 | NEXUS dependency graph: producer -> file -> page, generated, with freshness colours | arch | NEXUS | M | - | - | ASC-088 | Every JSON read by an app maps to a producer or is flagged 'orphan'; test with fixtures. |
| ASC-145 | P1 | Engine module map: 267 modules tagged live / pc-report / research / display / site with tests | arch | DAEDALUS | M | - | - | - | Every engine/*.py has a tag; test fails on a new untagged module. |
| ASC-148 | P1 | Retire or revive the 7 GitHub workflows that cannot run on the home repo | arch | NEXUS | S | - | - | ASC-097 | .github/workflows only holds workflows that run; the schedule doc lists replacements. |
| ASC-151 | P1 | CERBERUS config inventory: every live switch, where it lives, who may change it | arch | CERBERUS | S | - | - | - | Doc lists every switch; scanning a fixture with a new LE_ var flags it. |
| ASC-152 | P1 | CERBERUS approval record for every live change (tests, red team, replay SAME, owner yes) | arch | CERBERUS | S | - | - | ASC-145 | Landing a fixture change to a live-tagged file without a row fails the helper check. |
| ASC-156 | P1 | Phone performance budget per landing: LCP / TBT for the top 10 pages | perf | ZEPHYR | M | - | - | - | Report for 10 pages; a planted 2 s busy loop fails the budget. |
| ASC-157 | P1 | Every 3D / animated page registers with OlyPerf (tiers, shared loop, 2-context WebGL cap) | perf | ZEPHYR | M | - | - | - | Scan finds 0 raw loops on pages with 3D; stats() shows one loop per page. |
| ASC-165 | P1 | World object contract: every 3D object declares its data binding (source, field, freshness) | world | NEXUS | M | - | - | - | Each 3D page reports its bound share; scenes below 80% bound are listed for rework. |
| ASC-174 | P1 | Decoration diet: gate pure decoration (ambient particles, data rain, globe, random cities) to full tier and... | gfx | ZEPHYR | S | - | - | - | On lite no decor effect starts (test); settings toggle persists. |
| ASC-185 | P1 | METIS decision inbox: open yes/no cards with EV, downside, deadline | ux | METIS | S | - | - | ASC-057 | Fixture with 3 cards sorts by deadline and shows EV fields. |
| ASC-192 | P1 | PANTHEON HQ page: the whole empire in one screen (money truth, bots, research, risks, to-dos) | ux | PANTHEON | S | - | - | ASC-001, ASC-118 | Fixture renders 6 rows with asof; stale inputs are grey. |
| ASC-205 | P1 | PEGASUS: measure signal -> order -> fill latency and run the approved fast-entry test | trading-intel | PEGASUS | M | YES | Run the one fast-entry line at the PC (already approved). | ASC-092 | Report with latency table and fast-entry vs before slippage, n per side. |

## Items that touch live trading (owner's explicit yes + red-team before landing)

- ASC-015 (P1) MEDUSA: fleet-wide freeze with verified receipts + a monthly Sim drill: Yes to the change (touches the execution path) and to a monthly Sim drill time.
- ASC-100 (P1) Root-cause the 08:30-08:45 ET FEED STALE flapping (LE_BarFeed late 1-minute bars): Yes to the fix (live data path); F5 in NinjaScript if the .cs changes.
- ASC-101 (P1) HYPNOS: a safe mid-week update path for eval bots when the PC is off on weekends: Yes to letting eval bots update after the close on weekdays.
- ASC-128 (P2) Telegram command authorization audit (owner chat only, replay, rate limit): Yes to any fix in the control path.
- ASC-129 (P2) Signed and expiring phone control commands (control branch): Yes + one pairing tap on the phone.
- ASC-205 (P1) PEGASUS: measure signal -> order -> fill latency and run the approved fast-entry test: Run the one fast-entry line at the PC (already approved).
- ASC-206 (P2) Switch off the empty Rapid 50K #3 slot in the account config: Remove the empty slot (one Telegram /remove line or TRADE_HOME).
