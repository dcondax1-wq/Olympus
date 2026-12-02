# Privacy findings: the git HISTORY (h8-privacy, 2026-12-02)

The public repo `dcondax1-wq/olympus` was swept: the tracked tree on `pc` AND every text blob of all 6,234 commits on all 382 remote
branches (`of-days` included; there is no `of-store` branch on the remote). No secret value is written here, only its kind, the file
and the commits. The tree is clean now (gates: `tests/test_privacy_sweep.py`, seconds, every landing; `tests/test_repo_secrets.py`,
the slow audit). History cannot be cleaned without rewriting it (not done: the owner decides); making the repo private is the fix.

## Summary
| Kind | In the tree today | In history | Action |
|---|---|---|---|
| API keys / tokens (GitHub, OpenAI / Anthropic, Slack, AWS, Google, Netlify, ntfy, Telegram, JWT, Bearer, Cloudflare, Pushover, private keys) | only obvious test fakes | none real (5 `sk-` hits are web-page URL slugs in research notes; the rest are test fakes) | **no rotation needed** |
| Webhook URLs (Discord, Slack, Telegram bot URL), the private ntfy alert topic | none | none | none |
| The owner's real name + 2 personal emails in **git commit metadata** (author / committer) | n/a | ~300 commits, 2026-10-16 .. 2026-11-07, reachable from every branch | make private (or rewrite history) |
| The owner's full name in files (a `C:\Users\<name>\` folder in logs / notes) | none (cut 2026-11-14) | 7 files, table below | make private |
| The owner's first name in a file | none (a test literal replaced today by the git-name canaries) | 1 test + the 7 files above (the Cities game's Greek character of the same name is not about the owner) | make private |
| Real MFFU account ids (full) | none (cut to the last 4 digits on 2026-11-18) | 3 id strings (the 2 real accounts, one written two ways), 25 files, 2026-10-24 .. 2026-11-20 | make private (an id is no login, but it names the account) |
| Real-looking MFFU ids in tests | none (3 replaced by obvious fakes today) | 12 made-up strings, test files only | none |
| The PC's Tailscale IP / the Jarvis tailnet name | none (cut 2026-11-18) | `README.md`; `docs/JARVIS_OLD_LOOK.md` | make private (they only answer devices logged in to the tailnet) |
| Personal webmail addresses | placeholders only | placeholders only (`bob@...` in a docstring) | none |
| Phone numbers | public business numbers only (agency lead lists) | the same + a business call list (`research/handoff/2026-11-23/MONDAY_CALLS.md`), the IRS free-help number | none (none is the owner's) |
| GitHub handles `demetrades2000-coder` (old account; also the start of the owner's gmail) and `dcondax1-wq` | yes, in URLs / docs (57 and ~130 files) | same | reported only: they are the public account names the code needs |

## History table
Every file that ever held one; First / Last = the oldest / newest commit that added or changed a matching line (Last is usually the
commit that removed it).

| Path | Kind | First | Last | Branches holding the first commit |
|---|---|---|---|---|
| `docs/CLAUDE_REFERENCE.md` | MFFU account id (real) | 39b639612 2026-10-29 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `engine/account_rename.py` | MFFU account id (real) | ffa76f571 2026-10-27 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `engine/new_accounts.py` | MFFU account id (real) | 39b639612 2026-10-29 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `research/handoff/2026-10-25/a5_logs/test_nt_outgoing.txt` | MFFU account id (real) | 737a25a30 2026-10-25 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `research/handoff/2026-10-26/MORNING_REPORT.md` | MFFU account id (real) | d562adc45 2026-10-26 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `research/writeups/INDEX.md` | MFFU account id (real) | bda0731b9 2026-10-26 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/writeups/atlas-funded.md` | MFFU account id (real) | bda0731b9 2026-10-26 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `tests/fixtures/argus/home_real.json` | MFFU account id (real) | 7f0409254 2026-11-04 | 984787c47 2026-11-20 | 382 of 382 (incl. pc, of-days) |
| `tests/shots_start.py` | MFFU account id (real) | 041878f9e 2026-10-26 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_account_b_local.py` | MFFU account id (real) | 30a11466c 2026-10-26 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_account_c.py` | MFFU account id (real) | 39b639612 2026-10-29 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_account_rename.py` | MFFU account id (real) | ffa76f571 2026-10-27 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_acctb_not_placed.py` | MFFU account id (real) | c0bdcff67 2026-10-27 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_autorun.py` | MFFU account id (real) | 30a11466c 2026-10-26 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_board.py` | MFFU account id (real) | 4f4e8c6ae 2026-11-17 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_eval_fix.py` | MFFU account id (real) | 82005254b 2026-10-28 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_eval_recount.py` | MFFU account id (real) | a13ed369e 2026-10-30 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_fresh_start.py` | MFFU account id (real) | c8f326574 2026-11-04 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_live_publish.py` | MFFU account id (real) | 0d4b37746 2026-11-18 | 1b71de029 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_money_goal.py` | MFFU account id (real) | 9a6d6566a 2026-10-26 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_new_accounts.py` | MFFU account id (real) | 39b639612 2026-10-29 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_nt_outgoing.py` | MFFU account id (real) | a458fead7 2026-10-24 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tools/web_public/archive/index.json` | MFFU account id (real) | ec252833d 2026-11-10 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `tools/web_public/athena/library.json` | MFFU account id (real) | 9efefdf20 2026-11-04 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `tools/web_public/ergasterion/queue.json` | MFFU account id (real) | 9e34782a3 2026-11-10 | 58e8ecc51 2026-11-11 | 382 of 382 (incl. pc, of-days) |
| `tests/fixtures/argus/home_real.json` | MFFU account id (real-looking, tests only) | 7f0409254 2026-11-04 | 984787c47 2026-11-20 | 382 of 382 (incl. pc, of-days) |
| `tests/test_account_c.py` | MFFU account id (real-looking, tests only) | 39b639612 2026-10-29 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_account_rename.py` | MFFU account id (real-looking, tests only) | ffa76f571 2026-10-27 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_board.py` | MFFU account id (real-looking, tests only) | 4f4e8c6ae 2026-11-17 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_chaos_live.py` | MFFU account id (real-looking, tests only) | 9f3779976 2026-11-24 | 9f3779976 2026-11-24 | 194 of 382 (incl. pc, of-days) |
| `tests/test_datapipe.py` | MFFU account id (real-looking, tests only) | 4062a2b0a 2026-11-18 | faf729ef1 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_eval_fix.py` | MFFU account id (real-looking, tests only) | 82005254b 2026-10-28 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_fresh_start.py` | MFFU account id (real-looking, tests only) | c8f326574 2026-11-04 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_moneyaudit_bot.py` | MFFU account id (real-looking, tests only) | c144b129f 2026-11-27 | 232079785 2026-11-27 | 79 of 382 (incl. pc) |
| `tests/test_new_accounts.py` | MFFU account id (real-looking, tests only) | 39b639612 2026-10-29 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `tests/test_nt_truth.py` | MFFU account id (real-looking, tests only) | 7c11cb678 2026-12-01 | 7c11cb678 2026-12-01 | 30 of 382 (incl. pc) |
| `tests/test_rapid25.py` | MFFU account id (real-looking, tests only) | 5a39cda24 2026-11-18 | b9c56e8c9 2026-11-20 | 382 of 382 (incl. pc, of-days) |
| `tests/test_rapid_arm.py` | MFFU account id (real-looking, tests only) | 50a9105d0 2026-11-21 | 90d253c39 2026-11-21 | 347 of 382 (incl. pc, of-days) |
| `tests/test_redteam2_live.py` | MFFU account id (real-looking, tests only) | 99550d31e 2026-11-20 | 984787c47 2026-11-20 | 359 of 382 (incl. pc, of-days) |
| `tests/test_trade_alerts.py` | MFFU account id (real-looking, tests only) | 1a85f42a9 2026-11-20 | 0dadb7a21 2026-11-20 | 364 of 382 (incl. pc, of-days) |
| `README.md` | Tailscale IP | fdaea889e 2026-10-16 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| `docs/JARVIS_OLD_LOOK.md` | Windows user folder (owner's name) | ca4ade5dc 2026-11-01 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `docs/QA_2026-11-03.md` | Windows user folder (owner's name) | 6153588e9 2026-11-03 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/DATA_AUDIT.md` | Windows user folder (owner's name) | fdaea889e 2026-10-16 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/ATM_PINE_NOTES.md` | Windows user folder (owner's name) | d007e5921 2026-10-16 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/RISK_run_log.txt` | Windows user folder (owner's name) | d007e5921 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/RISK_run_log2.txt` | Windows user folder (owner's name) | d007e5921 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `study_ict_results_5y_continuous.txt` | Windows user folder (owner's name) | fdaea889e 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `docs/JARVIS_OLD_LOOK.md` | owner's full name | ca4ade5dc 2026-11-01 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/DATA_AUDIT.md` | owner's full name | fdaea889e 2026-10-16 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/ATM_PINE_NOTES.md` | owner's full name | d007e5921 2026-10-16 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/RISK_run_log.txt` | owner's full name | d007e5921 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/RISK_run_log2.txt` | owner's full name | d007e5921 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/rule_log.json` | owner's full name | 056860f00 2026-10-23 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `study_ict_results_5y_continuous.txt` | owner's full name | fdaea889e 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `docs/JARVIS_OLD_LOOK.md` | owner's first name | ca4ade5dc 2026-11-01 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/DATA_AUDIT.md` | owner's first name | fdaea889e 2026-10-16 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/ATM_PINE_NOTES.md` | owner's first name | d007e5921 2026-10-16 | e1ad498b0 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/RISK_run_log.txt` | owner's first name | d007e5921 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/RISK_run_log2.txt` | owner's first name | d007e5921 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `research/lab/rule_log.json` | owner's first name | 056860f00 2026-10-23 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `study_ict_results_5y_continuous.txt` | owner's first name | fdaea889e 2026-10-16 | 136d2c17f 2026-11-14 | 382 of 382 (incl. pc, of-days) |
| `tests/test_kalshi_publish.py` | owner's first name | c830aa163 2026-11-01 | c830aa163 2026-11-01 | 382 of 382 (incl. pc, of-days) |
| `tools/people_build.py` | first name = a Greek character name in the Cities game | 6ea785c68 2026-11-11 | 6ea785c68 2026-11-11 | 382 of 382 (incl. pc, of-days) |
| `tools/web_public/cities/hellas-names.js` | first name = a Greek character name in the Cities game | 7f3c84cfe 2026-11-11 | 7f3c84cfe 2026-11-11 | 382 of 382 (incl. pc, of-days) |
| `tools/web_public/cities/people-talk.js` | first name = a Greek character name in the Cities game | c725f2745 2026-11-11 | c725f2745 2026-11-11 | 382 of 382 (incl. pc, of-days) |
| `docs/JARVIS_OLD_LOOK.md` | tailnet name | ca4ade5dc 2026-11-01 | 4e977e346 2026-11-18 | 382 of 382 (incl. pc, of-days) |
| (git metadata) | owner's full name + 2 personal emails as commit author / committer | fdaea889e 2026-10-16 | d31a4581e 2026-11-07 | all |

## What making the repo private must cover
1. **`dcondax1-wq/olympus` itself**: Settings, General, Danger zone, Change visibility, Private. This hides every branch at once (all
   382: `pc`, `of-days`, `control`, `main`, the helper branches), the tags and the commit metadata.
2. **Forks**: check Insights, Forks. A public fork keeps its own copy of the history and stays public when the parent goes private;
   ask its owner to delete it (or GitHub support).
3. **GitHub Pages**: the phone site is another repo (`dcondax1-wq.github.io/jarvis`), built through `tools/site_privacy.scrub`; making
   `olympus` private does not touch it. Check `olympus` has no Pages site of its own (Settings, Pages) before switching.
4. **Actions logs and artifacts**: on a public repo anyone can read the 7 workflows' run logs. GitHub masks the stored secrets
   (`TG_TOKEN`, `DISCORD_WEBHOOK`, `LE_NTFY_TOPIC`, `LE_VAPID_PRIVATE`, `LE_PUSH_SUBS*`, `DASH_DEPLOY_KEY`), not values derived from
   them. Private hides the logs; delete old runs if a value was ever printed. Private repos get limited free Actions minutes (2,000 /
   month on the free plan): check that the schedules (`cronos`, `cloud-monitor`, `pc-watch`) fit.
5. **The PC's auto-update** pulls from this repo (`update_source.json`, `docs/AUTO_UPDATE.md`): a private repo needs a read token or
   deploy key on the PC first, or the PC stops updating.
6. **The old account** `demetrades2000-coder` (`nq-liquidity-engine`, `kalshi-feed`, `nq-dashboard`) may still hold the same history:
   delete those repos or make them private too.
7. **Caches**: commit pages already fetched by crawlers / search engines can linger for a while after the switch.

## Rotate?
No live key, token or webhook was ever committed (tree and history), so nothing has to be rotated because of the repo. The MFFU account
ids and the PC's Tailscale address are not credentials; the PC can get a new Tailscale address by re-adding the device, if wanted.
