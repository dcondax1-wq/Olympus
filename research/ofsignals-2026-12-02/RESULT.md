# Order-flow features on LIT + ATLAS (research-ofsignals, 2026-12-02): NO (0 of 22), 2 to re-test with the full year

Paper research only, nothing live touched. Pre-registered: DESIGN.md (commit c223d908, before any value) + one dated addendum
(scaled thresholds, set from the feature distribution only). Code `run.py`, numbers `result.json`.

## Data
Real tick order flow in the cloud = **53 day files, 2026-09-27 .. 2026-11-26** (branch of-days; of-store holds 0 more days yet).
Inside it: **17 LIT + 31 ATLAS trades** (stored books, costs in; LIT at $500/R, ATLAS $250/R). Baseline: LIT +$7,458 (A +$9,548,
B -$2,090 on 6 trades), ATLAS +$5,045 (A +$2,788, B +$2,258). A = Sep 27 - Oct 26, B = Oct 27 - Nov 26.

## Results (delta $ vs baseline; + = better)
| Test (new; the 6 of 2026-11-30 not repeated) | LIT A / B | ATLAS A / B | best Holm |
|---|---|---|---|
| G1 CVD slope 1h against >= 10% (skip) | never fired | never fired | 1.0 |
| G2 last bar flow against >= 20% (skip) | never fired | never fired | 1.0 |
| G3 unfinished auction at the stop (skip) | never fired | never fired | 1.0 |
| X1 exit: delta since entry against >= 15%, losing | never fired | never fired | 1.0 |
| X2 exit: stacked imbalance against | **-$7,312 / +$697** | -$1,010 / -$2,858 | 1.0 |
| X3 exit: >= +2R and bar flow against >= 25% | never fired | never fired | 1.0 |
| X4 exit: new best price on negative delta, >= +1R | **-$4,906 / 0** | -$1,648 / -$2,768 | 1.0 |
| G1b CVD slope against >= 3.5% (addendum) | +$240 / 0 (2 skipped) | -$501 / +$776 (7) | 1.0 |
| G2b last bar against >= 10.6% (addendum) | -$1,900 / +$158 | 0 / 0 (1 BE skipped) | 1.0 |
| X1b exit: delta since entry against >= 3.5%, losing (addendum) | -$2,127 / +$913 | **+$87 / +$59** (5 exits) | 1.0 |
| X3b exit: >= +2R, bar against >= 10.6% (addendum) | -$1,439 / 0 | +$700 / -$1,035 | 1.0 |

**0 of 22 pass** (bar: better in both halves AND Holm < 0.10). Lowest raw placebo p 0.17 (ATLAS G1b).

## What it means in plain words
- **Order-flow EXITS cost money.** Cutting a trade on hostile footprint (X2) or on a new high with negative delta (X4) cuts the
  5-8R runners that pay LIT and ATLAS: LIT -$4.9k to -$6.6k, ATLAS -$3.9k to -$4.4k over 2 months. Do not build them.
- **Real order flow is quiet at our entries:** a 5m bar's delta is ~6% of its volume (median), so the "strong flow" cut-offs from
  trading books (10-25%) almost never happen at LIT / ATLAS entries.
- The only rule better in both halves: **ATLAS X1b** (exit a LOSING trade after 3+ bars when delta since entry runs >= 3.5%
  against): +$146 total on 5 exits, p 0.41 -> noise at this size (~$70/month at $250 a trade).

## Re-test when the order-flow year arrives (pre-registered now, exact rules above / in DESIGN.md)
1. ATLAS X1b (cut losers on delta against) - only rule positive in both halves.
2. ATLAS F4 from 2026-11-30 (skip when the reversal leg's delta is against) - still the best lead (+$256 / +$473 a month, p 0.07).
3. ATLAS G1b (1h CVD slope against, skip) - mixed halves, lowest p here (0.17).
Pass on the year = pick on 2026 Jan-Jun ticks, check Jul-Nov, Holm; 2021-25 has no ticks, so a pass stays WATCH -> paper first.
Dead, do not re-test: X2, X4 (exits that cut winners), G3 (never fires).
