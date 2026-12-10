# Screen sweep, night 2026-12-10 (second-tier apps), 390x844

Method: every live app and page in `olympus/gate-catalog.js` that the other lanes do not own, loaded in Chromium at 390x844 from this sparse checkout
(`tests/agora_kit.serve`). Checked: console errors, sideways scroll, blank page, contrast under 3:1 on 3 or more visible text items, tap targets,
and 404 fetches. Not covered: gate/, nq/, trading/, kalshi/, settings/, aegis/, business/mffu.html, and the pages fixed earlier (business/, renaissance/, hub/, cities/world, jarvis/, nq/poseidon-lab).

Note on 404s: `home.json`, `kalshi.json`, `money/*.json`, `cronos/status.json`, `writeups/index.json`, `agency/my_leads.json`, `data.json` are build outputs (tools/build_web_dashboard.py).
They do not exist in this checkout, so every page that reads them shows a 404 here. Every one of those pages still rendered, with no console error. Those rows say "build artifact".

| App / page | Problem | Fixed? |
|---|---|---|
| widget/ (index, glance, setup) | Contrast: the gold Home breadcrumb was 2.1:1 on the automatic light page (OLYMPUS NIGHT is the look) | Yes: dark only, css v4, test updated |
| ledger, hera, chrysos, oikos, mercury, helios, pythia, oracle, brain, compass, inbox, planner, clio, world (Olympus HQ), agency, omega/midas, omega/briefing, omega/prometheus, omega/reactor, olympus/agora-lab, olympus/people-lab | 404 fetch of a build artifact (see note); page renders, no console error | No (not a bug) |
| pantheon, brain/learned, omega/equinox, archive, prometheus (Forge), tree, pinakes, cities, omega/omega, omega/athena, omega/genesis, agency/portal, pc, olympus/fx-lab, olympus/sfx-lab, olympus/polis-lab, olympus/polis-life-lab, olympus/render-lab, omega/gateway | Nothing found | n/a |
| olympus/env-lab | BLANK text (canvas-only 3D lab, no readable text to check) | No (lab, not a defect) |

No page had sideways scroll, a console error, or a hung load in this sweep. All 42 pages were reached. Tap-target size and stale stamps were not scored per page by this probe.
Earlier fixes this night are in the commit log (Ascend front, Business, Money center, Activity, cities header, hub/map, Jarvis, POSEIDON lab, hub/arena).
