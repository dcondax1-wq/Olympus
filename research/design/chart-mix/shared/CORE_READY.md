# The core is ready (first version, 5:30 PM). It only gets better looking from here; these calls stay.

Open `index.html#desk&d=2026-12-23&t=1020`. Add `&still` for a deterministic picture, `&play` to start playing, `&tf=1|5|15|60`.

## Your mode
- `<id>/mode.js`: `Mix.modes.<id> = { id, name, line, mount(app), update(app, T), unmount(app), day(app), resize(app) }` (last two optional). `<id>/mode.css`: every rule starts with `.m-<id>`.
- Extra scripts: `<id>/logic.js` and `<id>/data.js` load by themselves (before mode.js). Other names: list them in `<id>/files.txt`, one per line, load order.
- After adding a file run `node shared/build_index.js` (it only rewrites index.html). `--bundle` makes `dist/mix.html`, one single file.
- `update(app, T)` runs once per frame while time moves or after `app.need()`. Only touch the DOM when your words really change.
- On leaving a mode the frame removes ALL layers, GL layers, listeners (`ch.on`), the mark, and resets `ch.opts`, `ch.keep`, `ch.span`, `ch.at`, `ch.rayDim`, `ch.heatDim`, `ch.glowAt`, `ch.candleAt`. You start clean.

## app
`{ day, dayId, T, ch, P, brain, panel, speed, phone, playing, tf, M (FrontModel), esc }`
`app.say(text)` the one spoken line (phone: 2 lines, about 92 letters; longer text gets smaller) - `app.play() pause() seek(T) setDay(id, T?) setTf(tf) setSpeed(60|240|900) need() go(modeId) days()`
`app.pace = (T) => factor` slows the replay (0.05 to 4) where something happens.
Times = New York wall time as unix seconds: 9:40 AM is `app.day.d0 + 9*3600 + 40*60`. The 9:40 candle is finished at 9:45.
Panel: phone about 402 x 176 (shrinks to 96 on short screens, may scroll); desktop 404 wide, full height.

## chart (`app.ch`)
- `ch.x(t) ch.y(p) ch.tAt(x) ch.pAt(y)` css px, exact. `ch.view {t0,t1,p0,p1}`, `ch.plot {x,y,w,h}` = the picture without the axes, `ch.W ch.H ch.big` (desktop), `ch.bw` px per candle, `ch.bodyW()`, `ch.now`, `ch.last`, `ch.T`, `ch.tf`.
- `ch.bars()` all candles known at T (last one may have `.forming`), `ch.vis` the visible ones (inside draw), `ch.barAt(t)`. A candle: `{t,o,h,l,c,v,b,s,d,part,forming}`; b, s, d = bought, sold, difference in NQ contracts or null; `MixChart.mnq(bar)` = chart volume in MNQ. `.v` is NQ where recorded and MNQ elsewhere: do not compare or add `.v` across that seam.
- Camera: `ch.fit({t0,t1,p0,p1}, ms)` glides and stays (leave p0/p1 out = fitted to the candles); `ch.follow(true, { span: seconds, at: .72, keep: [prices that must stay visible] })`. `ch.follow(false)` stops where it is.
- `ch.addLayer({ id, z, draw(ctx, ch, dt), clip })` z < 0 under the candles, z > 0 above; clipped to the plot unless `clip:false`. Return `true` from draw to get another frame (animation).
- `ch.addGL({ id, z, init(gl, ch), draw(gl, ch, dt), dispose(gl) })` WebGL2. z < 0 lies between the heat wall and the candle light (opaque canvas, add light with blendFunc(ONE, ONE)); z > 0 lies over the candles on its own clear canvas (premultiplied alpha), words stay on top. Pixels: `ch.gdpr` device px per css px, `gl.canvas.width/height`. State is reset for you after each layer.
- Words: `ch.labels.put({ id, x, y, text, side:'r'|'l', tone, pri, size, weight, xs:[...], dy:[...], mid, plate, alpha })` inside draw, every frame. 'r' = text starts at x, 'l' = ends at x. It tries every x in `xs` and every offset in `dy` (default just above, just below), never on a candle, never on another word; low `pri` drops out. `ch.labels.block(x,y,w,h)` keeps a place free. `tone`: ink soft dim ice buy sell atlas or any color.
- `ch.tag({ p, text, tone, pri })` inside draw: a price tag on the right axis. `ch.mark(bar|null)` points at a candle.
- `ch.on('tap'|'hold'|'hover'|'double'|'free'|'back', fn)`: `{t,p,bar,x,y}`; hold also has `on` (true while pressed, then false).
- `ch.opts` = `{ heat, candles, grid, axis, glow, rays, now, sessions }`; `ch.heatDim`, `ch.rayDim` 0..1; `ch.glowAt(bar)`, `ch.candleAt(bar)` -> 0..1 per candle (dim the others).
- Colors: `MixChart.C`, `MixChart.TONE`, font: `MixChart.font(13, 600)`.

