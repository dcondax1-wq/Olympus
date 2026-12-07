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

New test: `python -X utf8 -m tests.test_olyfx` (26 checks, browser, iPhone size). Consider adding it to the `olympus` (or `nq`) area in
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
## After the 14:00 landing (commits after 2b8af75db)

Run the same tool against the landed commit: `python tools/bump_versions.py --apply --base <the landing commit>`. What it must do:
1. `nq/index.html`: bump `cinema.js` and `cinema.css` (the helper changed both: the TARGET / ENTRY / STOP / NQ chips flip above the
   trade card and never cover each other; on a phone the trade card ends above the round zoom-nav button). The helper did NOT hand-bump
   them because day-olyperf already moved that line to `cinema.js?v=p1`: a hand bump here would conflict. Take p1 -> p2 (and css 2 -> 3).
2. Root `sw.js` cache (business/mffu.html, nq/accounts.html got the vault slot), jarvis + kalshi as above if not done yet.

Already bumped in this branch: the kit `olympus/motion3d.js?v=1 -> ?v=2` in all 16 loaders + `trading/panelfx.js` (it loads the kit),
and `trading/panelfx.js?v=3 -> ?v=4` in business/index, business/mffu, business/accounts, planner/index, trading/index.

Seen in previews, not the helper's code: a floating "PC 2m · 6 armed  saved" pill sits over page content (Live "ACCOUNTS 0 of 4 armed",
Market "Bias: down", Brains system log) and says 6 armed where Live says 0 of 4; the round button bottom-left and the zoom-nav button
cover parts of the NQ Today account row (third card's name).

## Lag hotfix (16:00) + the one armed rule + floaters (commits after ead0fe28f)

Kit (`olympus/motion3d.js` / `.css`, PERF's lag report on pc 044a7f543): widget loops (globe, neural net, header stream) ride
`OlyPerf.raf(fn, {el: host, fps})` (else IO-gated timer-paced rAF; lite <= 30 fps); no loop with nothing real to move; no hologram /
lean / press-scale on a card taller than 0.6 x the screen (the map islands: PERF's 156-172 ms paint tasks); a touch leans a card only
when held 0.22 s (a scroll never moves a card); count-ups: max 6 at once, text at 30 fps; svg last-point dot breathes 4x on view.
`nq/nqnav.css`: the PC pill's heartbeat dot animates opacity / transform (was box-shadow = a main-thread paint every frame, every NQ page).

1. `python tools/bump_versions.py --apply --base <land commit>`. The kit is `?v=2` in this branch's 16 loaders; day-olyorg's 4 landed
   loaders still say `?v=1` and MUST move too (the map lag lives in the kit): `gate/index.html`, `hub/index.html`, `hub/arena.html`,
   `hub/map.html`. Also bump the tags of `nq/nqnav.js` (every page that loads it; nqnav.js loads `nqnav.css?v=5` itself),
   `nq/acctcore.js` (its importers), `gate/gate.js`, `gate/arenas.js`, `pc_feed.js`. Root `sw.js` cache as usual.
2. Hand edit (day-olyorg's `gate/home3.js` line 27, land-x only): the reactor's "N armed" reads the same count as everything else:
   `var armed = N.armed && N.armed.n != null ? N.armed.n : cards.filter(function (c) { return c.armed === true; }).length;`
3. `tests/test_no_blitz_public.py` CODE_BASELINE: this branch adds the same `"olympus/motion3d.js": 1` line as land-x (identical: merges
   clean) and `"gate/gate.js": 1` at the dict end (the armed rule skips the hidden bot's "ar" entry: hides, never shows).

## 17:15 landing: one armed count, floater rail, vault, Me tiles, brain CLS (commit after 87747a91e)

4. Bumps for this commit (`bump_versions --apply`, base = the 16:00 landing, where every kit loader says `?v=2`; not hand-bumped
   here so the tool moves them all): `olympus/motion3d.js` + `.css` (kit `?v=2` -> next in every loader: CHECK day-olyorg's 4,
   gate/index, hub/index, hub/arena, hub/map, moved too, and `trading/panelfx.js`'s own kit line, then panelfx.js's loaders), `nq/nqnav.js` (every page that loads it; it loads `nqnav.css?v=5` itself), `nq/acctcore.js` (`?v=10` in accounts.js,
   share.js, live.js, x-accounts.js, pillars/pillarsfeed.js), `nq/accounts.js` (accounts.html `?v=11e6m`), `gate/gate.js`,
   `gate/arenas.js`, `pc_feed.js`, `brain/brain.js` + `brain/brain.css` (brain/index.html `?v=n4a`). Root `sw.js` cache as usual.
5. Tests changed: `tests/test_nq_walk390.py` c (the Accounts line now reads '6 accounts · N armed', not 'N live from the PC');
   `tests/test_olyfx.py` (39 checks: vault hide / --w dials, link tile, floaters over text on 4 pages, armedOf, brain CLS).

Files of other helpers fixed here (coordinator's go-ahead): `gate/gate.js`, `gate/arenas.js` (Home: armed from the post's "ar"),
`pc_feed.js` (overlayHome carries `live.ar`), `nq/acctcore.js` (`botsOf` reads "ar"; new `armedCount(cards)`), `nq/accounts.js`
(the header '6 accounts · N armed' and the tile 'Armed now N of M' = the pill's count; were 'N live from the PC' = fresh numbers and
'LIVE FROM THE PC 2 of 6' = has a balance), `nq/nqnav.js` + `nq/nqnav.css` (pill count; phone / tablet: one opaque 68 px rail right
above the dock holds Ask left, the PC pill middle, the grid + Home right, 20 px clear of the tabs (QA N3); body padding dock + 80 px),
`brain/brain.js` + `brain.css` (the 3D region tags move with a transform, not left / top: CLS 0.12 -> 0), `gate/home3.js` (item 2).
Kit: the vault box is gone when no goal bar has a number (was an empty card 'dials fill ... once the PC reports them'), reads
nq/accounts' `--w` goal bars (dials now show there), skips a '-' bar; a link tile (`<a>`) gets the class only, no node inside
(tests.test_me_hub j 'without the file' counted 5 parts).
Seen, not fixed (other helpers): nq/accounts' `#a3Host` (fx10 3D carousel) grows 284 -> 641 px seconds after load; with scroll
anchoring that jumps the page while the owner reads, and makes test_nq_nav b '390: the PC pill ... back on a scroll up' flaky
(fails on day-olyfx 87747a91e without this commit too; passes on most runs).

The ONE armed field: the PC post's `ar` (tools/pc_report.armed_core: per account `[on, armed]`; armed = the live gate the owner opened
with the live phrase + enabled + no disabled reason, on = enabled + bot running). Every screen: armed = on AND armed AND
`pc.running !== false`; the hidden bot never. It says the bot WILL send real orders for that account on its next setup; it does not
say the account traded today (that is the post's `at` rows).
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

## day-art (2026-12-07): the mockup look on the real Home (phase 1)

1. New files, no service-worker wiring needed (`gate/` and `olympus/` are in the root sw.js OTHER_APPS, never cached by it):
   `gate/art.css?v=1` (the whole look, scoped to `html.g-art`), `gate/art.js?v=1` (status pill text, money-strip "waiting for data", short
   "All N", hero motion on OlyPerf 'full' only), `olympus/art/*.webp` (12 pictures, 364 KB: home_hero, home_laurel_l/r, home_avatar and the
   8 group tiles tile_trading/money/markets/cities/kalshi/jarvis/plan/settings from the owner's clean PNGs, 448 px, each <= 45 KB).
2. Needs a version bump (bump_versions): `gate/temple3d.js` changed (it stands down when the painted groups are on: `data-art` on `.g-agrid`
   + `html.g-art`). No ?v= was hand-bumped; the two new tags use ?v=1.
3. Carries helper B's (day-ascB) `#realMoney` Money Truth strip hunk in `gate/index.html` VERBATIM (same markup and inline style), so the
   two merge cleanly. Land day-ascB with or before day-art: its `olympus/moneytruth.js` loader and `business/truth.html` fill the strip.
   Without it the strip shows "waiting for data" in every cell after 4 s (never a number).
4. Light look (`data-oly-scheme="light"`): `g-art` is not set, the page stays the old look; art.css hides the art bits there.
5. Swap a picture: replace `tools/web_public/olympus/art/<same name>.webp` (webp, <= 180 KB, keep the size or the width/height attrs lie).
6. Honest numbers: the pill reads gate.js's own model (PC report, its age, the bot switch, each bot's LIVE badge) + the CME Globex clock;
   no report / old report / bots off say so. No number is baked into any picture (the hero was painted over where the mockup had text).
7. Smoke: the 2 BAD (test_no_yahoo, test_atlas_deep) are FileNotFoundError from the sparse checkout (no data/), not this branch.
