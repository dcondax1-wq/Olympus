# Skeptic verdict: exits-lit V4 "afternoon 3R cap" (claimed WATCH)

**Verdict: REFUTED as new evidence.** The numbers reproduce exactly, but none of tonight's data is a fresh test. Every trade
the rule changes was already visible when "14:00 / 3R" was named on 2026-10-30. Take away the single best trade and the
gain mostly disappears. It stays where it already was: a thin idea on the watch list, not a candidate. No live change.

## What I did
- Re-ran the lane's own `run.py` (copied here as `lane_run.py`, read-only on the repo). `results.json` came out **identical**
  to the lane's (all 5 variants, baseline, Holm). The base check still shows 0 of 638 trades differing from the stored live exits.
- `skeptic.py` → `skeptic.json`: the changed trades one by one, results with the best trade dropped, a real cost stress,
  targets that must trade 1 tick through, a 25-cell neighbour grid (13:00-15:00 x 2-4R), and a bar-timing probe.

## Findings
| Check | Result |
|---|---|
| Reproduce | Identical: H1 +$462, H2 +$312, 2021-25 +$1,494 (LIT size); eval +$897 / +$2,804; raw p 0.17, Holm 0.83 |
| **Data snooping** | The 2026-10-30 night (`research/writeups/lit-edge-2026-10-30.md`, idea 8, 12 versions) picked **14:00 / 4R** on Jan-Jun. That pick did nothing in Jul-Oct and lost $464 on 2021-25. **14:00 / 3R** was then named as the "thin lead" after seeing Jul-Oct (Sep 18) and 2021-25 (+$1,483). So neither Jul-Nov nor 2021-25 is fresh, which contradicts the lane's line "only Jul-Nov (1 trade) and 2021-25 are fresh". |
| **Truly fresh data** (Oct 30 - Nov 27) | **0 trades changed → $0.** There is no out-of-sample evidence at all. |
| Too few trades | 2 trades in Jan-Jun, 1 in Jul-Nov (Sep 18 BE→3R = the whole H2 gain and +$2,804 of the eval gain), 14 in 2021-25 (8 better, 6 worse) |
| **Outliers carry it** | Drop the best trade: H1 +$462→**+$44**, H2 +$312→**$0**, 2021-25 +$1,494→**+$278** (≈ +$5 a month). Drop the best 2 in 2021-25: **-$447**. 2024-02-26 (+$1,215) and 2022-02-16 (+$725) make the 2021-25 result. |
| 2021-25 by year | 2022 +$316, 2023 +$38, 2024 +$372, 2025 +$767: positive each year, but each year rests on 1-2 trades |
| Neighbours (V minus live) | 7 of 25 cells are positive in all three spans, all of them at 13:30 or 14:00 with a cap of 2-3.5R. 14:00 / 3.5R and 4R do nothing in H2 and lose in 2021-25. 14:30 and 15:00 mostly lose in 2021-25. It is a narrow family, already tested in about 37 versions over two nights. |
| Costs | Not the weak point. The rule never changes the number of trades, so adding +1 or +2 ticks on every side cancels out exactly. **The lane's "stress" gate is therefore empty by construction.** A real stress (+2 ticks on market exits only, or targets that must trade 1 tick through) leaves the gain almost unchanged (+$460 / +$311 / +$1,479). |
| Look-ahead | None found. The decision is made on a bar close (B.mod = bar-open minute; close = mod + bar length). It acts at the next bar's open, and the lowered target only counts from the next bar. ADR/VWAP context is not used by V4. |
| Live-engine path | `engine/lit_live.py` does not know `late`. The live loop would need to move the NinjaTrader target order at 14:00 and send a market exit when price is already past it. The 120/120 live-loop check covers today's rules only, not V4. |
| Overlap with rejected ideas | It is the same rule as the 2026-10-30 "thin lead, not switched" in TESTED_AND_REJECTED. It is a timed version of the rejected fixed 3R target and bank levels (3-12R), and on May 1 2026 it acts as a clock exit, which is rejected. The 10-30 write-up said to re-run it "once 2027 adds trades". Tonight adds none. |

## Adjusted numbers (plain words)
- Gain from fresh, unseen data: **$0 a month** (0 trades changed since 2026-10-30).
- In-sample: about +$76 a month in Jan-Jun, +$61 in Jul-Nov and +$29 in 2021-25. **Without the single best trade:**
  about +$7 a month in Jan-Jun, $0 in Jul-Nov and +$5 in 2021-25.
- Eval: the 2-week pass gain (+2.5 / +1.0 points) comes from the same 3 trades in 2026.

## What would change my mind
Two or more live or paper trades after 2026-11-27 that are at least +3R after 14:00 and then give it back, with the cap
winning on net. Then re-run 14:00 / 3R as fixed here on the new months only, as the 10-30 write-up said.

Files: `lane_run.py` (copy of the lane's `run.py`), `results.json` (the re-run, identical to the lane's), `skeptic.py`, `skeptic.json`, all in this folder.
