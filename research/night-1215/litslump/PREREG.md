# LIT slump: pre-registration (written 2026-12-15 before any rule was run)

Data: TradingView CME NQ1! 5m + 1m to 2026-12-11, live LIT settings (live_model.json "lit"), regenerated with
tools/edge_health.lit_trades (reproduces run lit_live trade for trade to 2026-10-16). Costs as in the engine. $ = the run's own
size rule (the run lit_live sizing). Paper research only; no live file touched.

## Questions
1. Bug? Twin (backtest on fresh bars) vs real fills since 2026-10-19, trade by trade; what the "-$1,760" is made of.
2. Normal drawdown? Rank the current 40-session R/week, the last-10-trade R sum and the R drawdown from the peak against every
   rolling window of 2021-25 (5m-executed) and 2026 Jan-Jun / Jul-Oct; bootstrap the chance of a 10-trade sum <= now from the
   2026 Jan-Jun and Jul-Oct trade pools.
3. Regime? Slump trades (2026-10-17 .. 12-11) vs 2026 Jan-Jun trades on: prior VIX, stop points, stop / 14-day ATR, entry hour,
   side vs 20-day trend, MFE, entry trigger (1m / 5m). Descriptive only (no rule is picked from it).

## Pause / size-down rules (exactly 3, counted; Holm over 3)
State is computed on the bot's own trades INCLUDING the ones it sat out (shadow), so it can switch back on.
- P1 RED pause: skip a trade when LIT's last 40 sessions (before the trade's day) make <= 0 R a week (= the edge light RED).
- P2 RED half: same signal, half the $ (pnl x 0.5) instead of skipping.
- P3 10-trade line: skip while the last 10 trades' R sum <= -4.19 R (AEGIS 'probably broken' line); back on when it is above.
Pass = better net $ than "keep trading" in ALL three: 2026 Jan-Jun, 2026 Jul-Dec (to 12-11) and 2021-25, max DD not worse in
any, 2-4 trades/week kept (shadow trades not counted). Anything else = REJECTED, written to docs/TESTED_AND_REJECTED.md lines.
Already rejected and NOT re-run: equity-curve gate last 20 trades < 0 (2026-12-08), cold-streak skip (paused 14 weeks), regime /
VIX / trend gates (2026-11-17, 11-22, 11-24, 12-08), ATLAS light sizing (11-18).
