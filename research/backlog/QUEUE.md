# Proposed queue: top 20 (for the lead and the owner to review; nothing here is approved yet)

Order = value x urgency, with dependencies respected. Rule kept: **none of the top 5 touches live trading**. 'Cloud-only' = runs in a
cloud session or on the site files and needs nothing from the owner. Ids point into `research/backlog/BACKLOG.json`.

| # | Id | P | Item | Helper type | Cloud-only, nothing from owner? | Touches live? | First concrete step |
|---|---|---|---|---|---|---|---|
| 1 | ASC-097 | P0 | Revive the nightly refresh (CRONOS): runs from a Claude scheduled task or the PC, publishes to the site | Sonnet builder (cloud) + the lead for the scheduled task | YES | no | In a cloud worktree with data, run `python -X utf8 -m tools.cronos --group nightly --out <scratch>/pub` and list which tasks fail; then propose the scheduled task (fresh session, nightly 23:07 ET) that runs it and the site publish step. |
| 2 | ASC-088 | P0 | Freshness SLA for every dataset and published JSON, with alarms | Haiku / Sonnet mechanical | YES | no | Write tools/freshness.py: fetch every JSON in the cronos registry + apps-list from the live site, print age vs SLA; today it must list fates, pantheon, prometheus, tree, archive, colosseum, brain/learn, kalshi/k8, nq/strategies. |
| 3 | ASC-068 | P1 | Dec 10 roll verification: first sessions on the new contract checked end to end | Sonnet builder (cloud) | YES | no | Write tools/roll_report.py using last week's pulled day bundle as a fixture (contract on orders, merge_basis offset, twin vs live parity); schedule one run for Fri Dec 11 18:00 ET. |
| 4 | ASC-072 | P0 | Jarvis 'what are the agents doing' answers carry the date and refuse stale lists | Haiku mechanical (site) | YES | no | In tools/web_public/jarvis/skills3.js make the agents answer require an asof (add 'asof' to agents-now.json and people.json); answer 'no live agent list; last known <date>' when older than 24 h; extend the jarvis skills test. |
| 5 | ASC-099 | P0 | Publish the real nq/strategies.json (or hide the Strategies page) - SAMPLE since 12-01 | Sonnet builder (site) | YES | no | Run tools/build_strats.py against today's pillars-data.json + a PC post fixture, compare with strategies_core.js's expected shape, then add it to the nightly refresh so nq/strategies.json ships with sample:false. |
| 6 | ASC-124 | P0 | Pre-private secrets / PII scan of the full git history | Opus (security, careful, masked output) | YES | no | On a full clone: `git log -p --all` scanned with the patterns of tests/test_repo_secrets plus full-length account-id and email patterns kept in a local file; write a masked research/ops/history_scan.md. |
| 7 | ASC-098 | P0 | Expiry on every published number: grey 'as of' after its SLA | Sonnet builder (site) | YES | no | Create tools/web_public/olympus/asof.js + olympus/sla.json (from tools/cronos/registry.py); wire it first on Fates, Pantheon and the Brain 'learned' sheet. |
| 8 | ASC-001 | P0 | One money truth file: realized payouts / open account profit / projections / eval spend | Opus builder (cloud + site) | YES | no | Write the truth.json schema (realized / open / spent / projections, each with source + asof) and tools/money/truth_build.py reading expenses.csv, payouts.csv and a PC post fixture; add the numbers-audit test. |
| 9 | ASC-002 | P0 | Backfill the eval expense ledger with every purchase since 2026-10-18 | Haiku mechanical + one owner card | no: Confirm the drafted purchase list (dates, prices, any resets) in one Decide card. | no | Draft research/business/expenses_draft.csv from STATE / board events (every account bought, owner's prices) and post one Decide card 'confirm these purchases'. |
| 10 | ASC-123 | P0 | Make the home repo private (verified PUBLIC today) and sign the PC in | The lead + two owner steps | no: Flip the repo to private on github.com, then run GITHUB_SIGNIN.bat at the PC once. | no | Land day-privaterepo-rt after history_scan; then the owner flips the repo to private and runs GITHUB_SIGNIN.bat at the PC when flat; Claude checks the next PC update receipt. |
| 11 | ASC-184 | P0 | One real-money line on Home: paid / spent / net / open (from the money truth) | Sonnet (site) | YES | no | Add the Home card 'Paid $0 · Spent $X · Net · Open (sim)' reading money/truth.json with a fixture test; greys when truth.json is stale. |
| 12 | ASC-031 | P1 | Re-run the money studies on data through Dec 4 (the Oct-Nov drought included) | Opus researcher (cloud); includes ASC-087 books refresh as step 1 | YES | no | Rebuild the factory books with numba (ASC-087), then re-run the payodds A/B scripts and tools/money/fleet_plan.py on data through Dec 4; write old-vs-new tables in research/handoff/<date>/fresh/REPORT.md. |
| 13 | ASC-024 | P0 | Bayesian edge tracker per strategy (live + forward trades, backtest prior) | Opus researcher (cloud) | YES | no | Prototype research/kit/bayes.py on LIT and ATLAS 2021-26 backtest trades; measure detection delay on held-out 2025-like vs 2026-like sequences before publishing edge_post.json. |
| 14 | ASC-006 | P1 | ATLAS first payout $1,350 vs $1,600: one decision card with MC evidence | Sonnet + owner decision | no: Yes/no: first ATLAS payout at $1,350 or $1,600. | no | Re-run the payodds payout-schedule part on fresh data for $1,350 vs $1,600 (EV, p(blow while waiting), cash timing) and post the card. |
| 15 | ASC-115 | P1 | STATE.md compaction: keep it under 20 KB automatically (older dated sections to STATE_HISTORY) | Haiku mechanical | YES | no | Write tools/state_compact.py --dry-run listing the dated sections older than 7 days it would move to docs/STATE_HISTORY.md; then the budget test (< 20 KB). |
| 16 | ASC-034 | P1 | Promote the 12-07 quant harness to research/kit with tests (sim, DSR, Holm, placebo, bootstrap) | Sonnet builder (cloud) | YES | no | Copy research/handoff/2026-12-07/quant/harness.py into research/kit/ (bars, sim, stats) with hand-computed fill tests (stop-before-target, gap-through, 1-tick slip). |
| 17 | ASC-027 | P1 | One shared eval-path Monte Carlo engine (block bootstrap, live sizing, real rules) | Opus builder (cloud) | YES | no | Build research/kit/mc.py on the kit and make it reproduce the 12-07 payodds table within 2 points (golden test) before any page switches to it. |
| 18 | ASC-032 | P1 | Experiment registry (JSONL): every experiment as a structured row | Sonnet builder (cloud) | YES | no | Write research/registry/SCHEMA.md + check.py and make tools/factory/run.py append one row per run; backfill comes next (ASC-033). |
| 19 | ASC-008 | P1 | Fleet correlated exposure: $ lost if every open position hits its stop at once | Sonnet builder (PC reporting, read-only) + light red-team | no: PC-side, lands via the update gate | no | Add the cx block (sum of open stop $ vs fleet room) to engine/risk_alarm.py from the bars/open-trade block; fixture test with 3 open trades; lands through the update gate. |
| 20 | ASC-100 | P1 | Root-cause the 08:30-08:45 ET FEED STALE flapping (LE_BarFeed late 1-minute bars) | Opus investigator + red-team; owner yes before landing | no: Yes to the fix (live data path); F5 in NinjaScript if the .cs changes. | YES (owner yes + red-team) | From the 12-07 thought log / nt_log, build the 08:25-09:00 timeline (NT bar close vs file write vs bot read) and name the cause; no change before the owner's yes. |

## Dependencies inside the queue

- ASC-099 needs ASC-097 (all earlier in the queue)
- ASC-098 needs ASC-088 (all earlier in the queue)
- ASC-123 needs ASC-124 (all earlier in the queue)
- ASC-184 needs ASC-001, ASC-002 (all earlier in the queue)
- ASC-031 needs ASC-087 (outside the queue: ASC-087, done as step 1 of the same helper job)
- ASC-024 needs ASC-031 (all earlier in the queue)
- ASC-006 needs ASC-031 (all earlier in the queue)
- ASC-027 needs ASC-034 (all earlier in the queue)

## Suggested waves (at most 2-3 helpers at once, owner rule 2026-11-15)

1. **Wave 1 (today / tomorrow, cloud-only):** #1-#5 (freshness and honesty fixes; #3 must be ready before the Dec 10 roll's first sessions).
2. **Wave 2 (this week):** #6-#11 (security scan, expiry chips, money truth). Owner steps in this wave: confirm purchases (#9), flip the repo private + sign-in (#10).
3. **Wave 3 (next week):** #12-#18 (fresh re-run, Bayesian edge, payout card, STATE compaction, research kit, MC engine, registry).
4. **Wave 4:** #19-#20 (PC-side; #20 touches live and waits for the owner's yes and a red-team).

Why these first: the audit found numbers shown as current that are weeks old (CRONOS not running, Strategies SAMPLE, undated agent list),
a public repo, and no honest money total; those are principle violations and cheap to fix. Then the regime risk (the business's biggest
risk) gets a measurement (fresh data -> Bayesian edge -> shared MC). Graphics work waits until the world contract (ASC-165) exists, so
new visuals are bound to real data from the start.
