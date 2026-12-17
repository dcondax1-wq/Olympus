# NEW edge candidates (night 2026-12-16/17) - ranked, research only

Inventory of what was already tested: `research/edge_1217/INVENTORY.md`. Every candidate below is either a market we never
tested, a mechanism we never tested, or data we never had. Nothing here changes a live bot; each one is a pre-registration
draft for the tests helper (branch `night-1217-edge-tests`) under `.claude/skills/strategy-test/SKILL.md`.

**Status: v1 (first 10, 22:40 ET).** v2 at 01:30 ET adds the web helpers' order-flow / AMT practitioner setups, academic
effects on other markets and the prop-market facts (MARKETS.md).

## The honest headline
- NQ/ES on bars is close to exhausted: ~20,000+ variants, every family in the inventory. What is left on NQ/ES is
  (a) real order flow on the PC's ~313 tick days (only 53 in the cloud) and (b) a few event mechanisms never tried (C08).
- **The big untested space is other markets.** The LIT harness for gold / crude / Russell is built and waits only for the
  owner's NinjaTrader export (10 min a market, steps in `docs/OTHER_MARKETS.md`; MARKETS.md adds 6E / ZN / YM and the free
  tick route). One export unlocks C01, C02, C03, C06, C07, C09, C10 at once.
- Two published "everywhere" effects were checked and **dropped before testing** (numbers below): bond / FX / commodity
  intraday momentum (Baltussen et al. 2021) is ~1-2 bps a day gross = below one tick of cost; the FX-fix dollar cycle
  (Krohn et al. 2024) is real but ~2.5 bps a window with a daily std ~10-20x larger: fine for a bank, too thin for an
  eval's $2,000 trailing floor (kept only as C07, ranked low, mainly as a direction filter for 6E).

## Ranking key
Score = evidence (A peer-reviewed + out-of-sample / replicated; B peer-reviewed or rigorous; C practitioner rules, no stats;
D claims) x mechanism not tied to "2026 NQ volatility" x data readiness x MFFU fit (flat 16:10 ET, EOD trailing DD with open
losses counted, funded best day <= 50% of the cycle, Tier-1 2-min window on restricted plans, no same-market hedge across accounts).

| Rank | ID | Idea | Market | Data | Evidence | Trades/wk | Test tonight? |
|---|---|---|---|---|---|---|---|
| 1 | C01 | LIT (and ATLAS) on gold / crude / Russell / Dow micros | MGC MCL M2K MYM | NT 1m export (owner) | own edge + C | 2-4 / market | after export |
| 2 | C04 | Order flow on the PC's full NQ tick year: trapped traders, initiative beyond value, stacked-imbalance drive | NQ | PC tick store (owner sign-in) | own leads + C | 2-5 | when data lands |
| 3 | C05 | Order flow on ES (deep book): absorption fade + trapped traders | ES/MES | ES ticks already in the PC backfill | C | 2-4 | when data lands |
| 4 | C02 | Pit-open drive (Drive-T port) at COMEX 08:20 / NYMEX 09:00 | MGC MCL | NT 1m export | B (CL ORB paper) + own Drive-T | 2-4 / market | after export |
| 5 | C03 | CL EIA Wednesday 10:30 first-5-minute range break / failed-break fade | MCL | NT 1m export | B (reaction) / C (rule) | 1 | after export |
| 6 | C06 | Intraday-momentum basket: noise-area rule on 4-6 uncorrelated futures at 1/N risk | NQ ES M2K MYM MGC MCL | NQ/ES now + exports | A (SPY, NQ own) | 3-6 total | NQ/ES part now |
| 7 | C08 | Pre-release drift on 10:00 ET releases (ISM, Conf. Board, home sales, UMich) | NQ / ES | **have it** (+ derived calendar) | B | ~1 | **yes** |
| 8 | C09 | 6E London-open Asian-range break, short-side bias | 6E / M6E | NT 1m export | B (direction) + C (rule) | 2-3 | after export |
| 9 | C10 | Round-number stop cascades / take-profit bounces | 6E MGC MCL | NT 1m export | A (order data, FX) / B (rule) | 3-5 | after export |
| 10 | C07 | FX-fix dollar cycle as a 6E rule and a 6E direction filter | 6E | NT 1m export | A (JF 2024), decaying | 5-10 | after export |
| 11 | C11 | Multi-day balance (bracket) break: time-acceptance continuation vs "look above and fail" back to the composite POC | NQ / ES (then CL, GC) | **have it** (5m RTH profiles) | C (Dalton / Steidlmayer AMT) | 0.5-1.5 | **yes** |

