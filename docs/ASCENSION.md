# ASCENSION: the Olympus concept map (2026-12-07)

The owner named 25 concepts for where Olympus goes next. This page maps each one to what already exists, says whether it is an
**EXPAND** (grow an existing part), **MERGE** (fold several parts into one), **REPURPOSE** (an existing / retired name gets a real job) or
**NEW**, and gives it a real function: inputs, outputs, evidence, and one metric. Then 36 more concepts in the same format.
The work items are in `research/backlog/BACKLOG.json` (rendered: `research/backlog/BACKLOG.md`); the audit behind this page is
`research/backlog/AUDIT.md`. Pages show the **plain name first** (owner: plain words), the Greek name second.

Rules every concept follows (owner principles, non-negotiable):
- **Live bots are never compromised.** Anything that changes strategies, account configs, execution or live risk is `touches_live` in the
  backlog: the owner's explicit yes and a red-team come first. Display / research modules are kept out of the live loop by an import test.
- **Evidence over complexity.** A trading idea goes through `.claude/skills/strategy-test` (pre-registered, costs in, both 2026 halves +
  2021-25, untouched out-of-sample data) and is checked against `docs/TESTED_AND_REJECTED.md` first. None of these concepts re-adds a
  rejected idea (regime / order-flow / news filters, drift switch, grades, closer targets, learned exits); where one comes near, it says why.
- **Nothing fabricated.** A 'learning', 'brain' or 'AI' feature names its inputs, outputs, evidence and metric, shows its age, and greys out
  when stale. Decoration is allowed only when it is labelled as decoration and tiered by the OlyPerf governor (day-olyperf).
- **Money buckets stay apart:** realized payouts, eval spend, open (sim) account profit, projections. Only received money is 'paid'.

## The map

