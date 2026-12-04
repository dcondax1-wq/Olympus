# Hand-close cost: lead wiring (helper may not edit these)

Built: `tools/handclose_cost.py`, `tools/web_public/business/handclose.html` + `handclose.json` (empty-state file), `tests/test_handclose_cost.py`.
Hooked (done): `tools/pc_report.py` after_run calls `handclose_cost.tick()` (5 min throttle, writes `data/handclose.json`, gitignored).

1. `olympus.js` APPS table / `jarvis/apps.js`: add a Business sub-page tile "Hand-close cost" -> `business/handclose.html` (violet/gold, icon: hand or scissors).
2. `business/index.html` link list: add a link to `handclose.html` next to `pass.html` (this file is not forbidden, lead decides).
3. `sw.js`: add `business/handclose.html` and `business/handclose.json` to the precache/network-first lists; bump the cache version (`le-public-v254`).
4. `tools/build_web_dashboard.py` / `tools/gh_publish.py`: copy PC `data/handclose.json` (minus the `all_rows` key) to `business/handclose.json` in the built site on the PC publish step,
   or run `python tools/handclose_cost.py --site` there (needs the running bot for live.json; else pass `--feed <saved post>`).
5. Bars: the repo's `data/NQ_1m.csv` stops at the last export; on the PC it must be current (or pass `--bars`) or today's trades show "open" / "no price data".
