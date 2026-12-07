# LEAD_WIRES (day-olyperf, 2026-12-07): OlyPerf, the performance governor + the lag fixes

## Third landing (17:05): perf.js p3 (after land-x bb6573c26)

`olympus/perf.js` p3: on lite / off, btn3d's idle coin spin (`.b3d-spin`, the gate-nav icon now on nq/live) rests. It is an SVG
turned on Y, repainted every frame: ~300 ms/s of GPU on nq/live (land-x vs pc base: live's GPU +34% idle; with the coin resting
lite drops below base). Full tier unchanged. BUMP: every `perf.js?v=p2` -> `?v=p3` (bump_versions.py does it from the file
change; no loader is edited here on purpose). `tests/test_oly_perf.py` checks the coin: spins on full, rests on lite (48/48).

## Second landing (tonight): what changed after 381c116e9 (already in land-x / the 14:00 landing)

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
