# WHY: When do intraday fades / absorption / mean-reversion setups on NQ/ES work, and when do they fail?
> Note (lead lane, added after the fact): this file was written by a helper in parallel and finished after DESIGN.md was committed. The hypotheses that count are DESIGN.md H1-H8 + L, fixed before any result. The extra ideas below (VIX1D/VIX, last-90-minute fades under negative GEX, mid-band VIX, wide prior day favouring fades) were NOT pre-registered and were not used to select anything; the post-hoc tercile tables in explore.json cover some of them descriptively.


Research note, 2026-12-15. Plain language, short bullets. Every claim has a link.
Anything I could not back with a source is marked **unsourced/opinion**.

**Bottom line in one paragraph.** Fading works best on quiet, two-sided days, when options dealers are likely
*long* gamma (they buy dips and sell rallies for hedging reasons) and no big news is scheduled. Fading loses money on
trend days, open-drive days and news days, and when dealers are likely *short* gamma (they chase price). In that case
the late-day move tends to keep going in the direction of the day. The strongest academic evidence is about the
*sign of dealer gamma* and about *high-volatility / news days*. The evidence on 0DTE options is mixed. Most say they
do not make the market wilder, and some say they calm it. Order-flow educators are useful for tactics, but they offer
no statistics on when absorption fails.

---

## 1. Dealer gamma: the main "why"

**The mechanism**
- When dealers hold options that leave them *long gamma*, hedging forces them to buy as price falls and sell as it
  rises. That dampens moves. When they are *short gamma* they must sell into drops and buy into rallies, which
  magnifies moves. SqueezeMetrics GEX white paper (2016, rev. 2017): "a GEX figure that is positive implies that
  option market-makers will hedge their positions in a fashion that [stifles] volatility (buying into lows, selling
  into highs). A GEX figure that is negative implies the opposite ... magnifying market volatility."
  https://slopeofhope.com/wp-content/uploads/2020/11/GEX-white_paper.pdf (copy of the sqzme.co paper)
- The same paper's chart shows "the exponential increase in volatility as GEX trends below zero, and the gradual
  tightening of the distribution as GEX rises." It also says "Like low VIX, high GEX predicts low volatility." (same
  link). This is about next-day *volatility size*, not direction.

**Academic evidence on the sign**
- Baltussen, Da, Lammers & Martens, "Hedging demand and market intraday momentum," JFE 142 (2021). They studied
  futures across asset classes from 1974 to 2020. The rest-of-day return predicts the last 30 minutes (intraday
  momentum). Splitting by the sign of dealer gamma: "intraday momentum is much more pronounced on negative NGE days.
  On days with positive NGE, however, there is no significant intraday momentum." Their gamma proxy is built like
  SqueezeMetrics' GEX, and they say they verified SqueezeMetrics' numbers as "virtually identical" for 2002 to 2017.
  They also note that NGE is "on average positive for most days."
  https://www3.nd.edu/~zda/intramom.pdf ;
  https://econpapers.repec.org/RePEc:eee:jfinec:v:142:y:2021:i:1:p:377-403
  - In dollar terms, positive gamma *removes the trend-following edge*. The authors argue it could produce
    "no market intraday momentum or even intraday reversals." For the index, the published result is "no
    significant momentum." It is not a proven, strong reversal.
- Barbon & Buraschi, "Gamma Fragility" (working paper). On a stock-level panel, *negative* gamma imbalance goes with
  intraday momentum and *positive* gamma imbalance goes with intraday reversal. The effect is stronger when the
  underlying is illiquid. The imbalance is also linked to flash crashes.
  https://abarbon.com/papers/gamma-fragility ; https://www.alexandria.unisg.ch/261487
- Barbon, Beckmeyer, Buraschi & Moerke (option and leveraged-ETF rebalancing). Hedging can cause "either return
  momentum or reversal depending on the sign and size of the hedging imbalance." They find a strong reversal in the
  last 30 minutes when the initial gamma imbalance is large and positive. https://papers.ssrn.com/abstract=3925725
