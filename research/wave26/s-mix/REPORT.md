# ATLAS plus the gap opening-range rule on the five accounts (s-mix, 12-26)

**Answer: no. Keep ATLAS alone.** None of 7 ways to add the gap rule passed. It helps in the two markets where it earned (2021-25 and Jan-Jun 2026), adds nothing in
Jul-Dec 2026, and the best way loses about 0.2 more accounts in both 2026 halves. Nothing live changes. All of it is simulated on past days, with costs and the MFFU rules in.

## The seven ways, 6 months, five accounts from the saved 12-23 state
Each cell: net $ (payouts to him minus the price of lost accounts) / chance of a first payout / accounts lost of 5.
| Way | 2021-25 | Jan-Jun 2026 | Jul-Dec 2026 |
|---|---|---|---|
| **ATLAS alone** | **-$9 / 30% / 4.30** | **$15,519 / 99% / 0.89** | **$6,163 / 90% / 1.10** |
| M1 both on all five, 2 trades a day together | $198 / 38% / 4.32 | $17,874 / 99% / 1.09 | $5,988 / 90% / 1.30 |
| M2 same, gap rule always 1 micro | $190 / 39% / 4.31 | $17,841 / 99% / 1.09 | $6,090 / 90% / 1.30 |
| M3 gap rule on top of the 2 a day | $197 / 38% / 4.35 | $17,696 / 98% / 1.14 | $5,397 / 89% / 1.43 |
| M4 in turns, day by day | $92 / 38% / 3.23 | $5,901 / 92% / 1.06 | $1,229 / 71% / 1.40 |
| M5 only on days ATLAS has not traded yet | $46 / 34% / 4.37 | $15,556 / 98% / 1.11 | $5,738 / 88% / 1.36 |
| M6 split: gap rule alone on two 25Ks | $46 / 32% / 3.30 | $11,156 / 99% / 0.63 | $4,490 / 90% / 1.29 |
| M7 gap rule alone on all five | $292 / 55% / 1.31 | $603 / 56% / 0.82 | $183 / 34% / 1.57 |

The rule written first asked for more $, no worse payout odds and no more lost accounts in ALL three markets. M1 and M2, the best two, miss on $ in Jul-Dec
and on lost accounts in both 2026 halves. Five fresh accounts at $0 say the same (M1: +$211 / +$2,290 / -$115; M2: +$203 / +$2,270 / +$1).

## How sure is that?
- **History redrawn 100 times** (the days themselves, not just their order). M2 beat ATLAS alone in 95 of 100 redraws of 2021-25, 76 of Jan-Jun and 62 of Jul-Dec. Needed: 95 in each.
  The middle gain is +$218 / +$1,748 / +$327, but the bad end is -$2,700 and -$2,400 in the two 2026 halves.
- **Edge taken out** (the gap rule's average set to zero): M1's gain disappears (+$2 / -$353 / -$370). So the gain in the first two markets does come from the rule's edge, not from extra coin flips.
- **Turns are the worst idea.** Every ATLAS day given away cost far more than the gap rule brought: -$9,618 and -$4,935 in 2026.

## Why it does not add more
- **One micro is too big for a 25K.** The middle stop was 77 points in 2021-25 but 121 to 129 points in 2026, about $250 a micro.
  In M6 the two 25K accounts took only 20% and 16% of the gap trades in Jan-Jun, and 8% and 3% in Jul-Dec. The rest were too big, or the account was already gone.
- **The gap rule earned almost nothing in Jul-Dec 2026:** 0.03R a trade on 40 trades, against 0.24R on 45 in Jan-Jun and 0.15R on 367 before.

## One lead, and one idea that failed
- **Lead:** in a 2021-25 market, where ATLAS makes about nothing, the gap rule alone had better payout odds (55% against 30%) and lost far fewer accounts (1.3 against 4.3).
  It is not proof: $292 in 6 months is small, and it beat ATLAS in only 82 of 100 redraws.
- **Tried after seeing that (M8):** trade the gap rule only while ATLAS's own last 20 signals add up to a loss. +$77 / -$577 / -$321. No: ATLAS's short bad spells in a good market are followed by its winners.

## Limits
- The 2026 halves are the months ATLAS was chosen on, so their $ flatter it. The gap rule stands on 85 trades in 2026.
- No lost account is bought again. The start state is the 12-23 one. Oct 14 to 25 is left out because ATLAS has no data there.
- The gap rule was sized by the bot's own ATLAS functions; it has no sizing of its own. Both pay $2 a micro on top of their stored costs.

Proof: plan 258c737f, pushed before any run. The gap rule matches s-redteam's totals ($13,242 and $6,518); ATLAS alone matches x-team's 6-month numbers within $1; sizes are identical to the bot's.
Run: `python3 -X utf8 research/wave26/s-mix/mix.py main` (6 minutes), `redraw M2 M7` (10), `after` (2). Test: `tests/test_w26_s_mix.py`.
