# Lane liquidity: the owner's own style, broad and simple (fixed 2026-12-28 ~22:20 ET, before any run; the git commit time is the proof)

**Question.** LIT is about 3 trades a week and 12 tuned settings. Does the same idea (price takes a known high or low, turns, we go with the turn) make money
at 4 to 8 trades a week with textbook rules and no filters, in 2021-25 AND in 2026?

**What is already known (so nobody calls this a first try).** `foundry/ict` (10 ICT models, 60 versions, 0 passed; closest = Power of Three),
`flowbase/b-stops` (17,409 sweeps: a known level comes back inside as often as a random price), `wave26/s-search2` (plain sweep + reclaim, average of all versions:
-$191 / -$127 a month at $250 risk), `wave26/s-lit` (450 random LIT settings: middle one -$49 a month in 2021-25), `foundry/s-litfilters` and `s-litfresh`.
None of them ran ONE book over all pools at 1-2 trades a day, at 1 MNQ and at real fills, next to LIT. That is new here. My expectation before running: the plain version loses.

## Data, clock, costs (all stages)
- `data/NQ_5m.csv` Oct 2021 - Dec 23 2026 (`data/SEAMS.md` read), ES 5m from Apr 2025 as a second market, `data/NQ_1m.csv` for 2026 only. ET clock, trading day 18:00 -> 17:00.
- First trade day = the 21st day in the file. Spans: each year, 2021-25, 2026 Jan-Jun, 2026 Jul-Dec. 2026 is a check, not fresh proof.
- 1 MNQ. $1.90 round trip. Entry = open of the next bar, 4 ticks worse. Stop = 2 ticks worse, and at the bar's open if it gaps through. Target = limit, filled only if price
  trades 1 tick THROUGH it, no slip. Out at the 15:55 open, 1 tick worse. Stop and target inside one bar = stop. **Worst fills = 8 / 4 (time exit 2).** ES: same ticks, MES $5 a point, $1.90.
- One position at a time. No stop-size filter, no day filter, no news filter.

## Stage A: BROAD (99 versions)
**Pools** (each side separately, first trade-through only, then used up): PD = previous trading day's high / low (live 18:00); AS = 18:00-00:00 (live 00:00); LO = 02:00-05:00 (live 05:00);
ON = 18:00-09:30 (live 09:30); EQ = equal highs / lows as in `flowbase/b-stops/core.py` (two 5m swings, 3 bars each side, within 0.1 ATR, untouched, live 24 h); ALL = all five together.
**Setup (short; long is the mirror).** A 5m bar starting 02:00-14:55 trades at least 1 tick above a live pool high. Within 12 bars (that bar included) a bar CLOSES
back below the level (entry type R, "reclaim"); type M, "structure shift", also needs that close below the last confirmed 5m swing low (2 bars each side) made before the highest bar of the sweep.
First bar that qualifies = signal, entry next open, last entry 15:00. Stop 1 tick above the highest high since the sweep began. Two pools firing on one bar = one trade.
**Targets:** 1.5R, 2R (R from the real fill), OPP = the nearest untouched pool on the other side at least 1R away (none = 2R), EOD = no target, out 15:55.
**A day:** 1 or 2 trades. Grid = 6 pools x 2 entries x 4 targets x 2 = 96. Plus the headline inside three windows (sweep and entry inside): 02:00-05:00, 08:30-11:00, 09:30-15:00.
**HEADLINE A = ALL pools, M, 2R, 2 a day, 02:00-15:00.** It is the version judged; the other 98 are its neighbourhood and are all printed.

## Stage B: one piece of basic discretion on the headline (4 versions)
B1 only with the daily trend: longs when yesterday's 17:00 close is above its 20-day average, shorts below. B2 ICT's midnight open: longs only below the 00:00 open, shorts only above.
B3 the other side of the coin: price goes through a pool and 6 bars later no bar has closed back inside -> go WITH it; stop 1 tick beyond the far end of the bars from the one before the break; 2R.
B4 = B3 held to 15:55.

## Stage C: "false move at night, real move in New York" (Power of Three; 48 versions)
The one sweep model that was green every year in `foundry/ict` (S4). It was the best of 60 on this same data, so its record is flattered by selection; it is re-costed here, and widened to see if it is a
knife-edge. One side only of the range is taken in the night window, the other side is not; from 08:30 the first 5m close back over the 00:00 open (away from the swept side) -> market;
stop 1 tick beyond the night window's extreme; one trade a day. Range: Asia 20-00 (ICT) / Asia 18-00 / PD / Asia 18-00 or PD (only highs or only lows taken). Night window: 02:00-05:00 / 00:00-08:30.
Deadline 11:00 / 12:00. Target 2R / the other side of the range (nearest one at least 1R away, none = 2R) / 15:55. 4 x 2 x 2 x 3 = 48.
**C-base** = Asia 20-00, 02-05, 11:00, 2R (S4 as published). **HEADLINE C (more trades)** = Asia 18-00 or PD, 00:00-08:30, 12:00, 2R.

