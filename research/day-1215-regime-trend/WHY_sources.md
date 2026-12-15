# Why intraday momentum and trend days in NQ/ES work, and when they stop (2020-2026): sources

Compiled 2026-12-15 by web research. "Verified" means I read the number in the primary PDF or the publisher's page. "Snippet" means it came from a search abstract or a secondary summary only. "Unverified" means I could not confirm it.

## 1. Gao, Han, Li, Zhou: market intraday momentum
- **Gao, Han, Li, Zhou, "Market intraday momentum", JFE 129(2):394-414, 2018.** https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414 . The working-paper PDF is "Intraday Momentum: The First Half-Hour Return Predicts the Last Half-Hour Return", Dec 2015: https://c.mql5.com/forextsd/forum/173/intraday_momentum_-_the_first_half-hour_return_predicts_the_last_half-hour_return.pdf (verified, WP version).
  - **Definition.** The sample is SPY, 1993-2013, split into 13 half-hour bars. r1 runs from the **previous day's 16:00 close to 10:00 ET**, so it includes the overnight gap. r13 runs from 15:30 to 16:00. The regression is r13 = a + b*r1. The scaled slope is 6.94, with **in-sample R² = 1.6%**. Adding r12 (15:00-15:30) raises R² to 2.6%. **OOS R² is 1.2%** for r1 alone and 1.8% combined. A sign-of-r1 timing strategy earned 6.67%/yr at 6.19% volatility (Sharpe about 1.08, no costs).
  - **When it is stronger (WP).** Sorted by **first-half-hour realized-vol tercile**, R² is 0.6% (low, r1 insignificant), 1.0% (mid) and 3.3% (high). Sorted by **first-half-hour volume**, R² is 1.1%, 2.3% and 3.1%. In **recessions** R² is 6.6% vs 1.0% in expansions, and the timing return is 16.79%/yr vs 2.35%. In the **2007-09 crisis** the slope is 13.6 and R² 4.1%, or 6.9% with r12. On **FOMC days** R² is 11.0% vs 2.5% on other days, with a 20.04%/yr timing return. The effect is also stronger on CPI, GDP and consumer-sentiment release days. The published JFE R² values may differ slightly; the search snippet for the published version also says 1.6%.
- **Li, Sakkas, Urquhart, "Intraday time series momentum: Global evidence and links to market characteristics", J. Financial Markets 57, 2022.** https://centaur.reading.ac.uk/95566 . Across 16 developed markets, the first half-hour predicts the last half-hour. The effect is **stronger with low liquidity, high volatility and discrete news**, and it shares a common factor across markets (snippet).
- **Decay and failure to replicate.**
  - **Rosa, "Understanding intraday momentum strategies", J. Futures Markets 42(12), 2022.** https://ideas.repec.org/a/wly/jfutmk/v42y2022i12p2218-2234.html . Abstract: with the overnight return as the predictor of the last half-hour, "**the predictability disappears in the out-of-sample period**". A threshold-gated version beats an always-on version. A secondary source says the decay is post-2013 (unverified detail).
  - **Hossain et al., E&M Ekonomie a Management, 2021.** https://dspace5old.zcu.cz/bitstream/11025/46501/1/EM_4_2021_08.pdf . The S&P 500 first-to-last half-hour effect holds overall, but was **not significant during the COVID shock** (snippet).
  - I found no 2023-2026 peer-reviewed replication on NQ/ES specifically (gap).
- **Zarattini, Aziz, Barbon, "Beat the Market: An Effective Intraday Momentum Strategy for SPY", SFI RP 24-97, 2024/25.** https://ideas.repec.org/p/chf/rpseri/rp2497.html . The "noise area" is the 14-day average move from the open, and a break of it starts the trade. Reported for 2007-2024: 19.6%/yr, Sharpe 1.33, net of assumed costs (snippet). This is the practitioner bridge between intraday momentum and opening-drive trading.

