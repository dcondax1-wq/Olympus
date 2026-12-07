# FX3D: mobile-safe 3D web effects, shortlist (night-fx3d, 2026-12-07)

Owner (iPhone, 2026-12-06): "I want tons of stuff 3D. Every dashboard, every button. Things spinning, moving, all of the effects."
Target: iPhone Safari (iOS 17-26), 60 fps, the OLYMPUS NIGHT palette (black, violet #9d59ee, gold #f1c14b, mint #77db89; no cyan, no brown / olive).
Cost: **C** = compositor only (transform / opacity; nearly free), **P** = repaint per frame (main thread), **G** = GPU shader, **J** = JS per frame.

## Shortlist (what we use, where, and what it costs)

| # | Effect | How | iOS Safari | Cost | Verdict |
|---|---|---|---|---|---|
| 1 | 3D tilt card / button + specular glare under the finger | `transform: perspective() rotateX/Y translateZ` set only while pressed; a radial-gradient glare span at `--gx/--gy` | all | C (+1 small P layer for the glare) | **SHIPPED** btn3d.js, every button / chip / card |
| 2 | Press depth + spring back | `translateZ(-14px)` under perspective (depth without a size change), release with the CSS `linear()` spring | `linear()` 17.2+ (cubic-bezier overshoot fallback) | C | **SHIPPED** |
| 3 | Magnetic hover | the `translate` property (composes with page transforms), mouse / fine pointers only | n/a on phone (no hover) | C | **SHIPPED** (desktop only) |
| 4 | Particle burst on tap | one shared fixed 2D canvas, <= 26 particles + a ring, drawn only while alive (~0.5 s), `lighter` blend | all | J ~0.3 ms/frame for 0.5 s | **SHIPPED** |
| 5 | Light sweep / glow edge on press | `::after` gradient band translated across the glare span; violet box-shadow on the span | all | C | **SHIPPED** |
| 6 | Animated conic gradient border | registered `--b3d-a` `<angle>` (`CSS.registerProperty` / `@property`) in a `conic-gradient`, masked to a 2 px ring (`mask-composite: exclude` + `-webkit-mask-composite: xor`) | `@property` 16.4+; mask composite OK | P (small: only primary buttons, paused off screen) | **SHIPPED** primary buttons only |
| 7 | Spinning 3D icon / emblem | the individual `rotate: y 360deg` property (composes with any existing transform), a coin turn every 8 s, <= 10 visible at once; full flip on tap | 14.1+ | C (one layer per icon: capped) | **SHIPPED** |
| 8 | WebGL nebula background | raw WebGL 1 full-screen triangle, domain-warped fbm, slow rotation, star twinkle; 0.22-0.45 render scale, 30 / 20 fps, self step-down | WebGL 1 everywhere | G (one draw at ~150 x 300 px) | **SHIPPED** `data-fx-ambient="nebula"` |
| 9 | 3D particle field | existing `atmos3d.js` (2D-projected 3D points) | all | J (~1 ms) | **REUSED** `data-fx-ambient="field"` |
| 10 | View Transitions page morphs | same-document `document.startViewTransition` (AGORA.morph already does it); cross-document `@view-transition { navigation: auto; }` | same-doc 18.0, cross-doc 18.2+ | C (snapshots) | **NEXT**: needs the rule in each page's `<head>` CSS (a late sheet is too late for the incoming page) -> a lead decision (agora.css / olympus.css); iOS edge-swipe back skips it |
| 11 | Scroll-driven animations | `animation-timeline: view()` / `scroll()` | Safari 26 only; not accelerated in WebKit yet | P | **LATER**: keep the IntersectionObserver path (scroll3d.js, dashfx depth) until older iPhones drop off |
| 12 | Haptic-like feedback | `navigator.vibrate` (Android only); iOS: the `<input type="checkbox" switch>` toggle trick (17.4 / 18+) | hack | - | **NO**: non-standard, hidden form control on every page; our micro-motion (sink + spring + burst) stands in |
| 13 | Aurora (CSS) | layered radial gradients with slow background-position drift | all | P (full-screen repaint) | covered by dashfx `bg` and the atmos CSS fallback; the nebula is the richer option |
| 14 | GPU particles (three.js Points) | vertex-shader animated buffers | WebGL | G | already in fx-weather / fx-three (scene effects) - dashboards' centrepieces use them |
| 15 | WebGPU | compute particles | Safari 26 | G | **NO** for now: WebGL 1 covers every iPhone the owner may use |

## Rules taken from the research
- Animate only `transform` / `opacity` / the individual `translate` `rotate` `scale` properties; they stay on the compositor (iOS too). Never width / height / top / margin (layout shift + main-thread work).
- Registered-property gradients repaint every frame: keep them small (button rings), few, and paused off screen.
- `will-change` only while pressed (layers cost memory on iPhone); removed on release.
- Full-screen effects: render below CSS resolution (the soft nebula hides it), cap fps (30 / 20), sleep when hidden / covered, measure own frames and step down.
- `prefers-reduced-motion: reduce` and 3D Off = still: no tilt, no burst, no spin, ring static, ambient = a CSS gradient.
- `linear()` springs: Safari 17.2+ (an early WebKit bug drew bouncy curves wrong on 17.0-17.1): the cubic-bezier overshoot is the fallback.
- Pseudo-elements are not allowed inside `:is()` (the whole rule is dropped): list `::after` selectors separately.

## Sources
- [WebKit: A guide to scroll-driven animations with just CSS](https://www.webkit.org/blog/17101/a-guide-to-scroll-driven-animations-with-just-css/) / [WebKit bug 222295 (no acceleration yet)](https://www2.webkit.org/show_bug.cgi?id=222295)
- [caniuse: cross-document view transitions](https://caniuse.com/cross-document-view-transitions) / [Chrome: view transitions in 2025](https://developer.chrome.com/blog/view-transitions-in-2025) / [WWDC25 What's new in Safari and WebKit](https://developer.apple.com/videos/play/wwdc2025/233/)
- [web.dev: animated border techniques](https://web.dev/articles/css-border-animations.md.txt) / [web.dev: conic gradient border](https://web.dev/articles/conic-gradient-border.md.txt) / [@property guide (Safari 16.4)](https://camoa.github.io/dev-guides/css/modern-css/at-property) / [Ryan Mulligan: @property](https://ryanmulligan.dev/blog/css-property-new-style/)
- [Chrome: the linear() easing function](https://developer.chrome.com/docs/css-ui/css-linear-easing-function) / [WebKit bug 266848 (linear() spring rendering)](https://lists.webkit.org/pipermail/webkit-unassigned/2023-December/1139815.html)
- [ios-haptics (switch input trick)](https://npmjs.com/package/ios-haptics) / [Software Mansion: haptics on the web](https://swmansion.com/blog/haptic-feedback-on-the-web-why-the-web-deliberately-refuses-to-be-as-tactile-as-native-apps) / [MDN BCD issue 29166 (vibrate on iOS)](https://github.com/mdn/browser-compat-data/issues/29166)
