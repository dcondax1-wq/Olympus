# x-gl v7 "OLYMPUS 3000": the ONE shared 3D engine (lane gl, branch dash7-gl)

Demo: `nq/lab-gl.html` (`?gl=high|low|off`, `?glmode=blit|direct`). Tests: `python -X utf8 -m tests.test_dash_gl`.
v6 API is unchanged and still valid (research/handoff/2026-12-03/dash6/gl/API.md); this page adds the v7 parts.
Still ONE WebGL context. Never make your own. Size: x-gl.js 82 KB (three.js shared, loaded after load + idle).

## Load (once per page, frame does it on v5.html)
```html
<link rel="stylesheet" href="x-gl.css?v=1">
<script defer src="x-gl.js?v=1"></script>
```
`window` events: `nqx-gl-ready` (NQX.gl exists), `nqx-gl-live` (3D up), `nqx-gl-station` {name}.

## 1. The WORLD (the page background; replaces the v6 nebula + grid floor, which is gone)
A real 3D scene behind the page: nebula sky dome with a low sun + god-rays, the **horizon arc = the session clock**
(RTH 9:30-16:00 ET: gold up to now, violet after, a bead at "now"), a dark landscape whose **front ridge is the real NQ price
path** (gold glow only with real data; no data = no glow), contours on the mountains, dust, depth fog.
Rendered at 1 CSS px per pixel (0.6 on low) into a target, post-FX, upscaled; <= 30 fps; frozen while scrolling / after 20 s idle.
- Feed the ridge: `NQX.gl.ambient.setPrice(p)` / `setPrices([...])` (chart already calls setPrice on real bars).
- **Worlds lane plugs its content in** (planets, volume rivers, extra terrain):
```js
var hw = NQX.gl.world.add(function (c) {      // c.scene (your group in the world), c.THREE, c.h, c.C, c.camera (read only),
  // c.station (current), c.prices (copy of the price path), c.fog {color, density}, c.quality, c.invalidate()
  return { update: function (dt, t) {}, station: function (name) {}, prices: function (arr) {}, dispose: function () {} };
});
hw.remove();
NQX.gl.world.defaults(false);   // hide the built-in landscape (if worlds draws its own)
NQX.gl.world.fx({ bloom: 0.85, chroma: 0.0006, grain: 0.03, vignette: 0.55, threshold: 0.5 });
```

## 2. Stations: cinematic nav
`NQX.gl.station(name, {ms: 340})` -> Promise(name). A camera flight through the world (ease in-out, FOV kick, chroma flash),
250-400 ms. Names: `command trade accounts worlds brain core market ports journal perf system more`.
Frame calls it on every section switch. Reduced motion / 3D off = jump cut. Override poses:
`NQX.gl.world.stations({ core: { pos: [x, y, z], look: [x, y, z] } })`. `NQX.gl.world.current` = the station now.

## 3. Post-FX (bloom, chromatic edge, film grain, vignette, ACES tone map)
On the world always; on a view when you ask:
```js
NQX.gl.view(el, setup, { fx: { bloom: 0.9, threshold: 0.55, chroma: 0, grain: 0, vignette: 0 }, host: cardEl });
```
Anything brighter than `threshold` glows. Low quality: no chroma / grain, softer bloom. Off: posters (as v6).

## 4. Material library (`c.h`)
| helper | what |
|---|---|
| `plasmaCore({radius, color, color2, turbulence 0..1, pulse 0..1})` | the reactor core (Group: plasma sphere + halo + light). `.set({color, color2, turbulence, pulse})` eases there. Day state: calm = mint/low turbulence, agitated = red `#ff4d6a`/high, trade open = gold + pulse 1 |
| `plasma(opts)` | the plasma ShaderMaterial alone (`.set()` as above); use with `h.tick(mesh, mat)` |
| `holo({color, opacity, lines})` / `holoMesh(geometry, opts)` | holographic glass: fresnel rim, iridescence, moving scan lines |
| `fiber(points, {radius, color, pulseColor, speed, pulses})` | fiber-optic cable; `.setPulses([0..1 offsets, <= 8])`, `.setSpeed(s)`, `.setColor(c, pulse)`. Map a feed's real age to pulse speed / spacing |
| `energyRing({radius, tube, color, value 0..1, dashes, speed})` | orbit/energy ring, flowing dashes on the filled part; `.set(v)` (real %, e.g. account progress) |
| `terrain(heights, {cols, rows, width, depth, height, glow, color, lineColor, glowColor, fogColor, fogDensity})` | landscape from a rows x cols height array (row 0 = back); `.setHeights(h, glow)`; contour lines on slopes, gold glow where glow = 1 |
| `tick(mesh, material)` | keeps a material's time uniform running |
| v6: `glowMat glowSprite textSprite ringGauge burst ribbon color` | unchanged |
Colors: violet `#9d59ee`, violetDeep `#3e255e`, violetMid `#4d2e76`, gold `#f1c14b`, mint `#77db89`, red `#ff4d6a`.

## Rules that still hold
- Views draw only on screen; `.nqgl-drawn` + `nqx-gl-drawn` on the first frame; a 4 s watchdog shows your poster if not.
- Posters for 3D off (reduced motion, motion switch, Save-Data, no WebGL, slow phone). Never blank.
- Anything that looks like data must be data: the ridge, the arc and ring values come from real numbers only.