## 2. Baltussen, Da, Lammers, Martens: gamma hedging drives intraday momentum
- **"Hedging demand and market intraday momentum", JFE 142(1):377-403, 2021.** https://www3.nd.edu/~zda/intramom.pdf (verified, published PDF).
  - **Sample and result.** More than 60 futures, 1974-2020. r_LH (last 30 min) is predicted by r_ROD (prior close to 30 min before the close). For the S&P 500, r_ROD has t = 7.29 and OOS R² = 2.88%. The effect **reverts over the following days**.
  - **Table 7 (S&P futures, 1996-5/2020), conditioned on the PREVIOUS day's net gamma exposure (NGE_{t-1}).**
    - When **NGE_{t-1} < 0**, beta(x100) = 6.63 (t = 4.78) and **R² = 3.58%**.
    - When **NGE_{t-1} >= 0**, beta = 0.82 (t = 1.03) and **R² = 0.05%**, so there is no momentum.
    - Momentum is stronger the more negative NGE is (Table 8).
    - The split was 2,930 negative-NGE days and 3,158 positive ones.
    - NGE comes from SqueezeMetrics after 2017. It assumes dealers are short all puts and long all calls.
  - **Leveraged ETFs.** Rebalancing scales with (x²-x)·AUM. Markets with a larger LETF share show higher t-stats for intraday momentum, both cross-sectionally and over time (2006-2020). The paper cites Cheng & Madhavan's estimate that LETF rebalancing was 16.8% of market-on-close volume after a 1% move and 50.2% after a 5% move.
  - **Key point.** The effect is conditional on gamma sign. On positive-gamma days, dealer hedging appears to cancel the momentum from informed and rebalancing flows.

## 3. 0DTE growth and the dampen-vs-amplify debate
- **Share of SPX volume.** 0DTE was about 5% of SPX volume in 2016 and **more than 50% by Aug 2023**, according to the BIS Quarterly Review box "What could explain the recent drop in VIX?", Mar 2024: https://www.bis.org/publ/qtrpdf/r_qt2403x.htm (verified). Cboe figures:
  - Record **62.4% in Aug 2025**, with about 53% of that estimated to be retail: https://www.cboe.com/insights/posts/spx-0-dte-options-jump-to-record-62-share-in-august
  - **59% for full-year 2025**, at about 2.3M contracts/day: https://ir.cboe.com/news/news-details/2026/Cboe-Global-Markets-Reports-Trading-Volume-for-December-and-Full-Year-2025/
- **Amplify view.** Kolanovic (JPM) warned of "Volmageddon 2.0" in Bloomberg, 2023-02-15: https://www.bloomberg.com/news/articles/2023-02-15/jpmorgan-strategist-kolanovic-warns-of-volmageddon-2-0-risk-in-options-market . His near-term claim was in fact **suppression** of realized intraday vol, with tail risk of a disorderly unwind. The ECB FSR box from Nov 2023 says short-gamma hedging "might fuel ... intraday volatility spirals": https://www.ecb.europa.eu/press/financial-stability-publications/fsr/focus/2023/html/ecb.fsrbox202311_02~0cf2c71d00.en.html
- **Balanced or dampening view.**
  - **Cboe, "Much Ado About 0DTEs", 2023.** https://www.cboe.com/insights/posts/volatility-insights-evaluating-the-market-impact-of-spx-0-dte-options . Flow is close to balanced: on one sampled day, about 52k contracts bought vs 55k sold. Net MM gamma was **about $170mm to $670mm intraday**, and the intraday-vs-close-to-close realized-vol gap is in line with history (snippet).
  - **Cboe, "0DTEs Decoded", 2025.** https://www.cboe.com/insights/posts/0-dt-es-decoded-positioning-trends-and-market-impact . Net MM gamma hedging is "**at best 0.2% of SPX daily liquidity**" (snippet). Cboe is an interested party.
  - **BIS, Mar 2024.** 0DTE is unlikely to be the main cause of the low VIX. It points to dealer hedging of yield-enhancing structured products as the source of dampening (verified).
