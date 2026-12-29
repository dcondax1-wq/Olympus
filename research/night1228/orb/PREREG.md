# Lane orb: published opening-range breakouts, fixed before any run (written Mon 2026-12-28 ~22:30 ET)

Question from the lead: is there an opening-range trade worth having, and does it earn on DIFFERENT days than the noise-area rule (`research/noise27`)? The noise-area rule itself is not tested again.

## What was already known (not re-run, only quoted)
- `foundry/orb` 12-21 (30 versions, 1-tick fills): Zarattini 5-minute with the candle stop, first-candle break, NR7 / ID-NR4 with the stop at the open, Fisher ACD, Dual Thrust: 0 of 10 passed.
- `handoff/2026-12-07/orbres` (47 versions of 5/15/30-minute ranges): 0 passed; hold-to-close versions made money in 2021-25 and lost Jul-Nov 2026.
- `discretion/d-native` 12-23: Crabel stretch with the stop at the opposite level +$19,200 in 2021-25, "near miss, watch".
- `foundry/s-volbreak`: breaks of the NR4 / NR7 day's own high and low, 36 versions, 0 passed.
- `foundry/s-ibext`, `wave26/s-orbdeep`: first-hour break with the gap, best of about 300 tries, already on its own paper sheet. `foundry/s-opendrive-fwd`: opening drive, fragile, on its own paper sheet. Last-half-hour momentum (Gao; Baltussen): rejected four times.

## What is new tonight
1. **The 2024 paper's own rule has never been run here.** Zarattini, Barbon, Aziz, "A Profitable Day Trading Strategy For The U.S. Equity Market" (SSRN 4729284, read in full tonight, p. 8 and 14-18): order at the high (up candle) or low (down candle) of the opening range,
   in that candle's direction only; stop 10% of the 14-day ATR from the fill; out at the close; ranges of 5, 15, 30 and 60 minutes; relative volume at least 100%; COMBO = equal weight of the four. Their results: Sharpe 2.81 / 1.43 / 0.21 / 0.40 on the 20 busiest US stocks a day, 0.48 on all stocks. They did not test futures.
2. **The 2023 paper's improved version** (Zarattini, Aziz, SSRN 4416622): market order at 09:35 in the first candle's direction, stop 5% of the 14-day ATR, no target, out at the close. TQQQ, no slippage assumed (the authors call that unrealistic themselves).
3. **A suspected flaw in our Crabel near miss:** `families.orb_c` drops a day when one 5-minute bar touches both levels. Such a day is always a full loss (one side fills, the other side is its stop). Tonight those days count.
4. Our real fill costs, and the overlap with the noise-area trades.

