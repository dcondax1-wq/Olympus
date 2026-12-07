# Shared research kit (paper only) -- every lane measures the same way
1. Read first: watch/docs/TESTED_AND_REJECTED.md and watch/research/findings/LEDGER.md; write down <= 3 variants with literature/default
   params BEFORE running anything; count every variant you run (n_variants for the deflated Sharpe).
2. `import sys; sys.path.insert(0, "<scratchpad>/quant"); import harness as H` (pandas + numpy only). Work in quant/<lane>/, < 5 MB.
3. Bars: `H.load_bars("NQ"|"ES", "1m"|"5m"|"15m"|"1h"|"1d")` -> ET index (bar start), columns t, day (CME trading date, 18:00 ET = next
   day), rth/session, mod (minute of day), seg (roll segment). NQ 5m 2021-10-17..2026-12-03, NQ 1m 2025-12-28.., ES only 2025-04-13..
   Cached in memory: .copy() before adding columns. Prices are back-adjusted (additive) -> use point differences, not % of price.
   Daily context: `H.day_table()` (RTH OHLC, ETH H/L, prior-day H/L/C), `H.context_1d("VIX"|"VXN"|"GEX"|"CBOE_vol")` (use D-1 values).
4. Signals: DataFrame with `time` (when the signal is KNOWN; entry = open of the next bar starting >= time), `side` (+1/-1),
   `stop` price or `stop_pts`, optional `target`/`target_pts`, `exit_time`, `limit`(+`limit_until`), `qty`. No look-ahead: a signal
   from a bar's close must carry time = that bar's start + 300 s (5m).
5. `tr = H.simulate(sig, "NQ")`: 5m bars, stop before target in the same bar, gap-through stops fill at the open, 1 tick slippage on
   EVERY fill + $1.90/micro RT (MNQ $2/pt, MES $5/pt), default flat at 16:55 ET (pass eod_mod=955 for the bots' 15:55 flat),
   never across a roll seam (forced "ROLL" exit). `one_at_a_time=True` for a single-position strategy.
6. `print(H.report(tr))`: periods 2021-10..2024-12 / 2025 / 2026H1 / 2026Jul-Dec4 with trades/wk, win%, PF, net $, $/mo, maxDD $,
   avg R, by-year net and worst year, and the survivor flag (net > 0 and PF >= 1.15 in EVERY period).
7. `H.placebo(sig, n=200, mode="direction"|"time")` -> p-value (random side; same time of day on random days +-20d).
   `H.deflated_sharpe(H.daily(tr), n_variants)` -> DSR on the daily P&L. `H.verdict(sig, n_variants=k)` does all of it at once:
   SURVIVOR = all periods pass + both placebo p < 0.05 + DSR >= 0.95.
8. Combine step: `H.current_daily()` = current bots' daily $ (current_daily.csv, 2021-10-19..2026-10-16 only) and
   `H.corr_with_current(H.daily(tr))`; per-trade detail in current_trades.csv; account rules in mffu_rules.md.
9. Self-test / example (5-minute ORB from Zarattini et al. 2023): `python3 selftest.py` (~30 s). Report numbers per 1 MNQ.
