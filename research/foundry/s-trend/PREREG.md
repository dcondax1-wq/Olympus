# Foundry wave 2, lane s-trend: SYSTEMATIC TREND FOLLOWING (CTA style), pre-registration (2026-12-22, branch night-1222-s-trend)

Written and committed BEFORE any run. Rules and parameters below are fixed; nothing changes after a result.
Briefs: `research/foundry/WAVE_BRIEF.md` + `research/foundry/WAVE2_BRIEF.md` (wave 2 wins). Paper research only.

## Why this is not a repeat
Wave 1 (`research/foundry/trend/`) and the 2026-12-07 quant round (`research/handoff/2026-12-07/quant/trend.md` V1-V3, V7) tested
Turtle 20/55, Donchian 20 on 1h and TSMOM **only as day trades** (flat 15:55, or a daily signal traded inside one RTH session).
That is not how a CTA runs them: the Turtles, Clenow and Supertrend users hold for days to months and the money is in the few long
holds. Wave 2 allows any holding time (WAVE2 rule 2), which materially changes the test (WAVE rule 3: "re-test on new rules").
So every strategy below is the **multi-day, hold-through-the-night** form. Day-flat forms are NOT re-run (already rejected:
2026-12-07 V1/V2/V3/V7, 2026-11-17 TSMOM, 2026-11-23 Donchian 20/10 5m).

## Common rules
- Data: TradingView NQ1! / ES1! exports in `data/` (back-adjusted, additive; `data/*_rolls.json`) via `tools/quant/harness.py`
  `load_bars(sym, "1h")` = full CME session 1h bars (18:00 ET start). NQ 2021-10-17 -> 2026-12-21; ES only 2025-04-13 -> 2026-12-21.
- Bars per time frame: **1h** = the file; **4h** = 1h bars grouped in 4h blocks of the CME day starting 18:00 ET (18-22, 22-02,
  02-06, 06-10, 10-14, 14-17); **daily** = 1h bars grouped by CME trading day (open = 18:00 open, close = 17:00 settle-ish close).
- Indicators use closed bars only. ATR / N = Wilder-style true range average as each source says (Turtle N = 20-period
  Wilder average of TR; Clenow ATR(100) simple mean of TR; Supertrend ATR(10) Wilder).
- Execution simulator (own, `research/foundry/s-trend/run_strend.py`, since the harness is 5m and day-flat): walks **1h bars**.
  - "Stop-order" levels (breakout entries, stops, channel exits): filled the first 1h bar whose high >= level (buy) / low <= level
    (sell), at max(level, bar open) for a buy / min(level, bar open) for a sell (a gap through fills at the open).
  - "On close" signals (Clenow entry and trailing exit, Supertrend flips): fill at the open of the next 1h bar after the signal
    bar closes.
  - If an exit level and an entry level are both touched in one 1h bar, the exit is taken first; a new entry can happen from the
    next 1h bar on.
- Costs: $1.90 per micro round trip + 1 tick slippage on every fill (entry, exit). Rolls: positions are HELD through a roll
  (back-adjusted prices); every roll seam crossed while in a position costs one extra round trip ($1.90 + 2 ticks).
- One position at a time per strategy (long or short), no pyramiding (Faith's Turtles add up to 4 units at +1/2 N; not used here:
  the wave fixes size by the stop, $250 risk a trade).
- Size: R = |entry - initial stop| (points). Every trade is reported per 1 micro ($) and in R; "$ at $250 risk" = R x $250
  (fractional micros; the real minimum risk of 1 micro is reported separately because a 2N daily stop on NQ is ~$1,000+ a micro).
- Open trades at a period's end: a trade belongs to the period of its ENTRY day; a trade still open at 2026-12-17 is closed at
  that day's last 1h close for the tables.
