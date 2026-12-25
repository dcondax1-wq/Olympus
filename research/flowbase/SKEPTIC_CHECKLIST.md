# The skeptic's checklist (lane z-skeptic, Fri 2026-12-25)

I will run this on every claim graded A or B and on every $ number. Run it on yourself first: a mistake you find costs you a line, one I find
costs you the grade. Helper code: `research/flowbase/z-skeptic/kit.py` (real prices, day-block error bars, late-entry check, power).

## 1. Traps in THIS data (all measured today, not guesses)
| trap | the fact | what goes wrong |
|---|---|---|
| **NQ prices in `data/` are shifted** | every contract roll was added up: 2021-10 bars are **3,979 points too high**, 2024-01 about 3,038, 2026-01 about 1,076, 2026-08 about 572, 2026-11 about 277 (`data/NQ_rolls.json`) | round numbers, "price ends in 00", and % moves are wrong before the last roll. Use `kit.real_price()`. Point moves and ranges are fine |
| **The gap across a roll** | the shift removes it; prior-day levels stay comparable | do not take it off twice |
| **Volume changes unit** | after 2026-10-16 `NQ_5m/1m` volume is MNQ, about 5.5x NQ per bar; prices are MNQ too (wicks about 0.3 pt longer each side) | never z-score or compare volume across that date; "1 tick beyond" differs too |
| **Bar time = the OPEN of the bar**, unix seconds UTC | the 10:00 bar is known at 10:05 | using a bar's close at its own time stamp = 5 minutes of look-ahead |
| **UTC to New York** | 2026-08-24 and May-Oct = UTC-4; 2026-11-09 and Dec = UTC-5. Databento `ts_event` and Binance = UTC. Nasdaq ITCH time = nanoseconds since midnight **New York** | one hour off turns the open into 08:30 or 10:30. Proof: volume must jump at 09:30 |
| **`research/athena/of_bars5m.parquet` is not 91 sessions** | it holds **43** full US sessions (2026-09-28..11-26). The 91 need the monthly files on branch `night-1215-ofdata` (`research/night-1215/ofdata/store/*.ofp`) | say which one you used, and your real n |
| **ITCH days are a poor sample** | 7 to 8 of them sit in 3 weeks of December 2025. 2025-11-28 = half day (45 of 78 US 5m bars in our file, close 13:00) with an exchange-wide futures stop; 12-10 = Fed; 12-16 = jobs report 08:30; 12-18 = CPI 08:30 | no NQ **1-minute** bars before 2025-12-29, so only the 2026 days have them. Few days = description |
| **GEX, DIX, VIX close, VXN close of day D** | published after the close of D | usable from D+1. Same-day use = look-ahead |
| **ES 5m** | starts 2025-04-14; hole 2026-10-19..22 | no "2021-25" for ES |
| **Short days** | 48 NQ days have fewer than 78 US bars | "15:50" does not exist on a 13:00 close |

## 2. Look-ahead (the usual killer)
1. For each input: what is the clock time at which I could have known it? Write it beside the input.
2. Highs / lows / volume profile / "day range" / "trend day" / percentile cuts: from data up to t only, never the whole day or whole sample.
3. A sweep "that came back" is known when it has come back, not at the extreme. A 20-point move is known after 20 points.
4. Order book: read only after the last record of an exchange event; time = exchange time; then add our delay (our bots send 3 to 15 s after the
   signal, the best case is 0.25 s).
5. **Late-entry check (required for a money claim):** move the entry one bar later (or +5 s on ticks). An edge that disappears was in the fill.
6. **Shift check:** use the signal of the bar AFTER. If the result gets far better, find out where the future leaked in.

