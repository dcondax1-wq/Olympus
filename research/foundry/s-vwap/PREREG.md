# Foundry wave 2, lane s-vwap: VWAP family, pre-registration (2026-12-22, before any run)

Branch `night-1222-s-vwap`. `research/foundry/WAVE_BRIEF.md` + `WAVE2_BRIEF.md` apply (wave 2 wins where they differ).
Written and committed BEFORE any backtest of the rules below. Nothing here changes after a result is seen. Paper research only.

## Already rejected: listed, NOT re-run as written
- **VWAP 2-SD band fade on a close outside the band** (target VWAP, stop 3 SD): rejected 2026-12-21 foundry revert S1 (PF 0.72 /
  0.71 / 0.57 / 1.5, placebo 0.97, same 5m data + FRESH + ES), 2026-12-07 VWAP_A / VWAP_B, 2026-11-23 popular classics,
  2026-11-25 ICT lab 2. Its 1m re-run already exists (`research/foundry/revert/run.py --fills 1m`). Not repeated here.
- **VWAP trend pullback, earlier definitions**: 2026-11-18 ATLAS members (8 versions, all lose Jul-Oct), 2026-11-23 popular
  classics, 2026-11-30 factory `vwap_reclaim_am`. V1 below is a re-test with a different, named trend-day definition (a
  one-sided first hour, Dalton) on data those tests lacked (FRESH Oct 17-Dec 17, ES 2025, 1m-VWAP 2026 check); it is
  counted as a variant like everything else and marked "re-test".
- Anchored VWAP (Shannon) from prior-day / overnight extremes: no earlier test found (`grep -i anchored|avwap`
  docs/TESTED_AND_REJECTED.md, mnemosyne): new.

## Common settings (all strategies)
- Data: NQ 5m 2021-10 -> 2026-12 and ES 5m (ES exists from 2025-04-14 only, so the ES check "2021-25" = ES 2025-04-14..2025-12-31),
  back-adjusted, CME trading day (18:00 ET start), `H.load_bars`.
- Simulator: `tools/quant/harness.py` `H.simulate` unchanged: $1.90 a micro round trip + 1 tick slippage every fill, stop checked
  before target inside one bar, market entry at the open of the bar after the signal bar, `one_at_a_time=True`, flat 15:55 ET.
- Signals known at a 5m bar's CLOSE, taken only if that close is between 09:35 and 15:00 ET. At most ONE trade per strategy per
  day (the first signal of the day, long or short).
- Session VWAP = RTH VWAP from 09:30 ET, typical price (H+L+C)/3 x volume, SD = sqrt(sum v (tp - VWAP)^2 / sum v).
- Anchored VWAP (AVWAP) = sum(tp x v) / sum(v) over EVERY bar (overnight included) from the anchor bar to the current bar
  inclusive. Anchor bar = the bar that printed the extreme (first such bar if tied).
  - PDH / PDL = high / low of the prior trading day's RTH (09:30-16:00 ET).
  - ONH / ONL = high / low of the current trading day's overnight (18:00 -> 09:30 ET).
- Size: $250 risk a trade, micros = floor(250 / (stop distance pts x $/pt)) from the signal close, min 1, max 40 (the 25K sims cap
  at 20). Setups with the stop / target on the wrong side of the signal close are dropped (mechanical validity only).
- No source below gives a fixed target, so per the brief: stop 1 tick beyond the setup bar's extreme, ONE target = 2R
  (V2: VWAP, which the band-reversion source names).
- Holding: all intraday, flat 15:55 ET -> "fits every MFFU account" (MFFU auto-closes 16:10 ET).

## The 6 strategies (one parameter set each; neighbours for sensitivity only)

