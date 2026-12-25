# x-team RESULT (2026-12-24 ET; plan in PREREG.md, pushed before the first variant run)

**Answer: NO change. Keep all accounts on the same ATLAS trade.** Taking turns cuts January's odds by 36% to 82%. Benching the weak account
brings in smaller payouts in every period, but it is NOT worse on every line: net of replacing lost accounts, C200 and C300 match or beat A in January, and beat it
over 6 months in the 2021-25 market. That net does not charge for a benched account, which never trades again. Charge it like a lost one (post-hoc) and A is ahead everywhere.
**C200 passed the rule I fixed beforehand; I overruled it to NO with a check made after the run.**

2,000 runs each, same paths, ATLAS only, the bot's own size functions, fees + $2 slippage a contract, his balances of 12-23. All percentages are "in 100".

## January (18 sessions, Jan 5-29)
Odds = at least one payout or pass. $ = average that reaches him. Net = $ minus the price of replacing each lost account.

| Variant | 2026 Jan-Jun: odds / $ / net / lose 2+ | 2026 Jul-Dec | 2021-25 |
|---|---|---|---|
| **A all together (now)** | **57.5** / $148 / $103 / 6.8 | **44.2** / $58 / $11 / 10.4 | **11.2** / $22 / -$64 / 29.4 |
| B1 turns, one account a trade | 19.4 / $23 / -$10 / 1.2 | 13.2 / $3 / -$23 / 0.2 | 2.0 / $3 / -$39 / 0.9 |
| B2 turns, two teams | 34.6 / $44 / $9 / 1.9 | 28.5 / $26 / -$13 / 2.6 | 5.6 / $9 / -$45 / 6.4 |
| C200 bench under $200 of room | 57.0 / $146 / $103 / 4.2 | 44.0 / $57 / $15 / 3.8 | 11.0 / $21 / -$48 / 16.8 |
| C300 bench under $300 | 55.4 / $137 / $135 / 0.1 | 43.3 / $56 / $55 / 0.0 | 10.3 / $19 / $17 / 0.0 |
| C500 bench under $500 | 49.5 / $97 / $97 / 0.0 | 42.4 / $41 / $41 / 0.0 | 7.8 / $11 / $11 / 0.0 |

## 6 months (126 sessions, no re-buys): $ to him, then net of lost accounts
| Variant | 2026 Jan-Jun | 2026 Jul-Dec | 2021-25 |
|---|---|---|---|
| **A** | $15,818 / $15,760 | $5,564 / $5,490 | $287 / -$69 |
| B1 | $1,745 / $1,696 | $281 / $224 | $109 / -$70 |
| B2 | $4,096 / $4,041 | $1,200 / $1,128 | $115 / -$103 |
| C200 | $15,419 / $15,372 | $5,455 / $5,401 | $248 / $114 |
| C300 | $13,620 / $13,616 | $4,878 / $4,876 | $194 / $185 |
| C500 | $9,264 / $9,264 | $3,580 / $3,580 | $98 / $98 |

These are comparisons, not forecasts: they repeat the best months of a price history the strategy was chosen on.

## Why the card is NO although C200 passed my rule on paper
By the letter of the rule fixed beforehand, C200 is the pick (odds tie with A, fewer 2+ losses) and clears every check in H2 and 2021-25. I still say no, because
the rule had a hole: it did not count a benched account as gone. A benched account's room cannot recover, since it takes no trades. Checked **after** the run
(`check.py`, post-hoc): count "parked for good" as out of play and the result flips.

| Chance 2+ accounts are out of play by Jan 29 (lost or parked) | 2026 Jan-Jun | 2026 Jul-Dec | 2021-25 |
|---|---|---|---|
| A | **6.8** | **10.4** | **29.4** |
| C200 | 10.8 | 16.4 | 44.5 |
| C300 | 22.0 | 25.8 | 60.8 |

**Net when a parked account is charged its replacement price like a lost one (post-hoc, from `check_18.json` / `check_126.json`):**

| Variant | January: 2026 Jan-Jun / Jul-Dec / 2021-25 | 6 months: 2026 Jan-Jun / Jul-Dec / 2021-25 |
|---|---|---|
| A | $103 / $11 / -$64 | $15,760 / $5,490 / -$69 |
| C200 | $98 / $5 / -$91 | $15,315 / $5,333 / -$140 |
| C300 | $56 / -$35 / -$145 | $13,451 / $4,683 / -$204 |

