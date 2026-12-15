# AMT / Market Profile lane (day-1215-amt) - PRE-REGISTERED before any run

Owner 2026-12-15 ~10:50 ET: "Research famous strategies that resolve around absorption, order flow, AMT, DOM ... known strategies."
This lane = Auction Market Theory / Market Profile (Steidlmayer, Dalton). Footprint / delta / DOM = lane day-1215-flow (not here).
Paper research only: nothing here trades, sizes, arms or touches live config.

## Already tested in this repo (NOT re-run; numbers quoted in PLAYBOOK.md)
80% value-area rule (3x: new_hunt D80 2026-11-17, ATLAS member 2026-11-18, factory value_area_reentry 2026-11-30, ICT lab 2),
failed auction at the prior value-area edge (new_hunt FAV), IB breakout / IB extension narrow+all / IB fade / IB failed extension,
ORB 5/15/30, opening drive continuation (5m + 1m), gap fill / gap-and-go / gap fade, single prints, poor-high/low magnet, prior-day
POC first touch, LVN rejection, dPOC migration, VAH/VAL fades, day-type classifier routing. IB / sweep-and-go / opening drive /
afternoon continuation were also tested WITH order-flow conditions on the PC tick year (ofcont) and lost.

## What is NEW here (7 rules, price + volume profile, NQ 5m)
Dalton's two reversal opening types (ORR, OTD), the overnight-inventory correction, naked (virgin) multi-day POC magnet,
multi-day BALANCE breakout and failed breakout (look above / below and fail), and value-migration continuation.

## Data and mechanics (all 7 rules)
- `data/NQ_5m.csv` (TradingView NQ1! continuous, 2021-10-17 .. 2026-12-11). Times -> America/New_York.
- RTH session = bars opening 09:30..15:55 ET; a session needs bar 0 at 09:30 and >= 70 bars. Prior session = previous RTH session in
  the file, skipped if > 4 calendar days earlier. Overnight (ON) = bars after the prior session's 16:00 and before today's 09:30
  (needs >= 60 bars). ONH / ONL = its high / low. PC = prior session's last RTH close (settlement stand-in). PDH / PDL = prior RTH high / low.
- Volume profile per RTH session FROM 5m BARS (an approximation: real TPO/tick profiles would differ): each bar's volume spread evenly
  over 1-point bins from floor(low) to ceil(high); POC = the max bin's centre; value area = 70% grown from the POC two bins at a time
  toward the side with more volume (CBOT method); VAH / VAL = its edges.
- ADR = mean RTH range (high - low) of the prior 14 sessions (needs >= 10).
- Bar i opens at 09:30 + 5i min. Signal on bar j's CLOSE; entry at the OPEN of bar j+1. Stop fills at the stop price (or at the bar's
  open if it opens through it). Target needs a trade-through (high > target long). Stop and target in one bar = stop. Flat at the 15:55
  bar's close. One trade per rule per day (first event). Skip if risk < 4 pts or > 120 pts.
- Cost: $2.90 per micro round trip (= $1.90 commission/fees + 1 tick slippage each side; same as research/ofcont). MNQ $2/pt; 1 NQ = 10 micros.
- Unless stated, ONE target at 2R.

## The 7 rules (d = +1 long, -1 short; all mirrored)
1. **ORR - Open Rejection Reverse (Dalton).** O = 09:30 open. Probe: within bars 0..2 (09:30-09:44) price moves >= 0.10 x ADR away
   from O on one side only (if both sides reach it, skip). Rejection: the first bar j in 1..5 (closes by 10:00) that CLOSES back across
   O (c < O after an up-probe). Enter against the probe at bar j+1's open; stop 1 tick beyond the probe extreme (max high / min low of
   bars 0..j); target 2R.
2. **OTD - Open Test Drive (Dalton).** References: prior VAH, VAL, PDH, PDL, ONH, ONL. Test: within bars 0..2 price touches (within 1
   tick) a reference lying beyond O on side s (above O for s = +1). Drive: the first bar j in 3..11 (closes by 10:30) that CLOSES beyond
   the opening 15-min range (bars 0..2) on the opposite side (c < min low[0..2] after an up-test). Enter -s at bar j+1's open; stop 1 tick
   beyond the test extreme (max high / min low of bars 0..j); target 2R.