| Concept | Plain name | Kind | Real function | Metric that proves it works | Touches live? | Backlog |
|---|---|---|---|---|---|---|
| *Owner's 25* | | | | | | |
| **PROMETHEUS** | Daily intelligence report | REPURPOSE + MERGE | One report of what Olympus knows, how sure it is and what changed since yesterday; the Forge moves to GENESIS. | 0 unsourced lines; calibration (Brier) of the probabilities it quotes | no | ASC-071 (P1), ASC-153 (P2), ASC-166 (P2), ASC-082 (P3) |
| **TITAN** | Trading command center | EXPAND | Answer 'are we OK and what happens next' in 5 seconds for every account. | seconds from PC event to screen (p95 < 90 s); taps to answer 'are we OK' = 0 | no | ASC-099 (P0), ASC-171 (P2), ASC-186 (P2), ASC-210 (P2) |
| **MULTIVERSE** | Odds simulator | MERGE | One Monte Carlo engine for every pass / payout / bust / allocation number, fed by backtest AND real live trades. | Brier score of pass / payout odds on resolved accounts (< 0.2); 1 MC implementation left | no | ASC-010 (P1), ASC-027 (P1), ASC-031 (P1), ASC-169 (P2) +1 |
| **AEGIS** | Risk guard | EXPAND | Fleet-level capital protection: correlated exposure, room in plain units, breach odds, sizing re-checks. | max simultaneous $ at risk vs fleet room; advice pushes per month that were right | advice only | ASC-007 (P1), ASC-008 (P1), ASC-044 (P2), ASC-138 (P2) +1 |
| **GENESIS** | Strategy lab | MERGE | Discover and test strategies under the proof protocol, with one registry and one lab page. | ideas tested per week, cost per idea, false-pass rate (replication failures) | no | ASC-087 (P1), ASC-055 (P2), ASC-208 (P2) |
| **REACTOR** | Nightly research engine | NEW (revives CRONOS) | Run refreshes and queued, pre-registered experiments unattended within a budget. | freshness breaches (target 0); experiments per week within budget | no | ASC-097 (P0), ASC-077 (P1), ASC-058 (P2), ASC-116 (P2) |
| **ATHENA** | Research library | EXPAND | Make every past experiment findable as data: 'did we test X?' in seconds, with its strength. | top-3 hit rate on a 30-question set (>= 90%); duplicate runs avoided | no | ASC-032 (P1), ASC-033 (P1), ASC-051 (P1), ASC-052 (P1) +4 |
| **SPARTA** | Paper league | NEW (from Colosseum + paper lanes) | Score every paper strategy on the same forward metrics against its own backtest expectation. | forward PF / $ vs expectation band; graduation decisions made with it | no | ASC-062 (P1), ASC-045 (P2), ASC-211 (P3) |
| **CHRONOS** | Time machine | EXPAND (retired app's job) | Replay any past day exactly as the bot saw it, with the code version of that day. | replay parity on archived days (100%) | no | ASC-089 (P2), ASC-176 (P2) |
| **ORACLE** | Calibrated forecasts | EXPAND | Show only forecasts that beat a baseline out of sample, each with its running score; plus edge and K8 posteriors. | calibration error; forecasts dropped when they stop beating baseline | no | ASC-024 (P0), ASC-046 (P2), ASC-177 (P2), ASC-050 (P3) +1 |
| **ARGUS** | Health watch | EXPAND | Detect anomalies and staleness in data, feeds, fills and the PC before they cost money. | detection lead time; false alarms per week (< 1); freshness breaches open > 48 h (0) | no | ASC-088 (P0), ASC-100 (P1), ASC-110 (P1), ASC-042 (P2) +2 |
| **HADES** | Stress tests | NEW | Replay the current fleet over the worst historical windows and the worst trade orderings; chaos-test reporting. | fleet $ loss and accounts dead per window; chaos cases passing | no | ASC-036 (P1), ASC-037 (P2), ASC-140 (P2), ASC-201 (P2) +1 |
| **POSEIDON** | Order flow | EXPAND | Make recorded order flow visible and researchable; one place for the lane's graduation progress. | store completeness (>= 95%); TRIDENT forward n and PF | no | ASC-066 (P2), ASC-090 (P2), ASC-091 (P2), ASC-168 (P2) |
| **HELIOS** | Morning brief | MERGE | One morning brief with macro context, calendar, forecasts and the crowd's event odds, all dated. | brief built daily (100%), sources fresh | no | ASC-093 (P2), ASC-193 (P2), ASC-069 (P3), ASC-070 (P3) +1 |
| **NEMESIS** | Skeptic | REPURPOSE | Try to break every claim before it reaches the owner: battery tests, independent replication, holdout data, pre-registration proof. | replication rate; false passes caught before a card | no | ASC-038 (P1), ASC-040 (P1), ASC-054 (P1), ASC-049 (P2) +1 |
| **HERMES** | Execution quality | REPURPOSE | Measure what execution costs: slippage, latency, stop fills, alert delivery. | median slippage ticks per strategy; alert p95 latency | no | ASC-029 (P1), ASC-092 (P1), ASC-043 (P2), ASC-081 (P3) |
| **DAEDALUS** | Engineering lab | NEW | Keep the codebase fast to change safely: module map, research kit, test budgets, backlog tooling, red-test burn-down. | red tests (0), smoke < 2 min, landing lag | no | ASC-034 (P1), ASC-115 (P1), ASC-134 (P1), ASC-145 (P1) +5 |
| **ELYSIUM** | Milestones | REPURPOSE | Celebrate only real events (a pass, a received payout) with a link to the evidence. | 0 trophies without evidence | no | ASC-172 (P3) |
| **PARADOX** | What-if ledger | NEW | Record the road not taken for owner decisions and hand actions, in $. | 'decision value' per decision type over time | no | ASC-060 (P2), ASC-198 (P2) |
| **INFINITY** | Setup explorer | NEW | Explore high-dimensional setup features visually, with an out-of-sample check printed next to every pattern. | OOS AUC; patterns promoted to the protocol (expected: very few) | no | ASC-200 (P3) |
| **CITADEL** | Security | EXPAND | Close the real exposures: public repo, keys in localStorage, control paths, account 2FA. | open security findings (target 0 high) | some items (owner yes) | ASC-123 (P0), ASC-124 (P0), ASC-075 (P1), ASC-125 (P1) +8 |
| **ODYSSEY** | Scaling plan | EXPAND | Grow the fleet only on evidence: realized payouts, edge posterior, regime weight, firm rules. | $ spent on evals that died before any payout; realized $ per $ spent | purchases = owner | ASC-012 (P1), ASC-011 (P2), ASC-014 (P2) |
| **GATEWAY** | Navigation | EXPAND | Every page <= 2 taps from Home, plain names first, retired pages out of the build. | taps to any page (<= 2); search success on a fixed query set | no | ASC-149 (P2), ASC-155 (P2), ASC-212 (P2), ASC-154 (P3) |
| **NEXUS** | System map | NEW | A generated graph of producer -> file -> page with freshness, plus one registry of accounts, stores and schedules. | % of app data files with a known, fresh producer | no | ASC-016 (P1), ASC-108 (P1), ASC-144 (P1), ASC-148 (P1) +4 |
| **PANTHEON** | HQ | REPURPOSE | One headquarters screen: money truth, bots, research, data, site, PC, owner to-dos; macro moves to HELIOS. | owner answers 'are we OK?' from one screen | no | ASC-192 (P1), ASC-181 (P2) |
| *36 new* | | | | | | |
| **ASTRAEA** | Prop-rule compliance | NEW | Audit every trading day against each account's rules and count near misses. | violations 0; near misses trending down | no (slot cleanup item is owner's) | ASC-013 (P1), ASC-206 (P2) |
| **CERBERUS** | Live-change gate | NEW | Every live change carries its evidence chain: tests, red-team, replay result, the owner's quoted yes. | 100% of live commits with a complete record | guards live | ASC-135 (P1), ASC-151 (P1), ASC-152 (P1) |
| **CHARON** | Money truth | NEW | Carry money across the line from sim to real: realized payouts, eval spend, open profit and projections kept apart. | 0 mixed or untagged money numbers | no | ASC-001 (P0), ASC-002 (P0), ASC-184 (P0), ASC-003 (P1) +6 |
| **ARIADNE** | Number provenance | NEW | Every number on screen can say where it came from and how old it is. | data cards without asof (0) | no | ASC-072 (P0), ASC-098 (P0), ASC-074 (P1), ASC-080 (P1) +5 |
| **CASSANDRA** | Warning scorecard | NEW | Score every warning, forecast and advice after the fact. | calibration error per source | no | ASC-026 (P1), ASC-028 (P1), ASC-067 (P2), ASC-078 (P2) |
| **SISYPHUS** | Research budget | NEW | Count what research costs and stop lines that keep failing; judge passes against the whole search. | hours per pass; paused families | no | ASC-039 (P1), ASC-041 (P1), ASC-056 (P1) |
| **ACHILLES** | Weak spots | NEW | Register single points of failure and rehearse recovery. | SPOFs with a tested recovery | no | ASC-103 (P2), ASC-104 (P2) |
| **PANDORA** | Tail-risk register | NEW | Plan responses to rare, large business risks (rule change, payout denial, automation ban). | risks with a response or a watch (100%) | no | ASC-023 (P1) |
| **METIS** | Decision support | NEW | Give every owner yes/no the same evidence pack: expected $, worst case, reversibility, deadline. | median age of open decisions | decisions may be live | ASC-006 (P1), ASC-185 (P1), ASC-119 (P2) |
| **MNEMOSYNE** | Memory and journal | EXPAND | Remember decisions, trades and nightly scorecards as time series and review them. | decisions with a 30/90-day follow-up | no | ASC-057 (P1), ASC-061 (P2), ASC-079 (P2), ASC-204 (P3) |
| **JANUS** | Live vs model | EXPAND | Show for each trade and each day where real $ differed from the model and why. | $ gap explained (%) | no | ASC-035 (P1), ASC-063 (P1), ASC-064 (P1) |
| **ECHO** | Replay parity | NEW | Golden replay days (rolls, hand closes, multi-lane) that must always reproduce. | parity 100% | no | ASC-139 (P2) |
| **GAIA** | Data catalog | NEW | One manifest of every dataset with coverage, gaps, checksums and freshness. | loaders using the manifest (100%) | no | ASC-083 (P1), ASC-085 (P2), ASC-086 (P2) |
| **EREBUS** | Data gaps | NEW | Map what we did not see (missing days, outages) and make research state its exclusions. | registry rows stating exclusions | no | ASC-084 (P2) |
| **DIKE** | Cost realism | NEW | One source of costs for research and live; no hard-coded optimism. | hard-coded cost constants (0) | no | ASC-030 (P1) |
| **PEGASUS** | Speed of entry | NEW | Measure signal -> order -> fill latency and run the approved fast-entry test. | ticks saved per fill | yes (approved, owner runs) | ASC-205 (P1) |
| **IRIS** | Alert quality | NEW | Measure alert delivery, latency and noise; protect the ntfy budget. | p95 delivery latency; days over budget (0) | no | ASC-106 (P2), ASC-107 (P2), ASC-190 (P3) |
| **HYPNOS** | PC schedule | NEW | Make updates land when the PC is actually on and flat. | landing-to-PC lag | yes (owner) | ASC-101 (P1) |
| **HERACLES** | Owner time saver | NEW | Count the owner's hands steps and automate them away. | owner minutes per week | no | ASC-102 (P1), ASC-112 (P1), ASC-113 (P2), ASC-118 (P2) |
| **ASCLEPIUS** | Incident reviews | NEW | One registry of incidents with root causes, fixes, tests and recurrence; account-death reviews. | time to detect / recover | no | ASC-105 (P1), ASC-022 (P2), ASC-109 (P3) |
| **PLEIADES** | Strategy correlation | NEW | Show how live and paper strategies move together and fail together. | HHI of fleet risk | no | ASC-009 (P2), ASC-048 (P2) |
| **AGON** | Helper scorecard | NEW | Track which helpers' findings replicate and route research work accordingly. | false-pass rate per helper type | no | ASC-073 (P1), ASC-199 (P2) |
| **OLYMPIA** | Monthly report | NEW | A monthly honest report: money truth, accounts born and dead, research hit rate, incidents, decisions. | delivered monthly | no | ASC-117 (P2) |
| **TELOS** | Goals | EXPAND | Owner targets tracked against realized money only. | progress % | no | ASC-195 (P3) |
| **MEDUSA** | Emergency freeze | EXPAND | Freeze the whole fleet with verified receipts, drilled monthly in Sim. | drill pass rate (100%) | yes (owner) | ASC-015 (P1) |
| **LETHE** | Retention | NEW | One retention policy for PC and cloud disk. | free disk above budget | no | ASC-095 (P2) |
| **ZEPHYR** | Fast site | EXPAND | Keep every page fast and battery-friendly: budgets, lazy 3D, lite lane, decoration diet. | LCP < 2.5 s, TBT < 600 ms (4x CPU) | no | ASC-156 (P1), ASC-157 (P1), ASC-174 (P1), ASC-158 (P2) +8 |
| **MOMUS** | Design critic | NEW | Automated screenshot sweeps scored against a rubric; visual regression. | rubric score trend | no | ASC-141 (P2), ASC-187 (P2), ASC-182 (P3), ASC-196 (P3) |
| **HORAE** | Market calendar | EXPAND | One calendar authority (rolls, holidays, releases) checked against official sources; roll verification. | calendar mismatches (0) | no | ASC-068 (P1), ASC-096 (P1), ASC-094 (P3) |
| **PROTEUS** | Regime view | NEW | Describe which world the recent trades look like (2026-like vs 2021-25-like) and each strategy's record per vol band. | detection delay; false flips | no | ASC-025 (P1), ASC-047 (P2) |
| **THEMIS** | Firm rulebooks | EXPAND | Verified rule profiles for other firms, with change alerts. | unverified fields for the top 3 firms (0) | no | ASC-203 (P2) |
| **CROESUS** | Taxes | EXPAND | Tax set-aside from received payouts only. | set-aside = rate x received | no | ASC-004 (P2) |
| **PENELOPE** | Repo tidy | NEW | Classify and tidy branches and legacy files without losing anything. | branch count < 150; 0 root study files | no | ASC-120 (P2), ASC-146 (P2) |
| **CHIRON** | Runbooks | EXPAND | Each critical alert links a 3-step card for the owner. | critical kinds with a runbook (100%) | no | ASC-194 (P2) |
| **AMALTHEA** | Payout timing | EXPAND | Show the binding payout condition and when it clears, per funded account. | date calibration | no | ASC-005 (P1) |
| **TALOS** | PC guardian | EXPAND | Watch the PC environment (OS, NinjaTrader version, disk, clock, CPU budget) for silent changes. | changes caught the same day | no | ASC-111 (P2), ASC-207 (P2) |

