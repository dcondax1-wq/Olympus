# ATLAS MACD member: breakeven / profit lock - pre-registered 2026-11-30 BEFORE any number was computed
Research only, paper. Owner's question after the Nov 30 trade (MACD SHORT 02:10 ET @27,127, stop 27,166.75, ran to ~+6R
by 08:45, reversed, full stop 12:54): should macd_sweep move its stop to breakeven / lock profit once well in profit?

Expected verdict: NO (TESTED_AND_REJECTED 2026-10-31: "every ATLAS exit / trail loses in 2026"; LIT BE / trail families
also lost). But no record of a BE rule on macd_sweep alone, so it is tested once here.

## Trades
- macd_sweep exactly as `second_model.json` today: gen {tf 5, osc line, lv all}, sim {mkt, vix target, be null, tc true},
  flt {depth 0.5, reg none, kz lon_ny, maxpd 1}; signals `tools/second_md.md_cands`, one position + 1 a day `greedy`.
- Data: `data/NQ_5m.csv` (TradingView CME NQ1!) 2021-10..2026-11-27, true 1m (`data/NQ_1m.csv` via engine.lit.bars_1m)
  as the execution path where clean (2026), 5m elsewhere. No Nov 30 bars in data/ yet (ends Nov 27).
- Exit mechanism = `tools/second_md.sim_one` (the same simulator engine/second.py runs live); the variants run a research
  copy with only the stop-move rule added (checked: the copy with no rule == sim_one on every candidate). V1 is the existing
  `sim.be` config switch (BE + offset at +1R), same idea as ema_lon_vix's exit {be 1.0, beo 1.25}. As in sim_one, a stop
  move triggered inside a bar applies from the next bar (never the same bar).

## Variants (6, no more)
- V0 baseline: no BE (live today).
- V1 BE+1.25 pts at +1R (= sim.be 1.25, ema_lon_vix's rule).
- V2 BE+1.25 at +1.5R.
- V3 BE+1.25 at +2R.
- V4 BE+1.25 at +3R.
- V5 lock +1R (stop to entry +1R) once +3R.
- V6 reversal: once the trade has been >= +2R, the first 5m CLOSE back through the 5m EMA 20 against the trade
  (short: close above the EMA; long: below) moves the stop to BE+1.25 (closed 5m bars only, EMA of closed 5m closes).

## Costs (engine/costs.py, ATLAS): $1.90 a micro round trip, entry 12 ticks worse than the model, stop / BE / cut / flat
exits 10 ticks worse (targets are limits: no extra). Applied the same way to every variant.

## Spans: pick = 2026 Jan-Jun; checks = 2026 Jul 1 - Nov 27 and 2021-11 - 2025-12.

## Sizing / reports (per variant, per span)
1. MACD alone at $500 risk a trade (the member's config usd, q_usd): trades/week, win %, PF, net $, $/month, max DD $.
2. ATLAS 25K sizing: tools/atlas.score with MACD alone (engine/account_b need size on the Builder 25K, the funded safe rule;
   no LIT interplay: MACD alone): 2-week pass / fail %, median sessions to pass, funded paid in 3 months, path $/month.
3. Builder 50K eval at $500 a trade (target $3,000, MLL $2,000 EOD trail locked at +$100, $1,000 day loss), MACD alone:
   pass / fail % within 40 sessions from every start.
4. The Nov 30 trade under each variant (from the owner's prices; no bars in data/ yet).

## Statistics: per variant, daily $ difference vs V0 (sessions of the two check spans pooled), one-sided paired sign-flip
permutation test (10,000, seed 7); Holm across the 6 variants at 0.05.

## PASS rule (all needed)
- net $ (sizing 1) better than V0 in Jan-Jun AND Jul-Nov 2026, and 2021-25 not lower;
- trades within +/-10% of V0 in every span;
- Holm-adjusted p < 0.05;
- 25K 2-week fail % (sizing 2) not higher than V0 by > 2 points in any span.
PASS -> a yes/no card for the owner (live change is his call). Otherwise a dated line in docs/TESTED_AND_REJECTED.md.
