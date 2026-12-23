# d-playbook PREREG: NQ setup x context map (night 12-23, lane d-playbook)

Written and committed BEFORE any run. Research only: no engine/, no live_model*.json, no orders.

## Data
- NQ 5m back-adjusted (data/NQ_5m.csv via tools/quant/harness.py), 2021-10-18 .. 2026-12-22. ES 5m (from 2025-04-14 only).
- VIX_1d, GEX_1d (prior-day values only), data/news/events.csv (impact == "high").
- Simulator: `harness.simulate` (5m bars, 1 tick slip per fill, $1.90 round trip per micro, stop checked before target,
  never across a roll seam). Flat 15:55 ET (eod_mod 955). One trade per setup per day per side (first trigger).
- Periods: **A = 2021-10-18 .. 2025-12-31**, **B = 2026-01-01 .. 2026-12-22**. Reported separately, never pooled for a verdict.

## Shared definitions (all known before the entry bar)
- RTH = 09:30-16:00 ET. PDH/PDL/PDC = prior trading day RTH high/low/close. ONH/ONL = this trading day's 18:00-09:30 high/low.
- ADR20 = mean of the prior 20 RTH ranges. ONR20 = mean of the prior 20 overnight ranges.
- VWAP = RTH session VWAP from 09:30 (typical price x volume, cumulative), value at the close of the signal bar.
- IB = 09:30-10:30 high/low. EMA9/EMA20 = EMAs of 5m closes on the continuous series.
- Entry = market at the open of the bar after the signal bar (unless a limit is stated). Exit = stop, target or 15:55.
- **Target = 2R for every setup** (one target, no tuning). Stop = 1 tick beyond the stated extreme. Entries 09:35-15:00 unless stated.

## Setups (8 families, 9 setups; both sides, mirror for shorts)
1. **SWEEP** liquidity sweep + reclaim of PDH/ONH (short) or PDL/ONL (long): a 5m bar's high trades >= 1 tick above the level and
   the SAME bar closes back below it (wick only, no close beyond). Level must be untouched since 09:30 and RTH open must be inside it.
   Stop 1 tick beyond the bar's extreme. Window 09:35-15:00.
2. **RETEST** break-and-retest of PDH/ONH (long) / PDL/ONL (short): a 5m close beyond the level, then a buy limit AT the level,
   live 12 bars. Stop = level - max(level - breakout-bar low, 0.05 x ADR20) - 1 tick.
3. **VWAP_RECLAIM**: after >= 6 consecutive closes below VWAP, a close above VWAP -> long (mirror short). Stop 1 tick beyond the
   extreme of the below-VWAP run. Window 10:00-15:00.
4. **VWAP_REJECT**: after >= 6 consecutive closes below VWAP, a bar with high >= VWAP that closes below VWAP -> short
   (trend continuation; mirror long). Stop 1 tick above that bar's high (but at least 0.05 x ADR20 away). Window 10:00-15:00.
5. **IB_EXT** initial-balance extension: first 5m close above IBH (long) / below IBL (short) 10:30-15:00. Stop = IB midpoint.
6. **OPEN_DRIVE**: 09:30-09:45 (3 bars) move from the RTH open >= 0.15 x ADR20 and price never traded > 1 tick back through the
   open -> with the move at 09:45. Stop 1 tick beyond the 09:30-09:45 opposite extreme.
7. **OPEN_FADE** gap fade: |RTH open - PDC| >= 0.10 x ADR20 and the first 5m bar closes back toward PDC (gap up: close < open)
   -> fade at 09:35. Stop 1 tick beyond the first bar's extreme.
8. **FAILED_AUCTION** at the overnight extreme: a 5m CLOSE beyond ONH (or ONL) 09:35-12:00 (acceptance attempt), then within the
   next 6 bars a close back inside the overnight range -> fade. Stop 1 tick beyond the extreme made since the first close beyond.
9. **EMA_PULLBACK** trend-day pullback: 10:30-14:30, trend up = EMA9 > EMA20, close > VWAP and the day's high already > IBH;
   a bar with low <= EMA20 and close > EMA20 -> long. Stop 1 tick below that bar's low (min 0.05 x ADR20). Mirror short.

## Contexts (each one alone, not crossed; bins fixed here)
- **daytype** forecast (Dalton open location): RTH open outside [PDL, PDH] = `imbalance`, inside = `balance`.
- **onr** overnight range / ONR20: `low` < 0.75, `mid`, `high` > 1.25.
- **gap** |open - PDC| / ADR20: `small` < 0.10, `med` 0.10-0.30, `large` > 0.30.
- **gapdir** trade side vs gap direction: `with`, `against`, `none` (gap < 0.10 x ADR20).
- **vix** prior close: `<15`, `15-20`, `20-25`, `>25`. **vixchg** prior day % change: `down` < -5%, `flat`, `up` > +5%.
- **gex** prior-day GEX sign: `pos` / `neg`.
- **news**: a high-impact event in data/news/events.csv on that date: `news` / `quiet`.
- **tod** entry time: `0930-1030`, `1030-1200`, `1200-1400`, `1400-1500`.
- **pdtype** prior day: `inside` (H < its prior H and L > its prior L), `trend` (|C-O| >= 0.6 x range), else `normal`.
- **es** ES move from its 09:30 open to the signal bar close, in the trade's direction: `with` / `against` (ES data from
  2025-04-14 only, so period A here = Apr-Dec 2025; said in the report).
- Plus `all` (the setup with no filter).

## Metrics per cell (setup x context bin), per period
trades, win %, avg R, PF, $ at 1 MNQ (simulator, costs in), $ at $250 risk (qty = floor(250 / (stop pts x $2)), 1..40 micros,
$1.90 per micro), trades/week.

## Verdict rules (fixed)
- Minimum trades: **>= 30 in period A and >= 20 in period B**, else "too few".
- **GOOD in both**: avg R > 0 and PF >= 1.15 in A and in B. **BAD in both** ("never trade this"): avg R < 0 and PF < 0.87 in A and B.
- Multiple testing: per cell p = max(p_A, p_B), p = one-sided t-test of mean R (> 0 for good, < 0 for bad): an
  intersection-union test (both periods must show it). **Benjamini-Hochberg FDR at q = 0.10** over ALL eligible cells (each
  direction its own family); Holm at 0.05 reported as the strict line. A cell that is GOOD in both but fails BH = "candidate",
  passes BH = "confirmed". Cells overlap (same trades in several contexts): BH is valid under positive dependence (PRDS).
- Ranking for best/worst 10: by the smaller of the two periods' avg R (worst: the larger), eligible cells only.
- No parameter search: every number above is fixed. Anything changed after the first run goes in an ADDENDUM with its reason.

## Prior work reused (not redone)
research/foundry (auction OD / IBN / IBW, ict S8/S9 turtle soup, s-vwap, orb) tested several of these as stand-alone strategies:
all failed the gauntlet. This lane asks a different question (WHERE each setup works); the playbook cites those results.

## ADDENDUM A (after the first run, before any change to anything else)
First run: OPEN_DRIVE fired 10 times in 5 years (5 in A, 5 in B): "never more than 1 tick back through the open" on 5m bars is
almost never true. Kept as written (reported as "too few"), and ONE extra setup is added, in the same BH family:
**OPEN_DRIVE_A**: 09:30-09:45 move from the RTH open >= 0.10 x ADR20 and the 09:30-09:45 opposite extreme no more than
0.05 x ADR20 through the open -> with the move at 09:45, stop 1 tick beyond that opposite extreme, target 2R.
(Same tolerance idea as research/foundry/auction OD.) Nothing else changed.
