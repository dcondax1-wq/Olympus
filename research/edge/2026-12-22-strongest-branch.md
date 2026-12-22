# Ride the morning trend, prove it first

**Focus all new work on one branch: New York-session trend continuation.** The bot takes the direction NQ sets in its first hour (the opening drive), puts the stop beyond the first-hour range and holds part of the trade toward the close. It is the only family where our own five-year futures tests and the public record agree. The first-hour trend rule made money in every year from 2021 to 2025: 975 trades, profit factor (dollars won divided by dollars lost) 1.31, about **+$400 a month per micro after costs**. It stayed profitable at the 4.9-tick slippage measured on ATLAS's live fills ([HPX study](/home/user/olympus/research/day-1215-flow/RESULT.md)). Two Journal of Financial Economics papers also find that intraday trends carry on in index futures, and NQ shows the strongest effect of the US contracts ([Baltussen et al. 2021](https://www3.nd.edu/~zda/intramom.pdf)). The branch is also the mirror image of what has been losing: most of LIT's 13 recent setups without a single winner came on one-way trend days ([LIT autopsy](/home/user/olympus/research/lit/autopsy/RESULT.md)), and no public test supports "sweep then reverse" entries. **Nothing in this branch is proven yet.** The lead rule made only +$253 per micro in the first half of 2026 (profit factor 1.03, below the house minimum of 1.15). The published versions of intraday momentum have faded since 2020-2024. The rule's five-year worst drawdown, about $2,600 per micro, is bigger than the 50K account's $2,000 trailing limit. Before one live contract, with the rule frozen, it must pass these checks:

- profit factor 1.15 or better in every test period, which means roughly +$1,300 per micro in early 2026 instead of +$253;
- the luck tests;
- positive results on ES and on 1-minute bars;
- a worst drawdown under about half the account's trailing limit;
- 40 clean paper trades.

If it passes everything, expect roughly **$250-450 a month per micro per account**. That is real money, but the first payout is several months away.

## Only trend continuation passes both our tests and the public record

December's research tested hundreds of ideas. The Strategy Foundry alone ran **128 strategies and 1,405 variants, and none survived** the house proof checks ([Foundry leaderboard](/home/user/olympus/research/foundry/LEADERBOARD.md)). Earlier waves rejected 66 textbook ideas, 16 popular classics and 126 fade variants ([rejected list](/home/user/olympus/docs/TESTED_AND_REJECTED.md)). The quant program's verdict is blunt: "Simple one-market NQ rules are mined out" ([quant program](/home/user/olympus/research/quant/PROGRAM.md)). So no branch is proven. The question is which branch has the most independent evidence behind it. The table compares every branch on both sources. Dollar figures are per micro (MNQ) with costs included.

