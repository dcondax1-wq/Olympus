# s-atlasx RESULT: live ATLAS members in other sessions. 0 STRONG, 0 WATCH, 3 FAIL. Keep ATLAS on its live hours.

PREREG aa83511c (committed before any run). 9 variants (3 cells x main + 2 neighbours). NQ1! 5m 2021-10..2026-12-17, costs in
($1.90 a micro + 1 tick), $250 risk a trade (size follows the stop). Paper research only; nothing live changed.

**Plain words:** ATLAS's edge lives in its own hours. The exact same MACD rules in Asia lose $13k over 2021-25 and $10k in 2026;
EMA in NY morning loses in every period. EMA in Asia cannot even exist: the live EMA code only looks for setups 01:50-15:35, so
an "Asia EMA" would be a different strategy. The ES copy and the NY-afternoon copy were already rejected (3x and 12-15), not re-run.

Port proven faithful first: on the live windows my runner reproduces the stored live-member backtests (EMA 636 / 636 trades,
MACD 382 / 383).

| id | cell | trades/wk | 2021-25 net (PF) | 2026 H1 | 2026 Jul-Oct16 | fresh Oct17-Dec17 | $/month 2021-25 | max DD | placebo side / time | DSR | neighbours 2021-25 | 50K / 25K pass (40 days) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| X1 | EMA in Asia 18:00-02:00 | 0.07 | -$2,037 (0.00) | -$411 | $0 | +$1,421 (2 trades) | -$40 | -$2,038 | 0.38 / 0.13 | 0.04 | -$2,037 / $0 (0 trades) | 0% / 0% | FAIL: not portable (only the 01:50-02:00 sliver trades) |
| X2 | MACD in Asia 18:00-02:00 | 1.65 | -$12,966 (0.82) | -$5,960 (0.23) | -$4,161 (0.36) | +$633 (1.49) | -$257 | -$18,633 | 0.98 / 1.00 | 0.00 | -$14,399 / -$10,095 | 9% / 20% | FAIL: loses 3 of 4 periods, win rate 5-11% |
| X3 | EMA in NY AM 09:30-12:00 | 0.92 | -$1,011 (0.95) | -$1,331 (0.59) | -$379 | -$145 | -$20 | -$5,687 | 0.89 / 0.94 | 0.02 | -$302 / -$3,767 | 0% / 4% | FAIL: loses every period |

ES line: not run, ATLAS on ES rejected 11-13, 11-30 and 12-21 (ES 5m only exists from 2025-04-14, nothing new). That alone caps
every cell below STRONG; none reached WATCH either.
prop_note: X2 / X1 hold from the evening to at most 15:55 ET next morning inside one CME session (no 17:00 break, no weekend);
X3 intraday. Moot: all fail. Correlation with live days: |r| <= 0.12 (not a copy of LIT / ATLAS, just not profitable).

## Already rejected, not re-run (docs/TESTED_AND_REJECTED.md)
ATLAS on ES (3x), ATLAS NY afternoon 13:30-15:45 all three (12-15 V6, -$19k), S/R Asia 19-23 (12-15 V7), S/R London (12-15 V5),
members any time 00:00-15:55 (11-24 notime, 12-11 freq-c). MACD and S/R already trade NY AM live.

## Closest 3 and why they failed
1. X3 EMA NY AM: nearly flat over 2021-25 (PF 0.95) but loses 2026 H1 (PF 0.59) and every later period.
2. X2 MACD Asia: fresh Oct-Dec +$633 (PF 1.49) is the only bright spot; 2021-25 PF 0.82, 2026 H1 0.23, Jul-Oct 0.36.
3. X1 EMA Asia: 23 trades in 5 years; one +$1,420 trade in December makes the fresh period. Not a strategy.

Re-run: `python -X utf8 research/foundry/s-atlasx/run.py` (picks up new NQ bars).
