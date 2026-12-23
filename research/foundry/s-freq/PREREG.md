# s-freq PREREG (foundry wave 5, lane s-freq, 12-23). Written and committed BEFORE any run of this lane.

Research only. Nothing here changes a bot, a model file, a config or an account. A CG-1 pass = forward-paper candidate only.

## Why
CG-1 power: a real PF 1.2 edge passes only 11-28% of the time at 1-3 trades a week, ~62% at ~10 a week (s-gatecheck power.json).
This lane builds an intraday NQ family at 5-10 trades a week (the combined book) from d-playbook's leans, each with the
management its practitioners use. Checked first: TESTED_AND_REJECTED has IB breakout/extension unfiltered, s-ibext (IB in gap
direction, 10:30-15:00 cutoff = CG-1 PASS, 1.7/wk), auction Open-Drive unfiltered, s-overnight O5 drive vs fade after a LARGE
overnight move, regime-trend IBX/ODR with VIX/GEX gates (2024+), factory midday_range_break (11:30 range, not the IB). None of the
rules below (or the book) was tested on 2021-25 + 2026 with these filters. Not a re-run.

## Source of the setups (fixed, not re-fit)
d-playbook (`research/discretion/d-playbook/run.py`, PREREG 4287fdea + addendum A): IB_EXT, OPEN_DRIVE_A, EMA_PULLBACK and the
context bins exactly as its `tag()` defines them: onr = overnight range / prior-20-day mean (low < 0.75, mid 0.75-1.25,
high > 1.25); vixchg = prior day VIX % change (down < -5%, up > +5%); news = date with an impact == high row in
data/news/events.csv; gap = (RTH open - prior RTH close) / ADR20.

## Common rules (decided now)
- Data: data/NQ_5m.csv via tools/quant/harness.py (back-adjusted, roll seams respected), 2021-10-18 .. 2026-12-22.
- **No trade on high-impact news days, every rule** (d-playbook "never trade" list: every trend-following setup on news days is
  PF 0.62-0.81 in both periods). s-ibext already does this.
- Signal on a 5m bar close; entry = market at the next bar's open (no stop entries in this lane, so the "+1 tick in fast bars"
  stop-entry cost never applies). One trade per rule per side per day as d-playbook. Flat 15:55 ET.
- Costs: harness ($1.90 per micro round trip + 1 tick slippage on every fill, gaps through the stop fill at the open, stop before
  target inside one bar).
- R for sizing = |signal close - stop|.

## The rules (5 single rules x 2 management variants + 2 books = 12 strategies)
Each rule has management **A** = d-playbook's own (stop as the setup defines it, one target at 2R from the signal close, flat
15:55) and management **B** = a practitioner variant, cited.

