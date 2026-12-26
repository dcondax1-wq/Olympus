# The eval business as math (lane s-prop, 12-26)

> **Captain's correction (s-cap, 12-26).** The $ below charge 1 tick a fill. The bot's measured entries cost about 4 to 8 ticks more (s-fillcost), and at that cost **a market like 2021-25 loses money on both plans**:
> the 50K gives back $1.06 to $0.72 per $1 of fees (not $1.61), the 25K $0.60 to $0.38 (not $0.83). With a quarter of 2026: 50K $4.83 to $3.63, 25K $3.23 to $2.29. Same account model, `research/wave26/s-cap/prop_fills.py`. "No change to the sizes" is not affected.

**All simulated.** Real tested ATLAS / LIT trades, costs in, his real prices, the bot's real sizes, 50,000 one-year paths per cell. Nothing live changed.

## Short answer
| Question | Answer |
|---|---|
| Which plan | **Builder 50K** (LIT + ATLAS): **$1.61 back per $1 of fees** if the market is like 2021-25, $6.53 if a quarter of it is like 2026 |
| 25K Builder | $0.83 back per $1 in year one like 2021-25 (**loses**), $4.22 with a quarter of 2026. It needs a better market than 2021-25 |
| Change the sizes? | **No.** 100 flat and room-share size pairs tried per plan: none clearly beats the bot on what he really runs |
| When to give up on an eval | **Don't, while it can still trade.** Under $200 of room the bot cannot trade a Builder eval: that one is over |
| When to ask for the payout | **As soon as MFFU allows it.** Waiting for the maximum every time costs $1 to $3 a month in a 2021-25 market |
| How many accounts | The 50K first. In a 2021-25 market each extra 25K costs about $4 a month; with a quarter of 2026 each adds about $63 |
| Together or in turns | **Together.** Turns made less money at every edge level tested; they only cut the cash needed |
| When to stop buying | 25K: after about **13 dead in a row** (~$820; 5 to 28 depending on the starting guess). 50K: no hard stop, but recheck the strategy at 20 (~$1,840) |

**No yes / no card.** Nothing here earns a change.

## The table he can use (bot's sizes, first year, one account always running, rebuy when it dies)
"Like 2021-25" = the edge as tested then. "+10 / 25 / 50% 2026" = that share of the weeks come from 2026. No one knows which one is next.

| Plan (price, trades) | | Worse than 2021-25* | No edge | Like 2021-25 | +10% 2026 | +25% 2026 | +50% 2026 |
|---|---|---|---|---|---|---|---|
| **Builder 50K** ($91.80, LIT + ATLAS) | $ back per $1 | 0.57 | 0.95 | **1.61** | 3.01 | 6.53 | 16.39 |
| | $ a month | -39 | -4 | **41** | 120 | 265 | 552 |
| | losing years | 73% | 64% | 53% | 37% | 18% | 3% |
| Builder 50K (ATLAS only) | $ back per $1 | 0.46 | 0.79 | 1.52 | 2.73 | 5.94 | 16.10 |
| | $ a month | -25 | -9 | 18 | 55 | 135 | 326 |
| **Builder 25K** ($63, ATLAS) | $ back per $1 | 0.28 | 0.47 | **0.83** | 1.70 | 4.22 | 12.16 |
| | $ a month | -28 | -18 | **-5** | 17 | 62 | 154 |
| | losing years | 86% | 80% | 73% | 57% | 34% | 8% |
| Rapid 25K ($97.20, ATLAS) | $ back per $1 | 0.27 | 0.51 | 1.01 | 1.63 | 3.55 | 12.74 |
| | $ a month | -23 | -14 | 0 | 14 | 50 | 177 |
| | losing years | 95% | 92% | 87% | 83% | 75% | 54% |
| Rapid 50K ($165, ATLAS; never bought) | $ back per $1 | 0.50 | 0.86 | 1.63 | 2.84 | 6.49 | 24.28 |
| | $ a month | -39 | -10 | 37 | 93 | 224 | 653 |
| | losing years | 89% | 84% | 77% | 69% | 57% | 33% |