### V1 VWAP pullback on a trend day (re-test)
Source: James Dalton, "Mind over Markets" (trend day: one-sided from the open, auction never returns to the other side);
the standard prop rule "on a trend day price holds VWAP; buy the first pullback to VWAP" (Brian Shannon, "Technical Analysis
Using Multiple Timeframes"; SMB Capital VWAP playbook).
- Trend-up day: every 5m close from 09:30 to the end of the first W minutes is ABOVE the session VWAP at that bar. Trend-down = all below.
- After the window, the first bar whose low <= VWAP and close > VWAP -> long (trend-down mirror: high >= VWAP, close < VWAP -> short).
  If a bar closes on the wrong side of VWAP first, the day is void (no trade).
- Stop 1 tick beyond the signal bar's low (long) / high (short). Target 2R.
- Main W = 60 min. Neighbours W = 30 / 90 min.

### V2 VWAP 2-SD band re-entry fade
Source: session VWAP standard-deviation bands (TradingView / Sierra Chart "VWAP bands"); the entry is the re-entry rule of
John Bollinger ("Bollinger on Bollinger Bands": a tag outside the band is not a signal, the close back inside is), applied to the
VWAP 2-SD band; target VWAP (the band-reversion source's target).
- From the 10:00 bar on: a bar's high >= VWAP + k SD and its close < VWAP + k SD (and above VWAP) -> short. Mirror at the lower band -> long.
- Stop 1 tick beyond that bar's high / low. Target = VWAP at the signal bar.
- Main k = 2.0. Neighbours k = 1.5 / 2.5.

### A1 AVWAP from the prior-day high / low: acceptance break
Source: Brian Shannon, "Maximum Trading Gains with Anchored VWAP" (2023): a close back above the AVWAP anchored at a significant
high means the average buyer since that high is no longer under water: overhead supply is absorbed, the trend turns up (mirror
for the low).
- Long: the RTH open (09:30 bar open) is BELOW AVWAP(PDH); the first 5m close ABOVE AVWAP(PDH) -> long.
- Short: the RTH open is ABOVE AVWAP(PDL); the first 5m close BELOW AVWAP(PDL) -> short.
- Stop 1 tick beyond the signal bar's low / high. Target 2R.
- Main target 2R. Neighbours 1.5R / 3R.

### A2 AVWAP from the prior-day low / high: support / resistance hold
Source: same book: the AVWAP anchored at a significant low is support while price trades above it (buyers since that low defend
their average cost); anchored at a significant high it is resistance while price is below it.
- Long: the RTH open is ABOVE AVWAP(PDL); a bar's low <= AVWAP(PDL) and its close > AVWAP(PDL) -> long.
- Short: the RTH open is BELOW AVWAP(PDH); a bar's high >= AVWAP(PDH) and its close < AVWAP(PDH) -> short.
- Stop 1 tick beyond the signal bar's low / high. Target 2R. Neighbours 1.5R / 3R.

### A3 AVWAP from the overnight high / low: acceptance break
- A1 with the anchors ONH (long side) / ONL (short side). Same stop, target 2R, neighbours 1.5R / 3R.

### A4 AVWAP from the overnight low / high: support / resistance hold
- A2 with the anchors ONL (long side) / ONH (short side). Same stop, target 2R, neighbours 1.5R / 3R.

## Variant count
6 strategies x (main + 2 neighbours) = **18 variants** (DSR uses n_variants = 18; the lead re-checks with the wave total).
The 1m second check below re-runs the 6 mains on 2026 = 6 more runs, reported but never used for the verdict: count **24** runs.

## Second check (reported, not the verdict): session VWAP / AVWAP from the 1m bars (2026)
For 2025-12-28 onward: the same rules with VWAP / SD / AVWAP / extremes computed from `data/NQ_1m.csv` minute bars, signal
bars = 5m bars resampled from the same 1m bars (one price basis), fills on 1m (`H.simulate_1m`). Reported side by side with the
5m numbers for 2026H1, Jul-Oct16 and FRESH. When the 2021-25 1m history lands (data/nt_hist), the same command runs it on 2021-25.

## Gauntlet (exactly the wave-2 brief, main parameter set only)
- **STRONG**: net > 0 and PF >= 1.15 in every `H.PERIODS` period; placebo side AND time p < 0.05 (`H.placebo`, n = 200 each);
  deflated Sharpe >= 0.95 (n_variants 18); ES net > 0 over 2025-04-14..2025-12-31; both neighbours net > 0 over 2021-25;
  no month > 40% of total profit; prop numbers shown. Trade count never fails.
- **WATCH**: net > 0 every period, PF >= 1.10 over 2021-25 and over 2026 combined (2026-01-01..2026-12-17), raw placebo p < 0.10
  (side or time), both neighbours net > 0 over 2021-25.
- else **FAIL** (dated line in docs/TESTED_AND_REJECTED.md).
- Prop numbers: bootstrap trading days (zero days included) from all periods, 2,000 paths, 120-day horizon: Builder 50K
  (+$3,000, $2,000 EOD trailing, stops at +$100, 40 micros), Builder 25K (+$1,500, $1,000, 20 micros), Rapid EOD 25K (+$1,500,
  $1,000, 20 micros, best day <= 30% of profit, min 4 days). Prices: $91.80 / $63 / $97.20. Corr with live LIT / ATLAS days
  (`H.corr_with_current`).
