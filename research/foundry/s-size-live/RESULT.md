# s-size-live RESULT (2026-12-24 ~17:20 ET, plan in PREREG.md, committed before the run)

**Answer: a 30% limit.** Keep the approved 20% target, still take 1 contract when it is a little too big, but SKIP the trade when 1 contract
would risk more than 30% of the room (today: more than $164 of $546, a stop wider than about 80 points). Needs the owner's yes: live sizing.

2,000 runs each, the real bot size function, fees + $2 slippage a contract, from his real balance (+$429, $546 room). $ = to him after MFFU's 80% split.

| To Jan 29 (18 sessions) | 2026 Jan-Jun like | 2026 Jul-Dec like | 2021-25 like |
|---|---|---|---|
| **Today's code** first payout / account lost | 55 / 8 in 100 | 26 / 10 | 9 / 32 |
| **30% limit** | 53 / 0 | 22 / 0 | 9 / 5 |
| 40% limit | 54 / 2 | 23 / 1 | 9 / 19 |
| 20% limit (what the 12-23 test assumed) | 44 / 0 | 12 / 0 | 8 / 0 |

| 6 months (126 sessions) | 2026 Jan-Jun | 2026 Jul-Dec | 2021-25 | average |
|---|---|---|---|---|
| Today's code: $ minus $63 per lost account | $2,198 | $995 | $61 | **$1,085** |
| 30% limit | $2,257 | $903 | $42 | **$1,067** |
| 40% limit | $2,228 | $925 | $45 | $1,066 |
| 20% limit | $2,166 | $748 | $51 | $988 |

- By the rule fixed beforehand: today's code and the 40% limit are out (they lose the account in more than 15 of 100 January runs in the
  2021-25 market); the 30% limit beats the 20% limit by 8%.
- **Honest limits.** It costs about $3 a month on average against today's code; what it buys is not losing the only account that can pay in
  January. Over 6 months in a 2021-25 market the account still dies in 81 of 100 runs (today's code 81, 20% limit 48): no size fixes a
  market where ATLAS has no edge. News days, the 7-day rule and the wait for a replacement are not modelled. Same price history as before.
- **Correction to the 12-23 card (atlas-funded-room-02).** Its "account lost 7% -> 0% in January" is only true if too-big trades are
  skipped. The live code never skipped them, so the real figure today is 8-32 in 100, not 0. The gap was known in one line of STATE
  ("live still takes at least 1 micro on wide stops") but its cost was never worked out. New rule: a sizing card needs the real bot
  function and the test to agree trade by trade before it is called done.

## Part 2: the Builder evals had the same gap (~18:35 ET, `evals.py`, a measurement, no variants)

Live rule for ATLAS on the 50K and the 25K #2: half of min(one-winner size, 40% of room), never below 1 contract, plus the owner's
"last bullet" (1 contract while its stop-out fits 80% of the room), stuck under $200 of room. The s-jan-start table skipped every trade over
20% of the room and sized tight stops bigger than the bot does. By Jan 31, ATLAS only, $2 slippage, 2,000 runs, per 100:

| | On the page this afternoon | Real function: pass | Real function: lost or stuck |
|---|---|---|---|
| Builder 50K | 48 / 21 | **36 / 6** | 2 / 17 |
| Builder 25K #2 | 7 / 3 | **19 / 2** | 64 / 85 |
| ATLAS funded, first payout (as coded) | 31 / 8 | **39 / 9** | 11 / 32 |

(First number 2026-like, second 2021-25-like. The Rapids' rule already skips, so 9 / 1 stands.) `live_odds.json` now feeds the Goals page.
The 25K #2 ($274 of room) most likely ends too low to trade in January whichever market comes. s-size, s-jan and s-jan-start used the same
test sizing: read their absolute odds with care; their A/B comparisons share the flaw on both sides.
