# Other markets for the MFFU bots: what prop traders trade, MFFU's rules for them, and free legit data

Research night 2026-12-16/17 (research only; nothing live changes). Facts below were checked on the official pages on
2026-12-17 (dates per source in the list at the end). Prop rules change often: re-check before a buy.

## TL;DR
1. **Test crude (MCL) and gold (MGC) first.** They are the two markets prop traders actually add after NQ/ES, both are
   cheap micros at MFFU ($1.16 / $2.20 round trip), and both are real diversifiers in 2026 (WTI daily corr with NDX
   **-0.28**; gold ~0 to +0.2). Dow / Russell micros port the bot unchanged but are **+0.66 / ~+0.75 correlated with NQ**
   and cost ~5% of a typical stop: low value. Euro FX only as the **6E mini** (the M6E micro costs ~19% of a typical stop).
2. **MFFU has no Treasury futures** (no ZN/ZB/ZF/ZT/UB). **SI, HG, PL, NG, QG are restricted since 7 Feb 2026.** Micro
   metals are capped at **3 / 5 micros on a 25K / 50K** (since 17 Apr 2026). All bots together must stay under ONE plan
   cap across instruments (10 micros = 1 mini); going over by combining products is a breach.
3. **EIA (Wed 10:30 ET) is a Tier-1 event for energy traders at MFFU:** flat, no orders, 10:28-10:32 on Rapid / Pro
   sim-funded; allowed on every eval and on Builder (eval and funded). News-burst straddles are banned everywhere.
4. **Free data that is legit CME data: NinjaTrader 8's own historical servers** (through the MFFU connection):
   1-minute bars back to ~2006 (2021-2026 is easy), ticks for the last ~12 months **stamped with bid/ask** (aggressor can be
   inferred), Market Replay (L1 + L2) for the last ~90 days. TradingView is not a route (export is paid-only and capped at
   10-40K bars = days to weeks of 1-minute data). Databento ($125 free credit, card required) is a paid service: owner's call.
5. **Owner's hands-only steps that unlock almost every candidate in CANDIDATES.md:** the NinjaTrader 1-minute exports
   (steps below, ~10 min a market) and the one-time GitHub sign-in on the PC that uploads the order-flow tick store.

## 1. MFFU: products, costs, caps (relevant rows)
Source: MFFU Futures Instrument List (updated 2026-08-24) + plan pages. "RT" = MFFU's total round-trip cost.

