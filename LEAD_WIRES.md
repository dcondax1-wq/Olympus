# LEAD_WIRES (day-olymp3d, 2026-12-07)

Only the root service worker needs the lead; every ?v= in the HTML / JS this branch owns is already bumped.

1. `tools/web_public/sw.js`: cache `le-public-v263` -> `le-public-v264` (or the next free number at landing).
   Why: `nq/index.html`, `nq/nqchart.js`, `nq/nqchartfeed.js`, `nq/strat.html`, `nq/v5.html` changed (files the phone root caches without ?v=).
   `python tools/bump_versions.py --check --base <base>` lists only this line after the branch.
2. No SHELL list change: the new files `nq/motion3d.js` + `nq/motion3d.css` are loaded after the page's load event with ?v=1
   (like hccards / todaycard); nothing to precache.
3. Nothing in `tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table (no new app).

Bumps already made in this branch (for the record):
- `nq/index.html`: `todaycore.js?v=2 -> 3`, `todaycard.js?v=1 -> 2`, `nqchartfeed.js?v=3d9 -> m3d1`, new `motion3d.css?v=1` + `motion3d.js?v=1` loader, new `#m3Tick` slot
- `nq/nqchartfeed.js`: VIEW `nqchart.js?v=d4e6 -> m3d1`
- `nq/strat.html`: `nqchartfeed.js?v=1e6 -> m3d1`; `nq/v5.html`: `nqchartfeed.js?v=3 -> m3d1`

New test: `python -X utf8 -m tests.test_motion3d` (browser, iPhone size). Consider adding it to the `nq` (or `trading`) area in `tests/run_area.py`.