### What folds where (existing apps)

| Existing app / part | Today (2026-12-07) | Goes to |
|---|---|---|
| Prometheus (`prometheus`, the LIT Forge) | forge.json frozen 2026-11-17 | name -> PROMETHEUS report; Forge content -> GENESIS lab |
| Daphne (`tree`), Colosseum (archived) | tree.json 2026-11-03, extra.json 2026-11-20 | GENESIS lab (registry view) |
| Pantheon (`pantheon`, macro 'data gods') | pantheon.json 2026-11-20 | macro rows -> HELIOS; the name -> PANTHEON HQ |
| Fates / Moirai (pass odds) | fates.json 2026-11-20 (frozen balances) | MULTIVERSE (shared MC, live-weighted) |
| Chronos (retired -> nq #pastCard), Odeon reels, story, replay | work, separate controls | CHRONOS scrubber on point-in-time snapshots |
| Argus (100 eyes) | real health lights | ARGUS: + baselines, freshness, anomaly z-scores |
| Aegis (risk guard) | per-account drawdown | AEGIS: + fleet exposure, room in losses, breach odds |
| Oracle (radar) | real PC post, demo fallback | ORACLE: calibrated forecasts only |
| Nemesis (archived journal of losers) | content in Journal | name -> NEMESIS skeptic; losers -> MNEMOSYNE post-mortems |
| Hermes (retired 'Wrapped') | redirects to Ledger | name -> HERMES execution quality |
| Nike / Arena / Kratos (retired / archived) | XP, discipline scores | ELYSIUM: real events only, no points |
| Brain (64k-particle 3D), nq/brain, nq/brains, cities/brain, Mind | few real signals + decoration | one Brain page; 3D bound to real signals (PROMETHEUS) |
| Data City / Hellas / Athens / Olympus World | daily random city + app towers | world bound to the registry (ATHENA) and NEXUS health |
| Strategies page (nq/strategies.html) | SAMPLE placeholders since 2026-12-01 | TITAN: real export, nightly |
| Jarvis 'agents working now' | bundled list from 2026-11-11, undated | AGON / ARIADNE: real activity ledger with dates |

## The owner's 25 concepts

### PROMETHEUS: Daily intelligence report (REPURPOSE + MERGE)
- **Today / builds on:** app `prometheus` (the LIT Forge, forge.json frozen 2026-11-17); engine/mind.py, brain.py, brain_feed.py, zeus_learn.py, market_learn.py, wsbrain.py
- **Function:** One report of what Olympus knows, how sure it is and what changed since yesterday; the Forge moves to GENESIS.
- **Inputs -> outputs:** PC status post, money truth, edge posterior, regime weight, forecast registry, decision log -> tools/web_public/prometheus/report.json (<= 12 lines, each with src + asof), Telegram text, voice
- **Evidence:** every line links a file and its build time; stale inputs printed as stale. **Metric:** 0 unsourced lines; calibration (Brier) of the probabilities it quotes.
- **Guard:** never invents a 'thought'; never advises a trade; a missing input says 'no data since X'. **Touches live:** no.
- **Backlog:** ASC-071 (P1), ASC-153 (P2), ASC-166 (P2), ASC-082 (P3)

### TITAN: Trading command center (EXPAND)
- **Today / builds on:** NQ home (cinema look A, v5 frame preview), War Room, Ares gate card, Trading, Accounts
- **Function:** Answer 'are we OK and what happens next' in 5 seconds for every account.
- **Inputs -> outputs:** PC status post (glance, bars, open trades, cx exposure), readiness, gate verdicts -> one screen: verdict, open risk $, today $, next window, blockers; time-to-know stamp
- **Evidence:** each tile shows the post age; GO/WAIT/HALT only with a post under 20 min. **Metric:** seconds from PC event to screen (p95 < 90 s); taps to answer 'are we OK' = 0.
- **Guard:** no order buttons beyond the existing Tailscale-only safety switch. **Touches live:** no.
- **Backlog:** ASC-099 (P0), ASC-171 (P2), ASC-186 (P2), ASC-210 (P2)

### MULTIVERSE: Odds simulator (MERGE)
- **Today / builds on:** Fates (frozen 2026-11-20), engine/eval_mc.py, tools/money/fleet_plan.py, payodds 12-07, quant portfolio MC
- **Function:** One Monte Carlo engine for every pass / payout / bust / allocation number, fed by backtest AND real live trades.
- **Inputs -> outputs:** trade distributions (backtest prior + live posterior), live sizing functions, firm rules (engine/firms) -> research/lab/survival.json, payout_dates.json, forward_bands.json, next_buy.json; fan visuals
- **Evidence:** golden test reproduces the 12-07 payodds table; forecasts logged and scored at resolution. **Metric:** Brier score of pass / payout odds on resolved accounts (< 0.2); 1 MC implementation left.
- **Guard:** always shows both regimes (2026-like, 2021-25-like); never one rosy number. **Touches live:** no.
- **Backlog:** ASC-010 (P1), ASC-027 (P1), ASC-031 (P1), ASC-169 (P2), ASC-179 (P3)

### AEGIS: Risk guard (EXPAND)
- **Today / builds on:** app `aegis`, engine/risk_alarm.py, guards.py, circuit_breaker.py, hand_hedge.py, phone_safety.py
- **Function:** Fleet-level capital protection: correlated exposure, room in plain units, breach odds, sizing re-checks.
- **Inputs -> outputs:** open trades + stops per account, rooms, average loss per strategy, MC breach odds -> status-post block cx, account health lines, advice pushes, quarterly sizing report
- **Evidence:** each number traceable to the PC post; breach odds calibrated. **Metric:** max simultaneous $ at risk vs fleet room; advice pushes per month that were right.
- **Guard:** advice only; the bot's own stops and sizing are untouched unless the owner approves a change. **Touches live:** advice only.
- **Backlog:** ASC-007 (P1), ASC-008 (P1), ASC-044 (P2), ASC-138 (P2), ASC-178 (P3)

### GENESIS: Strategy lab (MERGE)
- **Today / builds on:** tools/factory, tools/ideamill.py, engine/learn_loop.py, Prometheus Forge, Daphne tree, Colosseum
- **Function:** Discover and test strategies under the proof protocol, with one registry and one lab page.
- **Inputs -> outputs:** pre-registered SPECs, research kit, fresh books, registry (dedupe) -> registry rows, CARD.md, the lab page; nearest misses with reasons
- **Evidence:** pre-registration commit before results; program-level DSR; replication. **Metric:** ideas tested per week, cost per idea, false-pass rate (replication failures).
- **Guard:** a PASS is a card for the owner, never a live change; rejected ideas need a written new angle. **Touches live:** no.
- **Backlog:** ASC-087 (P1), ASC-055 (P2), ASC-208 (P2)

### REACTOR: Nightly research engine (NEW (revives CRONOS))
- **Today / builds on:** tools/cronos (not running: live cronos/status.json published:false), finder loop, learn loop, ideamill nightly
- **Function:** Run refreshes and queued, pre-registered experiments unattended within a budget.
- **Inputs -> outputs:** cronos registry, research queue (ranked), budgets -> fresh site data, registry rows, a weekly digest
- **Evidence:** status.json with per-task times; experiment rows with prereg commits. **Metric:** freshness breaches (target 0); experiments per week within budget.
- **Guard:** hashes live files before / after like learn_loop; never touches live_model*.json. **Touches live:** no.
- **Backlog:** ASC-097 (P0), ASC-077 (P1), ASC-058 (P2), ASC-116 (P2)

### ATHENA: Research library (EXPAND)
- **Today / builds on:** Archive, Clio, docs/TESTED_AND_REJECTED.md (571 lines), research/writeups (312), athena (archived)
- **Function:** Make every past experiment findable as data: 'did we test X?' in seconds, with its strength.
- **Inputs -> outputs:** experiment registry (backfilled from the rejected list and factory cards) -> search on Archive, reliability scores, duplicate check before runs
- **Evidence:** each row keeps its source line / file. **Metric:** top-3 hit rate on a 30-question set (>= 90%); duplicate runs avoided.
- **Guard:** the registry never rewrites a verdict without a new dated row. **Touches live:** no.
- **Backlog:** ASC-032 (P1), ASC-033 (P1), ASC-051 (P1), ASC-052 (P1), ASC-053 (P1), ASC-076 (P2), ASC-147 (P2), ASC-167 (P2)

### SPARTA: Paper league (NEW (from Colosseum + paper lanes))
- **Today / builds on:** POSEIDON Sim lane + of_grad, Drive-T shadow, TRIDENT (day-ofstrat), BLITZ paper, forward_paper leads, Colosseum (archived)
- **Function:** Score every paper strategy on the same forward metrics against its own backtest expectation.
- **Inputs -> outputs:** forward ledgers of each lane, pre-registered gates -> research/lab/sparta.json, Ready page league table, correlation map
- **Evidence:** forward-only trades after the pre-registration date. **Metric:** forward PF / $ vs expectation band; graduation decisions made with it.
- **Guard:** graduation = full protocol + owner's yes; paper never routes to a live account. **Touches live:** no.
- **Backlog:** ASC-062 (P1), ASC-045 (P2), ASC-211 (P3)

### CHRONOS: Time machine (EXPAND (retired app's job))
- **Today / builds on:** nq #pastCard, real-trade replay, Odeon reels, nq/story, update-gate replays
- **Function:** Replay any past day exactly as the bot saw it, with the code version of that day.
- **Inputs -> outputs:** point-in-time snapshots (bars, levels, calendar, model version), thought log -> one scrubber component used by every replay page
- **Evidence:** replay reproduces the logged decisions bit-exact. **Metric:** replay parity on archived days (100%).
- **Guard:** replays are labelled replays; never mixed into live numbers. **Touches live:** no.
- **Backlog:** ASC-089 (P2), ASC-176 (P2)

### ORACLE: Calibrated forecasts (EXPAND)
- **Today / builds on:** app `oracle` (live radar), engine/dol_map.py (AUC 0.83), range forecast (MAE 116 vs 131), news move bands
- **Function:** Show only forecasts that beat a baseline out of sample, each with its running score; plus edge and K8 posteriors.
- **Inputs -> outputs:** forecasts logged before 09:30 ET, outcomes after 16:00, live trades for posteriors -> forecast registry, edge_post.json, radar layers with scores
- **Evidence:** forward Brier / MAE vs baseline, updated weekly. **Metric:** calibration error; forecasts dropped when they stop beating baseline.
- **Guard:** no direction forecasts (rejected); display only. **Touches live:** no.
- **Backlog:** ASC-024 (P0), ASC-046 (P2), ASC-177 (P2), ASC-050 (P3), ASC-180 (P3)

### ARGUS: Health watch (EXPAND)
- **Today / builds on:** app `argus` (100 eyes = health lights), engine/ai_watch.py, readiness.py, data_health, freshness
- **Function:** Detect anomalies and staleness in data, feeds, fills and the PC before they cost money.
- **Inputs -> outputs:** status posts, data catalog, published JSON ages, poll timing, fills -> Board lines, Argus eyes, datahealth cards
- **Evidence:** replayed incidents detected; false alarms counted. **Metric:** detection lead time; false alarms per week (< 1); freshness breaches open > 48 h (0).
- **Guard:** alerts only; nothing blocks an entry unless an existing owner-approved guard does. **Touches live:** no.
- **Backlog:** ASC-088 (P0), ASC-100 (P1), ASC-110 (P1), ASC-042 (P2), ASC-065 (P2), ASC-209 (P2)

### HADES: Stress tests (NEW)
- **Today / builds on:** bad-case study, tests/test_exec_failures.py (14 cases), rehearse_day, killdrill notes
- **Function:** Replay the current fleet over the worst historical windows and the worst trade orderings; chaos-test reporting.
- **Inputs -> outputs:** 2021-25 worst windows chosen by a pre-stated rule, live trade set, reporting code -> research/handoff/<date>/hades/REPORT.md, stress theatre, chaos test suite
- **Evidence:** window selection rule written before the run; seeded reproducibility. **Metric:** fleet $ loss and accounts dead per window; chaos cases passing.
- **Guard:** results inform spending and safeguards; no automatic live change. **Touches live:** no.
- **Backlog:** ASC-036 (P1), ASC-037 (P2), ASC-140 (P2), ASC-201 (P2), ASC-170 (P3)

### POSEIDON: Order flow (EXPAND)
- **Today / builds on:** order-flow pillar: LE_TickRec (~300 days), of-store, of_grad gate, Sim lane, footprint strip; TRIDENT spec (day-ofstrat); LE_DepthRec (pending)
- **Function:** Make recorded order flow visible and researchable; one place for the lane's graduation progress.
- **Inputs -> outputs:** ofsum 5-minute summaries (buy / sell / big lots), depth once recorded -> footprint / heatmap replay, POSEIDON card, completeness report
- **Evidence:** renders from the store only; completeness % shown. **Metric:** store completeness (>= 95%); TRIDENT forward n and PF.
- **Guard:** OF as a LIT/ATLAS filter is rejected twice; no re-add without a new angle. **Touches live:** no.
- **Backlog:** ASC-066 (P2), ASC-090 (P2), ASC-091 (P2), ASC-168 (P2)

### HELIOS: Morning brief (MERGE)
- **Today / builds on:** app `helios`, tools/morning_brief.py, Market Brain (wsbrain), Pantheon data gods (frozen 2026-11-20)
- **Function:** One morning brief with macro context, calendar, forecasts and the crowd's event odds, all dated.
- **Inputs -> outputs:** wsbrain 'wb' block, Pantheon sources, econ calendar, Kalshi public odds -> nq/brief.json, Helios page, 07:30 push
- **Evidence:** every row carries its source date. **Metric:** brief built daily (100%), sources fresh.
- **Guard:** display only; the bot never reads it (import-graph test). **Touches live:** no.
- **Backlog:** ASC-093 (P2), ASC-193 (P2), ASC-069 (P3), ASC-070 (P3), ASC-202 (P3)

### NEMESIS: Skeptic (REPURPOSE)
- **Today / builds on:** red-team branches, skeptic agents, factory placebo + Holm, tools/lookahead_audit.py; app `nemesis` (archived journal)
- **Function:** Try to break every claim before it reaches the owner: battery tests, independent replication, holdout data, pre-registration proof.
- **Inputs -> outputs:** PASS / WATCH registry rows, their SPECs -> battery results, replication rows, prereg check report
- **Evidence:** replication by a helper with the SPEC only. **Metric:** replication rate; false passes caught before a card.
- **Guard:** a claim that skips NEMESIS cannot become a Decide card. **Touches live:** no.
- **Backlog:** ASC-038 (P1), ASC-040 (P1), ASC-054 (P1), ASC-049 (P2), ASC-059 (P2)

### HERMES: Execution quality (REPURPOSE)
- **Today / builds on:** fill_audit, fill_cost, zeus_learn fills, live_learning execution learning, alert_bus; app `hermes` (retired Wrapped)
- **Function:** Measure what execution costs: slippage, latency, stop fills, alert delivery.
- **Inputs -> outputs:** fills dataset (sent_at, fill time, model price), alert receipts -> slippage model, latency tables, alert SLO report
- **Evidence:** n per bucket with intervals. **Metric:** median slippage ticks per strategy; alert p95 latency.
- **Guard:** measurement only; fast-entry is a separate owner-approved live item. **Touches live:** no.
- **Backlog:** ASC-029 (P1), ASC-092 (P1), ASC-043 (P2), ASC-081 (P3)

### DAEDALUS: Engineering lab (NEW)
- **Today / builds on:** tests/smoke.py, run_area, ship.py, land-helper skill, bump_versions
- **Function:** Keep the codebase fast to change safely: module map, research kit, test budgets, backlog tooling, red-test burn-down.
- **Inputs -> outputs:** engine module docstrings and imports, test timings, backlog -> engine/MODULES.json, research/kit, test time table, backlog checks in ship
- **Evidence:** tests and generated maps. **Metric:** red tests (0), smoke < 2 min, landing lag.
- **Guard:** helpers never edit lead-only files (sw.js, build_web_dashboard.py, apps.js, olympus.js APPS). **Touches live:** no.
- **Backlog:** ASC-034 (P1), ASC-115 (P1), ASC-134 (P1), ASC-145 (P1), ASC-114 (P2), ASC-137 (P2), ASC-121 (P3), ASC-143 (P3), ASC-175 (P3)

### ELYSIUM: Milestones (REPURPOSE)
- **Today / builds on:** Nike trophy hall, Arena XP, Kratos (all retired / archived), payout rings
- **Function:** Celebrate only real events (a pass, a received payout) with a link to the evidence.
- **Inputs -> outputs:** lifecycle events, money truth -> milestone hall
- **Evidence:** each trophy links a ledger row. **Metric:** 0 trophies without evidence.
- **Guard:** no XP, no points, no streaks for activity. **Touches live:** no.
- **Backlog:** ASC-172 (P3)

### PARADOX: What-if ledger (NEW)
- **Today / builds on:** tools/handclose_cost.py, Kalshi what-if, hold-or-close cockpit, exit_signal_gains
- **Function:** Record the road not taken for owner decisions and hand actions, in $.
- **Inputs -> outputs:** decision log, hand-close events, the twin's exits, shared MC -> counterfactual columns in the decision log; hand-close running total
- **Evidence:** same simulator as everything else; alternatives labelled paper. **Metric:** 'decision value' per decision type over time.
- **Guard:** counterfactual $ is never added to real totals. **Touches live:** no.
- **Backlog:** ASC-060 (P2), ASC-198 (P2)

### INFINITY: Setup explorer (NEW)
- **Today / builds on:** mind.py features, ict_features.py, Data City's 67k scored combos, Pinakes
- **Function:** Explore high-dimensional setup features visually, with an out-of-sample check printed next to every pattern.
- **Inputs -> outputs:** setup feature tables, holdout vault -> 2D map page with OOS AUC
- **Evidence:** holdout separation, not in-sample clusters. **Metric:** OOS AUC; patterns promoted to the protocol (expected: very few).
- **Guard:** ML direction / meta-label filters were rejected; this is exploration, not a signal. **Touches live:** no.
- **Backlog:** ASC-200 (P3)

### CITADEL: Security (EXPAND)
- **Today / builds on:** status signing (ECDSA), phone_safety (Tailscale only), test_repo_secrets, PRIVACY docs, day-privaterepo-rt
- **Function:** Close the real exposures: public repo, keys in localStorage, control paths, account 2FA.
- **Inputs -> outputs:** git history scan, site crawl, control code -> private repo, key vault, CSP, signed commands, checklists
- **Evidence:** gh api visibility, crawl reports, red-team PASS. **Metric:** open security findings (target 0 high).
- **Guard:** control-path fixes touch live and need the owner's yes. **Touches live:** some items (owner yes).
- **Backlog:** ASC-123 (P0), ASC-124 (P0), ASC-075 (P1), ASC-125 (P1), ASC-130 (P1), ASC-126 (P2), ASC-127 (P2), ASC-128 (P2), ASC-129 (P2), ASC-132 (P2), ASC-133 (P2), ASC-131 (P3)

### ODYSSEY: Scaling plan (EXPAND)
- **Today / builds on:** engine/scale_plan.py, buy_gate.py, money_book next_buy, fleet plan, Hera, firms report 12-07
- **Function:** Grow the fleet only on evidence: realized payouts, edge posterior, regime weight, firm rules.
- **Inputs -> outputs:** money truth, edge and regime posteriors, firm rule profiles, MC -> scale gate state, next-buy ranking, firm-2 cards
- **Evidence:** gate inputs shown with dates. **Metric:** $ spent on evals that died before any payout; realized $ per $ spent.
- **Guard:** buying is the owner's act; new accounts are live items. **Touches live:** purchases = owner.
- **Backlog:** ASC-012 (P1), ASC-011 (P2), ASC-014 (P2)

### GATEWAY: Navigation (EXPAND)
- **Today / builds on:** gate/ Home, gate-catalog.js (ARENAS, REPLACE, FACTS), gate-nav.js, day-olyorg's 8 groups
- **Function:** Every page <= 2 taps from Home, plain names first, retired pages out of the build.
- **Inputs -> outputs:** app registry, catalog -> Home, groups, redirects, search
- **Evidence:** nav crawler. **Metric:** taps to any page (<= 2); search success on a fixed query set.
- **Guard:** lead wires the catalog and sw.js. **Touches live:** no.
- **Backlog:** ASC-149 (P2), ASC-155 (P2), ASC-212 (P2), ASC-154 (P3)

### NEXUS: System map (NEW)
- **Today / builds on:** docs/OLYMPUS_MAP.md (generated), Board events, datapipe, pc_feed, cronos registry
- **Function:** A generated graph of producer -> file -> page with freshness, plus one registry of accounts, stores and schedules.
- **Inputs -> outputs:** map data, tool outputs, store checks, post schema -> olympus/nexus.json, schedule doc, account registry, post schema
- **Evidence:** generated from code, not hand-written. **Metric:** % of app data files with a known, fresh producer.
- **Guard:** read-only. **Touches live:** no.
- **Backlog:** ASC-016 (P1), ASC-108 (P1), ASC-144 (P1), ASC-148 (P1), ASC-165 (P1), ASC-122 (P2), ASC-150 (P2), ASC-173 (P3)

### PANTHEON: HQ (REPURPOSE)
- **Today / builds on:** app `pantheon` (macro 'data gods', frozen 2026-11-20)
- **Function:** One headquarters screen: money truth, bots, research, data, site, PC, owner to-dos; macro moves to HELIOS.
- **Inputs -> outputs:** truth.json, PC post, edge posterior, registry summary, NEXUS, to-do list -> HQ page (2D first, 6-pillar scene on full tier)
- **Evidence:** every row dated; stale rows grey. **Metric:** owner answers 'are we OK?' from one screen.
- **Guard:** no number without a source. **Touches live:** no.
- **Backlog:** ASC-192 (P1), ASC-181 (P2)

## 36 additional concepts

Each one exists because the audit found a gap with a measurable fix; none is decoration.

### ASTRAEA: Prop-rule compliance (NEW)
- **Today / builds on:** engine/firms.py, rules_watch, account_rules tests, keepalive
- **Function:** Audit every trading day against each account's rules and count near misses.
- **Inputs -> outputs:** day bundles, firm profiles -> compliance ledger, near-miss trend
- **Evidence:** rule source + date per check. **Metric:** violations 0; near misses trending down.
- **Guard:** audit after the fact; the bot's own pre-trade checks stay as they are. **Touches live:** no (slot cleanup item is owner's).
- **Backlog:** ASC-013 (P1), ASC-206 (P2)

