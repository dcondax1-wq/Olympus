# d-view: The Observatory (hub 70)

- Page: `tools/web_public/renaissance/observatory.html`, title "The Observatory", line: "The whole system as one living sky: every hub, what feeds it, how fresh it is."
- Link it from data.html (the "map" view) and from hub.html for id `observatory`. Deep links: `observatory.html#trading` (an area), `#<hub id>` (a hub), `?view=list`.
- Precache: `observatory.html`, `intel/observatory.js`, `intel/observatory.css`, plus d-core's `intel/registry.json`, `intel/sources.json`, `intel/events.json`. No library (raw WebGL2).
- Reads only those three files. No fixture on the live site: `?fixture=1` works on localhost only and says "Demonstration data".
- Test: `node tests/test_observatory.mjs` (model truth + page; fixture in `tests/observatory_fixture/`).
- theme.js: the list follows light / dark, the sky is always dark (no switch shown on it). Not a cinema page in tests/test_theme_switch.py, no change needed there.

How the light is decided: hub = its state in the registry and the date of its newest file; waiting or planned = a hollow ring. Area = its newest file or event.
Thread = two areas have hubs that read the same file; light travels on it only while that file is under about 10 days old. Looking back uses the event record only.
