# PREREG: ES / NQ intermarket (lane s-leadlag, foundry wave 3, night 12-23). Written and committed BEFORE any run.

Paper research only (WAVE_BRIEF.md + WAVE2_BRIEF.md rules). Nothing here touches engine/, server.py, live_model*.json, sizing,
arming, sw.js, tools/build_web_dashboard.py, jarvis/apps.js or tools/quant/harness.py. One parameter set per rule, taken from the
source (or the canonical value); two neighbours each for sensitivity only. The verdict uses the main set only.

## Data limit (read first)
- NQ 5m 2021-10 -> 2026-12-17. **ES 5m starts 2025-04-14.** Every rule here needs ES, so the "2021-10..2025-12" period is filled
  only by 2025-04-14..2025-12-31. **2021-10..2025-03 cannot be tested on today's data** (the PC's 5-year ES history is not in the
  repo: no data/nt_hist, no data/ltf/ESNT_1m.csv). Every row is marked PARTIAL; a STRONG label needs the full 2021-25 re-run.
- **No ES 1-minute file exists**, so the 1-minute lead-lag (the scale where ES-leads-NQ is usually found) is NOT testable now;
  NQ 1m alone (from 2025-12-28) is useless for an intermarket rule. Only the 5-minute version is tested; a 1m version must be
  pre-registered separately once data/ltf/ESNT_1m.csv lands (no 1m code path is built tonight).
- Periods H.PERIODS; costs $1.90 per micro round trip + 1 tick every fill (tools/quant/harness.py simulate; the spread rule uses
  the same costs on both legs in its own two-leg simulator here). $250 risk a trade, size follows the stop (max 20 micros a leg).

## Checked first (docs/TESTED_AND_REJECTED.md, research/foundry/xmarket, research/foundry/ict, leaderboard.json)
| Idea | Found | Here |
|---|---|---|
| SMT at the prior-day high / low (Dow non-confirmation, no reclaim) | REJECTED 12-21 xmarket S3 (-20 / +1,359 / -630 / -142) | already rejected, not re-run |
| SMT in the ICT killzones (killzone high/low so far, reclaim confirm) | REJECTED 12-21 ICT S6 (PF 0.51-0.64), 11-20 ICT SMT, 12-07 lane C1-C3 | already rejected, not re-run |
| SMT at "prior-session sweeps" as a reversal stat | 12-02 intermarket: reverses 43% = no edge | the OVERNIGHT (Globex) extreme as the level has not been traded as a strategy: L1 below |
| NQ/ES lead-lag at the open (first 25 min divergence) | REJECTED 11-30 factory nq_es_open_divergence; 12-07 lane A1-A3 (rules not archived) | not re-run; L2 is the all-session 15-minute RESIDUAL catch-up (Hasbrouck framing) + a published-style diagnostic |
| GGR intraday pairs, spread since the 09:30 open, NQ leg only | REJECTED 12-21 xmarket S1 | not re-run |
| GGR daily ratio 60-day z | REJECTED 12-21 xmarket S6 | not re-run |
| ES-confirms-NQ on the 30-min ORB | REJECTED 12-21 xmarket S2 (ES filter hurt) | not re-run; L4 puts the same confirmation on a different breakout (prior-day high / low) with its control |
| Relative strength filter on ATLAS / at 10:00 | REJECTED 11-13 E2, 12-07 | not re-run |
| Overnight NQ/ES relative move z at the RTH open, traded as a TWO-LEG spread | not found | L3, new |

## Common rules
- Entry = open of the 5m bar after the signal bar closes (no look-ahead). Intraday only, flat 15:55 ET (fits every MFFU account).
- ATR14 = daily true-range average known at the prior close. Minimum stop = 0.10 x ATR14 (stops tighter than that are widened).
- Bars are joined NQ <-> ES on the same 5m start time; a bar missing on either side = no signal on that bar.
- Eval: tools/quant/events_study.eval_sim (Builder 50K +$3,000 / $2,000 trailing / $1,000 soft; 25K +$1,500 / $1,000 / $600;
  Rapid 25K +$1,500 / $1,000 / $500), $250 cap, rolling starts. Correlation with live LIT / ATLAS days: H.corr_with_current.
- Gauntlet / tiers exactly as WAVE_BRIEF.md + WAVE2_BRIEF.md (no trade-count rule). Placebo 200 x side and time on the main set.