- **Observed behaviour, 2023.** SpotGamma, May 2023, citing JPM quants, BofA and Nomura: https://spotgamma.com/volmageddon-no-jpm-bofa-say-0-dte-options-are-suppressing-intraday-vol/ (verified summary).
  - JPM saw 0DTE and longer-dated options "dampening large, decisive moves" and **more intraday reversals**, with SPX stuck in a ~150-point range.
  - Nomura's McElligott said the **share of sessions where AM and PM move the same direction "plummeted"**. His explanation: 0DTE puts sold into selloffs fund same-day calls, so morning lows reverse. The exact percentage is unverified.
  - Bloomberg, Aug 2023: "Zero-Day Options Cement Presence in Reversal-Ridden Stock Market": https://www.bloomberg.com/news/articles/2023-08-14/zero-day-options-cement-presence-in-reversal-ridden-stock-market (headline only).
- **Counter-evidence and stress episodes.**
  - **Aug 5, 2024.** BIS Bulletin 95, "Anatomy of the VIX spike": https://www.bis.org/publ/bisbull95.htm . The VIX printed about 65 pre-market, and BIS puts much of that down to quote mechanics and wide put spreads, not traded flow. ORATS argues dealers were probably short gamma after Aug 2 flows turned one-sided: https://orats.com/blog/0dte-and-the-august-fifth-correction (practitioner).
  - **Apr 2025 tariff crash.** Options volume hit a record of about 101M contracts on Apr 4, with SPX down about 6% intraday: https://www.cboe.com/insights/posts/index-insights-april . Risk.net, "Disappearing dealer gamma spurs wild stock swings": https://www.risk.net/markets/7961183/disappearing-dealer-gamma-spurs-wild-stock-swings . FlashAlpha's model puts dealers deep in negative gamma before the Apr 7 open (vendor estimate, unverified).
  - A Princeton senior thesis from 2026 finds 0DTE activity is linked to intraday vol, but the gamma-feedback channel adds no forecasting power (low weight).

## 4. SqueezeMetrics GEX and DIX
- **SqueezeMetrics, "Gamma Exposure (GEX)" white paper, 2016, revised 2017.** Mirror: https://slopeofhope.com/wp-content/uploads/2020/11/GEX-white_paper.pdf (snippet; original at squeezemetrics.com).
  - **What GEX measures.** It sums per-strike gamma × open interest × 100 × spot, assuming dealers are long calls and short puts. The result is the dollars of the underlying that dealers must trade per 1% move.
  - **Claim.** Next-day SPX return dispersion is tight when GEX is high and widens sharply, the paper says "exponentially", as GEX falls toward and below zero. On this view, high GEX means pinned, mean-reverting days and negative GEX means trend and vol-expansion days.
  - **DIX** (dark-pool short-volume index; separate paper, not fetched) is claimed to be a positioning and sentiment signal. Its link to intraday trend is unverified.
- **Independent support.** BDLM 2021 used SqueezeMetrics NGE after 2017 and checked it against OptionMetrics. With prior-day NGE < 0, intraday momentum is present; with NGE >= 0, it is absent (see §2). Caveat: the sign convention for customer positioning can be wrong, and vendor GEX estimates disagree.

## 5. Volatility regimes (VIX level and term structure)
- **Gao et al.** Momentum rises steadily with first-half-hour realized vol, R² from 0.6% to 3.3% (verified, WP).
- **Li, Sakkas, Urquhart.** Momentum is stronger when volatility is high (snippet).
- **Zarattini, Aziz, Barbon.** Breakout strategies profit most in high-vol periods such as 2008, 2020 and 2022 (snippet; exact yearly split unverified).
- **VIX>20 or VIX/VIX3M>1 as a filter.** I found **no peer-reviewed study** testing it for intraday continuation. Only practitioner indicators turned up (TradingView etc.). Treat this as **unverified** and as something to test ourselves. The conceptual link is that inversion coincides with stress and negative dealer gamma.

