# How professional index-futures traders read order flow, and what has published evidence (night-1223-d-flow)

Research only. Trading is OFF. Written from named public sources; numbers quoted from papers are order-of-magnitude as best
recalled from the published versions: check the paper before quoting one. **[Q]** = the source says it, **[R]** = our reading.
Earlier, longer notes in this repo (read first, not repeated here): `research/orderflow/LITERATURE.md` (academic table),
`research/day-1215-flow/PLAYBOOK.md` (23 taught setups, links), `research/foundry/orderflow/PREREG.md` (S01-S11).

## 1. What the pros actually do (practitioner sources)

| school | who | how they read flow | what they say matters most |
|---|---|---|---|
| Auction market theory | J. Dalton (*Mind Over Markets*, *Markets in Profile*), P. Steidlmayer | Price advertises, time regulates, volume measures acceptance. **Initiative** activity (buying above value / selling below) vs **responsive** (fading back to value). **Value migration**: is the developing POC / value area moving? Profile shapes: **P** = short covering, **b** = long liquidation (old business leaving, weak new conviction) [Q]. | Context first: where is value, did the open accept or reject yesterday's value, is the auction one-time-framing. |
| Axia Futures | prop desk + education (London) | Footprint + DOM at a **pre-marked level**: absorption (heavy aggression, no progress), initiative bars, "line in the sand", one-time-framing pullbacks with shrinking volume, breakout into large resting size that fails twice [Q]. | Levels and narrative first; flow is the trigger and the risk manager, not the reason. |
| Jigsaw Trading | Peter Davies (co-founder, educator); hosts FuturesTrader71 | DOM / tape: **pulling and stacking**, large trades, "confirming levels with order flow" (≈3x normal volume at a level, delta keeps pressing, price doesn't move [Q]), the "second chance" retest, scaling out. | Flow only means something AT a level decided beforehand; no level, no trade [Q]. |
| FuturesTrader71 (FT71) | Market Profile + order-flow educator (Jigsaw webinars) | Overnight inventory, value-area relationships, IB, strong vs weak highs/lows, then order flow at those references to judge **who is in control** and whether a move is initiative or short-covering [Q]. | "Trade location": the same flow means opposite things at different places in the profile [Q]. |
| Orderflows | Michael Valtos | Footprint imbalances (ask ≥ 3x bid one tick lower), stacked imbalances as zones, **exhaustion print** (≤ 9 lots at the extreme), delta divergence [Q]. | Thresholds are industry defaults, not researched values [R]. |
| Bookmap / footprint vendors | Bookmap, ATAS, NinjaTrader Volumetric | Heatmap of resting liquidity, icebergs (refills), spoofing (walls pulled before price arrives), footprint patterns (P/b bars, unfinished auctions) [Q]. | Visual tools; no published statistics. |

**What every practitioner school agrees on** [Q unless marked]: (1) a level chosen before the signal; (2) flow is read
*relative* to normal for that time of day; (3) entries wait for confirmation / a retest; (4) stop just beyond the
absorption / extreme; (5) none of them publishes audited out-of-sample results [R: we looked, 12-15 and again tonight].

## 2. What has published, peer-reviewed evidence (the part that can be trusted)

| finding | paper | horizon | what it says | usable at a 1-minute clock, 1 micro? [R] |
|---|---|---|---|---|
| Order imbalance moves the market the same day | Chordia, Roll & Subrahmanyam (2002) JFE 65 "Order imbalance, liquidity, and market returns" | daily | Market-wide imbalance is strongly positively related to same-day returns; imbalances are persistent (autocorrelated); lagged imbalance predicts a little continuation then reversal | same-day yes, forward weak → **D01** tests the intraday version |
| Lagged imbalance predicts returns | Chordia & Subrahmanyam (2004) JFE 72 | daily, stocks | Imbalance autocorrelation → positive relation between lagged imbalance and returns (market makers spread order splitting over time) | → **D01** |
| Predictability dies within minutes-hours | Chordia, Roll & Subrahmanyam (2005) JFE "Evidence on the speed of convergence to market efficiency" | 5-60 min | On NYSE, order-flow predictability of returns exists at very short horizons and is mostly gone within the hour | sets the expectation: short holds (≤ 30 min) or nothing |
| Order-flow imbalance (book) explains price changes | Cont, Kukanov & Stoikov (2014) JFE-Econometrics | 10 s, contemporaneous | dP ≈ β·OFI with β ~ 1/depth; R² ~ 65% contemporaneous | the residual idea: price moving LESS than flow implies = hidden liquidity → **D02** |
| Multi-level / cross-asset OFI | Cont, Cucuringu & Zhang (2023) Quant. Finance "Cross-impact of order flow imbalance in equity markets"; Kolm, Turiel & Westray (2023) Math. Finance | seconds-minutes | Forward (lagged) predictive power small and short-lived; cross-impact mostly explained by own OFI | → **D12** (ES flow leading NQ) is the cross-asset test |
| Index futures lead price discovery | Hasbrouck (2003) JF "Intraday price formation in U.S. equity index markets" | intraday | E-mini futures dominate price discovery over cash/ETF | → **D12** |
| Flow toxicity (VPIN) | Easley, López de Prado & O'Hara (2012) RFS; critique Andersen & Bondarenko (2014) JFM | volume buckets | High VPIN precedes volatility (claimed); A&B: mostly mechanical, no incremental forecast | direction is our [R] → **D03** (informed flow continues) |
| Informed vs hedging volume | Llorente, Michaely, Saar & Wang (2002) RFS "Dynamic volume-return relation"; Campbell, Grossman & Wang (1993) QJE | daily | Hedging/liquidity-driven volume → returns reverse; informed volume → returns continue | → **D07** (balanced flow shock fades) and **D08** (one-sided shock continues) |
| Liquidity provision earns reversals | Grossman & Miller (1988) JF; Nagel (2012) RFS "Evaporating liquidity" | days → minutes [R] | Reversal returns are the price of immediacy and rise in stress | → **D07** |
| Market intraday momentum | Gao, Han, Li & Zhou (2018) JFE; Baltussen, Da, Lammers & Martens (2021) JFE (hedging demand, 60+ futures) | first 30 min → last 30 min | First half-hour return predicts the last half-hour return; stronger on volatile days | price version tested in foundry s-momentum; flow-confirmed version → **D05** |
| Order splitting / long memory of signs | Lillo & Farmer (2004); Tóth et al. (2015) JEDC; Bouchaud et al. (2004) QF | trades | Trade signs are predictable (power-law memory) but returns are not: liquidity adapts | expected to fail; the clean test → **D06** |
| Trades, not volume, drive volatility | Jones, Kaul & Lipson (1994) RFS | daily | Number of transactions carries the volume-volatility relation | → **D10** (trade-count burst) |
| Retail / small trades are contrarian | Kaniel, Saar & Titman (2008) JF; Barber, Odean & Zhu (2009) RFS | days-weeks | Small-trade imbalance is contrarian; large-trade side tends to be informed (Lee & Radhakrishna 2000 on size as an identifier) | futures small lots ≠ retail (algos slice) [R] → **D04** |
| Stops cascade, take-profits reverse | Osler (2003) JF, (2005) JIMF | intraday FX | Orders cluster at round numbers / just beyond; crossing → cascades | already the LIT thesis; tested as filters, not repeated |
| Hidden liquidity on GLOBEX | Christensen & Woodmansey (2013) J. Trading | intraday | E-mini icebergs partly predictable | needs the book (S09 waits for it) |

## 3. The honest bottom line
- Peer-reviewed order-flow predictability is **real but short** (seconds to tens of minutes) and mostly **contemporaneous**.
  This repo measured the same on NQ: corr(delta/volume, same 5m bar) +0.47, next bar −0.02 (`research/day-1215-flow/DATA.md`).
- The practitioner reads (absorption, exhaustion, stacked imbalances, divergence) have **no published effect sizes**; 15+ of
  them already failed here on bars or the 5m smoke (`docs/TESTED_AND_REJECTED.md`), and S01-S11 wait for the PC's 1-minute year.
- So the new list below leans on the **academic** mechanisms (impact residual, informed vs liquidity volume, toxicity, intraday
  momentum, cross-market lead, trade intensity) plus the two auction-theory reads that were never tested (value migration,
  P/b profile). 12 rules, all different from S01-S11 and from everything already rejected. Expectation, written now: most fail.