### CERBERUS: Live-change gate (NEW)
- **Today / builds on:** update gate (replay SAME), red teams, land-helper
- **Function:** Every live change carries its evidence chain: tests, red-team, replay result, the owner's quoted yes.
- **Inputs -> outputs:** module map tags, landing metadata -> live_changes.jsonl, import guard, switch inventory
- **Evidence:** the record itself. **Metric:** 100% of live commits with a complete record.
- **Guard:** blocks landings without a record. **Touches live:** guards live.
- **Backlog:** ASC-135 (P1), ASC-151 (P1), ASC-152 (P1)

### CHARON: Money truth (NEW)
- **Today / builds on:** Ledger, payout_autopilot record, research/business CSVs, nt_money
- **Function:** Carry money across the line from sim to real: realized payouts, eval spend, open profit and projections kept apart.
- **Inputs -> outputs:** expenses, payouts (received), PC balances, plans -> money/truth.json, Home money line, timelines, ROI
- **Evidence:** received amounts match the bank. **Metric:** 0 mixed or untagged money numbers.
- **Guard:** projections always say ESTIMATE. **Touches live:** no.
- **Backlog:** ASC-001 (P0), ASC-002 (P0), ASC-184 (P0), ASC-003 (P1), ASC-021 (P1), ASC-017 (P2), ASC-018 (P2), ASC-019 (P2), ASC-189 (P2), ASC-020 (P3)

