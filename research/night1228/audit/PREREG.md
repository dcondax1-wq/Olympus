# Lane audit: why so few LIT trades, and is the backtest wrong? (written before any run of this lane's tests)

Written 2026-12-28 ~22:40 ET. Already looked at before writing: today's LIT totals (657 trades, engine costs), data checks of the shared files,
the live-against-backtest list. No funnel $, no LIT-LITE number and no filter-off run had been made. Paper only.

**Already known, not repeated:** leave-one-out and looser versions (`moretrades`, `s-litfilters`), funnel by count (`lit/drought-2026-11-27`), every 2026 trade rebuilt by
separate code (`wave26/s-lit` part D), 450 random settings (`s-lit` addendum C), VIX band on true prices (12-20 levels lane). New here: $ per filter at REAL fills on 1 micro, all filters off at
once, and the bug hunt.

**Money rule for every table:** 1 MNQ, $1.90 a round trip, entry 4 ticks worse, stop / breakeven / cut / end-of-day exits 2 ticks worse, targets at their price.
Worst case 8 / 4. The engine's own cost ($1.40, 1 tick) is shown once for comparison.
**Periods:** 2021-25 (5-minute bars only) and each year; 2026 Jan-Jun; 2026 Jul-Dec 23 (also split at Oct 16). 2026 has been looked at many times: a check, not proof.
2026 is run on 1-minute execution (as live) AND on 5-minute execution (so it can be compared with 2021-25).

## 1. Funnel
Order as in the code: every sweep + shift setup -> 02:00-15:30 window -> depth 0.5 -> displacement 0.8 -> inducement -> Monday rule -> stop >= 8 -> stop <= 80 ->
target >= 1.5R -> filled (limit touched, small shift within 22 minutes) -> one trade a day.
(a) setups left after each step, per week. (b) Money after each step: LIT run with only the filters up to that step. (c) Each filter switched off alone, everything else as live.
Management switches off alone too: 15-minute cut, breakeven at 1R, 8R bank, small-shift entry, one a day.

## 2. Bug hunt (each with a file:line and its $)
Setups rebuilt with the future cut off (look-ahead); limit order of two setups on one day; stop gaps; targets only touched; 1m against 5m on the same 2026 days;
VIX band on true prices; entry one minute and one 5-minute bar late; cost levels.

## 3. Live against backtest
Every LIT backtest trade since 2026-10-19 matched by hand to the live rows (`tools/web_public/trading/trades.json`, `research/livegap/daily.json`). Missed money counted at 1 MNQ and at the ledger's size.

## 4. LIT-LITE (fixed now)
**LITE (the headline):** level = yesterday's high / low, last week's high / low, Asia 20:00-00:00 high / low, London 02:00-05:00 high / low. Price breaks a level, then a 5-minute bar closes back through the
open of the last run of candles into the extreme (the detector's shift, `engine/lit.py candidates(ref="cisd")`, unchanged). Buy / sell at the next bar's open, 02:00-15:30 ET. Stop 1 tick beyond the
sweep extreme. Target 2R. Out at 15:55. One position at a time, no daily limit. 1 MNQ; skip a stop wider than 125 points ($250). No depth, displacement, inducement, Monday, VIX, breakeven, 15-minute or minimum-stop rule.
**Neighbourhood, all shown, best cell never picked (20 cells):** target 1R / 1.5R / 2R / 3R / none x levels textbook / every LIT level x entry next open / LIT's limit at the shift level (30 minutes).
**CORE-LIT (3 runs):** live LIT with all tuned filters off (depth, displacement, inducement, Monday, 1m small shift, 15-minute cut, weekly half size), its entry, VIX target, breakeven and stop limits kept:
one a day; two a day; no limit.
**Checks on LITE and on the best CORE-LIT:** random entries (same day, side, stop size and exits, random time in the window; 300 draws), without the 10 best trades, one bar late, worst fills, ES (Apr 2025 on, MES, $5 a point),
Builder 50K eval from a fresh start at 1 MNQ against the same trades with their average taken out.
**It counts as good only if** it makes money at 4 / 2 in 2021-25 AND Jan-Jun AND Jul-Dec 2026, and beats random entries with p < 0.05 over all years. Otherwise it is reported as what it is.
**My guess before running:** many more trades (10+ a week) and a loss of roughly the costs.

Every run is counted in results.json.

**Correction (Dec 29):** the clock times written in this file were guesses and are wrong. The git commits are the record: plan 22:24 ET, first addendum 22:34 ET (committed before its follow-up runs),
second addendum 22:47 ET, committed **together with** its results, not before them.

## Addendum, 2026-12-28 ~22:50 ET (AFTER seeing the first results, so weaker evidence than the rest)
Seen already: switching off the 80-point stop limit makes 2021-25 $4,131 better, Jan-Jun 2026 $409 worse, Jul-Dec $3,402 worse. Two follow-ups, `extra.py`:
1. **Is any filter's money more than luck?** For each of the 13 filters: live minus filter-off per calendar month, months drawn again at random 5,000 times, 95% range, for 2021-25, 2026 and all years.
   13 filters are looked at together, so one or two outside zero by luck is normal; the count that matters is after the Holm correction.
2. **LIT with other stop limits**, all shown, none picked: 60 / 80 (live) / 100 / 125 / none, on 1m bars in 2026 and on 5m bars everywhere, 1 MNQ, with worst drop, worst fills, without the 10 best, one bar late and the
   Builder 50K at 1 MNQ. It is called good only if a limit makes money in all three periods at 4 / 2 on BOTH bar sizes. Expected: none does.

## Addendum 2, 2026-12-28 ~23:55 ET (question from the lead: the news calendar file)
`data/news/events.csv` has no CPI / jobs days before Oct 2023 and extra "high" days from Oct 2026. Questions: who reads it, was LIT tested without a news skip, did live skip or trade wrong days. `newsfile.py`, descriptive, no rule proposed:
(a) missing days counted against the bar-checked calendar of 12-20 (`research/quant/events/calendar_verified.csv`); (b) LIT at 1 MNQ as it runs / without CPI-jobs-FOMC days by the file / by the full calendar;
(c) LIT and ATLAS entries within 2 minutes of any "high" row (what the switched-off live guard would block); (d) live trades on the extra days. Skipping news days was already tested and rejected on 12-20 and is not re-opened.
