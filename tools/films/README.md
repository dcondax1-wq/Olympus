# Intro films (Home opening film candidates, 2026-12-16)

Three 7 s, 1080x1920, 60 fps films drawn with three.js from real NQ1! futures bars (`data/NQ_5m.csv`):
1. `i1.html` Signal Ring: the last 600 five-minute closes as a ring of light, folded into one price line.
2. `i2.html` Price Terrain: 48 sessions x 78 bars as a neon landscape; the latest session is the neon purple ridge.
3. `i3.html` Neural Cascade: six-layer network lit by the last 12 bars, collapses into a neon purple core (gold until 12-19).

`film.js` = shared engine (glow points/lines, bloom, anamorphic streak, flash, grain, title). Render (needs Playwright
Chromium + ffmpeg; WebGL runs on SwiftShader headless):

    python tools/films/make_nq.py
    NODE_PATH=/opt/node22/lib/node_modules node tools/films/rec.js i1.html tools/films/out/i1.mp4
    node tools/films/rec.js i1.html tools/films/stills --stills 2,4.7,6.5   # test frames only

## The Olympus emblem (owner 12-16: "Use intro 3 as ours. And further develop the Home Screen logo")
`emblem.html` draws the logo from intro 3's ending: a low-poly mountain made of a neural net (rows wired to their nearest nodes above),
its summit under a neon purple core held by a purple and a cyan orbit, the film's dotted sphere and dust (big cut only). Canvas 2D + a 2-pass bloom.
`python tools/films/make_emblem.py` writes the Home Screen icons (jarvis/apple-touch-icon.png, icon-192/512, maskable 512 at 80 %)
and the 4 layers of the moving header emblem (renaissance/assets/emblem-*.webp; renaissance/emblem.css + emblem.js move them).
Home's opening film is intro 3: renaissance/assets/olympus-cascade.mp4 (master crf 17 -> hqdn3d + crf 28, 2.2 MB, SSIM 0.96).

## No gold (owner 12-19 "nothing is that gold stuff")
film.js `C.violet` #af4bf1 (the old gold #f1c14b at hue 276, same saturation / lightness) draws intro 3's core, orbit, title glow and underline;
emblem.html's warm tones are the same purple. Both films re-rendered with reel2.py from fresh clips (`--hide` now also `.hub-scout`).
In film mode the Data pulse shows no bot status / events, jarvis-c no armed count, trading-c no account lights (data and design only).
Check: tests/test_open_film.py l. (gold rule of tools/gold_scan.py on 4 frames a second; was 1.4 % at the peak, now <= 0.05 %).