### ARIADNE: Number provenance (NEW)
- **Today / builds on:** SAMPLE banners, 'PC X min ago', CRONOS freshness rules
- **Function:** Every number on screen can say where it came from and how old it is.
- **Inputs -> outputs:** producer stamps, SLA table -> asof chips, Jarvis citations, freshness contract test
- **Evidence:** crawler tests. **Metric:** data cards without asof (0).
- **Guard:** stale data greys out instead of looking live. **Touches live:** no.
- **Backlog:** ASC-072 (P0), ASC-098 (P0), ASC-074 (P1), ASC-080 (P1), ASC-136 (P1), ASC-142 (P2), ASC-188 (P2), ASC-191 (P2), ASC-213 (P2)

### CASSANDRA: Warning scorecard (NEW)
- **Today / builds on:** circuit_breaker, edge_health, tp_alert, hold-or-close cockpit
- **Function:** Score every warning, forecast and advice after the fact.
- **Inputs -> outputs:** forecast log, advice events, outcomes -> calibration tables, decay monitor with stated error rates
- **Evidence:** Brier / hit rates with n. **Metric:** calibration error per source.
- **Guard:** an unscored predictor is removed from screens. **Touches live:** no.
- **Backlog:** ASC-026 (P1), ASC-028 (P1), ASC-067 (P2), ASC-078 (P2)

