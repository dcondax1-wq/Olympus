<!-- day-1215-jvclean, 2026-12-15: fix 3 of docs/perf/VISUAL_QUALITY_GAP.md for Jarvis + Renaissance Home. Measured with docs/perf/vq/pages.js + fetches.js
     (python -m http.server on 127.0.0.1:8765 serving tools/web_public, CPU-only cloud Chromium, iPhone 14 at 390x844). "Before" = origin/pc 776e9bff. -->
# Jarvis and Home, cleaned: same look, fewer loops, less download

## What changed

| File | Change |
|---|---|
| `jarvis/hud.js`, `jarvis/home3d.js`, `jarvis/backdrop.js`, `jarvis/index.html` (stars) | Their own `requestAnimationFrame` loops now ride OlyPerf's one shared loop (`OlyPerf.frame`, the API only; `perf.js` untouched). Before perf.js has loaded (it loads after `load`), a plain frame, as globe.js already does. The constellation (home3d) now sleeps while its canvas is off screen: it drew 24 times a second below the fold. |
| `jarvis/index.html` | Endless CSS loops (orb spins, status blinks, breathing cards) in a home block more than 300 px off screen are paused, through the Web Animations API, and resumed before the block reaches the screen. Only endless loops are touched; only loops it paused itself are resumed; and only where the page's CSS still has them running (for example, dashfx's idle edge stays paused). Entrance and one-time animations are untouched. Reduced motion was already honoured by each kit's CSS (`animation: none`), so nothing is left for this code to pause there. |
| `renaissance/fullscreen.js` (the "fast tabs" warmer loaded by every Renaissance page) | Warms the 3 likeliest next tabs (Home, Trading, Planner, JARVIS minus the current one), one per idle slot. It fetches each file once per launch and skips whatever the page already loaded. It never runs on `saveData` or a 2g/3g link. Before, it warmed all 5 other tabs and kept a separate "seen" list per page, so `base.css` was fetched 5 times, `fullscreen.js` 5, `botlight.js` 4 and `names.js` 4. |
| `tests/test_fast_tabs.py` | The static check now follows the 3-tab warmer. |

**base.css:** every Renaissance page already links the same URL (`base.css`, no `?v`). The browser therefore caches it once, and the 5 fetches all came from the warmer. No `?v` change was needed.

## Numbers, before → after

