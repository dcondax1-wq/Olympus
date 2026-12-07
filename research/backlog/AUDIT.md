# Olympus audit (2026-12-07, ascension helper, documents only)

Scope: the whole Olympus system (ZEUS trading bots on the PC, the research stack, the "brain" / learning features, data, money
and accounts, the phone site, ops, security). Method: read STATE.md, docs/CLAUDE_REFERENCE.md, docs/OLYMPUS_MAP.md,
research/findings/LEDGER.md, docs/TESTED_AND_REJECTED.md, research/handoff/2026-12-07/*, the module docstrings of ~40 engine
files, and **sample-checked the live phone site** (`curl https://dcondax1-wq.github.io/<app>/<file>.json`, read-only) and
GitHub (`gh api repos/<owner>/Olympus`, read-only). Nothing was run that touches trading. Commands for every sample check are in
the last section, so anyone can repeat them.

Verdict words used below: **REAL** (real inputs, real output, current), **REAL-STALE** (real pipeline, but the published output
is old), **DISPLAY** (real data, shown only, no decision uses it: fine when labelled), **SAMPLE** (placeholder data, labelled),
**DECORATION** (motion / 3D / particles with no data behind them), **GAP** (missing).

## Headline (10 lines)

1. The live trading core is real, careful and heavily tested: LIT (Zlarior) + ATLAS on 5 MFFU accounts through one NinjaTrader adapter, 14 execution-failure cases covered, an update gate that replays 2,304 polls before the PC takes new code.
2. Money so far is honest but unrealized: ~+$3.9k of account profit across the 5 accounts on Dec 6 (eval profit is not money; only ATLAS funded's +$867 can become a payout), **$0 received**, first ATLAS payout waiting on the owner's $1,350 / $1,600 choice.
3. The biggest strategic risk is market regime, not code: LIT/ATLAS made almost all their money in 2026; in 2021-25-like markets evals pass ~1 in 4 and funded accounts die within 6 months (quant FINAL_REPORT section 3).
4. Research discipline is excellent (pre-registration, Holm, DSR, placebo, both 2026 halves + 2021-25) and has rejected hundreds of ideas; ~0 new edges since ATLAS. The research data itself is partly stale (books cache and payout-odds data end 2026-10-16).
5. **The nightly refresh (CRONOS) is not running**: the live site's `cronos/status.json` says `published: false`; Fates (pass odds), Pantheon, Archive, Colosseum are frozen at Nov 20, Prometheus Nov 17, Daphne Nov 3, the Brain's "what it learned" Nov 24.
6. **The Strategies page has shown SAMPLE placeholder numbers since Dec 1** (labelled, but the real export never landed); Jarvis can answer "what are the agents doing" from a Nov 11 list with no date on it.
7. Purely visual: the 64k-particle 3D brain (a handful of real signals drive it), Data City's daily random city, Olympus World / Hellas / Athens, the Jarvis globe, Tyche's wheel, the new ambient particles / data rain; they cost phone battery and say nothing a number would not.
8. **Security gap, verified today: the home repo dcondax1-wq/Olympus is still PUBLIC** (`visibility: public`) 18 days after the owner asked for private; STATE, research and docs are world-readable.
9. The owner's expense ledger is stale (research/business: 1 purchase row, updated Oct 20) while 5+ evals were bought, so "real profit after eval costs" cannot be computed from the books Claude reads.
10. Biggest gaps: one honest source of truth for $ (realized vs open vs projected vs spent), a Bayesian/forward edge monitor tied to spending decisions, a live-fill slippage model in the backtests, a working nightly refresh with expiry on stale numbers, and a smaller, faster site with fewer duplicate "brain" pages.

## 1. Live trading stack

| Part | What exists (files) | Works? (evidence) | Incomplete / risk |
|---|---|---|---|
| LIT = Zlarior | `engine/lit.py`, `engine/lit_live.py`, `live_model.json` = `live_model_lit.json`, `STRATEGY.md` | REAL. Live loop = backtest test (`tests.test_lit_live`), runs on the 50K eval and the 25K #2 eval. Dec 6: 50K +$1,927 ($1,073 to pass), 25K #2 +$697 ($803 to pass) | Profit concentrated in 2026; 2021-25 LIT ~-$85/mo at live sizing (edge-context study). Oct-Nov drought not in most research data |
| ATLAS (3 members: London EMA pullback, MACD at a sweep, NY level reclaim) | `engine/second.py`, `engine/account_b.py`, `second_model.json` | REAL. Funded Builder 25K, +$867 since funding (room $984, Dec 6). Real fills median ~14 ticks worse than the 1m open (LEDGER 11-20) | Edge chip AMBER at times; MACD VIX>=15 near-miss waits on the owner ("paper MACD VIX") |
| Rapid EOD 25K #1 / #2 | `engine/rapid.py`, `engine/combo25.py`, `data/rapid*.json` | REAL. +$386 / +$19 (Dec 6) | Rapid needs 4+ good days (30% best-day rule); empty Rapid 50K #3 slot still configured (owner to-do) |
| Multi-account router + no-hedge | `engine/multi_account.py`, `engine/hand_hedge.py`, `engine/combo50k.py` | REAL (red-teamed 11-18, 11-20, 12-02) | Copies of the same signal die together: 25-33% chance two accounts die the same week in 2026-like markets, 82% in 2021-25 (payodds B) |
| PC bot + NinjaTrader bridge | `server.py`, `engine/live.py`, `engine/ninjatrader.py` (ATI files), `ninjatrader/*.cs` (LE_BarFeed, LE_TickRec, LE_DepthRec) | REAL. `python -m engine.ninjatrader --selftest`; `tests.test_exec_failures` 49 checks; write-ahead order state | 08:30-08:45 ET FEED STALE flapping today (LE_BarFeed late); LE_DepthRec waits for the owner's setup + F5; one PC, one broker connection = single point of failure |
| Guards | `engine/guards.py` (clock heal), `readiness.py`, `risk_alarm.py`, `circuit_breaker.py` (advice), `msg_throttle.py`, `hang_guard.py`, `phone_safety.py` (pause/flatten via Tailscale), `keepalive.py` (MFFU 7-day), `lifecycle.py`, `holdclose.py` | REAL, mostly read-only advice + a few hard blocks (clock, feed stale, kill) | Circuit breaker / edge health are advice only by design (a drift switch was tested and rejected 0/51) |
| Hand-close truth | `engine/hand_truth.py`, `nt_money.py`, `nt_recon.py` (nightly NT vs bot reconcile) | REAL since 12-01 (fixed $0.21 bookings of +$662 hand closes) | Owner still hand-closes; "never hand-close" is a to-do line, not a control |
| Paper lanes | BLITZ (retired by the owner 12-07, paper log runs), POSEIDON order-flow Sim lane + `engine/of_grad.py` gate, Drive-T paper shadow, TRIDENT (day-ofstrat, pre-registered today), Kalshi K8 paper | REAL paper. K8 paper since Nov 19: 26 bets, +$16.62 | POSEIDON graduation progress not on any one page; K8 live needs the owner's key |

## 2. Research stack

| Part | What exists | Verdict | Notes |
|---|---|---|---|
| Proof protocol | `.claude/skills/strategy-test`, CLAUDE.md "Strategy changes" | REAL | Pre-register, pick Jan-Jun 2026, check Jul-Oct + 2021-25, costs in, Holm / DSR / placebo |
| Strategy factory | `tools/factory/run.py` -> `research/factory/<name>/CARD.md` (PASS/WATCH/NO) | REAL | Books cache ends 2026-10-16 (`tools/factory/books.py` rebuild needs numba) |
| Quant harness | `research/handoff/2026-12-07/quant/harness.py` (bars, day table, simulate with 1-tick slip + $1.90/micro) | REAL, but lives in a handoff folder | Not a library: every round copies it. ES only from 2025-04 |
| Idea mill / learn loop | `tools/ideamill.py` (56,160 ideas, 0 pass), `engine/learn_loop.py` (nightly, hashes live files before/after) | REAL | Throughput without a hit; mostly confirms the null |
| Rejected list | `docs/TESTED_AND_REJECTED.md` (571 lines, hundreds of ideas) | REAL, the best asset in the repo | Free text only: not machine-searchable by family / parameter / period, so duplicates are found by grep |
| Findings ledger | `research/findings/LEDGER.md` + finder loop (every 3 h, now "light") | REAL | Mixed ops and research rows; no status counts |
| Forward paper | `tools/forward_paper.py`, `engine/shadow_eval.py` (free shadow Builder 50K on every LIT signal) | REAL | Not shown as one "forward scoreboard" against the backtest expectation |
| Look-ahead audit | `tools/lookahead_audit.py`, `tests/test_trade_intel` | REAL | Runs on LIT runs only |
| Red team / skeptic | red-team branches (`*-rt`), skeptic agents in night hunts | REAL, process only | Not a recorded score per finding (who replicated, how often it held) |
| Write-ups | `research/writeups/` (312 files), handoff folders (1,820 files), runs (2,346 files) | REAL | 622 branches on origin, ~44 `study_*.py` at the repo root: findability is the problem |

## 3. Brain / learning features (sample-checked)

| Feature | Inputs | Output | Verdict |
|---|---|---|---|
| ZEUS learned (`engine/zeus_learn.py`) | PC day folders after 17:00 ET: today $, live vs twin, last 20/40/60, fills | nightly scorecard per strategy, Board line | REAL (PC side). No cloud copy of its history to check trend |
| Live learning (`engine/live_learning.py`) | real fills vs backtest | ONE automatic effect: sizing can only get more conservative | REAL, safe by design |
| Market Learn (`engine/market_learn.py`) weekly | each pillar's backtest trades | lessons "does better / worse when", Decide card if one passes | REAL; publishes to brain/learn.json, which the live site shows **built 2026-11-24** -> REAL-STALE |
| Learn loop (`engine/learn_loop.py`) | `research/learn_queue.json` | nightly re-tests, rejections | REAL; first run rejected all 8 seeds |
| POSEIDON grad (`engine/of_grad.py`) | Sim lane closes | `ck.og` pass/fail counts (30 trades, PF 1.20, $1,200 + full-year) | REAL, counts only |
| Brain feed (`engine/brain_feed.py`) + Bot Brain (`engine/brain.py`) + thought log | what the bots already computed | "bf" block, stages, last thoughts, levels | REAL: War Room and Brain read it; "nothing is made up" holds in the code (`warcore.js` header) |
| Market Brain / wsbrain (`engine/wsbrain.py`) | bonds, dollar, oil, gold, Russell, Dow, VIX fut, VIX, GEX, COT, news, book | brief + regime label, card on nq/market.html | DISPLAY (bot never reads it; import-graph test). Filters pre-registered, first look ~Jun 2027 |
| Morning brief (`tools/morning_brief.py`, `nq/brief.json`) | PC post + calendar | 07:30 push, brief JSON | REAL; live `nq/brief.json` built today 14:37 UTC |
| Mind (`engine/mind.py`, 2,308 lines) | bots' history | predictions, explanations, proposals | DISPLAY; plain statistics, no external model |
| Jarvis "smart mode" | the owner's own Groq/Gemini/Anthropic/OpenRouter key in phone localStorage | chat answers with tools | REAL when a key is set; otherwise skills over published JSON. Keys in localStorage = a security item |
| 3D brain (`brain/brain-scene.js`) | `hot` (in trade 2 / armed 1 / close 0.5), `pulse` (busy), live yes/no | 64k particles, lightning, bloom | **DECORATION** over ~3 real signals per bot. The "Learned" sheet next to it is real but stale (Nov 24) |
| Jarvis "agents working now" | `ergasterion/builders.json`, else bundled `jarvis/agents-now.json` (**2026-11-11**) and `olympus/people.json` (Nov 20) | "N agents, working now: ..." | **Stale AI activity presented without a date**: conflicts with "never fabricate AI activity" |
| Fates pass odds | `fates.json` from `tools/fates/build.py` | 1,000 futures of today's evals | REAL method, **REAL-STALE output: built 2026-11-20 from Nov 20 balances** |
| Prometheus forge / Daphne tree | LIT evolution / strategy-tree search | forge.json / tree.json | REAL-STALE: Nov 17 / Nov 3 |

## 4. Data sources

| Source | Coverage (as the 12-07 quant kit saw it) | Verdict / gap |
|---|---|---|
| TradingView NQ1! exports (`data/`) | NQ 5m 2021-10-17 .. 2026-12-03; NQ 1m from 2025-12-28 | REAL; 1m history short (LIT is picked on 1m 2026) |
| ES1! | from 2025-04-13 only | GAP for every ES/NQ idea's 2021-25 check |
| NinjaTrader bars (LE_BarFeed) | live, posted by the PC; merged with a roll-aware basis check (`pcbars.merge_basis`) | REAL; flapped 08:30-08:45 today |
| Ticks (LE_TickRec, `engine/tickrec.py`, of-store) | ~313-319 days on the PC; cloud gets pages within the ntfy budget | REAL; the cloud copy lags; 2021-25 tick history does not exist |
| Depth (LE_DepthRec) | not recording yet | waits for the owner's setup line + F5 |
| Daily context | VIX, VXN, GEX, CBOE vol, COT, Treasury, FRED (Pantheon) | REAL; Pantheon's published copy stale since Nov 20 |
| News | `engine/news_official.py` Tier-1 calendar | REAL |
| Kalshi public tape | `tools/kalshi_*`, `engine/kalshi_adapt.py` | REAL; `kalshi/k8.json` on the site through Nov 20 |
| Research caches | factory books, payout-odds data end **2026-10-16** | GAP: the Oct-Nov LIT drought is missing from most money studies |
| MFFU rules | `research/lit/mffu_rules.json`, `tools/rules_watch.py` (46 rules from help pages, weekdays) | REAL |

## 5. Money: accounts, payouts, ledgers (real vs projected)

| Bucket | Where | Today (Dec 6-7) | Verdict |
|---|---|---|---|
| Open profit on accounts (sim money until paid) | PC post -> My MFFU Accounts (`business/mffu.html`), `engine/nt_money.py` | ~+$3,896 across 5 accounts | REAL, anchored to NinjaTrader cash |
| Realized payouts (money in the owner's pocket) | `research/business/payouts.csv`, PC `data/payout_ledger.json` (TRADE_HOME -> P) | **$0** (header only) | REAL and honest: nothing paid yet |
| Eval expenses | `research/business/expenses.csv`, `research/props/business.json` | **1 row ($91.80), updated 2026-10-20**; STATE shows at least 5 purchases (~$370-$410 at the owner's prices, depending on $63 or $43 25K plans) | **GAP**: profit-after-costs is not computable from the books |
| Projections | `business/accounts.json` ("ESTIMATE from Jul-Oct"), payday plan, Hera 12-month plan, fan charts | labelled estimates | DISPLAY; several plans built from data ending Oct 16 |
| Payout lock-in | `engine/payout_ready.py` ("pr"), `payout_autopilot.py`, `payout_engine.py`, `funded_life.py` (never payout #5) | REAL (reporting only) | first-payout target choice pending ($1,350 vs $1,600) |
| Account rules | `docs/ACCOUNT_RULES.md`, `engine/firms.py`, `research/props/firm_rules.json`, `tests/test_account_rules.py` | REAL | MFFU caps the fleet at 5 sim-funded; firm-2 study (FundedNext / Lucid) is research only |
| Pass / payout odds | `engine/eval_mc.py` (2026 sample), Fates, payodds report | REAL method | MC samples backtest days, not the real live fill distribution; Fates output frozen Nov 20 |
| Buy gate | `engine/buy_gate.py`, `tools/money/money_book.py next_buy` | DISPLAY | not linked to an edge-health posterior |

## 6. Phone site (Olympus) by arena

80 registered apps: 52 live in 7 arenas (NQ 19, Jarvis 4, Websites 1, Data City 6, Money 8, Kalshi 3, Everything else 11), 28 retired
(redirect), 11 archived. 171 entries under `tools/web_public/`. OlyPerf governor (day-olyperf) adds full / lite / off tiers today;
day-olyorg regroups Home into 8 plain groups; day-olyfx adds a shared motion kit.

| Arena | REAL (data-backed, current) | REAL-STALE / SAMPLE | DECORATION |
|---|---|---|---|
| NQ Bot | NQ home + cinema (reads `NQ_DECK` + bars), Accounts, Trading, Board, War Room, Aegis, Ready, Draws, Market Brain card, Journal | **Strategies (SAMPLE since 12-01)**, Fates (Nov 20), Odeon reels, Pillars lessons from `research/learn/insights.json` | 3D brain particles/lightning, glass towers' sheen, cinema camera flights (the towers' fill is real) |
| Jarvis | brief, Compass, Helios, ask over published JSON | "agents working now" (Nov 11, undated), people.json (Nov 20) | 3D globe, courtyard, gold-temple icon |
| Data City | Archive, Clio (built Nov 20/Dec 3 copies) | Colosseum (Nov 20), Prometheus (Nov 17), Daphne (Nov 3), Pantheon (Nov 20) | Cities' "new random city every day", Hellas / Athens / Olympus World districts, data-dust / sparks |
| Money | My MFFU Accounts, Ledger (break-even tracker), Hera, Chrysos, Oikos | Ledger costs depend on the stale expense list | moneyfx sheen |
| Kalshi | Kalshi desk (Dionysus) | k8.json through Nov 20 | Tyche 3D wheel (bundled fixture) |

What makes a page honest here is already in the code (SAMPLE banners, "PC X min ago", grey STALE / NO DATA). What is missing is an
**expiry**: a number built 17 days ago is shown as if current unless the page happens to print its build date.

## 7. Ops

| Part | Exists | Verdict | Gap |
|---|---|---|---|
| Auto-update | `engine/autoupdate.py` hourly from `pc`; update gate (replay SAME 2,304 polls); park hand edits | REAL | Eval bots self-update only at the weekend, and the PC is OFF on weekends by the owner's choice (12-05): mid-week fixes wait on UPDATE.bat or Telegram /update |
| Self-heal / hang guard | `engine/self_heal.py` hourly, `engine/hang_guard.py` (restart a hung server when flat) | REAL | |
| Reporting | `tools/pc_report.py` -> ntfy every 15 min + event posts, signed (ECDSA, `pc_key_trust.js`) | REAL | ntfy 250 posts/day/IP budget shapes everything (backfill pages, pulses) |
| Alerts | `engine/alert_bus.py` (Telegram -> Discord -> private ntfy -> Web Push), `alert_map.py`, `tg_simple.py` | REAL | 60+ alert kinds: a "too many alerts" audit exists, a monthly signal-to-noise number does not |
| Telegram control | /status /update /restart /pause /resume, never arm / flatten (unless the owner says so) | REAL | |
| GitHub Actions | 7 workflow files (cronos, datacity, kalshicity, money-engine, pc-watch, cloud-monitor, chatgpt-guard) | **Not running on the home repo** (default branch `main` is README-only; no cronos/datacity data branches on origin) | CRONOS's job is undone; what replaced each workflow (Claude scheduled tasks, the PC's nightly child) is not written down in one place (ASC-122) |
| Remote Control | owner's PC folder listed | `not_available` to cloud sessions (LEDGER 12-03) | every PC-side step is an owner step |
| Backups / recovery | weekly encrypted backup to OneDrive, RESTORE_NEW_PC.bat, docs/DISASTER_RECOVERY.md | REAL | never rehearsed on a second machine |

## 8. Security and privacy

| Item | Finding | Severity |
|---|---|---|
| Home repo visibility | `gh api repos/<owner>/Olympus` -> `"visibility":"public"` today; owner asked for private on 2026-11-19; day-privaterepo-rt waits | **High** (owner step + PC sign-in) |
| Status channel | public ntfy topic, signed posts; balances readable by anyone with the topic (by design: "same numbers the site shows") | Medium: a privacy choice to re-confirm with the owner |
| Phone site | public GitHub Pages; owner pages noindex in places | Medium |
| LLM keys | Jarvis smart mode keeps provider keys in phone localStorage | Medium (XSS on any same-origin page = key theft) |
| Phone safety | pause / flatten only over Tailscale, can never arm | Good |
| Secrets in repo | `tests/test_repo_secrets`, `hermetic_scan.py`, PRIVACY_FINDINGS.md | Good; account ids masked to last 4 in posts |

## 9. Architecture and maintainability debt

- STATE.md is 164 KB / 469 non-empty lines although CLAUDE.md says to keep it short and it is read at the start of every chat (cost on every session); docs/CLAUDE_REFERENCE.md is 300 KB.
- 267 engine modules, 533 tools entries, ~44 `study_*.py` at the repo root, 904 test files, 622 branches on origin (old unlanded ones listed in STATE "NEXT").
- At least six "brain" surfaces (brain/, nq/brain.html, nq/brains.html, cities/brain.html, jarvis brain, mind, olympus/brain3d*) and four city/world surfaces.
- Known reds carried for weeks: Data City 3 red, test_lit_oif 117/120, cities_page 6, test_jarvis_hub 260/262, test_no_blitz_public.
- The quant harness, the factory and the per-study scripts each have their own simulator; the 12-07 kit is the cleanest but sits in a handoff folder.

## 10. What can be expanded (backlog pointers)

| Theme | Why | Backlog ids (research/backlog/BACKLOG.json) |
|---|---|---|
| One money truth: realized vs open vs projected vs spent | owner principle; the expense list is stale | ASC-001, ASC-002, ASC-003, ASC-184, ASC-021, ASC-018, ASC-016, ASC-005, ASC-006 |
| Regime risk as the first-class risk | the 2026 vs 2021-25 gap is the business risk | ASC-024, ASC-025, ASC-026, ASC-039, ASC-010, ASC-012, ASC-031, ASC-036 |
| Freshness and expiry for every published number | CRONOS not running; stale and SAMPLE pages; undated agent list | ASC-097, ASC-088, ASC-098, ASC-099, ASC-077, ASC-072, ASC-110, ASC-136 |
| Research memory as data (registry, replication, holdout) | the 571-line rejected list is text; no global multiple-testing count | ASC-032, ASC-033, ASC-051, ASC-052, ASC-053, ASC-054, ASC-041, ASC-040, ASC-034 |
| Execution truth (fills, slippage, missed trades, feed) | research assumes 1 tick; real ATLAS entries ~14 ticks worse | ASC-092, ASC-029, ASC-064, ASC-063, ASC-205, ASC-100 |
| Data-bound world, decoration diet, performance | battery + honesty; OlyPerf tiers (day-olyperf) | ASC-165, ASC-174, ASC-166, ASC-167, ASC-153, ASC-157, ASC-156 |
| Security basics | public repo, keys in localStorage, control paths | ASC-124, ASC-123, ASC-075, ASC-125, ASC-130, ASC-126 |
| Ops and owner time | STATE bloat, hands steps, weekend-off update gap, dead workflows | ASC-115, ASC-112, ASC-102, ASC-101, ASC-105, ASC-148 |

## Sample checks run (repeat them)

```
# live site freshness (read-only)
curl -s https://dcondax1-wq.github.io/cronos/status.json        # {"published":false,...}
curl -s https://dcondax1-wq.github.io/fates/fates.json | head -c 200   # "built":"2026-11-20T19:43:31"
curl -s https://dcondax1-wq.github.io/nq/strategies.json | head -c 300 # "sample": true, asof 2026-12-01
curl -s https://dcondax1-wq.github.io/brain/learn.json | head -c 200   # built_from 2026-11-24
curl -s https://dcondax1-wq.github.io/nq/brief.json | head -c 120      # built_at today (fresh)
# repo visibility
gh api repos/dcondax1-wq/Olympus --jq .visibility                      # public
# money books
git show HEAD:research/business/expenses.csv; git show HEAD:research/business/payouts.csv
# brain scene inputs
sed -n 1,20p tools/web_public/brain/brain-scene.js; grep -n "hot\|setLive" tools/web_public/brain/brain.js | head
# agents list date
git log -1 --format=%cs -- tools/web_public/jarvis/agents-now.json   # 2026-11-11
```
