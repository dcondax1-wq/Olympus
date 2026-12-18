## day-1218-oldstuff (12-18)

Owner 12-18 ~12:25 ET (a screenshot of the old JARVIS orb switcher): "get rid of all this old stuff there's still ways to get to it and I
don't want anything with it". The helper touched no worker, no `jarvis/apps.js`, no `olympus.js` APPS table, no `tools/build_web_dashboard.py`.
At landing:

1. `python tools/bump_versions.py --apply --base <this branch's base>` (dry run against the base: 324 changes in 205 files). It bumps:
   - workers: `sw.js` le-public-v339 -> v340; `jarvis/sw.js` jarvis-v142 -> v143; `kalshi/sw.js` k84 -> k85 (cascade: kalshi/index.html
     re-tagged). WHY jarvis-v143 matters: `jarvis/sw.js` precaches './' + './index.html' (the old shell) and answers navigations
     network-first with a 3.5 s wait, so until v143 reaches a phone an offline or slow open of /jarvis/ can still show the OLD shell
     without the new person guard (online opens get the new page at once).
   - ?v=: olympus.js o35->o36 (the seal goes to Home), gate-nav.js g23->g24 (the person link fixer; cascades agora-ui.js 21->22 and
     a11y.js a17->a18), jarvis answers.js 7->8, hud.js 4->5, ask.js 15->16, push-ui.js pu3 / pu4 -> pu5, renaissance botlight.js 4->5,
     ren-live.js d10->d11, home5.js 3->4, home8.js 2->3, pulse.js 1->2, actcore.js 2->3, settingscore.js s12->s13, aether brain.js
     a2->a3, plus the tests that pin those tags.
2. Optional, `jarvis/sw.js` SHELL: it still precaches the old shell's parts (switcher.js, ../olympus/doors.js?v=d15, jfx.js, ...). Only
   automation and ?stay=1 open that shell now; dropping them saves phone storage, nothing else.
3. Optional, `sw.js` notificationclick: it opens './' + the hash at the root; the root page forwards to Home, so the hash target is lost.
   Opening './renaissance/activity.html' (or the page the hash names) lands the tap where it points. The jarvis worker's push-sw.js opens
   './?open=<app>' when no /jarvis/ window is open: the new guard sends a person to Trading for open=nq|zenith|trading, else to Home.
4. Nothing to change in `jarvis/apps.js` or the `olympus.js` APPS table: More does not read apps.js, the seal no longer uses APPS, and the
   old rows only feed the old shell (automation). `hub/manual-sw.js` is network-first and re-saves each fresh copy: no bump needed.
