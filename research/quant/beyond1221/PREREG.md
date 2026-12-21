# Beyond NQ (night-1221-beyond): pre-registration, written and committed BEFORE any run

Paper research only. No engine/, live_model*.json, server.py, bot or sizing change. Survivor = yes/no card; reject = dated line.
Bar (research/quant/PROGRAM.md): net > 0 and PF >= 1.15 in every period, placebo p < 0.05 (random side AND random day),
DSR >= 0.95, 2-4 trades/week. Costs: $1.90 per micro round trip + 1 tick every fill (MNQ $2/pt, MES $5/pt).
Periods: P1 2021-10..2025-12 (ES: data starts 2025-04-14, so ES P1 = 2025 Apr-Dec only), P2 2026 Jan-Jun, P3 Jul 1-Oct 16,
P4 FRESH Oct 17-Dec 17. Placebo 200 draws each. Simulator: tools/quant/harness.py (unchanged). Nothing is tuned: every
number below is fixed here.

Checked first (mnemosyne + docs/TESTED_AND_REJECTED.md). Already rejected ON NQ, so NOT re-run on NQ (only on ES, new market):
turn of month (edge C 11-22, 12-07 A1), monthly OpEx week (12-07 C1/C2, edge C), quarter end / start (edge C), pre-holiday
(12-07 B1/B2), month-end pension fade (factory 11-30 month_end_flow: NQ; edge C), Sunday-open gap FADE (factory 12-02
sunday_gap_settle), Monday 09:30 weekend gap fade (factory 11-30). LIT on ES (3x) and ATLAS members on ES (11-30) are already
rejected: step 2 re-runs them unchanged only to answer the owner's "what would an ES copy add" with today's data.
Not found anywhere (new): triple-witching (quarterly OpEx) week as its own rule, the quarterly index-rebalance close and next-day
reversal, the Sunday 18:00 gap CONTINUATION, every calendar rule on ES.

## Step 1. F7 out of market (the strongest check of F7)
- E1 F7 on ES, exactly the NQ rule: signal = VIX1D/VIX at the prior close in the top third of its trailing 250 days
  (min 60, same code as study1221/f7_overnight.py), buy 1 MES at the 18:00 ET Globex open of trading day D, stop 0.5 x ES ATR14
  (daily true range, known at D-1), exit at the 09:30 open of D. Long only. DSR N = 9 (F7 family 8 + this one).
  Verdict words fixed now: E1 passes net > 0, PF >= 1.15 in all four ES periods and random-day placebo p < 0.05 -> "F7 works
  on ES too" (loud). Otherwise -> "F7 is likely NQ-specific luck / not confirmed out of market".
- For reference (not a test): F7 on NQ over the same ES-era days (2025-04-14..), so the two markets are compared like for like.

## Step 2. Proven engines on ES (unchanged ports, n = 43 as the markets lane)
- L1 LIT on ES: tools/quant/lit_port.py MES main (live settings, scaled to ES by engine/lit_markets; no tuning).
- A1-A3 ATLAS on ES: tools/quant/atlas_port.py MES (EMA, MD, SR; k from k_of(MES); no tuning).
- Report per period, PF, $/month per micro, correlation of daily $ with the NQ versions (harness.corr_with_current),
  Builder 50K eval pass odds where the port gives them.

## Step 3. Structural / forced-flow rules (12 variants, DSR N = 12). Stop 0.5 x ATR14 of that market unless said.
Calendar helpers: third Friday of the month = monthly OpEx; Mar/Jun/Sep/Dec third Friday = triple witching = S&P and
Nasdaq-100 quarterly rebalance effective at that close. Holidays from engine/cme_calendar (read only): pre-holiday = trading
day whose next weekday is a full closure or a 13:00 ET holiday short session.
- S1 Triple-witching week long (NQ, ES): every day Mon-Fri of the triple-witching week, long 09:30 open -> 15:55.
- S2 Rebalance close momentum (NQ, ES): triple-witching Friday, at 15:00 trade in the direction of the 09:30->15:00 move,
  stop 0.25 x ATR14, exit 15:55.
- S3 Post-rebalance reversal (NQ, ES): the next trading day after triple witching, 09:30 -> 15:55 AGAINST Friday's 09:30->15:55
  move.
- S4 Turn of month intraday long (ES only): last trading day of the month + first 3, long 09:30 -> 15:55.
- S5 Monthly OpEx week long (ES only): Mon-Fri of every third-Friday week, long 09:30 -> 15:55.
- S6 Pre-holiday long (ES only): pre-holiday day, long 09:30 -> 15:55.
- S7 Quarter turn long (ES only): last trading day of Mar/Jun/Sep/Dec + first trading day of the next quarter, long 09:30 -> 15:55.
- S8 Sunday 18:00 open gap continuation (NQ, ES): gap = Sunday 18:00 bar open - Friday's last bar close; if |gap| >= 0.10 x
  ATR14, enter in the gap's direction at 18:05, stop 0.5 x ATR14, exit Monday 09:30 open.
Known before running: S1-S7 trade far under 2/week (they fail the frequency rule by design); they could only ever be an add-on
note, never a stand-alone card.

## Step 4/5. EXPORTS.md (owner export list + one runner) and IDEAS.md (10 ranked ideas). No test there.
## Total variants this lane: 1 + 4 + 12 = 17.

## Addendum A (written after the step 1-3 run, before this run; POST-HOC, labelled as such)
S4ES (turn of month on ES) passed all four ES periods and both placebos (p 0.01 / 0.01) but DSR 0.49 and 0.8-1.0 trades/wk.
A reference run of the same rule on NQ (not pre-registered: NQ TOM is in the rejected list, edge C 11-22 with a 1-tick structural
stop and LIT size, and 12-07 A1 as a 4-day hold) also showed net > 0, PF >= 1.15 in all four NQ periods. Because it was seen
first it can be a paper lead at most. This addendum runs, once, unchanged:
- A1 S4 rule on NQ (last trading day + first 3, long 09:30 -> 15:55, stop 0.5 x ATR14) through the full verdict, DSR N = 18.
- A2 context only: the same long on EVERY NQ day (the plain up-drift), to show how much of A1 is just being long.