- Ni, Pearson & Poteshman, "Stock price clustering on option expiration dates," JFE 78 (2005). Optionable stocks
  tend to close near strike prices on expiration days. They attribute this mostly to delta-hedge rebalancing by
  market makers, plus some manipulation. Pinning is a "price is attracted to a level" effect that favors fades
  toward big strikes on expiry days.
  https://econpapers.repec.org/RePEc:eee:jfinec:v:78:y:2005:i:1:p:49-87 ;
  https://www.cxoadvisory.com/equity-options/stock-price-pinning-at-options-expiration

**Vendor views (SpotGamma)**
- Above the "Zero Gamma" level dealers are "generally long gamma, stabilizing the market." Below it they are short
  gamma and amplify volatility. "Markets with high positive gamma tend to be mean reverting with a smaller trading
  range." In negative gamma, "moves tend to extend and reversals are sharper ... mean reversion is penalized."
  https://spotgamma.com/gamma-exposure-explained/ ; https://spotgamma.com/negative-gamma-explained/ ;
  https://support.spotgamma.com/hc/en-us/articles/15214378926355-Market-Gamma
- Caveat from SpotGamma itself: public GEX estimates are "a rough proxy that often mislabels the regime." Treat
  them as "regime awareness, not a signal." (same link)
- Reuters, Dec 2023: VIX was near a 4-year low around 12, and dealers' positive gamma was said to have "kept the lid
  on volatility" ahead of a record expiration.
  https://investing.com/news/stock-market-news/why-are-us-stocks-sluggish-some-blame-a-looming-5-trillion-options-expiration-3255015

**Caveats that matter for $**
- GEX assumes customers buy puts and sell calls. If real positioning differs, the sign is wrong (Baltussen et al.
  footnote 8: OTC put buying and call selling are missing from the data). https://www3.nd.edu/~zda/intramom.pdf
- An independent blogger's test of GEX/DIX against 1-month returns was later *retracted for a data error*. Public
  backtests of these indices are unreliable. https://confirmsignal.substack.com/p/testing-squeezemetrics-gex-and-dix
- DIX (dark-pool short-volume ratio) is a *flow/direction* measure, not a volatility-regime measure. Its claimed link
  to intraday reversal is not established in anything I could source. Description:
  https://github.com/jensolson/Dark-Pool-Buying (links the SqueezeMetrics "Short is long" PDF). Treating it as a
  regime filter for fades is **unsourced/opinion**.

**Does positive gamma predict next-day intraday reversal or a smaller range?**
- Smaller range / lower volatility: yes, according to the SqueezeMetrics paper (chart-based) and SpotGamma (vendor).
  The academic support is indirect.
- Next-day intraday *reversal*: the index-level academic evidence is "momentum disappears" (Baltussen et al.), not a
  strong reversal. The stock-level evidence shows reversal (Barbon & Buraschi). Expect a modest edge for fades,
  driven mostly by fewer runaway losers. That reading is **opinion** grounded in the papers above.

---

## 2. 0DTE options since 2022

- **Size.** SPX 0DTE grew from about 5% of SPX options volume in 2016 to over 40% after Tue/Thu expiries were
  added, averaging about 50% in Aug 2023.
  https://www.cboe.com/insights/posts/volatility-insights-evaluating-the-market-impact-of-spx-0-dte-options
  Cboe (May 2025): volume grew more than five-fold over three years to almost 2M contracts a day. Retail makes up
  about 50-60% of it, and customer flow is "extremely balanced."
  https://www.cboe.com/insights/posts/0-dt-es-decoded-positioning-trends-and-market-impact
- **Dealer hedging is small (Cboe).** Net market-maker 0DTE gamma is about 0.04%-0.17% of daily S&P futures
  liquidity, and at most about 0.2%. Cboe finds "no discernible market impact." Cboe has a commercial interest here.
  (both Cboe links above)
- **Dampening evidence.** Dim, Eraker & Vilkov, "0DTEs: Trading, Gamma Risk and Volatility Propagation" (SSRN
  4692190): high 0DTE open-interest gamma "does not propagate past volatility" and is linked to *lower* intraday
  realized volatility. https://www.maths.ox.ac.uk/node/67396 ; https://ssrn.com/abstract=4692190
  Adams et al.: S&P volatility is about 60 bp (annualized) lower on days with 0DTE trading, and dealer hedging needs
  shift in the dampening direction.
  https://quantpedia.com/do-sp500-0dtes-options-increase-market-volatility/?a=6080
  MSCI: more short-dated options did not raise market volatility.
  https://www.msci.com/research-and-insights/blog-post/why-more-short-dated-options-did-not-increase-market-volatility
