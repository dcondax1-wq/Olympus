---
tags:
  - zeus/state
type: "state"
source: "STATE.md"
---
# STATE (what's live, waiting, next)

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

## 2026-12-10 ~01:30 ET AEGIS + DATA INTELLIGENCE night (12 agents; pc cbe130db4 batch 1 + 7de066620 batch 2, site published ~02:55 ET; NO live strategy, sizing or arming change; bot code applies Thu 16:00-17:30 ET)
- Roll done: orders on MNQ 03-27 since 00:00 ET Dec 10, TRADING, 6 armed at 00:15 ET. NinjaTrader 'Connect on startup' is OFF: the self-heal reopened NT at ~20:44 Dec 9 but it never logged in (bots blind 20:14-22:36). Owner 1-min step (list below).
- Research (research/aegis/AEGIS_SUMMARY.md, phone: aegis/audit.html, 8 lanes): Dec 9 real -$1,093.60 = valid strategy losses (EMA 03:05 -$764, MACD 09:30 -$329), not bugs. LIT slump Oct 17-Dec 3 -$1,382 / 10 trades (~4% chance, real). LIT 2026 edge is 82% 1-minute entries never tested before 2026 (5m: 2021-25 PF 1.00) -> owner pulls NQ 1m 2021-25 on the PC (research/aegis/litbase/DATA_REQUEST.md). ATLAS 2021-25 = -$77k at today's cost model vs ~break-even at the measured +4.9 ticks (9 signals; re-measure at 20). Fleet ~$2,978/mo (Jul-Oct-like), $782 if ATLAS turns 2021-25-like; 0/11 fleet caps pass. Rejected: LIT R01/R02/R03, ATLAS small-stop, news-day rules, 3 MACD filters (TESTED_AND_REJECTED).
- PC code landed (red-teamed, LAND-WITH-FIXES): ARGUS (engine/argus.py: one PC health state + cause, reporter.ag; auto-reopen of NinjaTrader OFF until owner yes), CHRONOS (engine/chronos_hook.py: bar/fill archive after 17:20 ET, LE_CHRONOS=0 off), PCFIX (selector loop + listener guard, ATLAS combo label, half-day halt backstop, slot quarantine ALERT-ONLY by default: LE_SLOT_QUARANTINE=block to block), autopsy datapipe mode fix, HERMES read-only bar audit, ship.py BLITZ deadlock fixed (ship works again).
- Tools: livegap (no double-size bug), athena market DB, strategy_health + MNEMOSYNE + brain accuracy (CRONOS oracle task), feed_archive (repo-private gated). Nightly jobs (learning, hub keeper, weekly) now add_repo first and end SHIPPED/NOT SHIPPED (they could not push: environment has no repo).
- Site: AEGIS Audit + Ops pages, Olympus intro film (renaissance), as-of lines, dashboard polish (Kalshi/Trading/Market/NQ/Oracle/Journal/Brain/Alerts/Accounts/PC health/lab pages), LIVE le-public-v281 / jarvis-v125 / kalshi-k77.
- 12-10 06:47 ET watch: PC bars arrive 50-80 s after each 5-min close since ~05:30 ET (max 45 s), so the PC samples FEED STALE at :30/:45 then TRADING a minute later; bars still arriving (last bar 5 min old). Watch now keeps that a warn (pc 28607b944, claude_watch FEED_ALIVE_MIN 9). Red only if the last bar passes 9 min or a trade is open. If still late after 09:30 ET, owner restarts NinjaTrader when home. Home Screen: owner picked design 8 'Today's timeline' (gray + mountain): LIVE 12-10 ~08:45 ET (renaissance/home.html + home8.js/css, le-public-v282). Known gaps: card says 'Watching for a setup' (no per-bot armed state), London/NY rows sort trades by exit time. NQ page: 20 layouts (claude.ai/artifact/US4G5U51Gu2fefbFLN4hu1) + 10 Zen takes (claude.ai/artifact/Db3vKEABvZuhjC61sFdLhL); owner liked Zen #4 'One word', asked for more like it: 10 One-Word takes (claude.ai/artifact/B92TRHE4v5nKZXYiveABH7, 11:35 ET numbers; the word moves Wait > Watch > Ready > In > Done from LIT's sweep/trap/turn). Owner picks one, then lead builds nq/. 12-10 PM: owner picked One Word #6 'Two bots, two words' for the TRADING tab: LIVE (renaissance/trading.html + twowords.js/css, le-public-v283; word rules Wait/Watch/Ready/In/Done in twowords.js, tests/test_ren_trading.py). Tabs canvas: 10 previews each for Planner, Agency, JARVIS (claude.ai/artifact/25x99VhPqr7aKTiBaho2uk): owner picks, lead builds.
- Known red, SAME on the base before tonight (fix in a day wave): app_intro (intro-app.js 40,117 B > 40 KB; archived moirai film never ends), brain3d dispose canvas, kalshi_page v3 calibration + x month '—', nq_accounts_night text < 12 px, mffu_center d + 2x e, trading_page c account filter, journal_page storage keys (theme paint key), olympus_shell settings sheet order, privacy repo_secrets (.claude false positive).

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

