# s-allfive: the five accounts are about one and a half bets, not five

Research only. Trading is off; nothing here changes a bot, a size or an account. Plan written first (`PREREG.md`, amendment 1 before the counted run).
Money = owner's payout share minus the eval price of accounts lost, over 6 months, from the last PC report's balances. Costs are in.
These are simulations of past market days, not forecasts: Jan-Jun 2026 is the period the bots were picked on, so its $ are flattering.

## 1. How often they lose together (today's split)
| | 2021-25 | Jan-Jun 2026 | Jul-Dec 21 2026 |
|---|---|---|---|
| Days with a trade | 936 | 102 | 91 |
| Days with a loss on 3 or more accounts | 549 (59%) | 37 (36%) | 45 (49%) |
| Days with a loss on all five | 117 (13%) | 13 (13%) | 9 (10%) |
| Worst single day at full plan size | -$2,986 | -$2,171 | -$1,917 |
| Counts as this many separate bets | 1.5 | 1.4 | 1.6 |

The two Rapids are the same bet (1.00). The 50K and the 25K #2 are the same bet (0.99). The Rapids move with the funded ATLAS (0.80 to 0.85).
Only LIT against ATLAS is a real second bet (-0.03 to 0.16).

## 2. Chance of losing accounts in 6 months (today's split, 800 paths a period)
| | 2021-25 | Jan-Jun 2026 | Jul-Dec 2026 |
|---|---|---|---|
| Accounts lost of 5, average | 4.5 | 1.1 | 2.7 |
| Two or more lost inside one month | 98% | 28% | 65% |
| Three or more inside one month | 81% | 9% | 34% |
| ... if the five were truly separate | 60% | 2% | 13% |
| At least one payout | 22% | 98% | 83% |

Same average number lost either way: being one bet does not lose more accounts, it loses them **at the same time**.
2021-25 is hard on LIT (5-minute replay, weaker than the live 1-minute bot), so read 98% as "a bad market takes nearly all of them", not as a forecast.

## 3. Eight ways to split them
$ over 6 months, then accounts lost, then chance of two or more lost in one month.
| split | 2021-25 | Jan-Jun 2026 | Jul-Dec 2026 |
|---|---|---|---|
| **Today** | $133, 4.5, 98% | $16,446, 1.1, 28% | $6,669, 2.7, 65% |
| LIT + ATLAS on all five | $160, 4.8, 99% | $19,135, 1.1, 29% | $9,603, 2.6, 63% |
| One strategy per account | $188, 4.4, 97% | $15,884, 1.2, 32% | $5,675, 2.4, 56% |
| Rapids take turns | $100, 4.3, 94% | $14,610, 0.9, 18% | $4,332, 2.2, 51% |
| ATLAS members split up | $132, 4.3, 96% | $13,330, 1.2, 22% | $4,334, 2.4, 55% |
| Half size | $260, 3.7, 89% | $14,897, 0.4, 4% | $5,445, 1.8, 40% |
| 30% of the room instead of 40% | $173, 4.3, 96% | $17,820, 0.8, 17% | $7,113, 2.4, 59% |
| One after another | $136, 4.3, 93% | $16,089, 1.1, 23% | $6,144, 2.4, 54% |

By the written rule only **30% of the room** wins (more $ in all three, no more double losses, Holm p 0.0014 over 7).
LIT + ATLAS on all five has the same p but fails the rule: more double losses in two periods.

## 4. Attack on the winner (AFTER THE FACT)
That p-value only covers simulation noise: it asks "would other shuffles agree", not "would another market agree". So the history itself was redrawn 60 times (`redraw.py`):
| 30% against today's 40% | 2021-25 | Jan-Jun 2026 | Jul-Dec 2026 |
|---|---|---|---|
| Extra $ in 6 months (middle 90%) | +$12 (-$158 to +$207) | +$815 (-$213 to +$1,978) | +$457 (-$177 to +$1,311) |
| Histories where it made no extra $ | 42% | 13% | 23% |
| Accounts lost | 0.22 fewer | 0.27 fewer | 0.33 fewer |
| Histories where it did not lose fewer | 5% | 3% | 7% |

