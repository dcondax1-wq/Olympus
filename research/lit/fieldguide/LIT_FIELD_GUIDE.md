# LIT field guide: what "LIT" means to the people who trade it (2026-12-21, research only)

**Plain summary (owner).** There is no single official LIT rulebook online. "LIT" = **Liquidity Inducement Theorem/Theory**, a
branch of Smart Money Concepts (SMC) / ICT. Every public version shares one story: *mark where stops sit (liquidity), wait for
a small trap (the inducement) to be taken, wait for the big pool to be swept in a session window, then trade the turn only
after a lower-timeframe break of structure, entering on the imbalance/order block that break leaves, stop behind the sweep,
target the liquidity on the other side, and only in the direction of the higher-timeframe bias.* Our bot keeps the middle of
that story (sweep, inducement, shift, stop behind the extreme) but replaces three human parts with 2026-tuned numbers: **no
HTF bias**, **a VIX-band target instead of the opposing liquidity**, and **ATR thresholds / 1m CISD instead of a POI entry**.
Several of these swaps were tested before (see "Already tried"); section (d) lists every difference.

Sources are teachers' public pages, TradingView script descriptions, course outlines and education articles. All are
marketing-adjacent; no source publishes a verified track record. Rules below are what they *say*, not proof that it works.

## (a) Who teaches what

