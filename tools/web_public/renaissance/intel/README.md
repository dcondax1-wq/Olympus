# The intelligence core: the contract (lane d-core)

`import core from './intel/core.js?v=1'` from a page in `renaissance/`, `'../core.js?v=1'` from a hub module. Always with `?v=1`: a second URL is a second copy.

## A hub: `intel/hubs/<id>.js` (the id is in `registry.json`)
```js
export default {
  id: 'risk',
  range: true,                       // false: the shell shows no range bar
  async preview(el, core) {},        // the live preview on the Data page: about 160 to 340 px wide, 60 to 130 px high; say ONE useful thing. Optional
  async mount(el, ctx) {},           // the hub's own page, inside hub.html
  async update(ctx) {},              // range or compare changed. Optional: without it the shell calls unmount() then mount() again
  unmount() {},
  chart(name, el, ctx) {},           // draws one of your charts alone, for a pin { type: 'chart', id: '<hub>/<name>' }. Optional
};
```
`ctx = { core, hub, range, compare, ask(text), go(hubId | path), head({ line, state, note }), wide(true) }`. `range = { key, from, to, label, days, prev: { from, to } }` (days, New York).
The shell already draws: name, line, state, range + compare, favorite, pin, notes, sources, export, ask, connected hubs. Do not draw them again.
No module yet: the shell draws the hub from its registry row, so every hub opens. If mount() throws, the shell falls back to the same.

## Numbers
- `await core.metric(id)` -> `{ id, label, value, text, unit, at, source: { name, path, href }, how, kind, private, series: [[iso, n]], note, tone, need }`. `value === null` means not there: show `need`.
- `core.define(id, { label, unit, kind, area, how, source, private, good, add, read: async (core) => ({ value, at, series, text, note, tone, need }) })`. The first definition wins; prefix yours with your hub id (`risk.dd`).
  `kind`: live, recorded, tested, simulated, estimate, yours. `add: true` = the series adds up (compare uses totals, not averages).
- `core.compare(metric, range?)`, `core.inRange(series, range?)`, `core.fmt.{num,usd,pct,signed,day,time,when,ago,dur,plural,value}`.
- Ready ids: see `metrics.js` (nq.*, market.*, bots.*, forecast.score, kalshi.paper, research.*, brain.*, scout.seen, olympus.*, data.*, jarvis.*, plan.*, money.*, agency.*, journal.rated).

## Files, events, sources, the phone
- `core.json('nq/brief.json')`: a site file, once per page, null if it is not there. `core.url(path)`: a link that works from any page. Paths start at the site's root.
- `core.events({ from, to, kind, area, q, w, limit, ahead })`: newest first; `ahead: true` includes what is still to come. `core.pulse()`: changes a day by area.
- `core.sources()`: every file with `state` fresh / aging / old / none worked out now. `main: 1` = one that matters.
- `core.store(key)`: a private store of this phone, parsed, READ ONLY. A metric read from it must have `private: true`.
- `core.registry()`, `core.hubs(cat)`, `core.hub(id)`, `core.hubHref(hub)`, `core.search(text)`.

## Drawing (core.css)
`core.h(tag, attrs, ...kids)` (text only), `core.stat(metricId)` (label, value, age, line; tap = its source card), `core.spark(series, { h, zero })`, `core.sheet(title, ...nodes)` -> close, `core.source(metricId)`, `core.icon(name)`.
Classes: `.ix-h .ix-lead .ix-sub .ix-quiet .ix-sec .ix-stats .ix-rows > .ix-row (b, small, em) .ix-feed > li .ix-btn[data-main] .ix-chips > .ix-chip .ix-needs .ix-good/bad/warn`. The accent of the category is `var(--ix-acc)`, ink on it `var(--ix-on)`.
Colours: `var(--hs-ink) --hs-ink2 --hs-ink3 --hs-line --hs-fill --hs-fill2 --hs-good --hs-bad --hs-warn`: both themes then work.

## His own things: `core.prefs` (localStorage `intel.v1`, this phone)
`fav(id) isFav(id) pin({ type: 'metric' | 'hub' | 'event' | 'text' | 'chart', id, title, note, hub }) isPinned(type, id) note(hub, text) notes(hub) space({ name, items: [pin] }) get(key) set(key, value) visit(id)`. `core.on('prefs' | 'range' | 'refresh', fn)`.

## Two modules the pages look for
- `intel/ask.js`: `export default { open({ text, hub, core, range, go }) }`. Without it a question opens JARVIS.
- `intel/briefs.js`: `export default { make(kind, core) }`, kind = `now | morning | evening | week | month` -> `{ title, lead, items: [{ tone, title, text, href, why, metric }] }`. The Data page's own briefing stands in without it.

`python -X utf8 tools/intel_build.py` rebuilds `events.json` and `sources.json` (run it at every ship, before the publish).
