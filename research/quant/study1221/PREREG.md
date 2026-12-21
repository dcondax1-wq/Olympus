# Quant study 2026-12-21 (lane night-1221-quantstudy): pre-registration

Written and committed BEFORE any run. Paper research only: no engine/, live_model*.json, server or bot file is touched.
Futures data only for prices (data/NQ_*, ES_*). Daily context series (GEX/DIX, VIX, VXN, CBOE vol indices, CFTC COT, US Treasury
par curve) are used only as SIGNALS, never as traded prices. Costs: $1.90 per micro round trip + 1 tick every fill (harness).
Periods (PROGRAM.md): P1 2021-10..2025-12, P2 2026 Jan-Jun, P3 2026 Jul 1-Oct 16, P4 FRESH Oct 17-Dec 17 (untouched test).

Already rejected and NOT re-tested here (docs/TESTED_AND_REJECTED.md, mnemosyne): GEX day-type switch and GEX/VIX/DIX/VVIX regime
gates for fades and trends, regime sizing of LIT, ES-NQ lead-lag / ratio pairs / SMT / RS filter / open divergence, COT contrarian,
DIX next-day direction, VIX stretch, ORB on high-ATR weeks, event-day S1-S4, AEGIS news rules, order flow as a LIT/ATLAS filter
(Sep-Nov ticks). Step 2 below is a MEASUREMENT of every series in one table (new as a ranking); step 3 tests only new rules.

## Step 1. Data audit
One table: series, first / last date, rows, missing business days, quirks (back-adjustment, the MNQ seam after 2026-10-16, ES start
2025-04, VIX1D NaN before 2023, COT weekly lag, hub grade history length). Script audit.py. No verdicts.

## Step 2. Which signals predict NQ (signals.py)
Every signal is known at the close of day D-1 (daily context published after the close is lagged one day; COT as-of Tuesday is
used from the following Monday). Targets for day D, from NQ_1d bars (17:00 ET close), % of the TRUE price level
(tools/quant/true_levels offsets):
- T1 direction: close-to-close return of day D.
- T2 excess range: log( (H-L)_D / mean (H-L) of days D-20..D-1 ). The 20-day baseline is removed so plain vol clustering
  does not count as "predicting".
Signals (20): S01 gex_z (GEX z-score vs trailing 252 d), S02 gex_neg (GEX < 0), S03 gex_chg (1-day change of gex_z), S04 dix,
S05 vix, S06 vix_chg (1-day % change), S07 vxn_vix (VXN - VIX), S08 vix9d_vix, S09 vix_vix3m, S10 vvix, S11 skew,
S12 vix1d_vix (2023-04+), S13 cot_lev_chg (leveraged funds net / OI, weekly change), S14 cot_am_chg (asset managers, same),
S15 es_rel (NQ % return minus ES % return on D-1; 2025-04+), S16 y10_chg (10-year par yield 1-day change; 2025-12+),
S17 curve (10y - 2y; 2025-12+), S18 nq_ret1 (D-1 return, control), S19 range_ratio (D-1 range / its 20-d mean, control),
S20 on_share (D-1 overnight 18:00-09:30 range / day range).
Hub graded calls: the stored grade history (tools/web_public/nq/hubs/scores.json) has 6 days; below the n >= 60 floor, so it is
listed as "not testable yet" with its n, not scored.
Method: Spearman IC (signal vs target), n per test. Per period IC for P1..P4. Walk-forward: for each year 2023..2026, the sign of
the IC fit on all earlier data; OOS IC = that sign x the year's IC; reported per year and pooled. Placebo: 1,000 random circular
shifts (>= 20 days) of the target -> two-sided p of the full-sample |IC|. Holm over all 40 tests (20 signals x 2 targets).
Ranking: PREDICTS = Holm p < 0.05 AND the pooled walk-forward OOS IC > 0 AND the same sign in >= 3 of the periods with n >= 30;
WEAK = raw placebo p < 0.05 but not PREDICTS; NOTHING = otherwise.

## Step 3. New strategy families (strategies.py), 1 MNQ for $ tables, R for evals
- F1 Range-forecast ORB break: a walk-forward ridge forecast of T2 (inputs S05, S07, S08, S09, S10, S01, S18, S19; refit each
  month on all earlier days, >= 250 days needed). Days whose forecast is in the top third of its trailing 250 forecasts: after
  10:00 ET the first 5m close outside the 09:30-10:00 range (before 12:00) -> enter the break direction at the next bar open,
  stop 1 tick beyond the opposite side of the range, target 2R, flat 15:55.
