# EMPIRE breakout: a wild-swing strategy for the weeks LIT is starved (pre-registered 2026-11-30, BEFORE any run)

Why: research/lit/drought-2026-11-27 showed LIT's stop cap kills 40-56% of its setups when NQ's 5m ATR is ~1.5-2x normal
(Oct 15-Nov 26: 7 trades). Wanted: a day-trade that earns in exactly those weeks and is uncorrelated with LIT / ATLAS.
Research only. Nothing live changes. Paper only.

## Data, costs, sizing (fixed now)
- NQ 5m `data/NQ_5m.csv` (TradingView NQ1! to 2026-10-16, NinjaTrader MNQ after; price only, volume not used), 2021-10-18 .. 2026-11-27.
- Times ET. RTH 09:30-16:00. Overnight (ON) = 18:00 prior day .. 09:25 bar.
- Executed on MNQ: $2/pt, commission $1.40 a micro round trip, 1 tick (0.25) slippage on entry AND on every exit.
- Entry = the open of the bar after the signal bar (+ slippage). Same-bar stop/target both hit = stop (worst case).
- Size: $400 risk a trade (Builder 50K eval; = MLL $2,000 / 5), micros = floor(400 / (stop pts x $2)), max 40.
  Stop < 8 pts or > 200 pts (0 micros) = no trade. One trade a day max. Flat by 15:55 (MFFU flat by session close).
- Stops 1 tick beyond a structure extreme (named per variant), size follows the stop, one target.

## The ATR regime gate (causal, known at 09:30)
- `atr5` of a session = mean 5m true range over its RTH bars. `ratio` = mean atr5 of the 5 prior sessions / median atr5 of the
  250 sessions before those (min 60). **High regime = ratio >= 1.25.** (Drought Oct 15-Nov 26 should read high; reported.)

## Variants (5, Holm over 5)
- **V1 ORB30-hi:** gate high. Opening range = 09:30-09:59 high/low. First 5m CLOSE beyond it between 10:00 and 11:55 ->
  enter that way. Stop 1 tick beyond the OR midpoint. Target 2R. Time exit 15:55.
- **V2 ORB15-hi:** gate high. OR = 09:30-09:44. First 5m close beyond it 09:45-11:55. Stop 1 tick beyond the breakout bar's
  opposite extreme. Target 2R. Time exit 15:55.
- **V3 Trend30-hi:** gate high. At the 09:55 bar close: move = close - 09:30 open. If |move| >= 0.25 x prior-day daily ATR14
  (from the 5m file, RTH+ON day 18:00-17:00) and the close is in the outer 25% of the 09:30-09:59 range on the move's side ->
  enter with the move. Stop 1 tick beyond the 09:30-09:59 opposite extreme. Target 3R. Time exit 15:55.
- **V4 Trend60-hi:** as V3 but measured at the 10:25 bar close over 09:30-10:29, |move| >= 0.35 x daily ATR14, stop 1 tick
  beyond the 10:00-10:29 opposite extreme (last 30 min = the pullback low/high). Target 3R. Time exit 15:55.
- **V5 ONX-hi:** gate high. ON range (18:00-09:25 high/low). First 5m close beyond it 09:30-11:55 -> enter that way. Stop 1
  tick beyond the breakout bar's opposite extreme. Target 2R. Time exit 15:55.
- Info only (not counted, not pickable): each variant with the gate off, to show whether the gate does the work.

## Judge (owner's rule, fixed now)
- Spans: PICK = 2026-01-01..06-30. CHECK = 2026-07-01..11-27 (Jul-Nov) and 2021-10-18..2025-12-31 (2021-25).
  Info: drought 2026-10-15..11-27 (post hoc: it suggested the idea).
- Pick = the variant with the highest PICK net $ among those with PICK PF >= 1.2 (none -> verdict NO).
- PASS (the pick) only if in Jul-Nov AND 2021-25: net $ > 0, PF >= 1.2, max DD > -$4,000; and Holm p < 0.05.
- Significance: one-sided sign-flip permutation (10,000) on the per-trade $ of the CHECK spans together (out of pick), Holm
  over the 5 variants.
- Trades/week: report overall AND per high-regime week. A gated strategy is allowed < 2/wk overall (it is a drought
  filler); it must stay <= 5/wk in a high week (one a day).
- Report per span: trades, trades/wk, PF, net $, $/month, max DD, eval pass % (Builder 50K, fresh eval on every session,
  60-session horizon, `engine.analytics.simulate_eval`), median days to pass.
- Portfolio value: Pearson correlation of daily $ with LIT (live `live_model.json` "lit", `lit.run_x`, all sessions) and
  ATLAS (`research/lab/combo_account_trades.json` rows "A" at $250 risk a trade, to 2026-10-16); $ made on LIT-idle days
  (no LIT trade) per span, and in the drought; and what LIT + the pick do together on the Builder 50K (sum of daily $).
- If the factory (branch empire-factory, research/factory/SPEC.md) is on origin, the best variant is also written as a spec.
- Expected answer: probably NO (docs/TESTED_AND_REJECTED: ORB / IB / gap-and-go / first-hour trend each won one span and lost
  another, ungated). New here: the high-ATR gate and the LIT-idle portfolio lens.
