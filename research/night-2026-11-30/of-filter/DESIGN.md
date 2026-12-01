# Lane of-filter: real order flow as a FILTER on LIT and ATLAS (pre-registered 2026-12-01, before any look at OF values at trades)

Paper research only. Nothing live changes. Written before the run; thresholds frozen below.

## What data exists (checked before writing)
- Real tick order-flow summaries (engine/ofsum.py output): `scratchpad/ofv5/data/pc_days/<day>/of/`
  - `NQ_bars5m.csv.gz`: per 5m bar o,h,l,c, vol, buy (aggressor at ask), sell (aggressor at bid), unk, n, signed block volume b10/b20/b50/bth, sac/sruns.
  - `NQ_fp5m.csv.gz`: footprint per 5m bar: k = ticks above the bar low, b = sell volume, a = buy volume at that price.
  - side source = quote rule 99.99-100% every day.
  - Range: 53 day files 2026-09-27 .. 2026-11-26 (44 real sessions; Sunday-evening files + the Thanksgiving half day). 24h ET calendar days.
  - **No order-flow data exists for 2026 Jan-Jun or 2021-25.** So the owner's split (pick H1, check Jul-Oct, check 2021-25) CANNOT be run on real order flow.
- Bar-proxy versions of these filters on H1 / 2021-25 (BVC delta divergence / confirmation 5m+1m, thin sweeps, 1m absorption print)
  are already REJECTED (TESTED_AND_REJECTED 2026-11-23, of_program.py): not repeated here.
- Trades (stored books, costs in, nothing re-run or re-tuned):
  - LIT: research/lab/backtest_live.json (live settings, to 2026-10-14) + research/strats_refresh/lit.json (parity-checked rerun, to 2026-11-16; data to 11-26).
  - ATLAS: research/anatomy/trades_atlas.json (to 2026-10-13) + research/strats_refresh/atlas.json (to 2026-11-20; fixed $250 a trade).
  - In the OF window: 17 LIT + 32 ATLAS trades (counted from trade lists only, OF not opened at them yet).

## Splits (forced by the data)
- A = 2026-09-27 .. 2026-10-26 ("pick-like"), B = 2026-10-27 .. 2026-11-26 ("check-like"). Both inside 2026 H2.
- No thresholds are tuned on A: all are frozen here, so A/B is a consistency check, not a pick.
- Pass bar for this lane (stricter than the usual because n is tiny): filter beats the baseline in $ in BOTH A and B, for the
  strategy, Holm-adjusted permutation p < 0.10 over all 12 tests, keeps >= 50% of the trades, still >= 2 trades/week combined.
  Even a pass = WATCH only (forward ticks + an H1 check are impossible today); it can never be a live card from 8 weeks.

## Locating the "sweep extreme" bar (no look-ahead)
- LIT: the last completed OF 5m bar (bar open + 300 s <= entry_t) within 6 h before entry whose low (long) / high (short) is within
  2 ticks of the stored `sweep_ext`; if none, the bar with the extreme low/high of the 36 completed bars before entry (flagged).
- ATLAS: structure extreme = stop -/+ 1 tick (stop from the refresh book; for the anatomy book stop = OF 5m open at entry_t -/+ risk_pts),
  then the same matching rule.
- Only completed 5m bars strictly before the entry are used (the entry bar itself is never read).

## Filters (frozen; 6 x {LIT, ATLAS} = 12 tests)
- F1 OF1 absorption skip (PREREG_ticks OF1 exactly): zone = footprint levels within 8 ticks of the sweep bar's extreme;
  vz = zone volume, dz = buy - sell in zone; absorbed = dz*dir < 0 and |dz| >= 0.20*vz. Skip trades not absorbed.
- F2 OF2 blocks against skip (PREREG_ticks OF2): sum of `bth` from the sweep-extreme bar through the last completed bar before entry;
  skip when sum*dir < 0 (no blocks = keep).
- F3 absorption size-up: absorbed (F1) x1.5, else x1.0 (keeps every trade).
- F4 reversal-leg delta confirmation: delta (buy - sell) summed over the completed bars after the sweep-extreme bar up to entry;
  skip when that sum*dir < 0 (aggressive flow against the turn). If no completed bar in between: keep.
- F5 CVD divergence at the sweep: CVD over the 12 completed bars ending at the sweep bar; long: price at a 12-bar low but CVD at the
  sweep bar close > the min CVD of the previous 11 bars (sellers weaker on the new low); short mirrored. Keep only divergence trades.
- F6 stacked imbalance against at the extreme: in the sweep bar footprint, inside the 8-tick zone, 3+ consecutive levels with a
  diagonal imbalance in the sweep direction (long: b[k] >= 3*a[k+1] and b[k] >= 5; short: a[k] >= 3*b[k-1] and a[k] >= 5).
  Skip when present (initiative selling not absorbed).

## Metrics (every test, A, B, all)
- n kept, trades/week, PF, net R, net $ (LIT at $500 a trade = R x 500; ATLAS stored $250 book = R x 250), $/month (21 sessions),
  max DD $, delta vs baseline $; +1 tick each side cost sensitivity (R - 0.5 pt / risk_pts).
- Permutation p: random skip of the same number of trades (or random x1.5 on the same count), 20,000 draws, one-sided delta$ >= observed. Holm over 12.
- Eval: Builder 50K (engine.analytics PLANS builder_50k, $3,000 target, $2,000 EOD trailing), LIT + ATLAS combined daily $ on the
  44 sessions, start every session, 20-session horizon, wrapped: pass % / fail % / median days to pass, baseline vs filter.
- Extra (adversarial, information only): correlation of real 5m delta with the 5m BVC proxy on the same bars, to say whether the
  rejected proxy results on H1 / 2021-25 are likely to carry over to the real thing.

## Addendum (written 2026-12-01 AFTER the real-tick run, BEFORE this follow-up): one confirmation test on history
Real-tick result: 0 of 12 pass (Holm >= 0.82). Most consistent sign: ATLAS F4 (skip when the reversal-leg delta is against the
trade): +$256 / +$518 in A / B, 4 trades skipped, raw p 0.068, Holm 0.82. The LIT version is already dead (the proxy S4' of
of_program.py, delta from the extreme bar to entry, cost LIT $15-31k in 2026 H1, TESTED_AND_REJECTED 2026-11-23). It was never
tested on ATLAS, so ONE frozen follow-up, the only way to see H1 / 2021-25:
- P-F4 (ATLAS only): BVC-5m proxy delta (vol x (2*Phi((c-o)/sd100) - 1), sd100 = rolling std of c-o over 100 bars, TradingView
  NQ_5m.csv) summed over the completed bars after the structure-extreme bar up to the entry; skip when sum x dir < 0.
- Extreme bar: entry price = NQ_5m open at entry_t; extreme = entry - dir x (risk_pts - 1 tick); last completed bar within 6 h
  whose low (long) / high (short) is within 2 ticks; else the 36-bar extreme.
- Book: research/anatomy/trades_atlas.json (2021-10 .. 2026-10-13, stored $, costs in) + strats_refresh/atlas.json.
- Spans: 2026 H1, 2026 Jul-Nov, 2021-25. Pass = more $ in all three, placebo p < 0.10 in 2026 H1, trades/week stays >= 2.
- Validity: agreement of proxy F4 with real F4 on the 32 ATLAS trades of the OF window is reported first.
