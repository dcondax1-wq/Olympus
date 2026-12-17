# NEW edge candidates (night 2026-12-16/17) - ranked, research only

Inventory of what was already tested: `research/edge_1217/INVENTORY.md`. Markets, MFFU rules for them, free data routes:
`research/edge_1217/MARKETS.md`. Every candidate here is a market we never tested, a mechanism we never tested, or data we
never had. Nothing changes a live bot; each entry is a pre-registration draft for the tests helper (branch
`night-1217-edge-tests`) under `.claude/skills/strategy-test/SKILL.md` (pick / check splits, costs in, Holm, placebo).

**Status: FINAL (04:15 ET, 2026-12-17).** Includes the tests helper's verdicts on every candidate our data can test (C06 NQ+ES,
C08, C11, C20, C23: 0 pass) and its power study; every other-market rule is wired in its battery and waits for the export. Built from: repo inventory (191 rejected entries + order-flow brain), 3 web research
helpers (order-flow / AMT practitioners, academic literature, prop markets + data), papers checked first-hand (links at the end).

## Why "nothing works" so far, and what changes the odds (read this first)
1. **Tens of thousands of variants (idea mills alone ~95,000) were really ~15 mechanisms on ONE market and ONE regime split.** NQ flipped regime (2026 trending /
   high-vol vs 2021-25): LIT, ATLAS, ORB, PM breaks, mean reversion all flip sign with it. Testing more NQ rules re-tests the
   same coin. An independent third-party lab (ES/NQ/RTY/YM + 30 futures, 2010-2026, out-of-sample from 2022) finds the same:
   profile levels and day types carry RANGE information, not direction (INVENTORY.md).
2. **The edges that DO survive in the literature are small per trade and positively skewed** (noise-area momentum: ~40%
   winners, skew +0.6 to +2.9, Sharpe ~0.6 per market) or **volatility-state dependent** (opening-range breakouts on crude
   earn only in high-volatility states). Alone, each is too lumpy for a $2,000 trailing floor - exactly what the team found
   with noise-area and Drive-T on NQ ("real but thin"). **In a basket of uncorrelated markets the same rule reached Sharpe 1.65
   (33 futures, 2007-2024).** Right edges, wrong wrapper.
3. **Data, not ideas, is the bottleneck.** Two owner actions unlock 8 of the top 10: the NinjaTrader 1-minute exports for
   MCL / MGC (10 min each) and the one-time GitHub sign-in that uploads the PC's order-flow tick year.
4. **Dollar filter:** many "academically real" effects are a few basis points per trade (Treasury auctions, FX fixes,
   settlement momentum in bonds/FX) = below one tick of retail cost, and MFFU does not even list Treasuries. Those are ranked
   low or dropped with the numbers, so nobody spends test budget on them.

