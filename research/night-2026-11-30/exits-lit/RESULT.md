# LIT (Zlarior) exits: result (night 2026-12-01, pre-registered in DESIGN.md)

**Verdict: no change to live.** Nothing PASSes. The afternoon 3R cap (V4) clears the money gates, but on 3 trades in 2026
(Holm p 0.83), so it stays WATCH, as it has been since 2026-10-30. The other four are NO.

## Setup
- Base = today's live LIT, re-walked after the fill. A check shows 0 of 638 trades differ from the stored live exits.
  `tests.test_lit_live --quick`: 120/120 2026 trades identical, 489 intraday polls with 0 differences.
- Sessions extended to 2026-11-27. That adds 7 new trades (Oct 26 - Nov 16) the old baseline list did not have.
- Data: NQ1! futures 1m (2026) and 5m (2021-25; no 1m before 2025-12-29). PICK = Jan-Jun 2026. CHECK = Jul-Nov 27 2026.
  HISTORY = 2021-11-08 .. 2025-12-31.
- Costs: $1.90 per micro, +1 tick entry, 2 ticks on stop and market exits, targets are limits. Stress adds +1 tick on each
  side. The stress deltas equal the base deltas because exits do not change the trade count.
- Eval: MFFU Builder 50K, two_week room_f 0.4 kept to session 80, then safe_eval. Reported for 2026 only (the eval tool runs
  on 2026 sessions).

## Already rejected, so not re-run (see DESIGN.md)
Partials (incl. 1/3 at 2R), time stops, closing before news, ATR/ADR-scaled targets, locks, trails, givebacks, front-running,
bank levels and BE variants.
Friday flatten is not a real exit for LIT: it is flat by 15:55 every day and never holds over a weekend. 13 Friday trades in
5 years were still open after 14:00. Closing them early would be a clock exit, which is already rejected.

## Table (LIT size: $/month, PF; eval path: 2-week pass/fail %)
| Variant | Jan-Jun $/mo (PF) | Jul-Nov $/mo (PF) | 2021-25 $/mo (PF) | trades/wk H1/H2 | max DD H1/H2/21-25 | eval net H1 / H2 | 2-wk pass/fail H1 / H2 | Holm p | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Live | 5,456 (4.74) | 1,714 (2.41) | -85 (0.96) | 3.12/2.18 | -2,247/-1,466/-22,222 | 34,516 / 9,846 | 42.9/0 / 33.3/0 | - | ref |
| V1a ADR exhaustion 1.0x, >=1R | 5,311 (4.64) | 1,315 (2.08) | -106 (0.95) | same | same | 31,770 / 6,214 | 41.2/0 / 31.3/0 | 1.0 | NO |
| V1b ADR exhaustion 1.25x | 5,437 (4.73) | 1,714 (2.41) | -83 (0.96) | same | same | 34,159 / 9,846 | 42.9/0 / 33.3/0 | 1.0 | NO |
| V2 VWAP 2-sigma stretch, >=2R | 4,321 (3.97) | 1,107 (1.91) | -11 (0.99) | same | -2,019/-1,466/-20,374 | 24,688 / 5,047 | 26.1/0 / 18.2/0 | 1.0 | NO |
| V3 Noon take-profit >=0.5R | 5,553 (4.81) | 1,801 (2.48) | -39 (0.98) | same | -2,247/-1,466/-21,238 | 31,904 / 13,900 | 42.0/0 / 37.4/0 | 0.83 | NO (eval H1 -$2,612) |
| V4 From 14:00 target max 3R | 5,532 (4.79) | 1,775 (2.46) | -56 (0.97) | same | -2,247/-1,466/-21,725 | 35,413 / 12,650 | 45.4/0 / 34.3/0 | 0.83 | WATCH |

## Notes on each variant
- V1 ADR exhaustion: stepping out early on a day that has already used its normal range cuts trades that would have gone on
  to the target. With 1.0x it touches few trades and loses in all three spans. With 1.25x it almost never fires.
- V2 VWAP stretch: changes the most trades (18 / 7 / 61). It lands near break-even in 2021-25 (+$76 a month vs live) but
  costs $1,135 a month in H1 and $607 a month in Jul-Nov. 2-week passes drop 17 / 15 points. LIT's VIX-band winners run
  far past 2 sigma, so this exit cuts them.
- V3 Noon take-profit: makes more at the LIT size in every span and a lot more on the H2 eval. On the H1 eval path it loses
  $2,612 because it caps the Mar 27 6.2R winner at 4.3R. It fails the eval gate.
- V4 Afternoon 3R cap: changes 2 trades in H1 and 1 in Jul-Nov.
  - 2026 trades: Apr 1 EOD 2.87R -> 3R, May 1 EOD 5.89R -> 7.12R, Sep 18 BE 0R -> 3R target.
  - 2021-25: 14 trades changed, +9.1R in total, 8 of them better.
  - Money: about +$80 a month in 2026 and +$29 a month in 2021-25. It was also picked on Jan-Jun data before (2026-10-30),
    so only Jul-Nov (1 trade) and 2021-25 are fresh.
  - It meets every money and eval gate, but the sign-flip p on the out-of-sample trades is 0.17 (Holm 0.83). That is too
    thin for a live change, so it stays on the watch list.

Files: DESIGN.md, run.py, results.json, run.log, test_lit_live_quick.log (this folder).