| Measure | Jarvis before | Jarvis after | Home before | Home after |
|---|---|---|---|---|
| Scripts loaded | 94 | 94 (none removed: each is used) | 14 | 14 |
| Never-ending animations running | 31 | 3-7 (only the on-screen ones: HUD caret, status dot, button coins) | 0 | 0 |
| rAF callbacks per frame | 2.6 (2.1 steady) | **1.0** | 0 | 0 |
| Main-thread busy, 6-11 s window | 784 ms/s | 708 ms/s | 11 | 11 |
| Main-thread busy, steady 15-20 s, tier forced full | 647 ms/s | **511 ms/s** (-21%) | – | – |
| Worst frame, 6-11 s window | 717-950 ms | 783-867 ms (see below) | 17 | 17 |
| Requests / KB on open | 217 / 4,254 | 217 / 4,258 | 70 / 1,348 | **43 / 974** |
| Prefetch (fetch) requests / KB | – | – | 49 / 918 | **22 / 543** (the 22 include the page's own live data, ~250 KB) |
| Page errors | 0 | 0 | 0 | 0 |

The millisecond figures come from a CPU-only cloud browser. The counts carry over to the phone.

## The 950 ms frame is the 3D sky's first appearance under the frosted glass

The one huge frame lands about 9 s after opening, right after `backdrop.js` draws its first frame. The JS profile shows almost no script in it ("(program)", that is native compositing). I checked it two ways:

- With `backdrop.js` blocked, the frame is gone.
- With every `backdrop-filter` stripped and the sky left on, the frame is also gone.

So it is the browser re-blurring every glass panel over a newly live WebGL layer. In this container that blur runs in software (SwiftShader). There is no JS to split or defer: the sky is already built in idle slices (`compileStepwise`). I tried an extra "warm draw" per object, and it did not move the frame, so I reverted it. On an iPhone the blur runs on the graphics chip. Shrinking this frame would mean changing the look (fewer or smaller glass panels over the sky), which is out of scope today.

**Interaction for the governor helper (perf.js):** Jarvis's loops now run on the shared loop, so OlyPerf measures frames whenever the HUD is on screen, not only during its 5 s probe. In this container the sky's first-frame stall then trips `lite` (fps < 45 over 3 s). Run with `?oly-tier=full` (as the tests do) to compare looks. On a phone at 60 fps, a single stall would have to exceed about 750 ms inside one 3 s window to trip it. Low Power Mode's 30 fps already tripped the 5 s probe before this change. The retune ("judge by long freezes, not one stall") should treat one isolated long frame as a stall, not as slowness.

## Screenshot proof

390x844, iPhone 14 emulation, clock fixed, CSS/WAAPI animations parked at t=0, Jarvis at `?oly-tier=full`, top plus 2 scroll positions (Jarvis scrolls inside `#home`). The images are in [after/jarvis-home/](after/jarvis-home/), each one before | after.

| Shot | Pixels differing (>24/255) | Before vs before (noise) |
|---|---|---|
| Home top, 844, 1688 | **0 / 0 / 0** | 0 / 0 / 0 |
| Jarvis top | 14 px (0.00%) | 239 px |
| Jarvis 844 | 8,545 px (2.6%), all inside the live 3D market globe (WebGL dots twinkle by time) | 8,022 px (2.4%) |
| Jarvis 1688 | 18 px | 15 px |

Verdict: no visible change. The only differences are the live WebGL canvases, which differ just as much between two "before" runs.

## Proposal for the lead: faster tab switches through sw.js (not edited)

Renaissance pages are not in `OTHER_APPS`, so `sw.js` answers them like this:

- `?v=` files are cache-first, which is good.
- Unversioned files (`*.html`, `base.css`, `obsidian.css`, `ob2.css`, `names.js`, and `ren-live.js` on 3 pages) are served from cache but revalidated over the network on **every** tab open, which costs about 5-8 background requests per switch.

1. **Precache the tab shell at install.** Add the 6 tab pages plus their shared CSS/JS to `SHELL`, or to a second `ren-shell` list fetched in `install`. The first tap after the worker installs is then served from cache without waiting for the idle warmer. Once a worker controls the page, the warmer could skip its fetches.
2. **Version the unversioned Renaissance files at landing** (`bump_versions`). They then fall into the cache-first `?v=` branch and stop being revalidated on every tab.
3. **Make `ren-live.js` use one URL.** Home loads `ren-live.js?v=d6` and Trading, Planner and More load `ren-live.js`. That is 2 cache entries and 2 downloads of a 31 KB file (I did not hand-bump it, per the rules).
4. Optional: navigation preload for the Renaissance pages, so a stale-while-revalidate HTML refresh overlaps the page start.

## Not done or left as is

- **Script count (94):** unchanged. Each script is used, and merging them is a bundling job, not a cleanup.
- **The 950 ms frame:** explained above. It is not fixable without a look change.
- **`status_feed.json` fetched 3 times on Home:** it comes from 3 live readers (`ren-live`, `botlight`, the feed lib), each `no-cache` by design. Left as is.
- **`olympus/warp.js`:** Home does not load it (it is not in Home's tags or the warmer). Nothing to change.

## Tests

- `python tests/smoke.py`: 11/11 green.
- `run_area.py jarvis --changed origin/pc` (with the browser): 14/19 suites, 1,027 checks passed and 21 failed. **origin/pc fails the exact same 21 checks** in the same 5 suites: jarvis_skills router/search, jarvis_apps non-ASCII apps.js plus the look check, jarvis_voice, jarvis_hub (jarvis/sw.js SHELL, planner/market data, gutter, centerpiece) and jarvis_fx (dashfx load order).
- `run_area.py olympus --changed origin/pc`: 15/23 suites, 950 passed and 9 failed. **origin/pc fails the same 9 checks in the same 8 suites** (prometheus, pantheon, olympus_nav, ascend_home, ascend_bots, home_fx, supercore, kgraph). fast_tabs passes.
- The first run had no Python Playwright. I installed `playwright==1.63.0` to match the pre-installed Chromium; the test kit already launches `/opt/pw-browsers`.
