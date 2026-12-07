# FX3D: what the lead wires (night-fx3d, 2026-12-07)

Branch `night-fx3d` (not pushed). Helpers do not touch sw.js / build_web_dashboard.py / jarvis/apps.js / the olympus.js APPS table: these are yours.

## New files (tools/web_public/olympus/)
| File | Size | Loaded by |
|---|---|---|
| `btn3d.js` | ~24 KB (~8.5 KB gz) | `a11y.js` (and `gate-nav.js` on pages without a11y.js) after `load`, on idle, as `btn3d.js?v=b1` |
| `btn3d.css` | ~5 KB | `btn3d.js` adds it as `btn3d.css?v=b1` when the page has no link to it |
| `ambient3d.js` | ~7 KB | `btn3d.js`, only on a page with `<body data-fx-ambient="nebula">`, as `ambient3d.js?v=b1` |
| `btn3d-lab.html` | lab | the demo page (`?fx3d=ultra|high|low|off`, `?amb=nebula|field|none`, `?nofx=1`) |

Changed: `olympus/a11y.js` (new `fx3d()` loader, called from `start()`), `olympus/gate-nav.js` (same loader, only where a11y.js is absent),
`tests/run_area.py` (`btn3d` in the olympus area), new `tests/test_btn3d.py`.

## 1. Service workers
- `tools/web_public/jarvis/sw.js`: it precaches `../olympus/a11y.js` (no version), so Jarvis keeps the old a11y.js until its cache bumps.
  Bump `CACHE` (`jarvis-v116` -> `jarvis-v117`) and add to `SHELL`: `'../olympus/btn3d.js?v=b1', '../olympus/btn3d.css?v=b1'`
  (optional: `'../olympus/ambient3d.js?v=b1'` only if a Jarvis page turns the ambient on).
- `tools/web_public/sw.js` (root): olympus/ files go through the network-first app cache (`OTHER_APPS` has `olympus/`), so no list change;
  bump `CACHE` (`le-public-v262` -> `le-public-v263`) so the shell's saved copies refresh with the landing.

## 2. Version pins (so phones refetch the changed loaders)
- `a11y.js` is referenced 101x without a version and 3x as `?v=a8`. Bump the 3 pinned ones to `?v=a9`
  (`grep -rl 'olympus/a11y.js?v=a8' tools/web_public`); the unversioned ones are served network-first.
- `gate-nav.js?v=g15` (38 refs + the two loaders inside a11y.js / agora-ui.js) -> `g16` if you want pages without a11y.js
  (atlascity, bridge, pc, widget) to pick the hook up at once; otherwise they get it on the next gate-nav bump.
- If btn3d.js changes later: bump `btn3d.js?v=b1` in BOTH loaders (a11y.js `fx3d()` and gate-nav.js, bottom), the CSS / ambient follow
  the script's own `?v=`.

## 3. Optional, a lead decision
- Put `<link rel="stylesheet" href="../olympus/btn3d.css?v=b1">` in the `<head>` of the main dashboards (nq, gate, jarvis, hub) via the build:
  the rings then style from the first paint (now they appear after load + idle; no layout shift either way, they are absolutely positioned).
- Turn the ambient on for a dashboard: `<body data-fx-ambient="nebula">` (or `"field"` for the atmos3d particle field). Not enabled anywhere yet:
  the two centrepiece helpers own their dashboards' backgrounds.
- Cross-document View Transitions (`@view-transition { navigation: auto; }`) need the rule in every page's head CSS (agora.css / olympus.css):
  see EFFECTS.md row 10.

## 4. Checks after landing
`python -X utf8 -m tests.test_btn3d` (37 checks, ~2 min, browser), `python tools/perf_sweep.py --static --check` (0 over budget: the layer is not eager),
`python tests/run_area.py olympus --only btn3d,olympus_a11y,gate_page,site_sweep`.
Opt-outs for any page that misbehaves: `<html data-btn3d="off">` (page), `data-fx="off"` (element / subtree).
