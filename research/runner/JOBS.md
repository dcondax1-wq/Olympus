# olympus-runner jobs (lead 2026-12-11)

The scheduled jobs fire into ONE long-lived cloud session ("olympus-runner") that has this repo attached with push.
(A fresh scheduled session has no repo and cannot push: that is why nightly learning never landed Oct 16 - Dec 10.)
Each trigger prompt says: fetch pc, read this file from origin/pc, run the named section. Edit a job = commit here.
A manual "run now" of a trigger starts a separate fresh session (no repo): send the job text to the runner with send_message instead.

Rules for every job: CLAUDE.md hard rules (paper only, never arm, never place orders, public repo: no account ids, never touch
live_model*.json, sizing, arming or bot code). Keep it cheap: no helpers, no workflows. Never edit tool code to get past a crash:
report it. When done, send the final reply text with send_message to the lead session named in the trigger prompt.

## start (every job, NON-destructive: the session's permission check blocks resets and discards)

    git fetch -q origin pc
    git stash push -u -q -m "runner-$(date -u +%Y%m%dT%H%M)" || true      # park leftovers from an earlier job (kept, not lost)
    git switch -q pc 2>/dev/null || git switch -q -c pc --track origin/pc
    git merge -q --ff-only origin/pc

If `merge --ff-only` fails (local commits not on pc): `git switch -q -c runner-old-$(date -u +%Y%m%d%H%M)` to keep them, then
`git switch -q -c pc-$(date -u +%Y%m%d%H%M) origin/pc` and work there (push with `python tools/ship.py`, it pushes HEAD to pc).
Files a job's scripts rewrite but must not be committed (data/*.csv, docs/shots, tools/web_hub_snapshot.json): park them with
`git stash push -q -m parked -- <paths>` before committing; never `git checkout -- .` or `git reset --hard`.

