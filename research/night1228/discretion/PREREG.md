# Lane discretion: rules fixed before the first run (12-28, evening ET)

Research on paper only. No order, no bot, engine, sizing or model file touched.

**Question.** Does reading the day early (open type, first hour) tell a trader which plain play to use, and can Claude, reading blind charts with that
playbook, do better than the noise-area rule and better than a coin flip?

**Already known here, not re-run as if new.** AMT setups as fixed rules: 0 survivors (`foundry/auction`, `day-1215-amt`). Day-type model at 10:30 did not route
the bots' trades (`dayclass`). Open types and level facts (`discretion/ATLAS.md`). 10 setups x 12 contexts: 8 good cells, what luck gives (`discretion/d-playbook`, `s-ibext-fwd`).
Pre-open bias = coin flip (`d-read`). 240 blind charts at 10:00: +$12 a trade, no better than the opening range (`quant/x-blind`).
New here: Dalton's own day types graded against reads at 10:00 and 10:30; three plain plays crossed with those reads; ONE textbook decision tree graded as a whole;
the noise-area trades split by the read; a 60-day practice with feedback between rounds.

## Data
`data/NQ_5m.csv` through `tools/div_search.Days` (full 78-bar sessions, futures only), 2021-10 .. 2026-12-23. ES 5m from 2025-04 as a second market for the top picks.
**60 practice days are drawn first (12 a year: 2021-22, 2023, 2024, 2025, 2026; secret seed, only its hash is committed) and taken OUT of parts 1 and 2.**
So the playbook is written without them, and they grade both the playbook and Claude. The headline table for a final pick uses all days, like noise27.

## Fills (as noise27)
Entry at the next 5m bar's open, 4 ticks worse; stop exits 2 ticks worse (a gap fills at the open); a target needs 1 tick through; stop and target in one bar = stop;
time exit at the 15:55 open, 1 tick worse; $1.90 a micro. Worst case: 8 in, 4 out. 1 MNQ. Smallest stop max(10 pts, 0.05 ADR20). ADR20 = mean of the prior 20 RTH ranges.

## Part 1. What the day was, and what could be seen early
**Day type in hindsight** (Dalton, 30-minute periods, IB = 09:30-10:30), first match wins:
1. Neutral: both IB sides exceeded (neutral-extreme if the close is in the outer 25% of the range, else neutral-center).
2. Normal (incl. non-trend): neither side exceeded, or the extension past the IB is under 15% of the day's range.
3. Double distribution: one side; the 30-minute TPO profile has an inner stretch of single prints or none at least 10% of the range long, with at least 20% of all TPOs on each side.
4. Trend: one side, range over 2 x IB, close in the outer 25% on the extension side.
5. Normal variation: the rest.
Also a plain money label: **directional** = |close - open| >= 50% of the range (yes / no).

**Read at 10:00** (bars closed by 10:00): open type from the first 30 minutes, exactly as in `discretion/PREREG.md` (drive OD, test-drive OTD, rejection-reverse ORR, auction OA) and its side;
open location vs yesterday's range and value area (out / in range but out of value / in value); 30-minute range / ADR20 (Brooks: under 0.25 = small, 0.25-0.50, over 0.50 = big).
**Read at 10:30:** IB / mean of the prior 20 IBs (narrow < 0.8, wide > 1.2); one-timeframing (period B makes a higher high and higher low than A, or the mirror);
always-in side (Brooks, mechanical): long if the 10:30 price is above the open, above VWAP and above the 20-bar EMA of 5m closes, short if below all three, else none.

**Textbook call from the read** (no fitting):
- 10:00: OD -> trend family (trend or double distribution); OTD -> normal variation; ORR -> neutral or normal; OA out of range -> normal variation; OA in range -> normal or neutral.
- 10:30: narrow IB and always-in side set -> trend family; wide IB -> normal or neutral; the rest -> normal variation.
Graded: hit % against always naming the most common family, and against the same calls shuffled (2,000 times). The three families: trend / one-sided normal variation / two-sided (normal + neutral).
And a counting model: walk-forward frequencies of the family given each read (shrunk with 30 pseudo-days), Brier against base rates. Trend family alone: precision and recall.
Direction: does the rest of the day (10:00 / 10:30 price to the 15:55 open) go the way of the open's side / the always-in side?

## Part 2. Three plain plays x the read
Two clocks: opening range 09:30-10:00 (plays from 10:00) and IB 09:30-10:30 (plays from 10:30). One trade a play a day, entries until 14:00, one position.
- **BREAK**: first 5m close outside the range -> go with it. Stop 1 tick past the range's middle. Hold to 15:55.
- **FADE**: price trades outside the range, then a 5m bar closes back inside within 6 bars -> go the other way. Stop 1 tick past the extreme. Target the far side of the range, else 15:55.
- **PULLBACK**: with the read's side (open type's side at 10:00, always-in side at 10:30; no side = no trade): first bar that touches VWAP and closes back on the read's side -> in. Stop 1 tick past that bar. Hold to 15:55.
Exit neighbour shown for BREAK and PULLBACK: 2R target. Contexts: 10:00 clock = 4 open types, 3 locations, 3 sizes of the first range; 10:30 clock = 4 open types, 3 IB widths, always-in with / against / none.
6 plays x 10 contexts = 60 cells + 6 baselines, each with one exit neighbour. The matrix is a map. Its best cell is compared with the best cell of 1,000 worlds where the day's read is
shuffled between days: if the real best is not in the top 5%, no cell is called anything but a lean.

