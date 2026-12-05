# Lead wires for the paper-shadow tool (night-shadow)

Landed by the helper (no forbidden file touched): `tools/shadow/` (engine, frozen `strategies.json`, 2026-only reference CSVs, README),
`tests/test_shadow.py`, `tools/web_public/business/shadow.html` + `shadow.json` (empty-state card), one hook in `tools/pc_report.py`
after_run (`tools/shadow/run_daily.py: tick()`, weekdays after 16:30 ET, once per ET date, detached, never raises), `data/shadow/` in .gitignore.
Ledger, SCORECARD.md, phone_card.json, decide.json live in `data/shadow/` on the PC only (empty at start; forward start 2026-12-04).

Lead must wire (forbidden for helpers):
1. `sw.js`: precache `business/shadow.html` and `business/shadow.json`; bump the cache version.
2. Apps tile: `jarvis/apps.js` / `tools/build_web_dashboard.py` / the `olympus.js` APPS table, only if a tile is wanted (the page is reachable from the Business card below).
3. `tools/web_public/business/index.html`: add a door card like the handclose one: `<a class="ag-card card door2" href="shadow.html"><h2>Paper shadow &rarr;</h2><p class="note">Forward paper trades of the research strategies, 1 micro each.</p></a>`.
4. Publish copy: in the ship/publish step copy `data/shadow/phone_card.json` over `tools/web_public/business/shadow.json` (the committed one is the empty seed). Without this the page stays in its empty state.
5. STATE.md "Waiting on the owner": show `data/shadow/decide.json` entries (max 5), owner-only, nothing auto-promotes.
6. Optional: add `tests/test_shadow.py` to the area runner / smoke list.
