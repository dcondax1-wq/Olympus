# What Olympus already tested (inventory, 2026-12-16 night)

Built from `docs/TESTED_AND_REJECTED.md` (191 entries), `research/brain-orderflow-2026-12-02/RESULT.md`,
`research/findings/STRATEGY_HUNT_2026-12-04.md`, `docs/OTHER_MARKETS.md`, `docs/OF_LANE.md`, `STRATEGY.md`, `research/ICT_REPORT.md`.
Purpose: so the edge_1217 candidates are NEW (a different market, a different mechanism, or data we never had), not re-runs.

**The bar every idea faced:** pre-registered, pick on 2026 Jan-Jun, check 2026 Jul-Nov AND 2021-25, costs in (MNQ $1.90 RT + 1 tick,
ATLAS measured +4.9 ticks entry), Holm/BH over the batch, placebo / shuffled-side controls, DSR; 2-4 trades/week; eval pass speed.

## Live / shadow today (for reference)
| Bot | What | Status |
|---|---|---|
| LIT ("Zlarior") | session/PDH/PDL liquidity sweep + inducement + 5m CISD + 1m entry, stop 1 tick beyond sweep, VIX-band target (8R bank) | live; 2026 PF ~3.4, **2021-25 ~break-even** (PF 0.98 with real costs) |
| ATLAS | EMA pullback, MACD sweep-divergence, S/R / NY reclaim members | live; 2026 positive, **2021-25 negative** at measured costs |
| BLITZ | noise-area / ORB style scalp | paper only (fails 2021-25) |
| OF lane A / POSEIDON | absorbed-level fade on NQ ticks (51 days: +0.49R taken vs -0.31R skipped, halves differ) | Sim only, forward test |
| Drive-T | 09:30-10:00 NY drive continuation | paper shadow (real but thin, PF ~1.2-1.5) |

## Family -> verdict
| # | Family | What was tried (short) | Verdict |
|---|---|---|---|
| 1 | Liquidity sweep + reversal (LIT) | thousands of variants: levels, inducement, displacement, CISD, 1m entries, limits, filters (trend, ADX, EMA, levels, room, VIX, ATR, news, day type, bias, ML P(win), order flow), exits (BE, partials, trails, DOL/pool targets, fixed R, learned exits, time stops), re-entry, scale-in, 2 a day, all hours, Asia, MES | LIT unchanged; **every filter cuts the 5-8R winners**; side pick adds only ~+0.2R (random side still +0.47R in 2026 = the clock/regime carries it) |
| 2 | ATLAS members | member filters, exits, BE, sizing, hours, news, small-stop, chop shields, ES versions | unchanged; only a SW1 "shield switch" in paper |
| 3 | ICT / SMC as taught | 2022 model, Silver Bullet, FVG/IFVG, OTE, Judas, ES/NQ SMT, killzones, OB/breakers, 92 confluences, 6 daily-bias methods, ATM 5m/1m | all ~PF 1 -> rejected |
| 4 | Opening range / drives | ORB 5/15/30 grid (62 variants: stop orders, 5m close, retest, RVOL, gap, VIX, ES agree), ORB 2nd side, Zarattini ORB+RVOL, 15-min drive, gap-and-go, opening-drive 1m trigger, session-open ATR breakouts 18:00/03:00/09:30, Asia 18:00 drive, London break beyond prior-day extreme | ORB: trend variants win H1 lose H2; **Drive-T base real but thin** (shadow); London break = lead; session-open breakout fragile |
| 5 | VWAP | reclaim AM, 2SD reversion, trend pullback, 1h VWAP +-2sd momentum NY PM, Globex VWAP fades, ER60 regime VWAP | rejected |
| 6 | Market / volume profile (AMT) on bars | prior value-area re-entry (80% rule, 3 studies), failed auction at prior VA edge, LVN rejection (35 variants; best NQ 5m prior-day AM Holm 0.04, 0.5/wk), dPOC migration, single prints, poor high/low magnet, prior-day POC first touch, overnight inventory fade, IB breakout (VXN-normalised: dead), IB fade, IB failed extension -> mid, wide-overnight mid-revert, London-close level draw off IB, 5-type day classifier + routing | rejected (some 2021-25-only or 2026-only) |
| 7 | Order flow (real NQ ticks, **53 days** in the cloud; PC holds ~313 days not yet uploaded) | 9 tape patterns (absorption at 1h extreme, exhaustion, initiative/responsive beyond value, delta divergence at sweep, sweep with flow, stacked imbalance, CVD div/confirm) -> next hour: 0 pass; OF as LIT/ATLAS filters + exits (34 tests): 0 pass; BVC bar-delta: rejected; HC first-hour CVD continuation frozen (C1-C3 rejected) | leads: stacked imbalances in the first-30 drive (rho +0.46, n 43); "NQ follows the flow, not the textbook fade"; **lane A absorption = forward candidate**; data too short |
| 8 | Calendar / seasonal | TOM, OpEx, quarter-end, month-end pension flow, day of week, holidays/roll, Turnaround Tuesday, Friday fade, Monday/weekend gap, Sunday gap settle, half-hour and hourly seasonality (470 hypotheses) | rejected; leads noted: pre-CPI drift, DIX direction |
| 9 | News / events (NQ) | CPI/NFP/PPI/FOMC first 5m/15m break, spike fade, second move, presser break/fade, FOMC drift, pre-FOMC drift, news-day skip rules | rejected (0.1-0.3/wk, PF < 1) |
| 10 | Intraday momentum / flows (NQ) | Gao last-half-hour (wrong sign 2021-25), last-hour momentum/fade, LETF/Baltussen EOD rebalancing, GEX<0 subsets, Globex 18:00->09:30 drift, overnight drift, post-close move follow | rejected; **Zarattini noise-area momentum REAL on NQ futures (all 4 spans, placebo p .007) but not a prop strategy alone** (27% winners, 18-23R DD) |
| 11 | Classic mean reversion | Connors RSI2, IBS, Bollinger, VWAP z, gap fade (G1 = paper lead), Camarilla / floor pivots, TD Sequential, Williams Oops, Raschke 80-20/Anti/Holy Grail/Pinball, Brooks H2/L2, Connors VIX stretch, Fisher ACD, Hougaard School Run | rejected |
| 12 | Trend / breakout | Donchian/Turtle, TSMOM 12m/20/60d, NR7/NR4/NR7-ID, Crabel stretch, Bollinger/Keltner squeeze, wild-swing breakout, EMA ribbons any hour, 1h/2h range breaks, fib expansion/retracement | rejected; 1h NR7 squeeze = lead |
| 13 | Intermarket / regime | VIX/VXN/VIX3M/VIX9D term structure, VRP, GEX, DIX, COT contrarian, NQ-ES lead-lag / pairs / SMT / open divergence / relative strength, HMM, efficiency ratio | **only RANGE is predictable, not direction**; COT contrarian closest (lost 2024) |
| 14 | Mining / ML | idea mill 38,880 + 56,160 grammar rules, DAPHNE tree search (1.1M nodes), meta-labeling (102 facts, 10 models), learned exits, walk-forward direction | all at chance |
| 15 | Execution & money mgmt | limit vs market, touch-not-fill, real fills, eval/funded sizing, equity-curve gates, streak sizing, day/fleet caps, payout policy | keep today's (two_week room_f 0.4) |
| 16 | Other markets | LIT on ES/MES and ATLAS on MES (costs 7-13% of R; PF 0.5-0.86): rejected; ES/NQ pairs: costs; **MGC / MCL / M2K: harness built (`tools/other_markets.py`), owner never exported the data -> UNTESTED**; CL / GC / 6E / ZN / ZB / YM / RTY / SI / NG: **never tested** | open |

