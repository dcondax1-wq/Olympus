# ASCENT: our own film renderer (no paid tool, no GPU)

A small ray tracer in ISPC + C++ driven by Python: glass, liquid, chrome, volumetric light, depth of field, motion blur, film tone curve.

1. `bash setup.sh` (one time), then `python3 film.py 270 586 6 test.png 2.0 6.5 17.4 25` = a contact sheet in seconds.
2. `bash draft.sh 270 586 30 5 d1` = the whole film as a small moving draft in about a minute; look at it before any big render.
3. `bash draft.sh 1206 2622 60 12 master` = full iPhone 16 Pro size, 60 fps, in parallel pieces (about an hour for 28 s on 4 CPUs).

Files: `world.ispc` (liquid floor, glass NQ candles, spiked chrome core, rings), `tunnel.ispc` (light fibres), `mount.ispc` (mountain, snow,
clouds, aurora), `post.cpp` (soft dots, bloom, light shafts, tone, grain), `gen.py` (one field list = ISPC struct + Python class),
`film.py` (camera, timing, colours). A new film = a new `film_<name>.py` that fills the same structs, or a new `.ispc` world.
Taste rules: black background, violet + ice blue light, no gold, no white-out longer than 0.3 s, no pulse on the beat, no shake, no repeats.
Lessons: haze and bloom wash the picture out fast (keep black black); thin bright lines need a width floor of about 1.2 px; clamp mirror
samples (sparkle noise); fade by lowering the light, not the picture (colours stay); overlap scenes 0.3 to 0.4 s instead of a hard cut.
