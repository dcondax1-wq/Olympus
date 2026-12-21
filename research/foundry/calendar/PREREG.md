# Foundry lane CALENDAR, EVENTS AND VOLATILITY REGIMES (day-1221-f-calendar) - PRE-REGISTRATION

Written and committed ALONE before any run (its commit hash is the proof). Rules in research/foundry/WAVE_BRIEF.md apply.
Paper research only. No engine / live_model / sizing / server file is touched. Nothing below changes after a result is seen.

## 1. Already done on the same data: NOT re-run (cited, counted as covered)
The 1-minute 2021-25 history and the order-flow year do not change any of these (all are daily / session calendar holds),
so none qualifies as "re-test on new data".

| Idea (source) | Where it was tested | Line / result |
|---|---|---|
| Pre-FOMC announcement drift (Lucca & Moench 2015) | quant study1221 F3; empire/news E3 (11-30); edge hunt C (11-22) | TESTED_AND_REJECTED 2026-12-21 F3: PF 3.21 / 0.87 / 0.68 / inf, DSR 0.83, 0.15 tr/wk |
| Turn of the month (Lakonishok & Smidt 1988; Ariel 1987) | beyond1221 S4 (ES) + A1 (NQ); 12-07 calendar A1; edge hunt C | PAPER-TRACKED by research/quant/forward/fear_calendar.py (do not duplicate) |
| FOMC-cycle even weeks (Cieslak, Morse & Vissing-Jorgensen 2019) | night-1215 edgescan E3 | 2026-12-15: +$41 / +$364 / -$828 a month, placebo p >= 0.30 |
| Overnight vs intraday split, unconditional night long (Kelly & Clark 2011; Cliff, Cooper & Gulen 2008) | 12-07 meanrev ON_A / ON_B; edge hunt C "Globex overnight" | ON_A PF 1.05, loses 2021-24 and Jul-Dec 2026, p 0.16 / 0.47 |
| Tug of war, yesterday's RTH direction (Lou, Polk & Skouras 2019) | night-1215 edgescan E5 | -$89 / +$743 / +$153 a month, rejected |
| VIX-conditional overnight long (F7, VIX1D/VIX) | quant study1221 F7, beyond1221 E1 | PAPER LEAD, tracked by fear_calendar.py |
| CPI / NFP / PPI / FOMC intraday rules (spike fade, first move, 15-min breaks, afternoon continuation, Gao momentum on event days, overnight-range break) | news playbook 11-26, empire/news 11-30, quant/events S1-S4 (12-20) | all rejected |
| Event-day skip / half size for LIT / ATLAS | newsday 12-02, AEGIS 12-10, quant/events V1-V4 | all rejected |
| Options-expiration week / Friday / Monday after (Stivers & Sun 2013) | 12-07 calendar C1 / C2; edge hunt C; beyond1221 S5 (ES) | rejected |
| Triple witching week, rebalance close, day after | beyond1221 S1-S3 | rejected |
| Pre-holiday effect (Ariel 1990; Lakonishok & Smidt 1988) | 12-07 calendar B1 / B2 (NQ); beyond1221 S6 (ES); holidays 11-21 | rejected (0.2 tr/wk, p 0.15-0.23) |
| VIX spike / stretch mean reversion (Connors VIX stretch; Whaley 2000 fear gauge VIX > SMA20) | 12-07 vol lane 1a / 1b / 1c | rejected (PF 0.48-0.65 Jul-Dec 2026, p >= 0.30) |
| Volatility-managed size on LIT / ATLAS (Moreira & Muir 2017) | 12-07 vol lane 2a / 2b / 2c | rejected (lowers Sharpe in 0-1 of 4 periods, perm p 0.99-1.00) |
| Day of week, Monday / Friday, quarter turn, Sunday gap, month-end flow | edge hunt C, 12-07 session, beyond1221 S7 / S8 | rejected |

## 2. New tests (none of these appears in TESTED_AND_REJECTED.md or mnemosyne; checked 2026-12-21)
Common to all: 1 micro (MNQ / MES) through tools/quant/harness.py `simulate` ($1.90 a round trip + 1 tick every fill, roll
seams respected). Entry at the market at the time given (open of the first 5m bar at or after it). Every signal uses only data
known before entry. ATR = 14-day ATR of the RTH bars known at the prior close (H.day_table, same as the events lane).
"Full session" = enter the 18:00 ET Globex open that starts trading day D, flat at the 16:00 bar open (= the 15:55 bar close):
the MFFU-legal version of a close-to-close day (MFFU closes everything at 16:10 ET; no hold across 16:10 or weekends).
Stops: none of the sources gives a stop and a calendar hold has no setup extreme, so the wave's existing calendar convention is
used, fixed now: full-session holds 1.0 x ATR (as study1221 F3), overnight-only holds 0.5 x ATR (as F7). No target (the
sources hold to the close). One position at a time per strategy.

