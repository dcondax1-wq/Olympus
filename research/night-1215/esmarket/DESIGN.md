# ES as a second market for the SAME rules: pre-registration (night 2026-12-15)

Written and committed BEFORE any run. Paper research only. No engine, live_model*.json or live config edited.

## Already tested, NOT repeated
- E3 (2026-11-13, `research/writeups/es-and-sessions-2026-11-13.md`): live LIT and the three ATLAS members unchanged on ES1!
  as MES (points x 0.28, BE 0.75 ES pts), **each on its own** MFFU eval, data to 2026-10-16. Both rejected.
- lit-more-setups (2026-11): NQ LIT + ES LIT on the same 50K (1 per market a day / 1 a day first fill): rejected.
- multimarket-2026-11-30: ATLAS members on ES at k 0.28/0.40/0.60, $250 a trade: rejected.

## What is new here (the part nobody tested)
1. **Refresh with 7 more weeks of data** (Oct 17 - Dec 3 2026), same code paths as E3 (tools/e3_es_sessions.py,
   tools/lit_more.py), sessions extended to the last NQ day. No setting changes.
2. **Signal overlap, not just daily P&L correlation:** for NQ LIT vs ES LIT, NQ ATLAS vs ES ATLAS, NQ LIT vs ES ATLAS:
   days both trade, % of those with the same direction, entries within 60 minutes of each other, both-lose days.
3. **ATLAS NQ + ES on the same 25K** (never tested; only LIT was combined before):
   - C2 one ATLAS book over both markets: one position at a time, max 2 trades a day in total (ES members join as extra members)
   - C3 one position per market, max 2 a day per market (ES adds up to 2 trades a day)
4. C1 = NQ LIT + ES LIT, 1 per market a day, on the 50K: a REFRESH of the lit-more-setups row (reference only, not a new test).

## Fixed settings (no tuning)
k = 0.28 (E3), BE 0.75 ES pts, LIT size rule on the 50K with live two_week eval sizing, ATLAS $500 a trade on the 25K with the
account-B preset. Costs: $1.90 a micro round trip, 1 tick slippage (MES tick $1.25), MES = $5/pt converted to MNQ-equivalent.
Stress: +1 extra tick per side on both markets.

## Spans
2026 H1 (Jan-Jun), 2026 H2 (Jul 1 - Dec 3), 2025 Apr 14 - Dec 31 (ES starts 2025-04-14: there is NO ES 2021-24, so the
2021-25 check can only be 2025 Apr-Dec; said plainly in the result).

## Pass bar (per combo, vs the NQ-only account), all must hold
- net $ higher in H1, H2 AND 2025 Apr-Dec (costs in, and still higher under the +1 tick stress in 2026)
- max drawdown $ not worse than NQ-only by more than 10% in any span
- 2-week eval fail % not higher in any span, pass % not lower in both 2026 halves
- trades/week within 2-4 for LIT combos (ATLAS combos: reported, owner's 2-4 rule noted)
3 tests (C1 is a refresh, C2, C3): any pass = an owner yes/no card, never switched on by us.
