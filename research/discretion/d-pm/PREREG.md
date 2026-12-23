# d-pm PREREG (lane d-pm, wave 5, night 12-23). Written and committed BEFORE any run of this lane.

Research only. Nothing here touches engine/, server.py, live_model*.json, config/ or any bot file. No orders, no arming.
Owner 12-23: "Backtest like you're a stock financer instead of a robot."

## Streams (trade lists already on pc; nothing re-fit)
| id | stream | file | per-trade fields used |
|---|---|---|---|
| ATLAS | live ATLAS (golden fills + refresh) | s-funded `atlas_rows()` (research/anatomy/trades_atlas.json + s-book/atlas_refresh) | day, entry_t, r (net, per micro), risk pts, MAE R |
| IBX | s-ibext main | research/foundry/s-ibext/trades_main.csv | r = usd / (qty x risk x $2), MAE |
| A- | s-combo intraday part (O5 + S4-5m + ACDC) | research/foundry/s-combo/book_trades.csv, members O5, S4-5m, ACDC | r, risk pts |
| RG | s-regime RG-MAIN | research/foundry/s-regime-fwd/main_trades_fixed.csv | r, pts |
| PBIB / PBOD | playbook passes | research/discretion/d-playbook/trades.csv.gz filtered by s-gate-rescore/playbook_cells params | usd / (risk x $2) |
| LIT | live LIT replay (reference only, not sized: trading of LIT is not proposed) | research/discretion/d-risk/trades.csv.gz | usd / (risk x $2) |
All end 2026-12-17 (the shared FRESH end) so every stream covers the same days. Trades per day are kept in entry order.

## Part 1: fill model (option in research code; the harness stays as it is)
`fills.py simulate_real(sig, sym)` = tools/quant/harness simulate()'s rules with four changes, decided now:
1. **Market / stop entries in a fast bar pay +1 tick** (2 ticks total). Fast bar = the fill bar's range >= 2 x the median range of
   the 20 bars before it (the same "fast" test as tools/atlas_fills F4).
2. **Stop exits in a fast bar pay +1 tick** (a stop is a market order once touched).
3. **Limit orders (limit entries and targets) fill only on a trade-through**: price must go >= 1 tick beyond the limit; the fill is
   AT the limit (no slippage; a gap through fills at the better open). Harness today: touch = fill, then 1 tick slip.
4. **Stop and target inside the same 5m bar**: resolved on the 1-minute bars inside it where data/NQ_1m.csv covers the bar
   (2025-12-29 on), else worst case (stop first; the harness already does this). A 1m bar that holds both = stop first.
Re-run: IBX (signals from s-ibext/run.py, unchanged) baseline vs realistic, $250 risk, every period.
ATLAS (golden fills are not harness trades): per-trade haircut on the real units (tools/atlas_fills.units, read only):
(a) entry fast bar (+1 tick), (b) stop / BE exits in a fast bar (+1 tick), (c) targets that were only touched (no 1-tick trade-
through inside the exit bar, 1m where covered else 5m) are treated as NOT filled: the trade continues on the bars with the target
still resting (trade-through rule), the stop at its last level (BE level if the unit had reached +1R, else the original stop),
flat at 16:55 ET; (d) shown beside it: the measured live entry cost (tools/atlas_fills: 10-16 ticks on 3 real fills) at
3 / 6 / 10 ticks a side, from atlas_fills' own `priced()`.
Each audit item gets a $ size on IBX and live ATLAS where it can be measured; where it cannot, it says so.

## Part 2: PM scorecard (flat $250 risk a trade, costs in, every stream, 2021-10-18 .. 2026-12-17)
Daily P&L = sum of the day's trades (zeros on no-trade days, every NQ trading day). Metrics: $/month per period (2021-25, 2026 H1,
Jul1-Oct16, FRESH Oct17-Dec17, all 2026), annualised Sharpe (daily, x sqrt 252), Sortino (downside deviation), MAR (annual $ /
max DD $), max DD $ (daily equity) and its length (longest calendar days under water, peak to recovery or to the end), worst
month, share of net profit from the top 5 trades, regime map, daily correlation to each other stream and to NQ's daily RTH
point change, marginal contribution to a book.
Regime map, every label known before the trade (prior day's close):
- VIX: prior close < 15 / 15-20 / > 20 (data/VIX_1d.csv shifted 1 day).
- Trend: NQ prior RTH close above / below its 50-day average.
- Vol: ADR20 / price (prior 20 RTH ranges) in terciles; cut points from 2021-25 only.
Per cell: trades, net $, PF. A cell with < 20 trades is shown greyed (n too small).
Marginal contribution: Sharpe and max DD of the equal-risk book of all 6 streams with vs without each one (daily sums, $250 each).

## Part 3: sizing variants (fixed now)
Base risk per trade: Builder 25K / funded 25K / Rapid 25K = $250, Builder 50K = $500 (the s-prop convention). Micros =
max(1, min(cap, floor(risk / (stop pts x $2)))), cap 20 (25K) / 40 (50K). MLL = the account's trailing max loss ($1,000 / $2,000).
Every estimate below uses ONLY days before the trade's day (trailing 250 trading days, at least 60, else the base risk).
- **FLAT**: base risk every trade (today's standard).
- **VOL** (vol target): risk = base x clip(sigma_tgt / sigma_hat, 0.25, 2.0); sigma_hat = trailing stdev of the stream's daily $ at
  base risk (zeros in); sigma_tgt = MLL / 8 per day ($125 on a 25K, $250 on a 50K).
- **KELLY** (capped fractional Kelly): risk = base x clip(0.25 x MLL x mu_hat / sigma_hat^2, 0.25, 2.0) with mu_hat, sigma_hat the
  trailing mean / stdev of daily $ at base risk; mu_hat <= 0 -> 0.25 x base (kept trading small, never off).
- **Books** (several streams on ONE account, one signal = one bet): ALL6 = ATLAS + IBX + A- + RG + PBIB + PBOD; PAIR = ATLAS + IBX.
  - **BOOK-FLAT**: every member at base risk (adds risk with every member).
  - **BOOK-RB** (book risk budget): weights w_i proportional to 1 / sigma_hat_i (risk parity), scaled so the book's trailing daily
    stdev (trailing covariance of members' daily $) = sigma_tgt; each member's multiplier capped at its KELLY multiplier and at 2.0,
    floor 0.1.
MFFU: research/foundry/s-funded funded.py (corrected sim, P0 = plain rules, MAE fixed; missing MAE -> min(r, -0.5R)), sized days
built in real time first, then 5-day block bootstrap of those days (seed 7), 1,000 paths a cell.
- Per account and pool: B50 chain (eval -> funded), B25 chain, R25 chain (Rapid eval, 30% consistency), F25 = funded 25K from $0:
  first-payout odds and median days, blown before first payout.
- Six-month business run (126 sessions): one seat, a new eval bought after every blow-up (owner's prices $91.80 / $63 / $97.20),
  -> P(any payout), blow-ups per 6 months, owner $/month net of eval fees.
- Pools: 2021-25, 2026 H1, Jul1-Oct16, all 2026 (to 12-17).
Judged (decided now): a sizing beats FLAT for a stream if its 6-month $/month is higher AND its blow-ups per 6 months are not
higher in at least 3 of the 4 pools, including 2021-25. A book beats ATLAS alone under the same rule (best sizing of each).
Nothing here changes live sizing (owner-approved eval two_week room_f 0.4 stays); a winner becomes a yes/no card in RESULT.md only.
