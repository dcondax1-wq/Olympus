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