| Source | What it is | Concrete rules it gives |
|---|---|---|
| **LIT_GLOBAL_SYS** "Liquidity Inducement Theorem / SMC IDM" (ysorokin85), [TradingView](https://il.tradingview.com/script/elbmhvj5-lit-globas-sys-liquidity-inducement-theorem-smc-idm) | invite-only indicator; most detailed public LIT rule text | Pullback = the next candle takes the previous candle's low (inside bars ignored). A new HH/LL only counts after price takes the **first valid pullback = inducement (IDM)**; then BoS / CHoCH. Order block = a candle that takes the prior candle's liquidity **with an FVG after it**. Two key POIs: **IDM OB** (first OB after the inducement) and **Extreme OB** (first OB before the CHoCH). Single-candle OB. "Three-minute rule" and "magic manipulation minutes" around Frankfurt / London / NY opens. Marketing: "highly effective and profitable". |
| **LIT Framework** (inspired by **UrsusNQ**'s YouTube markup, an NQ trader), [TradingView](https://www.tradingview.com/script/sLBa9M14-LIT-Framework/) | markup tool, "gives no signals" | Defaults: **30-minute liquidity**, **3-minute RBOS** (reversal break of structure = a candle **closes** through the opposing swing), 1-minute chart. Marks IDM / F-BOS (fake BOS) where tracked liquidity is taken, protected / weak highs-lows, POI boxes with a 50% line. |
| **LIT - Confirmations** (NicoSelman), [TradingView](https://in.tradingview.com/script/whsmlREo-LIT-Confirmations/) | the LIT checklist | In order: general liquidity to take? build-up for liquidity and future inducement? recent inducement? inducement with a vector (big) candle? relevant BoS? **POI imbalanced after the rBoS?** SMT? **timing** for the entry? left-side mitigation? then "set your targets". |
| **LIT - Timing** (Reimfx), [TradingView](https://in.tradingview.com/script/vukoCtAk/) | session boxes | Asia box (8 h); a fake break of the Asia high/low "induces liquidity" and price often reverses; **1-hour London-open and NY-open "inducement windows"**; M5 chart; PDH/PDL, PWH/PWL, day open. |
| Faciltrades "LIT basics" course (Spanish), [outline](https://faciltrades.odoo.com/slides/1-the-lit-basics-lit-liquidity-inducement-theorem-1) | paid course, lessons private | Topics: breakout / reversal / trend liquidity, inducement types and rulesets, LIT POIs, **timing cycle**, "signature trades" incl. pairs and the **Asia range**. |
| "Liquidity & Inducement Theorem" (Rasheed Sphere), [Selar](https://selar.com/liquidityinducementtheorem) | $7.53 e-book, sales page | Asia / London / NY traps, 90-minute cycles, **premium/discount**, OB / breaker / FVG, "confluences". No rules visible. Marketing: "supply and demand is outdated". |
| SMC inducement education: [innercircletrader.net](https://innercircletrader.net/tutorials/what-is-inducement-in-forex/?ref=fxopen.com), [LuxAlgo](https://www.luxalgo.com/library/concept/inducement/), [TradingFinder](https://tradingfinder.com/education/forex/inducement), [valid pullback](https://innercircletrader.net/tutorials/3-step-guide-to-master-valid-pullback/) | glossaries | IDM = the first valid pullback of the leg that broke structure; it is **bait, not the entry**; wait for it to be swept, then enter at the OB/FVG beyond it **after a lower-timeframe CHoCH/MSS, in the HTF bias direction**; stop beyond the swept extreme. |
| ICT 2022 model (Michael Huddleston; secondary write-ups [Quantum Algo](https://www.quantum-algo.com/blog/guides/ict-2022-model-complete-guide/), [TradingView](https://www.tradingview.com/script/Doc312Ae/)) | the model LIT grew out of | Sweep a session/prior-day high or low -> **displacement that leaves an FVG** -> market structure shift -> enter on the FVG -> **target the opposing liquidity**. |
| ICT Silver Bullet ([TMGM](https://www.tmgm.com/en-in/academy/trading-academy/silver-bullet-strategy), [chartinglens](https://chartinglens.com/blog/ict-silver-bullet-strategy)) | time-window model | Windows 03-04, **10-11**, 14-15 ET; liquidity taken before the window, FVG inside it; target the other side's liquidity (some: 2R). |
| ICT Power of Three / Judas swing ([TradingView](https://www.tradingview.com/ideas/powerofthree/), [TMGM](https://www.tmgm.com/en/academy/trading-academy/judas-swing), [MQL5 18-year gold test](https://www.mql5.com/en/blogs/post/778873)) | session model | Asia = accumulation, London = manipulation (fake break of Asia H/L), NY = distribution. **London killzone ~02:00-05:00 ET**, NY ~07:00-10:00 ET. The independent gold test found the Judas reversal at **50.0%** of 4,841 days (= a coin). |
| Premium / discount ([LuxAlgo](https://www.luxalgo.com/library/concept/premium-and-discount/), [alphaexcapital](https://www.alphaexcapital.com/smart-money-concepts/premium-and-discount-zones-in-ict)) | filter | Split the dealing range at 50%: in a bullish bias **buy only in discount**, sell only in premium. Even supporters call it "a bias filter, not a law". |

## (b) The common core (every version)

1. **HTF bias / draw on liquidity first** (daily or 4H structure, premium/discount): trade only toward the draw.
2. **Liquidity** = session highs/lows (Asia, London, NY), PDH/PDL, PWH/PWL, equal highs/lows, swing highs/lows (UrsusNQ: 30m).
3. **Inducement** = a small, recent pullback/swing in front of the big pool that traps early traders; it must be taken before
   the real move. (Only LIT_GLOBAL_SYS defines it mechanically: the first valid pullback; no distance or age numbers anywhere.)
4. **Sweep** of the pool, ideally in a **time window** (London open, NY open; Asia-range fake break).
5. **Confirmation** = lower-timeframe break of structure back the other way: RBOS / CHoCH / MSS = a candle **close** through
   the opposing swing, usually with a displacement (big, "vector") candle that leaves an **imbalance (FVG)**.
6. **Entry** at the POI that break leaves (FVG or order block, often its edge or 50%), not at the break itself.
7. **Stop** beyond the swept extreme. 8. **Target** = the opposing liquidity (internal first, then external).
9. Few trades: 1-2 a day in the windows; skip red-folder news (not stated as a number anywhere).

## (c) The most famous entry models as exact, testable rules (NY time, 5m chart where no timeframe is given)

**M1. LIT inducement-sweep model (LIT_GLOBAL_SYS + LIT Confirmations + UrsusNQ framework)**
- HTF bias: 4H structure (last 4H close beyond a 4H swing; up = longs only). [teachers: "HTF bias"; 4H is the common choice]
- Liquidity: Asia high/low (8-hour box), PDH/PDL, 30-minute swing highs/lows not yet taken.
- Inducement: at least one 5m swing low above the pool (for a long) that is taken on the way down, before the pool is swept.
- Sweep: price trades through the pool (any distance) inside a window (London 02-05, NY 07-10).
- Confirmation: RBOS = a 5m close above the last swing high before the sweep extreme; the break leg must leave an FVG.
- Entry: limit at the FVG edge (first touch). Stop: 1 tick beyond the extreme.
- Target: the nearest opposing untaken pool at least 2R away (no 2R pool = no trade). Hold to target/stop/flat.
- One trade a day.

**M2. ICT 2022 model** - same as M1 but liquidity = session/prior-day highs and lows only, no inducement requirement, entry
at the FVG of the displacement, target opposing liquidity. (Already tested 2026-11-23 "as taught": 0.2-1.5 trades/week, PF ~1.)

**M3. Silver Bullet** - liquidity taken before 10:00; first 5m FVG formed 10:00-11:00 in the direction away from the swept
side; enter at the FVG; stop beyond the swing; target the opposing liquidity or 2R. (Tested 2026-11-23: no edge.)

**M4. Power of Three / Judas** - mark Asia H/L (18:00-00:00); London (02-05) fakes one side and closes back inside; 5m MSS;
enter the retrace; target the other side of Asia / NY expansion. (Tested 2026-11-20 and 11-23: Judas +$1,672 Jan-Jun, then
-$2,244 Jul-Oct, -$11,472 2021-25. The independent gold test also found a coin flip.)

## (d) Textbook LIT vs OUR LIT (STRATEGY.md sections 1-11)

| # | Topic | Textbook LIT | Our LIT | Already tested? |
|---|---|---|---|---|
| 1 | **HTF bias** | Mandatory: trade only with the daily/4H draw; counter-trend sweeps skipped | **None**: longs and shorts on any sweep | Yes, 2026 only (2026-10-18, 75 HTF confluences: "with the draw" flips between halves, loses as a filter); bias size tilt rejected 12-02. Re-tested here incl. 2021-25 + fresh. |
| 2 | **Target** | Opposing liquidity (next pool) | **VIX band** from the 18:00 open, 1.5R-8R, banked at 8R | Yes: DOL targets 2026-12-01 (50 variants), owner fixed-R targets 12-01: all lost to the VIX band in 2026 |
| 3 | **Entry** | On the POI (FVG / OB) the break leaves, often its 50% | Limit at the 5m CISD level, then a **1m CISD** confirmation, market at the next 1m open | OB / HTF OB entries (84, 10-18), entry precision (43), 1m refinements (11-26): today's entry best. Re-tested here (M1 FVG entry). |
| 4 | **Confirmation** | RBOS/CHoCH: close through the opposing **swing** | **CISD**: close through the open of the last down-candle run (earlier, smaller) | Partly (report tests 10-18). M1 here uses the swing. |
| 5 | **Inducement** | First valid pullback; no numbers | Swing within **1 ATR**, **<= 36 bars** old | Inducement room / hierarchy / speed (176 variants, 10-18) |
| 6 | **Sweep size** | Any take of the level | **>= 0.5 ATR** past the nearest level, new 2-hour extreme | Depth tested 10-18 |
| 7 | **Displacement** | "Vector candle", imbalance (FVG) | Body **>= 0.8 ATR** | FVG as displacement quality (10-18) |
| 8 | **Sessions** | London 02-05 and NY 07-10 (or 1-hour open windows) | 02:00-15:30 continuously | Per-session (10-18, 12-02, 12-15) |
| 9 | **Premium/discount** | Buy only in discount of the range | Not used | Leg premium/discount (10-18), discount side (12-02): no |
| 10 | **Stop rule** | Beyond the extreme | Same + **skip if < 8 or > 80 pts** | Wider caps rejected 11-27 |
| 11 | **Management** | Hold to the pool; some move to BE after internal liquidity | **BE at +1R (+1.25 pt)**, **15-minute check** cut, flat 15:55 | Many (lit-adv-management, 11-24 stops x targets x time) |
| 12 | **Sizing** | Fixed % risk | Two-week eval sizing ("one winner passes"), $800 x 20/stop rule | Owner-approved |
| 13 | **News** | Skip red-folder news | No news filter | News filters rejected (12-02) |
| 14 | **Timeframes** | HTF (4H/1H) -> 30m liquidity -> 1-5m entry | 5m everything, 1m entry | - |

**Things real LIT traders do that our bot does not:** HTF bias (1), opposing-liquidity target (2), POI/FVG entry (3),
swing-based RBOS (4), killzone-only (8), premium/discount (9), news skip (13).
**Things our bot does that no textbook does:** ATR thresholds (0.5 / 1 / 0.8 ATR, 36 bars), the VIX band and 8R bank,
the 8-80 pt stop gate, the 1m CISD trigger, the 15-minute check, BE at exactly +1R + 1.25 pt, the two-week sizing.

**What this means.** Most textbook pieces have already been tested on our data one at a time in 2026 and lost to the tuned
version. What has NOT been tested is the textbook model **as a whole, with zero tuning, on 2021-25 and the fresh weeks**, and
the HTF bias on 2021-25 / fresh. That is Phases 2-3 (PREREG.md, RESULT.md).