### SISYPHUS: Research budget (NEW)
- **Today / builds on:** finder loop cadence rules, usage rules (owner 2026-11-15)
- **Function:** Count what research costs and stop lines that keep failing; judge passes against the whole search.
- **Inputs -> outputs:** registry, helper hours / tokens -> cost ledger, family pause flags, program DSR, power planner
- **Evidence:** registry counts. **Metric:** hours per pass; paused families.
- **Guard:** a paused family reopens only with a written new angle. **Touches live:** no.
- **Backlog:** ASC-039 (P1), ASC-041 (P1), ASC-056 (P1)

### ACHILLES: Weak spots (NEW)
- **Today / builds on:** DISASTER_RECOVERY.md, FAILURE_MAP.md, weekly encrypted backup
- **Function:** Register single points of failure and rehearse recovery.
- **Inputs -> outputs:** system inventory -> SPOF register, drill logs
- **Evidence:** drill timings. **Metric:** SPOFs with a tested recovery.
- **Guard:** no paid standby services. **Touches live:** no.
- **Backlog:** ASC-103 (P2), ASC-104 (P2)

### PANDORA: Tail-risk register (NEW)
- **Today / builds on:** rules_watch, MFFU support notes, firm-2 study
- **Function:** Plan responses to rare, large business risks (rule change, payout denial, automation ban).
- **Inputs -> outputs:** risks with signs and responses -> docs/RISK_REGISTER.md
- **Evidence:** monthly review entries. **Metric:** risks with a response or a watch (100%).
- **Guard:** planning only. **Touches live:** no.
- **Backlog:** ASC-023 (P1)

