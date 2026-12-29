# Lane meanrev: rules fixed before the first run (night of 2026-12-28)

Paper research only. 1 MNQ on every trade. Nothing here changes after a result is seen; anything added later goes in a dated addendum.

## What was already known (read before writing this)
Almost every rule in the brief has a finished test: `foundry/revert` (VWAP band, gap fill, overnight high/low), `foundry/s-vwap` (band re-entry),
`foundry/auction` (80% rule), `foundry/s-dailyrev` and `handoff/2026-12-07/quant/meanrev.md` (RSI(2), IBS, Double 7s). All failed their gates. In short:
intraday fades lost money in 2021-25; long-only dip buying made money there but on few trades, and it was never shown to beat simply being long.
Those tests used $250 risk a trade (up to 40 micros on a tight stop) and 1 tick of slippage. So 2021-25 is NOT blind here, and neither is 2026.

## What is new tonight
1. The same published intraday rules, unchanged, at 1 MNQ and at our real fill costs (one table, so the owner sees them side by side).
2. **The primary question:** the ten published "buy the dip" rules taken TOGETHER, no choosing between them. Does being long NQ after any of them
   fires beat being long NQ on random days?
3. A map of where NQ gives back a move and where it keeps going, by time scale, against what a trade costs.
4. If 2 passes or is a lead: what it adds to the noise-area trade (`research/noise27`) on one Builder 50K.

## Data and fills
NQ 5m 2021-10-18..2026-12-23, ES 5m from 2025-04-14 (`data/`, additive back-adjusted at each roll). RTH = 09:30-16:00 ET.
Percent thresholds use the unadjusted price (`NQ_rolls.json`); the older gap tests used the adjusted one, which is up to a third too high in 2022.
$1.90 a round trip. Middle fills (the judge): entry 4 ticks worse, stop 2 ticks worse, any other exit 1 tick worse. Worst fills: 8 / 4 / 1.
Entry = open of the first bar after the signal is known. Stop before target inside one bar; a gap through the stop fills at the open.
A target counts only if price trades 1 tick through it. Flat at the 15:55 open (half days: last bar).
Spans: each year, 2021-25, 2026 H1, 2026 H2 (to Dec 23), all.

## A. The ten dip rules (daily bars = the RTH session; first unit only; long only)
All but IBS need close > 200-day average. Buy at the close when the setup shows, leave at the close when the exit shows.
| id | setup | exit |
|---|---|---|
| RSI2 | RSI(2) < 10 | close > 5-day average |
| IBS | (close-low)/(high-low) < 0.2, no trend filter | next close |
| D7 | lowest close of 7 days | highest close of 7 days |
| HL3 | 3 days of lower highs and lower lows, close < 5-day average | close > 5-day average |
| R3 | RSI(2) down 3 days running, the first drop from under 60, today < 10 | RSI(2) > 70 |
| PB | %b(5,1) < 0.2 three days running | %b > 0.8 |
| MDD | down 4 of the last 5 days, close < 5-day average | close > 5-day average |
| RSI4 | RSI(4) < 25 | RSI(4) > 55 |
| TPS | RSI(2) < 25 two days running | RSI(2) > 70 |
| CUM | RSI(2) today + yesterday < 35 | RSI(2) > 65 |
Sources: Connors & Alvarez 2008 and 2009, Pagonidis 2014. R3, MDD and RSI4 checked tonight against web summaries; the others are from memory of the
books and are marked so in the report unless a page confirms them.

**Three ways to hold:** H = close to close for days (the books; cannot run at MFFU, which closes everything at 16:10 ET). M = the MFFU form: 18:00 ET open to
15:55 next day, one trade per day held. D = 09:30 to 15:55 only. No stop in any of them (the books have none).
**PRIMARY = ANY10-M:** long 1 MNQ in form M on every day that at least one of the ten rules is holding.
Neighbourhood shown, never picked from: at least k of 10, k = 1..10; each rule alone; forms H and D. RSI2 at 5 / 10 / 15 / 20, IBS at .10 / .15 / .20 / .25 / .30, D7 at 5 / 6 / 7 / 8 / 10.

**Judging the primary (middle fills):**
- PAPER CANDIDATE: net > 0 in 2021-25, in 2026 H1 and in 2026 H2; net > 0 in 2021-25 at worst fills; and its average day beats the same number of
  days placed at random (the signal calendar slid to a random date, 5,000 slides, so clusters stay intact) with p < 0.05 over all days.
- LEAD: net > 0 in 2021-25 and in 2026 taken whole, p < 0.15.
- Otherwise NO. Being long NQ in a rising market is not an edge: "always long, form M" is printed next to it.
Everything else in A is description. A single rule or cell that looks better than the primary is not a pick.