*2021-25 with $5 a micro worse fills.
All of 2026 alone gives $1,197 a month on the 50K and $345 on the 25K. **Do not plan on it:** the strategies were chosen with 2026 in view.
Rapid's average comes from a few big years. In the typical year it loses, even with a quarter of 2026.

**What one eval does**

| | Passes | Ever pays | Kept after its price | Cash to have ready (9 years in 10 need less) |
|---|---|---|---|---|
| Builder 50K, like 2021-25 | 35% | 7% | $107 | $1,102 |
| Builder 50K, +25% 2026 | 52% | 20% | $747 | $826 |
| Builder 25K, like 2021-25 | 29% | 7% | $16 | $504 |
| Builder 25K, +25% 2026 | 51% | 25% | $332 | $378 |

First payout, when year one has one: about 120 sessions on the 50K and 145 on the 25K in a 2021-25 market (92 and 124 with a quarter of 2026). It arrives inside year one 48% / 29% of the time (83% / 68%).

**Year one is the hard part.** The fees come first and the payouts later. Like 2021-25, the 50K makes about $45 a month in year one and about $70 over five years. The 25K goes from about -$5 to about +$8.

**Edge needed to break even in year one (ATLAS trades only):** 50K 0.014R a trade, 25K 0.061R, Rapid 25K 0.047R, Rapid 50K 0.006R. ATLAS made 0.054R in 2021-25, so the 25K just misses.

## The perfect plan (optimal stopping)
A solver picked the best size, wait, give-up and payout from every account state. Over ten years its own number agrees with the exact replay: 50K $326 against $337, 25K $103 against $110, Rapid 25K $282 against $271 a month.

| First year, $ a month | Bot today | Perfect play, knowing the market in advance |
|---|---|---|
| 50K like 2021-25 | 41 | 61 |
| 50K +25% 2026 | 265 | 295 |
| 25K like 2021-25 | -5 | 7 |
| 25K +25% 2026 | 62 | 87 |

So the most there is to gain is $12 to $30 a month, and only by knowing the market. Solved for 2021-25, the 50K plan makes **less** in 2026 (Jan-Jun $1,039 against $1,701; Jul-Dec $570 against $823). Solved for a quarter of 2026, it makes less in 2021-25 ($33 against $41). On Rapid the solved play loses $29 a month over five years in a 2021-25 market, where the bot makes $8. **Rejected on every plan.**

## Give up?
| 50K, LIT + ATLAS, $ a month against now | Like 2021-25 | +25% 2026 |
|---|---|---|
| Quit under 20% of the room | -2 | +12 |
| Quit under 30% | -9 | +18 |
| Quit under 50% | **-36** | +12 |
| Quit after 40 sessions | -6 | -5 |

An eval already paid for is a free ticket. Worth from here, like 2021-25 / +25% 2026, bot's sizes:

| 50K eval: profit so far | $300 of room left | $500 | $1,000 | $2,000 |
|---|---|---|---|---|
| -$1,000 | $22 / $182 | $60 / $348 | $100 / $563 | |
| $0 | $32 / $223 | $72 / $414 | $140 / $668 | $206 / $898 |
| +$1,000 | | | $200 / $833 | $284 / $1,082 |
| +$2,000 | | | | $412 / $1,339 |

A new 50K eval is worth $206 / $898 before its $91.80.
25K eval: $250 of room is worth $12 to $24 like 2021-25; under $200 it is worth nothing because the bot cannot trade it.

## How many accounts
| | Like 2021-25 | +10% 2026 | +25% 2026 | Cash to have ready (2021-25) |
|---|---|---|---|---|
| 50K alone | $43 a month | $123 | $270 | $1,102 |
| 50K + one 25K | $39 | $142 | $333 | $1,577 |
| 50K + two 25K | $35 | $161 | $396 | $2,052 |
| 50K + three 25K | $31 | $180 | $458 | $2,522 |

