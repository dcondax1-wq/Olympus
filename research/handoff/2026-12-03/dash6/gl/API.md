# x-gl: the ONE shared 3D engine (lane gl, branch dash-gl)

Demo: `nq/lab-gl.html` (add `?gl=high|low|off`, `?glmode=blit|direct`). Tests: `python -X utf8 -m tests.test_dash_gl`.

## Load (once per page)
```html
<link rel="stylesheet" href="x-gl.css?v=1">
<script defer src="x-gl.js?v=1"></script>
```
three.js r160 (`../jarvis/three.module.min.js`, ~170 KB gz) loads itself after `load` + idle: off the first-screen budget.
Never create your own WebGL context.

## A view
```js
var v = NQX.gl.view(el, function (c) {
  // c.scene, c.camera (perspective 35 deg at z = 6), c.THREE, c.h (helpers), c.C (colors), c.quality, c.invalidate(ms), c.tick(fn)
  var ring = c.h.ringGauge({ radius: 1, tube: 0.07, color: 'gold' });
  c.scene.add(ring);
  return {
    update: function (dt, t) {},   // every drawn frame
    resize: function (w, h) {},    // CSS px; camera aspect is already set
    dispose: function () {},       // your extra cleanup; the scene's geometries/materials/textures are freed for you
    still: false                   // true = draw only after c.invalidate(ms)
  };
}, {
  poster: function (el, C) { /* 3D off: draw a 2D / CSS still into el; return an undo function */ },
  host: cardEl,                    // the card around the view (gets .nqgl-hole in direct mode so the 3D shows)
  still: false,
  mode: 'auto'                     // 'blit' | 'direct' | 'auto'
});
v.invalidate(700); v.remove(); v.frames; v.mode ('3d'|'poster'|'wait'); v.draw ('blit'|'direct'); v.quality;
```
- `el` must have a size (give it a height). If it is `position: static` it becomes `relative`.
- Draws only while on screen (IntersectionObserver) and while the tab is visible. One rAF loop for the page.
- `NQX.gl.ready.then(function (r) { r.quality; r.THREE; })`: never rejects.

## Quality
`high` (DPR <= 2) / `low` (DPR <= 1.25) / `off` (your poster; default poster = a violet glow, never blank).
`off` when: prefers-reduced-motion, Save-Data, no WebGL, software GL, ~30 fps or worse for ~3 s (iOS Low Power Mode), context lost > 4 s.
User choice: `NQX.gl.setQuality('high'|'low'|'off')` (saved), `NQX.gl.clearQuality()`.

## How views reach the screen
- **blit** (default): rendered in the shared canvas, copied the same frame into a 2D canvas inside `el` (first child). Lives in the DOM:
  exact scroll, above the card background, under your labels. Still views always blit (one copy per change).
- **direct**: drawn straight into the shared fixed background canvas at `el`'s on-screen rectangle (behind the page). Chosen
  automatically for animated views when copies are slow on the device (median > 2.5 ms). The host card gets `.nqgl-hole`.
  Wrap a scroller with `data-nqgl-clip` to clip direct views to it.

## Helpers (`c.h` or `NQX.gl.h` after ready)
| helper | use |
|---|---|
| `glowMat(color, {power, intensity, opacity})` | fresnel rim-glow material (additive); `.setColor()` |
| `glowSprite(color, size)` | soft additive light blob |
| `textSprite(text, {height, color, weight, font, glow})` | crisp label; `.setText()` |
| `ringGauge({radius, tube, value, color, track, ticks})` | progress ring from 12 o'clock, clockwise; `.set(0..1)` returns ms (tween); `ticks: [0.5]` or `[{at, color}]` = fixed rule marks |
| `burst(parentOrScene, {at:[x,y,z], color, count, speed, life, size})` | particle burst, cleans itself; returns ms |
| `ribbon(points, {width, color, opacity})` | glowing line strip; `.setPoints()`, `.reveal(ms)` returns ms |
| `color(c)` | THREE.Color from a name or hex |

In still views, call `c.invalidate(ms)` with the ms a tween/burst returns.

## Colors (`NQX.gl.C`, plain sRGB, no color management)
violet `#9d59ee`, violetDeep `#3e255e`, violetMid `#4d2e76`, gold `#f1c14b`, mint `#77db89`, red `#ff4d6a`, white `#f6f1ff`, card `#16131e`.

## The ambient background
Violet nebula + perspective grid + stars + a faint gold NQ price ribbon, ~30 fps, paused off-tab.
`NQX.gl.ambient.setPrice(p)`, `.setPrices([...])`, `.clearPrice()`, `.pause()`, `.resume()`, `.show(bool)`.
No real price = no ribbon (never fake). `<html data-nqgl-ambient="0">` = no ambient on that page.
x-gl.css makes `body` transparent and `html` black so it shows; before three.js loads (and when 3D is off) a CSS still of the same scene shows.

