# WAVE 1211 lane `filters-levels`: support / resistance family on LIT + ATLAS, PRE-REGISTERED

PAPER RESEARCH ONLY. Nothing live changes (no live_model*.json, engine/, sizing). Written and COMMITTED before any
number of these variants is computed. 23 tests total (LIT 11, ATLAS 12). No other variants, thresholds or levels are tried.

## Prior tests read first (docs/TESTED_AND_REJECTED.md) and what is different here
- edge-context 2026-12-02 L-R1/L-R2/A-R1/A-R2 "skip / x0.5 when room < target": room there = session extreme +/- ATR14
  (a volatility yardstick). NEW: room here = distance to REAL price levels (PDH/PDL, PW, EQ, sessions, ON, VWAP, 100s,
  prior-day value area) in R of the trade, and the test is "a level within 1-2R AHEAD" (trading INTO a level), not target reach.
- setup_grade (7 warnings incl. "PD / ON / 18:00 VWAP / 100-pt within 0.5R toward the target") was tested only as a COUNT
  grade (A/B/C). NEW: each level family alone, at 1R, as an engine reject (the day stays free for a later setup).
- DOL targets 2026-12-01 (50 variants, 0 pass) and DOL engine (60, 0 pass): target AT the first pool >= 1/1.5R, which cut the
  5-8R days. NEW (only 2 target variants, expected to fail like the DOL rounds; kept because the owner named it): the band target
  is kept and only CUT SHORT, 2 ticks in FRONT of a strong level lying between 2R (3R) and the band target; never extended.
- Break-and-retest: no prior LIT/ATLAS filter of "do not fade an accepted break" found. NEW.
- Level-backed (ATLAS only): no prior test found. LIT sweeps a level by construction, so it is not run on LIT.

## Trades (base = the live strategies, unchanged)
- LIT: research/aegis/regime harness = tools/lit_final.run(live_model.json "lit") re-walked by the identity-checked replay
  research/dol-targets-2026-12-01/lit_run.py (0 mismatches required); 2026 1m CISD entries, 2021-25 5m-only.
  Costs: lit_run.costed (+1 tick entry, +1 tick each non-target exit, +$0.50/micro); stress +1 tick each side.
  Size: LIT size rule (tools/lit_edge.lit_size).
- ATLAS: the 3 live members (EMA London pullback, MACD at a sweep, NY level reclaim) from the identity-checked replays of
  research/dol-targets-2026-12-01/atlas_run.py, $500 risk a trade. Costs BOTH: (a) backtest model (engine/costs.py: +11 ticks
  entry, +9 ticks on market/stop exits); (b) measured +4.9 ticks a entry (AEGIS_SUMMARY item 4) with the same exit cost.

## Decision time, no look-ahead
LIT: the close of the 5m CISD trigger bar (when the live bot places its limit); planned entry ep, stop, risk = as
research/aegis/regime/run_regime.sig(). ATLAS: entry_t, the trade's entry / stop. Only 5m bars of data/NQ_5m.csv whose
close <= decision time are used. "Ahead" = beyond the planned entry in the trade's direction by >= 1 tick.

## Level families (levels.py)
- TIER1: PDH/PDL, PWH/PWL, equal highs/lows (dol.pools tier 1, unswept, ahead).
- SESS: Asia / London / NY / today's 09:30-10:00 OR high/low (dol.pools tier 2 kinds, unswept, ahead) + ONH/ONL = high/low
  of the current trading day from 18:00 to min(09:30, decision time).
- VWAP: 18:00-anchored session VWAP of the current trading day (5m typical price x volume) at decision time.
- R100: multiples of 100 in the real contract price (roll offset as dol.roll_off).
- VA: prior trading day RTH (09:30-16:00) value area: 5m volume at the bar's typical price in 2-pt bins, POC bin, grow to
  70% of volume adding the larger neighbour side each step; VAH / VAL = outer bin edges.
