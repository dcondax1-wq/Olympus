# double: sixteen million
1. Story: a grain of ice with a light inside comes into focus (0.2 to 1.0 s), splits 24 times (all begun by 4.2 s), swarm, river, pours onto the dark at 5.2 s, the mountain rises from the foot up, first light runs down from the summit at 7.8 s, wind takes snow off the top.
2. Build: `python3 mountain4096.py m4096.npy` (repo root, 1 minute, once), `g++ -Ofast -march=native -mprefer-vector-width=512 -fopenmp -o double double.cpp -lz` (CPU with BMI2 and FMA). Pictures are 16 bit PNG.
2b. Sharing a render: `FIRST LAST STEP` (e.g. `0 611 4`, `1 611 4` ...), finished pictures are skipped.
3. Final: `./double m4096.npy film 1206 2622 60 0 611 1`; stops and goes on by itself (existing pictures are skipped). 4 cores: 0.5 to 9 s a picture, slowest from 5.2 to 6.1 s.
4. Then two x264 passes (`-b:v 17.6M -maxrate 45M -bufsize 45M -x264-params aq-mode=3:chroma-qp-offset=-5`; one pass tints the grains green and brown). Wide: same command with 3840 2400 (tip at 66 % / 30 % of the 16:9 part in the middle).
5. Exact doubling: a grain's place is the sum of its 24 eased steps; grains that have not split yet are one point. The last number (LEVELS, 21) makes quick small previews.
6. Knobs: `GL` brightness of the mountain, `ROT` which side of it, `EX` exposure; `T0`, `TD`, `tstart` the turn; `sunl` the light at 7.8 s.
7. The checker's remark "does not follow from its neighbours" between 3.2 and 5.8 s is fast motion: mean brightness has no step there.
9. Weak: seen at true pixels the grains between 5.5 and 6.0 s cross each other like confetti.
10. Weak: straight vertical grooves on the lit face; the snow plume starts with a flat upper edge at the summit.

# intro.cpp: the chosen film with the measured mountain (this is the one to render)
1. Data: in `../peak` run get.py as its README says; `matter_near.npy` and `matter_far.npy` go into one folder, PEAKDIR, together with nothing else.
2. Build: `g++ -std=c++17 -Ofast -march=native -mprefer-vector-width=512 -fopenmp -o intro intro.cpp -lz`.
3. Run: `PEAK_CACHE=phone.lit ./intro PEAKDIR phone 1206 2622 60 0 611 1` and `PEAK_CACHE=wide.lit ./intro PEAKDIR wide 3840 2400 60 0 611 1`. One light cache per format, never shared between phone and wide. Finished pictures are skipped, `FIRST LAST STEP` shares the work, `LIST=file` takes picture numbers from a file.
4. Exact last picture: number 611. Camera at the end (still from 9.4 s): 0, -450, -5000 m from the summit, looking level along +z, no turn. Focal length in pixels: phone W * 2.45 = 2954.7; wide 1.75 * (W * 9/16) = 3780. Tip at phone 50 % / 27 %, wide 66 % / 30 % of the 16:9 middle part.
5. Knobs: `EXPO`, `FILL`, in `Light` the fade of the foot (`fa`, `fb`) and the way of the sun (`fr`), `T0`, `TD`, `tstart` the landing, the block "spindrift" the wind.
6. Heights: swissALTI3D, Source: Federal Office of Topography swisstopo (docs only, never on the film).
