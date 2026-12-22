# Foundry wave 2, lane s-volbreak: volatility breakouts (PRE-REGISTRATION)

Branch `night-1222-s-volbreak`, written 2026-12-22 BEFORE any run. `research/foundry/WAVE_BRIEF.md` + `WAVE2_BRIEF.md` apply
(wave 2 wins: no trade-count rule, any holding time, STRONG / WATCH / FAIL tiers). Nothing below changes after a result is seen.
The verdict uses the MAIN set only; neighbours are sensitivity.

## What is new here (and why it is not a repeat)
Every volatility breakout tested before was a DAY trade flat by 16:00 (MFFU rule): Crabel stretch / NR7 / ID-NR4 ORBs
(foundry ORB 2026-12-21, popular classic 2026-11-23, famous published 2026-11-17), Williams open +/- k x range day version
(night 2026-11-30 factory-1 `f1_williams_vbo`), Keltner breakout on 5m (popular classic) and 15m Keltner squeeze (ATLAS
members 2026-11-18). Wave 2 allows overnight / multi-day holds, and the sources themselves are SWING rules: Crabel measured
follow-through over the next days, Williams exits on the "first profitable opening", Keltner's 10-day rule and the ATR
channel are daily trend systems. So every strategy below is the multi-day form as the source states it, on daily RTH bars.
None of these can be traded on an MFFU account (intraday only, flat 16:10, no weekends: `research/lit/mffu_rules.json`
overnight_weekend); prop_note says so on every row.

## Already rejected, NOT re-run (same data, same form)
- Williams volatility breakout, DAY version (open +/- k x prior RTH range, stop at the open, flat 15:55): 2026-11-30 night factory-1.
- Crabel stretch / NR7 / ID-NR4 opening-range breakouts flat 15:55: foundry ORB 2026-12-21 (PREREG 54fe96c06), 2026-11-17, 2026-11-23.
- Keltner breakout 5m intraday, 15m Keltner squeeze: 2026-11-23, 2026-11-18.
- Fisher ACD, Dual Thrust, 5m ORB: foundry ORB wave 1 (not touched here).

## Common rules (every strategy)
- Data: TradingView NQ1! / ES1! 5m in `data/` via `tools/quant/harness.py` (ET, back-adjusted, roll seams). Daily bars = RTH
  09:30-16:00 OHLC from the 5m bars (`H.day_table`). Signals use only COMPLETED daily bars. ES 5m starts 2025-04-14, so
  "ES over 2021-25" = ES 2025-04-14..2025-12-31 (the only ES span that exists; second market, untouched).
- Simulator: `H.simulate` on 5m bars, unchanged: $1.90 per micro round trip + 1 tick slippage every fill, stop checked before
  anything else inside a bar, gaps through the stop fill at the bar open, overnight bars checked (the position is held through
  the Globex session), never across a roll seam (forced exit at the last bar before it; no entry on the last bar).
  `one_at_a_time=True`: a new signal while a position is open is skipped.
- Stop-order entries (buy stop / sell stop at price P): the harness has no stop fill, so the fill is the OPEN of the 5m bar after
  the first RTH 5m bar whose high >= P (long) / low <= P (short) (the wave-1 trend lane's convention; a one-bar delay, usually
  worse on a breakout). If both sides trigger in the same 5m bar, the day is skipped (cannot tell which came first).
- Market-on-open entries: the 09:30 5m bar's open of the stated day.
- Time exits are `exit_time` = the open of a stated 5m bar (09:30 = the RTH open, 15:55 = the last RTH bar's open, i.e. flat at
  ~the RTH close). Exits that depend on later prices (first profitable open, a close back through a midline) are computed
  causally: the exit is at the first RTH open AFTER the condition is true on information known at that time.
- Size: $250 risk a trade, size follows the stop: qty = max(1, floor($250 / (planned stop distance pts x $/pt))) micros, the
  planned distance = |entry reference (trigger price or the 09:30 open) - stop|. A stop wider than $250 on 1 micro trades 1 micro
  (over-risk, counted as is). Every $ number is at this size. Prop numbers below use R x $250.
- Periods: `H.PERIODS` (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17).

## The 6 strategies (main set; neighbours = ONE main parameter one step down / up)

