# The two newer Home pictures (Chart, Obsidian)

`two_tiles.cpp` is a small ray tracer: one file, no assets. `two_tiles.sh chart 48` and `two_tiles.sh obsidian 36` render 91 pictures, mirror them to a six-second loop
and write `renaissance/assets/hs-home-a-<id>.mp4` (600 x 666, 30 fps) and `.webp`. Limits (`tests/test_home_a.py`): still under 80 KB, loop under 800 KB.
A quick look at one picture: `./two_tiles obsidian OUT 180 8 45 45`. After a new render raise `PIC` in `renaissance/home-a.js`, or phones keep the old picture.