- **Amplifying evidence.** Brogaard, Han & Won: a one-standard-deviation rise in 0DTE volume goes with about 14%
  higher S&P daily volatility (press coverage).
  https://www.bloomberg.com/news/articles/2023-05-18/zero-day-options-are-reordering-the-way-the-stock-market-behaves
  Bank of England blog summary: the evidence is mixed, and JPM warned that a 0DTE unwind could turn a 5% drop into a
  25% drop (tail-risk scenario).
  https://bankunderground.co.uk/2024/12/04/zero-day-options-and-financial-market-vulnerability/
- **"Reversal-ridden" market.** Bloomberg (Aug 2023) linked 0DTE growth to more intraday reversals.
  https://www.bloomberg.com/news/articles/2023-08-14/zero-day-options-cement-presence-in-reversal-ridden-stock-market
- **VIX1D** launched April 24, 2023. It measures expected S&P volatility for the current day, using 0- and 1-day
  SPX options.
  https://ir.cboe.com/news/news-details/2023/Cboe-Global-Markets-Launches-1-Day-Volatility-Index-Designed-to-Measure-Volatility-Over-Current-Trading-Day-04-24-2023/default.aspx
  It jumps about 61% on average the day *before* CPI/FOMC and falls about 25% on the announcement day. It is an
  event-risk gauge. https://www.cboe.com/insights/posts/how-the-vix-1-d-index-performance-compares-to-the-vix-index-and-other-volatility-indices-in-11-charts
- **Takeaway for fades.** The weight of evidence is that 0DTE does not systematically make the cash session trendier
  and may calm it. The tail risk is a one-sided 0DTE book on a shock day. **Opinion:** the post-2022 regime is
  probably slightly friendlier to fades on non-event days, and it is still unsafe on event days.

---

## 3. Volatility regimes (VIX, term structure, VVIX)

- Gao, Han, Li & Zhou, "Market intraday momentum," JFE 129 (2018), SPY 1993-2013: the first half-hour return predicts
  the last half-hour. The effect is **stronger on more volatile days, higher-volume days, recession days, and days
  with major macro news releases.** These are the days fades are most likely to get run over.
  https://ideas.repec.org/a/eee/jfinec/v129y2018i2p394-414.html
- Zarattini, Aziz & Barbon, "Beat the Market" (2024/25): an intraday *momentum* strategy on SPY that trades breaks
  of a "noise area" built from the last 14 days' typical moves. It is profitable from 2007 to 2024 (Sharpe about
  1.33, backtest). The mirror image is that fades *inside* the noise band are the ones that make sense.
  https://www.sfi.ch/de/publications/n-24-97-beat-the-market-an-effective-intraday-momentum-strategy-for-s-p500-etf-spy
- Regime-switching work finds that intraday momentum's effectiveness "is contingent upon volatile market regimes."
  https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content
- VIX predicts future realized volatility (Cboe correlation of about 0.75), but it tracks *past* realized volatility
  even more closely (about 0.85). GEX adds information beyond it (SqueezeMetrics paper, link in section 1).
- VIX term structure: backwardation (front implied vol above longer-dated) happens less than 20% of the time since
  2010 and goes with big selloffs.
  https://www.cboe.com/insights/posts/inside-volatility-trading-is-vix-backwardation-necessarily-a-sign-of-a-future-down-market
  A VIX/VIX3M at or above 1.0 is the common "inverted" threshold.
  https://www.tradingview.com/script/lcaTlnXu-VIX-Term-Structure-IV-RV-Regime-Monitor-VolIndex-Lab/
  **I found no peer-reviewed study** that ties VIX/VIX3M, VIX9D/VIX or VVIX directly to intraday fade vs. trend
  outcomes. Using them as fade filters is **unsourced/opinion** that rests on the Gao et al. "volatile days = momentum"
  result.

---

## 4. Range days vs. trend days; news days

