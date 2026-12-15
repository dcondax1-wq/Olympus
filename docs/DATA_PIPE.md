# Data pipe + ZEUS daily review (2026-11-18)

Owner: "the bot and you should constantly be learning, improving, adapting... more data, better communication."

| What | How |
|---|---|
| What the PC sends | Every CME day: NinjaTrader 1m + 5m bars (MNQ / NQ / MES / ES charts; + COMEX gold / silver GC / SI or MGC / SIL 1m around 04:45-05:45 and 15:45-17:15 ET when NinjaTrader has those charts, for the Kalshi K8 legs, night-learnloop), the ZEUS learned scorecard (`learn.json`), every trade row of Zlarior, the extra accounts, ATLAS, ATLAS v2 (live and paper), the "why no trade" log, live vs the backtest twin, the ZEUS review. |
| Where | **Over ntfy.sh, on request** (night-data 2026-11-18, `engine/datafeed.py`): Claude posts one small request to the topic `olympus-nq-data-...`, the PC answers with ONE zip attachment (the same day folders as below). Nothing on GitHub. |
| When | The PC checks for a request every 5 minutes (its ops task), never during 01:50-16:00 ET on weekdays (the session). It answers within ~5 minutes, at most 8 times a day. The nightly run after 17:05 ET still packs every day on the PC (`logs/datapipe/days/`) and writes the ZEUS review. |
| Why not GitHub | The backup repo `dcondax1-wq/olympus` is **public** (GitHub API, 2026-11-18): a `data` branch there would publish every trade forever. The PC also has no push sign-in (it reads the public repo without one), so every nightly push failed. Automated pushes are what the first account was suspended for. The git push is OFF (`LE_DATAPIPE_GIT=1` turns it back on, e.g. after the repo is private again and the PC signed in). |
| Sign-in | None. Nothing for the owner to do. |
| Privacy | Account names cut to the last 4 (`...1234`), no balances or cash, no file paths, never the live phrase. |
| Phone | ONE push a day, only when something needs you (orders refused again, no trades for 6 sessions while the backtest traded, missed trades twice, no bars, edge light turned RED, the data push failing). Every day one "ZEUS review" line on the Board. |
| Strategy ideas | Go to a research queue for Claude (`research/zeus_queue.jsonl` after a pull), never to live settings. Claude tests them under CLAUDE.md "Strategy changes". |

## On the PC (by hand, any time)
- Nothing is needed. `python -X utf8 -m engine.datafeed status` shows the last answers sent to Claude; `... datafeed pack --since 2026-11-10` builds the zip locally only (`logs/datafeed/pack.zip`).
- `python -X utf8 -m engine.datapipe run` packs + reviews now (`--day 2026-11-18` for one day); `--git` would push to the backup (off by default, see above).
- Off: `LE_DATAFEED=0` (requests only) or `LE_DATAPIPE=0` (everything). Local copies: `logs/datapipe/days/`, review: `logs/zeus/latest.json`, feed log: `logs/datafeed/`.

