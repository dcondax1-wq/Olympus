# Order flow ROUND 3 (night-1215-ofnew, 2026-12-15 ~23:20 ET) - PRE-REGISTERED before any of these was run

Why this round: rounds 1-2 (RESULT.md) show every order-flow SKIP or EARLY EXIT loses because it cuts LIT / ATLAS's +3R winners
(round 1: the filters skipped 1-6 of the 7-8 big winners; without those winners the skipped trades were net losers). So the
order-flow question that can only ADD is: when a winner is being banked, is the flow still pushing (Chordia & Subrahmanyam 2004,
order imbalance continuation; Lillo & Farmer 2004, long memory of order flow; Dalton, initiative activity)? And: did round 1 fail
because of the London trades (most skips were before 09:30)?

## H. Let a winner run while the flow still pushes (LIT and ATLAS) - 2 tests
For trades whose stored R >= +2 (they exit at the target or a late lock): exit price P = entry + dir x R x risk (costs ignored on
the extension, both ways). At the stored exit time: typ6 as round 2 (median |6-bar delta sum| of the 24 bars before the ENTRY);
cvd = delta from the entry to the last bar that closed at or before the stored exit. If cvd x dir >= 2 x typ6 (flow still with the
trade), HOLD: at each later 5m close (same session, up to the 15:55 ET bar) exit at the first close where (a) the last 6 bars'
delta x dir < 0, or (b) close x dir <= (P - dir x 1 x risk) x dir (a 1R give-back from the banked price), or (c) the 15:55 bar.
New R = R + (exit close - P) x dir / risk. Else the stored exit stands.
- H1L LIT, H1A ATLAS.

## S. Round 1's filters on the New York session only (entries 09:30-15:59) - 2 tests
- S1 ATLAS EX (excess tail), S2 ATLAS VA (outside developing value), exactly as round 1 but only entries 09:30-15:59; earlier
  entries are untouched. (LIT has too few NY trades: not tested.)

## Grading
Same as round 2: real flow on the cloud's 112 days = in-sample smoke; the bar proxy (BVC, corr 0.44 with the real 5m delta) on
2021-10..2025-10 and both 2026 halves = the multi-year evidence (marked proxy). Proxy LEAD = adds $ in all three AND 2021-25
placebo p < 0.10 (H: random trades of the same count held by the same exit rules without the flow condition, i.e. among R >= 2
trades the same number picked at random; S: random skips of the same count). Holm over the 4. A proxy lead goes to the PC as a
new frozen file; none is wired tonight unless one appears.
