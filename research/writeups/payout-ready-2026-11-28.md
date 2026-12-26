---
title: First payout, account by account: what MFFU needs, how far away, and when
family: money
date: 2026-11-28
status: finding - read-only, one dashboard date fix shipped
summary: WATCH (no new lever). ATLAS 25K funded needs $1,350 profit for its first payout and had $401 on Nov 28, so $949 to go then: about Dec 28 at $50 a session, the full $1,000 ask about Jan 19. Zlarior 50K still needs +$3,523 to pass its eval. For you: no December payout rush; consistency is not what blocks ATLAS, the buffer is, and the only lever left is trading days (about 3 a week, no idle week).
---
# First payout, account by account (2026-11-28, day-payoutready)

The lead's question: "really think about how trading is going to make money". The PC's funded tracker shows ATLAS 25K funded with
best day $514 > cycle profit $401 and status "consistency". So, for each account: exactly what MFFU needs for the first payout, how
far away that is, the earliest realistic date, and whether the bot can help. READ-ONLY research + one dashboard fix. No live
setting touched.

Rules: `research/lit/mffu_rules.json` (re-read 2026-11-26), `engine/funded_life.PLANS`, `engine/rapid.PLANS`.
Positions: the PC's post of Nov 27 15:45 ET. Study: `research/payout/results.json` (600 paths, 12 months, the live request habit).

| Account (stage) | First payout needs | Now | To go | Realistic date |
|---|---|---|---|---|
| **ATLAS 25K funded** | profit >= **$1,350** ($1,100 buffer + $250 min), 2 traded days in the cycle, best day <= 50% of the cycle, 48 h after the first trade | +$401, 2 days, best $514, 48 h done | **$949** (the plan's full $1,000 ask: $1,699, at a balance of $27,100) | at its own pace ($50 a session over 8 sessions): about **Dec 28**, full ask about Jan 19. Payout study (2026-like): first payout after a median 23 funded sessions = **about Dec 21**. 25% mix: no payout in 12 months 63% of the time |
| Zlarior 50K (eval) | pass first: **+$3,000** (1 day min, no consistency rule in the Builder eval). Then funded: profit >= $2,600 ($2,100 + $500), 2 days, 50%, 48 h | -$523 | $3,523 to pass, then $2,600 | study, after funding: median 29 sessions (2026-like), 57 (25% mix). Not before February |
| Zlarior 25K #2 (eval) | pass: +$1,500. Then as ATLAS funded ($1,350, 2 days, 50%, 48 h) | +$19 | $1,481 to pass, then $1,350 | study (25K LIT + ATLAS): median 17 funded sessions after the pass |
| Rapid EOD 25K (eval) | pass: +$1,500 with best day <= 30% of the profit and >= 4 traded days. Funded: profit >= $1,600 ($1,100 buffer + $500 min), 24 h after the first trade, daily payouts, 90%, no consistency rule, then $250 net since the last | +$280, best $304, 1 traded day | $1,220 + 3 more traded days to pass, then $1,600 | no Rapid study row yet |

**Consistency is not what blocks ATLAS now: the buffer is.** At $1,350 of profit the $514 best day is 38% (under 50%). The 50% rule
only bites if one new day is bigger than half of the cycle's total by the time the buffer is reached.

The PC tracker's status "consistency" comes from `engine/funded_life` status order: consistency before building. It is shown on
no page and pushed only once the account is above the buffer. A cosmetic label; worth a one-line fix in the next bot landing
(status "building" while above_buffer < pay_min).

## Can the bot help without hurting?

| Lever | Tested | Result (owner's rule: both 2026 halves better, 2021-25 not worse) |
|---|---|---|
| Consistency-aware size (a day pays <= 50% of the cycle target) | `funded-path.md`, `atlas-edge-2026-10-30b.md` F5, `payout-policy.md` | ATLAS 25K -$5 / +$20 a month, Zlarior 50K -$76 / -$11, noise in the funded round: **rejected** (built OFF: `lit_sizing.funded.cons_aware`) |
| Funded day take-profit (no new entry once the day is +$300 / $400 / $500 / $750) | `atlas-edge-2026-10-30b.md` F7 | noise (+$4 a month): rejected |
| Request habit (asap / half / max / max + cushion / cycle-timed) | `research/payout/results.json` | today's "max" kept (25K ATLAS: +$0 in the 25% mix) |
| The winner cap that IS live (funded: a winner <= one max request, $1,000) | lit-funded-sizing / atlas-funded | already the consistency lever that pays |

So no new card. The money lever left is trading days: ATLAS funded at about 3 trades a week, with no idle week (the 7-day rule).

## Fixed on the dashboard (cloud)

`nq/payready.js` (Board + Trading "Payout readiness"): the date was "Mon, Dec 7 (5 trading days at $201 a day, the last 2 days'
pace)". That pace came from 2 end-of-day points, and ATLAS trades on about half the sessions. Now:
- the pace is **$ per session since the account's start** (>= 5 sessions), so "about Mon, Dec 28 (19 sessions at $50 a session)"
- under 5 sessions, the payout study's estimate
- CME holidays (Nov 26, Dec 25, Jan 1) are never counted as sessions

`tests/test_payready.py` 18/18. The goals page (`nqgoals.js`) already used the study's "about Dec 18-31".
