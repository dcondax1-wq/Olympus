# Strategy Foundry: the shared machine (day-1221-f-foundry)

Lanes write `research/foundry/<family>/results.json` (schema in WAVE_BRIEF.md) and ONE re-run command in
`research/foundry/<family>/RERUN.txt` (first non-comment line; or a "rerun" key in a results entry).
Optional but exact: put the dict `tools/quant/harness.deflated_sharpe` returns into each entry as `"dsr_detail"`; without it the
wave-wide deflated Sharpe is an approximation (flagged "approx"). `"role": "filter"` / `"addon"` marks a non-standalone idea.

    python -X utf8 tools/foundry/run.py            merge -> LEADERBOARD.md, leaderboard.json, the phone page's copy
    python -X utf8 tools/foundry/run.py --rerun    re-run every lane first (when the 1m history / order flow lands)

Wave-wide correction: deflated Sharpe with n_variants = the sum of every entry's "variants" across all lanes; Holm over all
strategies on the random-side and random-time placebo p values; every gauntlet rule re-checked from the numbers.
Page: tools/web_public/research/foundry/ (reads leaderboard.json). Tests: `python -X utf8 -m tests.test_foundry [--browser]`.

## Data the harness expects (tools/quant/harness.py, foundry additions)
- `H.load_bars("NQ", "1m")`: full 2021-10 -> now once `data/ltf/NQNT_1m.csv` exists (`python tools/nt_hist_1m.py build` from
  `data/nt_hist/NQ_<MM-YY>_1m.csv`, header time,open,high,low,close,volume, time = bar open unix s UTC); else the TradingView file
  only (from 2025-12-28) with `attrs["span"] = "2026-only"`. `H.span_1m(sym)` says which. ES: `data/ltf/ESNT_1m.csv` from
  `python tools/foundry/es_1m.py` (reads `data/nt_hist_es/ES_<MM-YY>_1m.csv`; borrows NQ's switch times for the 2021-25 rolls).
- `H.simulate_1m(sig, sym)` / `H.placebo_1m`: simulate()'s rules on 1-minute bars (a limit order lives 60 min). Signals before the
  first 1m bar are dropped, so 2021-25 shows EMPTY (not passed) until the history is built.
- `H.load_of(kind, root, start, end)` with kind m1 / fp1 / bk1 from `data/of_private/ofx/<ROOT>/<YYYY-MM>/<ROOT>_<day>_<kind>.csv.gz`
  (columns in `H.OF_KINDS`; prices UNADJUSTED); nothing there = empty frame, `attrs["here"] = False`, `attrs["why"]`. `H.of_status()`.