## The 21 versions (1 MNQ, one trade a day, out at 15:55, NQ full sessions only)
ATR14 = plain average of the true range of the 14 sessions before (09:30-16:00 bars, prior regular close). RV = volume of the opening range / average of the same minutes over the 14 sessions before.
| id | rule |
|---|---|
| Z5 Z15 Z30 Z60 | range 5 / 15 / 30 / 60 minutes; up (close above 09:30 open) = buy stop at the range high, down = sell stop at the range low, flat = no trade; live until 15:45; stop 0.10 x ATR14 from the fill; out 15:55 |
| Z5v Z15v Z30v Z60v | the same, only when RV >= 1.0 (the paper's published form; no trade in the 14 sessions after the 2026-10-16 volume seam) |
| ZC ZCv | COMBO: the four above in equal parts (sum / 4) |
| Q5 | market at 09:35 in the first candle's direction, stop 0.05 x ATR14, out 15:55 |
| M10 | the same with 0.10 x ATR14 (the lead's wording) |
| T15s T30s | textbook 15 / 30-minute range: buy stop 1 tick above, sell stop 1 tick below, first one filled by 15:00; stop 1 tick beyond the other side; out 15:55 |
| T15c T30c | the same but wait for a 5-minute close outside, in at the next open |
| CR | Crabel: stretch = 10-session average of the smaller of (high - open, open - low); buy stop open + stretch, sell stop open - stretch, 09:30-11:30; stop at the opposite level; out 15:55 |
| CR4 CR7 CRI | CR only after an NR4 day / an NR7 day / an inside day that is also NR4 |
| TS5 | Tsai et al. 2019 (index futures, US markets favour a range of 5 minutes or less): first break of the 5-minute range either way, no stop at all, out 15:55. A signal check, not something an MFFU account could carry safely |

ES (Apr 2025 on, 1 MES) runs the same 21 as a second market, not as extra picks.
**Neighbourhood, shown whole, never a new pick:** stop 5 / 7.5 / 10 / 15 / 20 / 30 / 50% of ATR x range 5 / 15 / 30 / 60 for the Z rule without RV (28 cells, 24 of them extra).

## Fills
$1.90 a round trip. Entry 4 ticks worse, stop 2 ticks worse, 15:55 exit 1 tick worse (as noise27). Also 1 / 1 and 8 / 4. Entry order fills at the worse of the level and the bar's open; a stop at the worse of the stop and the bar's open.
**When a 5-minute bar holds both the entry and the stop:** judged as the worst case (stopped). The best case is shown beside it, and 2026 is replayed on 1-minute bars to see which is nearer. If the two disagree on the sign, the verdict is "cannot tell", not "works".
Both sides of a two-sided order touched in one bar: a full loss (certain where the stop is the other side); for TS5 the worse side is taken.

## Checks
Spans: 2021 (Oct-Dec), 2022, 2023, 2024, 2025, 2021-25, 2026 Jan-Jun, 2026 Jul-Dec 22. 2026 has been looked at many times: a check, not proof.
- **Twins:** 1,000 worlds, same days, same stop distance, same exit, coin-flip side, entry bar drawn from the rule's own entry bars.
- **Luck of the pick:** White's Reality Check over all 21 (daily $, blocks of 10 days, 2,000 draws, studentised).
- Without the 10 best trades. One 5-minute bar late.
- **Overlap with noise27 rule P** (4 / 2 fills, 1 MNQ): share of its days that noise also trades, same side or opposite, correlation of daily $, and what it makes on days noise does not trade and on days noise loses.
- **Book** = noise + the rule, 1 MNQ each. MFFU bans long and short at once, so an entry against an open position of the other rule is dropped. Compared with noise alone at 1 and at 2 MNQ (the same number of contracts): $ a month, worst drop, losing months, eval.
  Saved trades of the first-hour gap break and the opening drive go through the same overlap table (re-priced at 4 / 2, 1 MNQ), without being tested again.
- **Eval:** fresh Builder 50K (+$3,000 before -$2,000 end-of-day trailing that stops at +$100, open losses counted), 252 sessions, blocks of 5 days, 4,000 paths, next to the same trades with their average removed. The simulator must first give back noise27's 73 (34) from the live balance.

## What counts, decided now
**Worth a paper sheet** = at 4 / 2 and the worst-case bar: makes money in 2021-25, in 2026 Jan-Jun and in 2026 Jul-Dec; PF >= 1.10 in 2021-25; still positive in 2021-25 at 8 / 4; twins p < 0.05 over all; Reality Check p < 0.10; positive without its 10 best trades.
**Adds to noise** = the book beats noise at 2 MNQ on both $ per $ of worst drop and eval pass %.
Anything else is reported with its real numbers and the line it failed. No version is changed after its result is seen; anything added later is an addendum with a time stamp.

## Addendum 1 (Mon 22:26 ET, after the first table, before these runs)
The first table shows the ATR-stop rules (Z*) flip sign between the worst and the best reading of the entry bar in 2021-25, where no 1-minute bars exist. So, for Z5 Z15 Z30 Z60 only:
(a) on 2026's 1-minute bars count how often an unclear entry bar really was a stop, and use that share to estimate 2021-25 (an estimate, never a pass);
(b) show the "one bar late" run in full (in at the next 5-minute open after the level trades, same stop, no trade if price is already past it). It has no unclear bars. It counts as 4 more versions.
(c) Crabel: count the days the 12-23 test left out and what they cost.
(The clock in the heading of this file was a guess and ran about 8 minutes fast; the commit times are the proof.)

## Addendum 2 (Mon 22:27 ET, after the first table and the overlap, before these runs)
CR and T30c made money in every span but miss the Reality Check. To say how solid they are, never to pick a better cell:
(a) whole neighbourhoods: CR stretch x 0.5 / 0.75 / 1 / 1.25 / 1.5 with 5 / 10 / 20 sessions (15 cells); ranges of 10 / 15 / 20 / 30 / 45 / 60 minutes, order at the edge and wait-for-close (12 cells). 22 of these 27 are new looks (first written as 24, a miscount);
(b) the CR trades against the 12-23 lane's own file (other code), T30c against a slow bar-by-bar recount;
(c) longs and shorts, best months, by-day t in 2021-25 and 2026 apart;
(d) the book of noise + first-hour gap break with that rule's average taken out, to see whether its edge or only its spread helps the eval.

## Addendum 3 (Mon 22:28 ET, before these runs): no picking at all
(a) FAMILY = the plain average of all 12 textbook ranges of addendum 2 (10 to 60 minutes, both entries, stop on the other side, out 15:55), NQ and ES, each day's $ / 12. One number for "is there anything in opening-range breakouts here", with nothing chosen. Judged by its by-day t in 2021-25 and 2026 and by 500 twins.
(b) CR, T30c, Q5, FAMILY and the first-hour gap break regressed on noise27's daily $: what is left per month after noise, and its t. That is the plain answer to "does it add something different".

## Addendum 4 (Mon 22:33 ET, committed before its run): the lead's new test rules
The audit and momentum lanes showed that random entries on the SAME days earn money for free, because breakout days are known to have moved. So, for the 21 versions and the FAMILY average, three random checks, 1,000 worlds each:
- **later day (the judge from now on):** the same entry bar, stop distance and exit, moved 1 to 20 sessions later, side by coin. Fair only if it averages near $0 before costs; that average is printed;
- same day, random time and side (what was run first), and own time with the side by coin, shown beside it.
The bar stays p < 0.05 over all. Nobody's verdict can flip to "worth a paper sheet" by this alone: the Reality Check (under 10%) still stands.
Also: the ATR-stop table gets its 2026 numbers on 5-minute bars, both readings, with the 1-minute numbers only as an extra line.
Checked against the lead's data traps: no rule here uses a percent of price, the 1-minute file is read directly, no 15m / 1h / 1d file and no harness default is used, and the stop is checked inside the entry bar.

Result note (22:37 ET): the first run of this check used 1,000 worlds and the same-day number for CR moved between 0.044 and 0.066 with the random seed, so all three checks were rerun with 10,000 worlds: CR 0.058 same day (over the 0.05 line fixed at the start), 0.036 later day.
The later-day trades average +$1 to +$6 before costs, not $0. The engine is not the cause: on NQ days with each bar's move mirrored by a coin it averages -$2.65 to +$0.87. NQ really does trend a little inside the day.
