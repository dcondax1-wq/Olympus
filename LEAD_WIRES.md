# LEAD_WIRES (day-olyperf, 2026-12-07): OlyPerf, the performance governor + the lag fixes

## Second landing (tonight): what changed after 381c116e9 (already in land-x / the 14:00 landing)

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
Tried: `land-x` + `git merge day-olyperf` merges clean except this file (take this version). Then ONE
`python tools/bump_versions.py --apply --base <the 14:00 landing commit>` and `--check` is clean. What it will do, and why:

1. `olympus/perf.js` is now p2 (a 2-7 fps page goes lite: before, frames > 150 ms apart never filled the 3 s window, so the
   slowest pages never got the lite tier). My 18 pages already load `perf.js?v=p2`. Still on p1 (the tool bumps them, or edit by
   hand): `gate/index.html`, `hub/index.html`, `hub/map.html` (ORGANIZE files: only that tag changes). `index.html`'s
   `perf.js?v=1`, `nq/lab-perf.html`'s and `nq/v5.html`'s `x-perf.js` are other files: leave them.
   p2 also (bc07cbf25): the lite/off "no blur" CSS is no longer one universal `*, *::before, *::after` rule (that made every
   element compute pseudo styles on every style recalc, even on full). perf.js now writes a twin of each real backdrop-filter
   rule, prefixed `html.oly-lite` / `html.oly-off`, into `<style id="olyPerfCss">`, only when the tier is not full. Full tier:
   no extra CSS at all. Any later perf.js change needs p3 (p2 ships with the 16:00 hotfix).
1b. `nq/market.html` now loads `../olympus/perf.js?v=p2` (deferred, before pc_feed) (40fb7f824): the FX kit there rides the
   shared loop and the tiers instead of its own rAF. Merging with day-olyfx: that file conflicts only on `?v=` lines next to
   fx's motion3d loader: keep both lines (checked on a trial pc 044a7f543 + day-olyfx + day-olyperf).
2. `jarvis/backdrop.js` (the 3D sky follows OlyPerf: off = still, lite = 15 fps): the page loads `backdrop.js?v=b9`.
   BY HAND (the tool leaves it, `tools/site_checks.py` flags it): `jarvis/sw.js` SHELL `./backdrop.js?v=b8` -> `./backdrop.js?v=b9`.
   The tool does the cache `jarvis-v118` -> `jarvis-v119`. Trial merge + `--apply` + that one edit: site_checks clean.
3. `tools/web_public/sw.js` cache `le-public-v265` -> next (the tool). New tags it should not need to precache, but if it lists
   them: `nq/brainmind.js?v=m7p`, `nq/accounts.css?v=6p`, `olympus/perf.js?v=p2`.
4. `kalshi/sw.js` k71 -> k72 only if the tool asks (it did in the trial merge, because land-x changed kalshi/index.html).
5. Nothing in `tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table. No change for ORGANIZE / FX files.
6. `tests/test_oly_perf.py` is in run_area already (land-x). New in it: a crawling page (400 ms frames) -> lite.
   `tests/test_nq_brain_mind.py` now scrolls the funnel into view first (it rides the shared loop: no frames off screen);
   `tests/test_jarvis_sky.py` waits for the poster's fade instead of a fixed 1.2 s (on a busy machine 0.61 was left at 1.2 s).

hub/map.html scroll lag (156-330 ms long tasks while scrolling): the source is FX's `nq/motion3d.js` `holo()` (lines ~705-717,
put on every `.m3-card` at ~196): it gives each ~1000 px tall island an inline perspective transform with a transition, and
`back()` on pointercancel transitions it back over 0.5 s, so the whole 390x9024 page repaints (55-248 ms per paint). With that
transform off: 0 ms long tasks, 11-24 ms paints. Not CSS, not hub/map.js: so no change from me; sent to FX (no holo on cards
taller than ~0.6 x the screen, skip touch pointermove; the press scale at ~307 costs 16-35 ms too).

Left alone on purpose: `olympus/btn3d.js`'s one-off 40-frame probe does not check `document.hidden` per frame (real Safari stops
rAF in a hidden tab anyway). Fixing it bumps btn3d -> gate-nav -> ~60 pages; next time someone touches btn3d, add
`|| d.hidden` to the `if (stopped) return;` in `probe()`.

## First landing (done in land-x, kept for the record)

1. `tools/web_public/sw.js`: cache bump, `olympus/perf.js` in the SHELL if listed.
2. `jarvis/sw.js`: `jarvis-v117` -> `v118`; SHELL `./jarvis.css?v=j26` (decorative comment rules trimmed: 1.4 kB off the
   render-blocking budget).
3. `kalshi/sw.js`: `kalshi-k70` -> `k71`, SHELL css/js `k71`.
4. ORGANIZE: `home-fx.js?v=x5` (gate/, hub/doors.html, tests/test_gate_page.py:74), `dash3d.js?v=d2` on hub, perf.js first in
   gate/ and hub/ <head>, `data-v="p1"` on gate's fx10 tag.
5. API for FX + ORGANIZE: read `window.OlyPerf` defensively. `P.frame(fn, el)` = drop-in for requestAnimationFrame on the shared
   loop (no frame while hidden / el off screen); `P.raf(fn, {el, fps})` for a standing loop; `P.tier` 'full' / 'lite' / 'off'
   (lite: fewer particles, no idle animation, no blur; off: still); `P.dpr()` for canvas size; `P.gl(canvas)` (null = 2D / CSS).
6. Merging with day-olyfx / day-olyorg: perf.js add/add -> take day-olyperf's; html conflicts are only `?v=` lines next to fx's
   motion3d loaders: keep both sides' lines, then the bump tool.
