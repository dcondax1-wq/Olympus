# PREREG: new markets (lane day-1220-quant-markets, 2026-12-20). Written and committed BEFORE any run.

Paper research only. Nothing here touches engine/, server.py, live_model*.json or the live bots. Goal: find a second leg that
is NOT NQ (the 12-17 night: NQ + ES daily P&L correlation 0.73 = one bet, docs/TESTED_AND_REJECTED.md line C06).

## Checked first (MNEMOSYNE + docs/TESTED_AND_REJECTED.md + LEDGER + quant handoff)
| Idea | Found | Consequence |
|---|---|---|
| LIT on ES | REJECTED twice: "E3 same edge, more markets" (costs 7-13% of R) and 2026-11-27 lit-mes V3 (LIT detection on ES bars, 8 ES trades in 20 months) | the ES run below is a PIPELINE DRY RUN only, never a candidate |
| ATLAS on ES | REJECTED 2026-11-30 (research/multimarket-2026-11-30: 9 member x k variants, all fail Jan-Jun) | not re-run on ES |
| gold / crude / bonds / euro / Russell / Dow | `mnemosyne search`: nothing rejected (gold hits are Kalshi bets only); crude/gold rules pre-registered but never run (no data) in research/edge_1217/CANDIDATES.md (C02, C03, C14, C25) and docs/OTHER_MARKETS.md (LIT proof) | new ground; we REUSE those pre-registrations instead of inventing new parameters |
| Treasuries | MFFU does not offer ZN/ZB/ZF/ZT/UB (research/edge_1217/MARKETS.md) | ZN is research-only: a pass could not be traded on the owner's accounts |

## Data (futures only)
TradingView continuous exports GC1!, CL1!, ZN1!, 6E1!, RTY1!, YM1! (1m / 5m / 1h) via `tools/quant/import_markets.py`, or the
NinjaTrader 1-minute exports of docs/OTHER_MARKETS.md via `tools/nt_import.py`. Same files either way: data/<MGC|MCL|ZN|6E|M2K|MYM>_*.csv.
A period the export does not reach is reported as "not in the data" and the variant CANNOT be a survivor (every period is needed).

## Periods, costs, bar (same for every variant)
Periods: 2021-10..2025-12 | 2026 Jan-Jun (PICK) | 2026 Jul 1-Oct 16 (check) | FRESH 2026 Oct 17-Dec 17 (never fitted).
Costs: the MFFU round trip of tools/quant/instruments.json (MNQ/MES/M2K/MYM $1.90, MGC $2.20, MCL $1.16, M6E $1.44) + 1 tick of
slippage on every market / stop fill. Report per variant: trades/week, win %, PF, net $, $/month, max DD $ (per 1 micro and at the
LIT rule size for the LIT port), eval pass odds / median days at the owner's prices (Builder 50K $91.80, 25K $63 / $43), placebo p
(random direction, random day same time; 200 draws each, on the harness re-simulation of the same entries/stops/targets), deflated
Sharpe with n = 43 (every variant in this file), daily-$ correlation with the bots (LIT + ATLAS ledgers, research/handoff/2026-10-25).
SURVIVOR = net > 0 and PF >= 1.15 in EVERY period, both placebo p < 0.05, DSR >= 0.95, 2-4 trades/week. Anything else = REJECTED.
A survivor is a yes/no card for the owner; nothing is switched on.

## Variants (43 in total; nothing tuned on results)
### 0. ES dry run (1): the pipeline check, not a candidate
- ES-LIT-main: engine/lit.py exactly as live (live_model.json "lit") on ES 5m (no ES 1m file), through `engine/lit_markets.use`
  with the MES spec from tools/quant/instruments.json (tick 0.25, $5/pt, $1.90), point settings x k (k = ES / NQ median 5m ATR on
  common 2026 Jan-Jun days, tools/other_markets.k_ratio), VIX target band (as NQ). Report the same table + the correlation of its
  daily $ with LIT's and ATLAS's daily $ (the honest caveat: ES is NQ's twin).

### (i) LIT ported (21): does the proven sweep-reversal edge exist outside equity indices?
`tools/other_markets.run_market` (engine/lit.py via engine/lit_markets.use; read-only use of engine/), the neighbours already
pre-registered in docs/OTHER_MARKETS.md, picked on 2026 Jan-Jun ONLY (2-4 trades/week first):
- MGC: main, stop08, stop125, pit (entries end 13:00, flat 13:25), vix (VIX band instead of own 20-day vol) = 5
- MCL: main, stop08, stop125, pit (entries end 14:00, flat 14:25), vix = 5
- 6E (priced as M6E micros, $1.44): main, stop08, stop125, pit (08:20-15:00 session), vix = 5
- M2K: main, stop08, stop125 = 3;  MYM: main, stop08, stop125 = 3

### (ii) ATLAS ported (15)
ATLAS's 3 members (EMA ema_lon_vix, MD macd_sweep, SR sr_nyreclaim, exactly as second_model.json) via `tools/atlas_es.members`
(the 2026-11-20 port, read-only use) on MGC, MCL, 6E, M2K, MYM: ONE k each = the market's median 5m ATR / NQ's (no k grid; the
ES study's grid of 3 is not repeated), breakeven = 1 tick + the commission in whole ticks. 3 members x 5 markets = 15.
Known gap to fix before the run: atlas_es assumes a 0.25 tick (NQ = ES); for the other ticks the slippage and stop buffer must be
re-costed with the market's tick (do it, then run; if it cannot be done cleanly, report "not run").

### (iii) Market-native classics (7), each with a structural reason
- Crude, EIA Wednesday 10:30 ET (Geman & Li; Wen et al. 2023), research/edge_1217/xmarket.py C03 exactly as pre-registered there:
  R1_front (10:20->10:25 sign, 10:25->10:45; holds through the release = evals / Builder only), R2_fade, R3_break, R4_wen = 4.
- Gold, COMEX open after the London session (08:20 ET): xmarket C02 "orb25_hv" gold twin (open +- 0.25 x ATR14, first cross
  08:20-12:00, stop = the other threshold, exit 13:25, only when 20-day realized vol is in the top 30% of its trailing year) = 1.
- Bonds, 08:30 ET data releases (ZN, RESEARCH ONLY: MFFU does not offer it): on days with an 08:30 Tier-1 release in
  data/news/events.csv (CPI, Employment Report), the 08:30-08:35 bar's direction; enter 08:35 that way, stop 1 tick beyond the
  bar's other extreme, no target, out 10:00 (release momentum; Andersen-Bollerslev style announcement drift) = 1; variant B:
  the fade of the same bar (enter against it, stop 1 tick beyond its extreme, out 10:00) = 1.

## What would change the plan
Nothing found here changes a live bot. If the exports only reach back a few weeks (TradingView limits), every variant is
"incomplete" and the deep test waits for the NinjaTrader 1-minute exports (docs/OTHER_MARKETS.md, ~10 min a market).
