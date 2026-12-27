# double: sixteen million
1. Story: a grain of ice with a light inside comes into focus (0.2 to 1.0 s), splits 24 times (all begun by 4.2 s), swarm, river, pours onto the dark at 5.2 s, the mountain rises from the foot up, first light runs down from the summit at 7.8 s, wind takes snow off the top.
2. Build: `python3 mountain4096.py m4096.npy` (from the repo root, 1 minute, once), `g++ -Ofast -march=native -mprefer-vector-width=512 -fopenmp -o double double.cpp` (needs a CPU with BMI2 and FMA).
3. Final: `./double m4096.npy film 1206 2622 60 0 611 1`; stops and goes on by itself (existing pictures are skipped). 4 cores: 0.5 to 9 s a picture, slowest from 5.2 to 6.1 s.
4. Then two x264 passes (`-b:v 17.6M -maxrate 45M -bufsize 45M -x264-params aq-mode=3:chroma-qp-offset=-5`; one pass tints the grains green and brown). Wide: same command with 2560 1440 (tip at 66 % / 30 %).
5. Exact doubling: a grain's place is the sum of its 24 eased steps; grains that have not split yet are one point. The last number (LEVELS, 21) makes quick small previews.
6. Knobs: `GL` brightness of the mountain, `ROT` which side of it, `EX` exposure; `T0`, `TD`, `tstart` the turn; `sunl` the light at 7.8 s.
7. The checker's remark "does not follow from its neighbours" between 3.2 and 5.8 s is fast motion: mean brightness has no step there.
8. Weak: at 4.2 to 4.6 s the swarm fills the whole picture and is a little milky before it becomes a river; a very small brightness step at 3.95 s (picture 238); at 24 MB the video softens the finest grains between 4.2 and 6 s.
9. Weak: the first crystal is very clean, without wear; crystals pass in front of each other without shadow.
10. Weak: straight vertical grooves on the lit face; the snow plume starts with a flat upper edge at the summit.
