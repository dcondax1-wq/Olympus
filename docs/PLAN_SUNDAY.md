# Plan to Sunday 2026-11-29 (owner 2026-11-25 12:45 ET)

> **OLD: a plan for Nov 25-29. Do not follow these steps now.** What is live or paused now: the first hard rule in `CLAUDE.md`, then `STATE.md`.

Owner: "By Sunday I want this perfect ... an easier process ... more trades ... test it other ways ... pillars more 3D, more data, organized. Get a ton of help."

| # | Track | Helper (cloud session) | Today 19:00 ET | By Sunday |
|---|---|---|---|---|
| 1 | Concepts the owner trusts: Quarterly Theory, ICT macros, Silver Bullet, Judas, PO3, SMT, IPDA, OTE, killzones, CBDR, time x price, confluences | day-ictlab | per-concept table: every year, every quarter, rolling walk-forward, MFFU pass %, 2026-only view | any concept that works across views -> owner yes/no card -> paper -> live |
| 2 | More trades (LIT/ATLAS frequency vs edge frontier, ES/MES, second entries) | day-moretrades | frontier table | best config as owner yes/no card |
| 3 | Hands-free PC (no restarts, no code, phone + Telegram commands, reboot recovery, no update block ever) | day-handsfree | audit table + fixes | landed after red team, rehearsed |
| 4 | Pillars + Brain v4 (3D quality, real data per pillar, organized nav, Today strip) | day-pillars4 | shots + tests | published |
| 5 | Order flow (year backfill, depth, OF mill, live room) | day-proedge (landed) | - | first real result ~Nov 26-27 after the owner's line + F5 |
| 6 | Idea mill nightly + setup-progress alerts | landed / day-zeroerr-rt 16:05 | - | running |

Owner's only steps: tonight (after 16:00 ET) the one line in cmd in the bot folder:
`git stash push -m "owner park" -- research/orderflow/results.json && UPDATE.bat`
Optional: NinjaTrader > New > NinjaScript Editor > F5 (order-flow 3 weeks sooner).

Rules kept: paper only for Claude; strategy changes only with proof + owner yes; red team before bot code lands; after-hours landings.

## Status 2026-11-25 18:45 ET
| Track | Status |
|---|---|
| 1 Concepts | DONE x2 rounds: 533 variants, 2 real findings (LIT x 00:00 TDO; ATLAS x Silver Bullet hours). Card atlas-sb-half (ATLAS x0.5 outside SB on Builder evals) waiting for the owner; switch built OFF (day-sbhalf landed). |
| 2 More trades | DONE: 0/26 loosenings pass; keep LIT/ATLAS. |
| 3 Hands-free | LANDED (red team CLEAR): Telegram /status /update /restart /pause /resume, never-block, per-switch Y, ns_sync. Installs with the owner's line. |
| 4 Pillars/Brain v4 | LIVE on the phone. |
| 5 Order flow | LANDED: year backfill fix, depth, OF mill, live room. First result after install (+F5): ~Nov 27-Dec 1. |
| 6 Alerts / idea mill | LANDED: setup-progress pings; nightly idea mill v3. |
Next to Sunday: (a) after the owner's line, verify on the feed: bf block, Telegram commands, setup pings, k7; (b) order-flow backfill over the holiday weekend + first battery look; (c) the owner's yes/no on atlas-sb-half; (d) weekend finder rounds only for real issues.

## BIG NQ-bot queue (owner 2026-11-26: "big stuff for the NQ bot, not small fixes") - reassign each finishing helper here
| Job | Owner of the job | Status |
|---|---|---|
| Optimal eval SIZING POLICY + business planner (12-month plan, tripwires) | big-evalsizer | LANDED 11-26 (2 Decide cards) |
| Sim shadow eval (paper Builder 50K) + buy gate W3/W5 on Money + /today | big-shadow (evalsizer helper) | running |
| DAY-TYPE classifier + learning view (brain/learned.html) | big-regime | LANDED 11-26 |
| LIVE SETUP SCORE (similar past setups -> win rate, $; display only) | big-setupscore (regime helper) | running |
| Direct broker API execution (replace the NT GUI/file bridge) feasibility + paper prototype | big-execution | running |
| BLITZ v2: rebuild the 3rd pillar or retire it with proof | moretrades helper | running |
| Order flow pillar: one-line send (red team #14), LE_TickRec depth, OF mill, learner (LANDED 11-26), live room | proedge + oflearn helpers | running |
| PAYOUT ENGINE (funded payout rules, next payout $/date, policy study; read-only) | big-payout (proedge helper) | running |
| Guard2 risk alarm + noleak + Telegram trade cards / EOD / weekly | guard2 / zeroerr | LANDED 11-26 |
| ATLAS v2 (pullback limits) | atlas2 | REJECTED 11-26 (PF 1.02-1.06 long-run but -26-42% of 2026 $; only lever = cheaper real fills) |
| NEXT: multi-account ALLOCATION optimizer (which signal goes to which of the 4 accounts, correlated EV, rules) | - | queued |
| NEXT: news-event volatility playbook (CPI/NFP/FOMC, defined risk, MFFU news rules per plan) | - | queued |
| NEXT: LIT v2 learning from live (journal + OF + day type -> nightly suggestions, owner-gated) | - | queued |
