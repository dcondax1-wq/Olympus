# MFFU support asks (updated 2026-12-02, WORKLIST #2 / #20 / #25; first version night-payday 2026-11-23)

Send this ONE message to MFFU support (help center chat or email). **Send it before the Builder 50K passes ($921 to go)**: question 1
decides whether the biggest payout line ($2,000 requests) can be activated at all. It has no account ids and no names. When they
answer, paste the answer to Claude: it updates docs/ACCOUNT_RULES.md, research/lit/mffu_rules.json and the code listed below.
Until then the bot takes the safe side (see "What the bot does now"). Rules checked again 2026-12-02: docs/MFFU_RULES_RECHECK_2026-12-02.md.

## Copy-paste message

> Hi, a few quick questions about account limits before my evaluations pass:
>
> 1. I have one Builder 25K Sim Funded account. If my Builder 50K evaluation passes, can I activate the Builder 50K Sim Funded account while keeping the 25K? The Builder 50K guide says "Only one Sim Funded account may be active per user at any time on the Builder Plan", but the account limits article says Builder 25K: max 2 and Builder 50K: max 1. And if my second Builder 25K evaluation passes, can I hold two Builder 25K Sim Funded accounts at once?
> 2. Is the limit of 5 active Sim-Funded accounts one total across ALL plans (Builder and Rapid EOD together)? Does an evaluation that has passed but is not yet upgraded count toward it? If I am at 5, does a newly passed evaluation wait until a slot frees up, or is it lost?
> 3. Rapid EOD: your Rapid EOD pages say the Live transition follows standard Rapid ($10,000 net in one day, or the Risk Management Team). Is there any payout count or total-profit level at which a Rapid EOD Sim Funded account is moved to Live? Can I decline or delay an invitation from the Risk Management Team?
> 4. Inactivity: after an evaluation passes and while I wait for the Sim Funded account, do those days count toward the 7-day inactivity rule? Is the passed evaluation safe if I place no trade until the funded account is active?
> 5. If I request a payout after the 4:10 PM ET close, or on December 24 or 31 after the early close, when is it processed?
>
> Thank you!

## What the bot does now (until MFFU answers)
| # | Question | Safe side the bot takes | Where |
|---|---|---|---|
| 1 | One Builder funded vs 1 x 50K + 2 x 25K | nothing automatic: every PASSED push names the conflict; the owner checks with MFFU before activating the 50K | engine/eval_life.passed_payload, engine/lifecycle.funded_steps (branch e1-pass25) |
| 2 | 5 funded in all | counted at every purchase: account_cli add note + the buy gate line "MFFU funded cap: X funded + Y evals = N of 5 if all pass" | engine/account_cli.funded_cap_note, engine/buy_gate.cap_block (branch e1-fundedcap) |
| 3 | Rapid EOD live path | MFFU's own Rapid EOD pages now state it (= plain Rapid, checked 2026-12-02). The guard, like the Builder #5 guard: a funded Rapid day at **$6,000+** = ONE alert at once (any hour) quoting MFFU's rule + a STOP row on the phone card "STOP adding trades today ... LIVE at $10,000". Warn only: the bot's own sizing (20 micros on a 25K) stays far below; the owner's hand trades are what could reach it. fleet_mgr also warns at $6,500 paid in all on one Rapid (the risk team's example ~$7,000) | engine/payout_autopilot.rapid / alerts / block (branch e1-asks), engine/fleet_mgr.RAPID_LIVE_WARN |
| 4 | Inactivity while a passed eval waits | MFFU's eval-to-funded article: a review "typically in less than 24 hours", then "insta-upgrade ... via your dashboard": the wait is about a day, far under 7. Upgrade the same day the pass email comes; keep-alive stays on for every other account | docs/MFFU_RULES_RECHECK_2026-12-02.md note 4 |
| 5 | After-close / holiday requests | the push comes after the close; Dec 23-24 / Dec 30-31 add "request before 12:00 ET; MFFU pays in 6-12 business hours (weekdays, not holidays)" | engine/payout_autopilot.holiday_note (branch e1-holiday) |

## Answered since the first version
- Rapid EOD first payout: 24 h after the first trade (MFFU's Payout Policy Overview, confirmed 2026-11-26; engine/rapid.payout_advice).
- Payout button: "left menu Payouts" (MFFU dashboard article); the button's own name is still not published.

## Not asked (on purpose)
- An automatic entry block at a $6,000 Rapid day (the bot would stop routing new entries on that Rapid for the day): changes what
  the live bot trades, so it is the owner's yes, not a helper's. Today the warning + the STOP row are enough (the bot's size cannot
  reach $10,000 in a day on 20 micros without a 250-point move in its favour).
- Cloud VM: ask only before running NinjaTrader on a cloud VM (docs/PC_OFF_PLAN.md section 4).
- Inactivity keep-alive: not asked, by the owner's choice (2026-11-20, research/lit/mffu_rules.json inactivity.ask_support).
