# Foundry lane AUCTION (day-1221-f-auction): Auction Market Theory / Volume & Market Profile - PRE-REGISTERED

Written 2026-12-21 BEFORE any run in this lane. Rules: research/foundry/WAVE_BRIEF.md. Paper research only.
Sources: J. Dalton, E. Jones, R. Dalton, *Mind Over Markets* (MoM, 1990/2013) and *Markets in Profile* (MiP, 2007);
P. Steidlmayer, *Markets and Market Logic* (1986); common Market Profile teaching (CBOT Market Profile manual: 70% value area,
30-minute TPO periods, initial balance = first hour). ShadowTrader (overnight inventory) for rule 11.

## 1. Already rejected here (honest status)
Every best-known rule of this family was already measured in this repo on the same NQ 5m bars (docs/TESTED_AND_REJECTED.md lines
29-32, 41, 120, 301-316, 320, 607; research/day-1215-amt/PLAYBOOK.md rows 1-16): 80% rule x4, VA re-entry, ORR, OTD, open drive,
ONI, naked/prior POC, single prints, poor highs/lows, IB break/extension/fade, value migration, balance go/fail, excess, LVN.
None is re-run as a NEW idea. All 11 rules below are marked **re-test on new data**, because:
- the 5-year 1-minute history (data/nt_hist) changes the PROFILE itself: value area, POC, single prints and poor extremes built from
  1-minute volume/TPO instead of 5m bars spread over their range (the prior tests' stated weakness, day-1215 DESIGN "an approximation");
- the order-flow footprint (data/of_private fp1) allows Dalton's "initiative vs responsive" confirmation (section 5), never tested
  with these rules;
- the prior tests used mixed, non-canonical definitions (first 5m close back inside instead of two 30-min TPO periods, 2R targets
  Dalton never gives, $2.90 costs, no ES, no FRESH window). Here: ONE canonical definition each, the foundry gauntlet, NQ + ES.
The run NOW (5m-built profile) is the baseline and the plumbing check; the 1-minute re-run is the real test. Expect the 5m baseline
to repeat the old rejections.

## 2. Common mechanics (all rules, NQ and ES identically)
- Data now: data/NQ_5m.csv, data/ES_5m.csv (TradingView NQ1!/ES1!, ES only from 2025-04-14), via tools/quant/harness.py.
  Later: 1-minute bars from data/nt_hist (or data/NQ_1m.csv layout) for the PROFILE (section 4); the trade sim stays H.simulate (5m).
- RTH = 09:30-16:00 ET. A session needs its 09:30 bar and >= 70 RTH bars. Prior session = the previous valid RTH session.
- TPO period = 30 minutes (A = 09:30-10:00, B = 10:00-10:30, ...). Initial balance (IB) = 09:30-10:30 (A + B).
- Volume profile of a session (5m now): each RTH bar's volume spread evenly over the ticks from its low to its high; POC = the
  max-volume tick (tie: nearest the session mid); value area = grow from the POC one tick at a time toward the side with more volume
  until >= 70% of volume (VA_PCT = 0.70); VAH / VAL = its edges.
- TPO profile of a session: rows of ROW points (NQ 5.0, ES 1.25, the common default row heights, ~20 / 5 ticks); a row's TPO count =
  number of 30-min periods whose range touches it. Single prints = rows with count 1; a mid-profile single-print zone = >= 2
  consecutive single rows with a row of count >= 2 both above and below it. Poor high = top row count >= 2 (no tail); poor low alike.
- ON (overnight) = bars after the prior session's 16:00 and before today's 09:30 (>= 60 bars). ONH / ONL. PC = prior RTH last close.
- ADR = mean RTH range of the prior 20 sessions (needs >= 15). AvgIB = mean IB range of the prior 20 sessions.
- Signal time = the close of the trigger bar/period; entry = market at the next 5m bar open (H.simulate). Flat at 15:55 ET
  (exit_time) if neither stop nor target is hit. One trade per rule per day. Skip if the stop is < 4 ticks or the target is already
  passed at the signal close.
- Costs: H.simulate ($1.90 a micro round trip + 1 tick slippage every fill).
- Size: $250 risk a trade, qty = floor(250 / (stop distance x $ per point per micro)), min 1, max 40 micros (MNQ $2/pt, MES $5/pt).
  Results in $ at that size.
- Stops: as Dalton defines the invalidation; otherwise 1 tick beyond the setup's extreme (stated per rule). ONE target or time exit.

## 3. The 11 rules (main parameter set; neighbours = the main parameter one step down / up, sensitivity only)
| id | rule | exact definition | stop | target | main / neighbours |
|---|---|---|---|---|---|
| D80 | 80% rule (Dalton MoM, CBOT) | 09:30 open outside the prior VA. The first two CONSECUTIVE 30-min periods that both CLOSE inside the prior VA, the second ending by 14:00. Trade toward the far VA edge. | 1 tick beyond the RTH extreme so far on the open side | far VA edge (VAL if opened above) | VA_PCT 0.70 / 0.60, 0.80 |
| VAA | Value-area acceptance (Dalton: two TPOs outside = acceptance, value migrates) | 09:30 open outside the prior VA and periods A and B both CLOSE outside it on the open side. Trade with the open side at 10:30. | 1 tick beyond the A+B extreme on the far side | time exit 15:55 (trend/migration day, no target in source) | VA_PCT 0.70 / 0.60, 0.80 |
| POC | POC magnet inside value (Steidlmayer / Dalton balance) | At 10:00 the A close is inside the prior VA, the prior POC was not traded in A, and the A close is >= DIST x VA width from the POC. Trade toward the POC. | 1 tick beyond the A extreme on the side away from the POC | prior POC | DIST 0.25 / 0.15, 0.35 |
| SPF | Single-print fill (Dalton: unfinished business) | The prior session has mid-profile single-print zone(s) of >= SPROWS rows. At 10:00, not touched in A; the nearest zone between the A close and the prior range; trade toward it. | 1 tick beyond the A extreme on the far side | the zone's near edge | SPROWS 2 / 1, 3 |
| PHL | Poor high / low repair (Dalton: unfinished auction) | The prior session's high (low) is poor at row height ROW. At 10:00, not taken out in A; the nearer poor extreme to the A close; trade toward it. | 1 tick beyond the A extreme on the far side | the poor extreme + 1 tick | ROW NQ 5.0 / 2.5, 7.5 (ES 1.25 / 0.75, 1.75) |
| OD | Open-Drive (Dalton MoM open types) | Period A: the 09:30 open within TOL x A range of A's low (high) and A closes in its top (bottom) 25%. Trade with the drive at 10:00. | 1 tick beyond the 09:30 open (Dalton: invalid on a trade back through the open) | time exit 15:55 | TOL 0.10 / 0.05, 0.15 |
| OTD | Open-Test-Drive (Dalton) | References PDH, PDL, prior VAH, VAL, ONH, ONL. Within the first PROBE 5m bars price trades >= 1 tick beyond a reference lying beyond the open, then period A closes on the OTHER side of the open in A's outer third. Trade the drive at 10:00. | 1 tick beyond the probe extreme | time exit 15:55 | PROBE 3 bars / 2, 4 |
| ORR | Open-Rejection-Reverse (Dalton) | Within 09:30-09:45 price moves >= K x ADR from the open on one side only, then the first 5m close back through the open (by 10:30). Trade against the probe. | 1 tick beyond the probe extreme | time exit 15:55 (Dalton: two-sided day, no target) | K 0.10 / 0.05, 0.15 |
| IBN | Narrow IB -> range extension (Dalton day types) | IB range < R x AvgIB. The first 5m close beyond the IB (10:30-15:00); trade with it. | 1 tick beyond the opposite IB extreme | IB extreme + 1 x IB range (Dalton: trend / normal-variation day ~2x IB) | R 0.75 / 0.65, 0.85 |
| IBW | Wide IB -> contained normal day (Dalton) | IB range > R x AvgIB. The first 5m bar (10:30-15:00) that trades beyond the IB and then the first close back inside within 6 bars; fade. | 1 tick beyond that probe's extreme | IB midpoint | R 1.25 / 1.15, 1.35 |
| ONI | Overnight inventory correction (Dalton MiP, ShadowTrader) | >= F of ON 5m closes above PC (long inventory) and the 09:30 open above PC; short at the open toward PC. Mirror. | 1 tick beyond the ON extreme | PC | F 0.90 / 0.80, 1.00 |

Variants run now: 11 rules x 3 (main + 2 neighbours) = **33 on NQ** (+ the same 33 replayed on ES as the second-market check,
not new selections). The verdict uses the main set only.

## 4. The 1-minute re-run (same rules, better profile; NOT new variants)
When data/nt_hist (5-year 1m) lands: the profiles (VA, POC, singles, poor extremes) are rebuilt from 1-minute bars; the TPO
rows from 1m ranges; everything else unchanged. Command: `python research/foundry/auction/run.py --profile 1m` (falls back to 5m
for days without 1m). The verdict of record becomes the 1m run.

## 5. Order-flow add-on (pre-registered now, run only when data/of_private fp1 exists)
OF-confirm (Dalton initiative vs responsive): for each MAIN rule, take the trade only if the summed footprint delta (ask - bid
volume) of the signal bar/period agrees with the trade side (> 0 long, < 0 short). 11 more variants, no neighbours.
Command: `python research/foundry/auction/run.py --of` (skips cleanly if fp1 is missing).

## 6. Gauntlet and outputs
Exactly WAVE_BRIEF.md: every H.PERIODS net > 0 and PF >= 1.15; H.placebo side and time p < 0.05 (200 draws each); deflated Sharpe
>= 0.95 at n_variants = 33; ES net > 0 over its 2021-25 span (ES data = 2025-04..12 only, stated as such); both neighbours net > 0
in 2021-25; max month <= 40% of total profit; 2-4 trades a week (or labelled filter / add-on); eval: Builder 50K (+$3,000 target,
$2,000 EOD trailing to +$100) and 25K (+$1,500, $1,000) pass odds and median days, an eval started on every trading day, 60 trading
days max, at $250 a trade; corr with live LIT/ATLAS days (H.corr_with_current).
Outputs: RESULT.md, results.json (brief schema), a dated line per FAIL in docs/TESTED_AND_REJECTED.md, research/writeups/ note.
