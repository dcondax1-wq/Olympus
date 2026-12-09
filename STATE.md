# STATE (read first in every chat, update at the end; owner's words in quotes)

Updated 2026-11-23 ~04:00 ET (night 2026-11-22/23: alerts, payouts, Rapid 50K, rule watch, fleet manager, brief, Decide triage; see Recent findings). Older detail and superseded lines: docs/STATE_HISTORY.md (full previous STATE.md verbatim, 2026-11-16 snapshot).
Owner wants SHORT replies ("be simple and to the point. You send too much info."): a few lines, one small table max.
**Start every chat:** 1. `python tools/board.py read` (accounts, newest events, owner notes not answered, PC last report / STALE;
docs/BOARD.md). 2. Read this file. 3. Answer owner notes with `python tools/board.py note "..." --answers all`.
Updated 2026-11-16 ~04:00 ET (night teams A-E + W1 + W2 merged, shipped beaafb7; bot checks green: lit_live --quick OK, NT selftest OK, ATLAS 47/47).

- Error sweep (big-zeroerr2 2026-11-26, docs/ERROR_SWEEP_2026-11-26.md): the 11-25 server hang (17:22-00:36 ET, nobody told)
  can no longer last > 5 min silently: engine/hang_guard.py (separate process) restarts a hung server when flat + one Telegram
  line; a frozen loop dumps its stacks to logs/hang_stacks.txt so the next hang names its cause. Other clusters were already
  fixed in pc and wait for the PC's held-back update (owner's one line). tests.test_zeroerr2 20/20. Branch big-zeroerr2.
- Ops 2 (day-ops2 2026-11-26): the Dec 10 roll hands-free once LE_Feed verifies (shadow from Nov 26, 2 equal days -> live, one
  'Roll done' line; tick recorder now rolls Dec 10 like the orders, was Dec 11); START names the OneDrive folder (tools/bat/
  tools/bat/NT_OFF_ONEDRIVE.bat) and syncs / fixes the clock (8.4 s behind: FIX_CLOCK with one Windows Yes); weekly encrypted backup of
  the PC's private state to OneDrive\Olympus Backup + tools/bat/RESTORE_NEW_PC.bat (recovery code shown once by START).
  tests.test_ops2 43/43. Branch day-ops2.
- Hands-free (day-handsfree 2026-11-25, docs/HANDS_FREE.md; owner: "I don't want to go on my PC and restart it every single time"):
  Telegram replies to the alert bot = /status /update /update force /restart /pause /resume (owner's private chat only, same gates
  as the phone, receipts as replies, "PC is back up" after a restart; never kill/stop/flatten/start/arm). Writers sandbox test: the
  PC's own writers leave git status clean. Tracked market data in data/ parkable; '/update force' parks strategy/account files
  (git stash). Stuck-update push after 1 h with the Telegram fix. LE_TickRec.cs copied by self-heal + build id proves the
  compile (one F5 line per build only if NinjaTrader did not compile it). tests.test_handsfree 44/44. Branch day-handsfree (+ zerotouch2 round 2).