| id | name | source | rules (main) | neighbours |
|---|---|---|---|---|
| WVB | Williams volatility breakout, swing | Larry Williams, "Long-Term Secrets to Short-Term Trading" (1999), volatility breakout + the "first profitable opening" (bailout) exit | Range = prior RTH day H - L. Buy stop at today's RTH open + k x Range, sell stop at open - k x Range, k = 0.5 (Williams' examples span 0.5-1.0 x the prior range; 0.5 is the widely quoted default), active 09:30-15:55, first trigger of the day only. Stop 1 tick beyond the RTH open (the breakout's reference). Exit at the first later RTH open (09:30) that is in profit vs the fill (Williams' bailout); if none by the 10th later RTH open, exit at that open. | k 0.4 / 0.6 |
| NR7S | Crabel NR7 breakout, swing | Toby Crabel, "Day Trading with Short Term Price Patterns and Opening Range Breakout" (1990), NR7 | Setup day = an NR7 RTH day (its H - L the smallest of the last 7). Next RTH session only: buy stop 1 tick above the setup high, sell stop 1 tick below the setup low (OCO), 09:30-15:55. Stop 1 tick beyond the setup day's other side. Exit flat at 15:55 of the 3rd RTH session counting the entry day (Crabel's follow-through window spans 1-5 days; 3 = the middle). | hold 2 / 4 sessions |
| NR4S | Crabel NR4 breakout, swing | Crabel (1990), NR4 | As NR7S with an NR4 setup day (smallest range of the last 4). | hold 2 / 4 sessions |
| IDNR4S | ID/NR4 breakout, swing | Crabel (1990) inside day + NR4; Raschke & Connors, "Street Smarts" (1995), ID/NR4 | As NR7S with a setup day that is both an inside day (H <= prior H and L >= prior L) and an NR4. | hold 2 / 4 sessions |
| KC10 | Keltner 10-day moving-average rule | Chester Keltner, "How to Make Money in Commodities" (1960) | Mid = 10-day SMA of the typical price (H+L+C)/3; bands = mid +/- 10-day SMA of (H - L). A daily close above the upper band -> long at the next RTH open; a close below the lower band -> short at the next RTH open. Exit at the next RTH open after a daily close back through the mid (long: close < mid). Protective stop 1 tick beyond the signal day's other extreme (long: signal-day low - 1 tick). | length 8 / 12 |
| ATRC | ATR (modern Keltner) channel breakout | the modern Keltner channel (EMA 20 +/- 2 x ATR 10, StockCharts / L. Raschke default) | Mid = EMA 20 of the close; bands = mid +/- 2 x ATR(10) (Wilder ATR of daily RTH true range). Close above the upper band -> long next RTH open; below the lower -> short next RTH open. Exit at the next RTH open after a close back through the mid. Protective stop 1 tick beyond the signal day's other extreme. | multiplier 1.5 / 2.5 |

No targets (none of the sources gives one; the source's own exit is used, per the brief "stops and targets as the source says").

Variants: 6 strategies x (main + 2 neighbours) = **18 variants on NQ**. ES runs the 6 mains (second market, not selection).
Count reported to the lead = 18.

## Gauntlet (WAVE_BRIEF + WAVE2_BRIEF, unchanged)
- STRONG: net > 0 and PF >= 1.15 in every H.PERIODS period; placebo random side AND random time p < 0.05 (`H.placebo`, 200 draws
  each; time = same time of day on a random day +-20 calendar days, same hold length); deflated Sharpe >= 0.95 with
  n_variants = 18; ES net > 0 2025-04..12; both neighbours net > 0 2021-25; no month > 40% of total profit; prop numbers shown.
- WATCH: net > 0 in every period, PF >= 1.10 over 2021-25 and over 2026 combined (Jan 1 - Dec 17), raw placebo p < 0.10
  (side or time), both neighbours net > 0 2021-25.
- Else FAIL (a dated line in docs/TESTED_AND_REJECTED.md).
- Shown on every row: trades/week, PF, net $, $/month, max DD $, win %, Builder 50K ($3,000 target, $2,000 EOD trailing locking at
  +$100, $1,000 soft daily stop, $91.80) and 25K ($1,500, $1,000, $600; $63 / $43) pass odds (rolling start every trading day; no
  limit and within 40 days) + median days, closed-trade P&L booked on the exit day (open overnight losses are not seen: these are
  hypothetical, MFFU does not allow the holds), correlation with live LIT / ATLAS daily $ (`H.corr_with_current`).
- prop_note: "needs overnight + weekend holds: no MFFU account allows it (intraday only, flat 16:10 ET)".

## Re-run when the 1-minute history lands
`python -X utf8 research/foundry/s-volbreak/run.py --tf 1m` (uses `H.simulate_1m` / `H.placebo_1m` when the NT 1m history exists;
same signals, the stop-order fill moves to the 1m bar after the trigger). Plain run on 5m: `python -X utf8 research/foundry/s-volbreak/run.py`.
