# Order-flow playbook: the known, actually-taught setups and where each stands here (day-1215-flow, 2026-12-15)

Sources were read on the web on 2026-12-15 (links below). **No educator publishes audited trade lists or statistics**; every
"edge" in this table is anecdote until tested. [Q] = the source states it; [R] = our mechanical reading of a qualitative rule.
"Our number" = per 1 micro MNQ, costs in ($2.90 per round trip). PC year = graded on the PC's real tick year, out of sample.

| # | setup | source | exact rule (as taught) | data | tested here? our number |
|---|---|---|---|---|---|
| 1 | Absorption at a level | Jigsaw / P. Davies (Confirming Levels PDF) | ~3x the regular volume at or near a PRE-MARKED level, delta keeps going one way, price does not [Q]; aggressive entry while it prints, conservative after a 2-4 tick push-through fails [Q]; "fading all absorption will fail" | tick + DOM (1m footprint approximates) | **AJ (new, today)**: 2 trades in 91 sessions (fires ~0.1/wk on 5m). Twin LT (touch a level, close back) 88 trades PF 0.89 -$292; 2021-25 1,050 trades PF 0.77 -$4,908. PC year: pending `ofw` |
| 2 | Absorption, classic footprint (high volume, small range, delta against price) | ATAS, NinjaTrader, Trader Dale blogs | anomalous volume at a level, one side dominates, price stalls [Q]; Dale: only at strong S/R, 30m level + 5m footprint, enter as price leaves [Q] | 5m footprint | **AS / AK (new)**: **0 trades** - this bar shape is 0.45% of NQ 5m bars, 2 at a level in 91 sessions. Not a 5m pattern; re-test on 1m (on from tonight) |
| 3 | Delta reversal at the "line in the sand" | Axia (manage trade with footprint) | at a pre-marked level, hard selling bar immediately reversed by hard buying, no new initiative [Q] | 1-5m footprint | = DF delta flip after a sweep: PC year 70 trades PF 1.39-1.44 +$1,516-1,650 (H1 +, H2 -), FAIL. **DFX complete (scale-out, runner to the opposite extreme)**: smoke 28 trades PF 0.56 -$713; proxy 2021-25 536 PF 0.99 -$188 |
| 4 | Absorption pullback / one-time-framing continuation | Axia (8,780-lot initiative bar, pullback 4,468 then 2,719) | after an initiative bar the counter-move is smaller in volume and range; a negative-delta pullback bar is absorbed, the next bar makes no lower low -> long [Q] | 5m footprint | **PB (new)**: smoke 27 trades PF 0.81 -$122; flow beats its price twin (PBP 72 PF 0.53 -$1,089) but still loses; twin 2021-25 PF 0.80 -$4,527 |
| 5 | Breakout failure into large resting size | Axia | breakout hits big resting size, fails twice -> flip [Q] | DOM | NEEDS DOM (0 days) |
| 6 | Iceberg / reload | Jigsaw, Bookmap Iceberg Tracker, Axia | size refills instantly at the same price as it trades; more traded than shown [Q] | DOM events + trades in order | detector written (engine/dom_detect.py), no data |
| 7 | Sellers fade / pulling | Jigsaw PDF | repeated hits into a price with shrinking size; 3-4 min unhit -> other side steps in [Q] | tick + DOM | NEEDS DOM; pull/stack detector written |
| 8 | Trapped large aggressors | Jigsaw PDF | 900-1,200 lot sells at the low, no follow-through; buys 1.5-2x sells, 6-12 tick bounce, enter the retrace [Q] | tick sizes | TESTED: LF big-lot fade PC year 132 PF 0.75 -$1,381; TRIDENT AL; OF5 rejected |
| 9 | Offer-pulling break timing | Jigsaw PDF | buy a break only when the offer shrinks / stops refreshing [Q] | DOM L1-5 | NEEDS DOM; an execution filter (seconds), not a setup |
| 10 | Diagonal + stacked imbalances as S/R | Valtos / Orderflows, ATAS, Dale | ask >= 3x bid one tick lower (250-400%), >= 3 stacked = zone; trade the first retest [Q] | 1-5m footprint | TESTED: SZ zone retest PC pending / smoke 9 tr PF 0.43; S3 follow PF 0.64; POSEIDON drive-stack PC year 78 PF 1.14 FAIL |
| 11 | Exhaustion print | Valtos | very low volume at the bar's extreme (<= 9 lots in most markets) at swing / day highs-lows [Q] | 1-5m footprint | **EX (new)**: smoke 58 trades PF 0.61 **-$873** (beats its price twin -$1,441 but loses); twin 2021-25 1,003 PF 0.90 -$2,810 |
| 12 | Delta divergence / CVD divergence | most footprint courses, NinjaTrader | new high with negative delta -> reversal [Q] | footprint / CVD | TESTED x5: of2 S1 dead, OF6, P4, V2, BVC proxy refuted |
| 13 | Unfinished auction (both sides > 0 at the extreme) | ATAS, Dalton | unfinished extremes "act as magnets" [Q] | footprint | TESTED: poor high/low magnet rejected (11-23), traded through 45% vs 45% any extreme |
| 14 | Volume-cluster pullback | Trader Dale | in a trend, limit at the near edge of a heavy-volume cluster, stop behind it, target the next volume area, R:R >= 1 [Q] | profile (1m bars enough) | **VC (new, prior-session POC, responsive flow)**: 1 trade in 91 sessions (-$113); twin 2021-25 154 PF 0.65 -$1,189 |
| 15 | LVN pullback with aggression | F. Valentini (secondary sources) | trend leg profile, pullback to an LVN, aggression with the trend, stop beyond the LVN | 1m + tick | TESTED: LV (developing profile) smoke PF 0.08; OF3 prior-day LVN rejected |
| 16 | Initiative vs responsive auction | Dalton, Axia | break of value on initiative flow continues; responsive = fade | footprint | TESTED: ofcont IB PF 0.76, SG 1.08 (PC year) |
| 17 | Opening drive / first hour with CVD | Dalton open types, footprint traders | one-way first hour with aggressive flow -> trend day, hold | 5m delta | HC 2R PC year 96 PF 1.22 +$1,973 FAIL (bar 1.3). **HCX complete (half at 1R, BE, runner to 15:55)**: smoke 39 PF 1.77 +$2,027 (2R version +$3,545 on the same days); see the result |
| 18 | VWAP-band absorption fade | widely taught | +2 sd, aggressive buyers, no progress -> fade | footprint | TESTED: VB smoke PF 0.62; VWAP 2SD 16 versions rejected |
| 19 | Market sweep (one burst takes several levels) | Orderflows, Bookmap | momentum / stop run; Valtos: misleading in thin NQ / MNQ [Q] | tick | TESTED as SG sweep-and-go PF 1.08, ORB / range-break grids 0 pass |
| 20 | Bait walls / spoofing | Bookmap | wall disappears as price approaches, no prints there; fade the break after a pulled wall [Q] | DOM | detector written; NEEDS DOM |
| 21 | OFI (Cont-Kukanov-Stoikov 2014) | academic | OFI explains ~65% of 10 s price changes in the SAME interval; not tested as a forecast [Q] | best bid/ask updates | **measured here at 5m: same-bar r +0.47, next bar -0.02** -> nothing to trade at our clock |
| 22 | Multi-level / deep OFI forecasting | Xu-Gould-Howison 2019; Kolm-Turiel-Westray 2023; Cont-Cucuringu-Zhang 2023 | forecast horizon ~2 mid-price changes; 1-minute-ahead out-of-sample R^2 negative; profits before costs | 10-level book | not capturable at 1-2 s retail latency |
| 23 | VPIN | Easley / Lopez de Prado / O'Hara vs Andersen-Bondarenko | volume-bucket toxicity; peaked AFTER the 2010 crash | tick | TESTED as a LIT / ATLAS filter (night-1215-ofnew): costs money; PC test of "LIT on toxic flow" pending |

