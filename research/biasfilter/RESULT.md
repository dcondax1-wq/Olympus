# Pre-day bias filter on LIT / ATLAS / BLITZ: REJECTED (0 cards)
Pre-registered in DESIGN.md, run once (`python -X utf8 research/biasfilter/run.py`, full numbers in results.json). Stored trade books, costs in,
2021-11 .. 2026-11 (LIT 638, ATLAS 1,292, BLITZ 2,231 trades). 24 tests (4 biases x skip / 1.5x-0.5x x 3 strategies), Holm over 24.
Picked 2026 Jan-Jun, checked Jul-Nov, plus 2021-25. Eval column = Builder 50K plan for all three (only plan in the engine), day low approximated by the day's P&L, so rough.

| What | Result |
|---|---|
| Skip counter-bias trades (any bias, any strategy) | Loses money in 2026 H1 or H2 in 11 of 12 cases; BLITZ-B +$406 / +$15 but -$523 in 2021-25 |
| 1.5x with / 0.5x counter | Only 2 of 12 beat the baseline in H1, H2 AND 2021-25: BLITZ B (overnight direction) and none other |
| LIT trend-MA sizing (best raw p 0.049) | H1 +$13.7k, but H2 -$3.6k (Jul-Nov $9.1k -> $5.4k): fails the check half; Holm p 1.0 |
| BLITZ B 1.5x/0.5x | H1 +$3.3k, H2 +$1.9k, 2021-25 +$1.4k, all 3 splits better, p 0.011, Holm 0.26 (not significant). It is a momentum effect: BLITZ enters after the move, so 92% of its trades already "agree" with the overnight direction; only 184 counter trades. Eval: 2021-25 max DD -$5.5k -> -$10.0k, 2-week eval pass 0 -> 4% / fail 100 -> 96%: no safer. BLITZ is 8 trades/wk, outside the 2-4 band anyway. Paper watch only. |
| Cards for the owner | **0** (1.2 would pass by luck at 24 tries) |

Plain verdict: a simple pre-9:30 bias does not make LIT, ATLAS or BLITZ better. Counter-bias trades are as good as with-bias trades (LIT's big winners often fade the overnight move; that is what a sweep is). Skipping them throws away money in 2026. Matches the 2026-11-25 ICT lab (bias gates, 0 cards). Add to TESTED_AND_REJECTED (lead to wire).
Caveats: stored LIT book has no rows 10-15..10-25 (refresh gap); ATLAS is at the fixed $250 book rule; eval numbers approximate.