1. **R1 IBGAP-ALL: IB break in the gap's direction, any time of day.** s-ibext's rule (gap >= 0.10 ADR20, longs on gap up,
   shorts on gap down, IB = 09:30-10:30 high/low, first 5m close beyond the IB in the gap's direction) WITHOUT the 15:00 cutoff:
   signal bars from 10:30 up to the bar starting 15:45 (entry no later than 15:50).
   - A: stop = IB mid, target 2R (s-ibext / d-playbook).
   - B: stop = 1 tick beyond the opposite IB extreme, no target, exit at 15:55 (Crabel, "Day Trading with Short Term Price
     Patterns and Opening Range Breakout", 1990: stop at the other side of the opening range, exit on the close; Dalton,
     "Mind Over Markets": range extension in the direction of initiative = hold for the day's range).
   - Neighbours (CG-1 rule 5, sensitivity only): gap threshold 0.05 and 0.15.
2. **R2 IBMID: midday IB break.** d-playbook IB_EXT (both sides, first close beyond the IB per side, signal bars 10:30-15:00)
   kept only when the entry time is 12:00-13:59 ET (the playbook's `tod = 1200-1400` bin). No gap filter.
   - A: IB mid stop, 2R.  B: opposite IB extreme + 1 tick, exit 15:55 (Crabel / Dalton as R1).
   - Neighbours: entry window 11:30-13:59 and 12:00-14:29.
3. **R3 ODNORM: opening drive only after a normal overnight range.** d-playbook OPEN_DRIVE_A (09:30-09:45 move >= 0.10 ADR20
   with no pullback past the open of more than 0.05 ADR20; stop 1 tick beyond the drive's extreme) only when onr = mid
   (0.75-1.25).
   - A: target 2R.  B: same stop, no target, hold to 15:55 (Dalton, "Mind Over Markets": the open-drive is the most confident
     open, go with it and hold; stop under the drive's low).
   - Neighbours: onr band 0.65-1.35 and 0.85-1.15.
4. **R4 EMABIG: trend-day EMA20 pullback only after a big overnight range.** d-playbook EMA_PULLBACK (EMA9 > EMA20, close above
   VWAP, day already above the IB high, bar touches the EMA20 and closes back above; mirror for shorts; signal bars 10:30-14:30;
   stop 1 tick beyond min(bar low, close - 0.05 ADR20)) only when onr = high (> 1.25).
   - A: target 2R.  B: same stop, target = the day's extreme so far (high before the signal bar for longs, low for shorts) =
     Raschke & Connors, "Street Smarts" (1995) "Holy Grail": pullback to the 20 EMA in a trend, exit at a retest of the prior
     swing extreme. If that target is less than 1 tick beyond the signal close, no trade.
   - Neighbours: onr > 1.15 and onr > 1.35.
5. **R5 IBVIX: IB break after a VIX down day.** d-playbook IB_EXT (both sides, 10:30-15:00) only when prior-day VIX change < -5%.
   - A: IB mid stop, 2R.  B: opposite IB extreme + 1 tick, exit 15:55 (Crabel / Dalton).
   - Neighbours: VIX change < -3% and < -7%.
6. **BOOK-A / BOOK-B: the combined book of R1-R5**, all with management A (BOOK-A) or all with management B (BOOK-B). One
   position at a time: signals sorted by time (ties: rule order 1..5), a signal is taken only if flat (harness one_at_a_time).
   Neighbours: the book of the five rules' low neighbours, and the book of their high neighbours.

Variant count: 12 strategies x 2 sizings = **24 variants** in this lane (on top of d-playbook's 300 cells the leans came from).
CG-1 uses DSR with n=1 by definition; the count is reported, not used.

## Sizing (both reported)
- **$250 risk** (verdict sizing): micros = floor(250 / (R x $2)), min 1, max 40.
- **Fixed 1 MNQ** (tight-stop setups die at $250 because commission scales with micros). Its CG-1 is shown as its own line; a
  pass only at 1 MNQ is reported as "pass at 1 MNQ only".

## Verdict: CG-1 exactly as WAVE2_BRIEF "Gate update 2026-12-23", via research/foundry/s-gatecheck/rescore.py cg1()
(1) net > 0 in 2021-25, 2026 H1, Jul1-Oct16 and over all 2026 (FRESH shown); (2) placebo side p <= 0.05 AND time p <= 0.05
(H.placebo, 300 runs each, same simulator incl. one_at_a_time for books); (3) DSR n=1 >= 0.95 (H.deflated_sharpe on daily P&L,
zero days in, 2021-10-18..2026-12-17); (4) ES net > 0 over all ES 5m data (2025-04-14 ..), same rules on ES with ES's own
contexts; (5) both neighbours net > 0 in 2021-25; (6) best calendar month <= 40% of net (2021-10..2026-12-17). No new gate.

## Also reported (not judged)
- Reproduction of the d-playbook cells (1 MNQ, no news skip, management A) for R2-R5 and s-ibext's trade count for R1 at the
  15:00 cutoff, so the code is shown to be the playbook's.
- **1m intrabar check, 2026 only** (data/NQ_1m.csv starts 2025-12-28; 2021-25 1m is not in the repo): every strategy re-run
  through H.simulate_1m on the same signals; 2026 net 5m vs 1m shown. If 1m flips a passing strategy's 2026 net to <= 0 it is
  flagged as "5m-bar artefact" and not called a pass.
- trades/week, win %, PF, net $, $/month, max DD $, by year; correlation with live LIT / ATLAS days (H.corr_with_current).
- MFFU: research/foundry/s-prop/mffu_sim.py (via s-ibext's copy, byte-identical) with the s-prop bootstrap (5-day blocks, 4000
  paths, 60 eval days, 126 funded days, seed 7), MAIN pool 2021-10..2026-12, sizing $250 risk (B50 $500) and 1 MNQ: Builder 50K
  ($91.80), Builder 25K ($63), Rapid 25K ($97.20): pass %, median days to pass, first payout %, EV per eval.
- Holding: intraday only, flat 15:55 -> fits every MFFU account.