## The rules (4 rules: 3 + 3 + 4 + 4 = 14 variants)
### L1 SMT-ON: SMT divergence at the overnight extreme (ICT "Smart Money Technique"; Dow/Hamilton non-confirmation, applied to the Globex high / low)
- ONH / ONL = each market's high / low of the bars 18:00 (prior evening) .. 09:25 of the trading day.
- Window: signal bars starting 09:30 .. 11:25 (09:30-11:30, the NY AM session).
- Bearish SMT bar = the first bar whose NQ high > NQ ONH while ES's highest high since 09:30 (through that bar) is <= ES ONH.
  Confirmation: within the next **30 minutes** (6 bars after the SMT bar), the first NQ 5m close back below NQ ONH, with ES still not
  above its ONH through that bar -> short NQ at the next bar open. Bullish mirror at the ONL. One trade a day (first confirmed).
- Stop 1 tick beyond NQ's extreme from the SMT bar through the confirmation bar; target **2R**; else 15:55.
- Neighbours: confirmation window 15 / 60 minutes. ES check: roles swapped (ES sweeps, NQ holds, trade MES).

### L2 LEADLAG-RESID: ES leads NQ at the 5-minute scale (Hasbrouck 1995 "One security, many markets" price-discovery framing; residual catch-up as in Avellaneda & Lee 2010)
- RTH 5m log returns r (bar close / previous bar close, 09:35..15:55 bars, both markets, same segment).
- Formation = the previous 20 RTH sessions: beta = cov(rNQ, rES) / var(rES); residual e = rNQ - beta x rES; c3 = sum of e over the
  last 3 bars (15 minutes); sd3 = std of all rolling c3 values in the formation window.
- Signal at a 5m close 10:00 .. 15:30: z = c3 / sd3. z <= **-2.0** -> long NQ (NQ lagged ES: catch-up); z >= +2.0 -> short NQ.
- Exit at the open 15 minutes after entry (3 bars); stop 1 tick beyond NQ's extreme of the last 3 bars against the trade (min
  0.10 ATR14). One position at a time; several a day allowed.
- Neighbours: z 1.5 / 2.5. ES check: roles swapped (trade MES on the ES residual vs NQ).
- Diagnostic (not a strategy, not a variant): per period, OLS of rNQ(t) on rES(t-1) and rNQ(t-1), and the mirror, Newey-West
  (lag 6) t-stats, RTH 5m. If ES leads, the rES(t-1) coefficient for NQ is > 0 and significant.

### L3 RATIO-OPEN: overnight NQ/ES relative move at the RTH open, traded as a dollar-neutral spread (Gatev, Goetzmann & Rouwenhorst 2006 open-at-2-sigma; relative-value fade)
- x(t) = ln(NQ / ES). g = x at the 09:30 bar open - x at the prior 15:55 bar close (the overnight relative move; same segment both).
- z = g / std of g over the previous 20 sessions (mean assumed 0, GGR distance form). z >= **+2.0** -> SHORT the spread (short MNQ,
  long MES); z <= -2.0 -> LONG the spread. Entry at the 09:35 bar open, both legs; exit 15:55 close.
- Sizing: sigma_d = std of the 09:35-open -> 15:55-close spread return over the previous 20 sessions; spread stop = 1.5 x sigma_d
  against (checked on 5m closes, filled at that close, +1 tick slippage a leg); notional per leg N = $250 / (1.5 x sigma_d);
  MNQ qty = round(N / (NQ x $2)), MES qty = round(N / (ES x $5)), each 1..20. Costs $1.90 + 1 tick per micro per leg per fill.
- Neighbours: z 1.5 / 2.5. Counted 4th variant: the CONTINUATION mirror at z 2.0 (trade with the gap), reported, never selected.
- ES check: not applicable to a two-leg trade; the ES-leg-only and NQ-leg-only P&L are reported instead.

### L4 BOTH-BREAK: "both break together" confirmation on the prior-day high / low breakout (Murphy 1991 intermarket confirmation; Dow confirmation)
- NQ PDH / PDL = prior RTH (09:30-16:00) high / low. Signal bars 09:30 .. 11:55 (window to **12:00**).
- The first NQ 5m close above NQ PDH -> long at the next open, ONLY IF ES has closed above ES PDH on that bar or earlier today in
  RTH. If not confirmed at NQ's first close beyond, that side is dead for the day. Mirror at PDL. One trade a day.
- Stop 1 tick beyond the signal bar's other extreme (long: low - 1 tick; min 0.10 ATR14); target **2R**; else 15:55.
- Neighbours: window to 11:00 / 13:00. Control (counted): the same breakout with no ES condition (shows what the filter adds).
- ES check: roles swapped (ES breakout confirmed by NQ, trade MES).

## Count
14 variants (L1 3, L2 3, L3 3 + continuation mirror, L4 3 + control). DSR n = 14 (the lead re-checks with the wave total).
ES checks are the second-market test of the same variants, not new selections. The diagnostic is a description, not a variant.

## Re-run (when the PC's ES history lands)
`python -X utf8 research/foundry/s-leadlag/run.py` (reads data/ES_5m.csv or QUANT_DATA; nothing re-fit).
