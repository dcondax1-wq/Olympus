# What professional order-flow / DOM traders actually trade, and where each stands here (night-ofhunt 2026-12-14)

Owner 2026-12-13 21:20 ET: "Find a profitable key order flow strategy, anything that deals with DOM, orderflow any type of that.
Use the highest level of research and trading backtests, learning the highest strategies of these types of traders."
Paper research only. This file is the brief; the new tests are pre-registered in `DESIGN.md` (committed before any run).

## Two facts first (the honest frame)

1. **No published, out-of-sample evidence exists for any practitioner order-flow setup.** The educators (Jigsaw / Peter Davies,
   Axia Futures, Bookmap, ATAS, Michael Valtos, Fabio Valentini, Dalton's Market Profile) publish setups, screenshots and courses,
   never audited trade lists with costs. Searches tonight found no peer-reviewed or audited backtest of footprint / delta-divergence
   / stacked-imbalance / absorption setups in futures; a public /ES footprint backtest thread (Elite Trader) shows the usual
   problems (no baseline, rare patterns, bundled variables). Even the "80% rule" figure traces back to Dalton's 1987-91 newsletter,
   with no dataset; one independent TradeStation test reports ~62%, and LuxAlgo calls 80% a rule-of-thumb label. The academic
   order-flow results that ARE robust (order-flow imbalance, queue imbalance, micro-price) live at seconds-to-minutes horizons
   (`research/orderflow/LITERATURE.md`), which is execution, not a 5-minute strategy.
2. **Our own record:** every order-flow pack graded on the PC's full tick year (~258-267 RTH sessions to 2026-12-11) FAILED its
   frozen bar (STATE.md 12-13; PC post `ods`): of2 HC 96 trades PF 1.22 +$1,973 per micro (halves ++), DF 70 PF 1.39 +$1,516
   (+-), LF 132 PF 0.75 -$1,381, TRIDENT S 58 PF 1.06 +$553, POSEIDON drive-stack 78 PF 1.14 $150/month max DD -$2,740, and the
   continuation pack IB F59 0.76 -$917 / SG F70 1.08 +$322 / OD F51 0.83 -$810 / TD F30 1.00 -$6 / AC F31 0.49 -$791 / VW W17 2.1
   +$557 (all per micro, out of the 53-day sample). Order flow as a LIT / ATLAS filter: 0 of 22 (12-02), 0 of 12 (11-30), of2
   (12-07): LIT wins when flow is AGAINST it.

What pros say they do, measured against the data we hold:
- **5m order-flow summaries** (PC, ~325 summary days from late 2025; cloud: 53 days 2026-09-27..11-26 + 7 Dec days): per 5m bar
  o h l c, volume, aggressor buy / sell (quote rule, real bid/ask), block volume b10 / b20 / b50, and the **footprint** (volume at
  every tick, split bid / ask) - enough for delta, CVD, absorption-at-price, stacked imbalances, volume profile / LVN / value area.
- **Not held:** the order book. `NQ_depth5m` = 0 days in the cloud (the recorder exists: ninjatrader/LE_DepthRec.cs +
  engine/depthrec.py + engine/ofsum.depth_summary, but no depth day has ever reached the cloud). No market-by-order (MBO) data at
  all (needed for real iceberg / spoof identification). No tape below 5 minutes leaves the PC.

## The methods table

Legend: **TESTED** (file, result) / **NEW HERE** (pre-registered tonight in DESIGN.md) / **UNTESTED, testable** / **NEEDS DATA**.

| # | Method (who teaches it) | The setup as taught | Status here |
|---|---|---|---|
| 1 | **Absorption at a reference level** (Jigsaw / Davies: "3x the regular volume at a level, delta keeps rising but price will not"; Axia: absorption at the high / low before the turn; Bookmap: "large passive orders holding against aggressive flow") | Heavy aggressive volume into PDH / PDL / overnight high-low / VWAP, price stalls, fade | **TESTED, no**: lane A absorbed level fade (real_verdict.md: YES on 51 in-sample days, +0.49R vs -0.31R, never graded on the year); OF5 absorption reversal at PD / Globex levels REJECTED (battery); of2 S2 never fired; brain P1 absorption at 1h extreme +0.3 pts (NO); AEGIS R03 sweep exhaustion 0 of 9; POSEIDON V3. Absorption **at the session's new extreme measured as volume AT PRICE (footprint)**: **NEW HERE (AB)** |
| 2 | **Failed auction / unfinished business / poor high-low** (Dalton, *Mind Over Markets*; "excess" vs "poor" extremes) | A flat extreme with volume on both sides at the top tick = unfinished, expected to be revisited; a tail = excess, the auction is over | **TESTED, no**: brain next-session poor high/low traded through 45% vs 45% any extreme (n=20); poor-high/low magnet (LVN round 2, 11-23) rejected; ofsignals G3 "unfinished auction at the stop" never fired. Intraday version not tested, low prior, not chosen (the next-session base rate already equals the "poor" rate) |
| 3 | **Trapped traders after a delta spike into a level** (Valtos / footprint educators: big buy imbalances at the top of a bar that closes lower; Bookmap "trapped traders and stop runs") | Aggressive buyers above a level, price falls back inside -> they must sell -> fade | **TESTED**: OF5 (zone delta with the push, close back inside: REJECTED), TRIDENT AL (big lots trapped in the sweep; in S: F58 PF 1.06 on the year), LF large-lot fade F132 PF 0.75 on the year, brain P4n +8.3 pts hint (descriptive). Not repeated. At the session extreme as a **climax then reversal**: **NEW HERE (DE)** |
| 4 | **Initiative vs responsive auction** (Dalton; Axia: "initiative buying", "responsive selling") | Break of value / range on initiative (aggressive) flow = continue; on responsive flow = fade back to value | **TESTED**: ofcont IB (IB break on strong delta) F59 PF 0.76; SG sweep-and-go F70 1.08; brain P3i initiative beyond value +7.9 hint, P3r responsive opposite -6.6; Valentini auction trend (bars, 11-30) rejected. Not repeated |
| 5 | **Delta divergence at swing extremes** (most footprint courses) | New high, CVD lower -> reversal | **TESTED, no**: of2 S1 dead (3-4 trades, PF 0), OF6 too few, brain P4 -1.2 / P6d one half, v4 V2, bar-proxy BVC divergence refuted (11-23). Not repeated |
| 6 | **Stacked imbalances** (Valtos; ATAS: "these levels often act as support / resistance on pullbacks") | 3+ consecutive diagonal imbalances = an aggressive zone; trade WITH it on the first return | **TESTED as follow-through / exit, no**: of2 S3 follow PF 0.64, brain P5 -1.8 (opposite), v4 V1, X2 exit cost LIT -$6.6k, POSEIDON drive-stack F78 PF 1.14 on the year. **The first RETEST of the zone as support / resistance: NEW HERE (SZ)** |
| 7 | **Iceberg / refill detection** (Jigsaw, Bookmap; academic: Zotikov & Antonov 2021, Christensen & Woodmansey 2013, Frey & Sandas 2017) | More volume traded at a price than was ever displayed there, refilling -> a patient big player defends the level | **NEEDS DATA**: top-of-book depth over time at least (LE_DepthRec, 0 days in the cloud); a sure identification needs CME MBO (a native iceberg keeps its OrderID on each refresh), which we do not have. Proxy (footprint volume at price far above typical) = method 1 / AB |
| 8 | **DOM pulling / stacking, spoofing** (Jigsaw: "look for pulling on one side and stacking on the other"; Bookmap heatmap) | Liquidity pulled ahead of price = path of least resistance; stacked bids = support | **NEEDS DATA**: per-5m pulls / stacks / imbalance / OFI already defined (engine/ofsum.depth_summary: pull_b / pull_a / stack_b / stack_a / imb / ofi) but 0 depth days exist. Forward-only; spec + the pre-registered first tests: `DOM_SPEC.md` |
| 9 | **Liquidity sweep + delta flip** (ICT-style sweep read with order flow; Axia "final stop run before the move") | Price runs stops beyond a level, delta flips, close back inside -> reverse | **TESTED**: DF delta flip after a sweep F70 PF 1.39 +$1,516 on the year (H1 +, H2 -); TRIDENT A / AL / AB F58 1.06; LIT itself (live). Not repeated |
| 10 | **Opening drive with CVD confirmation** (Dalton open types; footprint traders) | A one-way open with aggressive flow = trend day, join the pullback | **TESTED**: HC first-hour CVD F96 PF 1.22 (halves ++, best of all, below PF 1.3); OD drive-pullback F51 0.83; POSEIDON F78 1.14; of-edge HS / HT / HO / H2 / HE (pending 'ofe'). Not repeated |
| 11 | **Inventory correction at the open** (Dalton: overnight / prior-session inventory; the trapped side liquidates at the open) | When yesterday's aggressors are wrong-footed by the open, the open keeps going against them | **Partly**: brain next RTH closes WITH the prior RTH delta only 33% (n=42, z -2.2, a lead); of-edge HO (overnight flow agrees with HC) pending. A costed rule: **NEW HERE (PD)** |
| 12 | **80% rule with flow** (Dalton; Market Profile courses) | Open outside value, two closes back inside -> traverse to the other side | **TESTED, no**: value_area_reentry (bars, 11-30) PF 0.93 / 0.72, 0.42 trades a week; of2 S7 0-9 trades PF 0.07-1.55; Dalton 80% rule (11-22). Too rare for the year to grade (~15 trades); not chosen |
| 13 | **LVN rejection / LVN pullback with aggression** (Trader Dale; Fabio Valentini: trend + pullback to a low-volume node + visible aggression, "without aggression there is no trade") | Price returns to a thin area of the profile in a trend, aggression with the trend -> continue | **TESTED on PRIOR profiles**: OF3 LVN rejection (prior-day profile) bar version rejected (H1 PF < 1.15, 0.5-0.7/wk), real-tick OF3A too few; LVN round 2 (35 versions) 0 pass. **The DEVELOPING intraday profile + trend + aggression (Valentini's own model): NEW HERE (LV)** |
| 14 | **VWAP-band fades with exhaustion** (VWAP standard-deviation bands, widely taught; order-flow version = fade the 2nd band only when the push is absorbed) | Price at +2 sd, buyers aggressive but no progress -> fade toward VWAP | **TESTED as price only, no**: VWAP 2SD reversion (16 textbook versions), Globex VWAP fades PF 0.80-0.86 (wave1211), ideamill 1h VWAP +-2sd momentum (the opposite) rejected. **With an absorption read at the band: NEW HERE (VB)** |
| 15 | **Large-trader prints / block follow** (tape readers) | Follow (or fade) single big prints | **TESTED**: LF fade F132 PF 0.75 on the year; v4 V4, brain, battery OF2. The mirror (follow) would be chosen BECAUSE the PC year showed the fade losing = not a clean test on that year; not chosen |
| 16 | **Order-flow imbalance / queue imbalance / micro-price** (Cont-Kukanov-Stoikov 2014; Gould-Bonart 2016; Stoikov 2018) | Seconds-ahead direction; execution | **NEEDS DATA** (depth) and is an execution tool, not a 5m strategy (LITERATURE.md #1) |
| 17 | **Stop-run cascades** (Osler 2003 / 2005: stops cluster beyond levels -> a crossed level accelerates) | Join the break once stops trigger | **TESTED**: SG sweep-and-go F70 1.08; ORB / IB / range-break grids (12-07, 12-11) 0 pass. Not repeated |

So, of the 17 methods: **11 already tested here** (most on the PC's full year), **2 need depth / MBO data we do not have**
(icebergs, DOM pulling / stacking; also OFI), **6 new mechanical rules pre-registered tonight** (AB, DE, SZ, VB, PD, LV), each with a
price-only twin so the question is "does ORDER FLOW pick better than price alone", not "does the price pattern work".

## What the best traders do that a backtest cannot copy (said plainly)

The discretionary DOM traders (Axia's ladder traders, Valentini, Jigsaw users) trade **seconds to a few minutes**, mostly scalps of
4-20 ticks, read the book live, and size up only on their best few setups a week. Their stated edge is the read of context (which
level matters today) plus execution inside the minute. Our bot decides on a 5-minute close with 1-5 minutes of latency and 1-tick
slippage; the literature says the short-horizon part of their edge is gone at our clock (`LITERATURE.md`). What can transfer is the
**structural** part: where order flow says a level held (absorption, stacked zones, LVNs) or a push failed (climax, trapped
inventory). That is what the 6 new rules test.

## Sources (web, checked 2026-12-13 / 14; practitioner sources describe setups, none publishes audited results)
- Jigsaw Trading (P. Davies), "Confirming Levels With Order Flow" and "Practical Application of Order Flow" Pt 1 / Pt 2 (slide decks):
  https://www.jigsawtrading.com/wp-content/uploads/2013/11/ConfirmingLevelsWithOrderFlow.pdf ,
  https://jigsawtrading.com/wp-content/uploads/2014/03/PracticalApplicationOfOrderFlow-Pt1.pdf ,
  https://jigsawtrading.com/wp-content/uploads/2014/03/PracticalApplicationOfOrderFlow-Pt2.pdf (absorption "3x the regular volume
  at a level", pulling / stacking, icebergs, "fade absorption only if the level holds").
- Axia Futures blog, "Absorption Order Flow & Breakout in Eurostoxx 50" and stop-run posts: https://axiafutures.com/blog/wp-json/wp/v2/posts/6563 ,
  https://axiafutures.com/blog/wp-json/wp/v2/posts/7314 ; third-party Price Ladder course notes: https://pdfcoffee.com/axia-futures-price-ladder-course-notes-pdf-free.html
- Bookmap, "Key order flow strategies: breakouts, trends, trapped traders and stop runs": https://bookmap.com/blog/key-order-flow-strategies-breakouts-trends-trapped-traders-and-stop-runs
  (absorption, initiative, exhaustion, control shift, squeeze, stop run - no entry / stop / target rules given).
- Dalton, J., Jones, E., Dalton, R. *Mind Over Markets* (1990; 2013 ed.): failed auctions, excess vs poor extremes, initiative vs
  responsive, open types, the 80% rule (from *The Profile Reports* 1987-91). Secondary: https://nexusfi.com/a/concepts/failed-auction ,
  https://nexusfi.com/a/market-structure/single-prints-poor-highs-poor-lows-market-profile , https://nexusfi.com/a/concepts/80-percent-rule ,
  https://www.luxalgo.com/library/concept/80-percent-rule.md (80% is a rule-of-thumb label, not an audited statistic).
- Stacked imbalances / trapped traders (footprint educators; secondary): https://www.tradezella.com/learning-items/order-flow-terms-and-concepts ,
  https://www.tradingview.com/script/AhH1CM72-Bookmap-Traps/ , https://trader-dale.blogspot.com/2025/04/webinar-order-flow-imbalances-how-to.html
- Fabio Valentini (Robbins Cup; NQ order flow) as described by third parties (no primary written rules exist):
  https://www.tradezella.com/playbooks/auction-market-playbook , https://www.tradezella.com/strategies/auction-market-strategy ,
  https://atas.net/blog/volume-profile-strategy-nq-futures/
- Icebergs on CME: Zotikov, D., Antonov, A. (2021) "CME iceberg order detection and prediction", *Quantitative Finance* 21(11),
  1977-1992 (arXiv 1909.09495, https://ar5iv.labs.arxiv.org/html/1909.09495 ; ESU19 full-depth data); Frey & Sandas (2017), Christensen &
  Woodmansey (2013) (in LITERATURE.md). NexusFi note on native iceberg OrderIDs: https://nexusfi.com/a/market-structure/iceberg-orders-hidden-liquidity
- Footprint backtest methodology warning: https://elitetrader.com/et/threads/sharing-footprint-orderflow-pattern-backtest.388666/post-6231356
- Academic order flow (short horizons): Cont, Kukanov, Stoikov (2014); Gould & Bonart (2016); Stoikov (2018); Osler (2003, 2005) -
  full list in `research/orderflow/LITERATURE.md`.