## B. Published intraday fades, one contract, settings as already coded
| id | rule | stop | target | neighbours shown |
|---|---|---|---|---|
| GAP | 09:30 open 0.10-0.50% from yesterday's 16:00 close: trade back to it | one gap size | yesterday's close | upper edge .35 / .75 / 1.0 / none |
| GAPH | same, half the gap | one gap size | half way | - |
| VWAP | from 10:00, 5m close beyond 2 SD of session VWAP: fade, first of the day | 3 SD | VWAP | 1.5 / 2.5 / 3 |
| VWAPR | 5m close back inside the 2 SD band: fade (`s-vwap` V2 code) | as coded | as coded | 1.5 / 2.5 |
| D80 | open outside yesterday's value area, two half-hours close back inside: go to the far edge (`auction` code) | past the day's extreme | far edge | value area 60 / 80% |
| ONHL | first hour, trade beyond the overnight high / low, 5m close back inside: fade | past the extreme | overnight middle | 30 / 90 min |
| PDHL | 09:30-15:00, trade beyond yesterday's RTH high / low by 1 tick, 5m close back inside within 6 bars: fade, first per side per day | 1 tick past the extreme | middle of yesterday's range | 3 / 12 bars; target opposite extreme; no target |
Same bar as for the primary, plus: beats random entries (same days, random side, random 5m bar 09:35-15:00, same stop and target distances, 500 draws) at p < 0.05.
These have lost before at other sizes. The expectation is that they lose again; the gross result before costs is printed to show why.

## C. The map (description only, no rule is picked from it)
RTH cut into blocks of 5, 15, 30, 60 and 120 minutes, plus overnight -> day, day -> overnight, day -> next day, and 2 / 3 / 5 days -> next day. After a block larger than 1x and 2x
its usual size (mean absolute move of the same block, last 20 days): average points of the next block AGAINST the move, 2021-25 / 2026 H1 / H2, moves up and down apart.
Cost line: 2.2 points a round trip at middle fills.

## D. Accounts and stress (primary, and any B rule that passes)
Fresh Builder 50K: +$3,000 target, $2,000 end-of-day trailing floor that stops at +$100, open losses count, $1,000 soft day stop. 5,000 one-year paths, 5-day blocks.
Pass %, median trading days, beside the same trades with their average removed. Also: without the 10 best trades, one 5-minute bar late, ES, worst trade.
With noise27 rule P on the same account: pass %, trades a week, $ a month, daily correlation, against noise27 alone.

## Count of versions
The code counts every version it runs and writes the number to results.json; the report prints it next to the picks.
Not used: `data/GEX_1d.csv` holds S&P 500 cash closes from 2011, which could test the close-only rules on ten unseen years, but the owner's rule is futures data only.

## Addendum 1 (2026-12-28 ~22:45 ET, after parts A, B and C were seen; written before the runs below)
**The primary failed** (2026 H2 -$7,535, 2026 -$1,162, slide p 0.29): verdict NO, final. All seven fades failed too.
One of the ten, IBS < 0.2 in form M, made money in 2021-25, 2026 H1 and 2026 H2, as did all five thresholds. **Looking at it now is post hoc.** The best label it can earn tonight
is LEAD FOR PAPER, never candidate, and the threshold stays at the published 0.20 (0.25 looked better; it is not taken). For it beforehand: it was the nearest miss of 2026-12-07,
and outside work finds the long side alive after 2013 and the short side dead (quantpedia.com, 21 and 22 Dec 2026; 15-16 ETFs, no costs).
Stress list, nothing else: (a) each year; (b) luck of picking the best of ten: all ten calendars slid together 5,000 times, how often does the BEST of the ten reach IBS's t;
(c) without the 10 best trades; (d) entry 5 and 60 minutes late; (e) ES; (f) the night part and the day part apart; (g) above and below the 200-day average;
(h) two published relatives, one version each: hold until IBS > 0.8, and the short side IBS > 0.8; (i) Builder 50K and 25K, alone, beside noise27 rule P, and both together,
each next to the same trades with no edge; (j) daily correlation with noise27; (k) how many more trades it would take to prove it.
LEAD needs: (b) p < 0.15, (c) still > 0, (d) both > 0, and at least 4 of 5 full years >= 0. Otherwise NO.

## Addendum 2 (2026-12-28 ~22:32 ET, asked for by the lead after the report; written before the run)
One more check on the seven fades: each trade keeps its own entry time, stop distance and target distance, and its side is flipped by a coin, 5,000 times, middle fills.
p = how often the coin does at least as well as the rule. It cannot rescue a rule that already failed; it only says whether the side of the fade carries anything.