## html classes
`nqgl-amb` ambient page, `nqgl-live` WebGL ambient visible, `nqgl-show` direct views visible, `nqgl-off` 3D off.

## Debug
`NQX.gl.stats()` -> `{quality, live, lost, frames, views, visible, rendering[], dpr, ambient, copySlow, direct[], canvas, mem}`.

## Head 4 additions (motion round 1)
- three.js boots after LCP when the page has only the ambient (load + 1.5 s + idle <= 2.5 s); at once (after load + idle) when a view mounts.
- Shaders compile in their own idle task before a view's first draw (no compile inside a frame).
- Ambient renders at 1 CSS px per pixel (0.6 on low) into a target and is upscaled; <= 30 fps; not re-rendered while scrolling (parallax glides after);
  frozen after 20 s without input, wakes on touch / scroll / key.
- Animated views: ~30 fps unless the page was touched in the last 2.5 s (then display rate).
- Motion switch: `NQX.motion.low()` true -> 3D off (posters); window event `nqx:motion` {detail: {low}} flips it live.
- The quality probe sets `html.x-lowpower` (design's solid-glass class) when it drops to low/off.
- Events: window `nqx-gl-ready` (NQX.gl exists), `nqx-gl-live` (3D up, detail = {quality}).
- `NQX.gl.choice` = saved user choice ('auto' if none); `stats().forced` = ?gl= or saved choice.

## Head 6 (motion round 2, journal)
- No drawing while the page scrolls: blit views are skipped (their 2D copies scroll with the page) unless a finger is down;
  the ambient target is not re-rendered; only direct views redraw (they must move with the page).
- three.js boots when a view comes within one screen of the viewport (load + idle <= 600 ms), else load + 3 s + idle (<= 3 s).
  The 85-100 ms task when it arrives is three.js's module parse/compile (670 KB raw); it can't be split, so it is pushed later instead.
- Gotchas: InstancedMesh (or any mesh whose geometry/instances change after the first frame): set `mesh.frustumCulled = false`
  (three caches the bounds; an instance count of 0 at first makes it vanish). Still views: keep `invalidate(ms)` windows short
  (the ms a tween returns); each drawn frame of a blit view is a copy.

## Head 9 (critic round 2)
- First real frame: the view's el gets `.nqgl-drawn` and a bubbling `nqx-gl-drawn` event. Keep your own poster visible until then
  (e.g. `.my-view:not(.nqgl-drawn) .my-poster { display: block }`).
- Watchdog: a visible view that has not drawn 4 s after the 3D is up shows its poster (never an empty box); it keeps trying and
  hides the poster on its first frame.
- Direct mode without `opts.host`: x-gl lets the painted ancestors up to the card (first painted ancestor with a border radius) through.
- Ambient grid: dimmer (behind glass) and faded out over the bottom 140 px (the dock).

## Head 10 (motion round 5)
- Warm-up queue: each view's textures + shaders are prepared one object per slice, in idle callbacks that stop when < 4 ms of idle
  time is left; one view at a time. Its first draw comes in a later rAF, and at most ONE view draws its first frame per rAF.
  4 views mounting together at 4x CPU (software GL): worst long task 169 ms -> 80 ms (the rest is the lab's other animated views).
- Ambient grid: the receding (diagonal on screen) lines are at 45% of the horizontals (streaks across cards).

## Head 11 (QA / motion: the first-frame block)
- Warm-up now does one hidden 1x1 draw per object (compile + link + buffer/texture upload), so a view's real first frame costs ~0 ms to render.
- The drawing buffer, the ambient target and each view's 2D copy canvas are allocated outside frames.
- Copy probe: before any view draws, two 64x64 test copies in idle time (the first pays the one-off pipeline flush off-frame, the
  second is timed). Slow (> 2.5 ms) -> EVERY view draws direct (still ones too), so no readback ever lands in a frame.
  `stats().copyProbeMs`, `stats().copySlow`.
- Lab, software GL, no throttle: no x-gl rAF or idle callback over 20 ms. The one remaining ~150 ms task is three.js's own
  module parse/evaluate (670 KB raw), which can't be split; it only happens after load + idle, when a view is within a screen.

## Head 12 (QA: split the boot)
- Boot = separate idle tasks: three.js import -> WebGL context + sizes + copy probe -> helpers + ambient -> one waiting view's setup per task.
- Measured (lab, software GL, no throttle), per engine step: start 24 ms (context itself 14 ms), ambient 15, each view setup <= 24,
  each warm-up slice <= 16, frames < 20. The three.js import alone: 29 ms, no long task.
- The long tasks still seen in this container (~120-150 ms) sit outside every x-gl function: the CPU profile shows them as native
  "(program)" time, i.e. Chrome rasterizing/compositing the WebGL canvas in software (SwiftShader). A GPU does that off the main thread.