- F2 Range-forecast failed-break fade: forecast in the bottom third: a 5m close outside the 09:30-10:00 range that closes back
  inside within 3 bars (before 12:00) -> fade it, stop 1 tick beyond the break extreme, target the opposite range edge, flat 15:55.
- F3 Pre-FOMC drift (Lucca & Moench 2015): long at 14:00 ET on the day before each FOMC decision day (data/news/events.csv), exit
  13:55 ET on the decision day, stop 1.0 x ATR14 (daily, points). ~8 trades a year: cannot meet 2-4 trades/week alone; reported as
  an add-on (its $ on top of the bots), still through the full bar.
- F4 NQ-ES overnight residual fade (ES 2025-04+ only): at 09:30, r = NQ % move 18:00->09:30 minus beta x ES's (beta = trailing
  60-day overnight regression); |z| of r vs trailing 60 days > 1.5 -> trade NQ against r, stop 0.5 x ATR14, flat 11:30. P1 has
  only 2025-04..12: it cannot pass "every period" over 2021-25; reported honestly.
- F5 Direction signals from step 2: for each signal ranked PREDICTS on T1 (at most the top 3 by pooled OOS IC): on days with the
  signal in its walk-forward top / bottom third, trade NQ 09:30 -> 15:55 in the IC's direction, stop 0.5 x ATR14. If no T1 signal
  is PREDICTS, F5 runs nothing (0 variants).
- F6 Order flow at a sweep (absorption / delta divergence) from the PC's data/pc_days: those files are not in the cloud repo
  (private PC data). Pre-registered as BLOCKED; runs only if the files appear (not expected tonight).
Honest variant count for the deflated Sharpe: N = 7 (F1-F4 + 3 F5 slots), whatever F5 runs.
Verdict (PROGRAM.md): survivor = net > 0 and PF >= 1.15 in every period (P1..P4), both placebos (direction, time; 200 each)
p < 0.05, DSR >= 0.95 with N = 7, 2-4 trades/week. Eval pass odds and median days: tools/quant/events_study.eval_sim (Builder 50K
rules) on the R stream, by period.

## Step 4. Trade selection for LIT and ATLAS (selection.py)
Trades: research/quant/edge/trades_all.csv.gz (the 12-20 replay of the live settings, costs in, 2021-10..2026-12-17).
For each of the 20 step-2 signals (value at D-1 close for the trade day) and each bot = 40 filters:
thresholds = terciles of the signal on the PICK period's trades; the tercile with the worst average R in PICK is skipped (only if
that average R < 0; else "no filter"). LIT: PICK 2026 Jan-Jun, CHECK Jul 1-Oct 16. ATLAS: PICK 2026 Jan-Jun, CHECK Jul 1-Oct 16
AND 2021-10..2025-12. FRESH reported for both, never used to pick.
A filter is a CANDIDATE only if in every CHECK span: net $ up AND PF up AND avg R up vs the unfiltered bot. Chance level: 500
random skips of the same share of trades (same spans) -> p of the net $ gain. Report $ effect per month (CHECK) and Builder 50K
eval pass odds (eval_sim) with / without. Candidates become proposal cards only (no live change).

## Outputs
RESULT.md (owner-readable tables, $), cards/ (one per survivor), dated lines in docs/TESTED_AND_REJECTED.md, scoreboard row in
research/quant/PROGRAM.md. One command: python -X utf8 research/quant/study1221/run_all.py

## Addendum A (2026-12-21, after step 4's rule found no losing third in 2026 Jan-Jun for any signal; before running this)
Diagnostic only (cannot create a candidate): Spearman IC of each signal vs the trade's R, per bot and span (P1, P2, P3, P4), n per
cell. A signal is called "separates winners" only if the IC has the same sign in P1, P2 and P3 with |IC| >= 0.10 in P2 and P3.
Reported in RESULT.md step 4 as a second table; anything flagged would need its own pre-registered filter test later.

## Addendum B (2026-12-21, POST-HOC, written after seeing that VIX1D/VIX's next-day IC sits in the overnight leg: IC +0.10 overnight
vs +0.03 RTH; top third +46 pts overnight vs about -10 otherwise). One variant, F7: on trading day D whose D-1 VIX1D/VIX is in the
top third of its trailing 250 days (same walk-forward percentile as F5), buy 1 MNQ at the 18:00 ET Globex open that starts day D,
stop 0.5 x ATR14, exit at the 09:30 ET open. Long only (the bottom third shows no short edge). Variant count for DSR becomes 8.
Because the overnight leg was chosen after looking (including at the fresh window inside the step-2 IC), F7 can be at most a
PAPER LEAD tonight, never a survivor card; a real test needs forward days after 2026-12-18.