**Market Profile (Dalton, *Mind Over Markets*)**
- The open-drive is the highest-confidence open. It usually comes from participants who decided before the bell, and
  price auctions one way with little rotation back. Fading it is the classic losing trade.
  https://bullbear-university.blogspot.com/2013/09/anticipating-trading-days-market.html ;
  https://therighttrader.com/learn/trading-strategies/opening-drive
- Trend day: the open is near one extreme and the close near the other, and range extension is more than 2x the
  initial balance. On trend days, "initial balance has little relevancy," so IB-edge fades fail.
  https://time-price-research-astrofin.blogspot.com/search/label/Value ;
  https://nexusfi.com/a/market-structure/market-profile-day-types
- Responsive activity (fading back toward value) works on balance / normal days. Initiative activity (range
  extension with follow-through) marks the days not to fade. https://en.wikipedia.com/wiki/Market_profile ;
  https://www.luxalgo.com/library/concept/day-type-taxonomy.md (secondary summaries of Dalton/Steidlmayer)

**Order-flow educators**
- Jigsaw / Axia (Richard Bailey) show absorption at the day's low working: "a few hundred contracts on the bids but a
  few thousand trade there," then "the market couldn't continue down." They advise waiting for confirmation rather
  than fading blind. https://www.jigsawtrading.com/blog/order-flow-absorption-market-reversals
- Jigsaw intro deck: trend days are "problematic" for order-flow reading. Pullbacks on trend days show *lack* of
  volume and delta, so they are not reversals.
  https://jigsawtrading.com/wp-content/uploads/2014/02/IntroductionToOrderFlow.pdf
- Stacked imbalances tend to continue, not reverse. Do not fade them without separate absorption or delta failure at
  the same zone. https://nexusfi.com/a/strategies/advanced-footprint-chart-patterns
- Absorption is a hypothesis to be confirmed by what price does next, not a signal from volume alone.
  https://www.fxstreet.com/education/order-flow-absorption-how-to-tell-it-from-a-stalled-move-202612021935
- I could not find written guidance from Michael Valtos (Orderflows) or Trader Dale on news-day failure in the time
  box. The common educator rule of "no absorption fades into or right after CPI/FOMC/NFP prints" is
  **unsourced/opinion** here, though it fits Gao et al. (news days are momentum days).

**News days**
- Macro-news days show stronger intraday momentum (Gao et al., link above).
- FOMC: realized volatility and volume are *lower* in the hours before the announcement and jump at the release.
  Pre-FOMC drift is about 20 bp. Morning fades before a 14:00 FOMC may work, and fades after the release are risky.
  https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr512.pdf
- Pre-announcement returns also show up for NFP, GDP and ISM in later work.
  https://www.nber.org/system/files/working_papers/w25817/revisions/w25817.rev1.pdf
- CPI and NFP are released at 08:30 ET, *before* the cash open. Their shock is partly in the overnight range by
  09:30. Whether the RTH session then trends or reverts is **unsourced** (not found in the time box).

---

## 5. Overnight range / inventory

- I found **no rigorous published study** of NQ/ES overnight range vs. ATR. What exists are vendor and indicator
  claims:
  - A small overnight range relative to average daily range means "expansion still ahead," a higher chance of a
    range-expansion day. https://in.tradingview.com/script/mOIFHBMY-Overnight-Range-Trend-Day-Probability/
  - A wider-than-average overnight range often precedes trending RTH days. A claimed 96% of RTH sessions touch the
    overnight high or low, with no stated method.
    https://nexusfi.com/a/data/pre-market-data-overnight-session-analysis
  - When the day's range is already above average, further extension is less likely and mean reversion more likely.
    https://nexusfi.com/a/indicators/average-daily-range-adr
  - NQ-specific overnight-to-AM range multipliers come with the warning not to apply them to other instruments.
    https://ru.tradingview.com/script/lVGDWz4p-NQ-OVN-AM-Amplitude/
- Inventory logic (Market Profile): if overnight inventory is heavily one-sided, the open often "corrects" it first,
  which gives an early fade toward the prior close. **unsourced/opinion** (Dalton concept, not located online in the
  time box).
