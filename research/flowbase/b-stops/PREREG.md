# b-stops: where the stops are, and what happens when price takes them (pre-registration, Fri 2026-12-25)

Written and committed BEFORE the first run. Research only: no rule, no bot code, no LIT change.

## What was already known (not repeated here)
- Reach odds are distance and clock (`liquidity-draws-2026-12-03`). First touch: about half reject, 1 in 4-5 truly breaks (`discretion/ATLAS.md`),
  but that table had **no random-price baseline**. `liquidity-hub-2026-12-02`: no level type is a wall; "equal highs get run", which did not hold Jul-Oct.
- `atomic` A0 (sweep + reclaim >= 0.5 ATR at real vs placebo levels, later move only): inconclusive. `DAPHNE`: 80 level fade / break rules, none profitable.
- LIT losers look like winners at entry (`wave1211/lit-autopsy`, `lit/autopsy`).
New here: depth beyond, time beyond, come-back rate, volume and stop-retake odds, each against a random price.

## Data
NQ 5m 2021-10-17..2026-12-23, ES 5m 2025-04-13..2026-12-23 (gap 10-19..10-22), NQ 1m 2025-12-28..2026-12-23. LEARN = 2021-25, CHECK = 2026 (NQ).
ES = a second look, not independent of NQ. Volume: MNQ after 2026-10-16 (data/SEAMS.md), so volume ratios are dropped for 20 trade days after the seam.
Round numbers use the true contract price (adjusted minus later roll gaps).

## Levels (all known before use; trade day = 18:00-17:00 ET)
| code | level | live from - to |
|---|---|---|
| PD | prior trade day high / low | 18:00 - 17:00 |
| ON | overnight 18:00-09:30 high / low | 09:30 - 17:00 |
| AS | Asia 20:00-00:00 high / low | 00:00 - 17:00 |
| LO | London 02:00-05:00 high / low | 05:00 - 17:00 |
| PW | prior week high / low | next week |
| EQ | two 5m swings (3 bars each side) within max(0.1 ATR, 1 pt; ES 0.25 pt), 3+ bars apart, within 24 h, not traded through | from confirmation, 24 h |
| SW | the same swing with no equal partner (control for EQ) | same |
| R100 | NQ every 100 not a 500 (ES every 25 not a 100) | always |
| R500 | NQ every 500 (ES every 100) | always |

**Sweep** = first bar trading >= 1 tick beyond the level, that opened on the near side, with no bar beyond it in the previous 60 minutes. Touch 1 = first
since the level is live; touch 2+ = later ones (again 60 minutes clean). An event needs 60 minutes left before 17:00.

## Random prices
- **P1 (main)**: the level's distance from price when it went live, in ADR (14 trade days), is swapped with that of a random other day of the same type and side;
  same day, same live window, same sweep rule. 5 draws each. Dropped if within 0.03 ADR of any named level of that side. Round numbers: the same
  grid shifted by offsets that are not round (NQ 13 27 37 63 73 87; ES accordingly).
- **P2 (second)**: a price 0.05-0.30 ADR beyond the real level, same window (also never traded, but nothing is there).
Real and random are compared inside cells of side x hour (6) x local volatility quartile (ATR/ADR), weighted by the real events.

## Measures
Unit ATR = 5m ATR(14) of the bar before. (1) `ov60` farthest beyond the level in 60 min (ATR, capped 10). (2) `dep` farthest beyond before the first 5m close
back inside, and `rec_t` minutes to it. (3) `rec30` closed back inside within 30 min. (4) `go` from the close of the sweep bar, +0.10 ADR onward before
0.10 ADR back (to 17:00; both in one bar dropped). (5) `fade60` move back in the 60 min after the reclaim, from the next open (ATR; also $ per micro after $2.90).
(6) `vr` volume of the sweep bar / median of the same clock bar in the last 20 days. (7) `retake` the sweep's extreme taken again by 1 tick within 60 min of the reclaim.

## Tests (count = 135)
- **F1, 48**: 8 types (PD ON AS LO PW EQ R100 R500) x 6 measures (ov60, rec30, go, fade60, vr, retake), touch 1, real minus P1.
- **F2, 51**: all named levels together (PD ON AS LO PW EQ, one event per bar and side), real minus P1, by hour (6), VIX tercile of the last year (3),
  touch 1 / 2+ (2), sweep-bar close beyond or range size tercile (3), volume tercile (3) = 17 cells x rec30, go, fade60. Tercile edges from LEARN.
- **F3, 12**: NQ 1m 2026: named, EQ, R100, R500 x first-minute volume ratio, distance beyond after 3 minutes, back inside within 5 minutes; real minus P1.
- **F4, 24**: what good and bad sweeps share: 12 features known at entry, (a) LIT's own trades (`wave1211/lit-autopsy` ledgers), R vs feature (rank correlation);
  (b) all named reclaimed sweeps 02:00-15:30, "3R before the stop 1 tick beyond the extreme" vs feature.
  Features: depth, minutes beyond, volume ratio, range of the sweep bar, minutes from 09:30, touch, number of levels taken together, VIX, ATR/ADR,
  distance already run that day, with / against the 1-day move, stop size in ATR. LIT ledger: its nearest equivalents.
Extras are labelled "post hoc" and never graded above C.

## Decision rule
p from a bootstrap by trade day (1,000). A difference is **kept** when it passes Benjamini-Hochberg 5% in its family on LEARN **and** has the same sign with
p < 0.10 in CHECK. F3: BH in 2026 only, so at most grade C. F4: both periods, same rule. Everything else is reported as "no difference shown", with the
range it rules out. Money lines are descriptive per-event means with costs; no strategy is proposed. Any LIT idea is listed "waiting".

## Amendment 1 (after run 1, 2026-12-25): look-ahead in the random control, fixed
Run 1 dropped a random price when it was near ANY named level of that day, also levels that formed later (e.g. a 19:00 price near the future London high).
That removes prices where the market was about to turn, so "random" prices kept going 54-59% of the time instead of ~50% and real levels looked
special. Check: with no exclusion the random rate is 50-52%; the overnight type (all levels known at 09:30) did not move; the shifted round grids,
which have no exclusion, sat at 50.5%. Fix: the nearness check uses only levels already live at the sweep bar. No measure, test, cell or decision
rule changed. Run 1's results are void. All 135 tests were therefore computed twice; only run 2 is reported.
