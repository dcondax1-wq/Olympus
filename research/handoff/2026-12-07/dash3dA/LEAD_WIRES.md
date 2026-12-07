# dash3dA: what the lead wires (night-dash3dA, 2026-12-07)

Branch `night-dash3dA` (not pushed). 3D on 4 dashboards, one shared engine room:

| New file | What |
|---|---|
| `olympus/stage3d.js` + `stage3d.css` | the kit: lazy three r160 import, LITE / 3D Off / `?3d=off` / no WebGL -> 2D, reduced motion -> still frame, FPS step-down, tilt, tap |
| `gate/temple3d.js` | Home: the 6 tiles' icons as 3D temple blocks (glow = the tile's live line) |
| `business/vault3d.js` | Money (`index.html` + `mffu.html`): the vault, account towers, room / payout rings, coins when a payout is near |
| `kalshi/k8orb3d.js` | Kalshi: the K8 orb in real 3D, legs as probability bars (price in cents) |
| `nq/deck3d.js` | NQ: accounts as coins + the last trades as bars, its own section before `#tradesCard` |
| `tests/test_dash3d.py` | static + 4 browser checks (added to the `olympus` area in `tests/run_area.py`) |

## sw.js (helpers never edit it)
1. **`kalshi/sw.js`**: `kalshi.js` changed (legs carry the price `p`, `window.KALSHI_K8`, event `kalshi:k8`, the 2D orb stops drawing under the 3D one).
   Bump together: `kalshi/index.html` `kalshi.css?v=k69` + `kalshi.js?v=k69` -> `k70`, and in `kalshi/sw.js` `CACHE = 'kalshi-k70'` + the two SHELL entries.
   Optional (offline 3D): add `'../olympus/stage3d.js?v=1'`, `'../olympus/stage3d.css?v=1'`, `'./k8orb3d.js?v=1'` to its extra list (three is already there).
2. **root `sw.js`**: nothing required (apps are network-first through `APP_CACHE`). If you bump `le-public-v262` for this landing anyway, nothing else changes.
3. No `jarvis/apps.js`, `olympus.js` APPS table or `build_web_dashboard.py` change: every new file sits in a folder the build already copies whole (gate/, business/, kalshi/, nq/, olympus/).

## Version pins already done on the branch
- `business/index.html`: `business.js?v=4g` (it now adds the vault after load), `dashkit.js?v=2` (also week / goals / lab / accounts.html: emits `money:accounts`).
- `business/mffu.html`: `mffu.js?v=10` (emits `mffu:load`).
- New files are pinned `?v=1` in their loaders (gate/index.html, business/mffu.html, business/business.js, kalshi/index.html, nq/index.html: one line each).

## Notes
- `nq/index.html`: exactly one added line (the loader); `nq/cinema.js` and `nq/todaycore.js` untouched.
- Perf: `business` was 310.1 KB > 310 on pc before this branch; two long HTML comments in `business/index.html` were shortened and the vault loader lives in `business.js`, so `perf_sweep --static --check` is 0 over budget now.
- `tests/test_nq_page.py --static` has one FAIL that is already on pc (the kit-line order check around the intro tag), not from this branch.
