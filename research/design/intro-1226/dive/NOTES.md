# The dive
1. `python prep.py WORK` (numpy, pillow, scipy, g++; about 2 min): open data to maps. City lights and the real storm of 2020-09-17: NASA GIBS. Rock heights: open terrain tiles on AWS.
2. `ISPC=path/to/ispc python film.py WORK OUT W H FPS SAMPLES [first last | 1.9,5.4]`: own ray marcher (`dive.ispc`), can stop and go on. ISPC 1.28 is free; needs a processor with AVX-512, else change `--target`.
3. Final: `film.py WORK OUT 1206 2622 60 12` = 612 pictures. Measured on 4 cores, 16 samples: 19 s in orbit, 69 s at the mountain; so about 15 to 50 s a picture with 12 samples, 6 to 8 hours on one machine. Split it by first / last over several machines.
4. Then `SONG=song.m4a bash ../kit/mp4.sh OUT 60 film.mp4`.
5. The rock is the Grand Teton's measured shape (10 m data), 1.38 times steeper, neighbours lowered; fine ribs added by formula. The Greek Olympus' public heights are too coarse and its top is flat.
6. The storm sits 3.66 degrees east and 2.58 degrees north of its real place, so that its eye lies over the summit.
7. Clock: line of air 0.0, dive 2.5, into the cloud 4.4, out 4.95, lightning on the face 5.20, moon reaches the summit 7.05 to 8.35, still from 8.8.
8. Weak: 0.4 s in the cloud has little structure; the mountain's foot reaches 58 % of the height (brief says dark from 42 %); snow patches have hard edges; spindrift a little combed.
9. Weak: the wide version has a framing in the code (summit at 66 % / 30 %) but was never rendered or looked at.
