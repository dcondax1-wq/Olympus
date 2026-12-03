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
v.invalidate(700); v.remove(); v.frames; v.mode; v.quality;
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
| `ringGauge({radius, tube, value, color, track})` | progress ring from 12 o'clock, clockwise; `.set(0..1)` returns ms (tween) |
| `burst(parentOrScene, {at:[x,y,z], color, count, speed, life, size})` | particle burst, cleans itself; returns ms |
| `ribbon(points, {width, color, opacity})` | glowing line strip; `.setPoints()`, `.reveal(ms)` returns ms |
| `color(c)` | THREE.Color from a name or hex |

In still views, call `c.invalidate(ms)` with the ms a tween/burst returns.

## Colors (`NQX.gl.C`, plain sRGB, no color management)
violet `#9d59ee`, violetDeep `#3e255e`, violetMid `#4d2e76`, gold `#f1c14b`, mint `#77db89`, red `#ff5a6e`, white `#f6f1ff`, card `#16131e`.

## The ambient background
Violet nebula + perspective grid + stars + a faint gold NQ price ribbon, ~30 fps, paused off-tab.
`NQX.gl.ambient.setPrice(p)`, `.setPrices([...])`, `.clearPrice()`, `.pause()`, `.resume()`, `.show(bool)`.
No real price = no ribbon (never fake). `<html data-nqgl-ambient="0">` = no ambient on that page.
x-gl.css makes `body` transparent and `html` black so it shows; before three.js loads (and when 3D is off) a CSS still of the same scene shows.

## html classes
`nqgl-amb` ambient page, `nqgl-live` WebGL ambient visible, `nqgl-show` direct views visible, `nqgl-off` 3D off.

## Debug
`NQX.gl.stats()` -> `{quality, live, lost, frames, views, visible, rendering[], dpr, ambient, copySlow, direct[], canvas, mem}`.
