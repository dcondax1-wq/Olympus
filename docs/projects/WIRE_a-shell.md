# WIRE: a-shell (ATLAS Research, the app shell and five pages)

Page: `atlaslab/index.html` · title "ATLAS Research" · one line: "The NQ research desk: what was tested, what held up, what did not."

## Page contract (a-pages, a-analyst)
`tools/web_public/atlaslab/pages/<id>.js`: `export default { id, title, mount(el, ctx), unmount() }`. Ids: command analyst lab library evolution skeptic market
memory replay unknown graph journal inbox datacenter settings. A missing file shows a calm "not connected yet" state by itself.
- `ctx.store` (core/store.js): `await data('graph')` (null when missing), `await table()` (sessions + features), `get/set` (localStorage `atlaslab.*`), `on/emit`, `meta(name)`, `visit.last`.
- `ctx.ui` (core/ui.js): `h('div.cls', {onclick}, ...)`, `panel(title, {note, more:[label, hash], cls}, ...body)`, `stat`, `tag(text, tone)`, `verdict(word)`, `table(cols, rows, {onRow})`, `spark`, `waiting`, `fmt.*`.
- `ctx.chart` (core/chart.js): `nq(el, {feed})` with `overlay(id, [{t,v}], {tone})`, `line(el, [{name,tone,data:[[x,y]]}], {height, area, zero})`, `bars(el, [{k,v,n}])`, `hist(el, values, {mark})`, `base(el)`.
- `ctx.feed` (core/feed.js): `days()`, `session(day)`, `history(n)`, `resample(bars, min)`, `subscribe(fn)`.
- `await ctx.exp()` -> core/exp.js or null. `ctx.go('library/abc')`, `ctx.ask('question')`, `ctx.path`, `ctx.query`, `ctx.off(fn)` (runs on leave). Optional `update(ctx)` when only path / query changed.
- The phone's own loop: `store.emit('phone', {running, now, done, found:[...]})` lights the top bar and the Command Center's activity list.
- The analyst opens at `#/analyst?q=<question>`; mark its own input with `data-ask` and `/` focuses it (the shared ask bar hides on that page).
- CSS classes ready to use: `.panel .rows .row-t .row-s .row-m .head .grid .stats .seg .btn(.go) .lab input.in select.in .tag .num .mute .lede .wide (hidden on a phone)`. Tones: up down warn ai accent mute.
