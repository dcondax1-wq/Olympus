# WEEK AHEAD card: lead wires (team-weekahead)

Built: `tools/weekahead.py` -> `tools/web_public/nq/weekahead.json`; `nq/weekahead.js` + `weekahead.css` (self-loading, no nq.js change); `tests/test_weekahead.py` (python + node model check).
Already edited in `nq/index.html` (not a forbidden file): `<section id="waCard">` above #decCard, jump link "Week", css/js tags after nqnav.js.

Lead to do:
1. `sw.js`: add `nq/weekahead.js`, `nq/weekahead.css`, `nq/weekahead.json` to the precache/list; bump the cache version (and index.html's `?v=` if needed).
2. Run `python tools/weekahead.py` in the nightly nqsite refresh (next to `december_plan.py`) so the JSON stays fresh; rerun Sun Nov 29 evening for a fresh 5m ATR / ATLAS side (data/NQ_5m.csv ends Nov 26 now).
3. `python tests/run_area.py` for nq; browser check at 390 px (I could not run a browser here: not visually checked).

Notes: ATLAS side = 15m and 1h EMA21 vs EMA50 agree on the bars file (not the PC's live armed state). POSEIDON "practice" and BLITZ "paper" are fixed text. LIT stop cap = max_stop 80 pts from live_model_lit.json.