---

## C01 - LIT (and ATLAS) on gold, crude, Russell, Dow micros  [rank 1]
- **Why new:** never run (no data on disk). `tools/other_markets.py <SYM>` already does import + the whole proof + the
  together-with-NQ eval Monte Carlo. Only ES was tried (failed on costs: ES moves 1/4 of NQ for the same micro fee).
- **Rules:** exactly `docs/OTHER_MARKETS.md` (pre-registered there: LIT as live, stops x0.8 / x1.25 neighbours, pit variant,
  own-RV target band). Add MYM (Dow micro, $0.50/pt, CBOT, same equity-micro fee as M2K) as a 4th market.
  Two extra pre-registered variants worth adding before the run (one each, not a search):
  - **pit box:** add the market's own opening auction as a liquidity box (gold 08:20-09:30 ET, crude 09:00-10:00 ET), the
    same way NY 09:30-10:30 is a box for NQ;
  - **event guard:** no entries 10:25-10:40 ET on EIA Wednesdays (crude) and 08:25-08:40 ET on 08:30 data days (gold).
- **Mechanism:** stop clusters at session highs/lows exist in every liquid market; LIT's 2026 money is a long-volatility
  payoff (random side still +0.47R in 2026), so it pays wherever a market is in a trending/expanding regime. Gold has been
  in a historic volatility regime in 2025-26; crude's moves are event-driven (EIA, OPEC) and uncorrelated with NQ.
  Different regime timing = more winning days on the account (helps the 50% best-day rule).
- **Evidence:** our own LIT edge (2026 PF ~3.4; 2021-25 break-even); gold is the most-traded "sweep" market in the retail
  ICT/SMC world (practitioner, C). No external stats for LIT itself.
- **Data:** NinjaTrader 1m export 2021-2026 per market (owner, ~10 min each; MARKETS.md).
- **MFFU fit:** micros make the $800 rule sizing granular (MCL $100/pt, MGC $10/pt, M2K $5/pt, MYM $0.50/pt); commissions
  must be checked per product (OTHER_MARKETS.md uses $2.40 as an estimate for MGC/MCL). No hedge issue (different markets).
- **Kill test:** costs > 10% of R (the ES failure) or 2026 H1 PF < 1.2 on the main variant.

## C04 - Order flow on the PC's full NQ tick year  [rank 2]
- **Why new:** the order-flow brain (12-02) found 4 leaning patterns on 38 days and said exactly how many days each needs
  (45-85). The PC already holds ~313 days (`engine.ofgitpush --signin` = the owner's one-time GitHub sign-in moves them).
  This is the only NQ lane with data we have never used.
- **Rules (frozen in `research/brain-orderflow-2026-12-02/DESIGN.md`; run them as stand-alone trades, not as LIT filters):**
  - **P4n trapped traders:** a 1h high/low sweep where the sweep bar's aggressor delta is heavy WITH the sweep (top quartile
    of |delta|/volume) and the next 5m close is back inside -> trade the reversal; stop 1 tick beyond the sweep extreme;
    target 2R or 60 min. (Practitioners: Valtos / Jigsaw "trapped traders"; brain lean +8.3 pts, needs ~45 days.)
  - **P3i initiative beyond value:** 5m close outside the prior day's value area with aggressor delta in the same direction
    (initiative, Dalton) -> continuation, stop back inside value, target 2R / 60 min (lean +7.9, ~74 days).
  - **Stacked imbalance in the first-30 drive:** >= 3 stacked bid/ask imbalances in the drive direction during 09:30-10:00
    -> Drive-T entry only on those days (rho +0.46, n 43, STRATEGY_HUNT 12-04).
  - **P6c CVD-confirm fade (the counter-intuitive one):** strong CVD agreement with price over 30 min -> mean-revert (lean -10.6).
- **Mechanism:** forced liquidation of breakout traders (trapped traders) and initiative vs responsive participation (AMT).
- **Evidence:** own leads (C, n=38 days); practitioner sources (v2 adds links).
- **Data:** PC tick store; nothing to buy.
- **MFFU fit:** NQ intraday; 1-3 a day max; same-market hedge rule vs LIT/ATLAS applies (one NQ position fleet-wide).
- **Kill test:** the pre-registered day counts reached and the 90% CI still covers 0.

