# NQ Market Atlas: pre-registration (day-1222-discretion-atlas, written 2026-12-22 BEFORE any number was computed)

Research only. Trading is OFF (owner 12-22). Nothing here changes a bot, engine file or live_model file.
Goal: the facts a discretionary NQ trader reads, measured on ~5 years, keeping ONLY facts that are stable in two separate periods.
Not a strategy. A tradeable-looking fact goes on a "candidates for a proper test" list (max 5), never adopted.

Already rejected in this repo (not redone): day-type classifier + playbook routing (2026-11-26), Market Profile setup rules
(day-1215-amt), VIX1D/VIX direction (study1221: overnight only). Here we only DESCRIBE the market.

## Data and conventions
- NQ: `data/NQ_5m.csv` (TradingView NQ1! back-adjusted; after 2026-10-16 the PC's MNQ chart), unix time = 5m BAR OPEN,
  converted to America/New_York. Session = CME day 18:00 -> 17:00 ET, dated by the day it closes (`research/structure/bars.py`).
  Weekends dropped. A session is used only if it has >= 75 of the 78 RTH bars (no half days) and >= 150 bars overall.
- RTH = bars opening 09:30..15:55. Overnight (ON) = 18:00..09:25. London = 02:00..07:55. Asia = 18:00..01:55.
  Initial balance (IB) = 09:30..10:25 (first hour). First 30 min = 09:30..09:55.
- Points are back-adjusted (fine for ranges and for levels inside the same contract stretch). Round 100s and % of price use the
  TRUE (unadjusted) price via `tools/quant/true_levels.offsets` + `data/NQ_rolls.json`.
- ES: `data/ES_5m.csv`, only from 2025-04-14 (no ES before) -> the NQ-vs-ES area uses its OWN split (below).
- Vol: `data/VIX_1d.csv`, `data/VXN_1d.csv`, `data/CBOE_vol_1d.csv` (vix9d, vix3m, vix1d from 2022-05). Always the last close
  STRICTLY BEFORE the session date (known at 09:30).
- Events: `research/quant/events/calendar_verified.csv` (use == True), kinds cpi / nfp / fomc (ppi kept only to exclude it from
  "normal"). Normal day = none of cpi, nfp, fomc, ppi. Earnings history starts 2023-12 -> not used.
- ADR20 = mean of the prior 20 sessions' RTH range (high - low), known at 09:30. Moves are reported in points AND in ADR20 units;
  stability of size facts is judged on the ADR-unit (or %) version, since NQ doubled in price over the period.

## Split
- LEARN 2021-10-18 .. 2024-12-31, CHECK 2025-01-01 .. latest (2026-12-18).
- NQ vs ES only: E-LEARN 2025-04-14 .. 2025-12-31, E-CHECK 2026-01-01 .. latest (declared deviation: no older ES data).

## Conditions used everywhere (all known at the time stated)
- gap (09:30): gap = RTH open - prior RTH close. up if gap > +0.10 x ADR20, down if < -0.10 x ADR20, else flat.
  Also: open_out = RTH open above prior-day RTH high (out_up) / below prior-day RTH low (out_dn) / inside.
- VIX regime (09:30): prior VIX close vs the terciles of the previous 252 VIX closes (needs >= 120; earlier days get no
  regime and are left out of regime facts): low / mid / high.
- open type (known 10:00), from the first 30 min (R30 = high30 - low30, o = 09:30 open, c30 = 09:55 close):
  1. drive up: o - low30 <= 0.10 R30 and c30 >= low30 + 0.75 R30 (mirror for drive down) = OD.
  2. test-drive (OTD): not OD; the opposite extreme printed in the first 15 min (09:30..09:40), excursion against the open
     > 0.10 R30, then c30 in the far 25% on the other side and beyond the open.
  3. rejection-reverse (ORR): not OD/OTD; first-15-min extreme with excursion >= 0.40 R30 away from the open, and c30 on the
     other side of the open.
  4. auction (OA): everything else.
  The open's direction = the drive / reverse direction (OA = none).
- event (09:30): cpi / nfp / fomc / any (cpi|nfp|fomc) / normal.
- ON range tercile (09:30): ON range / ADR20 vs LEARN terciles.
- big first hour (10:30): |10:25 close - 09:30 open| / ADR20 >= LEARN 75th percentile.

## Measurements (each becomes one or more facts in facts.json)
1. SIZE OF THE DAY.
   a. Model A (all days): OLS on LEARN of y = log(RTH range / true open price) on: log ON range %, |gap| / ADR20,
      log prior VIX, VIX 1-day % change, VIX9D/VIX, VXN/VIX, log prior 1-day / 5-day / 20-day RTH range %, event dummy (any).
      Model B = A + log(VIX1D/VIX) (days with VIX1D only). Same for y = full-session range (18:00-17:00) with model A features.
      Bands = prediction + LEARN residual quantiles 10/25/50/75/90. Report R2 LEARN / CHECK, R2 of the naive (log 20-day range
      only) model, and the CHECK share of days under each band. Band holds if every CHECK share is within +-5 pts of nominal.
   b. Lookups: median RTH range / ADR20 by VIX regime, ON range tercile, gap class, event kind (edge facts vs all days).
   c. In-day: IB range as % of the final RTH range (median); share of days IB broken on one side only / both / neither;
      rest-of-day range after a big first hour.
2. TIMING. 30-min bucket (13 buckets 09:30..15:30) holding the RTH high and the RTH low (share per bucket); first 30 min / first
   hour holds the RTH high or low (either / both); high made before low; London high taken out in RTH, London low taken out,
   either, both. Conditioned on gap class, VIX regime, open type.
3. LEVELS. PDH, PDL, PDC (prior RTH close), ONH, ONL, RTH open (from 09:35), VWAP (RTH-anchored, from 10:00), IBH, IBL (from
   10:30), week open (first bar of the week's Monday session at 18:00 Sunday), prior week high / low (RTH+ON), nearest round
   100 above and below the RTH open (true price). Window = level-available time .. 15:55.
   - touch: some bar's range in the window contains the level.
   - at the first touch bar i: approach d = sign(level - open of bar i) (+1 = from below); skip if 0.
     hold15 / hold30: every 5m close from bar i for 15 / 30 min is beyond the level (d*(close-level) > 0).
     reject15 / reject30: the close at the end of 15 / 30 min is back on the approach side.
   - follow-through (ADR units and points): after a hold30, max move beyond the level in direction d in the next 60 min;
     after a reject30, max move back in direction -d in the next 60 min.
   - each conditioned on gap class, open_out, open type, VIX regime.
4. OPEN TYPES: frequency of OD / OTD / ORR / OA; rest of day (10:00 -> 15:55): close in the open's direction, RTH close in
   the top/bottom 20% of the RTH range in the open's direction (trend close), range / ADR20, the 30-min high or low later broken.
5. EVENT DAYS (cpi, nfp, fomc, any) vs normal: RTH range / ADR20, timing (high/low bucket shares, first hour holds an extreme,
   for fomc the 14:00-15:00 bucket), level touch / hold30 rates for PDH / PDL / ONH / ONL.
6. TREND vs REVERSION. Lag-1 autocorrelation of consecutive non-overlapping 5 / 15 / 30 / 60-min log returns inside the same
   session block (Asia, London, NY AM 09:30-12:00, NY PM 12:00-16:00), all days and per VIX regime.
   After a big first hour: rest of day (10:30 open -> 15:55 close) in the first hour's direction (share, median ADR units).
7. NQ vs ES (E split). From 10:00, a bar where NQ prints a new RTH high while ES does not (ES high <= its RTH high so far),
   mirror for lows ("divergent new extreme"); the same against PDH / PDL (NQ trades above its PDH, ES below its PDH that bar).
   Outcome: that NQ extreme stays the RTH extreme; NQ move over the next 60 min (ADR units, toward reversal = positive).
   Base = bars where both make the new extreme together.

## Stability rule (fixed now)
- n >= 30 in each period (event-kind and ES facts: n >= 20, labelled "thin").
- BASE facts (a rate or median with no condition): stable if |LEARN - CHECK| <= max(7 pts, 20% of LEARN) for rates,
  <= 25% relative for medians / ADR-unit sizes.
- EDGE facts (a condition vs the all-days base of the same period): lift = cond - base in each period. Stable if
  same sign, |lift_LEARN| >= 3 pts (rates) / 10% relative (medians), z_LEARN >= 2 (rates: lift / sqrt(p(1-p)/n);
  medians: share of conditional days above the base median vs 50%), and lift_CHECK / lift_LEARN in [0.5, 2.0].
- Autocorrelation: |AC| >= 0.02 both, same sign, |AC|*sqrt(n) >= 2 in LEARN, ratio in [0.5, 2.0].
- Everything else: "unstable - do not use".
- Placebo (multiple-testing guard): condition labels permuted across days within each period (5 shuffles); the number of edge
  facts that pass by chance is reported next to the real count.

## Outputs
`research/discretion/atlas.py` -> `research/discretion/facts.json` (list of {id, area, condition, outcome, learn, check,
base, stable, note}); `tests/test_discretion_atlas.py` (< 30 s); `research/discretion/ATLAS.md` (plain words, stable first;
unstable list; max 5 candidates with exact rules). Costs if $ is quoted: $2.90 per micro round trip incl. 1 tick each side;
MNQ = $2 a point.