5. Check once on the real iPhone: the phone-notifications card moved to More > Settings (more.html#alerts, jarvis/push-ui.js). It uses the
   SAME /jarvis/ worker (found by its scope; registered from more.html only after Allow), so a phone already set up keeps its subscription.
   Allow and "Send a test" from the installed app should work; if the iPhone refuses a worker outside the page's scope, say so and the
   card needs a /jarvis/ page in the new look.
6. Not lead-only, listed for sight: `tools/perf_budgets.json` nq eager_js_kb 648 -> 656 (gate-nav.js +4.8 KB, the person link fixer,
   loads on every nq page).

# LEAD_WIRES (day-olyperf, 2026-12-07): OlyPerf, the performance governor + the lag fixes

## Third landing (17:05): perf.js p3 (after land-x bb6573c26)

`olympus/perf.js` p3: on lite / off, btn3d's idle coin spin (`.b3d-spin`, the gate-nav icon now on nq/live) rests. It is an SVG
turned on Y, repainted every frame: ~300 ms/s of GPU on nq/live (land-x vs pc base: live's GPU +34% idle; with the coin resting
lite drops below base). Full tier unchanged. BUMP: every `perf.js?v=p2` -> `?v=p3` (bump_versions.py does it from the file
change; no loader is edited here on purpose). `tests/test_oly_perf.py` checks the coin: spins on full, rests on lite (48/48).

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
Seen, not fixed (other helpers): `olympus/zoomnav.css` `.zn-root { will-change: transform, filter }` makes NQ Home's whole
21,000 px `main#app` one permanent GPU layer (and the containing block of every fixed child); setting will-change only while the
zoom runs would free it. Every NQ Home `.ag-card` also carries `will-change: transform, opacity` (`olympus/scroll3d.css`).
Also seen, not fixed (other helpers): nq/accounts' `#a3Host` (fx10 3D carousel) grows 284 -> 641 px seconds after load; with scroll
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

## day-ascC

Research only (ASC-034 / 032 / 027 / 024, part of 031, then 035 + 026). Nothing live, no site file, no sizing changed. New area for `tests/run_area.py` (lead's file):

```python
AREAS["kit"] = ["research_kit", "registry", "mc_engine", "bayes_edge", "decay"]   # day-ascC 2026-12-07: research/kit + research/registry (~30 s, no data needed)
AREAS["factory"].append("registry")                                       # tools/factory/run.py --registry appends one row per card
```

1. `research/kit/` (bars, sim, stats, mc, bayes, quant_round) is imported as `kit` with `sys.path.insert(0, "research")` (the repo root
   has `research.py`, so `research.kit` cannot be a package path). Data folder: env `KIT_DATA` or `<repo>/data`.
2. With data: `KIT_DATA=<data dir> KIT_QUANT=<12-07 scratch quant dir> python -X utf8 -m tests.test_research_kit` adds the kit == harness
   parity (1,320 ORB trades, 800 mixed signals, placebo, DSR) and the 17-variant recompute; without them it runs the synthetic + golden part.
3. Registry: `python research/registry/check.py` validates (exit 0). Suggest a ship/land step: a helper's manual study adds one row with
   `check.append(row)`; the factory nightly can pass `--registry research/registry/experiments.jsonl` (off by default, nothing else changes).
4. `research/lab/edge_post.json` (asof 2026-12-07) is ready for a Strategies card (not wired; site files untouched). Refresh:
   `python research/kit/bayes.py` (~40 s). The forward trades are the backtest twin after 2026-10-14, not broker fills.
5. Not done (follow-ups, not started so nothing half-wired): factory core still has its own simulator (ASC-034 "factory imports sim"),
   the old MCs (engine/eval_mc.py, tools/fates/build.py, tools/money/fleet_plan.py and ~30 tools with their own paths) do not call
   `kit/mc.py` yet (ASC-027 adapters). ASC-031 is only PART done: the 12-07 portfolio MC is re-run through Dec 4
   (`research/handoff/2026-12-07/fresh/`: run.py, fresh.json with readout + limits, ext_trades.csv); payodds A/B, fleet_plan and the
   factory books still end 2026-10-16 and need the units / books rebuild (ASC-087) first. The helper tool refused a REPORT.md file:
   the old-vs-new table is in the day-ascC hand-back; write `fresh/REPORT.md` from it if wanted.
6. Registry rows to keep in step: when ASC-031 / ASC-087 land their re-runs, add rows with `check.append` (ids must be new).
7. ASC-035 + ASC-026 (the owner's "is LIT's slump normal or is the edge gone?"): `research/kit/decay.py` -> `research/lab/decay.json`
   (forward bands, SPRT / CUSUM with simulated false-alarm and miss rates, current state, trades-to-alarm, plain-English `verdict`)
   and `research/lab/forward_bands.json` (p5..p95 fans of cumulative R and base $ for N = 1..100 trades, both reference windows, plus
   the forward line) for a Strategies chart (not wired; site files untouched). Refresh: `python research/kit/decay.py` (~40 s).
   Tests: `python -X utf8 -m tests.test_decay` (~2 s). Registry row `2026-12-07-kit-decay-forward-bands` added.
   **`research/handoff/2026-12-07/fresh/DECAY.md` was NOT written**: the helper tool refuses report .md files and I did not route
   around that with a shell write; the DECAY.md text (verdict paragraph + tables) is in the day-ascC hand-back, ready to paste, and
   the same verdict is `decay.json["verdict"]`. Preview of the fan chart (not in the repo): scratchpad `previews/asc/C_01_forward_fans.png`.
   When the PC's real fills for Oct 15 - Dec 4 are in, append them as forward trades and re-run (the twin is not broker fills).

## day-ascD
Branch `day-ascD` (base pc 044a7f543), committed, not pushed. No bot / live code, no sw.js, no APPS table touched. New files are tools + tests + one report.

1. **ASC-124 history scan** (`tools/history_scan.py`, `tests/test_history_scan.py`, report `research/ops/history_scan.md`). One command:
   `python -X utf8 tools/history_scan.py` (about 5 min on the full history, reads the object store, works on a sparse checkout; `--since N` for a quick run).
   Result on 6,980 commits / 14.4 M added lines: **0 looks-live credentials, nothing to rotate**; 163 fixture hits (all under tests/ or marked
   fake; private-key hits there are header lines only); 55 identity hits to judge (all masked): 12 broker account ids (all in files no longer at
   HEAD, Oct 25-Nov 10), 1 tailnet name + 1 Tailscale address + 7 personal folder paths (all gone from HEAD), 34 e-mail strings (29 still at HEAD, in
   agency lead files, workflow / helper scripts, a patch and update_source.json; not individually classified, listed masked with file + commits in the report). The commit author e-mails (3 non-noreply) are git
   metadata. Lead: before the private flip read the "Identity" table once; no rotation is needed. Making the repo private does not erase old clones.
   Re-run right before the flip (same command; exit code 1 only if a looks-live credential appears).
2. **ASC-097 CRONOS revive** (`tools/cronos/run.py`, `__main__.py`, `tests/test_cronos.py` +4 checks, `docs/CRONOS.md` section). Measured in a full
   checkout: `python -X utf8 -m tools.cronos --group nightly --out pub` = FATES 168 s, ODEON 3 s, PANTHEON 4 s, **~3 min, all 3 ok**, ~1 MB.
   What was broken: (a) nothing in the home repo runs the workflows, and `tools/cronos/site.py` only reads branches in GitHub Actions, so the
   published `cronos/status.json` says `published:false, tasks:null`; (b) a fresh cloud checkout has no previous `status.json`, so a nightly-only run
   would drop the weekly tasks' entries. Fixes: `--seed-url` (seeds status.json from the published copy), `status.json` now carries `published: true`.
   A sparse checkout fails FATES / ODEON / PANTHEON (missing `data/`, `research/`): the scheduled task must use a FULL clone of Olympus `pc`.
   **Scheduled task, every weeknight after the CME close (~23:30 ET; cron `CRON_TZ=America/New_York 30 23 * * 1-5`), exact commands:**
   ```
   cd /home/user/olympus && git fetch -q origin pc && git checkout -q -B pc origin/pc
   python -X utf8 -m tools.cronos --group nightly --out pub --seed-url https://dcondax1-wq.github.io/cronos/status.json
   rm -rf /tmp/cronos_dir && mkdir -p /tmp/cronos_dir && ln -s "$PWD/pub" /tmp/cronos_dir/cronos
   CRONOS_DIR=/tmp/cronos_dir python tools/gh_publish.py | tail -3
   ```
   Needs the Pages clone from the publish-site skill (`add_repo dcondax1-wq/dcondax1-wq.github.io access=push`, clone to
   /home/user/dcondax1-wq.github.io). gh_publish is capped at 6 publishes a day and skips when nothing changed. Sundays add a second task with
   `--group weekly` instead of nightly (tree + prometheus, up to 30 min each, skipped when their inputs did not change). A task failure is in
   `pub/cronos/status.json` (card goes amber), the run still publishes. Check after the first run: `https://dcondax1-wq.github.io/cronos/status.json`
   shows `published:true` and today's `last_run_t` for fates, odeon, pantheon. Verified here: the three real tasks + `site.apply` with CRONOS_DIR
   (fates / odeon / pantheon cards "fresh"); NOT run here: the final `gh_publish.py` push (no Pages clone in this sandbox).
   Optional later: an ODEON that sees the PC's newest bars needs `git fetch origin heartbeat` first (it works without, reels just lack the newest bars).
3. **ASC-115 STATE compaction** (`tools/state_compact.py`, `tests/test_state_budget.py`). NOT applied to STATE.md. Today STATE.md = 164,993 B;
   `python tools/state_compact.py --dry-run` (dated sections only: moves 23 of 24 -> 129,923 B because 'Live now' + 'Recent findings' alone are 95 KB);
   `--dry-run --deep` (also moves the 158 oldest dated bullet items of Live now / Recent findings / Built waiting) -> **26,564 B**. The remaining
   gap to 20 KB is the owner-facing standing sections themselves (head 3.3 K + Waiting 6.7 K + Next 2.9 K + Known reds 2.7 K + Pointers 4.5 K = 20 K),
   so 20 KB needs a hand trim of those, or call the budget 28 KB. At landing: `python tools/state_compact.py --apply --deep` (history goes to
   `docs/STATE_HISTORY.md`, verbatim, newest block on top; second run is a no-op). Then, if wanted, add `tests.test_state_budget --strict` (hard limit
   30,000 B) to `tests/smoke.py` (lead's file, not edited here; without `--strict` the test only checks the tool and never fails on size).
4. **ASC-068 roll report** (`tools/roll_report.py`, `tests/test_roll_report.py` 18 checks on fixtures: clean Dec 10 roll, old-contract order, chart
   still on 12-26, ~250-pt gap, thin / partial / missing bundles, the past Sep 2026 roll). After Dec 10 17:05 ET the PC packs the day bundle; on
   Fri Dec 11 evening (second session in) run in a cloud session: `python tools/data_pull.py && python -X utf8 tools/roll_report.py --days data/pc_days --roll 2026-12-10 --sessions 2 --board`
   (exit 0 VERIFIED, 1 NOT VERIFIED with the failing check named, 2 WAITING; `--board` posts the one line as a Board note; `--json` for machines).
   Before 17:05 ET Dec 10 / 11 it says WAITING. Add `AREAS["pc"]` entries for `history_scan`, `roll_report`, `state_budget` in `tests/run_area.py` (lead's file).

Tests (all in the sparse worktree unless noted): `tests.test_history_scan` 11/11, `tests.test_roll_report` 18/18, `tests.test_state_budget` 14/14,
`tests.test_cronos` 99/100 here (the 1 fail = "weekly inputs exist", needs `data/NQ_5m.csv`, absent in the sparse checkout; same at base) and 103/103
in a full-data overlay, `tests.test_repo_secrets` 13/14 (b. "git author email" fails identically at base), smoke 9/11 (test_no_yahoo and
test_atlas_deep: FileNotFoundError from the sparse checkout, not touched files).
# LEAD_WIRES: day-olyworld (Olympus HQ, `world/`), 2026-12-07

Helpers never edit `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table, or ORGANIZE's / FX's files.
This is everything the lead (and ORGANIZE) wires so `world/` goes live. Order matters: 1 before 2.

## 1. Land the governor first (day-olyperf)
`world/index.html` and `world/hero.js` (through the page) expect `../olympus/perf.js?v=p1` (OlyPerf, branch `day-olyperf`, 381c116e9).
It is NOT committed on day-olyworld (it was copied in for testing only). Without it world.js falls back to a built-in stand-in
(tier from the device only, no 45 fps drop to lite), so it still works, but land day-olyperf first.

For PERF (not changed here, perf.js is theirs): `measure()` drops every frame gap over 250 ms as a hitch, so a page that only
draws < 4 frames a second never reaches the 45 fps rule and keeps `full` for good (measured: 0.2 fps at 4x throttle, OlyPerf.fps() 0,
tier stayed full). world.js has its own stall guard for that case (5 gaps > 250 ms in a row after the first 3 frames -> lite, not when
the tier is forced); a shared fix in perf.js (count a run of long gaps as low fps) would cover every 3D page.

## 2. Publish the folder: `tools/build_web_dashboard.py` (~line 1243)
Append `"world"` to the app tuple `for app in ("jarvis", "gate", ..., "warroom", "brain"):` (after `"brain"`).
Without it the site build does not copy `world/` and the phone gets a 404.

## 3. Root service worker: `tools/web_public/sw.js`
- `OTHER_APPS`: append `'world/'` after `'brain/'` (network first + last good copy offline, like every app folder).
- `CACHE`: `le-public-v264` -> `le-public-v265` (or the next free number when you land).
- `SHELL`: no change (the city is not precached; it works offline after one visit through `le-apps-v1`).
- If you use `tools/wire_new_apps.py` instead, note it also adds apps.js / olympus.js / intro / transitions rows; world/ does not need those (see 6).

## 4. Home / Gateway entry point (ORGANIZE owns gate/, hub/, gate-nav.js, the map)
Home (`gate/index.html`, next to the War Room link, ~line 78):
```html
<a class="g-wr" data-to="world/" href="../world/" aria-label="Open Olympus HQ: the city of every bot, live"><i></i>HQ</a>
```
The map / hub list (`hub/`, `docs/OLYMPUS_MAP.md`): one row `world/ | Olympus HQ | the 3D city: 6 landmarks, each with one live number, tap to enter`.
`olympus_nav` wants every page <= 2 taps from Home, so the Home link (or an arena link) is needed before `world/` counts as reachable.
Inside world/ the header already links back to `../gate/`, and the Gateway landmark opens the list of all places (6 landmarks + Home,
War Room, Trading, Money, Strategy forge, Jarvis).

## 5. Landmark heroes in the arena headers: `OlyWorld.hero`
```html
<script src="../olympus/perf.js?v=p1"></script>          <!-- every Olympus page has it first -->
<script src="../world/hero.js?v=1" defer></script>
<div id="arenaHero" style="height:200px"></div>
<script>
  addEventListener('DOMContentLoaded', () => OlyWorld.hero(document.getElementById('arenaHero'), 'prometheus')
    .then((h) => { window.__arenaHero = h; }));            // h.stop() frees the WebGL context when the header goes away
</script>
```
- Kinds and the number each one shows (all from the published data, "waiting for data" when missing):
  `titan` (today's $ per real account: Trading / NQ header), `prometheus` (bot thoughts in the last 2 h: Brain / War Room),
  `aegis` (room left, vault door opens with it: Aegis / risk), `reactor` (research items dated in the last 14 days: Clio / research),
  `athena` (ideas on file: Archive), `gateway` (the portal: Home or Gateway).
- `opts`: `{ caption: false, fps: 30, lazy: true (default: loads when the box nears the screen), model, demo }`.
- Handle: `{ kind, still, why, set(model), stop(), stats() }`.
- One live 3D per page: a hero takes a WebGL context only when none is live on the page. Beside dash3d (or a second hero) it is a 2D
  still; if dash3d starts after it, the hero gives its context back within ~1 s and keeps its last frame as the still. The hero always
  yields: on an arena page that keeps the dash3d header emblem, the hero is a still; drop the emblem there if the hero should move.
- Tier `lite` / `off` (or no WebGL) = the still, no context. The caption has its own dark backing (bottom ~40% of the box).
- Gallery to look at all six: `world/heroes.html?k=<kind>&demo=1` (SAMPLE numbers).

## 6. Not needed
- `jarvis/apps.js` / the `olympus.js` APPS table: no change unless you want `world` in the app registry or search (gate-catalog).
- No new data: `world/` reads `home.json` (+ the PC post via `olympus/truth.js?v=r20`) and `research/hub.json`, which are already published.
  No account ids and no BLITZ reach the page (`worlddata.js` keeps names + $ only and drops BLITZ / paper / cloud rows).

## 7. Tests
- `tests/test_apps_list.py` a.: `world` joins the folders with no BUILT_INS row (`pc`, `atlascity`, `gate`, `hub`): it is a place reached
  from Home, not a launcher tile. If you give it a BUILT_INS row instead, drop it from that tuple.
- `tests/run_area.py`: `AREAS["olympus"].append("olyworld")  # day-olyworld 2026-12-07: Olympus HQ world/ + OlyWorld.hero (tests/test_olyworld.py)`.
  suite_map picks it up by itself (the suite names `tools/web_public/world/`).
- Perf proof, by hand (takes the browser lock): `flock -w 2400 /tmp/olympus_browser.lock python -X utf8 tools/olyworld_perf.py --secs 10`.

## 8. Version tags when world files change later
`world/index.html`: `world.css?v=1`, `world.js?v=1`; `hero.js` loads `heroes.js?v=1`; pages embed `hero.js?v=1`.
Bump the matching `?v=` (and the sw CACHE) when you change one of them.

## day-ascB (PROJECT ASCENSION helper B, 2026-12-07: ASC-001 money truth, ASC-002 expense draft, ASC-184 Home money line, ASC-006 ATLAS first-payout card)

1. **Wire the build (must, else the site shows "waiting for data"):** `tools/web_public/money/` is gitignored, so `money/truth.json` only
   exists if the build writes it. In `tools/build_web_dashboard.py`, right after the `money_engine` / `money_publish` block (before Jarvis):
   ```python
   # CHARON money truth (ASC-001, day-ascB): <site>/money/truth.json, 4 buckets never mixed; --live = the PC's numbers via tools/board.py; never fatal
   try:
       import subprocess
       rmt = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "money", "truth_build.py"), "--site", out, "--live"],
                            capture_output=True, text=True, timeout=120)
       print(f"  money/truth: rc={rmt.returncode}")
   except Exception as e:  # noqa: BLE001
       print(f"  money/truth: skipped ({e})")
   ```
   Without `--live` (no network) the open bucket says "waiting for data"; the other three still build from research/business/*.csv.
2. **run_area (lead's file):** `AREAS["money"].append("money_truth")` and `AREAS["olympus"].append("money_truth")` (builder + node + static
   ~3 s; browser part ~40 s, `MONEYTRUTH_NO_BROWSER=1` skips it). tests/test_numbers_audit.py has a new part f (money truth) too.
3. **Version tags:** new tags only (`olympus/moneytruth.js?v=1`, `business/truth.js?v=1`); `gate/index.html` changed (inline style + markup
   + one loader line), no existing `?v=` touched: run `tools/bump_versions.py` as usual. sw.js not touched (new files: `olympus/moneytruth.js`,
   `business/truth.html`, `business/truth.js`; add them to the shell list if the PWA should cache them).
4. **Catalog / search (lead):** the new page `business/truth.html` "Money Truth" (Money group): add it to `olympus/gate-catalog.js` / the map /
   the Money arena subs if wanted (not edited here). Home's line already links to it.
5. **Decide cards added** (`business/decisions.json`, status open): `atlas-first-payout` (ASC-006, owner yes/no; on YES the lead changes the
   ATLAS first-payout ALERT line $1,350 -> $1,600 only: engine/funded_life / account_b first_at_min push text, never sizing) and
   `confirm-purchases` (ASC-002; on YES run `python tools/business.py add-expense ...` for the 4 draft rows of
   research/business/expenses_draft.csv, then mark them `confirmed` there; on NO apply the owner's note).
6. **ART helper (restyle):** markup is semantic: Home `a#realMoney.g-realm[data-moneytruth=line]` > `.g-rm-head`, `.g-rm-row` >
   `.g-rm-c.mt-paid|mt-spent|mt-net|mt-open` (each `[data-k]`, `[data-usd]` = the number, `[data-tone]` up/down/sim, `[data-wait]` when unknown)
   > `small.mt-label` + `b.mt-value`, `.g-rm-foot`; `[data-stale]` on the line when the file is old. Its CSS is one inline `<style>` block right
   above it in gate/index.html (fixed height 92px = CLS 0; keep a fixed height). Money Truth page: `section.mt-card[data-bucket=realized|open|spent|projections]`
   > `.mt-title`, `.mt-tag`, `.mt-what`, `.mt-big[data-usd]`, `.mt-list` > `.mt-row[data-status][data-estimate]`; `#netV[data-usd]`; `main[data-stale]`.
7. **Open (not done here):** ASC-001's "Ledger, Hera, My MFFU Accounts and the NQ hero read money only from truth.json" is NOT done: those 4
   pages still use their own sources (test_numbers_audit part f prints them). Next: mount `[data-moneytruth="line"]` / OlyMoneyTruth on each.

**truth.json schema (v1, kind "olympus-money-truth")**
```
{ v, kind, built (epoch s), asof (ISO ET), stale_after_h (36), rule,
  realized:    { label, state "ok"|"waiting", total ($, cents) == sum(payouts.csv received_usd), n, items[{date, firm, requested, received, method}], source, asof },
  spent:       { label, state, total == confirmed_total (expenses.csv only), n, items[{date, what, type, usd, status "confirmed"}],
                 draft_total, drafts[{date, what, type, usd, status "draft: owner to confirm", note}],
                 questions[{..., status "unknown: owner to say if bought"}], source, draft_source, asof, note },
  open:        { label, sim: true, state "ok"|"waiting", total (whole $) | null, items[{name, plan, stage, start, balance, profit, asof}], asof, source, note },
  projections: [{ id, label "ESTIMATE: ...", usd, range{bad_market, good_market}, basis, source, asof "YYYY-MM-DD" }],   <- never summed
  net:         { label, state, usd = realized.total - spent.confirmed_total | null } }
```
Never added together: open (sim) and projections are never in net. No account ids, no BLITZ (filtered by name), no email.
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

**day-ascB tests (2026-12-07 ~16:30 ET, sparse worktree):** test_money_truth 33/33 (browser part included); test_numbers_audit part f 5/5
(full suite 40/41 in a full-research overlay: the 1 red = 3 'mffu-dll' hits in docs/LUCID_SETUP.md, business/mffucenter.js, cities/world/world.json,
untouched here); run_area olympus --only home_six,olympus_org 2/2; test_gate_page 91/92 (red = nq breadcrumb top row, nq/ + gate-nav untouched);
decide 30/31 + business_pages 39/41 (same reds at base 044a7f543: decision sources with "(Card 2)" suffixes / MFFU view + doors);
smoke 9/11 (no_yahoo, atlas_deep: data/ not in the sparse checkout); no_blitz_public OK; repo_secrets 13/14 (.claude hookify files, untouched).

## day-art phase 2 (2026-12-07): Olympus HQ City as a painting, 6 rooms, the Money Truth skin

1. New files (no wiring needed: `world/`, `business/`, `olympus/` are already app folders in OTHER_APPS and the publish tuple):
   - `world/hq.html` + `world/hq.css?v=1` + `world/hq.js?v=1` (ES module, imports `./worlddata.js?v=1`, the 3D city's own model):
     **Olympus HQ City**, the owner's painting (mock2) as the scene. 6 live labels (Brain = bot thoughts, Vault = room left,
     Reactor = research new, Archive = ideas on file, Wall = today's $, Portal = places), every number real or "waiting for data".
     Tap a building or label: the camera glides in (OlyPerf 'full' only) and its room opens (`#screens #brain #vault #archive
     #reactor #portal`, so back works and rooms deep-link) with that place's real numbers and a door to its page. Wall of screens:
     one screen per account ($ today), plus the bots' level and the CME clock. Vault: paid / spent / net from money/truth.json
     (OlyMoneyTruth) + room left. "3D" (top right) = `world/index.html?intro=0`. `data-ag-nonav` (own Home button in its top bar).
   - `business/truth-art.css?v=1` skins helper B's Money Truth page (mock3): the money hall behind it, each of the 4 boxes with its
     own vault from the same picture, gold serif title. `business/truth.html` gets 4 lines in <head> (perf.js p3, which it lacked,
     a preload of the hall, the stylesheet); no markup or number change.
   - `olympus/art/`: hq_city_top / hq_city_bottom, room_brain / vault / portal / archive / reactor / screens, money_hall
     (21 pictures, 1.27 MB in all, each file under 115 KB; budget 1.5 MB).
   - `tests/test_art_pages.py` (static + browser, under a minute). Please add to tests/run_area.py:
     `AREAS["olympus"].append("art_pages")       # day-art 2026-12-07: painted Home, HQ City + rooms, Money Truth skin`
2. Home: your `.ga-herolink` is retargeted (same anchor, no second link): `data-to="world/hq.html" href="world/hq.html"`. In art mode it
   now covers the whole painted hero and wears a small glass "HQ City ›" chip (end of gate/art.css); avatar, bell and the status pill
   stay on top and tappable.
3. `tests/test_stage3d.py`: the Home temples check now accepts the painted Home (`mode == "art"`: no `.gt3d`, 8 painted tiles).
4. Map row suggestion (docs/OLYMPUS_MAP.md / hub map): `world/hq.html | Olympus HQ City | the painted city: 6 buildings, a live number each, rooms inside`.
5. Not done on purpose: the NQ cockpit (mock1). The NQ first screen already is the 3D cinema look the owner picked; a painting behind
   that WebGL would fight it, and the cockpit painting is not in the repo.
