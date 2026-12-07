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

Test expectation changes made on purpose (the structure changed): `tests/test_olympus_nav.py`, `tests/test_home_six.py`, `tests/test_gate_page.py`,
`tests/test_pillars_hero.py` + `tests/pillars_hero_browser.cjs`, `tests/test_olympus_map.py` (6 dashboards -> 8 groups, NQ Bot -> Trading,
Data City -> Cities & Research, Everything else -> Settings & Help, the hero under the groups, Right now on the first screen),
`tests/test_nav_pages.py` (8 groups, Everything else 9 since Atlas retired), `tests/test_gate_page.py` (Go to heading "Groups", atlas in its
retired set, Home search: an exact app name still first). `tests/test_olympus_nav.py`: the a11y gate-nav pin is version-free now (it was a stale
g15 at base). Pins updated by bump_versions: `tests/test_hubs.py` (agora-ui.js?v=15), catalog `nv18`, `gate.css?v=g31`.

# LEAD_WIRES (day-olyorg, SECOND landing, 2026-12-07 evening; rebased on pc 044a7f543)

Commits on top of 044a7f543. Nothing in `tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table.

0. AT LANDING, after merging (and after any other branch that lands with it), run ONCE:

       python tools/bump_versions.py --apply --base 044a7f543

   This branch changed `olympus/gate-nav.js` (item 3) but left its ?v bumps out on purpose (the PERF branch's way): they touch ~150 page
   heads that other branches also edit, so they merge cleanly only when done last. `--check` lists exactly: `gate-nav.js?v=g17 -> g18` in
   every page that loads it (kalshi g16 -> g18, nq/v5 g14 -> g18 too), `olympus/a11y.js?v=a10 -> a11` (index.html, atlas, settings),
   `olympus/agora-ui.js?v=15 -> 16` in the AGORA pages + the `tests/test_hubs.py:86` pin, the Kalshi trio `kalshi.css` / `kalshi.js`
   `?v=k71 -> k72` in kalshi/index.html + kalshi/sw.js, and the three workers: `sw.js` `le-public-v265 -> v266`,
   `jarvis/sw.js` `jarvis-v118 -> v119`, `kalshi/sw.js` `kalshi-k71 -> k72`. Then `--check` is clean.
1. `gate/gate.css?v=g31` (Home, already bumped with its pin in `tests/test_gate_page.py`): the Ivory look (Right now, shortcuts and map
   buttons on tokens; group names readable on the dark glass, also broken at base) and the spacing fixes ("Every group" heading clear of
   the band, the Pillars chips / Today strip off the band and the map button).
2. Every page has the way home (lead ask 13:40). `tests.test_olympus_nav` "c. every Olympus page has the way home" passes now (it failed
   at base and on the 14:00 landing). 31 owner pages load `olympus/gate-nav.js` (defer, in <head>): brain/ (+ learned),
   business/handclose|pass|shadow, cities/brain|hub|mind, pc/control, pillars/ (+ data), and 20 NQ pages (accounts, alerts, bias,
   datahealth, dol, live, orderflow(-live), payouts, pchealth, playbook, pnl, ready, roi, share, strat, strategies, trading_home, week).
   The War Room loads it 300 ms after `load` instead (its eager-JS budget in tests.test_warroom stays at base's 256.9 kB; its row is
   reserved, so nothing moves). The NQ tab bar and each page's own back stay. Seven pages with a sticky flex header (brain, learned,
   warroom, pc/control, pillars, pillars/data, cities/hub) get a reserved `<div class="gn-row gn-own" data-gn-slot>` above the header
   (min-height 44, CLS 0), so the row never squeezes into the header. On brain, learned, pillars and pillars/data the page's own small
   "Home > Pillars > ..." line hides once the row is filled (one trail per page; inline CSS, CLS measured 0). `cities/mind/` says
   data-app="cities" (its folder name 'mind' is a RETIRED app id: without it gate-nav would send the page to Jarvis); nq/accounts and
   nq/payouts say data-app="nq" (their "Main copy" chip); the other NQ pages have no data-app (no chip). The 27 design labs
   `nq/lab-*.html` opt out on purpose (`<html ... data-ag-nonav>`: workshop pages, kept bare). Checked at 390 x 844 and on the
   iPhone 15 Pro profile: no sideways scroll, nothing fixed over the row, Go to tappable on all 31 pages.
3. `olympus/gate-nav.js` (needs item 0): the breadcrumb no longer shows half words. On a 393 px iPhone the row read
   "Home > Tradi... > Live trad..." (the old fit test allowed 1 px of overflow, and the text was cut by less than that); now any cut
   crumb drops the page's own name ("Home > Trading", its title is right below), and the fit runs again once the fonts have loaded.
4. Rebase notes: the merge kept pc's perf.js / motion3d loader / dash3d d2 / brain.js n4p / home-fx x5 lines and added the gate-nav line
   after them (brain/index, cities/hub, nq/live, nq/orderflow).
