# WIRE: a-shell (Deep Field, the app shell and five pages)

Page: `deepfield/index.html` · title "Deep Field" · one line: "The NQ research desk: what was tested, what held up, what did not."

## Page contract (a-pages, a-analyst)
`tools/web_public/deepfield/pages/<id>.js`: `export default { id, title, mount(el, ctx), unmount() }`. Ids: command analyst lab library evolution skeptic market
memory replay unknown graph journal inbox datacenter settings. A missing file shows a calm "not connected yet" state by itself.
- `ctx.store` (core/store.js): `await data('graph')` (null when missing), `await table()` (sessions + features), `get/set` (localStorage `deepfield.*`), `on/emit`, `meta(name)`, `visit.last`.
- `ctx.ui` (core/ui.js): `h('div.cls', {onclick}, ...)`, `panel(title, {note, more:[label, hash], cls}, ...body)`, `stat`, `tag(text, tone)`, `verdict(word)`, `table(cols, rows, {onRow})`, `spark`, `waiting`, `fmt.*`.
- `ctx.chart` (core/chart.js): `nq(el, {feed})` with `overlay(id, [{t,v}], {tone})`, `line(el, [{name,tone,data:[[x,y]]}], {height, area, zero})`, `bars(el, [{k,v,n}])`, `hist(el, values, {mark})`, `base(el)`.
- `ctx.feed` (core/feed.js): `days()`, `session(day)`, `history(n)`, `resample(bars, min)`, `subscribe(fn)`.
- `await ctx.exp()` -> core/exp.js or null. `ctx.go('library/abc')`, `ctx.ask('question')`, `ctx.path`, `ctx.query`, `ctx.off(fn)` (runs on leave). Optional `update(ctx)` when only path / query changed.
- `await ctx.research()` -> core/research.js (a-analyst) or null. The shell starts its loop 5 s after opening and shows it in the top bar, Command Center, Lab and Settings (switch there). It reports by the window event `deepfield:research`.
- The analyst opens at `#/analyst?q=<question>`; mark its own input with `data-ask` and `/` focuses it (the shared ask bar hides on that page).
- CSS classes ready to use: `.panel .rows .row-t .row-s .row-m .head .grid .stats .seg .btn(.go) .lab input.in select.in .tag .num .mute .lede .wide (hidden on a phone)`. Tones: up down warn ai accent mute.

## To wire (lead)
- Precache: `deepfield/index.html app.js ui.css core/{store,ui,chart,feed,norm}.js pages/{command,lab,library,datacenter,settings}.js fonts/*.woff2`, plus the other lanes' `core/` and `pages/` files. Do not precache `data/*.json` (always fetched fresh). Uses `nq/chartdata.js`, `nq/econ_calendar.json` and the chart library in `nq/vendor/`.
- Bump the `?v=` in `deepfield/index.html` when app.js or ui.css changes.
- Land all lanes together: a page whose file is missing says "not connected yet", it does not break.
- Test: `node tests/test_a_shell.mjs` (23 checks, about 16 s, own server, no network). Add `deepfield/index.html` to PAGES in `tests/test_theme_switch.py`.
- Jarvis' round button covers numbers and this page has its own ask bar: add `deepfield` to the NEVER list in `jarvis/anywhere.js`.

- Renaming the folder: every path is relative; the only fixed name is `DIR` in tests/test_a_shell.mjs. Phone storage keys stay `deepfield.*` (not shown anywhere).

## Open issues
- `PUBLIC_PRICES = 'delayed'` in core/feed.js: the public page shows bars at least 10 minutes old, as in the plan. The terminal keeps its own switch off until the owner decides; set it to 'off' here for the same.
- The delayed feed could not be seen working in the build container; there the chart falls back to the last recorded session and says so.
- Newest NQ bars in the repo end Dec 23, 15:10 ET (2 sessions late). The Data Center says so.
