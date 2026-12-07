# LEAD_WIRES (day-olyorg, 2026-12-07)

Only the service workers need the lead; every ?v= in the HTML / JS this branch owns is already bumped (`python tools/bump_versions.py --apply`,
then the three sw.js edits reverted). `python tools/bump_versions.py --check --base 27032a7a8` lists exactly these two lines after the branch:

1. `tools/web_public/sw.js`: cache `le-public-v264` -> `le-public-v265` (or the next free number at landing).
   Why: the root `index.html` changed (its `olympus/a11y.js?v=a9 -> a10` tag).
2. `tools/web_public/jarvis/sw.js`: cache `jarvis-v117` -> `jarvis-v118`.
   Why: `olympus/a11y.js` changed (it loads `gate-nav.js?v=g17` now) and the Jarvis SHELL precaches `../olympus/a11y.js` without a ?v.
3. No SHELL list change: the new files (`gate/home3.js`, `hub/map.html` + `map.js` + `map.css`) live under `gate/` and `hub/`, which the root
   worker leaves to the network (OTHER_APPS); they load with ?v=1.
4. Kalshi: `kalshi/index.html` was left at base on purpose (it keeps `gate-nav.js?v=g16`) so `kalshi/sw.js` needs no bump; the Kalshi page gets the
   new Go to (map link, groups) when its next own update bumps it (`gate-nav.js?v=g16 -> g17` there + its kalshi.css/js/k-cache trio).
5. Nothing in `tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table (no new app: the map is `hub/map.html`, the new
   "pages inside apps" are SPOTS in `olympus/gate-catalog.js`, not apps).
6. PERF: `gate/index.html`, `hub/index.html` and `hub/map.html` load `../olympus/perf.js?v=p1` as their first external script (PERF's ask). This
   branch does NOT commit `olympus/perf.js` (day-olyperf 9f4fb4006 owns it): land day-olyperf first or together, else the crawler in
   `tests.test_olympus_nav` reports those three tags as 404. Note: on the PC's `/site/olympus-live.html` the relative `../olympus/perf.js` points
   one folder too high; Home works without it (everything reads `window.OlyPerf` defensively).

7. SUPERCOMPUTER pieces (all in files this branch owns, no wiring needed): `olympus/supercore.js?v=2` (the cinematic opening is now the
   "OLYMPUS OS" boot: CORES n/n spun up, BOT 1 / BOT 2 coming online with their real state from the PC feed, ~2.6 s, tap to skip, once a
   day as before; OlyPerf 'off' or reduced motion = no film; the 3D hall only on tier 'full'), `gate/home3.js` (core reactor speed + bot
   cores + session tint), `gate/gate.css?v=g30`, `gate/gate.js?v=g30` (search finds pages inside apps, "> payouts" works), `hub/arena.js?v=5`
   + `arena.css?v=3` (per-group intro: tape / radar / waveform / vault dial, under 1 s), cross-page 3D depth transitions (CSS
   `@view-transition`, off in lite / off / reduced motion) in gate.css, arena.css, map.css.

Suggested for `tests/run_area.py` (lead's file, not edited here): `AREAS["olympus"].append("olympus_org")` (browser, ~40 s).

Test expectation changes made on purpose (the structure changed): `tests/test_olympus_nav.py`, `tests/test_home_six.py`, `tests/test_gate_page.py`,
`tests/test_pillars_hero.py` + `tests/pillars_hero_browser.cjs`, `tests/test_olympus_map.py` (6 dashboards -> 8 groups, NQ Bot -> Trading,
Data City -> Cities & Research, Everything else -> Settings & Help, the hero under the groups, Right now on the first screen). Pins updated by
bump_versions: `tests/test_hubs.py` (agora-ui.js?v=15), catalog `nv18`, `gate.css?v=g30`.
