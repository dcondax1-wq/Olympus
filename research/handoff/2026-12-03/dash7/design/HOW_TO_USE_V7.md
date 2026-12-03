# x-design v7 "OLYMPUS 3000": how to use it (art director lane `design`, branch `dash7-design`)

Style guide: `nq/lab-style.html` (Holo panels section). v6 rules all still hold (research/handoff/2026-12-03/dash6/design/HOW_TO_USE_V6.md); every v6 class and helper still works.

## Load (frame)
```html
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap" media="print" onload="this.media='all'">
<link rel="stylesheet" href="x-design.css?v=7">
<script defer src="x-icons.js?v=1"></script><script defer src="x-design.js?v=7"></script>
```

## The 5 lines for every lane
1. Every `card()` is now a HOLO panel on its own: edge light, HUD corner brackets, scan line, glass texture. Pick its depth with `card({z: 1|2|3})`: z1 quiet, z2 default, z3 hero. `live: true` keeps the edge light turning; use it on 1 panel per screen, max.
2. When your data refreshes, call `c.refresh(ts)` (or `NQX.design.scan(el)`): the scan line passes once, the edge sweeps, and the age chip updates.
3. Numbers DECODE in: `big()`/`hero()` do it for you. For your own numbers use `NQX.design.decode(node, fmtUsd(x, {sign: true}))` (300 ms, ends on the exact text, instant under reduced motion).
4. Data uses the mono font (`--x-data`, JetBrains Mono) via `.x-num` / tiles / big numbers; titles use Space Grotesk. A tiny mono micro-label for REAL meta only: `card({micro: 'SRC home.json'})`. Never a made-up code.
5. Depth on scroll: `NQX.design.parallax(el, 0.02-0.08)` (one shared loop, off under reduced motion). Panels on any custom element: `NQX.design.holo(el, {z, live})`.

## New tokens and classes
`--x-data` (mono), `--x-holo-a/b` (holo glass), `--x-edge` (the conic light), `--x-hud` (bracket colour).
`.x-holo` (panel on any element), `[data-z="1|2|3"]`, `.x-edge` (+ `.is-live`, `.is-sweep`), `.x-hud`, `.x-scan` (+ `.is-run`), `.x-holo-tex`, `.x-micro`, `.x-dec`, `.x-par`. The dock (`.x-tabbar`) is a floating holo bar with mono labels.

## Motion contract (with the motion lane)
All of it is transform/opacity only. Loops: only the `live` edge (one per screen) and the existing live pulses. They pause off screen (`.x-off`), and `prefers-reduced-motion` / `html.x-calm` stop them. The edge sweep and scan run once per refresh.

## Dock (v7, 11 stations)
`NQX.icons.dock`: command, trade, accounts, worlds, brain, core, market, ports, journal, perf, system (worlds + core icons are new).

## v7.2 (lead 11:51 + qa)
- Glass is SEE-THROUGH now (~0.35 fill, backdrop blur + saturate, inner top highlight, violet bloom under). The gl world glows through. html.x-lowpower / data-motion=low make it solid.
- Fewer boxes: tiles, metrics and nested cards inside a card have no outline; light and depth separate them. Don't add your own borders inside a card.
- Every panel gets a comet on its rim (visible even in a still; sweeps on refresh, turns on live panels) and a tick ruler on its bottom edge.
- The hero number is light: stacked glow, a scanline texture inside the glyphs, a gold baseline beam, a dotted HUD grid inside the hero only, and a mono readout of the REAL data time ("T 14:02 ET", "DEMO DATA" or "NO DATA").
- decode(): unlocked digits show block glyphs, never other digits, so no frame shows a believable wrong $ (qa).
- Window for a direct-mode 3D view: `card({window: true})` makes that card clear (no blur, a faint top/bottom shade for the labels, edges and HUD kept), and `.x-window` frames the 3D area inside it.

## v7.4 (critic round 0)
- Type rule: ALL data is mono (JetBrains Mono), heroes included. Titles, kickers and section names use Space Grotesk; body text uses the system UI font.
- Reveal: panels are VISIBLE by default. `.x-enter` only plays a fade-up when the observer fires (12% before the panel reaches the screen), so full-page screenshots, headless runs, reduced motion and slow phones never show a black void. Lanes: never start anything at opacity 0 waiting for an observer.
- Depth reads in a still: z1 dim (smaller blur, faint brackets), z2 default, z3 bright rim + inner top glow + a 1 px violet/gold chromatic edge split + a deep shadow.
- Every panel head gets a mono micro row: pass `micro: 'SRC <real source>'`. No invented IDs or hashes (truth rule).
- Buttons are holo (outline + glow, mono caps); gold is an accent outline, not a solid fill.
- Station flights: x-design listens for gl's window event `nqx-gl-station`. On arrival (340 ms) every panel on screen re-runs the edge sweep and scan by itself, so lanes do nothing.
- gl direct mode: `.nqgl-hole` (set by x-gl) clears a card's fill, blur, texture and glow pool; brackets and the edge light stay.
- Fonts: x-design.css ships size-matched local fallbacks ("JetBrains Mono Fallback", "Space Grotesk Fallback"), so the web fonts swap in without moving the layout. Use var(--x-data) / var(--x-display), not the raw family names.
- Readability (critic r1): data panels have a ~0.58 dark fill + 14 px blur, z3 ~0.72, and --x-muted is #aaa3bd. Measured over the BRIGHTEST undimmed gl sky: white >= 12.9:1, mint >= 7.6:1, muted >= 5.4:1 on z1-z3. gl also dims the world 40% at data stations.
