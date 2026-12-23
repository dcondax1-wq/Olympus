# How profitable discretionary futures traders actually work, and what Olympus does about it

Lane d-pros, discretion wave night 12-23. **Research only.** No engine, model or server file was touched, nothing was armed or traded.
Machine-readable version: `pro_habits.json` (same 15 habits plus sources, status and test).

## The short answer

Pros are not better at calling direction. What sets them apart, in the measured studies and in their own words, is
(1) they only trade a setup they have proven over many trades, (2) they trade it only in the market conditions where it works
and sit out otherwise, (3) they risk little per trade and cut size further when they are losing, (4) they let the few big
winners pay for everything, and (5) they review every trade. Retail does the opposite: trades an unproven idea, takes more
risk after losses, sizes for a money target.

Our bots already do the "machine" habits well (no revenge trades, one trade a day, fixed rules, winners run to 8R, no
size-up after wins). **Where we look most like retail:** LIT went live with a 5-year record that is break-even
(PF 0.98, 2021-25), it keeps trading on the trend days where it loses, and on the evals each trade risks 40-50% of the
trailing drawdown instead of the 0.25-1% of capital pros use. Those three are where the money is.

## What is measured (studies with data) vs what is opinion (traders' own words)

**Measured facts**
| Finding | Source |
|---|---|
| Taiwan, every day trade 1992-2006: only about 1,000 day traders a year *predictably* beat the market after fees; the authors put this under 1% of day traders (check exact wording in the PDF). Past winners keep winning, so skill exists but is rare. | Barber, Lee, Liu, Odean, *J. Financial Markets* 2014 ([paper page](https://ideas.repec.org/a/eee/finmar/v18y2014icp1-24.html), [PDF](https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf)) |
| Same data: day traders as a group lose, and losers keep trading long after the evidence says stop (they do not "learn"). | Barber et al., "Learning, Fast or Slow", *Rev. Asset Pricing Studies* 2020 ([page](https://ideas.repec.org/a/oup/rasset/v10y2020i1p61-93..html)) |
| Brazil, 19,646 people who started day trading mini-index futures 2013-15: of those who kept going over 300 days, 97% lost money; about 1.1% earned more than the minimum wage. No learning with experience. | Chague, De-Losso, Giovannetti, "Day trading for a living?" 2020 ([page](https://ideas.repec.org/p/fgv/eesptd/525.html)) |
| CBOT bond-futures pros (1,082 traders, 1998): after a losing morning they take more risk in the afternoon; the prices they set reverse quickly (i.e. it costs them). | Coval and Shumway, *Journal of Finance* 2005 ([page](https://ideas.repec.org/a/bla/jfinan/v60y2005i1p1-34.html)) |
| Floor futures traders: the successful ones are measurably disciplined, and relative discipline *predicts* later success; the rest hold losers like retail. | Locke and Mann, *J. Financial Economics* 2005 ([page](https://ideas.repec.org/a/eee/jfinec/v76y2005i2p401-444.html)) |
| Taiwan futures/options market participants take above-average risk in the afternoon after morning *gains* (house-money effect). | Liu, Tsai, Wang, Zhu, *Management Science* 2010 ([page](https://ideas.repec.org/a/inm/ormnsc/v56y2010i4p606-620.html)) |
| Prop evals: Topstep 2025 16.8% of Combines passed, 33.3% of funded traders paid. MFFU: 19.97% of eval participants pass, 39.2% of funded take a payout (MFFU's own page, as cited in our strongest-branch report). FPFX data, 300,000+ accounts at 10 firms: about 7% of traders ever got a payout. | [Topstep disclosure](https://topstep.com/risk-disclosure), [MFFU](https://myfundedfutures.com/), [Finance Magnates on FPFX](https://financemagnates.com/forex/analysis/exclusive-only-7-of-300000-prop-trading-accounts-achieved-payouts) |
| Topstep: funded traders who ended unprofitable were more likely to have had large ($500+) losses; many top traders allowed 15-20 lots stay under 5. (Topstep's own observation, no dataset published.) | [Topstep lessons](https://www.topstep.com/lessons-from-the-topsteptrader-funded-account), [5 lessons from funded traders](https://e.topstep.com/5-lessons-from-funded-traders) |

**Opinions / practice of named traders (their words, not tested by us)**
| Habit | Who | Source |
|---|---|---|
| "When I am trading poorly, I keep reducing my position size. That way, I will be trading my smallest position size when my trading is worst." | Paul Tudor Jones, *Market Wizards* | [excerpt](https://www.gurufocus.com/news/467413) |
| Cuts size to 1/5 or 1/10 after confidence-shaking losses; "learn to take losses"; don't raise size until capital has doubled or tripled. Randy McKay also cuts size in losing streaks, and sometimes just stops. | Marty Schwartz, Randy McKay via Schwager | [AAII on Little Book of Market Wizards](https://www.aaii.com/journal/article/market-wizards-advice-doing-the-uncomfortable-thing), [Schwartz profile](https://www.turtletrader.com/trader-schwartz) |
| Roughly 85% of profits come from 10-15% of trades; the rest are "throwaways"; managing losers matters more than finding trades; risk capped near 0.5-1% a trade. | Peter Brandt | [Benzinga on the 85/15 rule](https://www.benzinga.com/markets/25/05/45613145/peter-brandts-85-15-profit-rule-echoes-stan-druckenmillers-playbook-fewer-trades-concentrated-bets-tight-risk-controls), [Brandt: Bottom-line winners](https://www.peterlbrandt.com/?p=10413), [Brandt on risk](https://peterlbrandt.com/tag/risk-management/page/2) |
| A small set of named patterns, trade management is "the most neglected" part and makes the bottom line; daily preparation; no daily money targets (they push you into poor setups). A daily loss cap of ~1-1.5R is reported only by a commercial summary (unverified). | Linda Raschke | [Limit Up! interview part 1](https://e.topstep.com/linda-raschke-limit-up-trading-part-1), [Street Smarts (with Connors)](https://thechartist.com.au/wp-content/uploads/2024/12/504/StreetSmarts(LaurenceConnors).pdf), [her site](https://lindaraschke.net/) |
| An edge is only a higher probability; wins and losses are randomly distributed; judge yourself over a series of trades, not one. | Mark Douglas, *Trading in the Zone* | [publisher](https://www.penguinrandomhouse.com/books/350665/trading-in-the-zone-by-mark-douglas/9781440625411), [the five truths](https://bookmap.com/blog/5-truths-of-trading/) |
| "Trade the stocks in play", **get bigger in A+ setups**, hold for the real move; every best trade written up in a PlayBook template and reviewed by a senior; prune setups that do not work. | Mike Bellafiore / SMB Capital | [SMB PlayBook post](https://www.smbtraining.com/blog/the-smb-playbook-compiling-our-best-trades), [SMB principles slides](https://www.slideshare.net/slideshow/singapore-ifest-2013/25178389), [professional review](https://www.smbtraining.com/blog/?p=50281) |
| Trading as a performance skill: daily/monthly review, grade process (did I follow the plan) as well as P&L, stairstep size only after consistent profit. | Brett Steenbarger (coach to SMB and hedge funds) | [Bloomberg profile](https://www.bloomberg.com/view/articles/2017-01-17/brett-steenbarger-trading-coach-psychologist), [SMB: improve your odds](https://www.smbtraining.com/blog/how-new-traders-can-improve-their-odds-of-success-dramatically) |
| Daily market preparation streams (profile, order flow, central-bank prep) are the core of the desk routine. | Axia Futures (London prop training) | [Axia](https://axiafutures.com/?p=7332) |
| Read where price is accepted / rejected (volume profile) to decide *if* a setup is in context; think in probabilities. | FuturesTrader71 | [Chat With Traders ep. 37](https://chatwithtraders.com/?p=620), [Bookmap interview](https://bookmap.com/blog/trading-depth-interview-ft71/) |
| Different rules for different market conditions. | Peter Davies, Jigsaw | [Jigsaw blog](https://www.jigsawtrading.com/blog/developing-your-own-trading-style) |

Honest limits: Axia, Jigsaw and FT71 public material is mostly about tools; their risk rules are not published in detail.
Raschke's daily-loss number and Brandt's exact trade counts come from secondary write-ups. No public source gives the
private playbooks of top MFFU/Topstep traders. The studies are on stocks (Taiwan), mini-index futures (Brazil) and bond
futures (CBOT), not NQ.

## The 15 habits ranked by likely $ impact for us

Status: **YES** = our bots do it, **HALF** = partly, **NO** = we don't, **RETAIL** = we do the retail opposite.
Every test below is a pre-registered research test on our futures data (pick on 2026 Jan-Jun, check Jul-Oct and 2021-25,
costs in), run under the strategy-test protocol. None changes the live bots without the owner's yes.

| # | Pro habit | Us | Why we say so (repo) | Test that would prove it is worth $ for us |
|---|---|---|---|---|
| 1 | **Only trade an edge proven over many trades, in every period** (Barber: skill is rare but persistent; Douglas; Brandt) | HALF | The proof protocol is strict, but LIT went live with 2021-25 PF 0.98 (break-even), 0 of 13 unseen setups won, live 0/4 −$992 (STRATEGY.md, strongest-branch). HPX has a hard gate (PF 1.15 in every period) - that is the pro habit. | Apply the HPX gate to everything that trades: list each live/paper bot's PF per period (2021-25, Jan-Jun, Jul-Oct, live). Anything under 1.15 in any period goes paper-only. Cost: 0 trades of research, just `tools/model_versions.py` + the backtests already run. |
| 2 | **Trade a setup only in its conditions, sit out otherwise** (Raschke, FT71, Jigsaw, SMB "in play") | HALF | 10 of LIT's 13 recent losers came on one-way trend days (normal 38%); open-drive days break levels 2x as often (ATLAS.md). Generic regime guards all failed (guard3: 0/22), but the quiet-overnight opening drive passed Holm (p 0.046). | Pre-register ONE rule: LIT skips a setup when the day is an open-drive day against the sweep (atlas definition, known before entry). Report $/month, PF, DD and eval pass speed for 2021-25 and both 2026 halves. Pass = better in all three. |
| 3 | **Risk small per trade vs what you can lose** (Brandt 0.5-1%, Raschke 0.25-0.75%; Topstep: losers had big $500+ losses) | RETAIL (by design) | Eval trades risk ~$800-1,000 against a $2,000 trailing limit (room_f 0.4, $1,000 soft daily loss): 40-50% of the room on one trade. Fine for a cheap eval lottery ticket; on a funded account it is the #1 reason accounts die before payouts. | MFFU payout simulator (s-prop lane): same trade list, risk per trade at 10/20/30/40% of room, **separately for eval and funded**. Score = expected $ paid out per $ of eval fees over 6 months. Our guess: lower risk wins on funded, current risk wins on eval. |
| 4 | **Cut size when losing / in drawdown** (Tudor Jones, Schwartz 1/5-1/10, McKay) | HALF | LIT: half size after 2 stops in a week (weekly stop); ATLAS: 2 losses in a row -> 1 micro (passed). Old engine had a quarter-size cold-streak filter. No rule tied to the account's drawdown from its high. | Equity-curve sizing: size x (1 − drawdown from peak ÷ trailing limit), floor 1 micro, vs today. Measure eval pass/fail, funded survival, $/month, all three periods. |
| 5 | **Bigger size on A+ setups only** (SMB "get bigger in A+ setups") | NO | `grade_sizing: false`; machine-learned size (lane D, 31 versions) and meta-labeling (102 facts) were rejected as luck. | Simpler than ML: a 3-grade card written before the test from *stable* atlas facts only (e.g. setup at a level the atlas says gets reached 60%+), sizes 1.5x / 1x / 0.5x. Shuffle test: grades must beat random grades 95% of the time. Expect it to fail (past attempts did), so keep it cheap. |
| 6 | **Let the few big winners pay for everything** (Brandt 85/15, Raschke "trade management") | YES | LIT target = VIX band banked at 8R, wins ~1 in 4 with 2-5R winners; HPX holds the runner to 15:55; ATLAS live profit came from two ~+7R winners. | Keep. Check only: share of net profit from the top 15% of trades per bot (should be most of it), and that no new exit cuts those trades. |
| 7 | **Only raise size after live results match the test** (Schwartz: not until capital doubles; Steenbarger: stairstep) | HALF | Press and scale-in stay OFF until Sim checks (good). But live size was full eval size from trade 1. | Rule to test on paper: start at 1/4 size, step up only when the first N live trades sit inside the backtest's 80% band (`tests.test_lit_live` already matches live to backtest). Measure $ lost in the first 20 live trades under each N. |
| 8 | **Know your real costs; review every fill** (pros trade liquid hours, track slippage) | HALF | ATLAS real fills were 10-16 ticks past the bar open; 4.9 ticks average measured; ATLAS's 2021-25 result flips with the cost assumption. | Weekly auto-report: per bot, real slippage in ticks and as % of risk vs the backtest assumption. Rule: any bot whose real costs exceed 10% of risk is re-tested at real costs before trading again. |
| 9 | **Hard daily loss limit; no revenge trading** (Coval-Shumway measured the cost; Raschke) | YES | LIT 1 trade a day, $1,000 soft daily loss in the sizer, re-entry after a stop tested and rejected (0 pass), fleet daily cap tested (no gain). Bots cannot "get even". | None needed. Keep the rules. |
| 10 | **A playbook of several uncorrelated setups** (SMB, Raschke) | HALF | LIT + ATLAS (+ HPX candidate). LIT and session-structure ideas have ~0 correlation but most had no money. | Daily P&L correlation matrix of LIT, ATLAS, HPX paper; combined eval pass rate and DD vs each alone on 2021-25 and 2026. |
| 11 | **Write up and review every trade; prune losers from the playbook** (SMB PlayBook, Steenbarger, Locke-Mann) | HALF | Big autopsies exist (LIT 142-trade autopsy, lit_losses, TESTED_AND_REJECTED). No routine weekly review of live/paper trades with rule-adherence. | Weekly card per bot: trades, followed-rule %, live vs backtest R per trade, verdict keep / watch / paper. Proof it pays: back-fill 2026 and check whether a "3 bad review weeks -> paper" rule would have cut LIT's 13-loss run without cutting its winning months. |
| 12 | **Written plan before the open** (Axia daily prep, Raschke, Steenbarger) | HALF | Discretion journal (`research/discretion/journal/*.plan.json`) + market atlas exist; bots do not read them. | Score the 09:30 plan: does the atlas "levels likely reached" call predict which LIT/HPX targets get hit? Compare hit rate with and without the plan's call, both atlas periods. |
| 13 | **Judge over a sample, not a streak** (Douglas; Barber: losers ignore evidence) | HALF | Cold-run math exists (7 twin trades −4.2R = 8.8% of 2026 windows). But decisions have been made on short runs both ways (LIT kept through 13 losses; ideas cut after a few). | Per bot, publish "how unusual is the current run" (percentile of the run vs backtest runs) on the board. Pre-set: below the 5th percentile -> paper; otherwise keep. |
| 14 | **No daily money targets; size from risk, not from need** (Raschke) | RETAIL (partly) | Eval sizing uses `base need` (risk sized from the $ still needed to the target) and stops at the target. Stopping at target is fine; sizing up because the target is far is the retail "need" pattern. | Same trades, need-based sizing vs fixed-$ risk: eval pass rate, fail rate, $ per eval fee, funded survival. |
| 15 | **Trade less, only the best** (Topstep top traders stay under 5 lots; Brandt's throwaways; overtrading kills retail) | YES | LIT ~2.4-3.1 trades a week, max 1 a day; owner rule "any trade count if profitable". | None needed. Do not add "more trades" variants (tested: 19 versions, rejected). |

Also checked: **no size-up after wins / house money** (Liu et al.) - YES, the bots never press after gains (press OFF);
only `engine/lit_learn.py` has a capped learned size-up ($900) and it should be checked that it is not streak-driven.

## The three to do first (most $ for least work)

1. **Habit 1 + 13 (proof gate on everything):** it costs no new research and stops paying eval fees on a break-even edge.
2. **Habit 3 + 14 (risk per trade on funded vs eval):** the MFFU payout simulator is already being built (lane s-prop); add
   the risk-per-trade and need-vs-fixed sizing grid to it. This is where funded payouts are won or lost.
3. **Habit 2 (LIT sits out open-drive-against days):** one pre-registered rule aimed at the exact days LIT loses.

Trading stays OFF (owner 12-22). Nothing here was switched on.