- UNION = TIER1 + SESS + VWAP + R100 + VA. Distances in R of the trade = (level - ep) * dir / risk.

## The 23 variants (V-number, LIT y/n, ATLAS y/n)
- V01 skip when a TIER1 level is ahead within 1.0R (LIT, ATLAS)
- V02 skip when a TIER1 level is ahead within 2.0R (LIT, ATLAS)
- V03 skip when a SESS level is ahead within 1.0R (LIT, ATLAS)
- V04 skip when VWAP is ahead within 1.0R (LIT, ATLAS)
- V05 skip when a R100 level is ahead within 0.5R (LIT, ATLAS)
- V06 skip when VAH or VAL is ahead within 1.0R (LIT, ATLAS)
- V07 skip when any UNION level is ahead within 1.0R (room_to_next_level_R < 1) (LIT, ATLAS)
- V08 x0.5 size (not skip) under the V07 condition (LIT, ATLAS)
- V09 break-and-retest AGAINST: skip a short when, in the 24 closed 5m bars before the decision, some level L in
  {PDH, PWH, ONH (only at/after 09:30)} had a 5m close > L + 1 tick, a LATER bar traded to <= L + 1 tick and closed > L
  (the retest held), and the last closed bar closes > L (still accepted). Mirror for longs with PDL / PWL / ONL. (LIT, ATLAS)
- V10 target cut: if a TIER1 level lies ahead between 2.0R and the trade's own target, target = that level - 2 ticks
  (nearest such level). Otherwise unchanged. Never extended. (LIT, ATLAS)
- V11 target cut, UNION levels between 3.0R and the trade's target, level - 2 ticks. (LIT, ATLAS)
- V12 level-backed (ATLAS only): skip when no UNION level lies between the stop and the entry (no level behind the trade).

## How a skip is applied
LIT, primary = Mode A (engine reject: the setup goes into skip_keys, the day stays free, iterated to a fixed point, as
research/aegis/regime). Mode B (pure removal) reported. V08 uses size m = 0.5 in lit_size. ATLAS: removal (members are
independent books; x0.5 for V08).

## Splits, picking, passing (all fixed now)
- LIT: pick on H1 = 2026-01-01..06-30. Check on Jul-Oct 2026 and the extra forward Nov 1-Dec 3 2026, and 2021-25 (5m).
- ATLAS: H1 2026 and H2 2026-07-01..data end, and 2021-25.
- PICKED iff H1 net $ > base AND H1 PF >= base.
- PASS iff PICKED AND (LIT) Jul-Oct net > base AND Jul-Dec 3 net > base, (ATLAS) H2 net > base under BOTH cost models,
  AND stress-cost H2 net > base, AND 2021-25 net >= base, AND (LIT) 2-4 trades/week in H1 and H2, AND eval 2-week pass %
  (harness 50K for LIT / 25K combined for ATLAS) not lower by > 2 points in H1 and H2, AND Holm-adjusted permutation p < 0.05
  over all 23 tests (sign-flip on per-day $ differences vs base, days = H2 + 2021-25, 10,000 draws, seed 7).
  Anything that wins only in H1 is a REJECTION.
- Eval speed reported for every variant with one simple uniform sim (eval.py): every session in a split is a start;
  25K = +$1,500 target / $1,000 EOD trailing at $250 risk a trade, 50K = +$3,000 / $2,000 at $500 a trade (trade $ = R x risk,
  costs in R); median trading days to pass, pass % and fail % within 10 and 30 trading days (EOD balances only).
  Size used: micros MNQ $2/pt.

## Outputs
RESULT.md (top 6 lines plain verdict with $), results.json, summary.json, features.csv.gz (per-trade dist_{pdh,pdl,onh,onl,
wkh,wkl,vwap,round100}_R and room_to_next_level_R with the shared column names; backtest-derived, no raw prices).
