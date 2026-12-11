# WAVE 1211 lane freq-b: pre-registered design (committed BEFORE any result is looked at)

Goal (owner 2026-12-10): a NEW strategy from the owner's tools (EMAs, MACD, support/resistance) that trades >= 5 times a week
at ANY hour, proven on BOTH 2026 halves AND 2021-25. Paper research only.

## What is different from earlier rejections (docs/TESTED_AND_REJECTED.md)
- 2026-11-23 "9/21 EMA pullback" (popular classic): RTH only, no HTF filter, max 3/day. Here: ALL hours 18:00-15:30 ET,
  1h trend filter, ribbon stack, structure stop.
- 2026-11-24 no-time-windows: that removed windows from LIT/ATLAS; here new entry rules built for all hours.
- Break-retest limits at prior-day levels (edge2 11-21, RTH, $250): here 1h swing pivots + PDH/PDL + ONH/ONL, all hours,
  close-confirmed retest, trend-filtered variants, and an EMA + MACD + level confluence family (new).

## Data / execution (fixed)
- NQ1! 5m (data/NQ_5m.csv, back-adjusted, futures only), 1h EMAs from data/NQ_1h.csv (only the last CLOSED 1h bar is used).
- Trading day = CME day starting 18:00 ET. Entries 18:00-15:30 ET (any hour), all positions flat at the 15:55 bar open.
  No entries Sat/Sun bars outside the CME week. One position at a time per variant, max 4 entries per CME day.
- Signal on a 5m bar close -> market at the next bar open + 1 tick. Stop fills at stop (or the open if gapped) - 1 tick.
  Target = limit, needs a trade-through by 1 tick... (simplified: high >= target for longs fills at target). Stop and target in
  the same bar = stop. Flat exit at the 15:55 open - 1 tick.
- Cost BASE: $1.90 round turn per micro + the 1-tick slippage each side above. STRESS (reported, not a gate): +4.9 ticks per
  entry extra (ATLAS measured, research/aegis/AEGIS_SUMMARY.md item 4).
- Size: MNQ micros ($2/pt), risk $250 a trade (25K) / $500 (50K): micros = floor(risk / (stop_pts*2)); if 0 -> skip the trade.
  Stop distance clipped: skip when stop < 0.3 x ATR14(5m) or > 3 x ATR14(5m).
- HTF trend (1h, last closed bar): UP = close > EMA50 and EMA20 > EMA50; DOWN mirror; else none.

## Families and variants (24 in all; nothing else will be run as a candidate)
F1 EMA RIBBON PULLBACK (6 = ribbon {8/13/21, 9/21/50} x target {1.5R, 2R, 3R})
  Long: 1h UP; 5m EMAs stacked fast > mid > slow on the prior bar; a bar in the last 3 bars has low <= EMA-mid (pullback into
  the ribbon) with every close of those bars above EMA-slow; trigger bar closes above EMA-fast and above the prior bar high.
  Stop 1 tick below the lowest low of the last 5 bars. Short mirror.
F2 MACD CROSS WITH HTF FILTER (6 = zero-line rule {cross must be below 0 for longs / above 0 for shorts, any} x target)
  MACD(12,26,9) on 5m: MACD line crosses above signal on the bar close, 1h UP -> long. Stop 1 tick below the 10-bar low.
F3 S/R FLIP, BREAK AND RETEST (6 = HTF filter {on, off} x target)
  Levels: confirmed 1h swing pivots (2 bars each side) of the last 5 CME days, prior CME day H/L, overnight (18:00-09:30) H/L
  once 09:30 passes. Break: a 5m close beyond the level by >= 0.1 ATR. Retest within the next 24 bars: a bar trades back to
  the level (+-0.1 ATR) and CLOSES on the break side -> entry. Stop 1 tick beyond min(retest bar low, level - 0.25 ATR).
  One use per level per direction.
F4 EMA + MACD + LEVEL CONFLUENCE (6 = MACD rule {histogram rising, MACD cross within 3 bars} x target)
  F1 (ribbon 9/21/50) pullback trigger AND the pullback low within 0.5 ATR of an F3 flipped level (support for longs) AND the
  MACD rule. Stop as F1.

## Splits, pick, pass rule
- H1 = 2026-01-01..06-30 (PICK), H2 = 2026-07-01..12-03 (CHECK), REF = 2021-10-18..2025-12-31 (CHECK, 5m).
- Pick = the variant with the highest H1 net $ among those with >= 5 trades/week in H1. Only the pick is judged.
- PASS needs ALL of: H2 PF > 1.10 and net > 0; REF PF > 1.05 and net > 0 with >= 3 of 5 calendar years (2021 partial counts
  with 2022) positive; >= 5 trades/week in every span; sign-flip placebo (same entries/stops/targets, random side, 200 runs)
  p < 0.05 on H2+REF combined; Bonferroni note: 24 variants were tried, so a variant that only "passes" H1 is a REJECTION.
- Also count how many of the 24 pass all three spans at PF > 1.05 (multiple-testing context).
- Report per span: trades/week, win %, PF ($), net $, $/month, max DD $; and eval speed on Builder 25K (+$1,500, $1,000 EOD
  trailing, floor stops at +$100, open losses count via each trade's adverse excursion, $600 soft daily stop) at $250 risk and
  Builder 50K (+$3,000, $2,000, $1,000 soft) at $500 risk: start on every trading day, median trading days to pass, pass % and
  fail % within 10 and 30 trading days.
