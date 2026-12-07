# LEAD_WIRES (day-olyperf, 2026-12-07): OlyPerf, the performance governor + the lag fixes

At landing run `python tools/bump_versions.py --apply --base <base>` once: it does every line below that is a version bump
(this branch left them out because they touch files it must not edit). Then `--check` is clean.

1. `tools/web_public/sw.js`: cache `le-public-v264` -> next free (bump tool), and add `olympus/perf.js` to the SHELL / precache list:
   it is in <head> of nq/ (defer), kalshi/, cities/, brain/, atlas/, business/mffu.html, business/index.html + accounts.html (defer),
   planner/ + trading/ (defer), nq/live, accounts, orderflow, brains, brain, pchealth; jarvis/ loads it after `load`.
2. `tools/web_public/jarvis/sw.js`: cache `jarvis-v117` -> `jarvis-v118`; its SHELL entry `./jarvis.css?v=j25` -> `?v=j26`
   (jarvis.css lost only decorative `=====` / `-----` comment rules: 1.4 kB off the render-blocking budget); optionally add
   `../olympus/perf.js?v=p1` and `./globe.js?v=g1p` if the SHELL lists them.
3. `tools/web_public/kalshi/sw.js`: cache `kalshi-k70` -> `kalshi-k71`, SHELL `./kalshi.css?v=k71`, `./kalshi.js?v=k71` (the page loads k71).
4. ORGANIZE files (gate/, hub/): `gate/index.html` and `hub/doors.html`: `olympus/home-fx.js?v=x4` -> `?v=x5`, and the pin in
   `tests/test_gate_page.py:74` (same bump). `hub/index.html`, `hub/arena.html`: `../olympus/dash3d.js?v=d1` -> `?v=d2` if the tool asks.
   And please add `<script src="../olympus/perf.js?v=p1"></script>` as the first external script of `gate/index.html` and
   `hub/index.html` <head> (Home is the worst page: its kit loops - stage3d, homeworld, home-fx - already follow OlyPerf when it is there).
   gate/index.html loads `olympus/fx10.js?v=1` for homeworld: add `data-v="p1"` to that script tag so homeworld.js is fetched fresh.
5. FX + ORGANIZE helpers: read `window.OlyPerf` defensively. `P.frame(fn, el)` = drop-in for requestAnimationFrame on the shared loop
   (no frame while hidden / el off screen); `P.raf(fn, {el, fps})` for a standing loop; `P.tier` 'full' / 'lite' / 'off'
   (lite: fewer particles, no idle animation, no blur; off: still); `P.dpr()` for canvas size; `P.gl(canvas)` (null = draw 2D / CSS).