## C05 - Order flow on ES, the deep book  [rank 3]
- **Why new:** every order-flow test so far was on NQ. Order-flow educators trade absorption and iceberg reads mainly on deep
  books (ES, ZN, Bund) because NQ's book is thin and refilled fast (vendor/practitioner view, C: Bookmap NQ notes "thinner
  depth than ES"). `LE_TickRec.cs` already backfills **ES** ticks (BackfillRoots = NQ, ES, MNQ, MES), so the data is
  probably already on the PC.
- **Rules:** port lane A (`engine/of_paper.py` absorbed level fade, `research/orderflow/DESIGN_paper.md`) to ES unchanged
  except tick size; plus P4n trapped traders as in C04. Trade MES ($5/pt) so the stop fits $200-400 risk.
- **Mechanism:** passive size absorbing aggressive flow at a level is visible on a deep book; on NQ the same print is noise.
- **Data:** ES ticks from the PC backfill (365 days max). **MFFU fit:** MES micro; ES and NQ are different underlyings
  (MFFU's ban is the same underlying, e.g. NQ + MNQ), but never hold opposite ES / NQ sides across accounts (reads as a hedge).
- **Kill test:** lane A on ES worse than lane A on NQ over the same days.

## C02 - Pit-open drive on gold and crude (Drive-T port)  [rank 4]
- **Why new:** Drive-T (NQ 09:30 drive continuation) is the one NQ opening idea that is real in every span (PF 1.19-1.84,
  placebo p 0.009) but its NQ stop (~196 pts = $390/micro) kills the product fit. Gold and crude have their own opening
  auctions (COMEX gold 08:20 ET, NYMEX crude 09:00 ET) where the day's information (08:30 data; crude's NY open) hits.
- **Rules (port the Drive-T base unchanged, only the clock):** drive window = first 15 min after the pit open (MGC 08:20-08:35,
  MCL 09:00-09:15); if |close - open| of the window >= 0.15 x ATR14 (daily, own market), enter at the window close in the drive
  direction; stop 0.6 x ATR14; exit 1h before settlement (gold 12:30, crude 13:30) or at 15:55 for a pre-registered second
  variant; skip crude on EIA Wednesdays (C03 owns them). Variants: (a) base, (b) exit at settle - 5 min, (c) stop at the
  drive window's opposite extreme, (d) 2R target.
- **Mechanism:** opening-auction price discovery + intraday momentum (stronger in commodities than in bonds/FX in Baltussen et al.).
- **Evidence:** Holmberg, Lonnbark & Lundstrom (2013), "Assessing the profitability of intraday opening range breakout
  strategies", Finance Research Letters 10(1) - ORB profitable on **crude oil futures** (B; v2 adds the numbers);
  own Drive-T on NQ; Baltussen et al. (2021) commodity intraday momentum gross SR 1.42.
- **Data:** NinjaTrader 1m export. **MFFU fit:** MCL stop ~0.6 ATR ~ $120-150 per micro (fits); MGC ~ $400-500 per micro
  (only on the 50K). **Trades/wk:** 2-4 per market.
- **Kill test:** base variant H1 PF < 1.1 on both markets.

## C03 - Crude oil EIA Wednesday: first-5-minute range break / failed-break fade  [rank 5]
- **Why new:** no crude data was ever tested; the weekly EIA crude inventory report (Wednesday 10:30 ET; Thursday 11:00 ET
  after a Monday holiday) is the most traded scheduled event in energy futures and is NOT a Tier-1 MFFU event.
- **Rules:** R = high/low of the five 1m bars 10:30-10:34. **Break:** first 1m close outside R between 10:35 and 11:15 -> enter
  that way at the next open; stop = the other side of R (skip if R > 1.5 x the 20-day median R); target 2R, else out 12:30.
  **Fade (pre-registered twin):** a 1m close outside R that closes back inside within 3 bars -> enter toward R mid / other side,
  stop 1 tick beyond the excursion, target the other side of R. 4 variants max (break 2R, break 12:30 exit, fade, both).
- **Mechanism:** the release resolves a known uncertainty; the first 5 minutes are spread-blown and two-sided; algorithms and
  discretionary traders then position on the number (continuation) or the market rejects it (fade).
