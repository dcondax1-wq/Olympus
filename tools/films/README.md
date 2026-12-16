# Intro films (Home opening film candidates, 2026-12-16)

Three 7 s, 1080x1920, 60 fps films drawn with three.js from real NQ1! futures bars (`data/NQ_5m.csv`):
1. `i1.html` Signal Ring: the last 600 five-minute closes as a ring of light, folded into one price line.
2. `i2.html` Price Terrain: 48 sessions x 78 bars as a neon landscape; the latest session is the gold ridge.
3. `i3.html` Neural Cascade: six-layer network lit by the last 12 bars, collapses into a gold core.

`film.js` = shared engine (glow points/lines, bloom, anamorphic streak, flash, grain, title). Render (needs Playwright
Chromium + ffmpeg; WebGL runs on SwiftShader headless):

    python tools/films/make_nq.py
    NODE_PATH=/opt/node22/lib/node_modules node tools/films/rec.js i1.html tools/films/out/i1.mp4
    node tools/films/rec.js i1.html tools/films/stills --stills 2,4.7,6.5   # test frames only