### METIS: Decision support (NEW)
- **Today / builds on:** Decide cards (decisions.json), Board
- **Function:** Give every owner yes/no the same evidence pack: expected $, worst case, reversibility, deadline.
- **Inputs -> outputs:** registry rows, MC, decision log -> decision inbox, generated cards
- **Evidence:** linked studies. **Metric:** median age of open decisions.
- **Guard:** Claude proposes, the owner decides. **Touches live:** decisions may be live.
- **Backlog:** ASC-006 (P1), ASC-185 (P1), ASC-119 (P2)

### MNEMOSYNE: Memory and journal (EXPAND)
- **Today / builds on:** app `journal` (Mnemosyne), lit_losses.py, zeus_learn
- **Function:** Remember decisions, trades and nightly scorecards as time series and review them.
- **Inputs -> outputs:** decision log, post-mortems, scorecards -> decision log with realized $, trade post-mortems, zeus history
- **Evidence:** realized follow-ups. **Metric:** decisions with a 30/90-day follow-up.
- **Guard:** facts, not motivational text. **Touches live:** no.
- **Backlog:** ASC-057 (P1), ASC-061 (P2), ASC-079 (P2), ASC-204 (P3)

### JANUS: Live vs model (EXPAND)
- **Today / builds on:** engine/live_vs_bt.py, circuit_breaker, shadow_eval
- **Function:** Show for each trade and each day where real $ differed from the model and why.
- **Inputs -> outputs:** per-trade live vs twin rows -> trade cards, forward bands, missed-trade ledger
- **Evidence:** decompositions that sum to the difference. **Metric:** $ gap explained (%).
- **Guard:** read-only. **Touches live:** no.
- **Backlog:** ASC-035 (P1), ASC-063 (P1), ASC-064 (P1)

### ECHO: Replay parity (NEW)
- **Today / builds on:** update gate replays, tests.test_lit_live
- **Function:** Golden replay days (rolls, hand closes, multi-lane) that must always reproduce.
- **Inputs -> outputs:** point-in-time snapshots -> golden corpus in the update gate
- **Evidence:** SAME results. **Metric:** parity 100%.
- **Guard:** tests only. **Touches live:** no.
- **Backlog:** ASC-139 (P2)

### GAIA: Data catalog (NEW)
- **Today / builds on:** data/ exports, NT bars, ticks, research caches
- **Function:** One manifest of every dataset with coverage, gaps, checksums and freshness.
- **Inputs -> outputs:** file scans -> data/manifest.json
- **Evidence:** checksums. **Metric:** loaders using the manifest (100%).
- **Guard:** futures data only (no Yahoo / CFD). **Touches live:** no.
- **Backlog:** ASC-083 (P1), ASC-085 (P2), ASC-086 (P2)

### EREBUS: Data gaps (NEW)
- **Today / builds on:** data_health, feed-stale logs
- **Function:** Map what we did not see (missing days, outages) and make research state its exclusions.
- **Inputs -> outputs:** catalog, outage logs -> data/gaps.json, registry 'excluded_days'
- **Evidence:** gap lists. **Metric:** registry rows stating exclusions.
- **Guard:** read-only. **Touches live:** no.
- **Backlog:** ASC-084 (P2)

### DIKE: Cost realism (NEW)
- **Today / builds on:** engine/costs.py, LEDGER 11-20 commission finding
- **Function:** One source of costs for research and live; no hard-coded optimism.
- **Inputs -> outputs:** code scan -> single-source test, cost-shock columns
- **Evidence:** grep test. **Metric:** hard-coded cost constants (0).
- **Guard:** never lowers costs to pass an idea. **Touches live:** no.
- **Backlog:** ASC-030 (P1)

### PEGASUS: Speed of entry (NEW)
- **Today / builds on:** engine/fast_entry.py (owner YES 12-01, not applied), poll timing work
- **Function:** Measure signal -> order -> fill latency and run the approved fast-entry test.
- **Inputs -> outputs:** fill stamps -> latency tables, 2-week fast-entry report
- **Evidence:** n per side. **Metric:** ticks saved per fill.
- **Guard:** the switch is the owner's line at the PC. **Touches live:** yes (approved, owner runs).
- **Backlog:** ASC-205 (P1)

### IRIS: Alert quality (NEW)
- **Today / builds on:** alert_bus, alert_map, tg_simple, ntfy budget rules
- **Function:** Measure alert delivery, latency and noise; protect the ntfy budget.
- **Inputs -> outputs:** alert logs, topic history -> SLO report, budget forecast, alert center
- **Evidence:** receipts. **Metric:** p95 delivery latency; days over budget (0).
- **Guard:** never silences critical kinds. **Touches live:** no.
- **Backlog:** ASC-106 (P2), ASC-107 (P2), ASC-190 (P3)

### HYPNOS: PC schedule (NEW)
- **Today / builds on:** engine/autoupdate.py, PC-off weekends (owner 12-05)
- **Function:** Make updates land when the PC is actually on and flat.
- **Inputs -> outputs:** update gate, flat state, calendar -> after-close update window for eval bots
- **Evidence:** update receipts. **Metric:** landing-to-PC lag.
- **Guard:** update policy is live: owner yes. **Touches live:** yes (owner).
- **Backlog:** ASC-101 (P1)

### HERACLES: Owner time saver (NEW)
- **Today / builds on:** 'Waiting on the owner' list (max 5), Telegram commands, Remote Control
- **Function:** Count the owner's hands steps and automate them away.
- **Inputs -> outputs:** owner steps -> owner-steps ledger, to-do widget, phone actions
- **Evidence:** ledger. **Metric:** owner minutes per week.
- **Guard:** nothing that arms, trades or flattens becomes automatic. **Touches live:** no.
- **Backlog:** ASC-102 (P1), ASC-112 (P1), ASC-113 (P2), ASC-118 (P2)

### ASCLEPIUS: Incident reviews (NEW)
- **Today / builds on:** hang_guard stack dumps, ERROR_SWEEP docs, LEDGER rows
- **Function:** One registry of incidents with root causes, fixes, tests and recurrence; account-death reviews.
- **Inputs -> outputs:** incidents, lifecycle events -> incidents.jsonl, post-mortems
- **Evidence:** fix commits + tests. **Metric:** time to detect / recover.
- **Guard:** blameless facts. **Touches live:** no.
- **Backlog:** ASC-105 (P1), ASC-022 (P2), ASC-109 (P3)

### PLEIADES: Strategy correlation (NEW)
- **Today / builds on:** payodds fleet stagger, allstrats portfolio cards
- **Function:** Show how live and paper strategies move together and fail together.
- **Inputs -> outputs:** daily $ per strategy -> correlation / co-drawdown map, concentration report
- **Evidence:** n per pair. **Metric:** HHI of fleet risk.
- **Guard:** display. **Touches live:** no.
- **Backlog:** ASC-009 (P2), ASC-048 (P2)

### AGON: Helper scorecard (NEW)
- **Today / builds on:** helper branches, red teams
- **Function:** Track which helpers' findings replicate and route research work accordingly.
- **Inputs -> outputs:** AI activity ledger, replication rows -> replication rate per helper type
- **Evidence:** registry. **Metric:** false-pass rate per helper type.
- **Guard:** real activity only. **Touches live:** no.
- **Backlog:** ASC-073 (P1), ASC-199 (P2)