| id | Source | Rule (pre-registered set) | Neighbours (sensitivity only, never selection) |
|---|---|---|---|
| C1 Macro announcement-day premium | Savor & Wilson 2013 (JFQA, "How much do investors care about macroeconomic risk?"); Ai & Bansal 2018 (Econometrica) | Long the full session of every verified CPI, PPI, NFP and FOMC-decision day (research/quant/events/calendar_verified.csv, use = True, read only). Stop 1.0 ATR. | stop 0.75 / 1.25 ATR |
| C2 VIX term-structure backwardation long | Fassas & Hourvouliades 2019 (JRFM, "VIX futures as a market timing indicator"); Johnson 2017 (JFQA, "Risk premia and the VIX term structure") | If VIX close(D-1) / VIX3M close(D-1) >= 1.00 (inverted curve = fear peak), long the full session of D. Stop 1.0 ATR. | ratio >= 0.95 / >= 1.05 |
| C3 Variance risk premium long | Bollerslev, Tauchen & Zhou 2009 (RFS, "Expected stock returns and variance risk premia") | VRP(D-1) = IV^2 / 12 - RV22, IV = VXN close for NQ (VIX for ES), RV22 = 10,000 x sum of squared 5m log returns over the last 22 sessions (all hours, as BTZ use intraday 5m), both in %^2 a month. Rank of VRP(D-1) inside its trailing 250 sessions (min 60, as F7). Rank >= 2/3 (top third) -> long the full session of D. Stop 1.0 ATR. | top 40% (rank >= 0.60) / top 25% (rank >= 0.75) |
| C4 Night after a down day | Kelly & Clark 2011 (night premium) x Branch & Ma 2012 (negative intraday -> overnight autocorrelation) | If RTH return of D-1 (15:55 close - 09:30 open) < 0, long at the 18:00 open of D, flat at the 09:30 open. Stop 0.5 ATR. | threshold < -0.1 ATR / < +0.1 ATR |
| C5 Halloween indicator | Bouman & Jacobsen 2002 (AER, "The Halloween indicator, 'Sell in May and go away'") | Long the full session of every trading day from Nov 1 to Apr 30; flat May-Oct. Stop 1.0 ATR. Honest limit: 2026 Jul1-Oct16 has no trades BY DESIGN, so C5 cannot pass "every period"; it is reported as a seasonal filter only. | stop 0.75 / 1.25 ATR |

Variant count: 5 strategies x 3 (main + 2 neighbours) on NQ = 15, + the 5 main rules on ES = **20 variants**. DSR uses n = 20.

## 3. Gauntlet (verbatim from the wave brief, pre-registered set only)
- Net > 0 and PF >= 1.15 in every H.PERIODS period (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17).
- Placebo p < 0.05 (H.placebo direction AND time, 200 each) and deflated Sharpe >= 0.95 with n_variants = 20.
- ES, same rules: net > 0 over 2021-25 (ES 5m data starts 2025-04-14: this is 2025 Apr-Dec only, said plainly).
- Both neighbours net > 0 in 2021-25. No single calendar month > 40% of total net (ALL).
- 2-4 trades a week, else it is called a filter / add-on.
- Prop fit: max DD, Builder 50K eval (target +$3,000, $2,000 EOD trailing, $1,000 soft day loss) and Builder 25K eval (+$1,500,
  $1,000 trailing, $600 soft) pass % and median days, rolling start every trading day of each period, $250 risk a trade
  (trade $ = R x $250, R from the 1-micro sim incl. costs), tools/quant/events_study.eval_sim. Owner prices: 50K $91.80, 25K $63 / $43.
  Correlation of daily $ with live LIT / ATLAS (H.corr_with_current).

## 4. Output and re-run
research/foundry/calendar/run.py -> results.json (wave schema), RESULT.md, trades_<id>.csv. Re-run on any new data (the PC's 1m /
order-flow pull changes nothing here, but the fresh window grows): `python -X utf8 research/foundry/calendar/run.py`.