## Stage D: LIT on the same ruler (descriptive, 9 runs, nothing picked)
`tools/lit_final.run` at 1 MNQ and the costs above: live LIT, live LIT on 5m bars only, and LIT rebuilt one piece at a time from the bare sweep (no filters) to live: + depth, + displacement,
+ inducement, + 1m confirmation, + stop band and minimum reward, + exit management. Trades a week and $ at every step, 2021-25 against 2026.

## Stage E: 1-minute entry check, 2026 only (3 versions)
Headline A with the sweep, swing and close read on 1m bars (same pools, same 60 minutes), targets 1.5R / 2R / OPP. Cannot win anything: there is no 1m history before Dec 28 2025.

**Versions counted: 99 + 4 + 48 + 3 = 154 (plus 9 LIT rows).**

## What counts as alive (all of it, at 4 / 2 fills)
1. Net > 0 in 2021-25, in Jan-Jun and in Jul-Dec 2026. 2. Still > 0 in 2021-25 at 8 / 4, one bar late, and without its 10 best trades.
3. 400 random twins (same days, same stop distance and target rule, random bar in the same window, random side) do as well in 2021-25 less than 5 times in 100.
4. More than half of its own neighbourhood makes money in both 2021-25 and 2026. 5. ES not a loss.
6. Luck over all versions: reality check (5-day block bootstrap of the daily $ of all 151 5m versions, average removed, best t) printed beside the best one.
A version that fails is called failed. A best cell is never presented as the pick. The judged ones are the headlines A and C, C-base, and B1-B4.

## For every judged version
Trades a week, win %, PF, $ on 1 MNQ, $ a month, worst drop, losing months, by year; Builder 50K eval from zero at 1 MNQ (+$3,000 goal, $2,000 end-of-day trailing floor that locks at +$100,
open losses counted, 2,000 one-year paths of 5-day blocks): pass %, median days, next to the same trades with their average removed. Same paths for live LIT and the noise-area rule.

## Addendum 1 (after the first grid and the first half of the checks were seen, before the runs it describes)
- Seen so far: headline A loses in all three spans, B1-B4 fail 2026, 38 of 48 stage C versions make money in 2021-25 and 23 in both.
- **The planned random twins are too kind.** Twins of headline A lose $12.50 a trade although costs are only $4.55: a day on which a sweep turned is a choppy day, and any 2R trade does badly on it.
  So a second control is added for every judged version: **same minute, same side, another day** within 40 trading days, stop and target distance scaled by the 5m ATR of the two days (400 draws). Both p values are printed; the harder one counts.
- **Does the sweep matter in stage C?** Control C0, same trade with no sweep needed: the first 5m close from 08:30 to the deadline that crosses the 00:00 open (from the other side) or, if price is already
  beyond it at 08:30, in the direction price is on; stop beyond the 00:00-08:30 extreme behind the trade; 2R / 15:55. Read on all days, on "one side of Asia taken" days with and against the sweep's side, and on days without a one-sided sweep. Descriptive, 2 more versions (156 in all).

