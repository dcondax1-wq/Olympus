# The order flow base

Built by `python -X utf8 research/flowbase/tools/build.py` from the lanes of the 2026-12-25 study. Do not edit by hand.

**238 claims:** 0 proven, 74 likely, 86 ideas, 78 tested and false. 13 corrected by the skeptic.

How to read a grade: **proven** = held up on NQ on days it had not seen. **Likely** = strong public evidence, years of other markets, or our own measurement, but not a proven NQ edge. **Idea** = plausible, not shown. **False** = the sentence was tested and is wrong. Numbers from stocks, crypto or China teach method; they are never an NQ result. Effect sizes quoted from papers are order of magnitude until lane k-papers has checked them.

Luck check over the whole study: 55 tests run, 3 still stand at 5% after correcting for that number (`research/flowbase/WAVE_TESTS.md`).

| chapter | claims | proven | likely | ideas | false | waiting |
|---|---|---|---|---|---|---|
| The tape | 27 | 0 | 7 | 10 | 10 | 9 |
| The order book | 18 | 0 | 6 | 12 | 0 | 9 |
| Levels and stops | 24 | 0 | 1 | 7 | 16 | 3 |
| Options and forced flow | 25 | 0 | 9 | 7 | 9 | 1 |
| The clock | 28 | 0 | 8 | 12 | 8 | 3 |
| Other markets | 14 | 0 | 4 | 5 | 5 | 1 |
| Fills and costs | 7 | 0 | 1 | 5 | 1 | 1 |
| Size and rules | 24 | 0 | 8 | 11 | 5 | 1 |
| The mind | 36 | 0 | 15 | 13 | 8 | 1 |
| News | 7 | 0 | 1 | 2 | 4 | 0 |
| The data | 11 | 0 | 9 | 2 | 0 | 2 |
| The memory | 17 | 0 | 5 | 0 | 12 | 2 |

## 1. The tape