| Branch | Our own tests | Public record | Fit with a $1,000-2,000 trailing drawdown | Verdict |
|---|---|---|---|---|
| **NY-session trend continuation** (first-hour direction, opening drive, breakouts) | Positive every year 2021-25, +$397/mo, profit factor 1.31. Weak in early 2026 (1.03). The quiet-overnight version passed the multiple-testing check on unseen 2025-26 data ([regime lane](/home/user/olympus/research/day-1215-regime-trend/RESULT.md)) | Strongest peer-reviewed intraday effect in index futures, strongest in NQ (data to 2020). Public versions have faded since | A ~100-point stop keeps costs near 1-1.5% of risk, but the worst drawdown is too big for the 25K accounts | **Focus here** |
| Liquidity-sweep reversal (LIT, ICT-style) | Profit factor 4+ in 2026, but 0.98 (break-even) in 2021-25 on 5-minute bars. 0 winners in 13 unseen setups. Live: 0 of 4, -$992 ([STRATEGY.md](/home/user/olympus/STRATEGY.md), [trades file](/home/user/olympus/tools/web_public/trading/trades.json)) | 0 of 44 smart-money concepts beat random entry ([SMC test](https://github.com/harshatangirala/smc-ict-research)). Stop clusters push price onward rather than reverse it ([Osler, NY Fed](https://www.newyorkfed.org/research/staff_reports/sr150)) | Fast passes in 2026, flat before that | Gets only its one pending 1-minute 2021-25 test |
| ATLAS mix (London EMA pullback, MACD divergence at a sweep, NY level reclaim) | Positive in every era: 2021-25 profit factor 1.17 ($136/mo), 2026 2.8-3.1. Live +$2,207 booked, carried by two winners of about +7R each ([eval-speed study](/home/user/olympus/research/wave1211/eval-speed/RESULT.md)) | No direct public test | 91% eval pass on the 50K in 2026 ([book write-up](/home/user/olympus/research/writeups/foundry-s-book-2026-12-22.md)). Its 2021-25 result flips with the cost assumption | Keep on its existing January checks; no new development |
| Overnight / VIX timing (F7) and calendar effects | F7 profit factor 1.23-3.58 over 2023-26, but found after looking. A 2022 stand-in test lost (profit factor 0.79) ([F7 check](/home/user/olympus/research/quant/f7_vix9d/RESULT.md)) | The overnight drift has averaged about zero in ES, NQ and YM since 2021 ([NY Fed, 2026](https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/)). The pre-FOMC drift faded after 2015 ([Kurov et al.](https://ideas.repec.org/a/eee/finlet/v40y2021ics1544612320315956.html)) | F7's 2026 stop of ~$587 per micro uses 29% of a $2,000 limit on one loss | Paper only |
| Order flow, absorption, VWAP fades | Every order-flow pack failed. The VWAP 2-SD fade had profit factor 0.72. 0 of 126 fade variants survived | Order-flow imbalance explains the current bar. One-minute-ahead forecasts score worse than a no-information guess on new data ([Cont et al.](https://arxiv.org/html/2112.13213v4)) | n/a | Drop |
| Scalping (the paper scalper) | 2021-25 profit factor 1.05, +$73/mo ([STATE.md](/home/user/olympus/STATE.md)) | Costs on a 5-point MNQ stop eat about a fifth of the risk ([Topstep fees](https://help.topstep.com/en/articles/8284213-topstepx-commissions-and-fees)) | Poor | Drop |

The prop-firm statistics show why a small real edge is still worth chasing:

- MyFundedFutures reports that **19.97% of evaluation participants pass, 39.2% of funded traders take at least one payout, and 4.2% reach a live account** ([MFFU](https://myfundedfutures.com/)).
- Topstep's 2025 figures are 16.8% of Combines passed and 33.3% of funded traders paid ([Topstep](https://topstep.com/risk-disclosure)).
- Our own simulation for this report ($3,000 target, $2,000 trailing drawdown) shows that a trader with no edge and no costs would pass about 26-30% of the time. The typical evaluation buyer therefore trades with a negative edge after costs.
- Large audited samples agree. Of Brazilians who day-traded index futures for more than 300 days, 97% lost money ([Chague et al.](https://econpapers.repec.org/RePEc:fgv:eesptd:525)).

A branch with a real positive edge after costs is already rare. A branch whose wide stop keeps costs near 1% of risk instead of 20% is rarer still.

## The morning trend made money in all five years, about $400 a month per micro

The lead rule is called HPX. Its rules are short:

1. At 10:25 ET, take the direction of the move from the 09:30 open to 10:25.
2. Enter at 10:30, with the stop one tick beyond the first-hour range. The median stop is 98-128 points, about **$200-250 per micro**.
3. Take half off at +1R (one times the risk), move the rest to break-even and hold it to 15:55.

By year it made **+$551 (2021), +$6,345 (2022), +$3,582 (2023), +$6,092 (2024) and +$3,276 (2025)** per micro. That is 4.5 trades a week, a 57% win rate, profit factor 1.31 and a worst drawdown of -$2,643. Even after subtracting the 4.9 ticks of slippage measured on ATLAS's real fills, 2021-25 still nets +$17,457 ([HPX study](/home/user/olympus/research/day-1215-flow/RESULT.md)). ATLAS does not survive that cost test as well: its 2021-25 result moves between break-even and a deep loss depending on the cost assumption ([STATE.md](/home/user/olympus/STATE.md)). HPX's second half of 2026 was also positive: 69 trades, profit factor 1.25, +$1,505.

Other members of the family support the same story:

- **The opening drive after a quiet overnight** is the only rule in the regime lane that passed its multiple-testing check on unseen 2025-26 data: 62 trades, profit factor 2.15, **+$5,807 per micro (+$248 a month)**, worst drawdown only **-$832**, Holm-adjusted p = 0.046. On busy-overnight days the same setup lost $2,403 ([regime lane](/home/user/olympus/research/day-1215-regime-trend/RESULT.md)).
- **Foundry near-misses.** Three of the published rules that stayed profitable in every test period are trend or breakout rules: Turtle on 1-hour bars, the Williams day breakout and Dalton's Open-Drive. They failed only on wave-wide luck tests or on ES, and our ES data covers just April-December 2025 ([leaderboard data](/home/user/olympus/research/foundry/leaderboard.json)).

The market atlas explains where the money comes from. Measured across 1,856 facts, NQ direction is "close to a coin flip": the rest of the day follows the first hour only 56% / 54% of the time in the learning and checking periods. On open-drive days, however, levels in the way **break about twice as often as normal**, and that held in both periods ([market atlas](/home/user/olympus/research/discretion/ATLAS.md)). The edge is not in calling direction. It comes from staying in on the minority of days that turn into strong trends. The best public version shows the same pattern: the noise-area breakout wins only 37-43% of its trades and has a strongly positive skew ([Beat the Market](https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content)).

The public evidence points the same way:

- Baltussen and co-authors studied more than 60 futures from 1974 to 2020. They find that the day's move predicts the last half hour. **NQ has the highest out-of-sample fit of the US index contracts (3.76% vs 2.29% for ES)**, and the effect comes from options dealers hedging when they are short gamma ([Baltussen et al.](https://www3.nd.edu/~zda/intramom.pdf)).
- The noise-area breakout reports a **Sharpe ratio of 1.23 on Nasdaq futures over 2007-2024** ([Beat the Market](https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content)).
- An independent NQ test found that the first 5-minute candle's direction beats random direction by about 0.1R before costs ([MQL5 replication](https://www.mql5.com/en/blogs/post/776235)).
- Osler's stop-order research finds that **trends speed up when price reaches clustered stops** ([NY Fed SR150](https://www.newyorkfed.org/research/staff_reports/sr150)). That is the opposite of LIT's bet.

LIT's own autopsy fits this picture. 10 of its 13 recent setups came on one-way trend days (normal: 38%), and 5 of 13 had the swept extreme taken out again within 30 minutes (normal: 14%) ([LIT autopsy](/home/user/olympus/research/lit/autopsy/RESULT.md)). The days LIT lost on are the days this branch is built to catch.

## Three cracks: a flat early 2026, fading public versions, an oversized drawdown

**First crack: early 2026.** In the first half of 2026, HPX made only +$253 per micro ($43 a month, profit factor 1.03) and still drew down $2,355. The version with a fixed 2R target lost $344 ([HPX study](/home/user/olympus/research/day-1215-flow/RESULT.md)). Other long-history trend ideas stalled in the same half: Open-Drive had profit factor 1.13 and the Raschke trend day 0.89 ([rejected list](/home/user/olympus/docs/TESTED_AND_REJECTED.md)). This half-year is the result most likely to sink the branch. Re-tuning the rule to fix it would destroy the proof.

**Second crack: the public versions are fading.**

- After publication (May 2024-2026), the noise-area strategy's Sharpe ratio on SPY fell from 1.34 to **0.39** ([Serpa replication](https://github.com/PazSheimy/spy-intraday-momentum-oos)). A second replication found recent results near zero on both SPY and ES ([Brusco replication](https://github.com/giovannibrusco/zarattini-2024-momentum-spy)).
- The last-half-hour trade lost in every variant and every period on ES from 2020 to 2026 (profit factor 0.84) ([ES test](https://ripbacktest.com/posts/intraday-momentum-es/)).
- Our own version of that last-half-hour trade lost **$12,196 per micro over 2021-25** ([rejected list](/home/user/olympus/docs/TESTED_AND_REJECTED.md)).
- A likely cause is 0DTE options. Dealers who are long gamma on expiry days damp the market's hour-to-hour momentum ([Adams et al.](https://www.jean-sebastienfontaine.com/papers/0dte-options-volatility.pdf)).

The version that is dead is the late-day timing trade. The morning drive held to the close is the version that still pays in our data. The textbook fix also failed here: low dealer gamma, VIX at 20 or above, and an inverted term structure all **went the wrong way** on 2025-26 NQ for every trend rule tested. Only the quiet-overnight gate held ([regime lane](/home/user/olympus/research/day-1215-regime-trend/RESULT.md)). Any filter must therefore come from our own data, not from the papers.

**Third crack: the drawdown and the slow road to payouts.**

- **The drawdown is too big for these accounts.** The 50K Builder has a $2,000 end-of-day trailing limit, and losing trades still open during the day count against it. The 25K accounts have $1,000 ([account rules](/home/user/olympus/docs/ACCOUNT_RULES.md), [MFFU 50K guide](https://help.myfundedfutures.com/en/articles/14290805-builder-plan-50k-a-comprehensive-guide)). HPX's worst drawdown of -$2,643 per micro exceeds both. Taking half off at +1R needs 2 micros in real trading, which doubles every dollar figure, drawdown included.
- **Eval pass rates are close to a coin flip.** At the house sizing of 40% of the remaining drawdown room, simulated 50K evaluations pass 42% / fail 55% over 2021-25, 6% / 59% in early 2026, and 0% / 43% in late 2026, with the rest still undecided when the data ran out. Our simulation agrees: an edge of about 0.1R per trade caps pass odds near 50-61% even at small size.
- **It is slow.** At $397 a month per micro, the 50K's $3,000 target takes about 7-8 months. The first funded 50K payout then needs another $2,600 of profit, $500 above the $2,100 buffer, which is about 6.5 more months (my arithmetic).
- **The quiet-overnight version is safe but even slower.** It never broke a 25K evaluation, but it passed only 16% within 30 days.
- **Doubling size halves the time but only adds luck.** When the edge is unproven, bigger bets raise the chance of passing by luck, not of getting paid ([Dubins-Savage bold play](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Optimality.pdf)). That is the pattern behind the industry's low payout rates.

## Eight gates, in dollars, before one live contract

The gates below apply the house proof checks to this branch. Every figure is per micro, with $1.90 commission plus one tick of slippage per fill. The rule and its one allowed filter must be written down before any test runs. The filter is the quiet-overnight gate, because it is the only filter that held for the whole family.

| # | Gate | Pass line | Where it stands |
|---|---|---|---|
| 1 | Freeze the rule | HPX as written, plus the quiet-overnight filter declared in advance. Every earlier HC/HP/ODR/Open-Drive/Raschke attempt counts toward the luck tests | Not done. The family has been tested 5+ times |
| 2 | 2021-25 (5-minute bars) | Net profit above $0 and profit factor 1.15+ | +$19,846, profit factor 1.31: **pass** |
| 3 | 2026 Jan-Jun | Profit factor 1.15+, about **+$1,250-1,300** for the half-year (my arithmetic, same losses) | +$253, profit factor 1.03: **fail today** |
| 4 | 2026 Jul-Oct and the unseen Oct 17-Dec 17 window | Net above $0 and profit factor 1.15+ in each | Second half: +$1,505, profit factor 1.25. Unseen window **not yet run** |
| 5 | Luck tests | Random-side and random-time tests p < 0.05 after the Holm adjustment; deflated Sharpe 0.95+ | Not run as one unit |
| 6 | Second market and 1-minute bars | Positive on ES 2021-25 and on NQ 1-minute 2021-25 | Waits on the owner's data export ([STATE.md](/home/user/olympus/STATE.md)) |
| 7 | Fits the account | Worst drawdown at real size **under about $1,000** (suggested safety margin: half the 50K limit). Eval pass rate above the fail rate in every period. A funded replay reaches the first payout line before the floor | -$2,643 per micro (about -$5,300 at the 2 micros the scale-out needs). 50K pass/fail 42/55, 6/59, 0/43. The quiet-overnight version: -$832 |
| 8 | Forward paper | 40 trades with net above $0, profit factor 1.15+, average slippage of 2 ticks or less. **Stop the paper run** if its drawdown passes the backtest's worst | 0 trades |

Gates 4 and 5 cost nothing and need no new data, so they come first. Gate 3 is the real test. If the frozen rule misses about +$1,250 in early 2026, the lead rule fails. The declared quiet-overnight version then gets one shot, and that shot counts toward the luck tests. If both fail, no branch is proven. The honest move then is to stay paused, with only ATLAS's existing January checks running. Those checks are slippage under 5.7 ticks across 20 signals and a first payout ([STATE.md](/home/user/olympus/STATE.md)).

Gate 8 needs realistic expectations. HPX averages about $20 a trade on a $200-250 stop, roughly 0.1R. Telling an edge that small from zero takes several hundred trades, about two years at this pace (my arithmetic). Forty paper trades, about 9-13 weeks from the January 5 restart, should make around +$800. They can catch a broken machine (wrong fills, too few trades, slippage over budget) or a clear regime break. They cannot prove the edge, so the history gates must carry the proof. One more caution: copying one signal to all five MFFU sim accounts multiplies the drawdown along with the dollars. That is exactly how one bad run cost about $2,100 across five accounts this month ([STATE.md](/home/user/olympus/STATE.md)).

## Conclusion

The main finding is that the market's most robust NQ edge is real but small: about 0.1R a trade, and it pays only when strong trend days come along. The prop accounts' $1,000-2,000 trailing limits suit strategies with a bigger edge per trade than anything documented, public or private. That mismatch, not a lack of ideas, explains why 128 strategies failed and why most evaluation buyers lose. Getting paid "soon" therefore cannot come from a proven edge at 1-2 micros. A fast pass would need either 2026-only evidence, like LIT's, or bigger size, which mostly buys a coin-flip pass followed by a breached funded account. The branch that is proven over the most years is also the slowest. It belongs on the 50K-type accounts at minimum size, or in its quiet-overnight form on the 25Ks.

This research also changes what to watch. The gamma theory explains why intraday trend fades in calm, pinned markets, but its textbook filters failed on our own 2025-26 data, while a home-grown filter (quiet overnight) held. From now on, filters should come from our own data, and papers should be read for mechanisms, not settings. Moving focus from reversal to continuation also lines the bot up with how stop clusters actually behave, so the days that have been costing money become the days this branch is designed to catch.