Two 25Ks on ATLAS, +25% 2026: together $126 a month, a month apart $118, in turns $36. The 25K cash need falls from $756 to $441 with turns.
More accounts add almost no safety: they take the same ATLAS trades and lose on the same days.

## When to stop buying
Each dead eval makes "no edge" more likely. My starting guess (a guess, not a result): 20% worse than 2021-25, 20% no edge, 20% like 2021-25, 40% some of 2026.

| Dead in a row with no payout | 50K: next one worth, after its price | 25K | How often plain bad luck does this (2021-25 edge), 50K / 25K |
|---|---|---|---|
| 5 | $147 | $38 | 70% / 66% |
| 10 | $88 | $10 | 48% / 44% |
| 14 | $63 | **$0** | 36% / 32% |
| 20 | $40 | -$9 | 23% / 20% |
| 30 | $20 | -$17 | 11% / 9% |

A losing streak of 5 to 10 is normal and proves nothing.
The guess matters: with four other guesses, gloomy to hopeful, the 25K stop moves between 5 and 28 dead in a row and the 50K stop is never before 35. Treat 13 as a rough mark.

## Tested and turned down
- **Flat $500 a trade in the eval, $300 funded, on a 50K.** With ATLAS alone it looks good ($49 against $19 a month, 82% of 300 reshuffled 2021-25 histories better). With LIT + ATLAS, what the 50K runs, it is a coin flip (50%) and makes less in Jan-Jun 2026 ($1,566 against $1,701). Loses more with no edge. **No.**
- **Flat $250 / $150 on a 25K:** 61% of reshuffled 2021-25 histories better, but loses more with no edge. **No.**
- **$150 flat on the ATLAS funded 25K:** $268 against $277 paid per funded account like 2021-25; more in 2026. **No.**
- **Skip a trade when one micro is over 30% of the room (funded 25K, his open question):** $247 against $277 like 2021-25, and about even in 2026 ($2,984 / $2,402 against $2,880 / $2,447). It costs a little and buys fewer early losses in 2026 only (Jul-Dec 9% to 5%).
- **Ask for half the maximum every time.** Passes my written rule on paper, but it is worth **about $1 a month or less** outside a pure 2026 market. Not worth a question to him.

## Honest limits
- 660 rule rows were run (110 rules, 6 plan / trade pairs) plus about 90 follow-ups. The pass test was set before the first run.
- **My first comparisons were wrong** and are thrown out: my copy of the bot skipped trades it really takes with 1 micro. Now 7,500 of 7,500 ATLAS and Rapid sizes match the bot's own functions. A second bug put the bot's sizes on top of the solver's; fixed, with a test.
- LIT's sizes were checked the same way afterwards: 6,000 of 6,000 match, and its weekly stop is now in. That moved the 50K rows by $1 to $10 a month.
- Against the older published row, funded 25K in 2026: 81.3% here against 77% there, outside my 3-point limit. **Explained:** the older study's own trades and sizes give 78.1% in this simulator. The rest is the commission counted in the size here (+2 points) and a slightly newer trade list (+1).
- Rapid funded agrees on only about 96% of paths (the older one allows a payout a day sooner).
- Added after the plan was written: the "worse than 2021-25" and "all 2026" columns, the reshuffled histories, the ladder, the other guesses and the ten-year replay. I tested up to 4 accounts, not 5.
- Not in here: refused payouts, price changes, the live stage, the news rule on Rapid, keep-alive trades, taxes.

## Files
`table.py` main table, `sweep.py` rules, `dp.py` + `solved.py` + `horizon.py` + `cross.py` solver, `ladder.py` give-up and stop-buying, `accounts.py`, `stress.py`, `finer.py`, `parity.py`, `parity_lit.py`, `repro2.py`, `guess.py`. Test: `tests/test_w26_s_prop.py`.