## Head 2 (11:15 ET): lane feedback
- `NQX.gl.world.weather({band: 'calm'|'normal'|'storm', intensity 0..1})` (market, real VIX only): fog thickens with intensity,
  the sky darkens, lightning flashes only in 'storm'. `weather(null)` clears.
- `NQX.gl.world.clock(v)`: hand the real session clock 0..1 (worlds); `null` = no session (halt / weekend: no gold);
  `undefined` = x-gl's own RTH clock (weekends now show no gold either).
- `NQX.gl.world.horizonY()`: where the horizon sits on screen now (0 top .. 1 bottom).
- Sky: aurora curtains (never a void); terrain: gold crests, violet valleys, contours on mountains only.
- Ribbon: brighter (gold reads #f1c14b at full alpha).
- FIX (cockpit): the warm-up could leave a mesh with renderable children (edges, sprites) invisible. Visibility is now restored
  exactly; regression test added.
- Warm-up: every object's shader compile is submitted first (KHR_parallel_shader_compile = off the main thread where the
  driver has it), then each finishes in its own slice. Lane setups and posters run in their own idle task, not inside the
  lane's view() call.
- DIRECT mode (weak GPUs / slow copies): every painted ancestor of the view up to the page gets `.nqgl-hole` (transparent,
  no blur), so the 3D shows at full colour (measured: identical to copy mode). Design: in `.nqgl-hole`, card pseudo-element
  fills that cover the interior should go transparent too. Weak GPUs also get a half-res world.

## Head 3 (11:35 ET): lead's two bugs + lanes
- FIX warm-up speed (core / cockpit / system): one warm-up per DISTINCT program (objects sharing a program skip it), a ~10-16 ms
  budget per slice even when rIC fires by its timeout, rIC timeout 60 ms, and a hard cap: a view never waits > ~1.2 s (the rest
  compiles at its first draw). 45-object view with fx while the world runs: first frame 178 ms (DPR 1) / 615 ms (DPR 2), was 7-12 s.
- FIX direct-mode layering (brain's "hill over my view"): the card's own colour (opts.host, else the first painted ancestor) is
  drawn back under a direct view, so the world shows through only as much as through the card, like copy mode.
- Watchdog's 4 s start only after a view's warm-up (system). The world holds still while a view warms up (motion).
- fiber: shorter trail by default; `o.trail` / `.setTrail(t)` (ports). View fx `{toneMap: false}` (market).
- energyRing brighter + thicker default tube (accounts). `NQX.gl.world.height(x, z)`: ground height to sit content on (worlds).
- World tuning (design): sky + rays 20% darker in the panel zone, bloom threshold 0.75, grain 3.5%.
- Lanes: hide your SVG/CSS poster only on `.nqgl-drawn` / `nqx-gl-drawn`, never in setup(): a view below the fold draws only when on screen.
- Gold as a DARK colour (e.g. plasma color2) reads brown after tone mapping: use gold for bright parts only (core lane).

## Head 4 (11:55 ET)
- Direct views keep their image in their own target: the scene renders only when it changes (animated: every frame; still:
  on invalidate; nothing while the page scrolls). Each canvas redraw only composites that image, so `frames` counts real renders
  (a still view stops counting) and scrolling past direct views costs a quad each.
- Software GL (SwiftShader / llvmpipe, i.e. CI) is detected by name: direct mode at once, no readback probe (that probe was a
  long task itself in CI). Real GPUs still get the 64x64 idle probe.
- Confirmed on this head with the lanes' own repros: brain (direct, fx) draws and stops when idle; journal (still + blit) draws,
  scroll 60 fps at 4x CPU; a 45-object fx view first-draws in 0.57 s at DPR 2.
- CI note for motion: SwiftShader has no KHR_parallel_shader_compile, so each new shader program is one synchronous compile
  (~30 ms unthrottled, more at 4x). On iPhone / Android GPUs compiles are parallel. One program per slice is the floor.

## Head 5 (12:10 ET)
- Direct mode: every card made see-through (.nqgl-hole) gets its own colour back in its full rounded shape (outermost first,
  once per frame), not just under the view: no dark square behind a bloom view (accounts), the card reads exactly like copy mode.
- fiber: `o.head` / `.setHead(w)` = bead width in world units (default 0.3) for crisp beads on short fibers (ports).
- Terrain contours fainter (stripes through cards).
- Bloom under DOM text: keep view bloom low (~0.3) / threshold high (~0.85) where text sits over the 3D (accounts' finding).
- energyRing `tube` is the torus tube radius in world units; under view bloom it reads ~2-4x thicker: use 0.01-0.02 with fx (journal).
- Forced `mode: 'blit'` is fine for still views that must scroll smoothly in CI (journal: 57 fps blit vs 13 fps direct in SwiftShader);
  on a GPU direct scrolling is a few quads per frame.

## Head 6 (critic v7 round 1)
- World DIMS at data sections: `NQX.gl.world.dim({station: 0..0.9})`; default 0.4 on every data section, 0 on command / worlds,
  0.2 on more; eases over ~0.3 s with the station flight. Panels and numbers read over a darker world.
- No brown / olive: the ridge glow and mountain crests are gold only where bright; their dim parts are violet.
- The session-clock bead is smaller and softer (it read as a comet across titles).
