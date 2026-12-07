# PERF BEFORE (day-olyperf, 2026-12-07, base 27032a7a8): how much each main page lags on a phone

Owner: "make sure it doesn't lag because mine is lagging". Measured with `tools/perf_lag.py` (new): Chromium as an iPhone 13
(390 x 664 at 3x, touch, iPhone user agent), CPU slowed x4 (CDP), no network slowdown (this is about the phone's chip, not the line),
service workers off, `?welcome=0&intro=0`. WebGL runs in software (SwiftShader) on this machine, so every 3D page reads far slower here
than on a real iPhone GPU: use the numbers to rank pages and to compare before / after, not as the phone's real fps. Other helpers'
browsers ran at the same time (load 3 to 14 on 4 cores), so one page can swing +-20 fps between runs: the after-table is an A/B
(base and branch measured back to back, page by page).

Worst first. fps = frames the page's main thread delivered (60 = smooth; under 30 = visible lag). LT = long tasks (main thread busy
> 50 ms at a time). rAF/s = animation callbacks per second at the top / scrolled 1500 px down / with the page reported hidden.

| page | fps idle | fps scroll | LT idle ms | LT load ms | first paint ms | interactive ms | blocking kB | blocking files | JS kB | CSS kB | WebGL | canvas | rAF/s top | rAF/s bottom | rAF/s hidden | heap MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gate/ | 0.6 | 7.5 | 4870 | 7949 | 4420 | 19035 | 158 | 6 | 1363 | 179 | 2 | 3 | 21.0 | 22.5 | 0.0 | 7.7 |
| nq/ | 2.1 | 5.4 | 4244 | 8174 | 3632 | 18919 | 317 | 12 | 2205 | 300 | 2 | 5 | 29.5 | 22.5 | 0.0 | 13.3 |
| nq/index.html#chartCard | 3.2 | 6.3 | 4241 | 7889 | 3072 | 21097 | 317 | 12 | 2205 | 300 | 2 | 5 | 23.0 | 8.5 | 0.0 | 12.7 |
| jarvis/ | 5.5 | 2.2 | 3858 | 8183 | 2984 | 36301 | 421 | 3 | 3029 | 190 | 3 | 4 | 13.5 | 14.0 | 2.4 | 16.4 |
| cities/ | 1.4 | 11.7 | 1321 | 3107 | 780 | 14135 | 270 | 9 | 1713 | 110 | 1 | 3 | 7.0 | 47.0 | 52.0 | 38.4 |
| nq/brain.html | 4.4 | 3.5 | 0 | 587 | 1072 | 2423 | 346 | 15 | 766 | 150 | 0 | 1 | 6.0 | 2.5 | 0.0 | 7.8 |
| kalshi/ | 19.3 | 18.6 | 233 | 1384 | 544 | 5590 | 124 | 3 | 1272 | 131 | 2 | 2 | 37.5 | 87.0 | 50.4 | 7.0 |
| brain/ | 24.1 | 16.7 | 0 | 1840 | 168 | 2184 | 64 | 3 | 1075 | 17 | 1 | 1 | 22.5 | 24.0 | 0.0 | 15.2 |
| business/mffu.html | 15.5 | 31.5 | 0 | 858 | 1796 | 2641 | 246 | 9 | 548 | 126 | 0 | 1 | 29.0 | 27.0 | 60.4 | 3.7 |
| nq/pchealth.html | 24.6 | 21.4 | 50 | 395 | 1144 | 1157 | 67 | 4 | 112 | 19 | 0 | 0 | 0.0 | 0.0 | 0.0 | 1.9 |
| nq/accounts.html | 37.3 | 26.4 | 0 | 2975 | 572 | 5611 | 104 | 7 | 335 | 59 | 0 | 0 | 0.0 | 0.0 | 0.0 | 2.9 |
| nq/brains.html | 50.4 | 38.9 | 0 | 1484 | 904 | 2888 | 287 | 10 | 543 | 135 | 0 | 0 | 0.0 | 0.0 | 0.0 | 7.8 |
| atlas/ | 38.0 | 58.7 | 13 | 809 | 612 | 4032 | 118 | 6 | 1020 | 34 | 1 | 1 | 36.0 | 60.0 | 0.0 | 5.9 |
| nq/orderflow.html | 57.4 | 58.7 | 0 | 1644 | 904 | 2165 | 91 | 5 | 135 | 36 | 0 | 0 | 0.0 | 0.0 | 0.0 | 2.5 |
| nq/live.html | 58.6 | 59.3 | 0 | 678 | 868 | 1238 | 83 | 4 | 294 | 32 | 0 | 0 | 0.0 | 0.0 | 0.0 | 1.9 |

