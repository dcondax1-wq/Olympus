# How AI traders win and lose (lane k-ai, 2026-12-25)

**In plain words.** Nobody has shown in public that a chatbot AI can make money from its own opinion of the market. In the best-known real-money contest four of six AIs lost 42-59% in about 17 days,
and over both seasons 31 of 38 AI accounts lost. Our own record says the same: Claude reading charts blind was no better than a simple rule, and its morning up/down call is a coin flip.
We also checked the trade Claude's daily plan likes most, betting that price bounces off yesterday's high or low. **It loses $14 a trade on one micro, about $140 a month, and it lost in every period since 2021. It is now on the never list.**
What AI is good at: following a written rule every time, doing the sums, and saying "no trade". So the new routine (`HOW_CLAUDE_TRADES.md`) starts from a formula, lets Claude change it a little, passes on most days,
and says in advance which score would prove an edge and which would end the experiment. No money is made by this today; it stops us from paying for a story.

## Numbers from our own data
| check | result | meaning |
|---|---|---|
| A1: fade the first touch of yesterday's high/low, 09:30-12:00, stop 0.11 / target 0.22 of the average range (591 trades, 1,270 days, 1 MNQ, $2.90 + 1 tick) | win 27.9% (chance 33.3%), -0.20 R, **-$14.00 a trade, -$8,275**, PF 0.72 | **FAIL.** Also worse than random levels (-0.085 R) |
| A1 by period | 2021-24 -$4,590, 2025 -$1,309, 2026 Jan-Jun -$994, Jul on -$1,382 | negative every time |
| A1 on 1-minute bars, 2026 only (113 trades, after the fact) | -0.17 R, -$17.54 a trade | same answer |
| A2: go with the break instead | -0.50 R as registered, p 0.02 against random levels | **FAIL** the money check, but see below |
| Morning odds from distance alone (table D) | made on 2021-24, checked on 2025-26: Brier 0.177 vs 0.251, **29% better** than the average (95% 24 to 35%, by day, 491 days) | the base Claude must beat |

**A2 is unsettled, not a find.** On 5-minute bars my registered fill rule stops trades out on prices that printed before the entry. With a softer rule, chosen after seeing this, the trade shows +0.15 R;
2026 1-minute bars give anything from -0.06 to +0.25 R depending on the rule. It needs ticks.

**The fade was already known to lose** (I missed this before testing): `research/day-1215-flow/RESULT.md`, rows LT and AKP: 1,050 trades, PF 0.77, -$4,908 per micro, and 921 trades, PF 0.72, -$8,337.
What is new here is only the daily plan's own stop, target and hours, plus random levels to compare with. Same answer, so it counts as a confirmation.

## How long does proof take? (simulated)
| true edge per trade | in profit after 30 trades | trades needed to show it (80% sure) | passes a Builder 25K shape at $50 / $150 / $250 risk |
|---|---|---|---|
| none | 49% | never | 16% / 27% / 29% |
| +0.10 R | 65% | 1,259 | 52% / 43% / 38% |
| +0.20 R | 78% | 315 | 86% / 59% / 52% |

So "green after 30 trades" and "it passed an eval" both prove nothing. The simulation assumes one trade a day for up to 250 days, trades shaped like our blind test, and a simplified end-of-day rule set.

Odds prove faster than trades: five scored questions a day show a truly good reader 71% of the time in 125 days and 94% in 250. A reader whose changes are half noise never shows a gain, hence "halve every change".

## What was measured outside, and why most fail
| who | what happened | trust |
|---|---|---|
| Alpha Arena season 1, Oct 18 - Nov 3 2025, $10,000 real each | Qwen +22%, DeepSeek +5%, Claude -42%, Gemini -46%, Grok -58%, GPT-5 -59%. A recount from the fills gives slightly different numbers | real money, but 6 accounts and 17 days |
| Season 1.5, Nov 19 - Dec 3 2025 | one model +12%, the other seven lost; season 1's winner lost 30% | same |
| 3,505 funded AI vaults | 16% profitable; same size in calm and wild markets; 43% of positions were once up 3%, half of those closed at a loss | biggest real record, crypto |
| Stock tests done without leaks (FINSABER, rta-bench-1, 2612.01126) | no significant skill; most of the return is the market; simple momentum beat all 11 AI set-ups | strong |
| Backtests on dates the model knows (Profit Mirage) | return falls 50-72% after the training cutoff | strong |
| AI forecasts of events (KalshiBench, BLF) | over 90% sure = wrong 27% of the time; the good system averages runs, shrinks and calibrates | strong |
| News headlines (Lopez-Lira and Tang) | Sharpe 6.5, 3.7, 2.3, 1.2 in later and later periods | fading |
| Robot contests (FinRL) | 2023 winners +1.1 to +3.5% vs Dow +5.4% | short, small |
| Jane Street contest | a strong entry explains about 1% of moves | one entrant's write-up |
| Numerai fund | +25% in 2024, thousands of hedged stock bets | its own numbers |