5. **The proof bar itself (tests helper's power study, synthetic edges):** at 3 trades a week it passes a true PF 1.20 edge
   (after costs) only ~21% of the time, PF 1.37 ~58%, PF 1.80 ~92%; and a Builder 50K eval at the approved sizing needs
   about +0.5 R a trade to pass often. So the repo's 'real but thin' near-misses are probably real; what a prop account needs
   is either a second LIT-class edge or several small edges on independent markets - both need the other-market data.

## Ranked list
Score = evidence (A peer-reviewed + out-of-sample/replicated, B peer-reviewed or rigorous, C practitioner with numbers or
rules, D claims) x $ per trade after costs x MFFU fit x diversification vs NQ x data readiness.

| Rank | ID | Idea | Market | Data | Evidence | $/trade vs cost | Trades/wk | Testable |
|---|---|---|---|---|---|---|---|---|
| 1 | C01 | LIT (+ATLAS) on crude and gold micros | MCL, MGC | NT 1m export | own edge + C | LIT-sized (R multiples) | 2-4 / mkt | after export |
| 2 | C06 | Noise-area intraday momentum BASKET at 1/N risk: NQ + crude + gold (+ 6E mini) | NQ, MCL, MGC (6E) | NQ now; MCL/MGC export | **C+** (33 futures, SR 1.65 basket) + own NQ "real" | thin per leg, skewed | 3-8 total | after export (NQ+ES-only version KILLED tonight: corr 0.73) |
| 3 | C04 | Order flow on the PC's full NQ tick year (frozen DF/LF/HC + brain P4n/P3i/P6c + Valentini models) | NQ | PC tick store | own leads + C (A trader record) | R multiples | 2-5 | when data lands |
| 4 | C05 | Order flow on ES, the deep book (absorption sequence, lane A port, trapped traders) | ES/MES | PC ES ticks | C | R multiples | 2-4 | when data lands |
| 5 | C02 | Crude volatility-state ORB / pit-open drive (+ gold session-range twin) | MCL (MGC) | NT 1m export | **B** (CL ORB OOS 1983-2011) | +13-36 bps/day gross in CL | 2-4 | after export |
| 6 | C03 | Crude EIA Wednesday: front-run / fade / break / EIA-day momentum | MCL | NT 1m export | B-/C | event-sized | 1 | after export |
| 7 | C12 | Order flow on crude / gold ticks (absorption at session extremes) | MCL/CL, MGC/GC | LE_TickRec extension | C | R multiples | 2-4 | after code + backfill |
| 8 | C15 | Volatility-state rotation across markets (meta-overlay for C01/C02/C06) | all | exports | B (vol-state papers) + own | n/a | n/a | after C01/C06 |
| 9 | C14 | Gold "Asia up, US down" drift (stand-alone and as a side filter for MGC rules) | MGC | NT 1m export | B-/C | ~1 bp/hr scale | 5 | after export |
| 10 | C25 | Gold "flat-day" prior-day high/low breakout, out at session end (Unger Academy intraday rule) | MGC | NT 1m export | C/B- (vendor, live since 2016, unaudited) | ~$160 per GC avg (vendor) | ~1.4 | after export |
| 11 | C19 | Crude hour-of-day seasonality (estimate 2010-20, test 2021-26) | MCL | NT 1m export (from 2010) | B (QF 2025, Brent) | unknown | daily | after export |
| 12 | C07 | FX-fix "W" on the 6E mini (Europe window), high-VIX filter | 6E | NT 1m export | **A-/B**, decaying | 1-3 bp/leg vs 0.45 bp tick | 10 legs | after export |
| 13 | C24 | Crude intraday momentum into settlement (sign of prior settle -> 10:00; EIA days 10:30 -> 11:00) | MCL | NT 1m export | B (conflicting papers) | small | 5 | after export |
| 14 | C10 | Round-number stop cascades / take-profit bounces | 6E, MGC, MCL | NT 1m export | B mechanism / D rule | small-medium | 3-5 | after export |
| 15 | C13 | Settlement-window momentum in gold (Baltussen) | MGC/GC | NT 1m export | A- effect / C net | ~1 bp vs 0.5 bp cost | 5 | after export |
| 16 | C16 | FOMC-day short-USD on 6E | 6E | NT 1m export | B | event | 8 / year | after export |
| 17 | C17 | Month-end London-fix flow and post-fix fade | 6E | NT 1m export | B, decayed (minute reversals gone after 2015) | small | 12 / year | after export |
| 18 | C18 | Trader Dale volume-accumulation first touch (30-min HVN) | 6E | NT 1m export | C | ADR-scaled | 2-3 | after export |
| 19 | C09 | 6E London-open Asian-range break, short-side bias | 6E | NT 1m export | C rule, **negative 2016-26 backtest** (PF 0.87) | small | 2-3 | after export |

**Testable tonight on data already in the repo:** nothing left - every candidate our NQ / ES data can test was run tonight
(below). Everything ranked above waits for the MCL / MGC (/ 6E) exports or the PC's tick store; MARKETS.md section 5 and
OWNER_CARD.md list the owner's steps. The tests helper's one-line battery (`tools/other_markets_battery.py all`) is ready for
the export; it reaches the PC with its Fri 12-18 17:02 ET update (until then the PC runs LIT per market with
`tools/other_markets.py <SYM> --comm`).

**Already tested tonight by the tests helper (branch `night-1217-edge-tests`, `research/edge_1217/TABLE.md`, costs in):**
| ID | Result | Verdict |
|---|---|---|
| C08 pre-release drift | the published effect IS visible in 2021-25 (09:40->10:00 sign matches the 10:00->10:05 move 57.9% of 164 release days vs 50.7% on 687 other days, p ~0.02) and **gone in 2026** (56.5% / 45.5% / 33%); best trade variant PF 1.16 / 2.01, 0.8 a week, placebo Holm 0.86 | REJECTED (decayed, as warned) |
| C06 NQ + ES legs | NQ +$41,199 (DD -$10,133), ES **-$15,430** (DD -$20,190), basket at $250 each +$12,984 (DD -$7,597), 2025-04 .. 2026-12, $500 risk; daily corr **0.73** > the 0.6 kill line | KILLED as an equity basket; the basket test needs crude / gold legs (as ranked) |
| C11 multi-day balance (ShadowTrader) | N2 go: 2021-25 PF 1.20 (+$1,649 a micro, 0.6 a week), 2026 PF 2.59 / 5.56 but **5 trades a half** (2026's wide ranges leave few 2-day balances); N2 fail loses both 2026 halves; N3 rare; with the C20 gate no better | REJECTED (too rare in 2026; fail side wrong) |
| C20 Dalton open-type gate | on the 10:00 drive: +0.02-0.03 PF (2021-25 1.16 -> 1.18, 2026 1.02 -> 1.05 / 1.03 -> 1.05) | REJECTED (adds almost nothing) |
| C23 conditional gap-and-go | NQ 30 min: **-$9,104 a micro 2021-25 (PF 0.70)**, +$1,532 / +$1,017 in the 2026 halves (PF 1.39 / 1.42); ES loses 2026 H1 | KILLED: the regime flip in one line |
| Own-signal regime switch on 15 flippers | trade a rule only while its own last 40 signals made money: cuts 2021-25 losses (C23 -$9.1k -> -$2.5k) but turns on and off late | 0 of 14 pass |
| C02 vol-state ORB, sanity on NQ / ES | plain PF 1.21 / 1.17 / 0.79 (NQ), 0.89 / 1.04 / 0.61 (ES); the vol gate does nothing on equity indices - as expected, the published effect is about crude | crude / gold need the export |

**Spec deltas for the tests helper's `xmarket.py` - APPLIED by the tests helper (commit 75a7ee39; C17 / C18 / C19 / C15 documented as not wired):**
1. **C02:** the implemented variants are the Drive-T port only. Add the documented edge = the volatility-state ORB: thresholds at
   the pit-open price +- 0.25 x ATR14 (MCL 09:00, MGC 08:20), first cross by 12:00, stop = the opposite threshold, exit 14:25
   (MCL) / 13:25 (MGC); variant gated on 20-day realized vol in the top 30% of its trailing year; variant at 0.5 x ATR14. Keep
   the Drive-T port as variant (d). Lundstrom's crude ORB is NEGATIVE in low-vol states and positive in high-vol states, so an
   ungated test alone can reject a real effect.
2. **C07 / C09 / C10 on euro FX:** cost them as the **6E mini** ($6.25 tick, $5.12 RT = ~0.4 bp a round trip + 1 tick ~0.45 bp),
   not M6E ($1.25 tick, $1.44 RT on 1/10 the notional = ~1 bp + 0.9 bp): the micro alone eats a 1-3 bp edge. Add C07's high-VIX
   variant (prior-day VIX above its 1-year median; the paper finds larger reversals when VIX is high).
3. **C03:** add R1 front-run (Geman & Li's exact window: sign of 10:20 -> 10:25, enter 10:25, exit 10:45; evals / Builder only) and R4 (sign of 10:30 ->
   11:00, hold 14:00 -> 14:25); the current break / time / fade variants cover R2-R3.
4. **New once MGC / MCL exist:** C25 (gold flat-day PDH/PDL breakout), C14 (gold 18:00 -> 03:00 long vs always-long), C24
   (crude momentum into 14:30 settlement).

**Not tradable at MFFU (kept for the record):** Treasury auction "V" (C21, NY Fed 2026, A-/B+; MFFU lists no Treasury
futures, Topstep does), NG storage-day short (C22, NG restricted at MFFU since Feb 2026, decaying), settlement momentum in
Treasuries / NG / SI (restricted or not offered).

---

## C01 - LIT (and ATLAS) on crude and gold micros  [rank 1]
- **Why new:** never run (no data on disk); `tools/other_markets.py <SYM>` already does import + the whole proof + the
  together-with-NQ eval Monte Carlo. Only ES was tried (failed on costs).
- **Why crude and gold, not Russell / Dow:** 2026 daily correlation with NQ: WTI **-0.28**, gold ~0 to +0.2, Dow +0.66,
  Russell ~+0.75. MFFU round trip as % of a typical stop: MCL 2.9%, MGC 2.3%, MNQ 1.5%, but MYM / M2K 5.4%. So M2K / MYM
  mostly add NQ risk at 3x the cost share; run them only as controls.
- **Rules:** exactly `docs/OTHER_MARKETS.md` (pre-registered there: LIT as live, stops x0.8 / x1.25 neighbours, pit variant,
  own-RV target band). Two extra pre-registered variants, one each, not a search:
  - **pit box:** the market's own opening auction as a liquidity box (gold 08:20-09:30 ET, crude 09:00-10:00 ET), like NY 09:30-10:30 on NQ;
  - **event guard:** flat and no entries 10:28-10:32 ET on EIA days (crude; MFFU Tier-1 for energy on Rapid / Pro funded)
    and 08:28-08:32 on CPI / NFP days (both).
- **Mechanism:** stop clusters at session highs / lows exist in every liquid market; LIT's 2026 money is a long-volatility
  payoff (random side still +0.47R in 2026), so it pays wherever a market is in an expanding regime. Crude (WTI $60 -> $114
  -> $78 in 2026) and gold (median day ~2.9%) are in their own high-volatility regimes, on different clocks from NQ.
- **MFFU fit:** MCL $1 a tick, $1.16 RT (cheapest micro; may rise after CME's Oct fee change); MGC $1 a tick, $2.20 RT,
  **micro-metals cap 3 (25K) / 5 (50K)**, gold's day range ~$970 per MGC = only LIT-style tight structural stops fit. All bots
  together under one plan cap (10 micros = 1 mini).
- **Kill test:** costs > 10% of R or 2026 H1 PF < 1.2 on the main variant.

## C06 - Noise-area intraday momentum as a multi-market basket  [rank 2]
- **Why new:** the team found the noise-area rule REAL on NQ futures in every span (placebo p 0.007) and rejected it only as
  a stand-alone prop strategy (27% winners, 18-23R drawdowns). Nobody ran the basket. Our own numbers
  (research/writeups/diversifier-search.md, $500 a trade, costs in): **+$64,331 over 2021-25 (PF 1.24, $1,292/month) and
  +$25,198 in 2026 (PF 1.52)**, daily correlation with LIT ~0, and **+$24,140 during LIT's 24 losing months of 2021-25** - it is
  the regime complement LIT lacks, held back only by its lumpiness (max DD -$11.3k = ~22R).
- **Where the diversification must come from:** NQ / ES / M2K / MYM legs move together (+0.66 to ~0.9), so the effective
  number of bets comes from MCL (-0.28 vs NQ in 2026), MGC (~0) and later the 6E mini (~0); equity legs beyond NQ add little.
- **Evidence (C+, checked first-hand):** the rule's authors applied the same rules to **33 futures (21 commodities, 12 equity
  indices), Jan 2007 - Sep 2024: only 2 lost money, average Sharpe 0.60, the diversified basket Sharpe 1.65**; per-market hit
  ratio 36-44% with positive skew +0.6 to +2.9 (Nasdaq SR 1.23, S&P 1.32, Russell 0.45; commodity names masked) -
  Zarattini, Aziz & Barbon, "Beat the Market" (2024), FAQ Q13. Supporting: Baltussen et al. (2021 JFE) intraday momentum in
  commodity futures; Li, Sakkas & Urquhart (2022, J. Financial Markets) stronger when volatility is high.
- **Rules:** the team's tested NQ rule `na_vm125_1000_n99_fixed` (research/writeups/diversifier-search.md) unchanged per
  market, each on its own main session (NQ 09:30-16:00; MCL 09:00-14:30; MGC 08:20-13:30; ES / M2K / MYM only as controls),
  exits by 15:55.
  Risk per leg = 1/N of the account's per-trade risk, max 3 legs open, one position per market. Judge the BASKET: daily P&L,
  eval pass / days, best-day share, max DD, per period (2026 H1 pick of the weighting only: equal vs inverse-vol, 2 variants).
- **Diversification check (pre-registered):** if the legs' pairwise daily correlation > 0.6, the basket is not a basket.
- **MFFU fit:** micros; more small winning days (helps the 50% best-day rule); total contracts under the plan cap.
- **Status:** the NQ + ES version was run tonight and KILLED (daily corr 0.73; ES alone -$15,430, NQ +$41,199, 2025-04 .. 2026-12)
  = exactly the equity-correlation problem above. The real test (NQ + MCL + MGC, then 6E) waits for the exports.

## C04 - Order flow on the PC's full NQ tick year  [rank 3]
- **Why new:** every order-flow verdict so far used 38-53 days; the brain study says the leaning patterns need 45-85+ days.
  The PC holds ~313 NQ days (uploads after the owner's `engine.ofgitpush --signin`).
- **Run as frozen (no re-tuning):** DF delta flip after sweep, LF large-lot fade, HC first-hour CVD (+ price-only twin HP)
  from `research/handoff/2026-12-07/of2/of_candidates.py`; brain patterns P4n (sweep with heavy flow WITH it reverses =
  trapped traders), P3i (initiative beyond value continues), P6c (strong CVD agreement mean-reverts) and the stacked-imbalance
  first-30 drive lead (rho +0.46, n 43), all from `research/brain-orderflow-2026-12-02/DESIGN.md`.
- **New, from a verified trader (add as 2 pre-registered rules):** Fabio Valentini (Robbins World Cup quarterly podiums:
  2nd Q4-2023 +68.6%, 3rd Q1-2024 +89.5%, 2nd Q4-2024 +218.3%, 3rd Q1-2025 +169.7%; NQ, NY session):
  - **Trend model:** balance -> imbalance (5m close outside the prior balance's value / the 08:00-09:30 range) -> pullback to
    the low-volume node of the impulse leg -> enter only with aggression in the trend direction (>= 30-lot NQ prints inside
    one minute and > 60% one-sided delta); stop beyond the aggressive print; target 2R / prior balance extension.
  - **Mean-reversion model:** failed break of a balance (look above and fail) -> reclaim -> pullback to the LVN with
    aggression toward value -> target the balance POC.
  The team ran a bar-only "Valentini auction trend" (no aggression) and it failed; the aggression trigger is the part only
  ticks can test. His three gates are all required ("no aggression = no trade"): state (out of balance), location (LVN),
  aggression; New York = trend model, London / lunch = mean-reversion only; fixed overlays: risk 0.25% a trade, **max 3 stops
  a day**, steps aside in consolidation. Rules are from third-party summaries of his public talks (C); the record is contest-verified.
- **Sharpen the live candidate (lane A absorbed-level fade) with Jigsaw's published numbers (4 cells, small Holm penalty):**
  absorption = volume at the swept-level band >= **3x** the median per-price volume of the last N minutes, OR aggressive
  sell/buy >= **2** with <= 1 tick of progress; allow a **2-4 tick** overshoot with FADING per-tick volume; entry = first trade
  back through the level, OR a limit at the level on the first retest; stop beyond the overshoot + 2 ticks; target the far
  side of the 30-min range or 2R; Valentini's 3-stops-a-day overlay fixed. Jigsaw: "fading all absorption will fail" - only
  at pre-defined levels. Academic caution (Osler; Frey & Sandas 2017): after a stop cluster is hit the default is
  CONTINUATION; absorption is what separates the reversal - which is exactly LIT's problem in 2021-25.
- **Kill test:** the pre-registered day counts reached and the 90% CI still covers 0.

## C05 - Order flow on ES, the deep book  [rank 4]
- **Why new:** every order-flow test was on NQ. Order-flow educators read absorption mainly on deep books: Jigsaw (Peter
  Davies) says ES and CL "give second chances" while NQ is "frenetic / thin"; Axia's examples are Bund, ES, gold. The PC's
  `LE_TickRec.cs` already backfills **ES** ticks (BackfillRoots NQ, ES, MNQ, MES), so the data is probably on disk.
- **Rules (pre-register 3):**
  - **Jigsaw absorption sequence:** at a key level (PDH/PDL, ONH/ONL, prior VAH/VAL), >= 3x the normal volume trades at the
    level, price pushes 2-4 ticks through with FADING volume, then trades back through the level -> enter on the way back
    (or the first retest), stop 1 tick beyond the push extreme, target 2R / opposite value edge. Jigsaw's own warning:
    "fading all absorption will fail" - so only at the pre-defined levels.
  - **Lane A port:** `engine/of_paper.py` absorbed-level fade unchanged except the tick size.
  - **Trapped traders (P4n) on ES.**
  - Two more Jigsaw tape reads with numbers (C): **imbalance without progress** = over 1-3 min at a level aggressive sells >=
    2x buys with <= 1 tick of progress, then the level untouched for 3-4 min -> enter the other way; **buyers-jump-in then
    retest** = buys 1.5-2x sells lift price 6-12 ticks off a low quickly, then a calm retrace (no large sellers, slow pace)
    back to the low -> buy the retest; never chase after the 8-tick move.
  Trade MES ($5/pt) so the stop fits $200-400. MFFU lists no Treasuries or Eurex products, so ES (and CL, C12) are the
  thick-book order-flow markets available.
- **MFFU fit:** ES and NQ are different underlyings (MFFU bans the same underlying, e.g. NQ + MNQ); still never hold opposite
  ES / NQ sides across accounts (reads as a hedge).
- **Kill test:** lane A on ES not better than lane A on NQ over the same days.

## C02 - Crude volatility-state opening-range breakout / pit-open drive  [rank 5]
- **Why new:** no crude data was ever tested. This is the best-documented single-market intraday edge outside equity indices.
- **Evidence (B, checked first-hand):** Lundstrom (Umea WP 861, rev. 2017): CL futures ORB (thresholds at open +- rho%,
  opposite threshold = stop, exit at the close), **out-of-sample average daily return +13 / +20 / +27 / +36 bps for
  rho = 0.5 / 1.0 / 1.5 / 2.0% (2,827 / 1,044 / 423 / 189 trades, 57-67% winners, all p < 0.001, no costs)** vs +4-6 bps on
  the S&P; returns are significantly NEGATIVE in the lowest volatility deciles and strongly positive in the top ones.
  Holmberg, Lonnbark & Lundstrom (2013, Finance Research Letters 10(1)): ORB on crude 1983-2011 significantly profitable,
  mostly in the last decade. Warning from the same author: "profitability is not robust to time" -> the vol gate matters.
- **Rules (pre-register 4):** open = NYMEX 09:00 ET price; rho in ATR terms.
  (a) thresholds open +- 0.25 x ATR14 (daily, own market), first cross between 09:00 and 12:00 -> enter, stop = the other
  threshold, exit 14:25 (before the 14:28-14:30 settle), no gate; (b) = (a) only when 20-day realized vol is in the top 30%
  of its trailing year (alternative gate, free: Cboe OVX / GVZ daily index above its 1-year median); (c) = (b) with 0.5 x ATR14; (d) Drive-T port: first 15 min (09:00-09:15) move >= 0.15 x ATR14 ->
  enter at 09:15 that way, stop 0.6 x ATR14, exit 14:25. EIA Wednesdays belong to C03 (skip them here).
  **Gold twin (1 rule):** same (b) on MGC at the COMEX 08:20 open, exit 13:25. Andrea Unger (World Cup futures champion
  2008 / 2009 / 2010, organiser-audited) publishes a GC 5-minute session high/low breakout: ~$388k since 2010, max DD -$31.4k,
  average trade ~$230, "out of sample since 2018" - vendor post, parameters withheld (B-), and his versions hold for days
  (MFFU needs the intraday cut).
- **MFFU fit:** MCL stop ~0.5 x ATR ~ $175-250 per micro in 2026 (fits a 25K at 1-2 micros); costs 2.9% of a stop.
- **Kill test:** (b) loses in 2021-25 or in both 2026 halves.

## C03 - Crude EIA Wednesday (10:30 ET)  [rank 6]
- **Why new:** no crude data was ever tested; EIA is the most-traded scheduled event in energy.
- **Evidence (B-/C):** Geman & Li (J. of Energy Markets): the WTI reaction lasts ~25 minutes then reverts quickly; some
  participants trade the number ~10 minutes early and following the 10:20-10:25 move beats trading the surprise after
  10:30. Ye & Karali (2016, Energy Economics): immediate inverse reaction, EIA larger and longer than API. Rousse & Sevi
  (2019, Energy Journal): pre-release drift, initial overreaction partly reversed. Wen, Indriawan, Lien & Xu (2023, Energy
  Journal 44(5)): on EIA days the 10:30-11:00 return predicts the last half-hour return (but Baltussen finds no CL intraday
  momentum in general). Conflicting = cheap to settle with data.
- **Rules (pre-register 4; Thursday 11:00 after a Monday holiday):**
  R1 front-run (the paper's window, verified in its abstract): sign of 10:20 -> 10:25 return; enter 10:25 that way, exit 10:45, stop 1.5 x the 20-day median 10:30-10:45
  range (**holds through the release: evals and Builder only; banned on Rapid / Pro funded by MFFU's Tier-1 EIA window**).
  R2 fade: at 10:35, if |10:29 -> 10:35| > 2 x its 20-day median, take the other side, stop 1 tick beyond the 10:30-10:35
  extreme, target the 10:29 price, out 12:30. R3 break: first 1m close outside the 10:30-10:35 range between 10:35 and 11:15
  -> that way, stop = the other side of the range, target 2R, out 12:30. R4 Wen: sign of 10:30 -> 11:00 return, trade
  14:00 -> 14:25.
- **MFFU fit:** R2-R4 are flat in the 10:28-10:32 window, so they are legal on every plan. **Trades/wk:** 1.

## C12 - Order flow on crude and gold ticks  [rank 7]
- **What:** the C05 rules on CL/MCL and GC/MGC at their session extremes and pit opens ("CL gives second chances": Jigsaw).
- **Data (free):** NT8 ticks are bid/ask-stamped for the last ~12 months; the lead extends `LE_TickRec.cs` BackfillRoots to
  MCL/CL and MGC/GC with their own front-month roll rules (monthly for CL) and the same nightly backfill runs. No owner clicks.

## C15 - Volatility-state rotation across markets (meta-overlay)  [rank 8]
- **Idea:** run the breakout / LIT family only on markets whose 20-day realized volatility is in the top 30-40% of their own
  trailing year; rotate risk to whichever markets are "hot". Pre-register as an overlay on C01 / C02 / C06 once 3+ markets exist.
- **Why:** ORB returns are negative in low-vol states and strongly positive in high-vol states (Lundstrom); intraday momentum
  is stronger in high volatility (Li, Sakkas & Urquhart 2022); FX-fix reversals and auction pressure also grow with volatility;
  and LIT's own 2026 edge is a long-volatility payoff. On NQ alone a vol gate flipped sign across periods (Atomic Edge 12-08),
  so the claim to test is the CROSS-MARKET rotation, not a single-market gate.

## C14 - Gold "Asia up, US down"  [rank 9]
- **Evidence (B-/C):** Blose & Gondhalekar (2014, Applied Economics Letters): COMEX gold 1985-2012 overnight returns positive,
  day-session returns negative, asymmetry weakening; Blose, Gondhalekar & Kort (2018, J. of Economics and Finance) same pattern;
  a CBS thesis (GC 2001-2018) +18.6%/yr annualized 17:00-03:00 ET vs -10%/yr the rest; FOREX.com hourly breakdown for 2026:
  Asia +3.4%, Europe -0.9%, US -28.1% (descriptive).
- **Rules:** long MGC 18:00 -> 03:00 ET (variant: to 08:15); mirror short 08:20 -> 13:25; **benchmark against always-long**
  (gold's trend inflates any long rule). Mainly useful as a pre-registered SIDE filter for C01 / C02 gold trades.
- **MFFU fit:** inside one Globex session; headline / gap risk under a trailing floor. Gold cap 3 / 5 micros.

## C25 - Gold "flat-day" prior-day high/low breakout  [rank 10]
- **Source (C/B-, vendor, unaudited):** Unger Academy (Andrea Unger's firm; Unger won the World Cup of Futures Trading 2008,
  2009, 2010) describes an INTRADAY gold rule on 5-minute bars: "if the last day closed not far from the previous one ... we
  will either go long if yesterday's high is broken or go short if prices fall below yesterday's low", symmetric for long and
  short, "closes the positions at the end of the session", monetary stop / target / breakeven; ~1,200 trades since 2008,
  net ~$202k per GC contract, average trade ~$162, "launched in 2016 and continues to perform". Parameters withheld.
  https://ungeracademy.com/blog/intraday-trading-on-gold-usd37-000-of-gain-in-2-years-with-these-strategies-rules-details
- **Why new:** PDH/PDL breaks and NR7 / inside-day breakouts were tested on NQ only; never on gold, and never conditioned on a
  small close-to-close change (a "flat" prior day, i.e. a one-day balance).
- **Rules (pre-register 4):** day = the 18:00-17:00 ET Globex session (closes = 17:00 settlement-session closes); flat day =
  |close(t-1) - close(t-2)| <= k x ATR14 (k 0.25; variant 0.5); entry = buy stop 1 tick above the prior day's high / sell stop 1 tick below its low,
  first trigger only, 18:00 -> 13:00 ET (variant: COMEX hours 08:20 -> 13:00 only); stop = 0.35 x ATR14 from entry; no target;
  exit 15:55 ET (MFFU flat 16:10). Event guard: flat 08:28-08:32 on CPI / NFP days.
- **MFFU fit:** MGC; the 2026 gold day (~$970 per MGC) makes 0.35 x ATR ~ $340 a micro: 1 micro on a 25K, 1-2 on a 50K (cap
  3 / 5). Costs $2.20 RT ~ 0.6% of that stop. **Trades/wk:** ~1.4 (vendor count). **Kill test:** both k loses in 2021-25.

## C19 - Crude hour-of-day seasonality  [rank 11]
- **Evidence (B, details paywalled):** Ewald, Haugom, Ouyang, Smith-Meyer & Stordal (2025, Quantitative Finance 25(11)):
  Brent tick data 2010-2021, significant hour-of-day peaks / troughs; some timed long-short rules earn significant alpha
  after costs.
- **Rule design:** NinjaTrader minute history goes back to ~2006, so estimate CL hour-of-day means on **2010-2020 only**, freeze
  the top 2 windows, then test 2021-25 / 2026 H1 / H2 (the split the team trusts).

## C07 - FX-fix "W" on the 6E mini  [rank 12]
- **Evidence (A-/B, decaying, checked first-hand):** Krohn, Mueller & Whelan (2024) JF 79(1):541-578: USD appreciates before the
  Tokyo, ECB (14:15 CET = 08:15 ET) and London 4pm (11:00 ET) fixes and depreciates after (inventory risk; t 4.5-11.7,
  1999-2019; CME futures 2006-2019 confirm: pre-ECB -5.06%/yr t -5.8, post-London +1.88%/yr t 2.6); EUR Europe-window 15.8%/yr
  gross, 56% of days positive; with half the indicative spread as cost Sharpe 0.12-1.03; below 5%/yr in 2018-19; larger when
  VIX is high. Nothing published after 2019, so 2021-26 is a true out-of-sample test.
- **Rules:** short 6E 02:00 -> 08:10 ET; long 6E 11:00 -> 15:55 ET; DST mismatch weeks shift the fixes by +1h. Variant: only
  when prior-day VIX > its 1-year median. Also usable as a side filter for any other 6E rule.
- **Why ranked low:** 1-3 bp a leg recently against ~0.45 bp a 6E tick plus $5.12 RT: thin per trade; only the 6E mini makes
  cost sense (M6E RT = ~19% of a typical stop), i.e. 50K accounts.

## C24 - Crude intraday momentum into settlement  [rank 13]
- **Evidence (B, conflicting):** Wen, Gong, Ma & Xu (2021, Economic Modelling 95; USO 2006-2018): the first half-hour return
  (plus overnight) predicts the last half-hour; Wen, Indriawan, Lien & Xu (2023, Energy Journal 44(5)): on EIA days the
  10:30-11:00 half-hour predicts it instead. Against: Baltussen et al. find CL intraday momentum NOT significant (t 0.25), and
  the Gao version failed on NQ. Supporting context: Jin, Kearney, Li & Yang (2020, J. Futures Markets 40(4)) in Chinese
  metals / ags, strongest after high-volume, high-volatility opens.
- **Rules (2 cells):** non-EIA days: sign(prior 14:30 settle -> 10:00) -> hold 14:00 -> 14:25; EIA days: sign(10:30 -> 11:00)
  -> hold 14:00 -> 14:25 (= C03 R4; count it once). Cheap; kill if both cells lose in 2021-25.

## C10 - Round-number stop cascades and take-profit bounces  [rank 14]
- **Evidence:** Osler (2003, J. of Finance 58(5)) from a bank's real order book: take-profit orders cluster AT round numbers,
  stop-loss orders just BEYOND them; Osler (2005, J. Int. Money & Finance 24(2)): price cascades after stops trigger. No
  tested futures rule (D). Round numbers were rejected on NQ only.
- **Rules:** levels 6E x.xx00 / x.xx50, gold $X0 / $X00, crude $X.00 / $X.50. Cascade: a 1m close >= 2 ticks THROUGH a round
  number after approaching from >= 0.5 x ATR5 away -> break entry, stop back beyond the number + 2 ticks, target 1.5R / 30
  min. Bounce twin: first touch that fails to close through within 3 bars -> fade, stop 2 ticks beyond, target 1.5R.

## C13 - Gold settlement-window momentum  [rank 15]
- **Evidence:** Baltussen, Da, Lammers & Martens (2021) JFE 142:377-403: rest-of-day return predicts the last 30 min before
  settlement; per contract significant for TU/FV/TY/US, NG, HO, SI, PL, GC (GC beta 1.09, t 2.95, out-of-sample R2 0.08%),
  NOT for CL, HG, 6E, 6J. Per trade ~1 bp in GC vs ~0.5 bp cost: marginal; NG / SI (the ones that clear costs) are
  restricted at MFFU. Rule: at 13:00 ET take sign(prior close -> 13:00) on MGC, exit 13:28. Rank kept low.

## C16 - FOMC-day short USD on 6E  [rank 16]
- Evidence (B): FOMC days carry a premium in FX (Brusa, Savor & Wilson 2020, Review of Finance 24(2): only FOMC, not ECB /
  BoE / BoJ days); rule: long 6E from the 18:00 open on FOMC eve to 15:55 FOMC day; 8 a year (low power). Tier-1: flat
  13:58-14:02 on Rapid / Pro funded.

## C17 - Month-end London-fix flow  [rank 17]
- Evidence (B, decayed): Melvin & Prins (2015, J. of Futures Markets) month-end equity-hedge rebalancing into the 4pm fix and
  a post-fix fade (72% of the 10:00-11:00 ET month-end move reversed by next noon London); minute-level reversals gone after
  2015 (FCA). 12 a year; low priority.

## C18 - Trader Dale volume accumulation on 6E  [rank 18]
- Practitioner (C): FX futures on 30-min charts; a high-volume node formed in a consolidation BEFORE a strong move; limit order
  at its first touch; stop and target 10-20% of ADR; skip if the target is < 10% of ADR. Volume-at-price from 1m bars.

## C09 - 6E London-open Asian-range break, short-side bias  [rank 19]
- Practitioner staple, but a 2016-2026 hourly EUR/USD backtest of the London breakout shows PF 0.87, -28% (backtrex.com, C,
  negative). Only the Krohn short-bias variant (EUR falls from the European open to the ECB fix) is worth one test.

## C08 - Pre-release drift before 10:00 ET releases  [tested tonight: REJECTED - real in 2021-25, gone in 2026]
- **Result (tests helper):** 09:40->10:00 sign matched the 10:00->10:05 move on 57.9% of 164 release days in 2021-25 vs 50.7% on
  687 other days (p ~0.02), then 56.5% / 45.5% / 33% in 2026 Jan-Jun / Jul-Oct / Nov-Dec; best trade variant Holm 0.86.
- **Evidence (B effect, D rule):** Kurov, Sancetta, Strasser & Halova Wolfe (2019) JFQA 54(1):449-479 (ECB WP 1901): E-mini
  S&P and 10y T-note 2008-2014, 7 of 21 market-moving releases show strong drift from ~30 min before, = 49% (E-mini) / 39%
  (T-note) of the total move; strong set = Conference Board Consumer Confidence, Existing / Pending Home Sales, ISM
  Manufacturing, ISM Non-Manufacturing (all 10:00 ET) + UMich preliminary. **Warnings:** returns in [t-30, t-15] do NOT
  predict [t-15, t-5s] in the paper; sample ends 2014 and the early-access practices behind it were stopped in 2013.
- **Rules:** `release_calendar_1000et.csv` (ISM Mfg = 1st business day, ISM Services = 3rd, CB = last Tuesday; approximate,
  see note). At 09:58 d = close(09:58) - close(09:40); if |d| >= k x ATR5(20-day) (k 0.5 / 1.0), enter d's way at 09:58, stop
  beyond the 09:40-09:58 extreme, exit 10:05 (variant 10:15). NQ and ES separately; 4 variants. On 5m bars (2021-25): use the
  09:40 -> 09:55 bar closes, enter 09:55, exit at the 10:05 / 10:15 bar close.
- **MFFU fit:** not Tier-1, but holding through a 10:00 release on a FUNDED account conflicts with MFFU's "2 min around any
  data release" protocol text -> Builder / evals only until support confirms in writing.
- **Kill test:** hit rate of d's sign vs the 10:00-10:05 move < 55% in 2021-25.

## C11 - Multi-day balance (bracket) break  [tested tonight: REJECTED - 2-day balances too rare in 2026]
- **Result (tests helper):** N2 go 2021-25 PF 1.20 (+$1,649 a micro, 0.6 a week), 2026 halves PF 2.59 / 5.56 on only 5 trades
  each; N2 fail loses both 2026 halves; N3 rare; the C20 gate adds nothing. A 2021-25-style market would make 'go' worth a re-run.
- **Why new:** every profile test used ONE prior day; the multi-day balance -> imbalance transition (Dalton / Steidlmayer's
  core trade, Axia's "2-day balance") was never run (repo grep: no "balance area", "bracket", "overlapping value").
- **Prior is low:** the third-party lab in INVENTORY.md finds profile levels carry range, not direction. Kept because it is
  cheap, frequent enough, and the acceptance (time) condition is different from a level touch.
- **Rules = ShadowTrader's published balance rules (Peter Reznicek), made codeable:** balance = "a tight range of two or more
  days" -> the last N sessions (N 2; variant N 3) each with a 70% value area (RTH volume-at-price from 5m bars) overlapping the
  previous day's by >= 50% of the smaller; bracket = the N days' RTH high / low, width W. **Look above (below) and go:** day N+1,
  acceptance = two consecutive 30-min (TPO) periods close outside the bracket -> enter at the 2nd close that way; stop back
  inside the bracket by 0.25 x W (or the 2-period extreme, the nearer); **target = 2 x W** ("target should be double the
  balance area"), else 15:55. **Look above (below) and fail:** price trades beyond the bracket, fails to accept and that 30-min
  period closes back inside -> enter the other way, **stop just beyond the probe extreme, target = the opposite bracket end**.
  Only at multi-day balance edges ("look above and fail is specific to activity around balance areas only"). Variants: N2/N3
  x go/fail = 4. One trade a day. Optional pre-registered gate from C20: "go" only on OD / OTD / OAOR-accepted opens.
- **Frequency (measured tonight, no P&L):** NQ 2021-26: N=2 balances on 33% of sessions -> ~1.24 bracket breaks a week;
  N=3 on 10% -> ~0.35 a week.

## C23 - Conditional gap-and-go  [tested tonight: KILLED - the regime flip]
- **Result (tests helper):** NQ 30 min -$9,104 a micro in 2021-25 (PF 0.70) vs +$1,532 / +$1,017 in the 2026 halves (PF 1.39 /
  1.42); 60 min the same shape; ES loses 2026 H1. An own-signal on/off switch did not rescue it (0 of 14 flippers pass).
- **Why new:** the team's gap work was gap FADES (+ G1 paper lead) and an unconditional gap-and-go (edge-hunt lane A: 2
  variants, 2 more void after a definition error). ShadowTrader's rule is conditional: it applies only when RTH opens outside
  the prior RTH RANGE (not just away from the close), and only to gaps that "don't fill right away".
- **Rules:** RTH open outside the prior RTH high / low; no trade back to the prior close by T minutes (T 30; variant 60) ->
  enter in the gap direction at T; stop = the gap-fill level (prior RTH close) capped at 0.6 x ATR14; exit 15:55. Skip the
  largest gaps early ("gaps larger than $20 in the ES are difficult ... avoid early in the day") = skip gaps above the 90th
  percentile of 2021-24 gaps. 4 variants (T30 / T60 x NQ / ES).
- **Evidence (C):** ShadowTrader premarket notes; Linnsoft "homework" ES base rates (ES opened outside prior value on 64% of
  1,439 days and moved back inside on 60% of those - descriptive, no control).
- **Kill test:** T30 and T60 both lose in 2021-25.

## C20 - Dalton open-type gate  [tested tonight: REJECTED - adds +0.02-0.03 PF]
- **Result (tests helper):** as a gate on the 10:00 drive, PF 1.16 -> 1.18 (2021-25), 1.02 -> 1.05 and 1.03 -> 1.05 (2026 halves).
- **Rule (codeable thresholds, TradingView "Open Type with Measured Outcomes"):** R = 20-session median RTH range, tolerance
  0.05R, drive 0.20R measured at minute 30. Open-Drive = near side within tolerance of the open, far side >= drive, minute-30
  close at least halfway out; Open-Test-Drive = a probe beyond a reference then a drive the other way; Open-Rejection-Reverse;
  Open-Auction in / out of range. Dalton: never fade Open-Drive; OAIR = fade extremes "outside in"; OAOR accepted = trend;
  ORR = initial extremes hold < 50%.
- **Use only as a pre-registered GATE (not a new search):** Drive-T (paper shadow) only on OD / OTD / OAOR-accepted days;
  C11 "fail" fades only on OAIR days; later the same gates on C02 at the 09:00 / 08:20 pit opens. Grade C: no outcome stats
  published, and the third-party lab warns in-progress day types match the final label only 50-61% of the time.

---

## Not tradable at MFFU (record)
- **C21 Treasury auction "V"** (Fleming, Liu & Nguyen, NY Fed Staff Report 1188, 2026; 33 years of 1-minute data): yields rise
  ~3 hours before the 13:00 ET auction and reverse after; yield pressure 0.68-1.19 bp full sample, **0.33-0.91 bp in
  2015-2024** (price terms 10y ~5.5 bp, 30y ~14.3 bp); Robeco runs it live on 10y futures. Real, but MFFU lists no Treasury
  futures, and per trade it is ~1 tick. Topstep only.
- **C22 NG storage Thursday short** (Prokopczuk, Wese Simen & Wichmann 2021, Energy Journal): net SR 1.76 2003-18, ~0.5 recently;
  NG / QG restricted at MFFU since 7 Feb 2026.

## Dropped before testing (do not re-open without a new angle)
| Idea | Why dropped |
|---|---|
| Overnight drift 02:00-03:00 (Boyarchenko et al.) on ES/NQ/YM | ~zero 2021-25 (NY Fed Liberty Street 2026, "The disappearing overnight drift"); team also rejected it |
| Bond / FX last-30-min momentum (Baltussen) | ~1 bp a day vs >= 1 tick cost; equity version already rejected on NQ |
| Pre-FOMC drift in Treasuries / FX, ECB / BoE / BoJ day drift | absent in the literature (Lucca-Moench; Brusa, Savor & Wilson) |
| Gold London-fix patterns 2004-13 | manipulation era; fix became an electronic auction in 2015 |
| Crude -> CAD lead-lag | CAD reacts within seconds |
| Goldman / GSCI roll front-running | multi-day calendar-spread trade |
| Pre-CPI drift on NQ | Kurov et al.: CPI drift only in bonds |
| The owner's London 3-scenario router | its parts are LIT itself + rejected day-type routing (INVENTORY.md) |

## Derived release calendar for C08 (this folder)
`release_calendar_1000et.csv`: ISM Manufacturing (1st business day), ISM Services (3rd business day), Conference Board
Consumer Confidence (last Tuesday), 2021-01 .. 2026-12, 10:00 ET, NYSE holidays. **Approximate:** a few months can be off by a
day (e.g. ISM Services Jan 2025 came out Jan 7, the rule says Jan 6; CB moves in December) - check the ISM / Conference Board
archives before trusting a single date.

## What was searched, including the dead ends (owner asked: Notion, YouTube, Discord, Reddit)
| Source type | What came back |
|---|---|
| Owner's own Notion trading notes | LIT course notes, a London 3-scenario model (covered, INVENTORY.md), blank AMT / volume-profile pages |
| Public Notion playbooks | no notion.site playbook with statistics found |
| YouTube | used through transcripts / decks / summaries: Jigsaw webinar decks (numbers), Valentini talk summaries, Unger Academy video transcripts (rules), Dalton excerpts; Axia / Bookmap / ATAS videos = case studies, no thresholds or stats |
| Discord | nothing public with rules or results |
| Reddit / NexusFi (futures.io) | not fetchable from the cloud (NexusFi blocks; Reddit only via search snippets); what surfaced is anecdotal (one 2023 r/FuturesTrading post on a gold system "up a few K"); no out-of-sample order-flow results anywhere |
| Substacks / vendor blogs | numbers without audits (e.g. a long-only intraday gold model PF 1.80 since 2002 = likely gold-trend beta, judge vs always-long) |
| Audited / contest records | Robbins World Cup (Unger 2008-10 champion, Davey 2005-07 podiums, Valentini quarterly podiums 2023-25); markets traded by annual winners are not disclosed |
| Independent controlled tests | perfiltrade.com (nulls on AMT levels; matches ours) |
| Academic | 17 effects reviewed (academic helper report), 8 papers checked first-hand (marked * below) |
**Bottom line on practitioners:** no order-flow / AMT educator publishes audited statistics; the usable parts are their exact
thresholds (Jigsaw 3x volume, 2-4 tick overshoot; ShadowTrader 2 TPO acceptance, 2x balance target; Valentini's 3 gates), which
only our own pre-registered tests can turn into evidence.

## Sources (first-hand checked marked *)
- *Zarattini, Aziz, Barbon (2024) "Beat the Market" incl. FAQ Q13 (33 futures): https://www.alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content
- *Lundstrom, "Day trading returns across volatility states", Umea Economic Studies 861 (rev. 2017): http://www.usbe.umu.se/digitalAssets/194/194520_ues861.pdf ; abstract https://swopec.hhs.se/umnees/abs/umnees0861.htm
- Holmberg, Lonnbark, Lundstrom (2013) Finance Research Letters 10(1):27-33: https://ideas.repec.org/a/eee/finlet/v10y2013i1p27-33.html
- *Krohn, Mueller, Whelan (2024) JF 79(1) - BoC SWP 2021-48: https://www.bankofcanada.ca/2021/10/staff-working-paper-2021-48/
- *Kurov, Sancetta, Strasser, Halova Wolfe (2019) JFQA - ECB WP 1901: https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1901.en.pdf
- *Baltussen, Da, Lammers, Martens (2021) JFE 142: https://www3.nd.edu/~zda/intramom.pdf
- *Fleming, Liu, Nguyen (2026) NY Fed SR 1188: https://www.newyorkfed.org/research/staff_reports/sr1188
- Geman & Li, J. of Energy Markets: https://www.risk.net/journal-of-energy-markets/5728636/an-analysis-of-intraday-market-response-to-crude-oil-inventory-shocks
- Ye & Karali (2016) Energy Economics 59: https://econpapers.repec.org/RePEc:eee:eneeco:v:59:y:2016:i:c:p:349-364
- Wen, Indriawan, Lien, Xu (2023) Energy Journal 44(5): https://digital.library.adelaide.edu.au/items/13d367dd-06b2-4eca-8d21-4dfeb46c4f55
- Ewald et al. (2025) Quantitative Finance 25(11): https://econpapers.repec.org/RePEc:taf:quantf:v:25:y:2025:i:11:p:1731-1744
- Blose & Gondhalekar (2014) Applied Economics Letters 21(18); CBS thesis: https://research-api.cbs.dk/ws/portalfiles/portal/59803241/651553_Thesis_Contract_13383.pdf ; FOREX.com 2026: https://www.forex.com/en-us/news-and-analysis/gold-outlook-asia-buys-the-dip-us-hammers-the-rip/
- Osler (2003) J. of Finance 58(5); Osler (2005) J. Int. Money and Finance 24(2)
- Li, Sakkas, Urquhart (2022) J. Financial Markets 57; Rosa (2022) J. Futures Markets 42(12)
- Robeco (2025) auction quant chart: https://www.robeco.com/en-int/insights/2025/03/quant-chart-us-treasuries-up-for-auction
- *Third-party AMT test lab (ES 2010-2026, out-of-sample from 2022): https://perfiltrade.com/metodologia/resultados
- Jigsaw (Peter Davies) decks: https://www.jigsawtrading.com/wp-content/uploads/2013/11/ConfirmingLevelsWithOrderFlow.pdf ;
  https://jigsawtrading.com/wp-content/uploads/2014/03/PracticalApplicationOfOrderFlow-Pt1.pdf ; markets blog
  https://www.jigsawtrading.com/blog/choosing-the-right-market-for-you-to-trade
- Valentini models (third-party summaries, C): https://www.tradezella.com/strategies/auction-market-strategy ;
  https://iu.com.au/fabio-valentinos-nasdaq-futures-playbook-two-live-models-for-reading-order-flow-volume-nodes/ ; record
  https://www.futureshive.com/blog/fabio-valentini-worlds-best-scalper-deepcharts (confirm quarters on the organiser's archive)
- ShadowTrader balance / acceptance: https://www.shadowtrader.com/?p=69684 ; gaps: https://www.shadowtrader.com/premarket-perspective-210303_free/
- Dalton open types: https://leveltrading.blogspot.com/2014/03/opening-types-pg267-open-drive-if.html ; thresholds
  https://www.tradingview.com/script/CERMLJMk-Open-Type-with-Measured-Outcomes/ ; Linnsoft ES stats https://linnsoft.com/homework
- Axia: https://axiafutures.com/blog/vwap-trend-trading-strategies/ ; Trader Dale book (FX futures, 30-min volume setups)
- Unger Academy: https://ungeracademy.com/blog/gold-futures-trading-strategies-supertrend-and-high-low-breakout-techniques-usd80-000-gained-in-2023-and-2024 ;
  World Cup standings: https://completetradersedge.com/world-cup-trading-championships/
- Microstructure: Frey & Sandas (2017) QJF https://ideas.repec.org/a/wsi/qjfxxx/v07y2017i03ns2010139217500070.html ;
  Zotikov & Antonov (2021) QF https://ar5iv.labs.arxiv.org/html/1909.09495 ; Osler NY Fed SR 150
  https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf ; Kavajecz & Odders-White (2004) RFS
- Crude momentum: Wen, Gong, Ma, Xu (2021) https://econpapers.repec.org/RePEc:eee:ecmode:v:95:y:2021:i:c:p:374-384 ;
  Wen et al. (2023) https://ideas.repec.org/a/aen/journl/ej44-5-xu.html ; Jin et al. (2020) https://ideas.repec.org/a/wly/jfutmk/v40y2020i4p632-650
- London breakout EUR/USD (negative): https://backtrex.com/en/backtests/london-breakout-eur-usd
- Full helper reports (cloud scratchpad, not in the repo): order-flow / AMT 23 setups, academic 17 effects, markets + data.
