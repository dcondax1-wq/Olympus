# LEAD_WIRES (team-droughtcard) - what the lead must wire

New files: `tools/lit_regime.py` (builder, ~2 s), `tools/web_public/nq/lit_regime.json` (first build, as of 2026-11-27),
`tools/web_public/nq/lit_regime.js` (card), `tests/test_lit_regime.py` (builder test; browser part needs python playwright, else skipped;
the 390 px / >=12 px / no-scroll check was run by hand with node playwright on strat.html?s=lit and trading_home.html: 0 small texts, no scroll).
Edited: `nq/strat.html` (card mount, loaded only for s=lit), `nq/trading_home.html` (mount under the tiles).

1. **Nightly run** (not wired by me): add `python tools/lit_regime.py` to the nightly PC/cloud job after the NQ_5m data refresh
   (needs data/NQ_5m.csv + data/NQ_1m.csv, same as the drought study). It rewrites `tools/web_public/nq/lit_regime.json` atomically.
2. **sw.js**: precache/cache-bust `nq/lit_regime.js?v=1` and keep `nq/lit_regime.json` network-first (it changes nightly).
3. **build_web_dashboard.py**: copy `nq/lit_regime.json` + `nq/lit_regime.js` into the published site if it lists nq files by name.
4. **tests/suite_map.py / run_area nq**: map `tests.test_lit_regime` to `tools/lit_regime.py`, `nq/lit_regime.js`.
Numbers use the funnel's own stage logic (research/lit/drought-2026-11-27): ATR = median 5m ATR at LIT setups, last 5 sessions vs
2026-01-01..10-14 median; "killed by stop rule" = share of the last 20 sessions' candidates failing the 8-80 pt stop rule (47% now; funnel study: 24% normal, 40% drought).
Regime labels: calm < 1.25x, busy < 1.7x, wide above.

# LEAD_WIRES (team-pnlcal)
Branch team-pnlcal, based on pc. Files: tools/web_public/nq/pnlcal.js, pnlcal.css, tests/test_pnlcal.py; accounts.html got 3 small lines
(css link, `<section id="pnlcal">`, `<script type="module" src="pnlcal.js?v=1">`).
Lead wires: add `nq/pnlcal.js?v=1` and `nq/pnlcal.css?v=1` to the sw.js precache list and bump the cache version; no build_web_dashboard / APPS change needed.
Data: feed ext "at" (real closed trades per account, newest N only) + mf names; backtest/paper ids (blitz, acct_c, cloud, paper) skipped.
Limits: history is only what the PC post carries (newest trades per account), so older months stay empty until a longer feed exists.
Keep-alive day = 1 contract held <= 10 min (heuristic: the feed has no keep-alive flag); shown as gold "KA".
Run: python -X utf8 -m tests.test_pnlcal