Why they fail, most common first: no edge in the direction call; fees from trading too much; same size in every market; no fixed exit; too sure; tested on days the model remembers; one lucky run shown as skill.
What the few good ones do: a tested rule supplies the edge, the model only follows it; stop and target fixed at entry; very many small bets or very few trades; odds pulled back to the base rate; limits in code, not in the prompt.

## Our own record
- Blind charts (`research/quant/x-blind`): 207 trades, +0.13 R (95% -0.06 to +0.33), failed 2 of 6 checks; -0.15 R in 2025-26. It traded 226 of 240 charts.
- Teams (`x-team`): different trades on different accounts cut the January odds; same trade everywhere is better.
- Machine learning (`research/foundry/s-ml`): 5 models, 15 variants, 0 passed; right 51-52% of the time.
- Daily plan (`research/discretion`): bias 48-49% right; levels are predictable, direction is not; 0 of 32 sit-out rules and 0 of 11 sizing rules helped. The live scorecard has 1 graded day and 0 trades: nothing to judge yet.

## Three conflicts I found, for the lead
1. `ATLAS.md` says a first touch "rejects about 50%". That is a coin flip, not an edge, and the 12-22 and 12-23 plans leaned on it. A1 settles it.
2. `SCORECARD.md` judges after "30 days and 30 trades". Too early; use the lines in `HOW_CLAUDE_TRADES.md`.
3. The plan is written at 08:41 ET but the cloud often has no overnight bars. A PC push at 08:30 would fix it; without it many days must be "stand aside".

## Method and limits
`PREREG.md` was pushed before the runs (A, B, C) and its addendum before the odds table and the odds simulation. Two tests with a p-value; `tests.csv` also lists the 12 after-the-fact variants, without p. Random-level comparison: same days, same distance rules.
Rerun: `python -X utf8 run.py [--smoke]`, `check_1m.py` (after the fact), `odds.py table | days | score | selftest`, `mk.py` (writes findings.jsonl).
- Table D has up to three levels per day, so its error bar is counted by day (`boot.py`). It is a base rate, not a trade: graded B, no $ claim. That distance is the best input was already found in `d-read`.
- Test A charges one entry tick on top of the $2.90, which already holds two ticks. That is $0.50 a trade too harsh: the fade is about -$13.50 instead of -$14.00. The verdict does not change.
- PREREG said the simulated loss floor stops at the start balance; the code uses the real lock at +$100 (disclosed in the addendum).
- Known days: Claude helped design A1 after seeing two plans; the 2021-26 test itself has no choices made from its results.

## Sources
Opened: [Alpha Arena table](https://www.traderank.ai/alpha-arena-leaderboard), [recount from fills](https://tradingagentstack.com/alpha-arena-results), arXiv [2609.05663](https://arxiv.org/abs/2609.05663), [2611.19530](https://arxiv.org/abs/2611.19530),
[2512.16030](https://arxiv.org/abs/2512.16030), [2604.18576](https://arxiv.org/abs/2604.18576), [2505.07078](https://arxiv.org/abs/2505.07078), [2510.07920](https://arxiv.org/abs/2510.07920), [2612.01126](https://arxiv.org/abs/2612.01126),
[2606.17423](https://arxiv.org/abs/2606.17423), [2304.07619](https://arxiv.org/abs/2304.07619), [2504.02281](https://arxiv.org/abs/2504.02281), [2403.09267](https://arxiv.org/abs/2403.09267), [2510.02209](https://arxiv.org/abs/2510.02209) (its summary and its table disagree on how many models beat the baseline),
[2511.03628](https://arxiv.org/abs/2511.03628) (no costs), [2512.10971](https://arxiv.org/abs/2512.10971), [Jane Street entry](https://github.com/evgeniavolkova/kagglejanestreet), [Numerai](https://blog.numer.ai/jpmorgan-secures-500m-capacity/).
Abstract only: [Brazil day traders](https://quantpedia.com/retail-day-trading-is-an-uphill-battle/), [2504.14765](https://arxiv.org/abs/2504.14765) (model memory).
Not opened (site refused or not found), so not used as claims: NBER w35273, Bridgewater and Voleon returns, the Optiver winner's write-up. No newer Alpha Arena season was found.
