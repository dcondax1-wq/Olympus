# Lane factory-1: four pro-trader rules as strategy-factory specs (PRE-REGISTERED, written before any run)

Written 2026-12-01 before running anything. PAPER RESEARCH ONLY. Harness: `tools/factory` (unchanged), costs from
`engine/costs.py` ($1.90/micro RT, entry slip 1 tick on market entries, stop/time exits 2 ticks, targets need 1 tick through).
Data: `data/NQ_5m.csv` (futures, TradingView NQ1! + NinjaTrader; 2021-10-18 -> 2026-11-27). History check: NQ 5m exists from
2021-11 so REF = 2021-11 .. 2025-12 (~4.1 years).

Splits (factory, fixed): PICK = 2026-01-01..06-30 (best net $ variant picked here only), CHECK = 2026-07-01..11-30,
REF = 2021-25. Holm across the 4 specs of batch `night-f1` on the direction-flip placebo p (hold-out = CHECK + REF).
Metrics: trades/week, win %, PF, net $, $/month, max DD $, MFFU 50K / 25K rolling eval pass % / fail % / median sessions,
correlation with LIT / ATLAS / BLITZ and "adds to LIT+ATLAS".
Verdict = factory gates (PASS: PICK PF>=1.2, CHECK PF>=1.1, REF PF>=1.05, all net>0, 1.5-5 trades/wk on CHECK, Holm p<0.05,
adds) AND the owner's rule (2-4 trades/week). Every variant will be reported on all three spans (not only the pick).

Common conventions (fixed now):
- RTH = bars with ET open minute 09:30..15:55. "RTH open" = open of the 09:30 bar; if a session has no 09:30 bar -> no trade.
- "Prior RTH" = context `prev` (rth_high / rth_low / rth_close); if prev has no RTH -> no trade.
- ATR_d = factory context `atr_d` (14-session mean true range of full CME sessions, prior sessions only).
- A "close in a window A-B" means a 5m bar whose CLOSE time is in [A, B] (bar open in [A-5m, B-5m]). Entry = market at the next
  bar's open (factory default). R targets are measured from the signal bar's close (entry unknown at signal time).
- Size follows the stop (factory: qty = floor(risk $ / per-micro risk incl. 2-tick stop slip + commission), max 40 micros).
  Risk $ is fixed per spec from the stop geometry (not from results), so that a median 2026 stop gets >= 1-2 micros:
  Williams VBO $1,000, Raschke $1,000, Oops $1,000 (structural stops of 100-300 NQ points in 2026), Zarattini ORB $500
  (first-bar stop ~40-100 points). Trades whose stop is too wide for the risk are skipped and counted by the factory.
- Max 1 trade a day for every spec; flat by 15:55 (factory closes at the open of the 15:55 bar).

## Spec 1: f1_williams_vbo (Larry Williams volatility breakout from the RTH open)
- range = prior RTH high - prior RTH low; upper = RTH open + k x range, lower = RTH open - k x range.
- Window: 5m closes 09:35..12:00. First bar whose close >= upper -> long; first close <= lower -> short. First side only.
- Stop 1 tick beyond the RTH open (long: open - 1 tick; short: open + 1 tick).
- Exit: "close" = hold to 15:55; "3R" = target 3 x (signal close - stop) from the signal close, else 15:55.
- Variants (6): k {0.35, 0.5, 0.6} x exit {close, 3R}. (The opposite-extreme stop is NOT run: 6 variants registered.)

## Spec 2: f1_raschke_pinball (Raschke Momentum Pinball)
- From prior sessions only (context `daily`, last 30 with an RTH close): roc_t = RTHclose_t - RTHclose_{t-2};
  LBR/RSI = Wilder RSI(3) of the roc series (changes of roc), last value = yesterday's.
- LBR/RSI < lo -> today long only; > hi -> today short only; else no trade.
- First-hour range = 09:30..10:25 bars (09:30-10:30). Window: closes 10:35..13:00. Long on the first close > first-hour high
  (short: first close < first-hour low).
- Stop 1 tick beyond the far side of the first-hour range (long: FH low - 1 tick).
- Exit: "close" 15:55; "2R" target 2 x (signal close - stop) from the signal close.
- Variants (4): (lo, hi) {(30,70), (25,75)} x exit {close, 2R}. (Midpoint-stop variant NOT run.)

## Spec 3: f1_zarattini_orb_rvol (5-min ORB with relative-volume gate, cost floor, 10R / hold to close)
- First RTH bar (09:30). Skip if range = 0 or |c - o| < 0.1 x range (doji). Direction = sign(c - o).
- RVOL gate: 09:30 bar volume >= r x mean 09:30 bar volume of the prior 14 sessions that have a 09:30 bar
  (strictly earlier dates; read from the same futures file).
- Signal = the 09:30 bar (decided at its close 09:35), entry at the 09:35 open.
- Stop 1 tick beyond the other side of the first bar. Floor variant: if 0.10 x ATR_d (measured from the 09:30 close) is wider,
  the stop is put at close -/+ 0.10 x ATR_d.
- Target 10R from the 09:30 close, else exit 15:55.
- Variants (4): r {1.0, 1.15} x floor {off, 0.10 ATR_d}.

## Spec 4: f1_williams_oops (Oops: gap outside yesterday's range, traded back through)
- Long setup: RTH open < prior RTH low - g x ATR_d. Short setup: RTH open > prior RTH high + g x ATR_d.
- Window: closes 09:35..11:30. Long on the first close >= prior RTH low + 1 tick (short: close <= prior RTH high - 1 tick).
- Stop 1 tick beyond the RTH extreme so far (long: lowest RTH low up to and including the signal bar - 1 tick).
- Exit: "fill" target = prior RTH close (gap fill); if the entry is already past it the factory skips it as invalid;
  "2R" target 2 x (signal close - stop) from the signal close. Else 15:55.
- Variants (4): g {0, 0.1} x target {fill, 2R}.

## Adversarial checks (after the factory run, reported but NOT used to pick)
1. Factory look-ahead re-cut on every signal (a trip = fix the spec bug and say so).
2. Code review that the RVOL table (spec 3) only uses strictly earlier dates (the re-cut check cannot see it).
3. Cost sensitivity: the picked variant re-run with +1 tick each side (entry slip 2, stop/time exit slip 3).
4. Every variant on PICK / CHECK / REF (so a lucky pick is visible).
5. Risk sensitivity for the too-wide skips: picked variant at 2x risk $ (shows whether the skip filter drives the result).
