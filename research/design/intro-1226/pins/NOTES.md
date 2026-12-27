# The wall (`pins`)
1. `pins.cpp` is an own path tracer for one thing: 1.34 million steel needles in a honeycomb, each met exactly (no triangles), real depth of field and motion blur. `film.py` holds field, light, camera, denoiser, film curve.
2. Setup: `kit/setup.sh ~/bl` (only its denoiser is used). Work files go to `/tmp/w` (`PINS_TMP` changes that). `film.py` compiles the C++ itself.
3. One picture: `~/bl/bin/python film.py still 6.1 1206 2622 28 out.png` (add `wide` for 2560 x 1440; the wide framing was corrected afterwards and not looked at again).
4. Final: `~/bl/bin/python film.py film 1206 2622 60 32 /tmp/w/final`, 612 pictures, about 42 to 55 s each on 4 CPUs: 7 to 9 hours. It skips finished pictures, so it can stop and go on.
5. Then `SONG=song.m4a bash ../kit/mp4.sh /tmp/w/final 60 film.mp4`. Run `check.py .` from inside the folder: it ignores files whose path contains "tmp".
6. Story: 0 to 5.2 the 2026-12-23 day (5 minute closes, 00:00 to 15:10 New York) is drawn into the field; 5.2 the field shoots up and carries the chart onto the summit; 7.8 the tip lights, a ring runs out; from 8.8 it only breathes.
7. The glow of lit tips on their neighbours is partly a painted soft light (`halo`), not traced: it saves the noise.
8. Weak: close-up metal a little soft (needs 64 samples or more); needles in the last picture coarse (`P = .03` gives finer ones, then check the opening again).
9. Weak: during the fast rise it reads as many points before it reads as a mountain; `check.py` calls the field at 2 to 4 s slightly grey (15 to 19 of 255) and the ring touches the lower edge.