## For Claude (cloud)
1. `python tools/data_pull.py --latest` (use a 10-minute Bash timeout): asks the PC from the newest day already in `data/`, waits up to 9
   minutes, downloads (size + sha256 must match the PC's message), unzips into `data/pc_days/` (gitignored), then appends the PC's bars
   newer than `data/NQ_1m.csv` / `NQ_5m.csv` / `ES_5m.csv` (+ 15m / 1h; TradingView rows are never rewritten, 5m first so no bar is
   rebuilt from part of its minutes; an unfinished session stays out of `data/` until it is complete; a new contract month is refused
   until the roll is in `data/NQ_rolls.json`) and queues the proposals. `--edge` then runs `tools/edge_health.py`.
   `--wait 0` only asks (or uses an answer already on the topic: it is kept 3 h); `--feed-status` shows the topic.
2. During 01:50-16:00 ET the PC does not answer: the request waits (6 h), run the command again after 16:05 ET.
3. Commit the refreshed `data/*.csv` only when the research needs it (they are tracked).
4. ntfy.sh free limits (measured): attachment <= 2 MB (the PC sends <= 1.85 MB, oldest day first; a longer gap says "more" and
   `--latest` asks again from the next day), kept 3 h; 250 messages a day per IP (the PC's status posts use ~210, so answers are
   capped at 8 a day). The topic name is in this public repo like the status topic: only trades with account names cut to the last 4
   (no balances, no paths) and market bars travel; the cloud accepts only an answer to its own request id, from ntfy.sh, with the
   announced checksum, and only the known day-file names.

Code: `engine/datafeed.py` (ntfy request / answer, the zip, `extract` for the cloud), `engine/datapipe.py` (PC side packing; its git push
is off by default: scratch git dir `data/datapipe_pub.git`, plumbing only, never forced), `engine/zeus_review.py`
(the review, same function on the PC and in the cloud), `tools/data_pull.py`. Hook:
`engine/ops_checks.tick` (5 min) -> `datapipe.maybe_run` -> `datafeed.maybe_answer`. Tests: `python -X utf8 -m tests.test_datapipe` (offline: a local bare repo stands in for GitHub), `python -X utf8 -m tests.test_datafeed`
(offline: a local fake ntfy server, fake clock: the PC tick, the size cap, privacy, refused bundles, the git switch).

## Order-flow year backfill (night-of-backfill 2026-11-27)
The PC's whole tick year (LE_TickRec, up to 400 days) reaches the cloud in a few nights, by itself. ntfy.sh's real free limits
(GET https://ntfy.sh/v1/account, 2026-11-27): 250 messages a UTC day per IP (reset 19:00 ET), 2 MiB a file, 20 MiB of files in
flight (each kept 3 h), 350 MiB bandwidth a day. A page = one message.
- Cloud: `python tools/of_backfill.py --push` (tools/learn_night step `backfill`, right after `pull`): restores branch `of-store`
  into data/pc_days, posts ONE "bf" ask with a bitmap of the days it holds (~70 characters for 400 days), collects the pages for
  up to 25 min, saves data/of_store/<YYYY-MM>.ofp and pushes them to branch `of-store` (data only; never pc / main).
- PC: the 5-minute hook (datafeed.maybe_answer) starts the usual detached BELOW_NORMAL child; engine/ofbackfill.answer_bf builds
  missing summaries (time-boxed), then sends the missing days newest first, each page only while ntfy's OWN count says
  `remaining - projected rest-of-day posts - 25 (alerts) - 3 (bars answers) >= 1` and the attachment room has a page free. The
  projection uses per-hour rates (session / off / closed market) learned from ntfy's count every 15 min outside the session.
  Never in the weekday session. Pages are engine/ofpack (lossless columns + deltas + xz, sha256 per file: 0.37 of gzip on the 53 real days, ~38 days a page).
- Every page is signed (datafeed.send), size + sha256 checked on download, every file checked by ofpack and datafeed.extract.
- `python -X utf8 -m engine.ofbackfill budget` on the PC = tonight's page budget with the math (one GET, no message).
Tests: `python -X utf8 -m tests.test_of_backfill` (fake ntfy with a live quota, fake git remote).

## Last call: the year in 1-3 nights (day-335-ofyear 2026-12-01)
Why nothing came after day-answerfix: an ask was answered once, when it arrived, and MIN_RATE 9/h x the hours left of ntfy's day
+ the 43 reserve is >= 250, so 0 pages every time; the PC's unused messages are only known at the END of ntfy's day (lost at reset).
- PC: the newest "bf" ask is a STANDING ORDER (8 days; state `bf_order`, days sent remembered). In the LAST HOUR before ntfy's own
  reset (`reset_at` of GET /v1/account), outside the session, only when EVERY account is flat (engine/autoupdate.files_flat_reason),
  the 5-minute hook starts the child (every 10 min at most); before each page it keeps 32 (pc_report's status-tick floor) + 1.5 x
  the projected posts + 3, in the final 15 min 12 (trade alerts' floor) + 1.5 x projection + 3. DAY_MAX 30, the 20 MiB
  attachment room, MIN_RATE, ALERT_RESERVE (the rest of the day) unchanged. A last call with no room posts nothing.
- Pages are OFP2 (engine/ofpack: varint integer columns, cheapest of raw / delta / delta inside a bar): 0.32 of gzip on the 53
  real days (OFP1 0.37), ~43 days a 1.85 MB page: the ~315-day year = ~7-8 pages.
- Cloud: `python tools/of_backfill.py --push` asks (one ask a week is enough; if the cloud's shared ntfy address is out of
  messages the ask fails and the harvest still runs) and `python tools/of_backfill.py --harvest --push` collects EVERY signed bf
  page on the topic with no ask. Pages live 3 h on ntfy: harvest within 3 h after the PC's reset (`--status` prints the window).
  The store goes to the Olympus repo by URL (was the clone's `origin`); restore also seeds the 53 days of branch of-days.
- `python -X utf8 -m engine.ofbackfill budget` (PC) shows the order, the last-call window in ET, flat, pages now.
Tests: `python -X utf8 -m tests.test_of_lastcall`.

## Nightly pull + the PC's chart posts (h5-pullrobust, 2026-12-02)
Why 12-01 never reached data/: the only pull ran at 16:21 ET; CME closes at 17:00 ET, so the PC packed 12-01 as unfinished and it
was kept out; no pull ran after 17:05 ET. Schedule ONE line at **19:25 ET** (after the close and after ntfy's 00:00 UTC reset):
`python -X utf8 tools/data_pull.py --nightly` -> PC answer (12 min wait) + branch pc-data (when it has days/<day>/) + the PC's signed
hourly chart posts (`data/pc_live/NQ_5m.csv`: 5m, no volume, MNQ chart, a separate file on purpose) + CBOE/GEX/VIX ->
`data/pull_status.json` (STALE lines). `--live-only` = only the chart posts (ntfy keeps them 12 h).
## Late answers, catch-up, the stale alarm (night-1215-datapull, 2026-12-15)
Why the cloud's bars stopped at 12-11: the 20:49 ET ask of Mon 12-14 was answered by the PC at 22:03 ET (it slept until then); the
cloud had waited 9 min, nothing looked again before the answer's file expired (3 h), and the runner parks data/*.csv, so the
repo only moved when the lead committed bars by hand. Now:
- `tools/data_pull.py --catchup`: asks nothing when the bars are current (tools/bars_fresh.py); else uses an answer on the topic,
  waits for an unanswered ask of ours (< 3 h old, `open_request`) instead of posting another, or posts ONE ask from the newest
  day in data/ (so every missed night is in it). An expired answer on the topic is asked again (was: "not usable", exit 1).
  Runner job `data-catchup` (research/runner/JOBS.md): weekdays 23:23 ET, 01:23 ET Tue-Sat, Sat 12:23 ET; hub-keeper runs it too.
- `--commit-data`: commits only NQ/ES/context files whose old rows are unchanged (rows added at the end; the last old row may
  complete). A roll back-adjust or a changed `*_rolls.json` is refused for the lead (docs/ROLL_DEC_2026.md). Never pushes.
- Alarm: tools/claude_watch.py (hourly) shows ONE warn line `data:bars` while the cloud's newest bar is more than 1 CME session
  old (weekends + Christmas / New Year skipped); its words name only the day the bars end, so it pushes once per stale spell and
  once more as "Fixed". `python -X utf8 tools/bars_fresh.py` prints the same answer. Tests: tests.test_datapull_catchup.
## Order-flow year by GIT, the second road (wave-ofgit 2026-12-02)
Why: the ntfy last call of 12-01 sent 0 pages (what ntfy leaves before its reset is often nothing). Git has no message budget.
- PC: `engine/ofgitpush.py`, OFF until the owner switches it on ONCE: `python -X utf8 -m engine.ofgitpush --signin` (GitHub
  sign-in window as dcondax1-wq, pushes the first batch, switches on; nothing changes if the push fails). Then the 5-minute hook
  (engine/datapipe.maybe_run) starts ONE detached low-priority child a night, 17:02-01:30 ET, never in the session, only when
  EVERY account is flat (checked again right before the push), at most 3 tries a night, one good push a night.
- It reads branch `of-store` first (shallow fetch into the private scratch dir data/ofgitpush_pub.git; the project's .git is never
  touched) and adds only the days the branch lacks, newest month first, whole months merged (the branch's days kept), at most
  160 days / 12 MB a night: the ~315-day year = 2 nights, resumable from the branch's own truth. Same layout as the cloud store
  (<YYYY-MM>.ofp OFP2 + index.json), so the cloud needs nothing new: `python tools/of_backfill.py --restore-only`.
- Proof: sha256 per file inside (engine/ofpack) + a per-month "pcsig" in index.json (the PC's status_sign key). The cloud's
  restore drops a month whose signature (pinned key) or sha256/size does not match. The cloud's push keeps the PC's months.
- A refused push (no saved GitHub sign-in) sets needs_signin: the nightly tries stop until `--signin`; `status` says so.
- Risk the owner decides on: the repo is PUBLIC (summaries are market data only) and the first GitHub account was suspended
  for automated pushes from the PC; this is one small push a night to a data branch. LE_OF_GITPUSH=0 or `--off` stops it.
Tests: `python -X utf8 -m tests.test_of_gitpush` (fake remote, throwaway key).