C300 also benches the 25K #2 on day one ($273 of room) and throws away its 21.5 / 16.7 in 100 pass chance (2.2 in the 2021-25 market).

## MFFU rules
| Variant | Written rules | In the recommendation? |
|---|---|---|
| A together | copy trading allowed across all account types; never opposite sides | yes |
| B turns | fair-play, copy-trading and hedging pages (read 12-24) say **nothing** on rotating trades between your own accounts | **no: not clearly allowed** (it loses anyway) |
| C bench | no rule makes an account trade every signal; the 7-day rule still needs a keep-alive trade | allowed, not worth it |

## Card text (one yes / no)
> **Should the weakest account sit out so they don't all lose together? My answer: NO.** All together gives a 44 to 58 in 100 chance of a payout or a pass in
> January if the market is like 2026 (11 in 100 if it is like 2021-25). Sitting out does save money on replacing lost accounts: under a $300 limit January nets
> $135 / $55 / $17 against $103 / $11 / -$64 now (2026 Jan-Jun / Jul-Dec / 2021-25). Still NO: that saving leaves out that a benched account never comes back, and over
> 6 months it nets $614 to $2,143 less in a 2026-like market ($254 more in a 2021-25-like one).
> **Know this before you decide:** the $200 limit passed the test rule I wrote beforehand. I overruled it with a check made after the run: count benched accounts as
> gone and all together comes out ahead in every period. NO = keep it as it is.

Taking turns is not on the card: its payouts are $12 to $125 smaller in January, and MFFU's rules do not clearly allow it.

## Can the numbers be trusted?
- **Gate passed before any variant ran:** all 20 numbers of `live_odds.json` match (Builders and ATLAS funded exact at 2,000 runs; the Rapid rows exact at 1,000,
  the count they were made with). The first try was off on one cell (50K 2021-25 lost 17.4 vs 17.2): 4 runs lost the *new funded* account after a pass, which
  live_odds does not count. The gate now stops at the pass too; the tolerance was not touched.
- **FOUND: the Rapid odds on the Goals page are not from the bot's function.** `live_odds.json` took them from the older s-jan-start table (22.5% of the room, no
  slippage). With the real `RapidAtlas.size` and $2 slippage: Rapid **4.4 / 1.9** (page 9.0 / 0.8), Rapid #2 **1.2 / 0.3** (page 5.5 / 0.7), 2026-like / 2021-25-like.
- The tables above also apply the bot's one-ATLAS-trade-at-a-time rule (118 of 1,316 raw trades overlap). It moves the 2026 odds from 47.8 to 47.3.
- **Limits.** 112 and 79 real trades stand behind the two 2026 columns, so real uncertainty is far wider than the simulation's. B1 at 6 months in 2021-25 has better
  odds (59.6 vs 41.1) because accounts trade less and live longer, but the same net. Not modelled: news bans on funded Rapids, keep-alive trades, LIT coming back.

## My calls
1. Turn order funded, 50K, Rapid, Rapid #2, 25K #2; teams {funded, Rapid} / {50K, 25K #2, Rapid #2}. 2. "Lost" includes stuck too low to trade. 3. No re-buys.
4. Overruled my own rule's YES for C200, for the reason above. 5. Did not edit files outside this folder.

For the captain, line for `docs/TESTED_AND_REJECTED.md`: `- 2026-12-24 Five accounts on one ATLAS trade: turns (1 account / 2 teams) or bench under $200 / $300 / $500 of room
(research/quant/x-team/, PREREG 1d9188a2, real size functions, January odds of a payout or pass 26H1 / 26H2 / 2021-25): together 57.5 / 44.2 / 11.2; turns 19.4 / 13.2 / 2.0
and 34.6 / 28.5 / 5.6; bench $200 57.0 / 44.0 / 11.0, passed the pre-set rule, overruled post-hoc: payouts lower
in all 3, more accounts out of play, net behind once parked accounts are priced. Rejected.`

Files: `run.py` (gate + variants, about 6 minutes), `results.json`, `check.py` (post-hoc), `check_18.json`, `check_126.json`.