### OLYMPIA: Monthly report (NEW)
- **Today / builds on:** weekly_review, Friday weekly
- **Function:** A monthly honest report: money truth, accounts born and dead, research hit rate, incidents, decisions.
- **Inputs -> outputs:** all ledgers -> research/reports/<yyyy-mm>.md
- **Evidence:** counts from sources. **Metric:** delivered monthly.
- **Guard:** no projections as results. **Touches live:** no.
- **Backlog:** ASC-117 (P2)

### TELOS: Goals (EXPAND)
- **Today / builds on:** business/goals, Hera plan
- **Function:** Owner targets tracked against realized money only.
- **Inputs -> outputs:** truth.json, owner targets -> goals progress
- **Evidence:** realized $. **Metric:** progress %.
- **Guard:** no progress from open sim profit. **Touches live:** no.
- **Backlog:** ASC-195 (P3)

### MEDUSA: Emergency freeze (EXPAND)
- **Today / builds on:** phone_safety pause / flatten / kill
- **Function:** Freeze the whole fleet with verified receipts, drilled monthly in Sim.
- **Inputs -> outputs:** NT positions and working orders -> receipts per account, drill log
- **Evidence:** drills. **Metric:** drill pass rate (100%).
- **Guard:** execution path: owner yes + red-team. **Touches live:** yes (owner).
- **Backlog:** ASC-015 (P1)

### LETHE: Retention (NEW)
- **Today / builds on:** tick_retention, make_room, disk_clean
- **Function:** One retention policy for PC and cloud disk.
- **Inputs -> outputs:** dataset sizes -> data/retention.json, automated pruning
- **Evidence:** dry-run reports. **Metric:** free disk above budget.
- **Guard:** never deletes un-backed-up research data. **Touches live:** no.
- **Backlog:** ASC-095 (P2)

### ZEPHYR: Fast site (EXPAND)
- **Today / builds on:** OlyPerf governor (day-olyperf), OLYMPUS_PERF budgets
- **Function:** Keep every page fast and battery-friendly: budgets, lazy 3D, lite lane, decoration diet.
- **Inputs -> outputs:** perf runs -> perf budget reports, lite lane
- **Evidence:** headless measurements. **Metric:** LCP < 2.5 s, TBT < 600 ms (4x CPU).
- **Guard:** effects never block numbers. **Touches live:** no.
- **Backlog:** ASC-156 (P1), ASC-157 (P1), ASC-174 (P1), ASC-158 (P2), ASC-159 (P2), ASC-160 (P2), ASC-162 (P2), ASC-163 (P2), ASC-197 (P2), ASC-161 (P3), ASC-164 (P3), ASC-183 (P3)

### MOMUS: Design critic (NEW)
- **Today / builds on:** design QA nights, fx shots
- **Function:** Automated screenshot sweeps scored against a rubric; visual regression.
- **Inputs -> outputs:** screenshots + DOM -> weekly scores, diffs
- **Evidence:** images. **Metric:** rubric score trend.
- **Guard:** report only. **Touches live:** no.
- **Backlog:** ASC-141 (P2), ASC-187 (P2), ASC-182 (P3), ASC-196 (P3)

### HORAE: Market calendar (EXPAND)
- **Today / builds on:** engine/cme_calendar.py, news_official, roll_watch, roll_auto
- **Function:** One calendar authority (rolls, holidays, releases) checked against official sources; roll verification.
- **Inputs -> outputs:** official schedules -> calendar checks, roll reports
- **Evidence:** diffs. **Metric:** calendar mismatches (0).
- **Guard:** read-only. **Touches live:** no.
- **Backlog:** ASC-068 (P1), ASC-096 (P1), ASC-094 (P3)

### PROTEUS: Regime view (NEW)
- **Today / builds on:** VIX bands, lit_regime meter, intermarket study (rejected as a predictor)
- **Function:** Describe which world the recent trades look like (2026-like vs 2021-25-like) and each strategy's record per vol band.
- **Inputs -> outputs:** strategy trade outcomes, realized vol -> regime_post.json, vol atlas
- **Evidence:** held-out sequences. **Metric:** detection delay; false flips.
- **Guard:** for spending and display only; regime filters were rejected. **Touches live:** no.
- **Backlog:** ASC-025 (P1), ASC-047 (P2)

### THEMIS: Firm rulebooks (EXPAND)
- **Today / builds on:** rules_watch (46 MFFU rules), firm_rules.json, firms report 12-07
- **Function:** Verified rule profiles for other firms, with change alerts.
- **Inputs -> outputs:** firm help pages -> firm_rules.json with source + date
- **Evidence:** fixtures of pages. **Metric:** unverified fields for the top 3 firms (0).
- **Guard:** research only. **Touches live:** no.
- **Backlog:** ASC-203 (P2)

### CROESUS: Taxes (EXPAND)
- **Today / builds on:** Oikos, business/taxes
- **Function:** Tax set-aside from received payouts only.
- **Inputs -> outputs:** truth.json realized -> set-aside numbers
- **Evidence:** receipts. **Metric:** set-aside = rate x received.
- **Guard:** no tax advice beyond the owner's settings. **Touches live:** no.
- **Backlog:** ASC-004 (P2)

### PENELOPE: Repo tidy (NEW)
- **Today / builds on:** 622 origin branches, ~44 root study scripts
- **Function:** Classify and tidy branches and legacy files without losing anything.
- **Inputs -> outputs:** git metadata -> branch report, research/legacy index
- **Evidence:** reports. **Metric:** branch count < 150; 0 root study files.
- **Guard:** deletions only with the owner's yes. **Touches live:** no.
- **Backlog:** ASC-120 (P2), ASC-146 (P2)

### CHIRON: Runbooks (EXPAND)
- **Today / builds on:** PANIC.md, TROUBLESHOOTING.md, alert_map
- **Function:** Each critical alert links a 3-step card for the owner.
- **Inputs -> outputs:** incident registry, alert kinds -> docs/runbooks/*
- **Evidence:** coverage test. **Metric:** critical kinds with a runbook (100%).
- **Guard:** steps never include arming without the owner's phrase. **Touches live:** no.
- **Backlog:** ASC-194 (P2)

### AMALTHEA: Payout timing (EXPAND)
- **Today / builds on:** payout_ready, payout_engine, funded_life, payoutmax study
- **Function:** Show the binding payout condition and when it clears, per funded account.
- **Inputs -> outputs:** funded state, MC -> pr 'bind', payout date bands
- **Evidence:** calibrated dates. **Metric:** date calibration.
- **Guard:** never requests a payout. **Touches live:** no.
- **Backlog:** ASC-005 (P1)

### TALOS: PC guardian (EXPAND)
- **Today / builds on:** self_heal, hang_guard, pc_identity, poll timing
- **Function:** Watch the PC environment (OS, NinjaTrader version, disk, clock, CPU budget) for silent changes.
- **Inputs -> outputs:** PC fingerprints, poll timing -> status-post id block, alarms
- **Evidence:** daily fingerprints. **Metric:** changes caught the same day.
- **Guard:** observe only. **Touches live:** no.
- **Backlog:** ASC-111 (P2), ASC-207 (P2)

## How this page is kept

Concept names in `BACKLOG.json` must appear in the map above (`python research/backlog/check.py` fails otherwise). A new concept needs a
row with a real function and a metric, and at least one backlog item; a concept whose items are all dropped is removed from the map.