| Market | Micro (tick $, RT) | Mini (tick $, RT) | Status at MFFU |
|---|---|---|---|
| Nasdaq | MNQ $0.50, $1.90 | NQ $5, $4.68 | OK (today's market) |
| S&P | MES $1.25, $1.90 | ES $12.50, $4.68 | OK |
| Russell | M2K $0.50, $1.90 | RTY $5, $4.68 | OK |
| Dow | MYM $0.50, $1.90 | YM $5, $5.76 | OK |
| Crude | MCL $1 per 0.01, **$1.16** (may rise: CME raised MCL fees 1 Oct 2026) | CL $10, $4.92; QM $12.50, $4.32 | OK; EIA = Tier-1 for energy |
| Gold | MGC $1 per 0.10, $2.20 | GC $10, $5.12 | OK; **micro-metals cap 3 / 5 / 10 / 15** (25K/50K/100K/150K) |
| Silver | SIL $5 per 0.005, $2.84 | SI $25, $5.12 | SIL OK under the cap; **SI restricted** |
| Euro FX | M6E $1.25 per 0.0001, $1.44 | 6E $6.25 per 0.00005, $5.12 | OK |
| Other FX | M6A $1.44 | 6A, 6B, 6C, 6J, 6N, 6S ~$5.12 | OK (no M6B / M6J micros) |
| Nat gas, copper, platinum | - | NG, QG, HG, PL | **restricted since 7 Feb 2026** |
| Treasuries | - | ZN, ZB, ZF, ZT, UB | **not offered** |

Rules that matter for a multi-market bot (all plans unless noted):
- **Hours:** opens 18:00 ET, everything auto-closed **16:10 ET**; positions may run through the overnight session but never
  across 16:10 or a weekend. On holiday half-days there is no auto-liquidation: the bot must flatten itself.
- **Caps:** one cap per plan counted across ALL instruments (Builder 50K 4 minis / 40 micros; Rapid EOD 50K 3/30; Rapid
  50K bought from 8 Dec 2026: 4/40); micro metals capped on top; **2% price-limit rule** (no trading within 2% of the CME limit
  on sim-funded / live).
- **News:** Tier-1 = FOMC + minutes, Employment Report, CPI, **EIA for energy traders**, ag reports for ag traders; window
  -2 / +2 min, no positions and no working orders; prohibited on Rapid / Rapid EOD / Pro sim-funded; allowed on evals,
  Builder, Signature, Studio. **Non-Tier-1 releases (e.g. 10:00 ISM):** the policy page contradicts itself ("2 min around any
  data release" vs "may trade through other releases if it is your normal strategy") -> ask support in writing before a funded
  bot holds through a 10:00 release (matters for C08).
- **Consistency:** Builder eval none / Builder funded best day <= 50% of the payout cycle; Rapid EOD eval 30%.
- **Drawdown:** Builder and Rapid EOD = EOD trailing with open losses counted; **Rapid funded = intraday trailing** (a spike
  that runs into profit and reverses ratchets the floor up: bad for volatile CL / gold scalps on that plan).
- **Bots:** allowed with your own settings; banned: HFT, stacking limits at one price, "tight brackets exploiting no slippage",
  stale-fill exploits. **Hedging:** banned on the same underlying (NQ vs MNQ); different assets (CL long + NQ short) allowed,
  but don't run correlated pairs (ES vs NQ) as a deliberate offset. Copy trading across own accounts allowed.

Other firms (for reference, same sources): Topstep offers Treasuries and more FX micros but new accounts are TopstepX-only
(NT8 cannot connect; API $29/month); Tradeify forbids using the same bot at another firm; Apex bans bots on funded accounts;
Lucid allows bots. MFFU remains the best fit for an NT8 bot fleet and has the cheapest MCL.

## 2. What prop / funded traders trade besides NQ/ES, and why
**Honest evidence level:** no prop firm publishes payouts or pass rates by product; "most funded traders trade X" lines are
affiliate marketing. The best hard proxy is CME's micro-contract volume (micros are mostly retail / prop):
- Nov 2026: Micro E-mini Nasdaq ADV record 4.0M; **micro metals = 49% of all metals volume**; Micro WTI 155k (+206% y/y).
- Mar 2026: **records for Micro Gold (714k ADV) and Micro WTI (655k ADV)**; Micro Silver +720%.
- 2025: record Micro Gold ADV 325k.
Practitioners (order-flow educators, from the research helper): Jigsaw trades ES and CL ("give second chances"), notes NQ is
"frenetic / thin"; Axia's examples are Bund, ES, Eurostoxx, gold; Trader Dale trades FX futures (6E first); Fabio Valentini
(Robbins Cup podiums 2023-25) trades NQ; Andrea Unger runs simple breakout systems on 30-40 futures (GC, 6E, NQ, ags).

Top 5 after NQ/ES, with the reason traders give:
1. **Crude (MCL -> CL/QM):** big, liquid, trending intraday; clean clock (NYMEX 09:00 open, EIA Wed 10:30, 14:30 settle);
   negative 2026 correlation with NQ. Risk: 2026 geopolitics (WTI ~$60 -> $114 in H1, ~$78 now).
2. **Gold (MGC -> GC):** cleanest trends, London + NY sessions, different drivers from NQ. Risk: 2026 median range ~$97/day
   (2.9%) = **~$970 per MGC per day**, about half a 50K's $2,000 floor; firms cap it.
3. **Dow / Russell (MYM, M2K):** same clock and news as NQ, the bot ports unchanged; but highly correlated with NQ.
4. **Euro FX (6E):** calm, mean-reverting, London-centred, uncorrelated (+0.09 1y); only the mini makes cost sense.
5. **Silver (SIL), Treasuries (ZN), nat gas:** experienced-only; SIL's 5.5%/day range is bigger than the whole floor; ZN not
   at MFFU; NG restricted.

## 3. Market profiles (Dec 2026 regime, order of magnitude)
| Market | Typical day now | Best hours ET | Scheduled events | Corr. NQ 2026 | RT as % of a stop (stop = 10% of day range) |
|---|---|---|---|---|---|
| MCL | $3.5-5 = **$350-500 per MCL** | 09:00-11:30, 14:00-14:30, 03:00 | EIA Wed 10:30; API Tue 16:30 (in the halt); OPEC+; settle 14:28-14:30 | **-0.28** | 2.9% |
| MGC | ~$97 = **~$970 per MGC** | 03:00-05:30, 08:20-11:30, 13:30 | LBMA gold auctions 05:30 / 10:00 ET; 08:30 data; FOMC; settle 13:29-13:30 | ~0 to +0.2 | 2.3% |
| 6E | 0.0062 = **~$775 per 6E** (~$78 per M6E) | 03:00-11:30 | ECB 08:15 + 08:45; 08:30 data; London 4pm fix 11:00 ET; settle 14:00 CT | +0.09 (1y) | 6.6% (6E), **18.6% (M6E)** |
| MYM | ~1.8% = $350-440 per MYM | 09:30-11:30, 15:00-16:00 | same as NQ | +0.66 | 5.4% |
| M2K | ~2.7% = $300-370 per M2K | 09:30-11:30, 15:00-16:00 | same as NQ; rates-sensitive | ~+0.75 | 5.4% |
| MNQ (ref.) | ~$1,240 per MNQ | - | - | 1 | 1.5% |
Ranges: 1.6 x daily close-to-close sigma x price from FRED (equities, WTI, EURUSD) or the median high-low (metals,
MetalCharts) over the last 6-12 weeks; they move a lot, re-measure from the exported bars.

**What this means for the candidates:** MCL and MGC are the only additions that are both cheap and diversifying; the eval
floor fits MCL easily ($30-60 stops) and MGC only with tight structural stops (LIT's 1-tick-beyond-the-sweep stop) and at
most 3 / 5 micros. 6E needs the 50K (mini). MYM / M2K are an easy port but mostly add NQ risk.

## 4. Free legitimate futures data: routes and exact steps
### Route A (best): NinjaTrader 8 historical servers, 1-minute bars 2021-2026
The MFFU connection inside NT8 is served by NinjaTrader's own historical servers (NT help "Data by Provider": historical
tick / minute / daily = yes, Tick Replay = yes, bid/ask-stamped ticks = yes). Minute history goes back to ~2006 and does not
roll off (NT staff, forum). The repo already has the full owner procedure and the importer for MGC / MCL / M2K:
`docs/OTHER_MARKETS.md` (continuous `##-##` instrument, merge policy "Merge back adjusted", 1-minute, 2021-01-01 -> today,
Tools > Historical Data > Export, then `python -X utf8 tools/other_markets.py <SYM>`). **Add to that list, in this order:**
`MCL ##-##`, `MGC ##-##` (the two that matter), then `6E ##-##`, `MYM ##-##`, `M2K ##-##`. Run the proof with MFFU's real
costs: `tools/other_markets.py MCL --comm 1.16` / `MGC --comm 2.20` (the tool's default $2.40 was an estimate). **History
note:** Micro WTI (MCL) only started trading in July 2021 and its early months were thin, so its 2021-25 span starts
mid-2021; CL / GC mini bars carry the same prices with deeper volume and longer history (NT minute data back to ~2006) -
a second export of `CL ##-##` / `GC ##-##` lets the tests use mini bars for signals and micro specs for sizing / costs
(needs a small mapping in the importer: lead / tests helper). Export format is
`yyyyMMdd HHmmss;open;high;low;close;volume`, UTC, end-of-bar stamps (the importer already handles it). Keep the raw files.

### Route B: tick data with bid/ask for real order flow (last ~12 months), free
- Already automated for **NQ / ES / MNQ / MES** by `ninjatrader/LE_TickRec.cs` (365-day backfill, BackfillRoots; ES ticks are
  probably already on the PC: check `python -m engine.tickrec status`). The PC's store (~313 NQ days) reaches the cloud after
  the owner's one-time `python -X utf8 -m engine.ofgitpush --signin` (already on his list).
- **To add crude / gold order flow (lead code change, no owner clicks):** extend `BackfillRoots` with MCL/CL and MGC/GC and
  give them their own front-month rules (CL rolls monthly, GC on its active months), then the same nightly backfill runs.
- By hand (owner, any market): Tools > Historical Data > Download, Interval = Tick, Data type = Last, the last 365 days, one
  front contract at a time, **evenings / weekends** (NT may limit tick requests during RTH); then Export (Tick, Last) ->
  `yyyyMMdd HHmmss fffffff;last;bid;ask;volume` in UTC. Aggressor = last >= ask: buy, last <= bid: sell, else tick rule.
  `python -m engine.tickrec import` already reads this format for NQ (`TICKS_HOWTO.md`). Verify bid/ask fill-in on a one-day
  test export first.

### Route C: Level I + Level II (depth) replay
NT8 "Get Market Replay data" (Tools > Historical Data): the last ~90 days, one day at a time, common instruments only, stored
in `Documents\NinjaTrader 8\db\replay` (binary; replay it through the Playback connection with an `OnMarketDepth` logger to get
CSV). Going forward, tick "Enable market recording for playback" with a Market Analyzer + Level II window open on the markets
you want: NT records everything while connected (the repo's `LE_DepthRec.cs` is the NQ version of this).

### Route D: second free source for aggressor-tagged ticks
Quantower Free (1 connection; MFFU connects Quantower via dxFeed): History Exporter + Historical Time & Sales with an
aggressor flag, CSV export. History depth on dxFeed is undocumented: test it. Useful as a cross-check of NT's bid/ask stamps.

### Free extras that work from the cloud today (checked 2026-12-17)
- **Cboe volatility indices, daily, 2009 -> today:** crude-oil vol `OVX` and gold vol `GVZ`:
  `https://cdn.cboe.com/api/global/us_indices/daily_prices/OVX_History.csv` and `.../GVZ_History.csv` (same source family as
  the repo's VIX / VIX3M files). Use them for the volatility-state gates (C02, C15) without waiting for the price export.
- **EIA:** free NYMEX crude settlements (daily only) and the weekly report schedule (holiday shifts) at eia.gov.
- From this container cmegroup.com and stooq.com refuse automated reads (tests helper, 2026-12-17): no intraday futures source
  is reachable from the cloud; the NinjaTrader export is the route.

### Not routes (and why)
| Source | Why not |
|---|---|
| TradingView | export only on paid plans and only what is loaded: 10-40K bars = ~1-6 weeks of 1-minute futures |
| CME DataMine | paid (free only for universities); cmegroup.com delayed pages are daily data and need a login from 12 Dec 2026 |
| Kaggle / "free" CME dumps | provenance and redistribution rights doubtful: avoid |
| FirstRate / Kibot / Portara | free samples only (days), paid history |
| Sierra Chart, Bookmap | paid |
| Yahoo, Dukascopy, Oanda, any CFD feed | not futures data (owner rule) |

### Paid option, owner's yes only: Databento
$125 free credit for new accounts (card required at signup; credits expire after 6 months). CME dataset `GLBX.MDP3` from June
2010, schemas OHLCV-1m and TBBO / trades **with the aggressor side**. Rough size (estimate): 1-minute bars for 4-6 symbols
2010/2021-2026 ~0.7-1.2 GB (~$1 at the published floor price); one year of TBBO for 6 front months ~5-25 GB (likely inside the
credit, not guaranteed). Ask the portal's free cost query (`metadata.get_cost`) before any download; internal use only.
This is the only route to **multi-year** tick order flow (NT keeps 1 year).

## 5. The owner's steps (hands-only, in priority order)
1. NinjaTrader exports, 1-minute, 2021-01-01 -> today: **MCL**, **MGC** (then 6E, MYM, M2K) - `docs/OTHER_MARKETS.md`
   steps 1-4, ~10 min each; then one line per market on the PC: `python -X utf8 tools/other_markets.py MCL`.
2. The one-time GitHub sign-in on the PC so the order-flow tick store (NQ year + ES) reaches the cloud:
   `python -X utf8 -m engine.ofgitpush --signin`.
3. (Optional, his call) Databento free credit, only if multi-year tick order flow is wanted.

**Do the exports soon and keep the raw files:** data-licensing terms are tightening (trade press on CME's 1 Dec 2026 market-data
licence update for non-professional non-display / algorithmic use; Sierra Chart support says its data may not be used outside
Sierra Chart). Not verified tonight (cmegroup.com blocks automated reads): if in doubt, ask MFFU / NinjaTrader support in
writing that exporting your own historical bars for personal research is fine. Exported exchange data is for personal use;
in this public repo prefer derived summaries (as the order-flow store already does) over raw vendor tick dumps.

## Sources (dates = last update shown on the page)
- MFFU: [Instrument list](https://help.myfundedfutures.com/en/articles/9735811-futures-instrument-list) 2026-08-24;
  [Permitted times](https://help.myfundedfutures.com/en/articles/9558251-permitted-times-to-trade) 2026-08-24;
  [News policy](https://help.myfundedfutures.com/en/articles/8230009-news-trading-policy) 2026-08-31;
  [Consistency](https://help.myfundedfutures.com/en/articles/11994562-consistency-rule-at-my-fundedfutures) 2026-09-25;
  [EOD drawdown](https://help.myfundedfutures.com/en/articles/8348565-end-of-day-eod-drawdown-explained) 2026-08-24;
  [Cross-instrument](https://help.myfundedfutures.com/en/articles/10244682-cross-instrument-policy) 2026-12-02;
  [Fair play](https://help.myfundedfutures.com/en/articles/8444599-fair-play-and-prohibited-trading-practices) 2026-10-30;
  [Hedging](https://help.myfundedfutures.com/en/articles/12011241-hedging-what-you-should-know) 2025-11-10;
  [Rapid 50K](https://help.myfundedfutures.com/en/articles/13134709-rapid-plan-50k-a-comprehensive-look) 2026-12-08;
  [Rapid EOD 50K](https://help.myfundedfutures.com/en/articles/16158363-rapid-eod-50k-a-comprehensive-look) 2026-08-24;
  [Builder 50K](https://help.myfundedfutures.com/en/articles/14290805-builder-plan-50k-a-comprehensive-guide) 2026-10-21;
  [2% price limit](https://help.myfundedfutures.com/en/articles/9698984-2-price-limit-rule);
  [NinjaTrader login](https://help.myfundedfutures.com/en/articles/10082979-ninjatrader-login-instructions) 2026-08-24.
- Other firms: [Topstep products](https://help.topstep.com/en/articles/8284206-when-and-what-products-can-i-trade) 2026-10-28,
  [Topstep fees](https://help.topstep.com/en/articles/8284213-topstepx-commissions-and-fees) 2026-09-30,
  [TopstepX API](https://help.topstep.com/en/articles/11187768-topstepx-api-access) 2026-12-07;
  [Tradeify guidelines](https://help.tradeify.co/en/articles/10468318-guidelines-for-traders) 2026-10-17;
  [Lucid products](https://support.lucidtrading.com/en/articles/11508978-approved-products-and-commissions) 2026-08-26;
  Apex [prohibited activities](https://apextraderfunding.com/help-center/getting-started/prohibited-activities/) (read via search snippets; verify).
- CME volume: [Nov 2026 ADV release](https://www.cmegroup.com/media-room/press-releases/2026/12/02/cme-group-hits-recordnovemberadvof395millioncontractsup19yearove)
  (2026-12-02); [2025 annual ADV](https://www.cmegroup.com/media-room/press-releases/2026/1/05/cme_group_reportsrecordannualadvof281millioncontractsin2025up6ye.html) (2026-01-05).
- NinjaTrader help: [Data by provider](https://ninjatrader.com/support/helpGuides/nt8/data_by_provider.htm),
  [Download](https://ninjatrader.com/support/helpGuides/nt8/download.htm), [Export](https://ninjatrader.com/support/helpGuides/nt8/exporting.htm),
  [Import formats](https://ninjatrader.com/support/helpGuides/nt8/importing.htm), [Tick Replay](https://ninjatrader.com/support/helpGuides/nt8/tick_replay.htm),
  [Market Replay setup](https://ninjatrader.com/support/helpGuides/nt8/set_up12.htm); replay-depth thread
  [discourse](https://discourse.ninjatrader.com/t/downloading-old-market-replay-data/7388) (2026).
- TradingView: [pricing](https://www.tradingview.com/pricing/), [intraday bar limits](https://www.tradingview.com/support/solutions/43000480679-historical-intraday-data-bars-and-limits-explained/).
- CME DataMine: [FAQ](https://cmegroup.com/market-data/datamine-faq.html); access-policy [notice](https://www.cmegroup.com/articles/2026/update-to-our-market-data-online-access-policy.html).
- Databento: [credits FAQ](https://databento.com/docs/faqs/usage-pricing-and-data-credits), [GLBX.MDP3](https://databento.com/docs/venues-and-datasets/glbx-mdp3).
- Quantower: [license comparison](https://help.quantower.com/quantower/getting-started/account-and-licensing/license-comparison),
  [History Exporter](https://help.quantower.com/quantower/miscellaneous-panels/history-exporter).