## 6. Macro event days
- **Lucca & Moench, "The Pre-FOMC Announcement Drift", J. Finance 2015.** NY Fed SR512: https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr512.html . About 49 bp in the 24h before FOMC, 1994-2011; the 1980-2011 average is about 20 bp (snippet).
- **Kurov, Wolfe, Gilbert, "The Disappearing Pre-FOMC Announcement Drift", 2020.** https://www.skidmore.edu/economics/documents/KurovWolfeGilbert-TheDisappearingPre-FOMC-Announce-Drift-200914.pdf . The drift is **essentially gone after 2015** (snippet).
- **Gao et al.** On FOMC days, first-half-hour to last-half-hour R² was 11% vs 2.5%, and the effect was stronger on CPI and GDP days (1993-2013, verified WP).
- **CPI days in 2022.**
  - **Sep 13, 2022:** SPX -4.3%.
  - **Oct 13, 2022:** a -2.4% opening gap reversed to a +2.6% close, the biggest low-to-high swing since Mar 2020 (CBS): https://www.cbsnews.com/news/stocks-up-consumer-price-index-cpi-inflation-10-13-2022
  - **Nov 10, 2022:** SPX +5.5%, "best post-CPI day on record" (Bloomberg): https://www.bloomberg.com/news/articles/2022-11-09/asian-stocks-to-fall-amid-crypto-slump-before-cpi-markets-wrap
  - Event days give large ranges but can **reverse** (Oct 13), so "event" does not automatically mean continuation.
- **Afternoon FOMC reversal** (the 14:00 statement and 14:30 presser whipsaw). I found **no primary quantitative source** in time, so this is unverified.

## 7. Practitioner accounts: chop regime vs comeback
- **2023, chop and reversal regime.** JPM, Nomura and Bloomberg's "reversal-ridden" coverage say 0DTE put-selling and call-buying reverse morning moves, with AM/PM same-direction days collapsing (§3 sources).
- **Opening-range breakout evidence.** "Can Day Trading Really Be Profitable?", Zarattini & Aziz, SSRN 4416622, 2023: https://papers.ssrn.com/abstract=4416622 . A 5-min ORB on QQQ, 2016-2023, beat buy-and-hold before costs (secondary sources report about 33% CAGR). An independent replication on 5 indices found "**gross reproduced, net zero**": https://www.mql5.com/en/blogs/post/776235 (practitioner blog).
- **Comeback in stress episodes.**
  - 2022: the bear market and CPI days.
  - Aug 5, 2024 and Apr 2025: record volumes and negative dealer gamma (Risk.net, Cboe, ORATS above).
  - I found no systematic study counting ORB win rates by year 2023-2025. That is a **gap to fill with our own data**.

## 8. NQ-specific
- **MNQ volume.** CME reports 2025 ADV of about 1.8M contracts (+41% y/y), about 55% of the micro equity suite, with a **single-day record of 3.5M on Apr 7, 2025**: https://www.cmegroup.com/media-room/press-releases/2026/1/05/cme_group_reportsrecordannualadvof281millioncontractsin2025up6ye.html and https://www.cmegroup.com/news/2025/equity-insights-report.html . A later CME recap says 1.6M, so the exact figure is inconsistent.
- **Concentration.** The Mag 7 were 39.4% of QQQ (Nasdaq-100) on 2025-06-02 (Invesco): https://invesco.com/qqq-etf/en/innovation/navigating-magnificent-7-turbulence.html . A Bankrate figure of about 62% conflicts with this and is unverified. The 2023 special rebalance cut the top-7 weight from over 55% to about 43% (Zacks, snippet).
- **Price level and point ranges.** NQ is at about 20k-26k in 2025-26, so the same percent range means more points. I found no source quantifying this; it is a mechanical consequence, and point-based stops and targets must be rescaled to ATR. Unverified as a "finding".
- **Tech concentration driving NQ trends.** Megacap-earnings-driven NQ trend days are only anecdotal (Seeking Alpha: Mag 7 "accounted for nearly the entire downturn" in 2025 NDX weakness). Unverified quantitatively.

