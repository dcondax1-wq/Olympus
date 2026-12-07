# dash3dB: what the lead wires (night-dash3dB, 2026-12-07)

Branch `night-dash3dB` (not pushed). New shared kit: `olympus/dash3d.js` (the only eager file, a deferred classic loader, ~7 kB with comments),
`olympus/dash3d-scenes.js` (three r160 by dynamic import, 4 scenes), `olympus/dash3d-flat.js` (the 2D pictures, no three.js),
`olympus/dash3d-data.js` (the rows both draw), `olympus/dash3d.css`; `jarvis/home-motion.js` + `.css` (no WebGL). Test: `tests/test_dash3d.py`
(added to `run_area.py olympus`). Screens at 390x844: `scratchpad/dash3dB/*.png` (session scratch).

## What is live on the branch (already wired, no lead step needed)
| Page | Scene | Data (never invented) |
|---|---|---|
| `cities/hub.html` (Research hub = Data City) | `city`: every live app's status card a building, height = freshness (log scale, 90 d = flat), colour = status, districts = the arenas; slow orbit, drag, tap -> name, age, status, kpis + Open | each live app's `<app>/jarvis.json` (t, stale_after, status, kpis), apps-list + gate-catalog for arenas / hidden |
| `agency/index.html` (owner HQ only) | `funnel`: Leads -> Called -> Proposal -> Paid rings, leads flow as particles, how far each gets = the real share; tap a ring | the numbers the HQ card already shows (`#hqPLeads` ...), followed live (MutationObserver) |
| `hub/arena.html?a=<id>` | `ring`: a spinning card carousel (<= 18 apps) or a clustered constellation (Archive door) | `OLYMPUS_GATE.arenaLayout` (front page first, opened at `frontPath`) |
| `hub/index.html?h=settings&t=help` (A to Z) | `ring` `data-d3-arena="az"`: every live app as a constellation, grouped by letter | `OLYMPUS_GATE.apps` minus hidden |
| `settings/`, `inbox/`, `clio/`, `atlas/`, `pc/` | `emblem` header: the app's glyph medallion in a gyroscope + particle field; its status-card kpis orbit as moons (tap = the number) | the app's own `jarvis.json` (none for atlas / pc: emblem only, no numbers) |
| `jarvis/index.html` home | `home-motion.js`: the 3 first tiles float in 3D, lean to the finger, a status ring spins in the tile's real tone (ok mint / warn gold / bad red); the cards below flip up in 3D as they arrive | the tiles' tone classes from home-cards.js |

Gates everywhere: LITE / 3D Off / weak phone / no WebGL -> the 2D picture (same rows); reduced motion -> one still frame; loads after `load` + idle
and only near the screen; sleeps off-screen / hidden / `OLYMPUS.frameGap`; slow frames step down (pixel ratio 1 + half particles -> 30 fps ->
2D). One WebGL context per host; a removed host is disposed. `perf_sweep.py --static --check`: 35 apps, 0 over budget.

## Lead wires (files a helper may not touch)
1. **gate/ More + A to Z sheet** (gate/ belongs to the Home helper): one host + 2 tags give it the same constellation:
   `<link rel="stylesheet" href="../olympus/dash3d.css?v=d1">` and `<script src="../olympus/dash3d.js?v=d1" defer></script>`, then in the A to Z
   sheet `<div class="d3-host" data-dash3d="ring" data-d3-arena="az"></div>` (or `data-d3-arena="else"` under More). If the sheet is drawn by JS
   after load, call `window.OLY_DASH3D.mount(el)` on it.
2. **Service worker precache** (`sw.js`, lead only): add `olympus/dash3d.js`, `dash3d.css`, `dash3d-flat.js`, `dash3d-data.js` (small; the
   scenes file can stay network-first with three.js). Without it the 3D still works online; offline the pages show their normal content.
3. **More apps**: any page gets the moving header with the two tags above + `<div class="d3-host" data-dash3d="emblem" data-d3-app="<id>"
   data-d3-json="jarvis.json"></div>` right under its header (only on pages with no 3D scene of their own: one GL context). Left for the
   NQ / Money / Kalshi helper's areas (nq/, business/, kalshi/, gate/) and the client pages (never).
4. Versions: bump `?v=d1` if you change the kit; `tools/build_web_dashboard.py` needs nothing (all files are static under `tools/web_public/`).

## Tests run (worktree)
- `python -X utf8 -m tests.test_dash3d`: all green (static, node data, browser: city tap, flat, LITE, still, funnel, ring tap, Jarvis on/off).
- `python tests/smoke.py`: 10/11; the red one (`test_atlas_deep`) needs `research/runs/baseline.json`, which this sparse worktree left out
  (disk was full: 53 MB free at start), not this change.
- Area suites (this branch vs the base f47e3f4bd): dash3d 92/92, web_hub 23/23, agency 119/119, clio 47/47, inbox 39/39, settings 92/92 green.
  Red on BOTH base and branch (not this change): olympus_nav a+c, olympus_map (stale map), site_sweep a (gate/ links), research_hub a, hubs 5, atlas2 (import).
  cities_page 256/257 (d: the Athens map banners; cities/index.html untouched here). web_hub CLS was 0.09 from the hosts growing in: fixed by the stage in the markup.
