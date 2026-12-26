# d-view: The Observatory (hub 70)

- Page: `tools/web_public/renaissance/observatory.html`, title "The Observatory", line: "The whole system as one living sky: every hub, what feeds it, how fresh it is."
- Link it from data.html (the "map" view) and from hub.html for id `observatory`. Deep links: `observatory.html#trading` (an area), `#<hub id>` (a hub), `?view=list`.
- Precache: `observatory.html`, `intel/observatory.js`, `intel/observatory.css`, plus d-core's `intel/registry.json`, `intel/sources.json`, `intel/events.json`. No library (raw WebGL2).
- Test: `node tests/test_observatory.mjs` (model truth, the real files, and the page).
- theme.js: the list follows light / dark, the sky is always dark (no switch shown on it). Not a cinema page in tests/test_theme_switch.py, no change needed there.

How the light is decided: a hub = its state in the registry and whether the files behind its numbers came in on time (each file's own rhythm, `maxH` in sources.json);
overdue = dimmer; waiting or planned = a hollow ring. An area = the mean of its hubs that are on. A thread = both areas read the same file (registry metrics -> core.js definitions);
light travels only while a shared file is on time. His private stores on the phone are read for "there / its date" only. Looking back uses the event record, a day at a time.
Research, Goals and The market are worlds of their own (the registry keeps research and goals inside other categories; `areaOf` in observatory.js takes them out by hub id: a new research or goal hub needs its id there).
Needs `intel/core.js` + `intel/metrics.js` beside it (imported as `./core.js?v=1`).

Open: not run on a real iPhone (software rendering only here); it lowers its own resolution when frames are slow. Past days are kept per area, not per hub, so hubs share their area's light when looking back.

The giant (`renaissance/hubs/giant.html`, on pc) is on the map in The market, drawn as a small person of light. `intel/registry.json` has no row for it yet, so observatory.js carries a stand-in
(`GIANT`), used only until the row exists. Until then the map counts one hub more than the Data page. Row to add: id `giant`, cat `market`, state `live`, layout `film`, href `renaissance/hubs/giant.html`.
Its file `renaissance/hubs/giant/brain.json` is not in sources.json either, so its light is the neutral "no date" one.