- **The extra money is not proven. Fewer lost accounts, for about the same money, is the part that holds.**
- Not a knife edge: 20%, 25%, 30% and 35% all sit close together, and smaller loses fewer accounts every time (`attack.json`).
- With entries 4 ticks worse, 30% still leads in 2026 but not in 2021-25 ($60 against $83).
- Half size lost fewer accounts in every one of the 60 histories of every period (0.7 to 0.9 fewer), but made about $1,500 to $2,000 less in 2026.
- LIT + ATLAS on all five made about $3,000 more in 2026 but $46 less in 2021-25 with more accounts lost: it is a bigger bet on 2026 staying 2026.
- Splitting the accounts apart (turns, members split) cost $1,900 to $2,800 per 6 months in 2026. Safer in timing, too expensive.
- A fleet-wide "skip when 1 contract risks over 30%" at today's 40% showed no gain here (`always1.json`). That does **not** settle the open card
  `atlas-funded-skip-30`: that one is narrower and was tested on the bot's real size code.

## 5. If the whole fleet stops after 5 payouts
Then today's split is worth about $71 / $4,993 / $3,026 instead of $133 / $16,446 / $6,669 and 30% about $100 / $5,094 / $3,117.
This is a stress case, not the rule as we read it: `docs/ACCOUNT_RULES.md` has the 5-payout step per Builder account (we stop after 4) and not on Rapids.
But any one account going live puts all the others to sleep, so an early live move would cost far more than any split gains.

## 6. The same idea on the bot's real size code (part 2, `PREREG2.md`, `realsize.py`)
The two Builder evals, ATLAS only, $2 slippage a contract, 2,000 paths, 63 sessions. Out of 100 tries: passed / lost or stuck.
| | Jan-Jun 2026 | Jul-Dec 2026 | 2021-25 |
|---|---|---|---|
| 50K, today | 94.5 / 3.5 | 87.8 / 5.8 | 25.4 / 56.0 |
| 50K, 30% room share | 95.5 / 1.7 | 87.4 / 5.2 | 23.7 / 48.6 |
| 50K, skip when 1 contract is over 30% | 95.5 / 2.1 | 86.9 / 4.1 | 25.0 / 56.8 |
| 25K #2, today | 36.4 / 63.0 | 32.4 / 66.3 | 6.3 / 92.2 |
| 25K #2, 30% room share | 36.4 / 63.0 | 32.4 / 66.3 | 6.3 / 92.2 |
| 25K #2, skip when 1 contract is over 30% | 49.5 / 49.1 | 29.2 / 60.1 | 5.2 / 93.8 |

**0 of 10 versions win.** The nearest: a 30% room share on the 50K. It loses fewer accounts in all three markets, but passes 1.7 fewer in 100 in
2021-25 (the limit set beforehand was 1) and is slower in January (40.9 against 43.1 passes in 100 by session 18, Jan-Jun market).
On the 25K #2 the room share does nothing at all: with its little room left the bot is already at its 1-contract minimum. No size rule rescues that account:
it is lost or stuck in 49 to 94 of 100 tries under every version.

## Answer
Keep today's split and today's size. Count the five accounts as one and a half bets. The simplified test liked 30% of the room; the real size code does
not confirm it for the evals. No yes / no for the owner comes out of this lane.

## What this cannot tell
LIT before 2026 is a 5-minute replay. The ban on opposite positions across accounts, news windows and slippage past 1 tick are not modelled. Open losses are assumed
(a loser's full loss, half a stop for winners). Lost accounts are not bought again. An account whose room is too small for 10 signals in a row counts as lost.
The $ assume the 50K can be funded next to the ATLAS 25K; MFFU's own pages disagree on that (`docs/ACCOUNT_RULES.md`, open conflict).
Size is a simplified version of the live rule. The first run (before amendment 1) was void: it could not lose accounts.

Part 2 is ATLAS only and counts path noise only.

Files: `five.py` -> `results.json`, `attack.py`, `redraw.py`, `always1.py`, `realsize.py`. Test: `tests/test_w26_s_allfive.py`.
