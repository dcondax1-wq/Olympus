# Foundry lane: TREND AND INTRADAY MOMENTUM, pre-registration (2026-12-21, branch day-1221-f-trend)

Written and committed BEFORE any run. Rules and parameters below are fixed. Nothing is changed after a result.
Brief: `research/foundry/WAVE_BRIEF.md`. Paper research only.

## Common rules (all strategies run here)
- Data: TradingView NQ1! / ES1! exports in `data/` via `tools/quant/harness.py` (5m bars, back-adjusted, roll seams respected).
  NQ 2021-10-18 -> 2026-12-17. ES 5m exists only from 2025-04-14: the ES check is ES 2025-04-14 -> 2025-12-31 (+ 2026 shown).
- Costs: $1.90 per micro round trip + 1 tick slippage per fill (harness defaults). 1 micro per signal in the period tables.
- Session: entries 09:30-15:00 ET only; every position flat at 15:55 ET (MFFU flat by 16:10, the bots flat 15:55).
  One position at a time per strategy (harness `one_at_a_time=True`).
- Stop-order entries (buy stop / sell stop at a price P): the 5m harness has no stop-entry fill, so the fill is the OPEN of the
  5m bar AFTER the first 5m bar whose high >= P (long) / low <= P (short), if that bar starts before the order expires. This is a
  one-bar delay vs a real stop fill (usually worse on a breakout). With 1-minute bars the delay shrinks; the re-run command is below.
- Indicators: Wilder ADX / +DI / -DI (Wilder smoothing), EMA = standard exponential (span n, adjust=False). Indicators use only
  closed bars (no look-ahead). "Daily" = RTH daily bars built from the 5m RTH bars (09:30-16:00).