6. Nothing in `tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table.
7. Consider adding `test_oly_perf` to the `olympus` area in `tests/run_area.py` (and `nq`): `python -X utf8 -m tests.test_oly_perf`.

# LEAD_WIRES (day-olyfx, 2026-12-07): the shared MOTION3D kit

The helper did not touch any sw.js, tools/build_web_dashboard.py, jarvis/apps.js or the olympus.js APPS table.
At landing (after merging day-olyperf too), one command does all the cache work:

    python tools/bump_versions.py --apply --base 27032a7a8

It makes exactly these changes (checked with `--check`):
1. `tools/web_public/sw.js`: cache `le-public-v264` -> next free number (13 app pages changed without ?v=: nq/index, live, accounts,
   orderflow, brains, brain, pchealth, market, business/mffu, business/index, business/accounts, atlas, brain, cities, settings, trading, planner).
2. `tools/web_public/jarvis/sw.js`: cache `jarvis-v117` -> `jarvis-v118` (jarvis/index.html: the system-log slot + the kit loader).
3. `tools/web_public/kalshi/sw.js`: cache `kalshi-k70` -> `kalshi-k71`, and the tied pair `kalshi.css?v=k70` / `kalshi.js?v=k70` -> `k71`
   in BOTH kalshi/index.html and kalshi/sw.js (the tool keeps them equal; the helper reverted its own copy so nothing half-bumped lands).

No SHELL / precache change: `olympus/motion3d.js` + `olympus/motion3d.css` (new, ?v=1) load after each page's load event; the css is
added by the js with the same ?v=. Already bumped in this branch: `trading/panelfx.js?v=2 -> 3` in business/index, business/mffu,
business/accounts, planner/index, trading/index (panelfx.js now also adds the kit on those pages).

`tools/web_public/olympus/perf.js` is committed byte-identical to day-olyperf 9f4fb4006 (a clean add/add merge); the kit only reads
`window.OlyPerf` (tier / raf / on / dpr) and works without it.

New test: `python -X utf8 -m tests.test_olyfx` (24 checks, browser, iPhone size). Consider adding it to the `olympus` (or `nq`) area in
`tests/run_area.py`. `tests/test_motion3d.py` stays green (13/13; its "strip / sweep / scan animate" check flaked 1 run in ~6, timing).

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

8. FX (day-olyfx): `gate/index.html`, `hub/index.html`, `hub/arena.html` and `hub/map.html` load `../olympus/motion3d.js?v=1` 400 ms after
   `load` (FX's line, `data-ox="noamb"`), so the `.m3-card` / `.m3-num` / `.m3-bar` tags come alive. Not committed here (day-olyfx owns it):
   until day-olyfx lands the pages just log one 404 and look the same.
9. Retired: `atlas` (the old map of apps) now opens `hub/map.html` (`REPLACE.atlas = 'map'`, `?stay=1` keeps it; tests keep the page
   via navigator.webdriver). Search "atlas" now finds the ATLAS bot pages instead. `hub/doors.html` links the map directly.
10. `nq/market.html` (Market Brain, the front of Markets & Brain) loads `../olympus/gate-nav.js?v=g17`: Home > Markets & Brain + Go to on top,
   the NQ tab bar and its own "<- NQ" stay. gate-nav's breadcrumb now names the group of a page inside an app (SPOTS: My MFFU Accounts ->
   Money, Bot brains -> Markets & Brain), the same as Home and the map.

Suggested for `tests/run_area.py` (lead's file, not edited here): `AREAS["olympus"].append("olympus_org")` (browser, ~40 s).

Test expectation changes made on purpose (the structure changed): `tests/test_olympus_nav.py`, `tests/test_home_six.py`, `tests/test_gate_page.py`,
`tests/test_pillars_hero.py` + `tests/pillars_hero_browser.cjs`, `tests/test_olympus_map.py` (6 dashboards -> 8 groups, NQ Bot -> Trading,
Data City -> Cities & Research, Everything else -> Settings & Help, the hero under the groups, Right now on the first screen). Pins updated by
bump_versions: `tests/test_hubs.py` (agora-ui.js?v=15), catalog `nv18`, `gate.css?v=g30`.

## day-ascA
- sw.js: add `../olympus/asof.js` (new, loaded with ?v=1 by gate/index.html, nq/index.html, business/plan.html) and `olympus/sla.json` (fetched no-cache, optional: missing = no change) to the worker lists if those pages are precached. Not edited here.
- Site build: add `python tools/freshness.py --write` (rewrites tools/web_public/olympus/sla.json; run it after the nightly files are copied, before publish). Nightly alarm: `python tools/freshness.py --check` (exit 1 = a breach). The committed sla.json is a snapshot of 2026-12-07 (21 of 28 files breach).
- tests: `tests/test_freshness.py` is registered in run_area olympus.
- ASC-099: real nq/strategies.json could NOT be built in the cloud (the research-strategy-learn export, with per-ATLAS-member regimes/streaks, does not exist; build_strats.py makes strats/<s>.json, a different shape). The page now hides every research number while the file says sample:true ("waiting for data"); live $ from the PC unchanged. The ASC-099 criterion (sample:false live) stays OPEN, owner/research export needed.
- ?v= bump for strategies.js / strategies_core.js when landing (bump_versions.py).
- Batch 2 (no sw.js / apps.js touched): jarvis/jdata.js + skills.js + copilot.js changed (answers carry src/t/stale): bump their ?v= at landing (bump_versions.py).
- New tools to run in the nightly/monthly (optional): `python tools/data_catalog.py --data data --write` (docs/data_catalog.json), `python tools/module_map.py --check` (fails on an untagged new engine module), `python tools/risk_register.py --check --write` (research/ops/risks.json -> docs/RISK_REGISTER.md). Tests registered in run_area olympus: module_map, data_catalog, risk_register.
- ASC-023 gaps for the lead: rules_watch alerts do not yet print the risk id (use `python tools/risk_register.py --for <rule_id>`; tools/rules_watch.py not edited); the monthly report should print the register's Changes section. ASC-083: research/kit/bars.py coverage assertion not added (research/kit is not in this checkout).
- Pre-existing failures (same on base 044a7f543): test_jarvis_skills.mjs 4 (money district, datacity app, war room=Ares, help-example drift), test_jarvis_copilot.mjs 1 (pass $3,867), test_jarvis_brain3.mjs 1 (find the war room).
- Batch 3: `tools/missed_audit.py` (research/lab/missed.json) and `tools/compliance_audit.py` (research/lab/compliance/<day>.json + summary.json) are read-only cloud tools over trading/trades.json; add to the nightly if wanted. missed.json is honestly empty today (the replay twin ends 2026-10-14, before the first real trade; no thought logs have been pulled yet: data/pc_days only holds order-flow bars): rows appear once day bundles carry thoughts.jsonl.gz. The Trading-page card (ASC-063) and the Aegis card + Board line on a violation (ASC-013) are NOT built (page files / Board wiring are the lead's); today's compliance ledger has 0 violations, 0 near misses, 3 payout-hold days (ATLAS funded: best day over 50% of the profit since its first recorded trade).
- ASC-156: `python tools/perf_budget.py --check` (top 10 pages LCP/TBT vs research/ops/perf_budget.json; takes the browser lock). ship.py was NOT edited: add `perf_budget.py --check` as a warning step if wanted. Baseline is the cloud Chromium on 2026-12-07 (re-run `--baseline` on a quiet machine to tighten).