- **Net:** the sources disagree. A small overnight range may mean the RTH range is *still to come*, which is bad for
  fading the overnight extremes. A large overnight range may mean the move is used up, which is good for fades, or
  that a trend is starting. This has to be tested on our own data.

---

## Testable regime hypotheses (pre-09:30 ET information only)

Each rule uses only values known before the open. "Fades pay more" means the fade/absorption strategy's net $ per
trade and win rate are higher on flagged days than on unflagged days.

1. **H1 GEX level.** Fades pay more, and fade stop-outs beyond 1x stop are rarer, when prior-day SqueezeMetrics GEX
   is above its trailing 252-day median. Fades pay less, or lose, when GEX is below zero.
   *Source:* SqueezeMetrics GEX paper; Baltussen et al. 2021 (no momentum on positive-NGE days); SpotGamma.
2. **H2 GEX sign as the late-day filter.** When prior-day GEX is negative, the last-hour move continues the day's
   direction, so fading in the last 90 minutes loses. When GEX is positive, the continuation is absent.
   *Source:* Baltussen et al. 2021, Table 7; Barbon & Buraschi "Gamma Fragility."
3. **H3 Event days.** On CPI, NFP and FOMC days, fades pay less and have a fatter loss tail than on non-event days.
   For FOMC, the effect is concentrated after 14:00 ET. *Source:* Gao et al. 2018 (momentum stronger on macro-news
   days); Lucca & Moench (vol jumps at the FOMC release).
4. **H4 VIX1D event premium.** When prior-close VIX1D / VIX is above its trailing 80th percentile (the market prices
   a big day), fades pay less. *Source:* Cboe VIX1D study (VIX1D spikes before CPI/FOMC); Gao et al. (volatile days
   = momentum).
5. **H5 Term-structure inversion.** When prior-close VIX/VIX3M ≥ 1.0 (backwardation) or VIX9D/VIX > 1.0, fades pay
   less and day ranges exceed ATR more often. *Source:* Cboe on backwardation going with big selloffs; Gao et al.
   The direct link is **unsourced/opinion**.
6. **H6 VIX / VXN level.** Fades pay more in a middle band of VIX (for example between its trailing 20th and 70th
   percentile) than in the top decile. In the top decile momentum dominates. In the bottom decile ranges are too small
   for fades to cover costs. *Source:* Gao et al. (high-vol days = momentum); SqueezeMetrics (low VIX = low vol).
   The bottom-decile half is **opinion**.
7. **H7 VVIX.** When prior-close VVIX is above its trailing 80th percentile, fades pay less. Unstable vol-of-vol goes
   with gap-and-go sessions. **unsourced/opinion** (no study found), included as a cheap test.
8. **H8 Prior-day range.** After a prior-day NQ range above 1.5x its 20-day ATR, fades pay *more* today (range
   exhaustion, mean reversion in range). After an inside or narrow day (< 0.6x ATR), fades pay less (expansion due).
   *Source:* NexusFi ADR note (above-average range implies reversion); Zarattini et al. noise-area logic. Weak
   sourcing.
9. **H9 Overnight range at 09:30.** If ONH-ONL at 09:30 is below 0.35x the 20-day ATR, fading the overnight high or
   low pays less (RTH expansion still to come). If it is above 0.7x ATR, fading the overnight extremes pays more.
   *Source:* TradingView "Overnight Range & Trend-Day Probability"; NexusFi overnight analysis. Conflicting, so test
   both directions.
10. **H10 Combined "fade-friendly" score.** A day scores fade-friendly when GEX > median, it is not a CPI/FOMC/NFP
    day, VIX/VIX3M < 0.95, and VIX1D/VIX is not elevated. On those days fade net $ should beat all other days by a
    margin larger than any single filter alone. *Source:* combination of H1, H3, H4 and H5; the combination itself is
    **opinion**.

**Testing caveats.** GEX history comes from the SqueezeMetrics download, which is a modeled estimate and was
re-estimated over time. Check for look-ahead: use the *published prior-close* value only. Expect most days to be
positive-GEX (Baltussen et al. footnote 8), so "above median" is a more balanced split than "positive." VIX1D only
exists from 2023 onward (with Cboe backfill to May 2022), so H4 has a short sample.