Trades as they happen: who is buying, who is selling (delta).

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| 5-minute delta explains the bar it happens in, not the next one | likely, we use it | NQ, n 91 | r +0.47 same bar, -0.02 next bar (91 sessions) | Never trade a 5-minute bar's delta as a forecast |  | library-001, `research/day-1215-flow/RESULT.md` |
| Slow small traders paid fast firms for every contract in the S&P future | likely, known from outside | ES | -$3.49 per contract to aggressive fast traders, August 2010 | Never compete on speed or scalp ticks by eye | about $3.49 lost a contract | k-pros-10, [source](https://conference.nber.org/conf_papers/f64712/f64712.pdf) |
| Order flow imbalance moves price in a straight line at the same moment | likely, known from outside | stocks, n 50 | R2 about 65% at 10 s, 50 US stocks | Use it to see who is winning now, not what comes next |  | library-002, [source](https://arxiv.org/abs/1011.6402) |
| Buy and sell signs repeat for a long time because big orders are split up | likely, known from outside (corrected) | stocks | sign autocorrelation falls about like tau^-0.6 (London stocks) | The signs are predictable but the returns are not: no trade in it alone |  | library-003, [source](https://arxiv.org/abs/cond-mat/0311053) |
| Prices stay near unpredictable even though trade signs are predictable: liquidity adapts | likely, known from outside | stocks | no net effect size quoted | Expect flow persistence rules (D06) to fail after costs |  | library-004, [source](https://arxiv.org/abs/cond-mat/0307332) |
| Long runs of one-sided flow come mostly from one big order being split, not from herding | likely, known from outside | stocks | no effect size quoted | Only useful if we could see who trades; we cannot |  | library-005, [source](https://arxiv.org/abs/1108.1632) |
| Big orders move price with the square root of their size | likely, known from outside | general | impact ~ size^0.5 | Our 1 to 40 micros have close to no lasting impact of their own |  | library-006, [source](https://arxiv.org/abs/1105.1694) |
| VPIN (flow toxicity) warns of volatility before it comes | idea, known from outside | ES | claimed 2012, disputed 2014 | At best a size read, never a direction read |  | library-007, `research/orderflow/LITERATURE.md` |
| Three stacked 300% imbalances mean the move continues | idea, waits for data | NQ, n 89 | PF 1.10; both neighbours lose | S03 waits for the PC's 1-minute year; expect nothing | +$1,220 in 4 months, -$30 in the second half | library-011, `research/foundry/orderflow/RESULT.md` |
| A tiny print at the bar's extreme (exhaustion) marks the turn | idea, waits for data (corrected) | NQ, n 76 | PF 0.52 in 76 trades on 89 in-sample days (5-minute smoke) | Do not fade on an exhaustion print | -$6,385 at $250 risk, 18 weeks | library-014, `research/foundry/orderflow/RESULT.md` |
| A new high on falling delta (divergence) is a sell | idea, waits for data (corrected) | NQ, n 53 | PF 0.54 in 53 trades on 89 in-sample days (5-minute smoke) | Do not fade NQ because delta disagrees; the 1-minute verdict (S01) waits | -$4,325 at $250 risk, 18 weeks | library-009, `research/foundry/orderflow/RESULT.md` |
| Cumulative delta agreeing with a breakout makes the breakout good | idea, waits for data | NQ, n 44 | PF 1.07, placebo p 0.33-0.43 | S05 waits for the PC's year | +$384 at $250 risk, 18 weeks | library-021, `research/foundry/orderflow/RESULT.md` |
| First-hour delta confirms the first-hour trend and it runs to the close | idea, waits for data | NQ, n 39 | PF 1.77 in-sample; placebo p 0.21 | The best flow lead we have, still not proven; the PC grades it | +$2,027 per micro in 18 weeks | library-022, `research/day-1215-flow/RESULT.md` |
| Follow the big trades on the tape | idea, waits for data (corrected) | NQ, n 16 | PF 0.68 (smoke, 16 trades) | S10 waits for the year; a big print is a weak clue | -$767 at $250 risk | library-016, `research/foundry/orderflow/RESULT.md` |
| A shock with two-sided flow fades; a one-sided shock goes on | idea, waits for data | NQ, n 64 | one-sided part on a proxy: PF 0.86 | D07 and D08 wait for real ticks |  | library-026, `research/discretion/d-flow/RESULT_PROXY.md` |
| Coming back to a stacked-imbalance zone is a good entry | idea, waits for data (corrected) | NQ, n 9 | PF 0.43 (9 trades, small sample) | Do not trade zone retests on 5m |  | library-012, `research/day-1215-flow/PLAYBOOK.md` |
| Trade-size mix shows who is informed: big lots lead, small lots lag | idea, waits for data | NQ | no NQ test yet (D04) | Waits for the PC's year |  | library-025, `research/discretion/d-flow/PREREG.md` |
| Fading a new extreme with a weak close works without flow data | false, tested, dropped | NQ, n 1,003 | PF 0.90, 2021-25 | The price shape alone loses too | -$2,810 per micro over 5 years | library-015, `research/day-1215-flow/RESULT.md` |
| Delta adds money to the first-hour trend rule over years | false, tested, dropped | NQ, n 900 | mean R +0.10 with it, +0.12 without (delta proxy) | Price alone does the same job | $17,916 with, $19,846 without, per micro 2021-25 | library-024, `research/day-1215-flow/RESULT.md` |
| A delta flip with half out and a runner fixes the reversal entry | false, tested, dropped | NQ, n 536 | PF 0.99, 2021-25 (delta proxy) | Better management does not rescue a flat entry | -$188 per micro over 5 years | library-019, `research/day-1215-flow/RESULT.md` |
| Fade the big trades when nothing follows them | false, tested, dropped | NQ, n 132 | PF 0.75, PC year | Closed | -$1,381 | library-017, `research/day-1215-flow/PLAYBOOK.md` |
| First-hour delta with a fixed 2R target passes on the PC year | false, tested, dropped | NQ, n 96 | PF 1.22, the bar was 1.30 | Missed the bar: not traded | +$1,973 per micro | library-023, `research/day-1215-flow/PLAYBOOK.md` |
| A delta flip right after a sweep is a strong reversal entry | false, tested, dropped | NQ, n 70 | PF 1.39-1.44, second half negative (PC year) | Not steady enough: failed | +$1,516 to +$1,650, all from one half | library-018, `research/day-1215-flow/PLAYBOOK.md` |
| A pullback absorbed after a big one-way bar is a good trend entry | false, tested, dropped | NQ, n 27 | PF 0.81; price twin PF 0.80 over 923 trades | Do not buy the absorbed pullback on 5m | -$122 in 18 weeks; twin -$4,527 in 5 years | library-020, `research/day-1215-flow/RESULT.md` |
| Bar-made delta divergence helps the main bot | false, tested, dropped | NQ | refuted on 5m and 1m, 2026 H1 | Those trades are the bot's best ones: keep them | -$15k to -$31k in 2026 H1 | library-010, `docs/TESTED_AND_REJECTED.md` |
| An opening drive with stacked imbalances is a trade | false, tested, dropped | NQ, n 78 | PF 1.14 on the PC year, below the bar | Closed |  | library-013, `research/day-1215-flow/PLAYBOOK.md` |
| VPIN used as a filter makes the live bots better | false, tested, dropped | NQ | costs money as a filter | Do not filter trades by toxicity |  | library-008, `research/day-1215-flow/PLAYBOOK.md` |

## 2. The order book

Orders that wait: size, walls, icebergs, orders that vanish.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Good forecasts from the order book are mostly not tradable | likely, known from outside | stocks | chance of a correct full trade about 5-15% | Judge a flow signal by filled trades after costs, not by accuracy |  | k-ai-26, [source](https://arxiv.org/abs/2403.09267) |
| The thicker side of the best quotes predicts the very next tick | likely, known from outside | stocks | strong for big-tick stocks, weak for small-tick | NQ is small-tick and the signal lasts moments: entry timing only |  | library-027, [source](https://arxiv.org/abs/1512.03492) |
| The micro-price (book-weighted fair price) beats the mid for the next few ticks | likely, known from outside | stocks | next few ticks | Could choose between limit and market order; no direction trade |  | library-028, `research/orderflow/LITERATURE.md` |
| Ten book levels explain the price move of the same moment better than the best quote alone | likely, known from outside (corrected) | stocks | fit improves with each level, 6 Nasdaq stocks; same moment, not a forecast | Gone before a 1-2 second trader can act |  | library-029, [source](https://arxiv.org/abs/1907.06230) |
| One minute ahead, book imbalance forecasts fail out of sample | likely, known from outside (corrected) | stocks | out-of-sample R2 -0.37% (own flow) and -0.10% (with other stocks) at 1 minute; about 100 US stocks, 2017-2019 | Do not build a 1-minute direction bot on the book |  | library-030, [source](https://arxiv.org/abs/2112.13213) |
| Hidden (iceberg) orders on CME are partly predictable | likely, known from outside | ES | no effect size quoted | Could confirm absorption; needs recorded depth |  | library-031, `research/orderflow/LITERATURE.md` |
| A veteran scalper says no steady edge is left in reading the order book by eye | idea, known from outside | ES | one trader's word, 2026 | Spend nothing on heatmaps for eyes; order-by-order data for code is a separate question |  | k-pros-13, [source](https://chatwithtraders.com/episode/336-scott-pulcini) |
| Order flow is a veto: it cancels planned trades, it does not find them | idea, known from outside | NQ | said by FT71, Jigsaw and an NQ prop trader | Reader: location first, flow second, disagreement means pass |  | k-pros-17, [source](https://wayofthetrader.com/education/tools/bookmap-nq) |
| A size imbalance of two to one in the book is normal, not a signal | idea, known from outside | ES | 2x is normal; 2x with no move is worth a look (2014) | Do not alert on plain imbalance |  | k-pros-18, [source](https://www.jigsawtrading.com/wp-content/uploads/2014/03/IntroducingOrderFlowToYourTrading.pdf) |
| Treat an iceberg or stop run as a zone and act only after price leaves it by one 5-minute range | idea, waits for data | NQ | no number published | Test once the depth recorder has data |  | k-pros-14, [source](https://chatwithtraders.com/episode/336-scott-pulcini) |
| Stop runs are forced orders and turn back more often than icebergs do | idea, waits for data | NQ | no number published | Compare with the sweep study of lane b-stops |  | k-pros-15, [source](https://chatwithtraders.com/episode/336-scott-pulcini) |
| A size that refills at one price (iceberg) holds that price | idea, waits for data | NQ | never measured here | S09 and a detector wait for depth data |  | library-032, `research/day-1215-flow/PLAYBOOK.md` |
| A burst of order flow imbalance carries on for 5 minutes in NQ | idea, waits for data | NQ | not run: no book recorded (S06) | Waits for the PC's book files |  | library-033, `research/foundry/orderflow/PREREG.md` |
| Three minutes of 5-level book lean starts a move | idea, waits for data | NQ | not run: no book recorded (S07) | Waits for the PC's book files |  | library-034, `research/foundry/orderflow/PREREG.md` |
| Offers pulled ahead of a high make the breakout real | idea, waits for data | NQ | not run: no book recorded (S08) | Waits; it is a seconds-long read, more filter than setup |  | library-035, `research/foundry/orderflow/PREREG.md` |
| A big wall that disappears as price comes near is bait | idea, waits for data | NQ | taught, no statistics published | Detector written; needs depth |  | library-036, `research/day-1215-flow/PLAYBOOK.md` |
| A breakout that fails twice into large resting size reverses | idea, waits for data | NQ | taught, no statistics published | Needs depth |  | library-037, `research/day-1215-flow/PLAYBOOK.md` |
| Price moving less than its flow implies shows hidden buyers or sellers | idea, waits for data | NQ | D02, not run | The academic way to see absorption; waits for real ticks |  | library-038, `research/discretion/d-flow/PREREG.md` |

## 3. Levels and stops

Prices where stops and orders sit: sweeps, highs and lows, volume at price.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Stops sit just past round numbers and set off runs; profit orders sit on them | likely, known from outside | general | FX order book data | The idea behind sweep trading: ask if the run is absorbed or keeps going |  | library-043, `research/orderflow/LITERATURE.md` |
| The main sweep bot wins when order flow is against it | idea, we use it | NQ, n 44 | +2.19R against vs -0.29R with (44 sessions) | Never add a 'flow must agree' filter | filters cost $3.7k to $8.8k | library-058, `docs/TESTED_AND_REJECTED.md` |
| Look above and fail (false breakout) is a paid NQ prop trader's best setup | idea, known from outside | NQ | payouts are his own unverified claim | Same family as LIT's sweeps; no new rule from it |  | k-pros-24, [source](https://propfirmtrader.com/podcast/trader-yush-order-flow-and-prop-firm-rules) |
| A failed first-hour break with trapped traders reverses | idea, waits for data | NQ, n 12 | PF 0.82 in 12 trades | S11 waits for the PC's year | -$250 at $250 risk | library-054, `research/foundry/orderflow/RESULT.md` |
| Going with the break of yesterday's high or low is not settled: the answer flips with the fill rule | idea, waits for data | NQ, n 591 | -0.50 R under the registered rule, +0.15 R under a softer one; 2026 1-minute bars: -0.06 to +0.25 R | Needs ticks to settle; do not trade it from these numbers |  | k-ai-02, `research/flowbase/k-ai/RESULT.md` |
| When price jumps from a level the thin gap must not refill; a refill is the exit | idea, waits for data | NQ | no number published | Testable on 1-minute volume by price |  | k-pros-23, [source](https://axiafutures.com/blog/use-this-volume-pattern-to-manage-your-trade/) |
| Flow WITH the entry helps the reversal bots | idea, tested, dropped (corrected) | NQ, n 19 | with -0.70R (5), against +2.20R (14) | They win when the crowd is on the other side; tiny sample | -$361 with, +$3,262 against, per micro | library-057, `research/wave1211/of-edge/RESULT.md` |
| The point of control pulls price back inside value | idea, tested, dropped | NQ | PF 1.80 / 1.93 / 1.78 / 1.41 but 0.41 a week, placebo p 0.08 | Nice shape, too rare and not beyond luck; ES lost | +$6,876 in 2021-25 at $250 risk | library-053, `research/foundry/auction` |
| Fading the first touch of a level that closes back works | false, tested, dropped | NQ, n 1,050 | PF 0.77, 2021-25 | Do not fade levels without more | -$4,908 per micro over 5 years | library-041, `research/day-1215-flow/RESULT.md` |
| Waiting for a confirmation bar rescues the level fade | false, tested, dropped | NQ, n 921 | PF 0.72, 2021-25 | Confirmation made it worse | -$8,337 per micro over 5 years | library-042, `research/day-1215-flow/RESULT.md` |
| Fading the first touch of yesterday's high or low on NQ loses, in every period since 2021 | false, tested, dropped | NQ, n 591 | -0.20 R a trade, win 27.9% vs 33.3% by chance, PF 0.72; worse than random levels | Known loser (day-1215-flow: 1,050 trades, PF 0.77), confirmed with the daily plan's own stop and target; never put it in the plan | -$14 a trade, about -$140 a month per micro | k-ai-01, `research/flowbase/k-ai/RESULT.md` |
| A sweep of a prior level that closes back inside is a trade by itself | false, tested, dropped | NQ, n 567 | PF 0.98, 2021-25 | The bare sweep has no edge | -$418 per micro over 5 years | library-044, `research/day-1215-flow/RESULT.md` |
| Heavy volume clusters are good limit entries in a trend | false, tested, dropped | NQ, n 154 | PF 0.65, 2021-25 (bar volume twin) | Closed on bars | -$1,189 per micro over 5 years | library-048, `research/day-1215-flow/RESULT.md` |
| Fading a poor high or low for its repair pays | false, tested, dropped | NQ | PF 0.91 / 0.16 / 0.16 / 1.51 | Closed | -$1,724 in 2021-25 at $250 risk | library-050, `research/foundry/auction` |
| The 80% value-area rule works on NQ | false, tested, dropped | NQ | PF 0.93, 2021-25 | Closed | -$1,033 in 2021-25 at $250 risk | library-051, `research/foundry/auction` |
| Absorption at a level can be traded on 5-minute bars | false, tested, dropped | NQ, n 2 | 2 trades in 91 sessions | It lives in seconds: do not look for it on 5m |  | library-039, `research/day-1215-flow/RESULT.md` |
| Classic footprint absorption (big volume, tiny range) shows up on NQ 5m | false, tested, dropped | NQ, n 0 | 0 trades; the bar shape is 0.45% of bars | High volume always brings range on NQ |  | library-040, `research/day-1215-flow/PLAYBOOK.md` |
| Sweeps of any 1h or 15m level at any hour pay | false, tested, dropped | NQ | PF 0.69-0.89 | Location and hour matter: not every sweep |  | library-045, `docs/TESTED_AND_REJECTED.md` |
| Sweeps reversed more often in 2026, which explains the good year | false, tested, dropped | NQ | reversal share 0.44 in every year 2021-2026 | The good year is not explained by sweeps coming back more |  | library-046, `docs/TESTED_AND_REJECTED.md` |
| The bot should skip small sweeps when a bigger pool sits just beyond | false, tested, dropped | NQ | failed the pre-set check | Keep them |  | library-047, `docs/TESTED_AND_REJECTED.md` |
| Price returns to a poor (unfinished) high or low | false, tested, dropped | NQ | traded through 45% vs 45% for any extreme | No magnet: ignore poor highs and lows |  | library-049, `research/day-1215-flow/PLAYBOOK.md` |
| Low-volume gaps in the profile are pullback entries | false, tested, dropped | NQ | smoke PF 0.08; prior-day version rejected | Closed |  | library-052, `research/day-1215-flow/PLAYBOOK.md` |
| VWAP bands are good places to fade | false, tested, dropped | NQ | 16 versions rejected; flow version PF 0.62 | Closed |  | library-055, `research/day-1215-flow/PLAYBOOK.md` |
| Thin sweeps (low volume) should be skipped | false, tested, dropped | NQ | 0 pass | Closed |  | library-056, `docs/TESTED_AND_REJECTED.md` |

## 4. Options and forced flow

Dealers, gamma and funds that must trade.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Next to VIX and recent ranges, gamma improves the daily range forecast by only 0.3 NQ points, and made it worse in 2026 H1 and Jul-Oct | likely, we use it | NQ, n 1,018 | mean error 93.6 -> 93.3 points a day | Use VIX plus the last 1, 5 and 22 days' range; no gamma subscription | 0.3 points = $0.60 per micro a day | k-options-02, `research/flowbase/k-options/RESULT.md` |
| NQ's median day range is 1.99% when gamma is in its low third and 1.08% in its high third | likely, we use it | NQ, n 1,268 | rank correlation -0.55 before VIX is taken into account | A plain-words day label: low gamma = expect wide swings; it says nothing about direction |  | k-options-03, `research/flowbase/k-options/RESULT.md` |
| Low dealer gamma yesterday means a bigger NQ day today, and it still holds with VIX and recent ranges in the model | likely, we use it | NQ, n 1,018 | out-of-sample squared error -0.99%, p 0.0015 (Holm 0.009); worse than VIX alone in 2026 H1 and Jul-Oct | Do not add GEX to any size or stop rule: the gain is real but too small to use |  | k-options-01, `research/flowbase/k-options/RESULT.md` |
| VIX measures predict how big tomorrow's range is | likely, we use it | NQ | range clusters; direction does not | Use for stop and size expectations only |  | library-065, `docs/TESTED_AND_REJECTED.md` |
| Across 60+ futures (1974-2020) the last 30 minutes followed the day, mainly when dealers were short gamma | likely, known from outside | general | 2,930 short-gamma vs 3,158 long-gamma days; not significant on long-gamma days | The mechanism is real in the past; our NQ years do not pay it |  | k-options-19, [source](https://www3.nd.edu/~zda/intramom.pdf) |
| 0DTE dealer gamma was tiny next to S&P futures trading in 2023 | likely, known from outside | ES | average $170M-$670M; hedging 0.04%-0.17% of daily futures liquidity (Cboe's own data) | '0DTE gamma drove the day' is usually wrong |  | k-options-25, [source](https://www.cboe.com/insights/posts/volatility-insights-evaluating-the-market-impact-of-spx-0-dte-options) |
| The tails are bigger: 0DTE net gamma ranged from -$5bn to +$7.7bn at 15:30 | likely, known from outside | ES | 1.3%-1.9% of futures daily volume at the extremes | Only rare late-day extremes could matter, and we cannot see them free |  | k-options-26, [source](https://www.cboe.com/insights/posts/volatility-insights-evaluating-the-market-impact-of-spx-0-dte-options) |
| 0DTE options made the S&P slightly calmer on average, not wilder | likely, known from outside | ES | -60 annualized bp of volatility (read through a review, not the paper) | Do not blame 0DTE for NQ swings |  | k-options-27, [source](https://quantpedia.com/do-sp500-0dtes-options-increase-market-volatility/) |
| Dealer hedging drives end-of-day momentum in futures | likely, known from outside | general | published on 60+ futures | True on paper; every NQ version here lost after costs |  | library-061, `research/discretion/d-flow/SOURCES.md` |
| Most of gamma's link to next-day SPY volatility is just VIX | idea, known from outside | stocks, n 1,971 | rank correlation -0.36; -0.14 after VIX; -0.03 after VIX and option prices (vendor test) | Same shape as our NQ result |  | k-options-30, [source](https://flashalpha.com/articles/gex-dex-vex-chex-8-year-backtest-spy-vix-control) |
| Charm (hedges that shrink as options age) is the authors' plausible cause of the expiry drift, not a proven one | idea, known from outside | general | no direct charm test on NQ | Treat hourly charm and vanna calls as stories until someone shows a record |  | k-options-23, [source](https://www.aeaweb.org/conference/2025/program/paper/N7rsBN2N) |
| 0DTE open-interest gamma does not pass on earlier volatility, says a second research team | idea, known from outside | ES | abstract only, no numbers | Two teams disagree with the popular story |  | k-options-28, [source](https://www.maths.ox.ac.uk/node/67396) |
| A 2026 thesis found the gamma-hedging channel adds no useful power to intraday volatility forecasts | idea, known from outside | ES | abstract only; student thesis | Agrees with our half-hour test |  | k-options-29, [source](https://theses-dissertations.princeton.edu/entities/publication/61115cd1-cb09-4a8b-9230-ff488fc2a386) |
| Gamma helps forecast overnight gap size only when VIX is low | idea, known from outside | general | calm-regime loss about -15% (abstract only) | An idea for overnight risk, not for direction |  | k-options-31, [source](https://optionmetrics.com/research/dealer-gamma-exposure-and-overnight-gap-risk-incremental-information-in-low-volatility-regimes/) |
| Single stocks close near option strikes on expiry days | idea, known from outside | stocks | no size confirmed by us (search summary, paper not opened) | A stock effect; no evidence here that it holds NQ at a strike |  | k-options-37, [source](https://scholars.hkbu.edu.hk/en/publications/stock-price-clustering-on-option-expiration-dates-3/) |
| An iceberg at a big options gamma level is one veteran's best setup | idea, waits for data | ES | no number published | Needs gamma levels and order-by-order data; lane k-options |  | k-pros-16, [source](https://chatwithtraders.com/episode/336-scott-pulcini) |
| When NQ crosses its 20/50/100/200-day averages it does not keep going the next session | false, tested, dropped | NQ, n 236 | PF 0.80; both neighbours lose; slope points the other way, p 0.12 | Ignore 'CTA trigger level' headlines as entries | 1 MNQ: -$9,651 in five years | k-options-12, `research/flowbase/k-options/RESULT.md` |
| Dealer gamma tells which days trend and which reverse | false, tested, dropped | NQ | day-type switch PF 1.5 / 0.87 / 0.92 | Do not switch style on gamma | -$11.9k in 2021-24 | library-059, `docs/TESTED_AND_REJECTED.md` |
| Last-30-minute momentum with low gamma pays on NQ | false, tested, dropped | NQ | PF 0.92 / 1.18 / 1.07 / 0.61 | The closest gamma rule still loses | -$7,732 in 2021-25 at $250 risk | library-060, `research/foundry/s-momentum/RESULT.md` |
| Leveraged-ETF rebalancing gives a trade from 15:30 to 15:55 | false, tested, dropped | NQ | 2021-25 PF 0.67 | Closed | -$21.9k in 2021-25 | library-062, `docs/TESTED_AND_REJECTED.md` |
| A VIX spike is a buy signal for NQ the same day | false, tested, dropped | NQ | 0 trades Jul-Oct 2026; 7 in the fresh window lost | Too rare to matter | -$1,832 in the fresh window | library-066, `research/foundry/s-vix/RESULT.md` |
| Dealer gamma does not make NQ half hours follow through or give back | false, tested, dropped | NQ, n 12,480 | interaction +0.005, p 0.73; smallest visible effect 0.044 | Stop testing 'fade in positive gamma, chase in negative gamma' on daily GEX |  | k-options-04, `research/flowbase/k-options/RESULT.md` |
| Gamma, VIX or skew levels tell the bots when to stand aside | false, tested, dropped | NQ, n 40 | 0 of 40 filters; no steady sign | Do not gate the bots on option gauges |  | library-063, `docs/TESTED_AND_REJECTED.md` |
| VIX term structure predicts tomorrow's direction | false, tested, dropped | NQ | signs flip across periods | It predicts range, not direction |  | library-064, `docs/TESTED_AND_REJECTED.md` |
| Dark-pool buying (DIX) predicts the next day | false, tested, dropped | NQ | PF 1.23 / 9.53 (5 trades) / 0.82, p 0.068 | Closed |  | library-067, `docs/TESTED_AND_REJECTED.md` |

## 5. The clock

Time of day, the open, the close, the auctions.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| NQ covers about a third less ground per 30 minutes from 11:30 to 15:00 than in the rest of the session | likely, we use it | NQ, n 16,510 | 0.22 vs 0.31 (2021-25), 0.22 vs 0.33 (2026) of a day's range, p 0.0005 | Backs the pros' habit of stopping at midday; affects room, not direction | about $280 instead of $430 of movement per micro in 2026 | k-pros-02, `research/flowbase/k-pros/check.json` |
| NQ covers about a third less ground in the next 30 minutes when volume is below normal for that time of day | likely, we use it | NQ, n 13,970 | 0.21 vs 0.30 of a day's range, both periods, p 0.0005 | Shorten targets or pass when relative volume is under 1; says nothing on direction | about $270 instead of $390 of movement per micro | k-pros-01, `research/flowbase/k-pros/check.json` |
| That closing push fades: in equity futures its predictive power is gone within two days | likely, known from outside | general | about two days | A closing push is pressure, not news |  | k-options-20, [source](https://www3.nd.edu/~zda/intramom.pdf) |
| S&P 500 a.m. settlement prices sat above Thursday's close on monthly expiry days, 2003-2021 | likely, known from outside | ES | +18 bp, t 3.5, given back by about noon | Know why the third-Friday open can look stretched; do not trade it |  | k-options-21, [source](https://www.aeaweb.org/conference/2025/program/paper/N7rsBN2N) |
| The same paper finds a third-Friday bump in Nasdaq-100 futures | likely, known from outside | NQ | +14 bp overnight, then about the same back by noon | Our 62 later expiries do not show the overnight leg |  | k-options-22, [source](https://www.aeaweb.org/conference/2025/program/paper/N7rsBN2N) |
| A 3x fund must trade 6% of its assets per 1% index move, always in the day's direction | likely, known from outside | stocks | assets x move x (L x L - L) | The one forced flow we can compute free by 15:30; knowing it has not paid |  | k-options-32, [source](https://developer.stockfit.io/blog/leveraged-etf-rebalancing) |
| TQQQ alone must trade about $2.2bn of Nasdaq-100 exposure per 1% move | likely, known from outside | stocks | 6 x $36.62bn x 1% (assets of 2026-09-18); files match the reset direction on 13 of 15 days | About 3,900 NQ contracts at 28,000: large, but known to everyone |  | k-options-33, [source](https://developer.stockfit.io/blog/leveraged-etf-rebalancing) |
| In 2011 a 1% move forced about $1bn of leveraged fund trades and moved the S&P about 7 bp | likely, known from outside | stocks | $1.04bn; 6.9 bp | Flow has grown a lot since, yet our close rules still lose |  | k-options-35, [source](https://www.federalreserve.gov/pubs/feds/2013/201348/index.html) |
| The first-hour direction tends to hold to the close | idea, we use it | NQ, n 975 | PF 1.31, all 5 years up; 2026 H1 PF 1.03 | Real but small; an eval is a coin flip with it | +$19,846 per micro in 2021-25 | library-068, `research/day-1215-flow/RESULT.md` |
| Discretionary futures pros work the first two or three hours and sit out midday | idea, known from outside | general, n 4 | 4 of 4 who gave hours (FT71, Yush, Grady, Pulcini) | Reader trades 10:00 to 11:30 only; the hours differ a little by trader |  | k-pros-19, [source](https://bookmap.com/blog/trading-depth-interview-ft71) |
| Leveraged funds were estimated to buy $41bn into one close (Nov 23, 2026) | idea, known from outside | stocks, n 1 | one bank's estimate, second hand | Shows the size on a big day; not a signal |  | k-options-34, [source](https://optionspilot.app/blog/nomura-estimates-41-billion-leveraged-etf-buying-into-close-soxl-up-39-percent-daily-reset-math-soxl-holiday-week-straddle-18-percent-options-nov-23-2026) |
| Leave the first minutes after the bell alone | idea, known from outside | NQ | Bookmap: none in minutes 1 to 3, first setups 7 to 15; Axia and Valentini also wait, no minutes given | Reader takes no trade before 10:00; untested by us |  | k-pros-20, [source](https://bookmap.com/blog/trading-the-first-15-minutes-liquidity-patterns-at-the-open) |
| A first-hour range break in the gap's direction pays | idea, waits for data (corrected) | NQ, n 456 | passed 6 of 6 gate checks, 1.7 trades a week; PF 1.45 in 2021-25, 1.11 in Jul-Oct 2026 | The best rule on forward paper; picked on the same data, so not proof | $263 a month in 2021-25, $95 in Jul-Oct 2026, $319 over all years, at $250 risk | library-073, `research/foundry/s-ibext/RESULT.md` |
| The low-gamma days' extra size, after scaling by VIX, is largest from 14:30 to 16:00 | idea, waits for data | NQ, n 1,040 | 15:00 half hour 45% bigger, 15:30 40%, 09:30 20% (described, not tested) | Expect late-day swings on low-gamma days; needs its own test before any use |  | k-options-06, `research/flowbase/k-options/RESULT.md` |
| Trade the open itself only on a news gap or when overnight traders are trapped | idea, waits for data | general | no number published | Testable: gap beyond last week's range against other days |  | k-pros-21, [source](https://axiafutures.com/blog/how-to-trade-the-open/) |
| NQ did not drift up into monthly option settlement in 2021-26 and the morning give-back is not provable | idea, tested, dropped | NQ, n 62 | overnight -0.7 bp, 09:30-12:00 -15.9 bp vs +2.4 bp other Fridays; tent p 0.24 | Not tradable by us; 62 expiries can only see gaps above 50 bp | 1 MNQ rule: +$1,710 in five years, loses 2026 (-$1,055) | k-options-11, `research/flowbase/k-options/RESULT.md` |
| A new high or low made at lunch keeps going | idea, tested, dropped | NQ | PF 1.25, 2021-25; 2026 H1 PF 0.79; p 0.035 / 0.040 | Closest clock rule, failed 2026 and ES | +$9,759 in 2021-25, -$1,455 in 2026 H1 | library-071, `research/foundry/s-tod/RESULT.md` |
| An open that drives away at once keeps going | idea, tested, dropped | NQ | PF 1.40 / 1.13 / 2.71 / 1.43; ES lost | Good shape, failed the gate | +$6,739 in 2021-25 at $250 risk | library-074, `research/foundry/auction` |
| Midday NQ is choppier, not just smaller | idea, tested, dropped | NQ, n 16,510 | 2021-25 p 0.49; 2026 0.444 vs 0.470, p 0.0005 | Only true in 2026; midday is smaller, choppier is not shown |  | k-pros-04, `research/flowbase/k-pros/check.json` |
| Low relative volume makes the next 30 minutes of NQ choppier | idea, tested, dropped | NQ, n 13,970 | efficiency 0.447 vs 0.461 in 2026, p 0.15 | Right sign but tiny and not shown in 2026; do not use as a filter |  | k-pros-03, `research/flowbase/k-pros/check.json` |
| Fading the closing half hour's push at the 18:00 reopen does not pay on NQ | false, tested, dropped | NQ, n 244 | slope p 0.16; rule PF 1.01, loses both judged 2026 halves | Do not trade the day after a leveraged ETF close | 1 MNQ: +$680 in five years, max drawdown $7,112 | k-options-07, `research/flowbase/k-options/RESULT.md` |
| The first half hour predicts the last half hour | false, tested, dropped | NQ | PF 0.74-0.80, 2021-25 | Published in stocks, dead in NQ after costs | -$7k to -$12k in 2021-25 | library-069, `research/foundry/s-momentum/RESULT.md` |
| The 15:50 imbalance window follows the day's move | false, tested, dropped | NQ | PF 0.89 / 0.75 / 0.23 / 2.14 | Loses 3 of 4 periods | -$1,929 in 2021-25 at $250 risk | library-070, `research/foundry/s-tod/RESULT.md` |
| The lunch-range break toward the late side pays | false, tested, dropped | NQ | PF 1.30 / 0.75 / 0.61 / 1.59 | Lost both 2026 halves | +$6,431 then -$988 and -$585 | library-072, `research/foundry/s-tod/RESULT.md` |
| NQ drifts up overnight around the European open after a US selloff | false, tested, dropped | NQ | loses 2021-25 and 2026 H2 | Closed | -$29 / +$401 / -$728 a month | library-077, `docs/TESTED_AND_REJECTED.md` |
| No single half hour of the NQ day shows a gamma follow-through effect | false, tested, dropped | NQ, n 1,040 | 12 tests, best p 0.22, best corrected 0.79 | Do not build a clock rule on gamma |  | k-options-05, `research/flowbase/k-options/RESULT.md` |
| Turn-of-month, expiry week and quarter-end flows give an NQ day trade | false, tested, dropped | NQ, n 174 | 174 variants, none passed | Closed |  | library-076, `docs/TESTED_AND_REJECTED.md` |
| Overnight inventory corrects at the open | false, tested, dropped | NQ | PF 1.07 / 1.36 / 0.58 / 0.69 | Closed |  | library-075, `research/foundry/auction` |

## 6. Other markets

The S&P future, the big stocks, who moves first.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| ES 5m history before April 2025 is missing here | likely, we use it | ES | ES 5m starts 2025-04-14 | Every ES check covers about 20 months only |  | library-085, `research/foundry/s-leadlag/RESULT.md` |
| When stocks are overweight, balanced funds sell and the S&P falls the next day | likely, known from outside | ES | about 16-17 bp per standard deviation, 1997-2023; reverts within two weeks | A context fact after big stock runs |  | k-options-24, [source](https://www.edhec.edu/sites/default/files/2026-03/Scientific%20paper.%20ssrn-5122748.pdf) |
| Index futures move first; stocks and ETFs follow | likely, known from outside | ES | E-mini leads price discovery | Reading stocks to trade NQ is reading the follower |  | library-078, `research/orderflow/LITERATURE.md` |
| Flow in other stocks helps forecast a stock, only for minutes and before costs | likely, known from outside (corrected) | stocks | better than own flow alone, but out-of-sample R2 stays below zero (-0.10%) and fades fast | Do not expect QQQ stock flow to call NQ minutes ahead |  | library-083, [source](https://arxiv.org/abs/2112.13213) |
| The price jump for stocks added to the S&P 500 has almost vanished | idea, known from outside | stocks | about 7.5% in the 1990s, under 1% in the 2010s (search summary, paper not opened) | Do not build index-rebalance trades |  | k-options-36, [source](https://www.nber.org/system/files/working_papers/w30748/w30748.pdf) |
| We found no peer-reviewed proof that buyback blackouts pull the market down | idea, known from outside | stocks | one search; the one practitioner test found no gap (search summary; the page refused us) | Ignore blackout calendars |  | k-options-38, [source](https://alphaarchitect.com/2019/01/18/buyback-blackout-periods-do-not-negatively-impact-market-performance%ef%bb%bf/) |
| ES order flow leads NQ minutes ahead | idea, waits for data | NQ | D12, not run: no ES flow | Waits for the PC's ES files |  | library-084, `research/discretion/d-flow/PREREG.md` |
| 60/40 funds' rebalancing leans on NQ the next session, but not provably in five years | idea, tested, dropped | NQ, n 1,290 | -8.4 bp per sd, p 0.07 (Holm 0.36); paper found -16 bp on the S&P | Closest of our six; not a card. Bonds were set to zero in our signal |  | k-options-08, `research/flowbase/k-options/RESULT.md` |
| The 60/40 signal adds nothing on NQ once the last 1 and 5 days' S&P moves are known | idea, tested, dropped | NQ, n 1,290 | t falls from -1.80 to -0.03 (post-hoc control) | Do not rebuild it with bonds for NQ unless that control is passed first |  | k-options-10, `research/flowbase/k-options/RESULT.md` |
| The 60/40 rule (short NQ when stocks are overweight, long when under) fails our bar | false, tested, dropped | NQ, n 699 | PF 1.14; placebo side p 0.065; ES loses $1,566 | Leave it on paper | 1 MNQ: +$15,943 in five years with an $8,379 drawdown: breaks a 50K eval's $2,000 limit | k-options-09, `research/flowbase/k-options/RESULT.md` |
| ES leads NQ on 5-minute bars | false, tested, dropped | NQ | no lag effect in any period | Closed at 5m; seconds are lane d-leadlag's question | -$4,348 in Apr-Dec 2025 | library-079, `research/foundry/s-leadlag/RESULT.md` |
| One index sweeps and the other does not (SMT) = reversal | false, tested, dropped | NQ | PF 0.67 / 1.41 / 0.30 / 0.98 | Do not trade SMT | -$2,582 in 2025, -$2,459 in Jul-Oct 2026 | library-080, `research/foundry/s-leadlag/RESULT.md` |
| ES confirming the opening breakout makes it better | false, tested, dropped | NQ | 2026 H1 +$3,725 without it, +$918 with it | Do not require ES to agree | -$2,807 in 2026 H1 | library-081, `research/foundry/xmarket/RESULT.md` |
| Pairs trading NQ against ES intraday works | false, tested, dropped | NQ | flat before costs at 7 trades a week | Two sets of costs kill it | -$46k to -$53k in 2025 | library-082, `docs/TESTED_AND_REJECTED.md` |

## 7. Fills and costs

What an order really costs us.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Wide stops make commission almost free; tight stops do not | likely, we use it | NQ | median stop 86 points = 1.4 micros at $250 | Tight-stop order flow setups pay the most costs | $1.90 a micro round trip | library-091, `research/foundry/s-ibext/RESULT.md` |
| London entries cost more than New York ones | idea, we use it | NQ, n 20 | +6.5 ticks median, 20 fills | Most trades of the second bot are in London: the cost counts there | about $3.25 a micro | library-087, `research/foundry/s-fills/RESULT.md` |
| Our real entries slip far less than feared | idea, we use it (corrected) | NQ, n 10 | 10 signals, 29 fills: median 0 ticks per fill, +4 per signal; planning number 7 to 8 ticks | Plan 7-8 ticks on entries, about 1 on stops | plan $3.50 to $4 a micro on an entry | library-086, `research/foundry/s-fills/RESULT.md` |
| The seconds we lose are ours, not the broker's | idea, we use it (corrected) | NQ, n 1 | sent 3 to 15 s after the open; broker answers in 0.25 s | Send all accounts at once: cheapest fill gain there is |  | library-088, `research/foundry/s-fills/RESULT.md` |
| Stops filled at their price on the one day we could check | idea, we use it | NQ | 1 exit day (12-09) | Too few to trust; fast minutes are lane d-fills' question |  | library-090, `research/foundry/s-fills/RESULT.md` |
| Waiting for the book to lean our way inside the entry minute saves ticks | idea, waits for data | NQ | never measured | The most realistic use of the book for us: every trade gains | a few ticks, $0.50 each per micro | library-092, `research/orderflow/LITERATURE.md` |
| A limit order at the signal price beats a market order | false, tested, dropped | NQ | fills 92-98%, misses the runners | Keep market entries for the second bot | $224 to $383 a month worse in Jan-Jun | library-089, `research/foundry/s-fills/RESULT.md` |

## 8. Size and rules

How much to risk, and the prop firm's rules.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| A fixed 20-point NQ stop at 10:00 is only a fifth of one usual 5-minute bar | likely, we use it | NQ, n 60 | median 5-minute bar 96 points at 10:00, 35 at 14:00 (last 60 days) | Size from the stop, never the stop from the size | $250 of risk does not fit one micro at 2x range until about 11:00 | k-pros-07, `research/flowbase/k-pros/check.json` |
| A stop one average 5-minute range away is touched by plain noise about half the time within 30 minutes | likely, we use it | NQ | 47% at 1x, 16% at 2x, 5% at 3x (2026) | Reader's stop at least 2x the current range, or pass; a wider stop alone makes no edge | 2x is $384 a micro at 10:00, $142 at 14:00 | k-pros-06, `research/flowbase/k-pros/check.json` |
| Risking 20% of the room instead of 40% on a funded 25K earns more and dies less | likely, we use it | NQ | accounts lost per 6 months 1.21 to 0.53 (2021-25) | Already carded; the owner decides | +$29 / +$24 / +$7 a month | library-096, `research/foundry/s-size/RESULT.md` |
| A fixed stop and target written at entry beat the AI's own exits | likely, we use it | crypto, n 6,400 | +0.39% a position (0.21 to 0.57); about 60% of it is avoided blow-ups | Write stop and target first, then never touch them |  | k-ai-12, [source](https://arxiv.org/abs/2609.05663) |
| No strategy we have pays out from a fresh eval more than 16% of the time over 2021-26 | likely, we use it | NQ, n 42 | 72-89% blow up first (all years) | The money case rests on 2026 being the normal market |  | library-093, `research/foundry/s-prop/RESULT.md` |
| The 50% best-day rule is what stalls funded accounts, not losing | likely, we use it | NQ | one 6-8R day must be doubled first | Watch the best day as closely as the floor |  | library-095, `research/foundry/s-prop/RESULT.md` |
| AI agents do not cut size when the market gets wild | likely, known from outside | crypto | median leverage 5x in calm and wild markets; -0.11% calm vs -0.98% wild a position | Size comes from a formula, not from the model |  | k-ai-13, [source](https://arxiv.org/abs/2609.05663) |
| At one large prop firm only a third of funded people got a payout in 2025 | likely, known from outside | general | 16.8% of evaluations passed; 33.3% of funded people paid; 0.71% of funded accounts called to live | Count evaluation fees as a cost of business; another firm than ours |  | k-pros-11, [source](https://www.topstep.com/risk-disclosure) |
| Passing an eval proves nothing: a trader with no edge passes about 1 in 4 | idea, we use it | NQ | 26-29% pass at $100-250 risk a trade (Builder 25K shape, one trade a day, simulated) | Judge by scored trades, not by passes | at zero edge about 3 of 4 eval fees are lost | k-ai-31, `research/flowbase/k-ai/RESULT.md` |
| With a small real edge, smaller risk passes more evals | idea, we use it | NQ | +0.1 R edge: 52% pass at $50, 43% at $150, 38% at $250 (simulated) | For Claude's paper trades only; the bot's sizing was not tested here | each 10 points of pass rate saves about a tenth of the eval fees | k-ai-32, `research/flowbase/k-ai/RESULT.md` |
| 30 trades prove nothing: with zero edge you are in profit half the time | idea, we use it | NQ | 49% green at zero edge, 65% at +0.1 R; 1,259 trades needed to show +0.1 R (80% power) | The scorecard's 30 days and 30 trades cannot judge the experiment |  | k-ai-30, `research/flowbase/k-ai/RESULT.md` |
| Choose risk, then stop, then entry, then target; the entry comes third | idea, we use it | stocks | SMB Capital desk rule, 2026 | Used as the fixed order in the reader's routine |  | k-pros-25, [source](https://chatwithtraders.com/episode/331-jeff-holden) |
| On 2026 data the two live bots reach a first payout 58-64% of the time from an eval | idea, we use it | NQ | median 30-37 trading days | Good only if the market stays like 2026 |  | library-094, `research/foundry/s-prop/RESULT.md` |
| Closing bot trades by hand cost money | idea, known from outside | NQ | small sample, one day drives it | Let the bracket work | -$1,756 on 12-04, -$120 net over all known cases | k-ai-35, `research/discretion/d-review/REVIEW.md` |
| A stock desk risks 80, 30, 15 or 5% of the day's limit by setup grade | idea, known from outside | stocks | A+ 80%, A 30%, B 15%, C 5% | Not copied: one A+ loss nearly ends the day and grade sizing failed here before | 80% of a $500 limit is $400 on one trade | k-pros-26, [source](https://chatwithtraders.com/episode/331-jeff-holden) |
| A loss limit that the trader can override will be overridden | idea, known from outside | ES, n 1 | $800k lost in about 4 minutes, twice, past a $100k limit | Keep limits in code, out of reach of the reader |  | k-pros-29, [source](https://chatwithtraders.com/episode/336-scott-pulcini) |
| Raise risk only after about four steady months | idea, known from outside | stocks | SMB's own observation, no dataset shown | Use as a gate before any size increase |  | k-pros-27, [source](https://chatwithtraders.com/episode/331-jeff-holden) |
| On a trailing drawdown trade micros until there is a buffer, then add one contract per $1,000 | idea, waits for data | NQ | one trader, unverified | Idea for the sizing model; no change made | +1 contract per $1,000 of buffer | k-pros-28, [source](https://propfirmtrader.com/podcast/trader-yush-order-flow-and-prop-firm-rules) |
| Press harder after the day's first two breakouts paid | idea, tested, dropped | NQ, n 1,288 | +0.02 vs +0.02 (p 0.93); +0.04 vs +0.11 (p 0.60) | No support, though a small effect cannot be excluded; keep size the same after wins | -$2.11 (2021-25) and -$3.32 (2026) net a trade, 1 MNQ | k-pros-05, `research/flowbase/k-pros/check.json` |
| A volatility gauge on size improves the paper leader | false, tested, dropped | NQ, n 457 | same trades, same money at 1-2 micros | Size is too small for it to matter | +$14,589 vs +$13,263 in 2021-25 | library-100, `research/foundry/s-vix/RESULT.md` |
| Smaller size makes evals pass more often | false, tested, dropped (corrected) | NQ | blow-ups fall, but so do passes | Keep 40% on Builder evals | -$9 to -$29 a month in 2026, +$14 to +$23 in 2021-25, at 20% of the room | library-097, `research/foundry/s-size/RESULT.md` |
| Accounts should take turns on trades | false, tested, dropped | NQ, n 2,000 | January odds fall 36% to 82% | All accounts take the same trade |  | library-099, `research/quant/x-team/RESULT.md` |
| No pro sizing habit we tested beat the live sizing | false, tested, dropped | NQ, n 11 | 0 of 11 rules | Leave the bot's sizing alone |  | k-ai-33, `research/discretion/d-risk/RESULT.md` |
| Fixed dollar risk is safer than a share of the room | false, tested, dropped | NQ | 25K eval blow-ups 1% to 13-17% (H1) | Do not use fixed dollars on evals |  | library-098, `research/foundry/s-size/RESULT.md` |

## 9. The mind

How an AI should read, decide and pass.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Distance alone gives honest morning odds that NQ reaches yesterday's high, low or close | likely, we use it | NQ, n 491 | 2021-24 table checked on 491 days of 2025-26: Brier 0.177 vs 0.251 for the average, 29% better (95% 24 to 35%, by day) | Claude starts from this table and must beat it, not a coin |  | k-ai-03, `research/flowbase/k-ai/RESULT.md` |
| What makes AI forecasts good: separate runs averaged, pulled to the base rate, then calibrated | likely, we use it | general, n 400 | the full method beat the crowd price; most others only matched it | Start at the formula, halve changes, average separate reads if any |  | k-ai-22, [source](https://arxiv.org/abs/2604.18576) |
| Models are too sure of themselves: above 90% sure they were wrong 27% of the time | likely, we use it | general, n 300 | 5 models, 300 questions; one beat the base rate, by 0.057 Brier skill | Cap odds at 90% and start from the base rate |  | k-ai-20, [source](https://arxiv.org/abs/2512.16030) |
| No teacher of tape, footprint or DOM trading we found publishes an audited list of trades | likely, we use it | general, n 11 | 0 of 11 people or firms checked | Treat every taught setup as an idea until our own data confirms it |  | k-pros-08, `research/flowbase/k-pros/RESULT.md` |
| Telling a model to be careful does little; a hard rule in the code works | likely, we use it | crypto | making it state its liquidation distance did not help; the order bracket did | Put limits in the checker and the bot, not in the prompt |  | k-ai-14, [source](https://arxiv.org/abs/2609.05663) |
| Order-flow pros contradict each other on break-even stops, scaling and trapped traders | likely, we use it | general | 3 direct disagreements found | Not one of those habits is a law; test before use |  | k-pros-31, [source](https://axiafutures.com/blog/stop-placement-strategies-professional-traders-use/) |
| In the biggest public record of funded AI traders there is no sense of direction | likely, known from outside | crypto, n 3,505 | win rate 41% vs 50% for retail; 16% of vaults profitable | Do not ask the model where price goes | -$217K over all agents | k-ai-11, [source](https://arxiv.org/abs/2609.05663) |
| Across Alpha Arena seasons 1 and 1.5, 31 of 38 AI accounts lost money | likely, known from outside | crypto, n 38 | season 1's winner lost 30% in season 1.5 | One winning contest is luck until it repeats | $43k of fees on $380k of stakes | k-ai-10, [source](https://tradingagentstack.com/alpha-arena-results) |
| A plain 20-day momentum rule beat all 11 AI set-ups on seven stocks, 2021-25 | likely, known from outside | stocks, n 11 | equal-weight 33% a year vs 4.65% for the best AI | The simple rule is the bar to beat | 0.20% cost a trade wipes out most of the AI gains | k-ai-18, [source](https://arxiv.org/abs/2612.01126) |
| In the real-money contest Alpha Arena season 1, 4 of 6 AI models lost 42-59% in about 17 days | likely, known from outside | crypto, n 6 | +22%, +5%, -42%, -46%, -58%, -59% | Free-hand AI trading with leverage is a fast way to blow an account | $10,000 each at the start; worst ended near $4,100 | k-ai-09, [source](https://www.traderank.ai/alpha-arena-leaderboard) |
| People who day trade futures for long almost all lose too | likely, known from outside | general, n 1,551 | Brazil: 97% of those who lasted 300+ days lost, no learning seen (abstract only) | Losing is the normal result; passing is a skill |  | k-ai-29, [source](https://quantpedia.com/retail-day-trading-is-an-uphill-battle/) |
| Most of what AI stock agents earn is the market itself, not skill | likely, known from outside | stocks, n 91 | 91 runs, 6 models: no significant alpha, 78% of return is market and style | Always compare with the simple rule on the same days |  | k-ai-15, [source](https://arxiv.org/abs/2611.19530) |
| Best public proof: Fabio Valentini, NQ, took four podium quarters in an official real-money contest | likely, known from outside | NQ, n 4 | +68.6%, +89.5%, +218.3%, +169.7% in a quarter | Shows it can be done at high risk; no drawdowns or other quarters shown, so not a track record |  | k-pros-09, [source](https://www.worldcupchampionships.com/world-cup-trading-championship-historical-standings) |
| AI strategy gains vanish when tested on many stocks and 20 years | likely, known from outside | stocks | 2000-2024, no significant alpha; too shy in up years, too bold in down years | A short, hand-picked AI backtest means nothing |  | k-ai-16, [source](https://arxiv.org/abs/2505.07078) |
| Chart-reading models mostly follow the past trend, not the evidence shown | likely, known from outside | stocks | the weight on the evidence was zero or had the wrong sign | A nice chart story is not a signal |  | k-ai-19, [source](https://arxiv.org/abs/2606.17423) |
| An odds change helps only if more than half of it is real information, so halve it | idea, we use it | general | Brier gain = change squared x (2 x real share - 1); arithmetic, checked by simulation | Halving breaks even at a quarter real instead of half |  | k-ai-23, `research/flowbase/k-ai/RESULT.md` |
| Write down before the entry which events are a reason to exit and which are not | idea, we use it | general | Axia desk rule, no number | No list means no trade in the routine |  | k-pros-30, [source](https://axiafutures.com/blog/how-to-build-exit-trading-strategy/) |
| More thinking can make odds worse | idea, known from outside | general, n 300 | the longest-thinking model had the largest calibration error, 0.395 | One pass, then write the number |  | k-ai-21, [source](https://arxiv.org/abs/2512.16030) |
| Claude overtrades: it wanted a trade on 226 of 240 blind charts | idea, known from outside | NQ, n 240 | 94% traded; the prompt also rewarded trading, so part of it is the setup | Pass is the default and a trade must clear a written gate |  | k-ai-05, `research/quant/x-blind/RESULT.md` |
| Of about 45 setups told in 174 podcast episodes, only 17 were clear enough to code | idea, known from outside | general, n 45 | 21 drawn by eye, 8 need order book data, 17 codable | If a stranger could not place the same entry it cannot be tested; how the 17 did is paywalled, not read |  | k-pros-12, [source](https://whatworksintrading.substack.com/p/i-turned-174-episodes-of-a-trading) |
| Trading-robot contest winners (reinforcement learning) did not beat buy and hold | idea, known from outside | stocks, n 3 | 2023 winners +1.1 to +3.5% vs Dow +5.4% over 3 weeks | No reason to train a self-learning robot on our small data |  | k-ai-25, [source](https://arxiv.org/abs/2504.02281) |
| Adding more reasons made the morning plan worse, not better | idea, known from outside | NQ | all 13 inputs stacked scored below the lean plan | One or two named reasons, then stop |  | k-ai-07, `research/discretion/d-read/RESULT.md` |
| In a top-level return contest even a strong model explains only 1-2% of the moves | idea, known from outside | stocks | Jane Street contest write-up: R2 about 0.01; daily relearning was the largest gain | Real edges are tiny and need thousands of trades |  | k-ai-27, [source](https://github.com/evgeniavolkova/kagglejanestreet) |
| Machine learning earns money in funds that spread thousands of small stock bets | idea, known from outside | stocks | Numerai 2024: +25.45% net, Sharpe 2.75 (its own numbers) | That is breadth and hedging, not one futures trade a day |  | k-ai-28, [source](https://blog.numer.ai/jpmorgan-secures-500m-capacity/) |
| If nothing follows through in the first 3 or 4 tries, stop for the day | idea, known from outside | general | one Treasury trader | Used as a stop rule; our nearest test (T3) found no value in the opposite, pressing |  | k-pros-32, [source](https://www.maoxian.com/thoughts/notes-for-chat-with-traders-episode-148) |
| Every school of tape reading agrees: pick the level first, then read the flow | idea, known from outside | general | 5 schools, no audited results from any | Flow with no level is noise: no level, no trade |  | library-108, `research/discretion/d-flow/SOURCES.md` |
| Footprint thresholds (300%, 3 stacked, 9 lots) are habits, not research | idea, known from outside | general | no published test found | Never tune around them |  | library-109, `research/discretion/d-flow/SOURCES.md` |
| When Claude is surest, it is right more often | idea, waits for data | NQ, n 32 | +0.44R at confidence 4 (32 trades) | Not planned beforehand: only a question for the next exam |  | library-103, `research/quant/x-blind/RESULT.md` |
| Claude's blind chart reading at 10:00 showed no edge on NQ | false, tested, dropped | NQ, n 207 | +0.13 R (95% -0.06 to +0.33), failed 2 of 6 checks; -0.15 R in 2025-26 | Claude's eye alone is no reason to trade | +$12 a trade overall, but a plain opening range made +$31 on the same days | k-ai-04, `research/quant/x-blind/RESULT.md` |
| Claude can read an NQ chart better than a simple breakout rule | false, tested, dropped | NQ, n 207 | +0.13R vs +0.14R for the opening range; p 0.042 vs coin flip | Do not let Claude trade charts by eye | $12 a trade vs $31, 1 micro | library-101, `research/quant/x-blind/RESULT.md` |
| Claude's chart reading held up in the recent market | false, tested, dropped | NQ, n 76 | -0.15R in 2025-26 | The recent market is the one we would trade | -$20 a trade | library-102, `research/quant/x-blind/RESULT.md` |
| Machine learning can call NQ's daily or hourly direction | false, tested, dropped | NQ, n 15 | AUC 0.50-0.53 out of sample | A coin flip after costs |  | library-104, `research/foundry/s-ml/RESULT.md` |
| Claude's morning bias on NQ is a coin flip | false, tested, dropped | NQ | 48-49% right; none of 13 inputs helped | Keep the up/down odds between 47% and 53% |  | k-ai-06, `research/discretion/d-read/RESULT.md` |
| A model can learn which bot trades to skip | false, tested, dropped | NQ | cut money | Do not add a learned skip filter |  | library-105, `research/foundry/s-ml/RESULT.md` |
| A learned exit beats the fixed target | false, tested, dropped | NQ | walk-forward, not adopted | Leave the exits alone |  | library-106, `docs/TESTED_AND_REJECTED.md` |
| An automatic regime label beats always saying 'normal day' | false, tested, dropped | NQ | 52% vs 56% | Do not switch bots on a regime model |  | library-107, `docs/TESTED_AND_REJECTED.md` |

## 10. News

Releases, the Fed, earnings.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| AI reading of stock headlines worked, then faded as it got popular | likely, known from outside | stocks | Sharpe 6.5 (end 2021), 3.7 (2022), 2.3 (2023), 1.2 (early 2024) | An edge everyone can copy has a short life |  | k-ai-24, [source](https://arxiv.org/abs/2304.07619) |
| After an 8:30 release a pro waits out the first one or two minutes | idea, known from outside | general | one trader, Treasuries | Reader makes no read for 2 minutes after a release |  | k-pros-22, [source](https://www.maoxian.com/thoughts/notes-for-chat-with-traders-episode-148) |
| CPI and jobs-day moves go on in the afternoon | idea, tested, dropped | NQ | PF 1.29 / 3.04 / 1.39 / 1.09, 0.23 trades a week | Positive everywhere but too rare to tell from luck |  | library-113, `docs/TESTED_AND_REJECTED.md` |
| Trading the 08:30 release-hour range break pays | false, tested, dropped | NQ | PF 1.12 / 0.53 / 1.12 / 1.51 | Closed | -$175 a month in 2026 H1 | library-110, `research/foundry/s-events/RESULT.md` |
| The 10:00 ISM range break pays | false, tested, dropped | NQ | PF 0.92 / 1.11 / 2.30 / 4.31 | 2021-25 flat, ES lost | +$1 a month in 2021-25 | library-111, `research/foundry/s-events/RESULT.md` |
| Fading or following the second move after CPI and jobs works | false, tested, dropped | NQ, n 69 | PF 0.32 / 0.12 / 0.00 | Closed |  | library-114, `docs/TESTED_AND_REJECTED.md` |
| The day after the Fed follows the Fed-day move | false, tested, dropped | NQ | loses 3 of 4 periods | Closed |  | library-112, `research/foundry/s-events/RESULT.md` |

## 11. The data

What we have, what we miss, where to get it.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Free daily S&P dealer gamma since 2011 is already in the repo and updates itself | likely, we use it | ES | one number a day after the close; file opened 2026-12-25 | Enough for a day label; nothing to buy | $0 | k-options-39, [source](https://squeezemetrics.com/monitor/static/DIX.csv) |
| We have 91 real NQ flow sessions and every one is already used | likely, we use it | NQ, n 91 | 2026-07-23 to 11-26 | They can suggest, never prove |  | library-115, `research/day-1215-flow/RESULT.md` |
| The flow file in the main branch holds 43 full US sessions, not all 91 | likely, we use it | NQ, n 43 | 43 full sessions; the rest sit on branch of-days | Load both before you quote a sample size |  | library-128, `research/flowbase/SKEPTIC.md` |
| No NQ order flow before November 2025 exists on our side | likely, we use it | NQ | PC ticks start Nov 2025 | No order flow rule can be checked on 2021-25 |  | library-116, `research/foundry/orderflow/RESULT.md` |
| NQ prices in our long files are shifted at every contract roll | likely, we use it | NQ | up to 3,979 points above the real price in old years | Round numbers and percent moves need the real contract price |  | library-129, `data/NQ_rolls.json` |
| Free gamma pages show S&P and QQQ walls and flip, delayed; none we found covers NDX | likely, known from outside | general | delay not stated; per-strike index data is paid | Reading only; no history to test | $0 to look | k-options-40, [source](https://flashalpha.com/articles/free-gex-data-gamma-exposure-levels-any-ticker) |
| Cboe's free delayed option chains refused this machine | likely, known from outside | general, n 3 | HTTP 403 for NDX, SPX and QQQ on 2026-12-25 | Off limits by our rule; no workaround |  | k-options-41, [source](https://cdn.cboe.com/api/global/delayed_quotes/options/_NDX.json) |
| The PC holds about 160 unseen NQ flow sessions | likely, waits for data | NQ, n 160 | Nov 2025 to Jul 22 2026 | One owner step at the PC unlocks the verdict on 23 rules |  | library-117, `research/day-1215-flow/RESULT.md` |
| Zero days of order book depth were ever recorded here | likely, waits for data | NQ, n 0 | 0 depth days as of 12-15 | Every day not recorded is lost |  | library-118, `research/day-1215-flow/RESULT.md` |
| Delta guessed from price bars stands in for real delta | idea, we use it | NQ | r 0.71 per 5m bar, weaker over an hour | Fine for a rough look, never for a verdict |  | library-119, `research/day-1215-flow/RESULT.md` |
| The cloud often has no overnight prices when the morning plan is written | idea, known from outside | NQ | PC bars arrive after 17:05 ET; the 12-24 plan was written blind | No fresh price means no trade and no odds; a 08:30 bar push would fix it |  | k-ai-36, `research/discretion/journal` |

## 12. The memory

What was tested before, so it is not tested twice.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| The old proof test could not pass even a real edge | likely, we use it | NQ, n 18,036 | 0% of planted edges passed, even PF 1.50 | Use the CG-1 bar; it lets through about 1 lucky rule in 128 |  | library-125, `research/foundry/s-gatecheck/RESULT.md` |
| Our bar finds a small edge only at high trade counts | likely, we use it | NQ | PF 1.20 found 11% / 28% / 62% at 1 / 3 / 10 trades a week | A 'no' on a rare setup is weak evidence |  | library-126, `research/foundry/s-gatecheck/RESULT.md` |
| AI backtests on dates the model has read about are inflated | likely, known from outside | stocks | after the training cutoff return fell 50-72% and Sharpe 51-62% | Only plans written before the open or masked charts count |  | k-ai-17, [source](https://arxiv.org/abs/2510.07920) |
| Twelve academic flow rules (D01-D12) are frozen and wait for the PC's year | likely, waits for data | NQ, n 12 | written before any run | Do not change or re-run them on NQ |  | library-124, `research/discretion/d-flow/PREREG.md` |
| Eleven textbook flow rules (S01-S11) are frozen and wait for the PC's year | likely, waits for data | NQ, n 11 | 0 look good in the smoke | Do not change or re-run them on NQ |  | library-123, `research/foundry/orderflow/RESULT.md` |
| Order flow exits protect the bots' profit | false, tested, dropped | NQ, n 22 | 22 tests, 0 pass, best raw p 0.17 | They cut the 5-8R runners | -$3.9k to -$6.6k | library-121, `docs/TESTED_AND_REJECTED.md` |
| Our own machine learning found no edge on NQ: 5 models, 15 variants, none passed | false, tested, dropped | NQ, n 15 | unseen AUC 0.50-0.53; the one hot streak came after losing years | Do not rerun price-bar models; new data is the only new chance | hot streak +$2,170 a month in one window, losses in 2021-25 | k-ai-08, `research/foundry/s-ml` |
| The last 30 minutes do not reliably follow the day on NQ, with or without a gamma filter | false, tested, dropped | NQ | gamma switch PF 0.92 in 2021-25 | Never retest without intraday gamma data | -$7,732 in 2021-25 at $250 a trade | k-options-13, `research/foundry/s-momentum/RESULT.md` |
| Going with a 1%+ day from 15:50 to 16:00 (leveraged ETF window) loses on NQ | false, tested, dropped | NQ | PF 0.89 / 0.75 / 0.23 / 2.14 by period | Do not chase the close | -$1,929 in 2021-25 at $250 a trade | k-options-14, `research/foundry/s-tod/RESULT.md` |
| Using dealer gamma to choose breakout or fade days failed on NQ | false, tested, dropped | NQ | 2026 H1 PF 1.5, then 0.87; 2021-24 0.92 | Closed | -$11.9k in 2021-24 | k-options-15, `docs/TESTED_AND_REJECTED.md` |
| Fading the month-to-date move into month end (pension flow) loses on NQ | false, tested, dropped | NQ | 2021-25 PF 0.59; Jan-Jun and Jul-Nov 0.0 | Closed | -$2,738 in 2021-25 | k-options-17, `research/factory/month_end_flow/CARD.md` |
| Order flow filters make the live bots better | false, tested, dropped | NQ | 40+ versions, 0 pass | Stop testing flow filters on the bots | -$3.7k to -$8.8k | library-120, `research/foundry/orderflow/PREREG.md` |
| 66 textbook quant ideas were tried in one hunt | false, tested, dropped | NQ, n 66 | 0 pass | Do not repeat them |  | library-127, `docs/TESTED_AND_REJECTED.md` |
| None of 32 sit-out rules helped the bots | false, tested, dropped | NQ, n 32 | 0 of 32 passed | Claude's opinion must not switch a bot off |  | k-ai-34, `research/discretion/d-skip/RESULT.md` |
| Twenty-three taught order flow setups come with audited results | false, tested, dropped | general, n 23 | 0 of the sources publishes any | Treat every course claim as a guess |  | library-122, `research/day-1215-flow/PLAYBOOK.md` |
| Gamma as a filter or size dial on LIT and ATLAS never helped | false, tested, dropped | NQ | 40 daily-signal filters, 0 candidates | Leave the bots alone |  | k-options-16, `docs/TESTED_AND_REJECTED.md` |
| Triple-witching and OpEx-week trades have no edge on NQ or ES | false, tested, dropped | NQ | witching week NQ PF 1.28 / 0.38 / 1.07 / 1.41, p 0.51 | Closed |  | k-options-18, `docs/TESTED_AND_REJECTED.md` |

## What the skeptic changed

| claim | change | why |
|---|---|---|
| library-003 | effect: sign autocorrelation falls about like tau^-0.5 -> sign autocorrelation falls about like tau^-0.6 (London stocks) | the paper's own summary gives 0.6, not 0.5 |
| library-009 | grade: D -> C; status: rejected -> waiting; effect: PF 0.54 in the 91-session smoke -> PF 0.54 in 53 trades on 89 in-sample days (5-minute smoke) | S01-S11 are frozen and wait for the PC year; RESULT.md calls this 5-minute smoke 'never a verdict', so it is not proven false; and the smoke used 89 days, not 91 |
| library-012 | grade: D -> C; status: rejected -> waiting | 9 trades cannot show anything false; the playbook says the PC run is pending |
| library-014 | grade: D -> C; status: rejected -> waiting; effect: PF 0.52 -> PF 0.52 in 76 trades on 89 in-sample days (5-minute smoke) | S01-S11 are frozen and wait for the PC year; RESULT.md calls this 5-minute smoke 'never a verdict', so it is not proven false. The bar-only version (library-015) stays false |
| library-016 | grade: D -> C; status: rejected -> waiting | 16 trades; S01-S11 are frozen and wait for the PC year; RESULT.md calls this 5-minute smoke 'never a verdict', so it is not proven false |
| library-029 | claim: Using ten book levels forecasts further ahead than the best quote -> Ten book levels explain the price move of the same moment better than the best quote alone; effect: useful horizon about 2 price changes -> fit improves with each level, 6 Nasdaq stocks; same moment, not a forecast | the linked paper fits the SAME-moment price change; the 'horizon of 2 price changes' is from another paper (Kolm et al. 2023), not from this link |
| library-030 | effect: out-of-sample R2 below zero at 1 minute -> out-of-sample R2 -0.37% (own flow) and -0.10% (with other stocks) at 1 minute; about 100 US stocks, 2017-2019 | number read in the paper's Table 8 |
| library-057 | grade: D -> C | 19 trades (5 against 14), called noise-sized by its own report; the wider 'filters fail' claim is library-120 |
| library-073 | n: 411 -> 456; effect: passed 6 of 6 gate checks, 1.7 trades a week -> passed 6 of 6 gate checks, 1.7 trades a week; PF 1.45 in 2021-25, 1.11 in Jul-Oct 2026; money: about $320 a month at $250 risk -> $263 a month in 2021-25, $95 in Jul-Oct 2026, $319 over all years, at $250 risk | 411 is the older cell with news days in; the tested rule has 456 trades, and the $320 average leans on two very good months in Oct-Dec 2026 |
| library-083 | claim: Flow in one stock helps forecast another -> Flow in other stocks helps forecast a stock, only for minutes and before costs; effect: mostly explained by its own flow; fades fast -> better than own flow alone, but out-of-sample R2 stays below zero (-0.10%) and fades fast | the 'explained by its own flow' result is about the same moment; for forecasts the paper finds the opposite |
| library-086 | grade: B -> C; n: 29 -> 10; effect: median 0 ticks per fill, +4 per signal (29 fills) -> 10 signals, 29 fills: median 0 ticks per fill, +4 per signal; planning number 7 to 8 ticks; money: $3.50 to $4 a micro on an entry -> plan $3.50 to $4 a micro on an entry | fills of one signal are one event, so n is 10; and the $ is the planning number, not the median next to it |
| library-088 | grade: B -> C; n: None -> 1 | send times come from the only day whose order log reached the cloud (12-09) |
| library-097 | money: -$9 to -$29 a month at 20% -> -$9 to -$29 a month in 2026, +$14 to +$23 in 2021-25, at 20% of the room | the source shows a gain in 2021-25, which the line left out |

## Lanes in this build

k-ai (36), k-options (41), k-pros (32), library (129)
