# WORKLIST: the next 25 jobs, ranked by $ (find-money helper, 2026-12-02 ~13:00 ET)

> **OLD: 25 jobs ranked on Dec 2. Do not follow these steps now.** What is live or paused now: the first hard rule in `CLAUDE.md`, then `STATE.md`.

The queue for the next teams. Source: a walk of every money event of Dec 2 -> Dec 23 through the real code (scratch simulations
of engine/funded_life, payout_autopilot, combo50k.atlas_qty, rapid.RapidAtlas, multi_account, account_cli, cme_calendar) and
docs/ACCOUNT_RULES.md. Size: S = under 2 h, M = half a day, L = a day or more. Jobs already owned today by other helpers
(hand-moved stops, remote update, payout card / pass protocol / NT reconcile, P&L pages, data health, news, test speed,
privacy, Market Brain hubs) are left out.

Done today on branches (lead merges): `find-money-rapidpass` (a Rapid eval now trades on to MFFU's 30% best-day pass line
instead of sitting idle at +$1,500), `find-money-passtext` (the 50K "EVAL PASSED" push points to the one-tap Start page, not
a command line, and warns about MFFU's one-Builder-funded line).

| # | Job | Why ($ / risk) | Size |
|---|---|---|---|
| 1 | A 3rd Rapid slot (`rapid3`): engine/rapid SLOTS, live.py acct_r/acct_rb attrs, keepalive PRIORITY, lifecycle, payout_autopilot, go, live_guard (~140 "rapid2" spots) | The Dec 3 buy of 2 Rapid EOD 25Ks: with today's Rapid in slot 1 the 2nd new one is refused ("both Rapid slots are taken"): $97.20 idle, forfeited after 7 days of no trade. Until done: buy ONE Rapid on Dec 3 | L |
| 2 | Ask MFFU support (docs/MFFU_SUPPORT_ASKS.md) before the 50K passes: "one Builder sim funded per user" (50K guide) vs 1 x 50K + 2 x 25K (limits article) | 50K is $921 from passing, ATLAS 25K is funded: under the strict reading the 50K pass cannot be activated = the biggest payout line ($2,000 requests) blocked | S |
| 3 | Funded-cap budget at purchase: MFFU allows 5 sim funded in all. ATLAS 25K + 50K + 25K #2 + Rapid #1 = 4 once they pass; 2 more Rapids = 6 | One passed eval could not be activated ($97.20 + its pass wasted). account_cli only checks the per-plan cap; add the total to the add note + the buy gate | S |
| 4 | Combo (ATLAS on the 50K / 25K #2, data/combo_50k.json keyed by Name) does not follow the account to its funded Name (engine/go.to_funded, onboard "Move here (funded)" never touch it) | ATLAS's lane silently OFF on the funded 50K / 25K #2 (research funded factor 1.0): slower payouts. Carry the switch over with the owner's yes, or one line asking | S |
| 5 | Rapid "to pass" everywhere (board, brief, alert_bus, phone) ignores the 30% best-day line: show max($1,500, best day / 30%) - profit | The owner sees "$1,131 to pass" when MFFU may need more; plans buys around a wrong date | S |
| 6 | ATLAS funded payout line in tools/board.py + engine/mffu_view.money_view says "+$1,217 to the $1,000 request" (the $2,100 line) | The owner-approved first payout is at the minimum, $1,350 (+$467 now): Claude and the week review read the wrong date | S |
| 7 | First payout at the minimum for the 25K #2 funded and the 50K funded too (today only ATLAS: account_b.ATLAS_FIRST_AT_MIN) | Owner 2026-11-23 "take it sooner ... so we can buy more accounts": same logic may apply; one Decide card | S |
| 8 | Hand trade on a Rapid eval: alert when a hand close puts the Rapid's day over $427 (30% x $1,500 x 0.95) | One hand day (11-30: +$900 by hand) raises the Rapid's pass line by up to $1,500 (best / 30%) | S |
| 9 | Keep-alive ON for every account incl. the Dec 3 Rapids before Christmas week (STATE: still on the owner's list) | 7 calendar days with no trade = account closed, sim profit forfeited; Dec 24 half day + Dec 25 + Jan 1 closed squeeze it | S |
| 10 | Holiday payout timing: one line in the payout alert on Dec 23-24 / Dec 30-31 ("request before 12:00 ET; MFFU pays in 6-12 business hours") | ATLAS's first payout is due around then; a request on Dec 24 afternoon lands after Dec 28 | S |
| 11 | Re-check CME's Dec 24 / Dec 31 / Jan 1 hours when CME publishes (~Dec 10; engine/cme_calendar says "not yet CME-confirmed") | A wrong halt time = a position held into a halt or a missed flat | S |
| 12 | Dec 10 roll: if LE_Feed has not verified 2 equal shadow days by Dec 9 18:00, one push "click tools\bat\ROLL.bat tonight" (check roll_auto's fallback reaches the phone) | No orders on the right contract Dec 10 = a lost day on 4 accounts | S |
| 13 | Rapid funded daily payouts are recorded by hand (TRADE_HOME -> P) every day: detect the payout from NinjaTrader's cash drop and ask once to confirm | A missed record = the $250-since-the-last rule and the buffer wrong = a refused request or a payout under the buffer | M |
| 14 | MFFU rules re-check before the Dec 3 buy (last full check 2026-11-26, the doc says re-check after 7 days) | A changed Rapid price / rule at purchase | S |
| 15 | The update gate stubs the news ban (tools/update_gate.py): add a Rapid funded news-window replay | A news-rule regression on a funded Rapid = a breach (account lost) and the gate says SAME | M |
| 16 | Decide card plan-rapid50k-max2-rebuys (one Rapid EOD 50K, $165, max 2 re-buys) | The research's largest $/month lever (+$5,001 / +$2,282 / -$52 a month, good / mid / bad) waiting since 11-23 | S (owner) |
| 17 | fast-entry: owner said YES 12-01, the switch is PC-local and not applied | Earlier fills on every LIT trade; one PC line or a tracked switch through the update | S |
| 18 | Passed-eval minimum-days trade: a passed 50K whose 1-micro trade loses re-opens "one winner passes" sizing on the passed eval (sizing.eval_lock: profit + cum < target) | Small $, but trades on an eval MFFU already passed; lock at the earlier pass instead | S |
| 19 | 25K #2 pass: lifecycle push says "Send Claude the new account name"; point it to the Start page one tap like the 50K text | The owner never touches code (2026-11-26 rule); the funded 25K starts a day sooner | S |
| 20 | Rapid live path: MFFU does not publish Rapid EOD's sim -> live rule; ask support and add the guard (like the Builder #5 guard) | A surprise live move puts every sim account to sleep | S |
| 21 | Tax pot before ATLAS's first payout (owner's list: brokerage + Treasury fund) | The first real cash lands about Dec 3-8 | S (owner) |
| 22 | BLITZ Sim lane + POSEIDON graduation: wire `engine.blitz_grad decide` to the cloud job | A third earning bot once it passes its gate | M |
| 23 | Order-flow year backfill: finish the nightly harvest (OF research needs the full year) | Research only; unlocks the order-flow edge study | M |
| 24 | Funded 50K payout plan after pass: first request at the minimum ($500 at $2,600) vs the max ($2,000 at $4,100): run the fan on the funded 50K | Weeks of cash timing on the biggest account | S |
| 25 | Inactivity on a PASSED eval while MFFU issues the funded account (Builder: days to weeks): confirm MFFU does not count those days | A just-passed eval closed for inactivity = the pass lost | S |

## The money events walked (real code, realistic numbers; scratch scripts, nothing routed)
1. **50K eval passes (+$921 more).** LIT: engine/sizing.eval_lock -> 0 micros at +$3,000 ("eval passed"); combo ATLAS on the 50K:
   combo50k.atlas_qty -> 0 ("eval target already reached today"); the same on the 25K #2 at +$1,500. Push "EVAL PASSED" (now:
   the Start page tap, branch find-money-passtext). Next day: MFFU issues the funded Name -> engine/new_accounts notices it ->
   onboard offers "Move Zlarior here (funded)" (not armed; START BOT + phrase). Gaps: jobs 2, 4, 18, 19, 25.
2. **ATLAS funded first payout.** funded_life.track with ATLAS's plan (first_at_min): +$1,033 on 12-02 = "building" ($0 above the
   $1,100 buffer); +$1,353 on 12-03 = READY, alert "REQUEST PAYOUT TODAY: ATLAS 25K $253" after 16:10 ET (2 days, 48 h, best day
   <= 50% all met); a single $900 day instead = "consistency" (best day 50% of $1,783), no alert. Floor after the payout = +$100. Gap: job 6.
3. **Rapid EOD 25K eval.** Before today: at +$1,600 with a $700 best day (MFFU line $2,334) both lanes stopped = stuck. Now both trade
   on to $2,343 with the $427 day cap (tests.test_find_money_rapidpass). Funded: daily payouts above $1,100 + $500 kept, first one
   the trading day after the first funded trade, $250 net since the last. Gaps: jobs 5, 8, 13, 20.
4. **Dec 3 buy, 1-2 Rapid EOD 25K.** PC Start page / ADD_ACCOUNT 5 -> engine/account_cli add --plan rapideod25 -> LIT + ATLAS on one
   account (rapid2 slot), DISARMED until START BOT + phrase, keep-alive key rapid2. A 2nd new Rapid is refused (job 1); 5 funded
   in all (job 3).
5. **Roll + holidays.** nt_instrument: MNQ 12-26 to Dec 9, MNQ 03-27 from Dec 10 (open legs keep their own contract). Dec 24: halt
   13:15, last entry 13:00, flat 13:10; Dec 25 + Jan 1 closed; Dec 31 full day. idle_plan: last trade Mon 12-21 -> deadline 12-27,
   sessions left 12-23 + 12-24 (half day). Payout alerts follow the half-day close. Gaps: jobs 9-12.