- **Evidence:** crude futures react within seconds-minutes to EIA/API surprises (e.g. Halova, Kurov & Kucher 2014 J. Futures
  Markets "Noisy inventory announcements and energy prices"; Ye & Karali 2016 Energy Economics) = B for the reaction, C for
  a post-5-minute rule. v2 adds the numbers.
- **Data:** MCL 1m export. **MFFU fit:** MCL micro, 1 trade a week, inside RTH. **Kill test:** < 0 in both 2026 halves.

## C06 - Intraday-momentum basket: one real rule, many markets  [rank 6]
- **Why new:** the noise-area intraday momentum rule (Zarattini, Aziz & Barbon 2024) is the only outside strategy that was
  REAL on NQ futures in every span (placebo p 0.007) but failed as a prop strategy because one market alone is 27% winners
  with 18-23R drawdowns. A basket fixes exactly that: same rule, 1/N risk on 4-6 markets with low intraday correlation.
- **Rules:** the tested NQ rule `na_vm125_1000_n99_fixed` (research/writeups/diversifier-search.md) applied unchanged per
  market on its own RTH/pit session (NQ, ES, M2K, MYM on 09:30-16:00; MGC 08:20-13:30; MCL 09:00-14:30), risk = 1/N of the
  account's per-trade risk, max 3 open at once; portfolio judged on the combined daily P&L (eval pass rate, best-day share).
- **Mechanism:** hedging-demand / trend-following flows produce intraday momentum in every asset class (Baltussen et al. 2021);
  noise-area entries only fire when the move exceeds the normal intraday range.
- **Evidence:** A: Zarattini, Aziz & Barbon (2024) "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF
  (SPY)" (SSRN 4824172); own NQ test; Baltussen, Da, Lammers & Martens (2021) JFE 142:377-403 (60+ futures 1974-2020,
  last-30-min momentum gross SR 1.73 equities / 1.42 commodities / 1.62 bonds / 0.87 currencies - **but** only 2.2%/yr
  bonds and 0.85%/yr currencies = ~1 bp/day, below 1 tick of cost: so the basket is equity indices + gold + crude only).
- **Data:** NQ + ES now (ES only from 2025-04), the rest after export. **MFFU fit:** micros; more winning days (consistency).
- **Kill test:** pairwise daily corr > 0.6 (no diversification) or basket eval pass < NQ-alone.

