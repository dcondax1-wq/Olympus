# s-events (wave 3, night 12-23): scheduled-event timing - RESULT

**Plain words: 0 STRONG, 0 WATCH, 4 FAIL (+1 derived FAIL). No event-timing rule makes money in every period.**
PREREG b40c83f1 (committed before any run). 12 NQ variants (4 rules + 8 neighbours); ES = main set only.
1 micro, $1.90 a round trip, **2 ticks slippage per fill on release days** (E1, E2, E4), 1 tick on E3 (day after). $ at $250 risk a trade.
Periods: 2021-10..2025-12 / 2026 H1 / 2026 Jul 1-Oct 16 / fresh Oct 17-Dec 17.

| id | rule | $/month (4 periods) | PF (4 periods) | trades/wk | max DD | placebo p side / time | verdict, why |
|---|---|---|---|---|---|---|---|
| E1 | Retail-sales-only days, 08:30-08:45 range break, 2R | +$11 / -$171 / -$3 / +$123 | 1.18 / 0.00 / 0.21 / 3.73 | 0.17 | $1,883 | 0.53 / 0.52 | FAIL: loses both 2026 windows, 20-min neighbour loses 2021-25 |
| E2 | ISM 10:00-10:15 range break, 2R | +$1 / +$48 / +$317 / +$319 | 0.92 / 1.11 / 2.30 / 4.31 | 0.36-0.46 | $3,343 | 0.35 / 0.29 | FAIL: PF < 1 over 2021-25, ES loses -$841, 20-min neighbour -$981, random placebo |
| E3 | Day after FOMC, go with the Fed-day 14:00-15:55 move, 1 ATR stop | +$13 / +$9 / -$50 / -$106 | 1.13 / 0.91 / 0.00 / 0.00 | 0.15 | $820 | 0.77 / 0.87 | FAIL: loses 3 of 4 periods (Neuhierl-Weber drift not in NQ 2021-26) |
| E4 | 08:30-09:30 release-hour range break after the open (CPI/NFP/PPI/RS), 2R | +$34 / -$175 / +$168 / +$643 | 1.12 / 0.53 / 1.12 / 1.51 | 0.7-0.9 | $2,608 | 0.49 / 0.44 | FAIL: 2026 H1 PF 0.53, placebo 0.44-0.49 (= coin flip), DSR 0.08 |
| E0 | ATLAS only on event days (derived from quant/events V1, no run) | +$104 / +$251 / +$588 / -$512 | - | - | - | - | FAIL: loses in the fresh window |

DSR (12 variants): E1 0.04, E2 0.12, E3 0.01, E4 0.08 (need 0.95). Correlation with live LIT / ATLAS days: about 0 for all.
Eval odds are not meaningful at 0.2-0.9 trades a week (50K: no path finishes; 25K E2 "100% in 146 days", E4 1.6%).
Event days found 2021-10..2026-12: 68 retail-sales-only, 108 ISM, 253 CPI/NFP/PPI/RS, 56 FOMC.

Closest 3: E4 (net + in 3 of 4 periods, both neighbours + in 2021-25, but 2026 H1 -$1,033 and placebo p 0.44-0.49);
E2 (+$317/mo in 2026 H2, but 2021-25 PF 0.92 and ES loses); E1 (2021-25 PF 1.18, but 2026 H1 PF 0.00).

Not tested: JOLTS (no history of release dates; bls.gov blocked here). Not re-run (already rejected, see PREREG section 1):
08:30 first 5m / 15m break, spike fade, FOMC first move / fade / presser break / drift, pre-FOMC drift, event-day premium,
pre-10:00 drift, event-day filters for LIT / ATLAS.

prop_note (all four): fits every MFFU account - intraday, flat by 16:00 ET; first entry 15+ min after a release, outside the
Rapid funded news ban (flat 2 min before to 2 min after FOMC / minutes / jobs / CPI, docs/ACCOUNT_RULES.md); Builder and the
evals are news-unrestricted. Prices used: Builder 50K $91.80, 25K $63 / $43, Rapid 25K $97.20.

Re-run (also when the PC's 1-minute history lands): `python -X utf8 research/foundry/s-events/run.py` (~1.5 min). Full table: results.md.
