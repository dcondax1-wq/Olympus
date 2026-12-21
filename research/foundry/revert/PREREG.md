# Foundry lane REVERT: mean reversion and VWAP, pre-registration (2026-12-21, before any run)

Branch `day-1221-f-revert`. Rules of `research/foundry/WAVE_BRIEF.md` apply. Written and committed BEFORE any backtest of these rules.
Nothing below may change after a result is seen. Paper research only.

## Common settings (all strategies)
- Data: NQ 5m and ES 5m (`H.load_bars`), back-adjusted, CME trading day (18:00 ET start). ES exists only from 2025-04-14, so the
  ES check "2021-25" = ES 2025-04-14..2025-12-31 (the only untouched ES history).
- Simulator: `tools/quant/harness.py` `H.simulate`, unchanged: $1.90 per micro round trip + 1 tick slippage on every fill, stop
  checked before target inside one bar, market entry at the open of the first bar after the signal bar closes,
  `one_at_a_time=True`, flat at 15:55 ET (`eod_mod=955`, the bots' flat time).
- Signals are known at a 5m bar's close and only taken when that bar closes between 09:35 and 15:00 ET (RTH), unless a rule
  says otherwise. At most ONE trade per strategy per day (the first signal).
- Stop entries (buy-stop / sell-stop in the source) are filled at the open of the bar after the bar that touched the trigger
  (the 5m harness cannot fill inside a bar; the 1-minute re-run makes this almost exact).
- Size: $250 risk a trade, size follows the stop: micros = floor(250 / (stop distance pts x $/pt)) from the signal bar close,
  min 1, max 40 (50K cap; the 25K eval sim caps at 20). Periods = `H.PERIODS` (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16,
  FRESH Oct17-Dec17).
- Gauntlet exactly as the brief: net > 0 and PF >= 1.15 every period; placebo p < 0.05 for random side AND random time
  (`H.placebo`, n=200 each); deflated Sharpe >= 0.95 with n_variants = 30 (10 strategies x main + 2 neighbours); ES net > 0
  over its 2021-25 window; both neighbours net > 0 in 2021-25; no month > 40% of total profit; 2-4 trades a week (else
  labelled filter / add-on); eval pass odds 50K (+$3,000, $2,000 EOD trailing, stops at start+$100) and 25K (+$1,500, $1,000)
  by bootstrapping trading days (zero days included) from all periods, 2,000 paths, 120-day horizon; corr with live LIT/ATLAS
  days (`H.corr_with_current`).
- The verdict uses the main parameter set only. Neighbours are reported, never selected.

## Already rejected: listed, NOT re-run (no new data changes a daily-signal test)
- **Connors RSI(2)** (Connors & Alvarez, Short Term Trading Strategies That Work, 2008): rejected 2026-12-07 RSI2_A / RSI2_B
  (`research/handoff/2026-12-07/quant/meanrev.md`: PF 1.00 / net +$70; RSI2_B 0.14 trades/wk, DSR 0.29), 2026-11-17
  public strategies, 2026-11-23 popular classics (5m / 15m). Daily signal: 1-minute bars do not change it.
- **Connors 3-day high/low method** (Connors & Alvarez, High Probability ETF Trading, 2009): rejected 2026-12-07 PULL3_B
  (3 lower highs + lows + SMA200: PF 0.67, -$3,681, DSR 0.00). Daily signal: not re-run.

## Re-test on new data (rejected on NQ 5m before; the 1-minute history changes the fill test materially)
Fades with tight stops and targets near the entry are the trades most changed by which of stop / target is hit first inside a
5m bar. The 5m sim always assumes the stop first. They are run now on 5m (adds the FRESH period and ES, which the old tests
lacked) and the binding verdict is the 1-minute re-run when `data/nt_hist` arrives.
- S1 VWAP 2-SD band fade (earlier: 2026-12-07 VWAP_A z 2.5, 2026-11-23 VWAP 2SD, 2026-11-25 ictlab2 VWAP 2-SD).
- S2 Opening gap full fill (earlier: 2026-12-07 GAP_A 0.1-0.5 ATR, 2026-11-19 / 11-23 gap fade to prior close).
- S5 Overnight high / low fade at the open (earlier: 2026-11-22 edge-a overnight-high/low sweep fade, 2R target).

## The 10 strategies (one parameter set each, from the source)

### S1 VWAP 2-SD band fade
Source: the standard VWAP standard-deviation band reversion (session VWAP with volume-weighted SD bands, as published in the
VWAP band studies of the trading-platform documentation, e.g. TradingView / Sierra Chart "VWAP bands"; fade the 2 SD band,
target VWAP, stop at the 3 SD band).
- RTH VWAP from 09:30, typical price (H+L+C)/3 x volume; SD = sqrt(sum v (tp - VWAP)^2 / sum v).
- Signal: a 5m bar starting at or after 10:00 closes above VWAP + 2 SD -> short; below VWAP - 2 SD -> long.
- Stop: the 3 SD band (VWAP +/- 3 SD at the signal bar). Target: VWAP at the signal bar. Flat 15:55.
- Main: band 2.0 SD (stop band = band + 1). Neighbours: 1.5 / 2.5 SD.

### S2 Opening gap, full fill
Source: Scott Andrews, "Understanding Gaps" (gap-fill statistics by gap size: small gaps fill most often; fade toward the
prior close). First-principles bucket by % of the prior close.
- Gap = RTH open (09:30 bar open) - prior RTH close (15:55 bar close). Trade when 0.10% <= |gap| < 0.50% of the prior close.
- Enter at the 09:30 open against the gap. Target: the prior RTH close (full fill). Stop: one gap size beyond the open
  (1 : 1). Flat 15:55. Signal time 09:30 (exception to the 09:35 rule).
- Main: upper bucket edge 0.50%. Neighbours: 0.35% / 0.75% (lower edge 0.10% fixed).

### S3 Opening gap, partial (50%) fill
Source: same (Andrews' partial-fill statistics).
- As S2, target = 50% of the gap (half way from the open to the prior close). Stop one gap size beyond the open.
- Main: bucket 0.10-0.50%. Neighbours: 0.35% / 0.75%.

### S4 Bollinger Method III (W-bottom / M-top)
Source: John Bollinger, "Bollinger on Bollinger Bands" (2001): 20-period, 2.0 SD bands; band touches are not signals; the
reversal is a W bottom: a first low outside the lower band, a reaction rally, a second low that is lower in price but holds
inside the band (%b > 0), confirmed by a move above the reaction high. M top = mirror.
- Bands on the continuous 5m closes (20, 2.0). Long: bar A closes below the lower band; R = highest high after A; a later
  bar B (within 20 bars of A) makes a low below the lowest low since A while closing inside the band; a later bar (still
  within 20 bars of A) closes above R -> long at the next open.
- Stop: 1 tick below the lowest low since A. Target: the upper band at the signal bar. Flat 15:55. Short = mirror.
- Main: 2.0 SD. Neighbours: 1.5 / 2.5 SD.

### S5 Overnight high / low fade at the open
Source: Market Profile overnight-inventory teaching (James Dalton, "Mind over Markets" / "Markets in Profile": a test of the
overnight extreme that is rejected returns into the overnight range; target the overnight mid).
- ONH / ONL = high / low of 18:00-09:30. In the first 60 minutes (09:30-10:30): price trades above ONH and a 5m bar then
  closes back below ONH -> short at the next open (long mirror at ONL).
- Stop: 1 tick beyond the extreme made since 09:30. Target: the overnight mid ((ONH + ONL) / 2). Flat 15:55.
- Main: 60-minute window. Neighbours: 30 / 90 minutes.

### S6 Linda Raschke "Holy Grail"
Source: Raschke & Connors, "Street Smarts" (1995), Holy Grail: ADX(14) > 30 marks a strong trend; buy the first pullback
to the 20-period EMA with a buy stop above the high of the bar that touched the EMA; stop at the pullback low; target a
retest of the recent swing high. Short = mirror (-DI > +DI).
- Wilder ADX(14), +DI / -DI and EMA(20) on continuous 5m bars. A bar with ADX > 30, +DI > -DI and low <= EMA20 sets the
  buy-stop at its high (each new touching bar resets it); a later bar whose high exceeds the buy-stop, while ADX > 30,
  -> long at the next open.
- Stop: 1 tick below the lowest low since the swing high. Swing high = the highest high of the 20 bars before the first
  touching bar. Target: that swing high. Flat 15:55.
- Main: ADX 30. Neighbours: 25 / 35.

### S7 Linda Raschke "Turtle Soup"
Source: "Street Smarts" (1995), Turtle Soup: today makes a new 20-day low, the previous 20-day low was made at least 4
trading days earlier; buy stop 5-10 ticks above the previous 20-day low (middle = 8 ticks); initial stop 1 tick under
today's low. Short = mirror with 20-day highs. Day version: no target, flat 15:55 (in place of her trailing stop).
- Day lows / highs = full CME session from the 5m bars. Entry trigger between 09:35 and 15:00 after today's low (since 18:00)
  went below the prior 20-day low.
- Main: 20 days. Neighbours: 15 / 25 days.

### S8 Linda Raschke "Turtle Soup Plus One"
Source: "Street Smarts" (1995): yesterday closed at or below the prior 20-day low (made at least 3 trading days earlier);
today buy stop at that earlier 20-day low; stop 1 tick under the lower of yesterday's and today's low. Short = mirror.
Day version: flat 15:55, no target.
- Main: 20 days. Neighbours: 15 / 25.

### S9 Linda Raschke "80-20"
Source: "Street Smarts" (1995), 80-20s: yesterday opened in the top 20% of its range and closed in the bottom 20%; today
trades at least 5-15 ticks below yesterday's low (middle = 10 ticks); buy stop at yesterday's low; stop 1 tick under
today's low. Short = mirror. Day version: flat 15:55, no target. Daily OHLC = RTH (09:30-16:00).
- Main: 20%. Neighbours: 15% / 25%.

### S10 Prior-day close magnet
Source: first-principles market fact (the prior settlement / close is the most-referenced price of the next session; the
"previous close" target of gap and pivot traders, e.g. the floor-trader pivot literature).
- At 10:00 ET (signal = the 09:55 bar close): if the prior RTH close has not traded since 09:30 and
  |price - prior close| <= 0.5 x ATR14 (mean of the 14 prior RTH ranges) -> trade toward the prior close.
- Target: the prior close. Stop: 1 tick beyond the 09:30-10:00 extreme on the far side. Flat 15:55.
- Main: 0.5 ATR. Neighbours: 0.35 / 0.65 ATR.

## Variant count
10 strategies x 3 (main + 2 neighbours) = 30 NQ variants. ES runs the 10 mains only (the untouched second market).
Placebos and DSR use the main sets. The 1-minute re-run re-uses the same 30 (count unchanged).

## Re-run command (when data/nt_hist arrives)
`python -X utf8 research/foundry/revert/run.py --fills 1m` (signals from the 5m bars, fills and stops on 1m bars from
`data/nt_hist/<SYM>_1m.csv` when present, else `data/<SYM>_1m.csv`; periods without 1m bars are reported as missing).
