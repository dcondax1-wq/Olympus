---
tags:
  - zeus/apps
  - jarvis
type: "apps"
---

# ZEUS Apps (Olympus + Jarvis)

> [!info] 80 apps behind 8 doors
> **How Olympus is organized (2026-12-07 day-olyorg, owner: "very unorganized, I don't know where anything is").** One structure, everywhere:

1. **Home** (`gate/`, where the Olympus app opens), top to bottom: **search** (apps, the pages inside apps, plain actions), **Right now** (the bots in a trade / live and flat / off, today's $, the next payout; `gate/home3.js`), **Your shortcuts** (the six places opened most: Bots & accounts, NQ chart, Every trade, Accounts & payouts, Market Brain, Jarvis) and then **the 8 groups** as big cards: **Trading**, **Money**, **Markets & Brain**, **Kalshi**, **Jarvis**, **Cities & Research**, **Websites**, **Settings & Help**. A card opens its main page, has at most 2 short links and an "All N in ...
The groups (ARENAS), the pages inside apps (SPOTS), the 10 most-used places (TOP), the retired list and the fact owners are DATA in `tools/web_public/olympus/gate-catalog.js` (ARENAS, SPOTS, TOP, REPLACE, FACTS). **This file is generated: `python tools/olympus_map_build.py` (do not edit by hand; `tests.test_olympus_map` fails when it is stale).** The link crawler and the nav checks: `tests.test_olympus_nav`.
Data: apps only read published JSON (and bundled `fixture.json` / demo fallbacks). No app places orders. Look: OLYMPUS NIGHT (`docs/DESIGN_AGORA.md`).

## Doors

- [[Apps Trading|Trading]]: 24 apps
- [[Apps Money|Money]]: 17 apps
- [[Apps Markets & Brain|Markets & Brain]]: 9 apps
- [[Apps Kalshi|Kalshi]]: 5 apps
- [[Apps Jarvis|Jarvis]]: 8 apps
- [[Apps Cities & Research|Cities & Research]]: 13 apps
- [[Apps Websites|Websites]]: 1 apps
- [[Apps Settings & Help|Settings & Help]]: 3 apps

## Where the organizing code lives

| Piece | File | Test |
|---|---|---|
| The arenas, retired -> replacement, one place per fact, every app's plain name and hub | `tools/web_public/olympus/gate-catalog.js` (ARENAS, REPLACE, FACTS, R) | `tests.test_olympus_nav`, `tests.test_gate_page`, `tests.test_hubs` |
| The breadcrumb Home > arena > app, Go to, the retired redirect, the Main copy chips | `tools/web_public/olympus/gate-nav.js` (loaded by `agora-ui.js`, `a11y.js` or the page) | `tests.test_olympus_nav` |
| The group pages | `tools/web_public/hub/arena.html` + `arena.js` + `arena.css` | `tests.test_olympus_nav` |
| Where is everything? (the map) | `tools/web_public/hub/map.html` + `map.js` + `map.css` | `tests.test_olympus_org` |
| Home: search, Right now, the shortcuts, the 8 group cards | `tools/web_public/gate/index.html`, `gate/home3.js`, `gate/arenas.js`, `gate/gate.js` | `tests.test_olympus_org`, `tests.test_gate_page`, `tests.test_home_six` |
| The hubs (an older grouping; their tabs still show in search) | `tools/web_public/hub/` | `tests.test_hubs` |
| App registry (Jarvis switcher, launcher) | `tools/web_public/jarvis/apps.js` -> `olympus/apps-list.js` | `tests.test_apps_list` |
| The four doors (2026-11-18; hidden on Home since the arenas, kept for old links) | `tools/web_public/olympus/doors.js`, `hub/doors.html` | `tests.test_apps_list` (part d) |
| This map | `tools/olympus_map_build.py` -> `docs/OLYMPUS_MAP.md` | `tests.test_olympus_map` |

Back to [[ZEUS Home]]