## C08 - Pre-release drift before 10:00 ET releases  [rank 7] - TESTABLE TONIGHT
- **Why new:** the news work covered 08:30 Tier-1 (CPI / NFP / PPI) and FOMC. The academic finding is about other releases.
- **Rules:** derived calendar (no paid feed): ISM Manufacturing = 1st business day 10:00; ISM Services = 3rd business day
  10:00; Conference Board Consumer Confidence = last Tuesday 10:00; Existing Home Sales ~ 3rd-4th week 10:00 and Pending Home
  Sales ~ end of month 10:00 (check dates against NAR's schedule); UMich preliminary = 2nd Friday 10:00. At 09:58 ET take
  d = close(09:58) - close(09:40); if |d| >= k x ATR5(20-day) (k pre-registered: 0.5 / 1.0), enter in d's direction at 09:58,
  stop beyond the 09:40-09:58 extreme, exit 10:05 (variant: 10:15). ES and NQ separately; 4 variants.
- **Mechanism:** informed trading ahead of releases (leakage / private forecasts) moves price ~30 min early in the "correct"
  direction; the remaining ~half of the adjustment comes at the release.
- **Evidence:** B: Kurov, Sancetta, Strasser & Halova Wolfe (2019) JFQA 54(1):449-479 (ECB WP 1901): E-mini S&P and 10y
  T-note, 2008-2014: 7 of 21 market-moving releases show strong drift starting ~30 min before; drift = 49% (E-mini) / 39%
  (T-note) of the total move; strong-drift set = CB Consumer Confidence, Existing Home Sales, ISM Manufacturing, ISM
  Non-Manufacturing, Pending Home Sales (all 10:00 ET) + UMich preliminary / Industrial Production. **Warnings (honest):**
  the paper finds returns in [t-30,t-15] do NOT predict [t-15,t-5s] (hard to ride from price alone); its sample ends 2014
  and the early-access practices it describes were stopped in 2013, so decay is likely. Rank kept low; cheap to kill.
- **Data:** NQ 5m 2021-26 + 1m 2026, ES 5m 2025-26; calendar derived by rule. **MFFU fit:** not Tier-1, allowed on every plan.
- **Kill test:** hit rate of d's sign vs the 10:00-10:05 move < 55% in 2021-25.

## C09 - 6E London-open Asian-range break, short-side bias  [rank 8]
- **Why new:** no FX futures ever tested. The London open is THE liquidity event in EUR; "Asian range breakout at London" is
  one of the most-used retail/prop FX day-trades.
- **Rules:** Asian range = 19:00-02:00 ET high/low on 6E. 02:00-05:00 ET: first 5m close outside the range -> enter; stop =
  range mid (skip if range > 1.5 x its 20-day median); target 1.5 x range or out 08:10 ET (before the ECB fix).
  Pre-registered side variants: both sides / **shorts only** (the fix study below: EUR falls from the European open to the
  ECB fix on average) / longs only (control).
- **Evidence:** C for the rule (practitioner staple); B for the short bias (Krohn, Mueller & Whelan 2024 JF 79(1):541-578:
  all G9 currencies depreciate vs USD from ~02:00 ET to the 08:15 ET ECB fix, 1999-2019, t-stats 4.5-11.7).
- **Data:** 6E/M6E 1m export. **MFFU fit:** M6E ($1.25/tick) is small; 6E ($6.25/tick) for the 50K. Hours 02:00-08:10 ET
  are fine (session opens 18:00). **Trades/wk:** 2-3.

## C10 - Round-number stop cascades and take-profit bounces  [rank 9]
- **Why new:** round numbers were tested on NQ only (rejected). The documented effect is about currency order books.
- **Rules:** levels = 6E x.xx00 / x.xx50; gold $X0 / $X00 (MGC); crude $X.00 / $X.50 (MCL). **Cascade:** a 1m close >= 2
  ticks THROUGH a round number after approaching from >= 0.5 ATR5 away -> enter the break, stop back on the other side of the
  number + 2 ticks, target 1.5R / 30 min. **Bounce twin:** first touch of a round number that fails to close through within 3
  bars -> fade, stop 2 ticks beyond the number, target 1.5R. 4 variants (2 rules x 2 markets first: 6E, MGC).
- **Mechanism:** take-profit orders cluster AT round numbers (bounces); stop-loss orders cluster just BEYOND them (cascades).
- **Evidence:** A for the order clustering (Osler 2003 J. of Finance 58(5) "Currency orders and exchange rate dynamics", real
  bank stop/take-profit order book); B for price behaviour (Osler 2005 J. Int. Money & Finance "Stop-loss orders and price
  cascades in currency markets"). Not shown for commodities (C there).
- **Data:** exports. **MFFU fit:** micros, frequent -> costs decide; **kill test:** cost > 15% of R.

## C07 - FX-fix dollar cycle on 6E  [rank 10]
- **Rules:** short 6E 02:00 -> 08:10 ET; long 6E 11:00 -> 15:55 ET (MFFU flat 16:10). As a stand-alone and, more usefully, as a
  pre-registered side filter for C09 / C10 on 6E.
- **Evidence:** A: Krohn, Mueller & Whelan (2024) JF: USD appreciates before the ECB (14:15 CET) and London 4pm (11:00 ET)
  fixes and depreciates after; ~2.5 bps a window; euro European-window strategy 15.6%/yr gross with < 8%/yr volatility,
  1999-2019; "most of the trading profits disappear when transaction costs" are taken at full quoted spreads, and returns
  trend down in the latest years and in low volatility. Order flow in CME futures does NOT explain it (dealer inventory).
- **Why ranked last of 10:** ~2.5 bps (~$34 a 6E contract) against a per-window std of ~25-50 bps: a high-Sharpe bank trade,
  but too thin per trade for an eval's $2,000 floor. Test cheaply once 6E data exists.

## C11 - Multi-day balance (bracket) break: acceptance vs "look above and fail"  [rank 11] - TESTABLE TONIGHT
- **Why new:** every profile test so far used ONE prior day (80% rule, failed auction at the prior value edge, prior POC,
  LVN on day / week / 20-day profiles). The AMT core trade, the transition from a multi-day **balance** (several days of
  overlapping value = a bracket) to **imbalance**, was never run (repo grep: no "balance area", "bracket", "overlapping value").
- **Rules (RTH 09:30-16:00 volume-at-price from 5m bars, 70% value area, as in the existing profile code):**
  - Balance: the last N sessions (N = 3; variant N = 2, Axia's "2-day balance") each have a value area overlapping the
    previous day's by >= 50% of the smaller one. Composite profile of those N days -> cVAH / cVAL / cPOC; bracket high/low =
    the N days' RTH extremes.
  - **Acceptance (continuation):** on day N+1, two consecutive 30-min periods close outside cVAH (cVAL) -> enter at the 2nd
    close in that direction; stop = back inside cVAH by 0.25 x composite VA height (or the 2-period extreme, the nearer);
    target = 1.0 x composite VA height beyond cVAH, else 15:55.
  - **Rejection ("look above and fail"):** price trades beyond the bracket high (low) but that 30-min period closes back
    inside the composite VA -> enter toward cPOC; stop 1 tick beyond the excursion; target cPOC (variant: opposite cVAL/cVAH).
  - 4 pre-registered variants: N3 accept, N3 reject, N2 accept, N2 reject. One trade a day, first signal only.
- **Mechanism (AMT):** a bracket is agreement on value; leaving it with TIME (acceptance) means new information and an
  initiative auction to find new value; leaving it without time means responsive participants defend value -> rotation back.
- **Evidence:** C: Dalton, Jones & Dalton, *Mind Over Markets* (2013 ed.) and Dalton, *Markets in Profile* (2007): balance /
  imbalance, "look above and fail"; Steidlmayer's auction model. No published hit rates found yet (v2 adds any).
- **Data:** NQ 5m 2021-26 (have), ES 5m 2025-26. **MFFU fit:** RTH only, 1 a day max, structural stops.
- **Kill test:** both acceptance variants and both rejection variants lose in 2021-25 (they cannot both be wrong unless
  the bracket adds nothing).

## Derived release calendar for C08 (in this folder)
`release_calendar_1000et.csv`: ISM Manufacturing (1st business day), ISM Services (3rd business day), Conference Board
Consumer Confidence (last Tuesday), 2021-01 .. 2026-12, 10:00 ET, rule-derived with NYSE holidays. **Approximate:** a few
months can be off by one day (e.g. ISM Services Jan 2025 came out Jan 7; the rule says Jan 6) - check against the ISM /
Conference Board archives before trusting a single date; for a first pass the noise only dilutes the effect.

## Dropped before testing (so nobody re-opens them without a new angle)
| Idea | Why dropped |
|---|---|
| Bond / FX / commodity last-30-min momentum (Baltussen et al. 2021) | gross 2.2%/yr bonds, 0.85%/yr FX, 4.3%/yr commodities = ~1-2 bps a day vs >= 1 tick cost; equity version already rejected on NQ |
| Gold Asia-vs-NY session direction | no peer-reviewed evidence; public base rates ~50% (TradingView "Gold Session Handoff Stats", spot, 2023-26) |
| Pre-CPI drift on NQ | Kurov et al.: CPI drift only in the bond market; the 470-hypothesis sweep found only a lead |

## Sources (v1)
- Kurov, Sancetta, Strasser, Halova Wolfe (2019) JFQA - ECB WP 1901: https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1901.en.pdf ;
  https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/price-drift-before-us-macroeconomic-news-private-information-about-public-announcements/E1AE41FB94D4F2CA5134410D5C82A0E2
- Krohn, Mueller, Whelan (2024) JF - Bank of Canada SWP 2021-48: https://www.bankofcanada.ca/2021/10/staff-working-paper-2021-48/ ;
  https://econpapers.repec.org/RePEc:bla:jfinan:v:79:y:2024:i:1:p:541-578
- Baltussen, Da, Lammers, Martens (2021) JFE: https://www3.nd.edu/~zda/intramom.pdf ; https://alphaarchitect.com/2021/02/01/hot-topic-does-gamma-hedging-actually-affect-stock-prices/
- Zarattini, Aziz, Barbon (2024) SSRN 4824172 (noise-area intraday momentum, SPY)
- Holmberg, Lonnbark, Lundstrom (2013) Finance Research Letters 10(1) (ORB on crude oil futures)
- Osler (2003) J. of Finance 58(5); Osler (2005) J. Int. Money and Finance 24(2)
- Halova, Kurov, Kucher (2014) J. Futures Markets ("Noisy inventory announcements and energy prices"); Ye & Karali (2016) Energy Economics
- Gold session base rates (vendor, D): https://www.tradingview.com/script/yaypZPiD-Gold-Session-Handoff-Stats/
- NQ depth vs ES (vendor, C): https://bookmap.com/content/instruments/nq
