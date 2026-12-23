# Morning plan (d-read): pre-registration — written 2026-12-23 BEFORE any number was computed

Research only. Trading is OFF. Nothing here edits engine/, live_model*.json, server.py or any bot. Written beside the
existing reads (tools/hubs/dayplan_model.py = the dayplan hub, research/discretion/ATLAS.md); their outputs are untouched.

Goal: the pro-desk morning plan (bias, key levels, if-then scenarios, A+ trade, stand-aside) as a FIXED procedure that uses
only what is known at **09:15 ET**, run walk-forward on every session 2021-10 -> 2026-12, graded against base rates.

## Data (frozen)
- NQ `data/NQ_5m.csv` (unix = 5m bar OPEN, -> America/New_York). Session = 18:00 -> 17:00, dated by its close day.
  A day is graded only if it has >= 75 of 78 RTH bars (09:30..15:55) and >= 150 bars between 18:00 and the 09:15 cut.
- Known at 09:15 = bars whose CLOSE is <= 09:15 (last bar opens 09:10). px = close of that bar.
- ES `data/ES_5m.csv` (from 2025-04-14 only). VIX `data/VIX_1d.csv`, VXN `data/VXN_1d.csv`, GEX `data/GEX_1d.csv`:
  always the last value STRICTLY BEFORE the session date. Events: `research/quant/events/calendar_verified.csv`, use==True,
  kinds cpi/nfp/fomc/ppi (calendar ends 2026-12-15; later days count as no event).
- ADR = mean RTH range (high-low) of the prior 20 graded-or-half days' full RTH sessions (need >= 15).

## Pre-09:15 conditions (each a small category; all tercile cut points use ONLY the prior 252 days, need >= 60)
1. gap: (px - prior RTH close)/ADR: up > +0.10, down < -0.10, else flat.
2. loc: px above prior RTH high / below prior RTH low / inside.
3. onpos: px in the overnight (18:00..09:15) range: top third / middle / bottom third.
4. onsize: overnight range / ADR tercile (small / mid / big).
5. ptype: prior day type = close location in its RTH range (top third / mid / bottom third).
6. prng: prior RTH range / ADR tercile.
7. vix: prior VIX close tercile. 8. vxn_vix: prior VXN/VIX ratio tercile. 9. vixchg: prior-day VIX % change tercile.
10. gex: prior GEX tercile. 11. event: fomc / cpi-nfp-ppi / none (today). 12. dow: Mon / Tue-Thu / Fri.
13. es_lead (2025-04-14+ only, else "na"): NQ minus ES % change from 18:00 open to 09:15: tercile (NQ weak / even / strong).

## Prediction rule (identical for every piece; no fitting beyond counting)
For day D, using ONLY days with a finished outcome strictly before D (expanding window, first 60 days are warm-up):
- base rate b = frequency of the outcome on all prior days (multi-class: vector).
- one condition c: p_c = (n_c * f_c + K * b) / (n_c + K), K = 30 (shrink toward base).
- composite "full plan" = b + sum over the piece's listed conditions of (p_c - b), clipped to [0.02, 0.98]
  (multi-class: clipped at 0.01 then renormalised). This is "stacking reasons" the way a desk does.

## Plan pieces and outcomes (RTH 09:30..16:00)
- BIAS: y = RTH close > RTH 09:30 open. Conditions: all 13. Call = up if p >= 0.5. Graded: hit %, Brier vs b.
- SCENARIO (4 classes, exhaustive): A "up-break" = overnight high taken in RTH, low not; B "down-break" = mirror;
  C "both sides" ; D "inside" = neither. Conditions: all 13. Graded: top scenario happened %, multi-class Brier vs b.
- LEVELS: PDH, PDL, PDC (prior RTH high/low/close), ONH, ONL (overnight to 09:15). Only levels not yet traded through between
  the 09:15 px and the level (i.e. on the far side of px). TOUCH y = RTH high >= level (above) / low <= level (below).
  Conditions: level kind x gap (fixed cell), dist (|level-px|/ADR: <0.25 / 0.25-0.6 / >0.6), plus all 13.
  REACTION (touched levels only): from the first touch, REJECT if price comes back 0.15 ADR to the side it came from before
  trading 0.10 ADR through the level; BREAK if the reverse; same bar = BREAK (conservative); neither by 16:00 = unresolved,
  dropped. Conditions: level kind, kind x gap, vix, onsize, gex, event. Graded: hit % (call reject if p >= 0.5), Brier vs b.
- RANGE: RTH range / ADR quartile band [p25, p75] of prior days' ratio (walk-forward), conditions onsize, vix, event via the
  same shrink on the median: band = prior-day p25/p75 * (shrunk median_c / median). Graded: coverage (target 50%).

## Grading periods
P1 = 2021-10 .. 2025-12-31 (after warm-up). P2 = 2026-01-01 .. last finished day. Brier skill = 1 - Brier/Brier_base.
Significance: paired one-sided t-test on per-day (Brier_base - Brier).
**A part carries information (KEPT)** if Brier skill > 0 with p < 0.05 in P1 AND skill > 0 in P2. Everything else = noise.
The lean template = the composite of KEPT conditions only (P2 confirmation is not fully out-of-sample, since P2 sign was
part of the keep rule; this is declared).

## A+ day (fixed before looking)
Candidate trade each day: the far-side level (from LEVELS) with the highest full-plan touch probability, distance
0.10..0.35 ADR from the 09:30 open (re-checked at 09:30, level not already touched at the open).
Entry 09:30 open toward it; target = level; stop = same distance on the other side (1R = distance); exit 15:55 close if
neither; stop and target in the same 5m bar = loss. Cost 1.0 NQ point per round trip. $ per MNQ = points x $2.
**A+ day = that trade's touch probability >= 0.75 AND no stand-aside flag.**
Stand-aside flags (pre-registered): FOMC day; overnight range > 1.0 ADR (already spent); prior-day VIX change > +15%.
Graded: A+ win rate, avg R, PF, $/MNQ per trade, trades/week, both periods; also flagged days vs not (does standing aside help).

## Comparison with the existing read
The dayplan hub (09:25 cut, knows 10 min more) walk-forward forecasts for ONH/ONL/PDH/PDL taken and gap fill are recomputed
with its own code (import only) and Brier-compared on the same days. Mine replaces nothing unless better on BOTH periods,
and then only beside it.