3. **ONI - Overnight inventory correction.** Inventory long = >= 80% of ON bar closes above PC, and O > PC, and O inside the prior RTH
   range (PDL < O < PDH). Trigger: bar 0 (09:30-09:34) closes below its open (correction starting). Enter short at bar 1's open; stop 1
   tick beyond bar 0's high; target = PC (full inventory correction); skip if the target is < 1R away. Mirror for short inventory.
4. **NPOC - Naked (virgin) POC magnet.** Candidates: POCs of the prior 10 RTH sessions never traded through (no bar of any later
   session, ON included, nor today's bars 0..11, has low <= POC <= high). At 10:30 (after bar 11 = 10:25 closes): take the naked POC
   nearest to c[11] that is within 1 x ADR. d = toward it. Enter at bar 12's open; stop 1 tick beyond the extreme of bars 6..11
   (10:00-10:30) on the far side; target = the POC; skip if the target is < 1R away.
5. **BALGO - Balance-to-imbalance breakout (go).** Balance: the prior 3 sessions' value areas overlap day to day (VA[k-1] meets VA[k-2],
   VA[k-2] meets VA[k-3]) and their combined RTH range (BH - BL) <= 1.5 x ADR. Acceptance: the first bar j (0..47, closes by 13:30) that
   closes beyond BH (BL), and the next 6 bars (j+1..j+6, 30 minutes = one TPO period) all close beyond it too. Enter with the break at
   bar j+7's open; stop 1 tick beyond the extreme of bars j..j+6 on the inside side; target 2R.
6. **BALFAIL - Look above / below and fail at the balance edge.** Same balance. Probe: the first bar m (0..47) whose high > BH (low < BL).
   Fail: the first bar j in m..m+6 that closes back inside (c < BH). Enter back into balance at bar j+1's open; stop 1 tick beyond the
   probe extreme (bars m..j); target = balance middle (BH + BL)/2; skip if < 1R away. Only the first probe of the day counts.
7. **VMIG - Value migration continuation.** Higher value = prior day's VAH, VAL and POC all above the day before's. Open above prior
   VAH. Trigger: the first bar j in 1..29 (closes by 12:00) whose low <= prior VAH + 1 tick and closes above prior VAH (value edge
   holds as support). Long at bar j+1's open; stop 1 tick beyond bar j's low; target 2R. Mirror (lower value, open below VAL).

## Spans and report
2021-25 (2021-10-17 .. 2025-12-31), 2026 H1 (Jan-Jun), 2026 H2 (Jul 1 .. Dec 11). Per rule and span: trades, trades/week, win %,
PF, net $, $/month, max DD $ - per micro AND at a fixed $400 risk per trade (micros = floor(400 / (risk_pts x 2 + 2.90)), >= 1).
Overlap with LIT + ATLAS (repo backtest trade list research/wave1211/bot-errors/bt_trades_full.json, to 2026-12-03): share of the
rule's trade days on which neither traded; daily P&L correlation with them.
Eval speed (MFFU Builder, docs/ACCOUNT_RULES.md): 25K +$1,500 target, $1,000 EOD trailing (open losses count, floor stops at +$100);
50K +$3,000, $2,000. Owner-approved eval size: risk = 0.4 x room (balance - floor) per trade; micros = floor(risk / (risk_pts x 2
+ 2.90)); 0 micros = no trade. A start on every session of the span; pass % / fail % within 10 and 30 trading days, median days to pass.

## Multiple testing and the bar (frozen)
Placebo: the same signals with coin-flip directions (stop and target mirrored at the same distances), 1,000 seeds; p = share of seeds
with total per-micro net (all spans) >= the rule's. Holm over the 7 rules.
SURVIVOR only if: per-micro net > 0 AND PF >= 1.15 in EACH of the 3 spans, >= 10 trades in each 2026 half, AND Holm p < 0.05.
Everything else = REJECTED (an in-sample-only or one-span win is a rejection). A survivor gets a paper lane module (OFF by default,
with tests) and a $/month estimate at eval size. No variant is added or changed after the first run; any later idea is a new
pre-registration.
