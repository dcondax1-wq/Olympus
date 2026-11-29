# Pre-day bias filter study (pre-registered BEFORE the run, 2026-11-28)
Question: does trading WITH a simple pre-entry daily bias help LIT, ATLAS or BLITZ? Research only; no live files touched.
Books (stored, costs already in): LIT research/lab/backtest_live.json + strats_refresh/lit.json; ATLAS research/anatomy/trades_atlas.json
(fixed $250/trade) + strats_refresh/atlas.json; BLITZ research/runs/blitz_2026_backtest.json ($150) + strats_refresh/blitz.json. 2021-11..2026-11.
Bias is computed ONLY from data before the trade's entry time (NQ/ES 5m, ET clock), so it is causal for 02:00 entries too.
Definitions (+1 long / -1 short / 0 neutral):
 A trend: prior RTH-day close vs its 20-day mean of daily closes (above = +1).
 B overnight direction: price at entry vs the 18:00 ET globex open of that session (up = +1).
 C swept liquidity: since 18:00, which prior-RTH-day extreme was taken out first, before entry: low swept = +1, high swept = -1, both/neither = 0.
 D ES/NQ strength: prior RTH day, NQ return minus ES return (close/close); NQ stronger = +1, ES stronger = -1.
Variants per strategy: (a) SKIP counter-bias trades; (b) SIZE 1.5x with-bias / 0.5x counter-bias. Neutral = unchanged. 4 x 2 x 3 = 24 tests.
Judge (owner rule): pick on 2026 Jan-Jun, check on 2026 Jul-Nov (both must beat baseline in net $), plus 2021-25 must not lose; trades/week must stay 2-4 for LIT;
report n, tpw, PF, net $, $/month, max DD, 60-session eval pass/fail (builder_50k for LIT, builder_25k for ATLAS/BLITZ; day low = min(pnl,0), approximate).
Significance: paired sign-flip test on per-trade delta $ (all 2021-26), one-sided, Holm over all 24. A "yes" card needs both 2026 halves better AND 2021-25 not worse AND Holm p<0.05.
Else REJECTED. No variant is added after seeing results.