## Also checked tonight
- **The owner's own London model (Notion note, 3 scenarios: London consolidates -> NY runs a London extreme and reverses;
  London sweeps Asia + breaks structure -> NY continues; London sweeps but chops -> trade NY's break):** scenario 1 is LIT's
  own NY sweep of the London boxes; 2/3 are covered by the rejected day-type routing, bias machine ("first overnight extreme
  taken" = geometry) and the London 02:00->09:30 extension fade. Never run as one explicit 3-way router; low prior.
- **Outside confirmation of our AMT nulls:** an independent test series (perfiltrade.com, ES/NQ/RTY/YM + ~30 futures,
  2010-2026, out-of-sample from 2022, same-distance random-level controls, BH-FDR) also finds prior POC / value edges /
  single prints / unfinished extremes are NOT magnets, the 80% rule = chance, 0 of 13 mechanical index rules survive; only
  range / magnitude facts hold. Same lesson as ours: AMT levels carry volatility information, not direction.
  https://perfiltrade.com/metodologia/resultados (B: method published, not peer-reviewed).

## Lessons that shape the new list
1. **Regime split:** nearly every NQ intraday edge flips sign between 2026 and 2021-25 (LIT/ATLAS included). A new idea must have a
   mechanism that is not "2026 NQ volatility".
2. **Range is predictable, direction is not** (VIX, term structure, prior range forecast range; nothing forecasts NQ direction).
3. **Costs kill frequent small-stop NQ/ES ideas**; filters that remove trades remove the fat right tail.
4. **The untested space is mostly DATA, not ideas:** other futures (none on disk), and real order flow beyond 53 days (the PC's ~313 days).
5. MFFU facts that bind: flat 16:10 ET (bot 15:55), EOD trailing DD with open losses counted, Builder news-unrestricted
   (Tier-1 2-min window on plans that restrict it: FOMC / FOMC minutes / Employment Report / CPI), funded best day <= 50% of the
   cycle (Rapid eval 30%), hedging the same underlying across accounts banned, copy across own accounts allowed.