## Addendum 2 (after stage D was seen, before the runs it describes): stage F, "LIT without its filters"
**Seen in stage D:** LIT's bare core (its own list of highs and lows, turn = close back through the open of the last run of candles, limit order at that price, stop 1 tick past the extreme, VIX-band target,
one trade a day, **no filter at all**) is the only rung that makes money in all three spans at our fills: 5.0 trades a week, PF 1.04 / 1.06 / 1.04, +$39 / +$77 / +$55 a month on 1 MNQ. Every filter added after it raised
2026 or did nothing for 2021-25; live LIT ends at -$13 a month there. That is thin (PF 1.04), so it gets attacked, not celebrated.
**Neighbourhood, 48 versions, all printed:** trades a day 1 / 2; target VIX band / 2R / 3R / hold to 15:55; entry limit good for 60 min / 30 min / market at the next open; turn = run open (LIT's) / last swing.
**HEADLINE F = the bare core exactly as in stage D.** Same bar as every other version: three spans, 8 / 4 fills, without the 10 best, both random controls, more than half the neighbourhood, ES (from Apr 2025), and the reality
check over all versions so far (151 + 48). A limit is counted filled on a touch by the engine; the 4-tick charge is kept on limits too, and a stricter count (fill only if price trades 1 tick through) is printed.
**One more question:** does the night's sweep story help the noise-area trade (our best-supported rule)? Its trades are split by stage C's side (with it / against it / no one-sided sweep). A split, nothing is picked.
Versions counted so far: 156 + 48 = 204, plus 9 LIT rungs.

## Addendum 3 (after stage F was seen): looking back, not a new rule
Headline F fails (worst fills, 10 best trades, ES, 17 of 48 neighbours). What stands out in ALL three families is the exit: the same entries held to 15:55 beat the same entries sold at 2R. That is measured now as
a paired test over whole families (every entry version of A, C and F counted, average daily $ of "15:55" minus "2R", 5-day block bootstrap), longs and shorts apart, and against both random controls, so it is
known whether the entry or only the exit is doing the work. Post hoc: it can explain, it cannot win a yes.

## Addendum 4 (after stages A-F, before the run it describes): stage G, "read the day first, then use the sweep"
Everything so far fades a level on every kind of day. The most basic piece of discretion is: on a range day fade the edges, on a trend day buy the dip that shakes out the last buyers (the owner's note "continuation
inducement": in a trend an internal low is swept, then the trend goes on). The day is read with the one rule here that has a published record: the noise area (Zarattini 2024, band 1.0, 14 days, half-hour checks from 10:00).
Price outside the band at the last half-hour check = trend day in that direction; inside = range day. Nothing is tuned.
- **G1 range day:** headline A's entries from 10:00, only while the last check was inside the band. 2R / 15:55. (2)
- **G2 trend day:** the last check was above the upper band. Price trades 1 tick under the latest untouched 5m swing low made since 09:30 (2 bars each side), and within 12 bars a bar closes back above it (type R) or also above the last
  swing high before the low (type M) -> long next open, last entry 15:00; stop 1 tick under the low of the dip. Mirror for shorts. Out: 15:55 / 2R / the first half-hour check that closes back inside the band. 1 or 2 a day. (2 x 3 x 2 = 12)
- **G3 control:** the same dips and pops on trend days traded AGAINST the trend (type R, 15:55, 2 a day). (1)
**HEADLINE G = G2, type R, out 15:55, 2 a day.** Compared with the plain noise-area rule on the same days (does waiting for the dip add anything?). Same bar as every other version. Versions so far: 204 + 15 = 219.

## Addendum 5 (after stage G was seen, before the runs it describes): trying to break stage G
Seen: headline G +$107 / +$34 / +$81 a month, all 12 trend-day versions positive in 2021-25, the control against the trend loses in every span, ES loses. Type M (close also above the last swing) is rare (0.7 a week) but better:
PF 1.96 / 1.18 / 4.35. **Two comparisons in that run are void:** "enter at once" and "same-day random" both use days on which the trend was still on later (they know the day). Not used for G.
1. **Fair control for the dip:** same side, same minute, another day within 40 whose last half-hour check was ALSO outside the band on that side (known at the time), same scaled stop. If the dip adds nothing, this does as well.
2. **Neighbourhood of type M and of type R, 81 versions each, all printed as counts:** band 0.75 / 1.0 / 1.25, swing 1 / 2 / 3 bars, wait 6 / 12 / 24 bars, out 15:55 / 2R / band; 2 a day.
3. Type M: worst fills, one bar late, without its 5 and 10 best, by year, ES, longs and shorts, luck over all versions.
4. **What it would be used for:** share of its trades taken while the noise-area trade is already on, same side; and the book "noise-area rule + 1 micro more on each type M signal", with its 50K eval odds, against the noise rule alone and
   against the noise rule with the same number of random adds at the same minutes in the same state.
Versions so far: 219 + 162 - 12 already counted = 369. Type M was noticed after the run, so at best it is a lead for a paper log.

## Addendum 6 (after the report was sent, before the runs it describes): corrections from the lead's data and test notes
No new rule and nothing to pick; these runs can only correct or weaken what was reported.
1. **LIT's target was wrong in old years.** The target is the 18:00 open x VIX / sqrt(252), a percent of price, and the price file is back-adjusted by adding points ($3,979 too high in Nov 2021, $572 in Jul 2026). Targets were too far, by about 25% in 2021-22.
   Stage D and stage F are rerun with the move on the raw price (adjusted price minus the roll gaps still to come, `data/NQ_rolls.json`). Everything else in this lane works in points (stops, ATR, noise band, R targets) and does not change.
2. **Same bar size in every period.** The LIT rows used 1-minute fills in 2026 and 5-minute fills before. The main rows are now 5-minute in all years; 1-minute 2026 is an extra line only.
3. **Three more random checks** for headline A, C-base, F and type M, 1,000 draws each: (a) the same trade 1 to 20 trading days LATER, same minute, random side, stop scaled by ATR (the judge from now on); (b) same day, random time and random side; (c) own entry times, side by coin flip.
   A check is fair only if its random trades average about $0 before costs; that number is printed for each.
The 48 stage F rules are the same rules run again, so the count of rules stays 369 (+48 reruns). If a verdict changes, the report says what was wrong before.