**Systems, each one test, no cell picked from the matrix:**
- **S1 Dalton tree** (one play a day): OD -> at 10:00 with the drive, stop 1 tick past the far end of the first 30 minutes. OTD -> BREAK at 10:00 only in the drive's direction.
  ORR -> FADE at the IB. OA inside value or range -> FADE at the IB; OA outside yesterday's range -> BREAK of the IB. Holds and targets as above.
- **S2 always-in** (Brooks): at 10:30 with the always-in side, stop 1 tick past the far side of the IB, hold to 15:55.
- **S3 go-with only**: OD -> as S1. Otherwise BREAK of the IB only on the always-in side; no fades. No trade when no side is set.
- **N noise area** (as published) on the same days, and **N split by the read** (which reads its $17,264 came from).
Neighbours for S1-S3 (never picked): stop at the range's middle / far side, exit 2R / hold, clock last entry 12:00 / 14:00.
Kept as worth a forward look only if: money in 2021-25 and both 2026 halves at 4/2 and 2021-25 at 8/4, beats 500 same-day random-side-and-time twins (p < 0.05), positive without its 10 best trades,
at least 70% of neighbours positive in 2021-25. Everything else is reported as it is. d-playbook has already seen that go-with beats fade here, so S3 is not fresh proof.

## Part 3. Practice: 60 blind days, Claude reading
- Charts: 3 earlier sessions in 30-minute candles + today to **10:30** in 5-minute candles, prior day high / low / close / value area, overnight high / low, VWAP. Prices are a random base + move x 1000 / ADR20.
  No date, weekday, news or name. Half are upside down. The key stays outside the repo until graded; its hash is committed.
- Call per day: day family (trend / normal variation / two-sided) with confidence, where the 15:55 price is against 10:30 (up / down, 1-5), and one play: long / short / none; market, stop entry or limit; stop; target or hold.
  Unfilled at 14:00 = no trade. Reason in one line.
- Three rounds of 20. Each round's calls are committed and pushed BEFORE that round is graded. Then the round is revealed, lessons are written, next round.
- Graded next to: the noise-area rule on the same 60 days (from 10:30 and as published), S1-S3 on the same days, the same orders with a coin flip for the side (10,000 times), and day-family base rates.
- 60 days can only show an edge of about 0.4 R or more. Anything smaller will be called "cannot tell".

## Report
For S1-S3 and N: trades a week, win %, PF, net $, $ a month, worst drop, losing months, by year, 2026 halves, worst fills, one bar late, without the 10 best, ES, fresh Builder 50K eval at 1 MNQ
(+$3,000, $2,000 end-of-day trailing, floor stops at +$100; 5-day blocks, one year) with the same trades with their average removed beside it. Every version counted.

## Addendum 1 (after parts 1-3 were graded, written before these runs)
The first-pass numbers of parts 1 and 2, the systems and the three practice rounds were seen. Now, each counted as a look, none can become a "pick" by itself:
- a. The key moves into the repo; S1-S3 and N are re-run on ALL days (the headline table).
- b. Practice orders with a coin flip for the side (entry, stop and target mirrored around the 10:30 price), 10,000 worlds; the same for only the market orders.
- c. Is "go with it" really different from "fade it"? Per-day difference BREAK minus FADE and BREAK minus PULLBACK, both clocks, t and share of 5-day-block resamples above zero.
- d. Noise-area money per day by read (13 contexts: open type, location, first range, IB width): best and worst context against 5,000 shuffles of the read between days.
- e. The no-trade list: S2, S3 and N on days with a small first 30 minutes (< 0.25 ADR), a first hour over 1.4 x normal (from my own round-2 lesson), no side in control. Described, not filtered into a pick.
- f. What the read does tell: rank correlation of the first range / IB with the range still to come and with the finished day's direction size.
- g. Two books, 1 MNQ each: N + S2 and N + S3 (2 more versions): $, worst drop, eval, how often they are on opposite sides at the same time (one account would net them out).
The playbook is S3 in words. It was fixed as S3 before the first run; S2 and N are shown beside it.

## Addendum 2 (written AFTER the first run of Addendum 1: corrections, not new ideas)
1. **Look-ahead in my own split, fixed.** The first run judged noise-area money by the width of the first hour (known 10:30) but counted noise trades entered from 10:00. Now a read known at 10:30 only judges trades entered from 10:30. The same fix was made in the no-trade list: S3's open drives are entered at 10:00, so they are left out where a 10:30 read does the judging.
2. **Added for comparison only:** the noise area at 2 micros, next to the "two books" rows, because two books at 1 micro each carry about the same size.
3. **Added checks (`test_lane.py`):** S2 and S3 counted a second time from the raw file with separate plain code, and every signal re-made after scrambling all later bars.

## Addendum 3 (written before its run, after REPORT.md was first pushed; asked for by the lead)
A fairer random check for S1, S2, S3: each trade is moved to a day 1-20 trading days later (never earlier), same entry time, same stop distance in points, RANDOM side; 4,000 worlds. Beside it, both on the
same day: own entry time with a random side, and the earlier random side + random entry time. Each is also shown before costs: a fair check must average about $0 there. The moved-later check is the judge. It can only take a claim away:
a rule that failed the bar still fails it.