- Zero-touch 2 (day-zerotouch2 2026-11-24, research/handoff/2026-11-24/zerotouch2/): a hand edit that blocks the update is now PARKED
  (git stash of only those files, one phone line, the update installs); strategy/account files + data/ never parked (alert). START
  prints "Auto-resume ON for ...". MONDAY_SETUP prints NinjaTrader start/connect + auto-sign-in (owner's choice). New phone page
  pc/control.html: checklist + Status / Update now / Restart / Pause today / Resume (one Commit tap via control/inbox/). PC post
  carries ck (checklist) + p4 (LIT/ATLAS/BLITZ/Order Flow states). Lead wires: LEAD_WIRES.md there.

## 2026-12-09 ~02:00 ET PROJECT ASCEND wave 1 + order-flow results (site + paper research; bot-side only read-only additions, apply Wed 16:00-17:30 ET)
- Recovery tag `ascend-recovery-2026-12-09` (= pc 9a7a3a06a). Audit: docs/ASCEND_AUDIT.md (stale files, 404s, 2 planners, ~70 hidden apps, agency page = samples, Structural Alpha + Project Mercury reports NOT in the repo).
- LIVE on the site: new Home (renaissance/home.html: no red number, costs vs trading losses split, 6 questions), Money center + Project Freedom (renaissance/money.html, real money only, owner entries saved on his phone), Activity Center (renaissance/activity.html), Planner Project Momentum (renaissance/planner.html; one store ren.planner.tasks), NQ price truth (contract + time on every price). le-public-v277.
- NQ 26,431 vs 26,734 = same contract, different times (chart post stops 15:45, PC price every 15 min); not the roll (roll Thu Dec 10). docs/NQ_PRICE_TRUTH.md.
- PC applies Wed 16:00: engine/tickstream.py (private tick chart nq/rtchart.html, lazy, LE_TICKSTREAM=0 off), psym in status core, of_cont nightly (6 continuation rules, ods.k), deadman.
- Order flow: HC first-hour CVD master study = nothing beats base out of sample (research/hcmaster-2026-12-09; 4 rejected lines). PF ~1.2 is the rule's real level.
- ship.py loops on BLITZ (46 public files fail hide_public --check on base; builders keep BLITZ, scrubbed at publish). Landings pushed with plain git push (owner OK 12-09). Fix needed: hide_public should skip the builder-owned PUBLISH_SCRUBBED set (privacy guard: needs owner OK to change).
- 02:30-03:00 ET also LIVE: Markets (nq/markets.html; public = finished daily closes only), POSEIDON lab (nq/poseidon-lab.html, private link only), Bots HQ (renaissance/bots.html?b=lit|atlas|rapid, 'why now' from PC state only), MFFU center (renaissance/mffu.html?a=...; ESTIMATE MC on the phone). Public trades.json no longer carries PC slot ids. le-public-v279. PC applies Wed 16:00: engine/depthstream.py + engine/marketsnap.py (LE_DEPTHSTREAM=0 / LE_MARKETSNAP=0 off) + live_trades opaque ids.
- Not built yet (waiting on the owner): Mercury (his report), Structural Alpha (his report), JARVIS section (message cut off). Planner left: 4.5 wealth, 4.10 notes, 4.11 decisions, 4.13 opportunities, 4.14 analytics, cross-device sync. Chart left: drawing tools, replay, layouts, depth on rtchart.
- Other instruments (CL GC ZN RTY YM 6E) + NQ book need the owner's `python -X utf8 -m engine.wsbrain setup` + NinjaScript F5.

## 2026-12-08 ~00:30 ET Project Omega landing (site + research only; no bot, live config or sizing change)
- Owner 12-07 21:50: front door REPLACED (Immersive Home default, old home = Terminal), blue art kept, Rapid 50K #3 NOT bought,
  screens first. omega branch -> pc; publish le-public-v270 (sw: omega/ + research/ own folders; build publishes both; research/hub.json was 404).
- 17 Immersive screens on the omega kit (tools/web_public/omega/: kit.css/kit.js, art/, data/): Home (gate/omega-home.*), Gateway,
  Development Center (omega.html: 512-item plan, 6,025 h ESTIMATE, 19 done), Titan (+3D ribbon), Capital, Wall, Hades (stress lab),
  Midas, Briefing, Equinox, Athena, Aegis, Autopsy, Mirror, Prometheus (3D brain), Poseidon, Genesis, Reactor. Every number from a
  published file with its age; no file = "waiting for data". Tests: test_omega_{home,trade,trade2,vault,vault2,brain} (run_area olympus).
- Research (research/atomic/, ROUND2.md): 0 validated, 2 rejected, 16 inconclusive; NEMESIS: LIT 2 bars late = Jul-Dec $8,454 -> $2,443,
  plan on ~half the backtest live; ATLAS robust (200/200 exit tweaks profitable both halves). No live change recommended.
- Rapid 50K #3 hidden everywhere (truth_check NOT_BOUGHT, claude_watch slot:notbought, money truth_build skip). Its PC slot still exists.
- Known source gaps (pages guard): week_review.json 5 d old, Zlarior ledger ~+$1,937 above listed trades, no ES price published,
  hub.biz.payouts 25K row "planned/not_funded", PC lite post lists 2 of 5 accounts, of_strip newest day Nov 26.
- 02:30 QA (full olympus area vs a base checkout 51fb1f9f4): every failure left also fails on the base (pre-existing / headless GPU /
  data), except fixed tonight: Hephaestus title + Go to pushed off-screen at 390 (row now wraps), Fates Spin again / Next 10 / Lab
  below the screen (overlay scrolls), hub 404s for pillars/brain/warroom/kalshi jarvis.json, Atlas nav gutter, Board 2 px sideways,
  module_map 3 untagged of_* modules, truth_check Rapid #3 "not in report" now info. Still pre-existing (not touched): app_intro film
  timeouts, olympus_render quality low (no GPU here), tyche focus ring, mind skin accent, brain3d/vault_never_blank/nqfx dispose checks.
- LIVE 02:58 ET: pc 17338d4e2 published (Pages 0251962a, 3rd publish of Dec 8 UTC): le-public-v270 / jarvis-v122 / kalshi-k75; 27 omega +
  fix URLs 200; cronos/status.json published (fates/odeon/pantheon from the 23:52 ET run); Immersive gate/ renders at 390 with no
  sideways scroll. Old-home 404s kalshi.json + money/scoreboard.json still fire on gate/ (pre-existing, harmless, next landing).

## 2026-12-07 21:30 health watch: all fine (owner: "all of the health check shit, figure out and fix without me")
- pc 0c5c4d35f + 9076b3751 (+ the data_pull retry): watch went from 4 warns to 0. Real causes: truth_check read only 2 of 6 accounts
  from the lite PC post (now NinjaTrader nt rows / life), Rapid #3 is the 50K; the home.json live.eval paper twin is by design
  (info); trades.json judged by "every PC fill day is in it"; fleet plan monthly (freshness.SLA); a keep-alive-covered 7-day
  clock is info (red if keep-alive off at <= 1 day, missed its day, or MFFU's last day); the Rapid 50K #3 slot has NO NinjaTrader
  account (6017 is an old October account, no cash row): one honest info line (owner asked 21:35 ET whether he bought it: if yes, NinjaTrader can't see it, last day Dec 10; keep-alive
  ON for it will fail and push "place 1 MNQ by hand" on Dec 9).
- Nightly learning (20:47 ET) never shipped since 11-28: build_research_hub KeyError usd_month (fixed) + one ntfy 429 on the ask
  (data_pull now retries 30/90/240 s). PC data pulled 21:20 ET: bars to 12-08, edge.json live (LIT AMBER, ATLAS GREEN); trades
  complete (no fill since Dec 4). Keep-alive trades 1 micro Dec 10 15:30-16:00 ET on all 5 real accounts unless a bot trades first.

## 2026-12-07 17:05 ASCENSION landing (site + research + order-flow paper; bot code only day-ofstrat, landed flat after 16:10)
- 16:00 lag hotfix live (pc 8058fb00a, v266): Market Brain scroll 47 -> 63 fps, map scroll work -38%, NQ brain 50 -> 55. 17:05: perf.js p3
  (lite rests btn3d's coin) + the gate-nav coin turns once then rests (was ~300 ms/s GPU on nq/live).
- Home = the owner's ChatGPT mockup look (day-art phase 1, `olympus/art/*.webp`, light theme keeps the old look) + real-money line
  (`money/truth.json`, built each publish: Paid / Spent / Net / Open sim, never mixed) + as-of stamps (`olympus/asof.js`, `olympus/sla.json`
  built each publish) + the painted hero opens Olympus HQ (`world/`, 3D city, 6 landmarks with real numbers).
- A: freshness SLA, module map, data catalog, risk register, missed-trade ledger (empty until day bundles carry thoughts.jsonl.gz),
  compliance ledger (0 violations, ATLAS 3 payout-hold days), perf budget (5 of 10 pages baselined).
- B: Money Truth page `business/truth.html`; Decide cards `confirm-purchases` ($300.40 draft) and `atlas-first-payout` ($1,350 vs $1,600).
- C: `research/kit` + registry + decay (`research/handoff/2026-12-07/fresh/DECAY.md`): LIT's slump is unusual per trade (worst 4-7%) and
  thin (10 trades in 37 sessions) but no SPRT/CUSUM alarm yet (~14-20 more such trades to call it). ATLAS +$10,133 in the same weeks.
- D: history scan (report stays OUT of git, .gitignore; 0 live credentials), CRONOS revive (nightly task), STATE compaction
  (this file; old text in docs/STATE_HISTORY.md), roll report (run Fri Dec 11 evening).
- day-ofstrat: order-flow candidates scored nightly in the tick autopilot (paper only, quiet 9:25-16:10 ET, `LE_OFCANDS=0` = off) + PC post refill.
- LIVE 17:17 ET (pc 794628efa, le-public-v268 / jarvis-v120 / kalshi-k73). Fixes at landing: Olympus HQ in gate-catalog (nv19), world/ pages
  data-ag-nonav (own Home button), history_scan imports engine (no console flash), zenith/render tests know world/ + p3.
- ART phase 2 landed ~17:45 ET (v269): `world/hq.html` = the owner's painted HQ City, 6 live labels (Vault room left, Brain, Reactor, Archive,
  Portal, Wall $ today), 6 interiors (#screens #brain #vault #archive #reactor #portal), Home hero -> world/hq.html, Money Truth wears the
  money hall (`business/truth-art.css`). 3D city stays at world/index.html ("3D" button).
- Known test notes: olympus_render i. (Jarvis backdrop "high" comes up low on the 4-core test box even forced full; phone unaffected);
  gate_page c. nq crumb, hubs 92/100, site_sweep gate dir links, olympus_sfx pillars bed, alert_audit LEAD_WIRES patches: all as on base.
- CRONOS nightly scheduled task trig_018DVXwS4aPcvbEZxRgChFzY (weeknights 23:30 ET, site data only). Next: Dec 11 roll report.

## 2026-12-07 14:00 landing (Olympus organize + no-lag + 3D motion + ASCENSION audit; site only, no bot code)
- ORGANIZE: Home = 8 groups (Trading, Money, Markets & Brain, Cities & Research, ...), new map `hub/map.html` (old `atlas` opens it), Go to /
  breadcrumbs on every page (gate-nav g17), search finds pages inside apps, OLYMPUS OS boot film once a day (skip on tap, off on lite).
- PERF: `olympus/perf.js` (OlyPerf) = one shared animation loop, tier full / lite / off by device + frame rate, max 2 live 3D canvases,
  no blur on lite. Force with `?oly-tier=lite`.
- FX: `olympus/motion3d.js` kit = 3D count-up numbers, tilting cards, live bars on gate, hub, NQ, Money, Planner, Trading, Kalshi, Jarvis.
- ASCENSION: docs/ASCENSION.md (61 concepts merged), research/backlog/ (AUDIT.md, BACKLOG.json 213 items, QUEUE.md top 20 waits on owner "approve").
- Next tonight: day-olyworld (HQ city), day-ofstrat (order-flow paper strategy; bot code = red team + after-hours).

## Owner rule (2026-11-26)
- Everything must reach the dashboard automatically: every landing ends with ship + publish; the owner never touches code or CMD (except the one-time unblock line on old PC code).

## Focus rule (2026-11-24, from the brutal review; owner: "figure out a solution to all of these problems")
- Reliability before looks: no NEW Olympus apps until 0 missed trades for 2 weeks (fixes / data on existing pages only).
- Plan money for the bad case (2025-like: 50K pass ~32% / fail ~60%): day-badcase study. Edge proof stays strict (60+ ideas rejected 2026-11-24).
- Zero-touch first: day-unstick (remote update without the owner), day-zeroerr (failure map + FAILOVER.md), zerotouch2 auto-park.

## Live now
| What (checked 2026-11-19 18:37 ET, board.py read) | State |
|---|---|
| ZEUS = the PC bot (server.py -> NinjaTrader) | Reporting every 15 min (fresh). 2 strategies live: Zlarior and ATLAS |
| Zlarior = strategy LIT (sweep + shift, STRATEGY.md) on MFFU Builder 50K EVAL | $49,193 (-$807 from start), $3,807 to pass, $1,025 room. Cold run: last 7 twin trades -$858 (1 winner), edge check still GREEN |
| ATLAS = 3 small strategies (London EMA pullback, MACD at a sweep, NY level reclaim) on MFFU Builder 25K FUNDED | $24,887 (-$113 since funded), $887 room; first $1,000 payout at about $27,100 |
| Zlarior = LIT on MFFU Builder 25K #2 EVAL | $25,000, $1,500 to pass, $1,000 room, no trade yet |
| Rapid EOD 25K | Buying 2026-11-19/20 night ($97.20). Owner's path checked end to end on a test PC (night-rapidready): ADD_ACCOUNT 5 -> [OK] + every MFFU rule -> START BOT lists it at 3/4 -> checklist line. Ready |
| One-account combo (ATLAS on Zlarior's 50K) | Research final (a50_eval). Live lock being built OFF (night-combolive). Advice: add only after the 50K passes |
| BLITZ | Paper, hidden (burns room) |
| Kalshi K8 (gold/silver clock bets) | Paper, never live (no key on the PC). PC paper since Nov 19: 26 bets $2.50, 65% won, +$16.62 (Dec 6 card); public tape Nov 19-Dec 4: 32 bets 66% +$18.93. night-kalshi9 2026-12-07 (kalshi-k8-conditions-2026-12-07.md): 66 condition variants (legs, weekday, price band, vol, trend, holidays) chosen Aug 3-Oct 2 / checked Oct 5-Dec 4: 0 win, the 3 live legs stay (+$55/mo at $2.50 Aug-Dec). Live = owner: key on :8444/kalshi-live/, $2.50, phrase. Re-check 'drop gold 05:15 Fridays' in Jan. Older: READY for Monday (day-kalshi 2026-11-20: rehearsal through the real bot, 40/40 stop/restart/no-order tests, dashboard, docs/KALSHI.md). Public record Aug 3-Nov 20 +$205.79 at $2.50 (73%); Nov 16-20 bad streak = WARNING not dying (1-in-99 streak, no trend, no creep): go live at $2.50, recheck after 20 live bets. Round 2: per-leg last-20 pause rule never fired Aug-Nov -> display only (lead patch LEAD_WIRES); second-edge scan of 12 other Kalshi 15-min series = none. Live needs the owner's key on :8444/kalshi-live/ + phrase | |
| MFFU limits | Max 2 funded Builder 25K at once (help center) -> a 3rd 25K cannot be funded now; 10 evals |

Rules: MFFU ONLY ("We stick with MFFU"). Limits: max 5 sim-funded, Builder 1x50K + 2x25K, Rapid EOD 3x50K, 10 evals; Zlarior 50K + ATLAS 25K funded together ALLOWED. Funded news ban (-2/+2 min Tier-1) on Rapid.
- Rapid EOD 50K READY, OFF (night-rapid): LIT + ATLAS on one account; owner pastes ONE line (docs/RAPID_EOD_SETUP.md) then START BOT + phrase. Jul-Oct live-code replay: pass median 20 sessions, 0 fails.
- Obsidian (optional, 1 min on the PC): python tools/obsidian_sync.py --setup "C:\path\to\your\vault" (docs/OBSIDIAN_SYNC.md).
- To load tonight's fixes before Friday: when both bots are flat, STOP BOT then START BOT.
- Kalshi pause sentence in the kalshi-server chat (if not done).
- Yes/no: lock the PC bot page to his own devices (Tailscale only; anyone on home WiFi can reach Stop today).
- Yes/no: delete ~7 GB of old test leftovers in the container (python tools/disk_clean.py --apply; blocked for Claude by the safety check).
- Business: fill agency/config.json (name, city, phone, address), then tools/bat/AGENCY_DAY.bat; list the 8 products, the 4 trading ones first (docs/BUSINESS_LISTING_KIT.md). $0 earned so far.

## Waiting on the owner (newest first)
- 2026-12-09 02:00 ET: (1) A or B: public site NQ prices delayed >=10 min (A, recommended) or private link only (B) - CME licensing (2) send the rest of the Ascend message after 'New sales scripts' + the 5 screenshots (3) paste the Project Mercury + Structural Alpha reports (4) $300.40 expenses yes/no (5) ATLAS first payout $1,350 vs $1,600.
- 2026-12-08 16:40 ET BOT BACK, all 5 accounts armed (Zlarior 50K, ATLAS, 25K #2, Rapid #1, Rapid #2; status TRADING YOUR EVAL). Cause of the long outage: the server froze at ~07:36 ET but kept port 8766 / the supervisor mutex, so BOTS_BACK + GO_LIVE_EVAL started nothing (run_bot.ps1 exits silently) and the hang guard did not act; STOP_BOT (force kill) + GO_LIVE_EVAL fixed it. Freeze cause still unknown (no PC logs). Branch day-deadman (helper): report task restarts a dead/frozen server when flat, BOTS_BACK clears a frozen listener, crash line in the status post. LANDED 17:31 ET (red-team: LAND, 2 fixes; test_deadman 92/92, smoke 11/11, go/bots_back/faststart/selfheal/zeroerr2 green); PC applies Wed 16:00-17:30 ET. Next freeze: reporter.why names the cause.
- 2026-12-08 ~10:30 ET RENAISSANCE LIVE (owner: 'go'): https://dcondax1-wq.github.io/renaissance/ (HQ, Trading, Planner, Agency 'Mercury', JARVIS) on live PC data (renaissance/ren-live.js: home.json, PC feed, money truth, decisions, news week, live NQ bars; no sample numbers). Classic Home kept, with a 'The new Olympus' card (Immersive + Terminal). pc 7c3edc6e6 + build fix (renaissance/ added to build_web_dashboard.py app list) + price fix, sw le-public-v272. Owner name only on the phone (More > Your name). Old failures seen on base, not from this: site_sweep ../warroom/ ../brain/ ../pillars/ links on gate, settings shell.css order, home_fx Gate hero 'oly-lite'. Still open for the owner: $300.40 expenses yes/no; ATLAS first payout $1,350 vs $1,600.
- 2026-12-08 ~11:00 ET NEW OLYMPUS = EVERYTHING (owner: "all of the old shit gone, just the new Olympus as everything"): root, gate/, Omega worlds, HQ City and every old app open /renaissance/ (gate-nav KEEP list = the tool pages it links into: nq, journal, ledger, business, agency, oracle, planner, jarvis, kalshi, settings, alerts, widget, pc); installed app launch -> renaissance/index.html; Home crumb -> renaissance/home.html. Nothing deleted: ?stay=1 opens any old page. pc ed02047c0, le-public-v273. Next: restyle the kept tool pages (NQ, journal, payouts, ledger) in the Renaissance look.
- 2026-12-08 00:30 ET: (1) Rapid 50K #3 not bought: untick its slot on the PC (Remove on /add-account/) or ignore its Dec 9 keep-alive push (2) yes/no: confirm the 4 draft expenses ($300.40) (3) yes/no: ATLAS first payout at $1,600 instead of $1,350
- 2026-12-07 17:30 ET: (1) yes/no: confirm the 4 draft expenses ($300.40, Decide `confirm-purchases`) (2) yes/no: ATLAS first payout at $1,600 instead of $1,350 (3) yes/no: paper-run ATLAS on the 50K settings next to LIT (no live change) (4) repo private steps (ASC-123) when ready; re-run history_scan first.
- 2026-12-07 15:00 ET: (1) after 16:00 ET, flat: `python -X utf8 -m engine.wsbrain setup`, then NinjaScript Editor > F5 (order book + Wall Street pack; data only) (2) if FEED STALE again: re-add LE_BarFeed on the MNQ 5m chart (3) yes/no: "paper MACD VIX" (4) switch off empty Rapid 50K #3 slot (5) ATLAS first payout $1,600 or $1,350.
- 2026-12-07 06:00 ET: (BLITZ retired by the owner 01:00 ET: off the pillars, paper log keeps running) (2) switch off the empty Rapid 50K #3 slot (6017) (3) ATLAS first payout at $1,600 instead of $1,350? (+$87-147 per 6 mo, owner's call) (4) optional OF sign-in: `python -X utf8 -m engine.ofgitpush --signin` (5) never hand-close: check the Hold or close? card.
- 2026-12-04 04:30 ET: landed pc ab577c6f7 (night-nocmd: phone/Telegram /accounts, /remove, /keepalive, /alerts, /clock + Remove/Control list on /add-account/; no-window fix 5917fbc9b) + site dash8 fixes. (1) ONE last UPDATE.bat at the PC (eval bots only self-update at the weekend); after that /update on Telegram does it. (2) NinjaTrader > Connect on startup. (3) Remove the leftover "Rapid EOD 50K" slot with the new Remove button. Only PC things left: docs/NO_CMD_MAP.md top list (FIX_CLOCK.bat admin, ROLL.bat before Dec 9).

## Built, waiting for the PC
- Obsidian living sync (tools/obsidian_sync.py, docs/OBSIDIAN_SYNC.md): the PC report writes <vault>/OLYMPUS/Sync every 15 min (bots' day, trades + pictures,
  nightly learning, business checklist, STATE). Needs ONE line on the PC: python tools/obsidian_sync.py --setup "<vault folder>".
- Jarvis: Classic Jarvis look back (violet HUD, opt-in: ⋯ → Look → Jarvis look, or say "classic Jarvis"); AGORA stays default. Jarvis, the Gate
  and the hubs now all take the PC's ntfy report when newer (same drawdown / today's $ / age as NQ, Aegis, Zenith). Gate leads with Bots + Money.
- Nightly self-learning loop is built (engine/learn_loop.py, research/learn_queue.json, docs/LEARN_LOOP.md): starts on the PC by itself after tonight; first cloud run rejected all 8 seed ideas.

## Next for Claude
- BEFORE the Rapid EOD 50K buy (~Jan 5, fleet plan): the bot runs ONE Rapid only (account_cli._add_rapid refuses a 2nd, one data/rapid.json, one acct_r in engine/live.py, tools/live_trades maps every "rapid*" id to "Rapid 25K"). Multi-Rapid support = bot change: spec + tests in research/handoff/2026-11-20/rapid/LEAD_WIRES.md R2-1..R2-5 (day-rapid round 2). Build on a weekend, OFF by default, red-team it, Sim first. 50K beats a 2nd Rapid 25K by ~$1,495/mo at real fills ($2,295 vs $800 Jul-Oct-like). BUILT 2026-11-20 on branch olympus/day-multirapid (ef42fa45, day-rapid round 3): slot 2 = data/rapid2.json, lane rapid2, OFF until added + typed phrase; tests.test_multi_rapid 41/41, rehearse_day --rapid2 187/187; touches 10 engine files -> NOT merged: red-team it the week of Nov 23-27 (research/handoff/2026-11-20/multirapid/REPORT.md lists the focus), land early Dec. Needs then: run_area fleet += multi_rapid; tradingcore.js rapid2 key; Board row pc id rapid2.
- NEXT CHAT WAVE (owner 2026-11-19: "reset tonight, then send a lot of help"): FIRST land night-comboplus + night-combolive if not landed (git branch --list 'night-combo*'). Then max 4 helpers at once (this machine crashed at 5+), money order: 1) independent red team of the combo live lock (live trading code: one-position lock, no-hedge direction lock, sizing, OFF = identical) + the owner's Sim101 steps; 2) Kalshi K8 paper dry run on the last real windows (would the executor have bet the right side, size, price?) + the phone setup page check; 3) Rapid EOD 25K lane ready-to-arm check (owner buys it this week: setup line, sizing, 30% best-day guard, 16:10 flat) with a replay; 4) live vs backtest: this month's real Zlarior + ATLAS trades vs the twin, where $ is lost. data_pull 2026-11-19 says the backtest traded Oct 26 / 27 / 28 + Nov 3 and the bot did NOT (PC silent Nov 7-17 may explain part; find out). 5) (owner 2026-11-20) ICT ATM method (innercircletrader.net tutorial: 60-min stop run of a key high/low -> lower-TF entry -> next liquidity) coded mechanically, <=8 pre-registered variants, as a standalone / ATLAS member / 50K companion. Running 2026-11-20 night: night-litmore (also fills, bias, news, in-trade, ES-NQ SMT), night-atlasmore, night-rapidready, night-combolive. Don't redo 'Recent findings'.
- Update this file and keep "My Accounts" (business/accounts.html, plan in business/accounts.json) current on every account / plan change.
- Wire card links for new Business pages (taxes, security, schedule, work) in business/index.html; sw.js CACHE bump (lead); Data City still 3 red.
- Build the 25K LIT lane OFF (+LIT at $250) once today's balance is used; PC doctor. Judge Kalshi rewards paper after a few days (reward minus fill losses).
- Paper only for Claude: never arm live. After adding research/write-ups run `python tools/refresh_indexes.py`.

## Recent findings (don't redo)
(All in research/writeups/. Older findings in docs/STATE_HISTORY.md: LIT no new edge, ATLAS only zombie rule, Safety S1 merged.)
- LIT: no new edge (S2 sizing tilts, E-LIT 16 skip rules + missed setups). H2 weaker = lower VIX + wider stops, not a broken edge.
- ATLAS: only the zombie-eval rule helped (+$60/month); filters/trend/overlap rejected.
- Safety S1: missing-stop close, save-before-send, no duplicate bracket after crash, 8 entries/day cap (all merged).

## Known reds / environment notes
- Data City 3 red (706k tris > 700k, phone far view 68 calls vs < 60, LITE towers order-dependent); Daphne verdict hides hold-rate line (design call); Prometheus money banner covers live flame.
- test_lit_oif 117/120: research 1m cleaner drops real windows on 2026-03-23 / 05-05 (needs a strategy check). Old reds: cities_page 6, oracle_page dead-export, planner .oly-home 36 px, test_jarvis_hub 260/262.
- Netlify phone site ships AGORA Planner without a worker (blank offline inside Jarvis); GitHub Pages fine.
- Last bot checks green (2026-11-16): lit_live --quick OK, NT selftest OK, ATLAS 47/47.
- Work cheaply: python tests/smoke.py -> touched area -> python tools/ship.py; at most 2-3 helpers.

- Test sweep 2026-11-17 (night-sweep): fixed update_from_zip not taking tracked data/board/shared.jsonl (exact !un-ignore now honoured), added the live-switch row rf40_nowk_tw80 to research/lit/uprisk_eval.json (board odds were empty), and 5 stale test pins (cold_calls kit versions, fresh_start sw, pc_guard BLITZ hidden, pc_health clock).
- Bug sweep 2026-11-19 (night-bugsweep): reds fixed at the root: numbers_audit 36/36 + money_scoreboard 35/35 read the owner's prices from the one-page CLAUDE.md ('25K $63 / $43') and the headline from CLAUDE_REFERENCE's full brief; copilot 27/27; phone_budget kalshi 107 kB (scripts deferred) + ctx crash (NQ canvas below the fold); zeus_lab.register replace keeps one line per entry; Jarvis never asks the suspended kalshi-feed (PC feed = Kalshi, K8 card on the System row) and remembers absent folders (mind/) a day, quiet-net remembers 404 app cards per session, launcher dots load on first open; Business page: DEMO says so and hides the example's to-dos / buy advice, SNAPSHOT tag when old; Fates reads the PC feed. Left: Kalshi-family pages still ask kalshi-feed once a session, Oracle polls dcondax1-wq/nq-dashboard live.json (404).
- 2026-11-23 day-pop-classic: 16 popular classic strategies as textbook-stated (ORB, VWAP, RSI(2), Donchian, NR7, BB squeeze, gap fill, IB, 9/21 EMA, Keltner, Crabel, EOD momentum, Turnaround Tuesday; tools/popular_classic.py, research/writeups/popular-classic-2026-11-23.md): 0 pass after Holm; nearest miss Crabel stretch (+ all 3 spans, H2 PF 1.07). No Rapid add-on helps. Branch day-pop-classic only.
- 2026-11-19 night-newstrat: third strategy hunt (post-close move at the 18:00 reopen, Camarilla / floor pivots, TD Sequential 9-count; 172 cells, tools/third_strategy.py, research/writeups/third-strategy-2026-11-18.md): 0 hold all 4 spans (chance 0.4), H1 picks lose Jul-Oct; paper lead only (follow the post-close move, loses 2025, ~1/wk); Lab kind new_strategy (bot third), 3 rows Rejected; no Decide proposal.

## Pointers
- Money: Business page (docs/BUSINESS.md), payout plan research/lab/payout_plan.json; fleet `--plan mffu_builder_50k` (engine/multi_account).
- Accounts: tools/web_public/business/accounts.html; new pages taxes/security/schedule/work in tools/web_public/business/.
- Learn loop: engine/learn_loop.py, docs/LEARN_LOOP.md. Obsidian: tools/obsidian_sync.py. Writeups: research/writeups/.
- Full previous STATE.md (prop money plan, all older findings and waves): docs/STATE_HISTORY.md.
- 2026-11-17 20:30 ET LIVE (PC feed via ntfy, fresh): Zlarior 50K eval $49,193; Zlarior 25K #2 eval (new) $25,000; ATLAS FUNDED 25K $25,000 (LIVE). PC connected to backup auto-update (d31a458 -> f8d2e21). Bug: board.py maps the 25K #2 eval as ATLAS 'locked'.
- 2026-11-18 01:00 ET owner decisions: system name ZEUS (Zlarior+ATLAS+engine); bring ALL of old Jarvis back (look, apps like Data City, home layout, voice); live setup stays (ATLAS alone on funded 25K); ZEUS Lab = ASK FIRST before any strategy change; YES phone pause+flatten (Tailscale only, never arms); notifications IMPORTANT ONLY; next buy Rapid EOD 25K ($97.20 CLUB) THIS WEEK; budget max $150 per buy round. Full report 6 am ET.
- 2026-11-18 ~05:00 ET HIGH FIX SHIPPED (night-rehearse, engine/multi_account.py): the 25K #2 eval could go opposite to ATLAS's funded 25K while ATLAS's close was slow (MFFU cross-account hedging). Evals auto-update only Fri/Sat: the owner must run UPDATE.bat (when flat, 17:00-18:00 ET window best) to get it sooner. Put in the 6 am report.
- Sweep (night-sweep2 2026-11-18): all non-browser suites re-run; fixed 4 stale tests (launch_kit sets own alert settings, cities_page 7-day cutoff + archive count, alerts_plus _life_tick order) and 1 real bug: the contract-roll reminder was dropped by "important only" (kind other) - tools/pc_guard.py roll pushes now carry kind problems.
- Holo twins (night-holo 2026-11-18): web_next/css/holo.css was the stale Nov 10 copy; now identical to tools/web_public/holo.css (tokenized look, Nov 14); sw cache le-shell-next v48; test_holo_ui 62/62.
- 2026-11-18 night-homefix (Jarvis home after the Classic restore): fixed 3 real bugs: a press on a home panel set --gx (the glare spot = the home's gutter) so a tap on a System line moved the panel half a screen and opened nothing (glare now --glx/--gly; the System panel redraws only when it changed); Classic's flattened sections ran edge to edge (gutter now a margin); the worker saved jarvis.css j18 / classic c1 while the page loads j21 / c2 (bump: jarvis-v55, jarvis.css j22, classic c3). Tests moved to tonight's intent: Classic violet default, boot log timed on its own clock, hidden Send is no tap target (measured once text is typed), intro phase log reads every frame; tests.test_zenith_shell Money-now counted the footer's new "Drawdown left" line (per row now).
- 2026-11-18 night-docs: help page now 24 answers (Decide card, morning brief, weekly review, MFFU view, live trades, circuit breaker, other markets, Rapid LIT bank option, Kalshi K1+rewards, UPDATE.bat for the hedge fix); CLAUDE_REFERENCE map lists tonight's modules.
- 2026-11-18 night-blitz (BLITZ review, research/writeups/blitz-review-2026-11-18.md, tools/blitz_review.py): today's BLITZ as account C, $150, costs in: +$963 / +$667 / +$73 a month (Jan-Jun / Jul-Oct / 2021-25; PF 1.70 / 1.62 / 1.05; 2024 -$200/mo; +1 more tick = $18/mo in 2021-25), own 25K slot +$286 / +$52 / -$39. 8 exit ideas (early cuts, back-inside-the-band exit, BE at 0.5R, 45-min hold): 0 pass, all lower the win rate. Verdict: stay hidden on paper (both Builder 25K slots used; its only paying use = next to Zlarior on a funded 50K, revisit once funded). Lab kind blitz_idea (8 Rejected; hidden bots' rows never reach the Lab page). No Decide proposal.
- 2026-11-19 night-designqa (owner: "anything boring / poorly done, fix", "not 2000's play-doh"): screenshotted the live site, redesigned the worst 13 to AGORA v2: Inbox, Settings, Observatory, Ledger onto the page shell (aurora/glass/ALL-CAPS gone, one hero number, 14-15 px text, Observatory = "5 of 6 feeds answer" + tile grid); Board's red PC SILENT slab -> terracotta AGORA alarm; Ares/Argus/Athena/Plutus HUD v2 (title case, raised sheet without blur, segmented dock, Plutus headline no longer overflows); Chronos/Nemesis/Pantheon chrome (segmented rails, no stripes); the violet, lime and cyan app icons recoloured to gold on marble. Before/after: research/handoff/2026-11-19/designqa/. Live /why/ is a 404 (not published yet).