## kalshi-am
PAPER ONLY: never use a Kalshi key, never place a real order.
1. Start in the background with the Bash tool (run_in_background true, timeout 7200000): `python -X utf8 tools/kalshi_cloud.py --run am --commit`.
   It waits for the 05:15 ET window, reads Kalshi's public prices, records paper bets, settles them from public results, commits ONLY
   research/kalshi_cloud/ledger.json + tools/web_public/kalshi/cloud_paper.json onto pc, pushes, and copies kalshi/cloud_paper.json to the
   live site (the Pages repo dcondax1-wq/dcondax1-wq.github.io; if it is not attached, add_repo it with access push; if that is refused,
   the lead's next publish carries the file). Wait for the background-task notification; do not poll with sleep.
2. `python -X utf8 tools/kalshi_cloud.py --status`. Reply: one short table: window, bet, result $, day total $, pc push OK?, site copy OK?.
   If the run errors, do not fix code: reply with the last 15 lines of its output.

## kalshi-pm
Same as kalshi-am with `--run pm` (windows 16:00 and 16:45 ET); the table adds week total $.

## nightly-learning
0. His job box: `python tools/obsidian_claude.py jobs`. For a job that is `waiting`: only if it is reading, research, writing or a small page change you can
   test here, do it on a branch `night-job-<date>` (or answer it straight in the note), at most two a night, then `python tools/obsidian_claude.py job "<name>"
   --state done "two plain sentences he hears, and where it is"`. Anything bigger stays `waiting` for the morning chat. A job never sends, posts, pays, deletes,
   arms or trades. No jobs = one line, go on.
1. `python tools/data_pull.py --latest` (futures data only). It now waits for an ask of ours the PC has not answered yet instead of
   asking again, and asks again when the answer on the topic has expired. Then `python -X utf8 tools/data_pull.py --commit-data`:
   commits ONLY the price / context files the pull extended (rows added at the end; never a roll rewrite: that prints
   "NOT committed ... the lead checks it" -> say it in the reply). Step 8 ships that commit with the rest.
2. `python -X utf8 tools/livegap_daily.py` (live vs backtest twin audit; read only).
3. `pip install -q numba` if missing, then `python -X utf8 tools/market_learn_weekly.py --nightly --forecast --health --litlearn`.
   (No idea mill here any more, 12-28: all 56,160 of its ideas were tried once in November and every night since re-ran the same 800. It runs weekly.)
4. FIRST the paper desk: `python -X utf8 tools/paper_desk.py` (night-1228: noise area, books B and C, Keltner 1h, Fisher ACD A, Monday, 20-hour breakout,
   trend-day dip; frozen marks, append-only log, days from 2026-12-29 on -> research/paper_desk/ledger.json, desk.json, DESK.md; ~15 s; paper only).
   Its table opens the reply. Exit 1 = a rule could not run, its days wait for the next run: say which. Exit 2 = a frozen rule or its marks were
   edited: say it loudly, never re-freeze, never edit ledger.json by hand. State CARD or "stop line hit" = say it in the first line.
   Then `python -X utf8 tools/forward_paper.py`, then `python -X utf8 research/quant/forward/fear_calendar.py` (night-1221: the fear + calendar
   lead's forward paper log, rules frozen 12-21, trades from 2026-12-22 on -> research/quant/forward/fear_calendar.json/.md; ~3 min; paper only).
   Then `python -X utf8 research/foundry/forward/run.py` (day-1221-f-forward: the foundry's 4 near-misses AMD / ACD A / Open-Drive /
   trend day, frozen rules, trades from 2026-12-22 on -> research/foundry/forward/forward.json + FORWARD.md; ~10 s; paper only). Exit 2 =
   a frozen rule was edited: say it loudly in the reply, never re-freeze the hashes. Any strategy at status CARD or REJECTED: say it.
   Then `python -X utf8 research/foundry/forward2/run.py` (night-1222 wave 2: C8s Turtle 1h session form + WVBD Williams day breakout,
   same frozen-rule rules, trades from 2026-12-22 on -> research/foundry/forward2/forward.json + FORWARD.md; ~15 s; paper only; exit 2 = same as above).
   Then `python -X utf8 research/foundry/s-regime-fwd/forward/run.py` (night-1223 s-regime-fwd: RG-MAIN regime-gated book, 10 frozen hashes,
   trades from 2026-12-23 on; decide at 40 trades: net > 0, PF >= 1.15, random-day placebo p < 0.10; early reject at -$2,000 after 20; paper only).
   Then `python -X utf8 research/foundry/s-combo-fwd/forward/run.py` (night-1223 s-combo-fwd: books A (BROKEN, tracked for the record) and A- (FRAGILE),
   6 frozen hashes, trades from 2026-12-23 on; decide at 40 trades each; early reject at -$2,000 after 20; paper only).
   Then `python -X utf8 research/foundry/s-gate-rescore/forward3/run.py` (night-1223: the 4 CG-1 passes IBX s-ibext, PBIB playbook IB 12-14,
   COMBOA s-combo book A, PBOD playbook open-drive flat VIX; sha-frozen, trades from 2026-12-23 on; paper only). After any
   `tools/foundry/run.py` run, re-run `python -X utf8 research/foundry/s-gate-rescore/build_board.py` (it restores the CG-1 column).
   Then `python -X utf8 research/noise27/forward.py` (night 12-27: the published noise-area day trade on NQ, 1 MNQ, real-fill costs, one frozen hash, counts from 2026-12-28 ->
   research/noise27/forward.json + FORWARD.md; ~10 s; paper only; exit 2 = same as above; its own log, the reply uses the desk table).
   Then `python -X utf8 research/foundry/s-ibext-fwd/forward/run.py` (night-1223 s-ibext-fwd: the first CG-1 pass, IB extension in the gap's
   direction, 3 frozen hashes, trades from 2026-12-23 on; decide at 40 trades: net > 0, PF >= 1.15, placebo side AND time p < 0.10; early reject
   at -$2,000 after 20; ~1.7 trades/wk; ~20 s; paper only; exit 2 = same as above).
   Then `python -X utf8 research/foundry/s-freq/forward/run.py` (night-1223 s-freq-fwd: BOOK-B, the five d-playbook leans with practitioner
   exits, one position at a time, 3 frozen hashes, trades from 2026-12-23 on; decide at 40 trades: net > 0, PF >= 1.15, placebo side AND time
   p < 0.10; early reject at -$2,000 after 20; ~3.6 trades/wk; ~30 s; paper only; exit 2 = same as above).
   Then `python -X utf8 research/foundry/s-opendrive-fwd/forward/run.py` (night-1223 s-opendrive-fwd: the opening drive, d-native OD-N template
   = OPEN_DRIVE_A 2R, red team FRAGILE; 3 frozen hashes, trades from 2026-12-23 on; decide at 40 trades: net > 0, PF >= 1.15, placebo side AND
   time p < 0.10; early reject at -$2,000 after 20; ~1.3 trades/wk; Crabel ORB-C logged as a watch line only; ~30 s; paper only; exit 2 = same).
4b. `python tools/board.py publish`, then `python -X utf8 tools/money/goals_build.py` (12-24: the phone's Board + Goals pages showed Dec 17
   balances for a week because nothing rebuilt them: 25K #2 "$457 of room" vs the real $274). They also keep the PC's newest real balances
   in research/lab/last_report.json (never a stopped bot's). Commit board/board.json, business/goals.json, business/plan.json,
   business/accounts.json and last_report.json with the rest.
5. `python -X utf8 tools/build_brain_learn.py` and `python -X utf8 tools/build_money_health.py`.
6. NQ site data: `python -X utf8 tools/trading_export.py --fetch` (check no real account last-4 / id lands in it: public repo; day-1220-dataflow:
   --fetch now asks the PC again for any of the last 5 finished sessions whose day folder is missing, was packed mid-session, or lacks a
   fill the PC's status post reports, up to ~9 min; its first line says which days and the result: say it in the reply), then
   `python -X utf8 tools/missed_ledger.py` (day-1220-dataflow: every backtest signal -> taken / why not + $ from the new trades.json; ~5 s;
   learn_night's livegap step is skipped below, so it had stopped at 12-14), then
   `python -X utf8 tools/learn_night.py --fetch --skip pull,backfill,oos,ofgrad,livegap,costs,anatomy,lab,learned,decide,hub,blitz,forward,oflearn,brain`
   (night-1217: the "edge" step runs again: ATLAS replay on the new bars -> stored run atlas_fresh_fixed -> tools/edge_health.py ->
   tools/web_public/edge.json; ~1 min, needs numba from step 3; skipped here before, nothing else rebuilt edge.json, so it went 2+ days stale),
   then `python -X utf8 tools/econ_calendar.py`, `python -X utf8 tools/data_health.py --page`, `python -X utf8 tools/premarket_brief.py`,
   `python -X utf8 tools/hubs/build_liquidity.py`, `python -X utf8 tools/hubs/crawler_build.py` (owner 12-19, Scout the crawler: reads
   SEC company facts, the Fed's FOMC statement, Treasury yields + NQ/VXN lessons into nq/hubs/crawler.json; ~10 s; a failed source
   keeps its last doc; night-1221: also CFTC positioning, Form 4 insider buys, the risk gauge and CBOE put/call, histories cached in
   research/spiders/cache/), then `python -X utf8 tools/hubs/spider_calls.py` (night-1221 learning loop: every spider's dated call ->
   research/spiders/calls.jsonl append-only, graded vs the NQ futures closes -> nq/hubs/spider_signals.json + research/spiders/grades.json;
   ~2 s), `python -X utf8 tools/hubs/earnings_build.py` (data hub 09 Earnings radar: SEC 8-K item 2.02 release times of
   the 8 NQ heavyweights + NQ's next-day move from the NQ 1h bars -> nq/hubs/earnings.json; ~5 s) and `python -X utf8
   tools/hubs/rates_build.py` (data hub 10 Rates & Fed: Treasury curve, FOMC calendar + statement redline, NQ on Fed days ->
   nq/hubs/rates.json; ~5 s), then `python -X utf8 tools/stocks/nightly.py` (night-1221-stocklab, the stock lab: Tiingo prices + SEC
   filings -> every stock signal re-tested walk-forward -> tools/web_public/nq/hubs/stock_factors.json, research/stocks/RESULT.md +
   picks_log.jsonl; ~15 min on a free Tiingo key, run it in the background; research only, never an order), then `python -X utf8 tools/money/portfolio.py` (owner 12-21, Spider Picks: real tickers with levels from
   the spiders' graded signals nq/hubs/spider_signals.json + the stock lab + the hubs above, every pick followed vs NQ -> nq/hubs/portfolio.json;
   ~5 s; never places orders), then `python -X utf8 tools/f7_paper.py` (day-1221 F7 VIX1D/VIX overnight PAPER track: decides tonight's signal, grades older ones once the bars are in data/ -> research/quant/f7_paper/ledger.json; ~2 s) (each: if it fails, note it and go on; never fake data).
6b. The 12-26 wave's own nightly steps (each: if it fails, note it and go on; a network step keeps its last good file):
   `python -X utf8 tools/hubs/nightly.py --no-pull --only datahubs` (every data hub in its DATA_HUBS list, about 55 builders, 10 to 20 min, run it in the
   background; the last one writes the Data page's wall), `python -X utf8 tools/strategy_pulse.py --json > research/lab/strategy_pulse.json` and
   `python -X utf8 tools/nightly_strategy.py --json > research/lab/nightly_strategy.json` (is ATLAS still trading like its good year; exit 1, 2 or 3 is a
   light, not a failure: say the light), `python -m agency.hq_data` (Agency HQ's preview links), then the meme coin PAPER desk, on this one machine only
   (two writers would split its ledger): `python -m memelab.data nightly` (about 12 min), `python -X utf8 -m memelab.paper nightly` (under 5 min),
   `python -X utf8 memelab/desk_build.py`. Never a wallet, a key or a real order.
7. `python -X utf8 tools/build_brain_hub.py`, `python -X utf8 tools/build_research_hub.py`, and `python -X utf8 tools/prometheus_nightly.py` if it exists.
   Then `python -X utf8 tools/obsidian_brain.py` (day-1220-dataflow: the ZEUS Brain vault's Day / Week / Account notes from tonight's
   trades.json; step 6 skips learn_night's own `brain` step, so without this the vault only moved at landings and missed 12-16..12-18).
8. Park the data/*.csv that step 1's --commit-data did NOT commit (start section), then commit only research/learn/*, research/ideamill/*, research/livegap/*,
   research/forecast/*, research/health/*, research/forward/*, research/paper_desk/ledger.json + desk.json + DESK.md, research/missedledger/ledger.json, tools/web_public/nq/missed_ledger.json, tools/web_public/brain/learn.json, tools/web_public/trading/bands.json,
   the edge step's files (research/lab/edge_health.json, tools/web_public/edge.json, research/runs/atlas_fresh_fixed.json,
   research/runs/index.json, research/second/atlas_more_fresh.json), `vault/` (step 7's ZEUS Brain rebuild),
   tools/web_public/business/forecast.json, tools/web_public/aegis/data/*.json (not *.fixture.json), the hub files step 7 rebuilt, and
   research/spiders/ (calls.jsonl, grades.json, cache/*.json: the spiders' learning loop, night-1221),
   research/quant/forward/fear_calendar.json/.md (step 4's forward log), research/foundry/forward/forward.json + FORWARD.md (step 4's foundry forward log), research/foundry/s-ibext-fwd/forward/forward.json + FORWARD.md, research/quant/f7_paper/ledger.json (F7 paper track, from 12-22), research/stocks/ (RESULT.md, picks_log.jsonl: the stock lab),
   tools/web_public/nq/hubs/stock_factors.json,
   step 6b's files (tools/web_public/nq/hubs/*.json, tools/web_public/agency/hq_data.json, tools/web_public/memelab/data/*.json, memelab/store/, memelab/paper/ledger/,
   research/lab/strategy_pulse.json, research/lab/nightly_strategy.json),
   the files step 6 changed under tools/web_public/ (nq/*.json, nq/hubs/liquidity.json, nq/hubs/crawler.json, nq/hubs/spider_signals.json, nq/hubs/earnings.json, nq/hubs/rates.json, nq/hubs/portfolio.json, trading/*.json; never a
   bot file, never live_model*) as "Nightly learning <ET date>", and push with `python tools/ship.py` (if ship stops on a stale hub file, rebuild it as
   it says, commit, ship again; never ship with smoke red).
9. Reply starts with `SHIPPED <commit>` or `NOT SHIPPED: <why>`, then the paper desk table exactly as step 4 printed it with its last line (never open with
   "0 passed" or "0 survivors": that said nothing about the rules we follow), then one line: new journal lines, livegap differences
   (MISSED/SLIPPED/SIZE/EXTRA with $), each account's pass %, bots vs health band, forward-paper rules near promote/demote,
   the market read, which site data files were rebuilt / failed. Say loudly if a desk rule reaches CARD or its stop line, a forward-paper rule
   reaches its promote bar, livegap shows a MISSED trade, a bot is outside its health band, or a LIT suggestion needs the owner's yes.

## hub-keeper
Never push to pc: work on a NEW branch `hubs-nightly-<YYYYMMDD>` (ET trading date): after the start section,
`git switch -q -c hubs-nightly-<YYYYMMDD>`. Hubs: tools/hubs/ (build_<id>.py, grade_<id>.py) -> tools/web_public/nq/hubs/<id>.json;
ids dayplan, news, liquidity, twins, intermarket, orderflow, edge.
0. `python -X utf8 tools/data_pull.py --catchup` (night-1215-datapull: picks up the PC's answer if it came after the 20:47 run;
   asks nothing when the bars are current). Do not commit data/*.csv on this branch (park them before committing).
1. Build every hub with the latest data; fix a small cause of a failure or stale input.
2. Grade the previous trading day with each grade_<id>; append to tools/web_public/nq/hubs/scores.json (date, hits, tries, Brier or
   error, baseline). Never rewrite past entries.
3. Improve ONE thing: the hub weakest vs its baseline out of sample; walk-forward only, before/after OOS numbers. Anything that would
   change what the live bot trades is research only (.claude/skills/strategy-test).
4. Gates: `python tests/smoke.py` and `python tests/run_area.py nq --only <the hub tests>`.
5. Commit, `git push -u origin hubs-nightly-<YYYYMMDD>`. ALWAYS send the reply with send_message to the lead, also when it shipped
   (the lead must land the branch: on 12-21 and 12-22 the reply was held back as 'nothing needs a decision' and the phone's hubs sat
   2.5-6 days stale until the 12-23 finder round landed both). Reply starts with `SHIPPED <branch> <commit>` or `NOT SHIPPED: <why>`, then
   under 150 words: each hub's last-day grade, 20-day hit rate vs baseline, the improvement with OOS numbers (the lead lands it).

## data-catchup (night-1215-datapull; triggers: weekdays 23:23 ET and 01:23 ET Tue-Sat, Sat 12:23 ET)
The PC answers the nightly ask only while it is awake (it slept 20:36-22:03 ET on 12-14), and its answer file lives 3 h, so
this collects late answers and re-asks for every missed night (the ask always starts at the newest day in data/).
1. `python -X utf8 tools/data_pull.py --catchup --wait 10`. Bars current = it asks nothing and prints "nothing to ask": reply
   `OK current <day>` and stop.
2. `python -X utf8 tools/data_pull.py --commit-data`. If it committed: `python tools/ship.py` (if smoke is red, do not fix code:
   reply NOT SHIPPED with the red line). If it refused (a roll): reply the line, commit nothing.
3. Park any other data/*.csv change (start section). Reply one line: `SHIPPED <commit> bars to <day>` / `WAITING (asked <id>)` /
   `NOT SHIPPED: <why>`.

## agency-nightly (owner 12-16 "a full running bot"; trigger daily 22:13 ET, before CRONOS publishes at 23:30)
The Agency bot only finds, checks, scores and drafts (docs/AGENCY_BOT.md): it never sends an email or a text, never calls, never spends.
1. `pip install -q duckdb` (the newest Overture Maps release; without it the repo's lead files are used).
2. `python -X utf8 tools/agency_bot.py --check 60 --guess 40 --daily 10` (about 3 minutes; a dead network or a missing source never
   stops it; the private pipeline stays git-ignored in data/agency_bot/).
3. Park anything else it touched (start section), commit ONLY `tools/web_public/renaissance/agency_bot.json` as "Agency bot <ET date>"
   and push with `python tools/ship.py --no-tests` (one generated file; its writer refuses phones, emails, streets, owner names and
   draft text). CRONOS's 23:30 publish carries it to the Agency tab.
4. Shipped or nothing changed: stop without sending anything. Otherwise reply one line `NOT SHIPPED: <why>` + the run's last 10 lines.

## weekly-learning
1. `pip install -q numba` if missing, then `python -X utf8 tools/market_learn_weekly.py`, then `python -X utf8 tools/ideamill.py --batch 200` (~15 s; the idea mill, weekly
   since 12-28). If it prints NOTHING NEW TO TEST, the reply says exactly: "Idea mill: nothing new to test, it needs new ideas." Never "0 survivors". Commit research/ideamill/* only if it tested something.
   Kalshi K8 edge card (public data, no key): `python -X utf8 research/kalshi_k8_day/fetch.py --start <today-30d> && python -X utf8
   tools/kalshi_k8_feed.py`; commit only `research/kalshi_k8_day/data/tape.jsonl` + `tools/web_public/kalshi/k8.json` with the ship.
2. Rebuild site data (python tools/build_pillars.py, build_brain_hub.py, build_research_hub.py, build_strategy_lab.py), run
   `python tests/smoke.py` and `python -X utf8 -m tests.test_market_learn`; if green, park data/*.csv and ship with `python tools/ship.py`.
3. Reply starts with `SHIPPED <commit>` or `NOT SHIPPED: <why>`; then 'Market learning: <pillar> learned <what>, +$X/mo, fails Y% -
   Decide card waiting' or 'Market learning: no proven change this week (N candidates tested)'.

## foundry-nightly (day-1221-f-foundry; lead wires the trigger, e.g. daily 02:13 ET after the PC's export hour)
Research only: never touches engine/, live_model*.json, sizing or arming. Never push to pc from here: branch `foundry-nightly-<YYYYMMDD>`.
1. Private data, only if the repo is attached (add_repo dcondax1-wq/olympus-data; refused = skip, say so):
   `python -X utf8 tools/data_pull_private.py` then `python -X utf8 tools/nt_hist_1m.py build` (NQ 1m 2021-25 -> data/ltf/NQNT_1m.csv)
   and `python -X utf8 tools/foundry/es_1m.py` (ES -> data/ltf/ESNT_1m.csv). All market data stays gitignored: never commit data/.
2. `python -X utf8 tools/foundry/run.py --rerun` (re-runs each lane's research/foundry/<lane>/RERUN.txt, then the wave-wide merge).
3. `python -X utf8 -m tests.test_foundry`; commit ONLY research/foundry/ + tools/web_public/research/foundry/leaderboard.json, push the branch.
Reply: one table: 1m span (2026-only / 2021-10..now), order flow days, lanes re-run (rc), tested / survived / variants, the top 3
closest misses with the rule each failed. Say loudly if a SURVIVOR appears (it is a yes/no card for the owner, never a live change).