## Waiting on the owner (newest first; max 5, 2026-12-10)
1. **NinjaTrader > Connections > Configure > the MFFU connection > tick 'Connect on startup' > OK** (1 min; without it a reopened NT never logs in: 2h22m blind on Dec 9).
2. Make the repo private (GitHub > dcondax1-wq/Olympus > Settings > Change visibility > Private; public since 11-20) + in claude.ai Settings > the 'Jarvis cloudd' environment > Repositories: add dcondax1-wq/Olympus (nightly jobs can then push).
3. PC: free ~15 GB disk, then pull NQ 1-minute history 2021-25 in NinjaTrader (research/aegis/litbase/DATA_REQUEST.md): the one test that says if LIT's 2026 edge is real.
4. Yes/no: (a) ARGUS may reopen a closed NinjaTrader by itself (flat only) (b) eval sizing uses fresh NinjaTrader cash when it is higher (can only shrink a trade; 0 change today) (c) $300.40 expenses (d) NQ prices on the public site delayed >=10 min (A) or private link only (B).
5. Rapid #3 slot (never bought) still gets orders that never fill (phantom -$155): Remove it on /add-account/. ATLAS first payout stays at MFFU's minimum ($250 at $1,350); $1,600 adds only +$7-13/mo (fleet study): no answer needed.

## Built, waiting for the PC
- Obsidian living sync (tools/obsidian_sync.py, docs/OBSIDIAN_SYNC.md): the PC report writes <vault>/OLYMPUS/Sync every 15 min (bots' day, trades + pictures,
  nightly learning, business checklist, STATE). Needs ONE line on the PC: python tools/obsidian_sync.py --setup "<vault folder>".
- Jarvis: Classic Jarvis look back (violet HUD, opt-in: ⋯ → Look → Jarvis look, or say "classic Jarvis"); AGORA stays default. Jarvis, the Gate
  and the hubs now all take the PC's ntfy report when newer (same drawdown / today's $ / age as NQ, Aegis, Zenith). Gate leads with Bots + Money.
- Nightly self-learning loop is built (engine/learn_loop.py, research/learn_queue.json, docs/LEARN_LOOP.md): starts on the PC by itself after tonight; first cloud run rejected all 8 seed ideas.

## Next for Claude
- DONE 12-10 ~22:00 ET dash-entry LIVE (pc 6df10a58e, le-public-v285 / jarvis-v126): every way in (root, jarvis/, renaissance/, old Zenith icon) opens renaissance/home.html; full screen manifest + apple meta on all 10 renaissance pages; iPhone Safari hint "Full screen: tap Share, then Add to Home Screen". Owner step once: delete old icon, open the site in Safari, Share > Add to Home Screen. test_homescreen 5/6 (stale build-tuple check, red before) and jarvis_hub 268/272 (same) left for a fixer.
- WAVE 1211 RUNNING (owner 12-10 21:15 ET: every LIT + ATLAS trade of a year and why it lost; EMAs/MACD/S-R; order flow live-ready Friday; a strategy that trades more at any hour; evals in 7-10 days): 15 cloud sessions (tag wave1211, ids in research/wave1211/BRIEF.md lanes; branches day-w1211-<lane>): lit-autopsy, atlas-ema/macd/ny, filters-trend/levels, exits, ml-meta, freq-a/b/c, eval-speed, of-live, of-edge, bot-errors. of-live / of-edge / bot-errors pushed by Fri 12:00 ET -> lead red-team -> land before the PC's 16:00-17:30 window. Research lands with a phone summary page.
- DONE 12-10 night (night-ydtruth, pc 11b551e74, le-public-v284): Trading footer YESTERDAY = NinjaTrader balance-based $ (same rule as the morning brief) sent by the PC in the report CORE as yd {d,f,u,n,s} (~64 B, never trimmed); site never sums trade lists; '—' when missing / wrong day / trade-lists-only. Live page shows '—' until the PC applies it Fri 12-11 16:00-17:30 ET; check the footer after 17:30 (Dec 10 by balances).
- Kalshi CLOUD PAPER (owner 12-10 'Kalshi without me/PC'): tools/kalshi_cloud.py runs the K8 clock legs in PAPER from cloud sessions (public GETs only, no key; tests/test_kalshi_cloud.py 54/54). Weekday scheduled tasks 04:58 (trig_011QQswkZagTJFfPWzT78wN8) + 15:50 ET (trig_01WcnGBWL549i5G1t16kUPJk) each start a fresh session: run --run am|pm --commit (pushes ONLY research/kalshi_cloud/ledger.json + tools/web_public/kalshi/cloud_paper.json onto pc). First day 12-10 pm: live legs 2 bets -$1.20, all legs 3 bets -$3.64. Kalshi page shows it (card 'K8 cloud paper', kalshi/kcloud.js, under the Kalshi home); --commit also pushes kalshi/cloud_paper.json to the live site repo (pages_push, sparse clone) so the card is fresh without a full publish. Real money stays PC + owner key + phrase.
- FINDING 12-10 (owner/repo call, not done): Olympus default branch is 'main' (Nov 14), so GitHub registers 0 workflows; the cloud workflows on pc (kalshicity, cloud-monitor, cronos, datacity, money-engine, pc-watch, chatgpt-guard) have never run. Turning them on = make pc the default branch; review each first.
- DONE 12-10 night (night-brieftruth, applies on the PC Fri 12-11 16:00-17:30, so the first fixed brief is Mon 12-14 06:00): the morning brief's Yesterday $ = each account's NinjaTrader balance change (engine/nt_recon day_rows; payouts added back), trades only for the count; an account with no balance record falls back to the trade list and is marked '(trade list)'. Dec 9 replay: -$1,094 (old code -$672). nt_recon keep_realized: NinjaTrader's ~17:30 realized reset no longer reads as a $0 day. Open: a Builder payout not in the ledger/card reads as a loss; pc_guard's 16:15 day summary still uses the card's today $.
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

Back to [[ZEUS Home]]