- Stops: as the source says; if it gives none, 1 tick beyond the setup's extreme. Targets: as the source says; none = flat 15:55.
- Prop fit: every trade is sized to risk $250 (R x $250, costs in R). Builder 50K eval: +$3,000 target, $2,000 EOD trailing
  (locks at +$100), $1,000 soft daily stop. Builder 25K: +$1,500, $1,000 trailing (locks +$100), $600 soft daily stop.
  Rolling start every trading day 2021-10-18 -> 2026-12-17; report pass % and median trading days to pass.
  Prices: 50K $91.80, 25K $63 / $43 (owner's prices).
- Gauntlet = WAVE_BRIEF.md (net > 0 and PF >= 1.15 in every H.PERIODS period, placebo side and time p < 0.05 (200 each),
  DSR >= 0.95 with n_variants = this lane's count, ES 2021-25 (= Apr-Dec 2025 here) net > 0, both neighbours net > 0 2021-25,
  no month > 40% of total profit, 2-4 trades/week or labelled as a filter/add-on).

## A. Already rejected on the same data: NOT re-run (rule 3)
The new 1-minute 2021-25 history does not materially change any of these (their signals are 30-minute, daily or 1h returns
and their fills are market orders at bar opens). The only new data for them would be ES 2021-25 daily, and every one already
failed on NQ itself, so ES cannot rescue them.

| id | strategy | source | already rejected (docs/TESTED_AND_REJECTED.md) |
|---|---|---|---|
| T01 | Intraday momentum: first half-hour return (prior close -> 10:00) predicts the last half-hour | Gao, Han, Li, Zhou (2018, JFE) | 2026-11-17 famous published (wrong sign 2021-25, t -2.2); 2026-12-07 trend lane V6 (PF 0.87/0.71/1.40/0.70); 2026-12-15 regime-trend IMOM |
| T02 | Late-day / market-on-close momentum (rebalancing flow, 15:30-16:00 with the day's move) | Baltussen, Da, Lammers, Martens (2021, JFE) | 2026-12-07 V4/V5 (PF 0.97/0.62/0.86/0.77); 2026-11-24 pro edges (EOD rebalancing, 2021-25 PF 0.67) |
| T03 | Time-series momentum 12-1 month (and 20/60-day), day-trade form on NQ | Moskowitz, Ooi, Pedersen (2012, JFE) | 2026-11-17 (12-month and 20/60-day TSMOM); 2026-12-07 V7 (2025 -$6,189) |
| T04 | Turtle System 1 (20-day) / System 2 (55-day) breakout, 2N stop, 10/20-day exit | Curtis Faith, Way of the Turtle (2007) | 2026-12-07 V1/V2 (2021-24 PF 0.85/0.78; 2025 0.65/0.58; time placebo p 0.96) |
| T05 | Donchian 20/10 channel breakout intraday (5m) and on 1h | Donchian / Faith | 2026-11-23 popular classic (5m); 2026-12-07 V3 (1h, PF 1.01-1.11, p 0.31/0.24) |
| T06 | 9/21 EMA trend pullback | common teaching | 2026-11-23 popular classic |
| T07 | Noise-area intraday momentum | Zarattini, Aziz, Barbon (2024) | 2026-10-26 diversifier search (real but not a prop strategy alone); 2026-12-17 C06 NQ+ES basket killed |

## B. New strategies run here (each: main + 2 neighbours on NQ, main on ES)

### N1 Holy Grail, 15-minute RTH bars
Source: Laurence Connors & Linda Bradford Raschke, *Street Smarts* (1995), "Holy Grail". Raschke applies it on any time frame;
15m is her common intraday use.
- 15m RTH bars (09:30-16:00) built from 5m; ADX(14), +DI/-DI(14), EMA(20) continuous across days.
- Long setup on 15m bar t (the touch bar): ADX(t-1) > 30 AND ADX(t-1) > ADX(t-2) (strong and rising) AND +DI(t-1) > -DI(t-1)
  AND low(t) <= EMA20(t) (price retraces to the 20 EMA).
- Entry: buy stop 1 tick above high(t), valid for the next 15m bar only (a new touch bar makes a new order).
- Stop: the newly formed swing low = low(t) - 1 tick (the lowest low of the touch bar; if the entry bar trades lower first the
  order is still valid). Target: the most recent swing high = highest high of the 20 15m bars before t. Skip if target <= trigger.
- Short = mirror (-DI > +DI, high(t) >= EMA20, sell stop 1 tick below low(t), stop high(t) + 1 tick, target lowest low of 20 bars).
- Main ADX 30; neighbours ADX 25 / 35.

### N1d Holy Grail, daily signal, traded intraday (day-flat)
Same source, the book's own daily time frame; MFFU-legal as a day trade.
- Daily RTH bars; ADX(14), DI(14), EMA(20). Setup day D-1: ADX(D-2) > 30 and rising (ADX(D-2) > ADX(D-3)), +DI > -DI at D-2,
  low(D-1) <= EMA20(D-1).
- Day D: buy stop 1 tick above high(D-1), valid 09:30-15:00. Stop: low(D-1) - 1 tick. Target: highest high of the 20 days
  before D-1. Skip if target <= trigger or stop distance <= 0. Flat 15:55. Short mirror.
- Main ADX 30; neighbours 25 / 35.

### N2 ADX Gapper
Source: Connors & Raschke, *Street Smarts* (1995), "ADX Gapper".
- Daily RTH: ADX(12) at D-1 > 30. Long if +DI(12) > -DI(12) at D-1 and today's RTH open < prior RTH low (gap below).
  Buy stop at the prior RTH low (+0, as the book), valid 09:30-15:00. Stop: today's RTH low so far at the moment of entry
  (lowest low of the RTH 5m bars up to and including the crossing bar) - 1 tick. No target in the book for the day trade:
  flat 15:55. Short mirror (-DI > +DI, open > prior high, sell stop at prior high, stop = today's high so far + 1 tick).
- Main ADX 30; neighbours 25 / 35.

### N3 Momentum Pinball
Source: Connors & Raschke, *Street Smarts* (1995), "Momentum Pinball".
- LBR/RSI = 3-period RSI (Wilder) of the 1-day rate of change (RTH close - prior RTH close), computed at D-1's close.
- If LBR/RSI(D-1) < 30: day D, buy stop 1 tick above the first-hour high (09:30-10:30), valid 10:30-15:00;
  stop = first-hour low - 1 tick. If > 70: sell stop 1 tick below the first-hour low; stop = first-hour high + 1 tick.
- Book exit: close (hold overnight if profitable: not allowed at MFFU) -> flat 15:55. No target.
- Main 30/70; neighbours 25/75 and 35/65.

### N4 Trend day after the first hour
Source: Linda Raschke's trend-day rules (LBR Group trend-day checklist; *Street Smarts* trend-day notes): a trend day opens at one
extreme and closes at the other; the first-hour clue is an open at one end of the first-hour range with the market trading
away from it and holding at the other end.
- At 10:30 with first-hour (09:30-10:30) high FH, low FL, range R = FH - FL, RTH open O, 10:25 bar close C:
  long if (O - FL) <= 0.15 R and (FH - C) <= 0.15 R; short if (FH - O) <= 0.15 R and (C - FL) <= 0.15 R.
- Entry: market at the 10:30 bar open. Stop: 1 tick beyond the first-hour extreme at the open's end (long FL - 1 tick).
  No target (a trend day closes at its extreme): flat 15:55.
- Main 0.15; neighbours 0.10 / 0.20.

### N5 Elder Triple Screen, intraday
Source: Alexander Elder, *Trading for a Living* (1993) / *Come Into My Trading Room* (2002): factor of five between screens;
intraday = hourly tide, ~15-minute wave.
- Screen 1 (tide): 1h RTH bars, MACD(12,26,9) histogram; up if hist(last closed 1h) > hist(the one before), down if <.
- Screen 2 (wave): 15m RTH bars, Force Index = (close - prior close) x volume, EMA(2) of it. Long setup on 15m bar t if tide up
  and EMA2(FI)(t) < 0; short if tide down and > 0.
- Screen 3 (ripple): buy stop 1 tick above high(t), valid for the next 15m bar only. Stop: min(low(t), low(t-1)) - 1 tick
  (Elder: below the low of the setup bar or the previous one, whichever is lower). Exit: flat 15:55 (Elder's channel target and
  trailing are not used; one exit only).
- Main FI EMA 2; neighbours: raw FI (span 1) / EMA 3.

## Variant count
6 strategies x (main + 2 neighbours) on NQ = 18, + 6 ES mains = 24 runs. n_variants for DSR = 24 (the lead adds the wave total).
Part A: 0 new runs (7 already rejected, listed).

## Re-run on the PC's new data
`python -X utf8 research/foundry/trend/run_trend.py` (all) or `--data <dir>` to point the harness at another data folder
(sets QUANT_DATA). When the 1-minute 2021-25 history is merged into data/NQ_5m.csv / ES_5m.csv by the foundry lane, the same
command re-runs everything unchanged.