- Daily P&L for drawdown / DSR / correlation / evals = **mark-to-market** at each CME day's last 1h close.
- Holds: every strategy here holds overnight and over weekends. MFFU (every account: Builder, Rapid, Pro, eval + sim funded) is
  intraday only, flat 16:10 ET, no weekend holds (`research/lit/mffu_rules.json` "overnight_weekend"), so prop_note =
  "needs overnight holds: no MFFU account allows it". The eval odds below are therefore hypothetical (shown because the brief asks).

## Strategies (main parameters from the source; neighbours = one step down / up of ONE main parameter, sensitivity only)

### C1 Turtle System 1, daily (Curtis Faith, *Way of the Turtle*, 2007, ch. on the Turtle rules)
- Entry: buy stop at the highest high of the prior 20 daily bars / sell stop at the lowest low of the prior 20 (live intraday).
- Filter (Faith, System 1): skip the breakout if the last System-1 breakout signal (taken or not) would have been a winning trade
  (a "would-have" trade = same entry, 2N stop, 10-day exit). Faith's 55-day failsafe override is not used (that is System 2).
- Initial stop: entry -/+ 2 N (N = 20-day Wilder ATR at the entry day's open). Exit: sell stop at the lowest low of the prior
  10 daily bars (long) / buy stop at the highest high of the prior 10 (short); the stop is whichever is closer to price.
- Main entry 20 (exit 10); neighbours entry 15 / 25 (exit 10, stop 2N unchanged).

### C2 Turtle System 2, daily (Faith, same chapter)
- Entry 55-day breakout (stop order, both sides), no skip filter. Initial stop 2 N. Exit: 20-day opposite breakout (stop order).
- Main entry 55; neighbours 50 / 60 (exit 20, 2N).

### C3 Clenow core trend model, daily (Andreas Clenow, *Following the Trend*, 2013, ch. 4 "Constructing Diversified Trend Following Models")
- Trend filter: 50-day EMA > 100-day EMA = longs only; 50 < 100 = shorts only.
- Entry: a daily CLOSE at the highest close of the last 50 days (long, filter up) / lowest close of 50 (short, filter down);
  enter at the next 1h bar open.
- Exit: trailing stop 3 x ATR(100) from the highest close since entry (long) / lowest close (short), checked on daily closes,
  exit at the next 1h bar open. Initial risk R = 3 x ATR(100) at entry (the same stop from the entry price; also checked on closes).
- Main trailing multiple 3; neighbours 2.5 / 3.5.

### C4 / C5 / C6 Supertrend (Olivier Seban; ATR(10), multiplier 3 = the common default of the published indicator)
- Basic bands: (H+L)/2 +/- m x ATR(10); standard final-band ratchet rules. Trend flips up when a close is above the final upper
  band, down when a close is below the final lower band.
- Always in the market (stop and reverse): at a flip, close the old position and open the new side at the next 1h bar open.
  Initial risk R = |entry - Supertrend line at the flip bar|. No other stop or target.
- C4 daily, C5 4h, C6 1h. Main m = 3; neighbours m = 2.5 / 3.5 (ATR 10 fixed).

### C7 / C8 Turtle System 1 rules on 4h and 1h bars, held multi-day (Faith rules applied to a faster bar; Donchian channel)
- Exactly C1 (20-bar stop-order breakout, System-1 skip-after-winner filter, 2 N stop with N = 20-bar Wilder ATR of that bar,
  10-bar opposite exit), on 4h bars (C7) and 1h bars (C8). Positions are held across sessions.
- Main 20; neighbours 15 / 25.

## Gauntlet and numbers (WAVE_BRIEF + WAVE2 changes)
- Periods = `H.PERIODS`: 2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17 (+ ALL). Per period: trades, trades/week,
  PF, net $ (at $250 risk), $/month, max DD $ (mark-to-market daily, within the period), win %.
- Placebos (own simulator, 200 draws each, seed 7):
  - side: same entry and exit times, random side; P&L = side x (exit - entry) in points minus costs, / the trade's own R.
  - time: same side and same holding length (in 1h bars) and the same R, entry moved to a random 1h bar of the data (exit the
    same number of bars later, no stop).
  - p = share of draws with total R >= the real total R.
- DSR: `H.deflated_sharpe(daily MTM $, n_variants = 32)`.
- ES: same rules, main parameters, on ES; ES only exists from 2025-04-13, so "ES 2021-25" = ES Apr-Dec 2025 (2026 shown too).
  Long-lookback rules (C2 55-day, C3 100-day ATR / EMA) start after their warm-up, so their ES sample is short (said in RESULT).
- Month share: the largest single calendar month's net / total net (2021-10..2026-12-17).
- Evals (hypothetical, MFFU does not allow these holds): daily MTM at $250 risk; Builder 50K: +$3,000 target, $2,000 EOD
  trailing drawdown locked at +$100; Builder 25K: +$1,500, $1,000 trailing locked at +$100. Start every trading day 2021-10-18
  -> 2026-12-17, report pass % and median trading days to pass. Prices 50K $91.80, 25K $63 / $43, Rapid 25K $97.20.
- Correlation with live LIT / ATLAS days: `H.corr_with_current(daily MTM $)`.
- STRONG / WATCH / FAIL exactly as WAVE2_BRIEF rule 3.

## Variant count
8 strategies x (main + 2 neighbours) on NQ = 24, + 8 ES mains = **32**. n_variants for DSR = 32.

## Re-run on new data
`python -X utf8 research/foundry/s-trend/run_strend.py` (all) or `--data <folder>` (sets QUANT_DATA before the harness loads).
The rules need only 1h bars; when the PC's 2021-25 ES history lands in `data/ES_1h.csv`, the same command re-runs everything
and the ES check covers 2021-25 in full.

---------------------------------------------------------------------------------------------------------------------------------
## ADDENDUM A (2026-12-22, lead note; committed BEFORE any session-form run): the JUDGED form is the MFFU-fitting session form
The lead (session_0157...) confirmed from `research/lit/mffu_rules.json` 'overnight_weekend': MFFU closes every position at 16:10 ET
and allows no weekend hold, but a position MAY run from the 18:00 ET session open through the night to 16:10 ET (one CME session).
The multi-day results already run (commit f5bc81b5) become REFERENCE rows only (prop_note: does not fit). The verdicts are made
on the session form below. Strategy rules and parameters (C1-C8, mains and neighbours) are unchanged.

### Session form "<id>s" (one rule for all 8 strategies)
- The strategy runs exactly as pre-registered above (its signals, stops and exits = the "system position").
- The ACCOUNT holds the system position only inside a CME session: it is flat at the close of the last 1h bar that starts before
  16:00 ET (the 15:00-16:00 bar; = 16:00 ET, before the 16:05 cut) every day incl. Friday, and, if the system position is still
  open, re-enters the same side at the OPEN of the next session's first 1h bar (18:00 ET; Sunday 18:00 after a weekend).
- A system entry that happens in the 16:00-17:00 bar (outside the session) is taken at the next 18:00 open. A system exit that
  happens after the account is already flat for the day closes nothing (the account simply does not re-enter).
- Each session piece = one round trip: $1.90 + 1 tick slippage on its entry and its exit. Rolls happen while flat: no roll cost.
- Size: fixed per system trade, $250 / the system trade's initial R (the stop of the system trade; the system's stop / exit
  level stays the account's protective stop). A system trade's P&L = the sum of its session pieces.
- Trades/week = system trades; pieces/week also reported. PF / win % per system trade.
- Placebos for the session form: side = random side per system trade on the same session pieces; time = same side, same
  holding length in 1h bars, random start bar, P&L = the in-session move (open-to-open minus the 16:00 -> 18:00 gaps crossed)
  minus one round trip per session crossed.
- DSR n_variants = **64** (32 session-form runs judged + the 32 multi-day reference runs already made).
- prop_note for the session form: "fits MFFU: holds overnight inside one CME session, flat 16:00 ET daily, no weekend";
  half days (13:00 / 13:15 close) are NOT handled by the 1h bars (a few days a year; said in RESULT).
