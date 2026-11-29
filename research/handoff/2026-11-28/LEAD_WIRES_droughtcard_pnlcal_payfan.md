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

# LEAD WIRES: team-payfan (payout fan chart per account)

New files: `tools/payfan_build.py` (cloud builder -> `tools/web_public/nq/payfan.json`), `tools/web_public/nq/payfan.js` + `payfan.css`, `tests/test_payfan.py` (15/15, node only).
Edited (small): `tools/web_public/nq/accounts.html` (+1 stylesheet tag, +1 module script tag; payfan.js mounts itself above the ROI card).

You wire (helpers never touch these):
1. `sw.js`: add `nq/payfan.js`, `nq/payfan.css`, `nq/payfan.json` to the precache / bump the cache version.
2. `tools/build_web_dashboard.py` / publish: make sure `nq/payfan.json` ships; rebuild it in the daily cloud run: `python -X utf8 tools/payfan_build.py` (about 6 s, 600 paths).
3. Today's real numbers live in `STATE` at the top of `tools/payfan_build.py` (ATLAS funded +$401, cycle days $514 / -$113; Zlarior 50K eval -$523; 25K #2 +$19), as of Nov 27 (PC feed is stale). Override with `tools/web_public/nq/payfan_state.json` (same shape) when the PC reports; eval session counts (27) are assumed.
4. Not covered: Rapid EOD 25K (no engine for its rules). numba is missing in the cloud: the builder stubs it (BLITZ is not used by the fan).

Results (2026-like market, 600 paths, request at the plan max): ATLAS 25K first payout median Dec 23 (middle half Dec 15 to Jan 7; the $1,350 line about Dec 14), blow-up 0%. Zlarior 50K: pass Dec 15 (78% in 60 sessions), first payout Jan 26, blow-up 19%. Zlarior 25K #2: pass Dec 9 (85%), first payout Jan 11, blow-up 4.3%.