## Common threads (what all the sources agree on)
1. A level chosen BEFORE the signal is required; absorption away from a level is noise (Jigsaw, Dale say so outright).
2. Absorption is relative ("3x regular", "15x the adjacent levels") and happens in seconds; on 5m bars it is mostly invisible.
3. Most entries wait for confirmation / a retest (Jigsaw "second chance", Axia no-lower-low bar, Dale limit at the cluster edge).
4. Stop just beyond the absorption / cluster extreme; target the next volume reference; scale out, then break-even (Jigsaw).
5. Thresholds (300% imbalance, 3 stacked) are industry defaults, not researched values.
6. The academic evidence is real but contemporaneous: order flow tells you what is happening, not what happens next.

## Links
Axia: https://axiafutures.com/blog/how-to-manage-your-trade-using-footprint , https://axiafutures.com/blog/breakout-absorption-with-large-order ,
https://www.jigsawtrading.com/blog/iceberg-orders-axia-perspective/ . Jigsaw: https://www.jigsawtrading.com/wp-content/uploads/2013/11/ConfirmingLevelsWithOrderFlow.pdf ,
https://www.jigsawtrading.com/blog/trade-video-using-order-flow-manage-trades-thin-markets/ . Orderflows (Valtos) indicator doc:
https://gocharting.com/docs/orderflow/orderflowtrader ; exhaustion: https://readray.ai/it/notes/order-flow-trading-20251209/easiest-orderflows-exhaustion-setup .
ATAS footprint patterns: https://learn.atas.net/volume-basics/volume-analysis/footprint-patterns . NinjaTrader: https://ninjatrader.com/futures/blogs/footprint-charts-guide/ .
Trader Dale: https://trader-dale.blogspot.com/2024/09/order-flow-how-to-trade-absorption.html , https://trader-dale.blogspot.com/2025/06/live-trade-breakdown-volume-profile.html ,
https://trader-dale.blogspot.com/2025/06/order-flow-3-key-patterns-to-spot.html . Valentini (secondary): https://www.tradezella.com/playbooks/auction-market-playbook .
Bookmap: https://bookmap.com/wiki/Iceberg_Orders_Tracker , https://bookmap.com/blog/how-price-reacts-around-fake-liquidity-bait-walls-and-phantom-size .
Academic: Cont, Kukanov, Stoikov 2014 (arXiv 1011.6402); Xu, Gould, Howison 2019 (arXiv 1907.06230); Kolm, Turiel, Westray 2023 (SSRN 3900141);
Cont, Cucuringu, Zhang 2023 (arXiv 2112.13213); Andersen & Bondarenko (SSRN 2062450). Earlier list: research/ofhunt-2026-12-14/PRO_METHODS.md.
