# research/kit: the shared research kit (paper research only)

One importable kit so every study measures the same way. Promoted from the 12-07 quant harness
(`research/handoff/2026-12-07/quant/harness.py`) with identical fills and numbers (pinned in `tests/test_research_kit.py`).
Nothing here touches live trading.

```python
import sys; sys.path.insert(0, "research")          # the repo root has research.py, so import the kit as `kit`
from kit import bars as B, sim, stats as S, mc
B.set_data_dir("/path/to/data")                     # or env KIT_DATA; default <repo>/data (TradingView NQ1!/ES1! exports)
tr = sim.simulate(sig, "NQ")                        # costs in: 1 tick every fill + $1.90/micro RT, MNQ $2/pt, MES $5/pt
print(S.report(tr))                                 # 2021-10..2024 / 2025 / 2026H1 / 2026Jul-Dec4: trades/wk, PF, net $, $/mo, max DD
v = S.verdict(sig, n_variants=3)                    # + both placebos + deflated Sharpe -> SURVIVOR or not
```

| File | What |
|---|---|
| `bars.py` | `load_bars(sym, tf)` (ET index, trading day from 18:00 ET, rth, roll segment), `day_table()`, `context_1d("VIX")`, `frame_from_ohlc()` for synthetic bars |
| `sim.py` | `simulate(sig, sym, eod_mod, one_at_a_time, bars=None)`: market/limit entry, stop before target in one bar, gap-through fills at the open, EOD flat, never across a roll seam |
| `stats.py` | `stats/report` (period table + survivor flag), `daily`, `deflated_sharpe` (Bailey and Lopez de Prado 2014), `holm`, `block_bootstrap` / `block_indices` (5-day blocks), `placebo` (direction / time), `verdict`, `is_survivor` |
| `mc.py` | the one eval-path Monte Carlo (ASC-027): day-block bootstrap, live-style sizing, MFFU eval + funded rules |
| `bayes.py` | the Bayesian edge tracker (ASC-024): backtest prior + forward trades -> posterior $/trade and P(edge > 0) |
| `quant_round.py` | reproduces the 12-07 round: 66 textbook ideas, 0 passed (`golden/quant_round_1207.json`) |

Survivor rule (12-07): net > 0 and PF >= 1.15 in every period, placebo p < 0.05 for random direction AND random day,
deflated Sharpe >= 0.95 with the honest variant count. Report numbers per 1 MNQ unless sized.

Signals: DataFrame with `time` (when the signal is KNOWN; entry = open of the next bar starting >= time), `side` (+1/-1), `stop` or
`stop_pts`, optional `target`/`target_pts`, `exit_time`, `limit` (+`limit_until`), `qty`. A signal from a bar's close carries
time = bar start + 300 s on 5m bars (no look-ahead).

Tests: `python -X utf8 -m tests.test_research_kit` (synthetic hand-computed fills + the golden, 1 s; with `KIT_DATA` set also
kit == harness on 1,320 ORB trades and 800 mixed signals; with `KIT_QUANT` the 17-variant recompute) and
`python -X utf8 -m tests.test_mc_engine`. Every new experiment adds a row to `research/registry/experiments.jsonl`.
