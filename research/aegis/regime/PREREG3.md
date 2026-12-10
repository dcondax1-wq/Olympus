# AEGIS regime, round 3: robustness scorecard (method fixed before any number is computed)

Written and committed 2026-12-10 ~04:35 UTC, before `run_scorecard.py` exists. DESCRIPTIVE ONLY: no rule is proposed,
nothing live changes (paper research; `live_model*.json`, `second_model.json`, `control/` untouched).

Members: LIT (live settings, identity-checked replay `research/dol-targets-2026-12-01/lit_run.py`, LIT-size $ after
costs, 1m entries in 2026, 5m-only before), ATLAS EMA London (`ema_lon_vix`), MACD (`macd_sweep`), S/R (`sr_nyreclaim`)
from the identity-checked `atlas_run.py` copies at $500 a trade after costs (round 2's `atlas_trades`). Data end 2026-12-03.

1. **Per year** 2021 (partial: from 2021-11-01 for LIT, from the first bar for ATLAS), 2022, 2023, 2024, 2025, 2026
   (Jan 2 - Dec 3): trades, PF, net $. **2026 month by month**: net $ and running equity. **Longest losing streak** =
   most consecutive trades with $ < 0 after costs (count, $ lost, dates), separately for 2026 and 2021-25; plus max drawdown
   $ and the longest stretch under the previous equity high (sessions).
2. **Selection count**: read from the repo (research/second/*_picks*.json, md_summary.json, md_variants.json.gz,
   sr_grid.json.gz, sr_picks.json, research/runs file names, research/lit, STRATEGY.md, docs/TESTED_AND_REJECTED.md). Give a
   range (low = distinct families/plateaus actually compared, high = every grid cell), never a single invented number.
3. **Deflated Sharpe (estimate)**: Bailey & Lopez de Prado. Daily $ series on the selection period (2026 H1 = Jan 2 - Jun 30
   sessions, no-trade days = 0). SR = mean/sd per day; skew g3 and (non-excess) kurtosis g4 of the same series; T = days.
   Null variance of SR across trials V = 1/T (all trials pure noise: the textbook "false strategy" assumption).
   SR0 = sqrt(V) * ((1 - 0.5772) * z(1 - 1/N) + 0.5772 * z(1 - 1/(N e))); DSR = Phi((SR - SR0) sqrt(T - 1) /
   sqrt(1 - g3 SR + (g4 - 1)/4 SR^2)). Shown for N = 1 (= PSR), 10, 100, 1,000 and the raw count range, plus N* = the
   largest N with DSR >= 0.95. PSR (N = 1) also on Jul 1 - Dec 3 2026 and on 2021-25 as the out-of-sample read.
   **PBO-style estimate (CSCV)** where a variant-by-period matrix is stored (MACD: md_variants.json.gz, md family; S/R:
   sr_grid.json.gz): blocks H1 / H2 (to Oct 16) / 2025 / 2021-24 as stored; eligible = at least 10 trades in every block;
   for each of the 6 two-blocks-in / two-blocks-out splits, pick the variant with the highest in-sample total R, rank its
   out-of-sample total R among eligible variants; PBO = share of splits where it lands below the median; also the mean
   out-of-sample percentile of the in-sample top 1%. And the live variant's percentile in each block when it is in the grid.
   EMA and LIT have no stored matrix: their own "chance" summaries are quoted instead. All labelled estimates.
4. **Where ATLAS's 2021-25 losses sit**: by year, by VIX band of the prior close, by weekday, and by news day, joined to the
   Athena session table `research/athena/market_state.parquet` (branch night-athena, read-only via `git show`) on the
   trade's trading date; for each cell trades, PF, net $, share of the 2021-25 loss; 2026 shown beside it. Plus how
   concentrated the loss is by month (worst 10% of months' share). Descriptive only.
5. **Resolution**: which bars each member uses live (engine/second.py, engine/lit_live.py) vs in the 2026 and 2021-25
   backtests (code reading, cited by line).
6. **Next month** (21 sessions), P10 / P50 / P90 $ and P(month < 0): moving-block bootstrap of daily $ (blocks of 5
   sessions, 10,000 months, seed 7) from (a) 2026 alone, (b) 2021-25 alone, (c) a blend = each simulated month drawn from
   2026 or 2021-25 with probability 1/2 each. At the backtest's size (LIT size; ATLAS $500 a trade), not the account's.