## 3. Costs
- One micro round trip = $1.90 + 1 tick ($0.50) on each of 2 fills = **$2.90 = 1.45 NQ points**. A mini tick is $5, a micro tick $0.50, a micro point $2.
- State the size with every $ ("per micro", "at $250 risk"). $ per year, per month and per trade are three different numbers.
- Costs measured from the real spread replace the tick, never the $1.90. Do not count the half spread twice, or leave it out by trading at the mid.
- Limit order: filled only when the queue ahead is gone or price trades through; a touch is not a fill. Count the trades you miss.
- "Saves $X" needs: trades a month x micros x saving. Take trades and size from a named file.

## 4. Sample
- **The unit is the day, not the second, bar or order.** 23,400 seconds of one day = 1 day. Error bars by day (or 30-minute blocks inside a one-day
  description). Overlapping windows are not separate trades.
- One day can never be more than C for a signal, whatever the p value. Mechanics of the exchange (queue order, refill) can be B.
- Needed trades for a verdict (80% power, 5% two-sided, R spread 1.3): edge 0.10R = 1,327 trades; 0.20R = 332; 0.30R = 148; 0.50R = 54.
- Drop the best 3 days and the best month: is there still money? Both halves? 2026 alone?
- Always beside the result: the same trades with a random side, at a random time on the same clock, and "always long".
- Win rate means nothing without payoff: a target twice as close as the stop wins 67% by luck.

## 5. Sign
- Aggressor: Binance `is_buyer_maker = true` means a **SELL** hit. Databento trade `side` = the aggressor (A = seller, B = buyer), but on an add /
  cancel row it is the side of the resting order. ITCH `E`/`C` executions carry the resting order's side, so the aggressor is the **opposite**; ITCH `P` carries no usable side.
- Proof line for RESULT.md: correlation of flow with the SAME bar's move must be clearly positive (ours is +0.46 on NQ 5m). Negative = sign flipped.
- Then "next bar" must be near zero (-0.01 on NQ 5m). A large next-bar number on 5m = suspect a time shift first.

## 6. Counting
- Every run counts: thresholds, horizons, sides, markets, "just looked at". Put them in `tests.csv`, also the failed ones, p left blank if none.
- Rule changed after the first look = a new test, marked "after the fact". The PREREG.md commit must be older than the first result commit.
- The 23 frozen rules: compare code to the PREREG text line by line. A rule with a changed number is a different rule.
- NQ flow sessions 2026-07-23..11-26 are in-sample forever: never "out of sample".

## 7. Already dead: say so, do not sell it again
Order flow as a LIT / ATLAS filter or exit (40+ versions) · first-hour delta trend (HC, HP: known, thin in 2026) · delta divergence and exhaustion fades · fade of a level touch ·
sweep that closes back inside, alone · VWAP band fades · ES leads NQ on 5m · SMT · NQ/ES pairs · last-half-hour momentum with or without gamma · 15:50 with the day's move ·
leveraged-ETF rebalancing 15:30 · month-end and dash for cash · overnight-inventory correction · 80% rule · gap fill · gamma regime switch · day-type model · opening-range breaks (many) · Claude reading blind charts.
Your number may confirm one of these. Then the claim is "known", with the old line as source.

## 8. Sources
- Open the link; the number in the claim must be on that page. Only the summary read = write "abstract only".
- Paper's market, years and horizon in the claim ("50 US stocks, 2010, 10 s"), never as if it were NQ.
- Same-moment fit (R2 65%) is not a forecast. The commonest wrong reading of this literature.
- A seller's or teacher's own record = C unless audited.

## 9. Grades I will allow
**A** only: NQ, out of sample, many days, after costs, survives the whole-wave luck correction. I expect zero or one. **B**: strong public evidence
opened by you, or years of data elsewhere, named as such. **C**: one day, one sample, an opinion. **D**: tested with enough trades to see it fail.
A losing 16-trade smoke is "waiting", not "false".

## 10. My answer per claim
**holds** (I got the same number) · **corrected** (true after a change: number, grade or words) · **broken** (wrong or not supported). One line of reason each,
in `research/flowbase/SKEPTIC.md` and `research/flowbase/corrections.jsonl`. "Not checked" is said when I could not rerun it.
