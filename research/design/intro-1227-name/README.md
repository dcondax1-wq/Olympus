# The name in the opening film (12-27)

Owner: "make the intro better so it shows like Olympus's name instead of just where the mountain doesn't have anything on it."

What happens: second 5.8 crystals stream in from the upper left and build OLYMPUS letter by letter behind the summit (the M stands on the peak's
line, the rock is in front of it); 7.2-8.2 the sunrise runs down the letters, then down the mountain; 9.2-10.0 the wind turns them to powder.
The last picture (611) is unchanged, so Home still takes over on the same pixels.

- `sdf.py`: the word as a distance picture (Inter Display Medium, tracking 0.10): `python3 sdf.py InterDisplay-Medium.otf 0.10 inter5.sdf`
- `name.cpp`: adds the letters to the finished film pictures (same camera as intro.cpp; needs peak.h and the mountain data of branch
  night-1226-intro1, `../peak/peak.h`): `g++ -std=c++17 -Ofast -march=native -fopenmp -o name name.cpp`
- `full.sh phone|wide`: pictures 340-611 (about 4 and 11 minutes on 4 cores); `enc.sh phone hevc`, `w2.sh` (Mac, HEVC), `h2.sh phone 21M null`,
  `h2.sh wide 23M scale=2880:1800:flags=lanczos` (H.264); the copy for phones that refuse video: `tools/films/still_copy.py FILM OUT 4.6 5.6 720|1280 27 50`
