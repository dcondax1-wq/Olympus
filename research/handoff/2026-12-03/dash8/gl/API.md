# x-gl v8 "OLYMPUS BEYOND": the shared 3D engine (lane gl, branch dash8-gl)

Everything from v6 (research/handoff/2026-12-03/dash6/gl/API.md) and v7 (research/handoff/2026-12-03/dash7/gl/API.md) still holds.
Still ONE WebGL context, posters when 3D is off, real data only. Demo: nq/lab-gl.html. Tests: `python -X utf8 -m tests.test_dash_gl`.

## 1. GPU particles: money / orders / liquidity
```js
var em = c.h.emitter({ preset: 'money' | 'orders' | 'liquidity',          // or set everything yourself:
  max: 1500, color: 'gold', color2: '#fff3c4', size: 0.13, life: 1.8, speed: 1.4, spread: 0.35, dir: [0, 1, 0],
  gravity: [0, -0.9, 0], drag: 0.4, shape: 'point' | 'sphere' | 'ring' | 'line' | 'box', at: [x, y, z], radius, from, to, box, rate: 0 });
c.scene.add(em);
var ms = em.burst(120, { color: 'mint', at: [1, 0, 0] });   // per-burst overrides; returns ms until the last one fades
c.invalidate(ms);                                         // in still views
em.rate = 30;                                             // continuous (per second); 0 = only bursts
em.set({ color, color2, gravity, drag, size, rate });
```
- Presets: **money** = gold coins rising then falling; **orders** = fast mint streaks along `dir`; **liquidity** = slow violet/mint drift.
- Motion is computed on the GPU (start + velocity + drag + gravity by age); the CPU writes only new slots. Thousands are cheap.
- Bind to REAL events only (a fill, a payout, a feed update): decorative drift is fine, but nothing that looks like data may be fake.
- In the background world: `var we = NQX.gl.world.emitter({ preset: 'money', at: [0, 4, -18], radius: 2, shape: 'sphere' }); we.burst(300); we.remove();`

## 2. Volumetric light shafts
The world's bright pass is smeared toward the sun's screen position (radial blur, quarter res): god-rays through the ridge line.
`NQX.gl.world.fx({ rays: 0.55 })` (0 = off). Shafts fade as the sun leaves the view and with the station dim.

## 3. Bloom tiers by device: `NQX.gl.tier`
`high` = 3 bloom levels + 32-tap shafts + chroma + grain; `mid` (weak GPU / software) = 2 levels + 16 taps, no chroma;
`low` (quality low) = 1 level, no shafts. Automatic; read it to scale your own particle counts (e.g. max 3000 / 1500 / 600).

## 4. Spline camera flights
`NQX.gl.station(name)` now flies a centripetal Catmull-Rom spline that rises over the landscape between stations (higher for far
jumps), 340 ms + up to 280 ms by distance (pass `{ms}` to force). FOV kick + chroma flash as before; `nqx-gl-station` event.

## 5. Tilt parallax: `NQX.gl.tilt`
- Device tilt (deviceorientation) where allowed, else the pointer on desktop; off with reduced motion / 3D off / `tilt.enabled = false`.
- iOS asks permission: **frame calls `NQX.gl.tilt.enable()` from a user tap** (resolves 'device' | 'pointer' | 'off'). Android: automatic.
- Values ease to -1..1: `NQX.gl.tilt.x / .y`; html gets `--nqgl-tx` / `--nqgl-ty` (CSS parallax for panels, e.g.
  `transform: translate3d(calc(var(--nqgl-tx, 0) * 6px), calc(var(--nqgl-ty, 0) * 4px), 0)`); event `nqx-gl-tilt` {x, y, src}.
- The world camera leans with it (the background moves behind the glass).
- `NQX.gl.tilt.set(x, y)` for tests / a manual control.

## Debug
`NQX.gl.stats()` adds `tier`, `tilt: [x, y, source]`.

## Head 2 (16:20 ET): lead's fixes
- TILT is frame's: when `NQX.tilt` exists (get() -> {x, y, sy}, on(fn)), x-gl subscribes and leans the world camera from it; it adds
  NO deviceorientation / pointer tilt listener and writes no CSS vars (frame writes --nq-tx / --nq-ty / --nq-sy). `NQX.gl.tilt.enable()`
  delegates to frame. x-gl's own listeners + --nqgl-tx/ty exist only on pages without NQX.tilt (lab-gl.html). Easing is time-based.
- RENDER ON DEMAND: the world renders every frame only in a station flight; ~30 fps while something moves (input, tilt, scroll,
  particles alive, a new price, lightning, content invalidate(ms)); a slow 8 fps drift otherwise; NO idle drift on software GL;
  frozen while scrolling and after 20 s idle. Measured: idle ambient page, software GL, 10 s -> 0 frames, 0 ms long tasks.
  World content that animates continuously should call c.invalidate(ms) (or set an emitter's rate, which keeps it awake).

## Head 3 (16:35 ET): stages hide the world
- View option `backdrop`: `'opaque'` (or `true`, = 1) or a number 0..1 = a dark stage (#07040c at that alpha) behind your 3D, so the
  world's hill / sun don't show through your stage window. Works in copy and direct mode, in the element's rounded shape.
  `NQX.gl.view(el, setup, { backdrop: 'opaque', host: card, fx: {...} })`. Off by default (cards that should show the world keep it).
  Use it for stages that own their rect: brain, city / research hubs, accounts vaults.

## Head 4 (motion: no page restyles)
- The "direct views visible" flag is a class on the CANVAS (`.nqgl-canvas.nqgl-show`), not on <html>, written only on a real change
  and cleared only after 600 ms without direct views. Test: <html> classList untouched while drawing + scrolling.
- Toggling tilt (or tilt.set) wakes the world so the camera settles (render on demand).
- Data sections (critic v8 r1): on top of the 40% dim, the top ~240 px of the screen (section heads outside glass) is darkened
  further (up to 64%), so the arc bead and bright hills never sit behind a title. Command / Worlds unchanged.
- Verified frame's dock ids = x-gl's station names (command trade accounts worlds brain core market ports journal perf system more):
  frame calls NQX.gl.station(id) on every switch, so the dim applies on the merged v5.html.
