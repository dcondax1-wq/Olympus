# night-1215-datapull: why the cloud's bars stopped at 12-11, and the fix

## What was wrong (proven on the ntfy topic, Mon 12-14)
| When (ET) | What happened |
|---|---|
| 20:49 | The nightly runner asked the PC for bars since 12-11 (request 86c7c60bce) and waited 9 min. |
| 20:58 | No answer (the PC was asleep), the run went on with bars to 12-11: "no grading or improvement". |
| 22:03 | The PC woke up and answered that same request: 3 days, 12-11 .. 12-15, 155 KB. |
| 01:03 | That answer's file expires on ntfy (3 h). Nothing in the cloud looks again before then. |

Two more reasons the repo stays old even on good nights: the runner job parks `data/*.csv` (never commits them), so only the
lead's hand commits moved the repo (0fb898c1 on 12-14); and an answer already on the topic whose file had expired made the pull
stop with "not usable" (exit 1) instead of asking again.

## Fixed tonight
| What | Result |
|---|---|
| Bars caught up | I pulled the PC's 22:03 answer at 22:29 ET: NQ/ES 1m + 5m (+15m/1h/1d) now to **Mon 12-14** close, append-only, same March (H27) basis (12-11 close 26,620 -> 12-14 open 26,747, weekend gap). Commit 9618ac93. |
| `tools/bars_fresh.py` (new) | One answer: how many CME sessions behind the cloud's NQ_1m / NQ_5m / ES_5m are. Weekends + Christmas / New Year's Day skipped (engine/cme_calendar). Stale = more than 1 session behind. |
| `data_pull.py --catchup` (new) | The retry / backfill run. Bars current = asks nothing. Else: uses an answer on the topic; waits for an unanswered ask of ours (< 3 h old) instead of posting another; else ONE ask from the newest day in data/ (so every missed night is in it). Safe to run several times a night. |
| `data_pull.py --latest` | Same open-ask reuse; an expired answer on the topic = ask again (was exit 1, nothing imported). |
| `data_pull.py --commit-data` (new) | Commits only NQ/ES/context files whose old rows are unchanged (rows added at the end). A roll back-adjust or a changed `data/*_rolls.json` is REFUSED for the lead (Dec->Mar roll anchored at NQH27 stays a hand decision). Never pushes. |
| Alarm (hourly watch) | `tools/claude_watch.py` shows ONE warn line `data:bars` "Cloud NQ/ES bars end Fri Dec 11, over 1 session old ..." when stale. The words name only the day the bars end, so it pushes once per stale spell (and once more as "Fixed"), not hourly. On the pre-fix data at Tue 18:00 ET it fires; Tue morning or Mon night it does not (1 behind is normal until the 20:47 pull). |
| Runner jobs (research/runner/JOBS.md) | nightly-learning: `--commit-data` after the pull, ship carries it. hub-keeper: `--catchup` first (picks up a late answer before building hubs). New section `data-catchup`. |
| Status file | `--nightly` / `--catchup` write `fresh` {last_day, need, behind, stale} into data/pull_status.json and print `ALARM: ...` when stale. |

## For the lead (not done by me: helpers don't create triggers or land)
1. Land the branch (data commit 9618ac93 first if the graders should see 12-14 tonight).
2. After landing, create the runner trigger(s) for `data-catchup` (same prompt shape as the others, into the runner session):
   `CRON_TZ=America/New_York 23 23 * * 1-5`, `CRON_TZ=America/New_York 23 1 * * 2-6`, `CRON_TZ=America/New_York 23 12 * * 6`.
   A run with current bars is one command and a one-line reply.

## Tests
- New `tests.test_datapull_catchup` 52/52 (sessions + Christmas, stale threshold, open-ask reuse, expired answer re-ask, catchup
  asks nothing when current, commit_data append-only / roll refused / rolls.json refused / context rewrite skipped, watch line
  pushes once + "Fixed"). Registered in run_area `pc` and `oracle`.
- `run_area pc --only pull_robust,datapull_catchup,datafeed,datapipe`: 173/173. `oracle --only claude_watch,datapull_catchup,feed_archive`: 228/228.
  `nq --only dec_roll,roll_dec_audit,data_health,nt_roll_guard`: 99/99.
- smoke 10/11: `test_atlas_deep` 16/17 is red on the untouched base commit a0e7a3bd too (ATLAS eval sizer check), not from this branch.

## Risks
- Every data commit on `pc` is a non-site path: the PC's auto-update restarts the bot once (outside 01:50-16:00 ET, flat only),
  the same as the lead's hand data commits today. If that matters, add the price files to autoupdate's no-restart list (bot code:
  lead's call; I did not touch it).
- If the PC ever has local edits to data/NQ_*.csv, a cloud data commit blocks its update with an alert (existing rule).
- The catch-up only works while the PC is on: if it sleeps through 01:50 ET, the ask expires and the next night re-asks from the
  newest day in data/ (up to 60 days back), so nothing is lost, only late.
- No bot, live config, live_model or sizing file touched. Nothing under tools/web_public/ touched.