## Pictures and checks
`flock -w 900 /tmp/mixb1.lock node shared/shot.js OUT name,hash,w,h,dpr[,waitMs[,js]]` prints console errors. Example hash: `desk&d=2026-12-23&t=0945&still`. `node shared/test_core.js` checks the whole contract.

## Prices: one candle, one contract (settled 5:25 PM)
- `data.js` and `NQ_5m.csv` hold the MICRO contract (MNQ). Bought / sold were recorded on NQ. They differ by a point: 9:40 on Dec 23 opened 27,803.50 (MNQ) and 27,802.50 (NQ, the number in the brief and in the candle reader).
- On the page, `app.day` of Dec 22 and 23 therefore shows the NQ prices wherever NQ trades were recorded (`shared/nq_bars.js`, made by `build_nq.js`). So `app.day.bars`, the drawn candle, the big price and `CandleReader` all say 27,802.50 -> 27,957.75 (+155.25) and 27,977.25 -> 27,856.25 (-121). Read prices from `app.day.bars` or from the reader, never type them in.
- In node a plain `new FrontModel.Day(FRONT_DATA[d], P)` still gives the MNQ file. For the page's numbers use `Mix.dayOf(id)` in the page, or apply `MIX_NQ` as frame.js does.
- 1-minute candles exist only for MNQ: a 1-minute close can sit half a point from the 5-minute one.
- **Bad recording**: Nov 20, 3:55 PM. Its bought / sold ran about 2 minutes past 4:00 (reaches 25,566, the candle's high was 25,446.75). On the page that candle has `bad: true` and no bought / sold. `CandleReader` still words it from the bad recording: skip its sentence when `bar.bad`.
- `app.brain` = `window.CandleReader` (README in `shared/brain/`). In a replay use `app.brain.at(app.dayId, T)`: it only returns candles that had closed at T.

## Added after the first version (nothing above changed)
- `ch.setStrip(h)`: keeps h css pixels free between the plot and the clock. Draw there in `ch.stripBox {x,y,w,h}` from a layer with `clip: false`. A mode change sets it back to 0.
- `ch.labels.put({ alt })`: shorter words, used by itself when `text` finds no free place. The white price tag now keeps its place free: no label can slide under it.
- `ch.labels.put({ id, with: 'other id', dir: 1 | -1, side, text, pri })`: sits right under (1) or over (-1) another label, same edge, and shows only when that one does. Give it a lower `pri`. No x or y.
- `ch.grow = true` (mode `next`): the candle that is still open ends at now and grows, on every candle size. Off by default; set it back to false when you leave. `Mix.modes.<id>.start(app)` may return the second at which a picked day opens (called before `day(app)`); null = as before.
- `ch.opts.cross = true`: crosshair with exact price and time on mouse move and on press-and-hold. Off by default, a mode change turns it off.
- "Back to now": appears by itself when a finger moved the chart. `ch.away(true|false)` shows or hides it by hand. A press calls `follow(true)` and emits `back`, like a double tap.
- `ch.fit()` and `ch.follow()` hide that button.
- The head shows points since the last 4 PM close ("+140 today").
- Phones lower than 780 px (Safari with its bars, about 402x700) get a tighter head, line, control bar and tabs. The panel is then about 115 px high: check your panel at 402x700 too.
- The volume beams right of now have a clean outline (smoothed volume), `ch.rayDim` 0..1 shortens them.
- `node shared/build_index.js --bundle` writes `dist/mix.html`, one file with everything inside.
- `node shared/test_hands.js` walks the page with real touches; `shared/test_all.js` opens every mode; `shared/yellow.py a.jpg` counts yellowish pixels (must be 0).
- A mode that lifts its panel over the chart (like the desk's candle list) needs `position:fixed!important`: the frame's `#panel{position:relative}` wins over a class rule. The tabs are 49 px high, 45 px on low phones, plus the safe area.
- The heat beams right of now fade through blue, never through grey (`shared/yellow.py` finds no yellow or beige pixels).