What runs (sampled script:line of the animation loops; intervals under 10 s):
- **gate/**: loops at top: olympus/stage3d.js:142 (16), olympus/btn3d.js:46 (12), olympus/homeworld.js:82 (8), olympus/home-fx.js:54 (4); scrolled down: olympus/btn3d.js:46 (16), olympus/homeworld.js:82 (16), olympus/home-fx.js:54 (12); hidden: none
  - timeout chains (2 s idle): olympus/home-fx.js:63 x9 (min 18 ms)
- **nq/**: loops at top: nq/cinema.js:436 (44); scrolled down: olympus/atmos3d.js:39 (40), nq/cinema.js:436 (4); hidden: none
  - intervals < 10 s: olympus/sfx.js:1073 every 700 ms, pillars/hero.js:105 every 1000 ms, olympus/olympus.js:572 every 2000 ms, olympus/olympus.js:222 every 3000 ms, nq/nqchart.js:697 every 5000 ms
  - timeout chains (2 s idle): olympus/num3d.js:164 x3 (min 60 ms)
- **nq/index.html#chartCard**: loops at top: olympus/atmos3d.js:39 (44); scrolled down: olympus/atmos3d.js:39 (16); hidden: none
  - intervals < 10 s: olympus/sfx.js:1073 every 700 ms, pillars/hero.js:105 every 1000 ms, olympus/olympus.js:572 every 2000 ms, olympus/olympus.js:222 every 3000 ms, nq/nqchart.js:697 every 5000 ms
  - timeout chains (2 s idle): olympus/a11y.js:226 x4 (min 120 ms)
- **jarvis/**: loops at top: olympus/btn3d.js:46 (12), jarvis/globe.js:406 (12); scrolled down: jarvis/globe.js:406 (12), olympus/btn3d.js:46 (4), jarvis/jfx.js:58 (4); hidden: jarvis/jfx.js:58 (8)
  - intervals < 10 s: jarvis/:3715 every 1000 ms
  - timeout chains (2 s idle): jarvis/apps.js:652 x12 (min 5000 ms), jarvis/:2161 x9 (min 350 ms), olympus/a11y.js:226 x3 (min 120 ms)
  - timeout chains while hidden (2.5 s): olympus/a11y.js:226 x5 (min 120 ms)
- **cities/**: loops at top: olympus/btn3d.js:46 (12); scrolled down: cities/agoramap.js:313 (92); hidden: cities/agoramap.js:313 (132)
  - intervals < 10 s: olympus/sfx.js:1073 every 700 ms, olympus/olympus.js:572 every 2000 ms, olympus/olympus.js:222 every 3000 ms
- **nq/brain.html**: loops at top: nq/brainmind.js:158 (12); scrolled down: nq/brainmind.js:158 (8); hidden: none
  - intervals < 10 s: olympus/sfx.js:1073 every 700 ms, nq/brainmind.js:299 every 1000 ms, olympus/olympus.js:572 every 2000 ms, olympus/olympus.js:222 every 3000 ms
- **kalshi/**: loops at top: olympus/stage3d.js:142 (44), kalshi/kalshi.js:1674 (24), olympus/stage3d.js:124 (4); scrolled down: olympus/stage3d.js:124 (68), kalshi/kalshi.js:1674 (56), olympus/stage3d.js:142 (52); hidden: kalshi/kalshi.js:1674 (128)
  - intervals < 10 s: kalshi/kalshi.js:2672 every 1000 ms, kalshi/kalshi.js:1736 every 1000 ms
  - timeout chains while hidden (2.5 s): olympus/a11y.js:226 x3 (min 120 ms)
- **brain/**: loops at top: brain/brain-scene.js:580 (32), brain/brain-scene.js:540 (12); scrolled down: brain/brain-scene.js:580 (32), brain/brain-scene.js:540 (16); hidden: none
- **business/mffu.html**: loops at top: trading/panelfx.js:66 (56); scrolled down: trading/panelfx.js:66 (56); hidden: trading/panelfx.js:66 (148)
- **nq/pchealth.html**: loops at top: none; scrolled down: none; hidden: none
- **nq/accounts.html**: loops at top: none; scrolled down: none; hidden: none
- **nq/brains.html**: loops at top: none; scrolled down: none; hidden: none
  - intervals < 10 s: olympus/sfx.js:1073 every 700 ms, olympus/olympus.js:572 every 2000 ms, olympus/olympus.js:222 every 3000 ms
- **atlas/**: loops at top: olympus/dash3d-scenes.js:149 (72); scrolled down: olympus/dash3d-scenes.js:149 (120); hidden: none
- **nq/orderflow.html**: loops at top: none; scrolled down: none; hidden: none
- **nq/live.html**: loops at top: none; scrolled down: none; hidden: none
  - intervals < 10 s: nq/live.js:386 every 5000 ms

## Read in plain words

1. **Home (gate/)** is the worst: 2 WebGL scenes + 3 canvases, the main thread busy 4.9 s of every 5 s while doing nothing (fps < 1
   here). Loops: the 3D stage (olympus/stage3d.js), the star field (olympus/homeworld.js), the hero (olympus/home-fx.js).
2. **NQ (nq/, every tab that lands on index.html)**: the full-screen 3D film set (nq/cinema.js, 60 fps forever, 2x pixels + MSAA) on top
   of a full-screen particle canvas (olympus/atmos3d.js, 60 fps, 260-340 dots + 3 big gradients) that kept running scrolled away;
   12 render-blocking files / 317 kB before the first paint (budget 9 / 300).
3. **Jarvis**: 3 WebGL contexts at once (backdrop, core, globe + a probe context the globe never released), the globe at 60 fps.
4. **Cities**: the 2D island map (cities/agoramap.js) asked for a frame 60 times a second even at rest, hidden or scrolled away.
5. **Kalshi**: an empty 60 fps loop (kalshi.js k8 orbit) kept spinning after the 3D orb took over, also while hidden / off screen.
6. **Money / MFFU**: the aurora (trading/panelfx.js) asked for 60 frames a second to draw 24, also while hidden.
7. **NQ Brain (nq/brain.html), PC health, Accounts**: low fps with almost no script: CSS cost (blur, backdrop-filter, big animated
   shadows) at 3x pixels: the classic iPhone lag.
8. **Fine**: NQ Live, Order flow, Brains (50-58 fps, no loops).