## Testable hypotheses suggested by the literature (pre-trade information only)
1. **Prior-day dealer gamma sign.** If SqueezeMetrics GEX/NGE at the t-1 close is < 0, the slope of last-30-min return on the 09:30-15:30 return (and on the opening-drive return) is **positive and significant**. If >= 0, the slope is about 0 or negative.
   - Expected sign: + (momentum) when GEX < 0.
   - Source: BDLM 2021, Table 7 (R² 3.58% vs 0.05%); SqueezeMetrics GEX paper.
2. **Prior-day GEX percentile.** It is inversely related to today's high-low range / ATR20 and to the frequency of trend days (close in the top or bottom 10% of the range).
   - Expected sign: − (higher GEX means smaller ranges and fewer trend days).
   - Source: SqueezeMetrics; Cboe/JPM on dampening.
3. **Prior-close VIX level.** It raises opening-drive continuation (sign of prior-close→10:00 return = sign of 15:30→16:00, or of 10:00→close).
   - Expected sign: +. Test VIX > 20 vs < 15.
   - Source: Gao et al. vol terciles (R² 0.6%→3.3%); Li-Sakkas-Urquhart.
4. **VIX/VIX3M at the t-1 close.** A ratio > 1 (inversion) gives higher continuation and larger ranges than a ratio < 0.9.
   - Expected sign: +.
   - Source: inferred from items 1 and 3, as inversion proxies stress and short gamma. No direct study (unverified).
5. **Scheduled event days** (CPI at 08:30, NFP, FOMC at 14:00). These have larger ranges and stronger first-half-hour → last-half-hour predictability than non-event days.
   - Expected sign: + for range and for the momentum slope.
   - Source: Gao et al. (FOMC R² 11% vs 2.5%; CPI stronger).
   - Caveat: the post-2015 pre-FOMC drift is gone (Kurov et al.), and the Oct 13, 2022 reversal shows event days can whipsaw.
6. **Post-2022, regime-dependent decay.** In low-vol, positive-gamma regimes (2023, much of 2024), unconditional intraday momentum is weaker than in 2022, Aug 2024 or Apr 2025.
   - Expected sign: − for unconditional slope post-publication; + within high-vol subsamples.
   - Source: Rosa 2022 (OOS disappears); JPM/Nomura reversal regime 2023; Hossain 2021.
7. **Trailing 20-day realized range.** A high trailing realized range (or ATR20 relative to its 1-year median) predicts higher opening-drive continuation tomorrow, because vol clusters.
   - Expected sign: +.
   - Source: Gao et al. (volatility); Zarattini et al. (breakouts work in high-vol periods).
8. **Overnight range / ATR.** A large overnight move (gap) relative to ATR, carried into 10:00, gives stronger continuation into the close when prior-day GEX < 0. With GEX > 0, the same gap is more likely to fade, consistent with 0DTE dip-buying and reversals.
   - Expected sign: + interaction (gap × negative gamma).
   - Source: Gao et al. (r1 includes the overnight return); BDLM; McElligott via SpotGamma.
9. **Net of costs.** Intraday breakout/ORB edges that look significant gross shrink toward zero net of realistic costs unless filtered by regimes 1, 3 and 4.
   - Expected sign: net edge ~0 when unfiltered.
   - Source: mql5 ORB replication ("gross reproduced, net zero"); Rosa (threshold-gated beats always-on).
