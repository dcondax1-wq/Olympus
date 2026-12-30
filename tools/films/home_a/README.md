# Home "Summit": how its pictures are made (since 2026-12-27)
- **Film** "Sixteen million" (owner's pick): renderer + parts on branch `night-1226-intro1`, `research/design/intro-1226/double/` (`intro.cpp`, `master/phone-0..8.mkv` 1206 wide,
  `master/wide-0..8.mkv` 3840x2400, 612 pictures at 60 a second, 10.2 s). Song piece = 11.72 to 21.92 s of the song. The site plays four files: tall and wide, each as H.264 and as 10-bit HEVC
  (`olympus-intro*.mp4`, picked in `renaissance/forge.js`).
- **Hero loop** (`renaissance/assets/hs-home-peak.mp4`, `-wide.mp4` + `.webp`): the film's own last shot going on: `intro.cpp` pictures 611 to 1210 (tall: the top 2148 rows), then `mkloop.py` blends the last 45 into the
  first ones so the wind closes on itself. The still is picture 611, so film and Home meet without a step.
- **Mountain** = the measured shape of the Matterhorn (open swissALTI3D heights, `research/design/intro-1226/peak/get.py`); rock, snow and light are drawn by `peak.h`, no photo is used.
  Source: Federal Office of Topography swisstopo. This credit belongs in our documents, never on the film (the owner wants no words on films).

# Before 2026-12-27 (the pink film's Home, kept for the tiles below)
- **Hero loop** (`renaissance/assets/hs-home-a.mp4` + `.webp`): `loop_home.sh W H 60 spp name` renders the last picture of the pink film as an 8 s loop that closes on itself
  (rings whole turns, snow whole lives, sky and camera on a sine). It needs the film's renderer from branch `night-1225-film` (`tools/films/ascent`): copy
  `loop_home.py`, `loop_home.sh`, `mount_loop.ispc`, `seam.py` in there, build `mount_loop.ispc` to `libmount_loop.so` the way its build script builds the others.
  `seam.py` measures the step last frame -> first frame against its neighbours. Encode as ONE keyframe group (H.264, 480 frames): more keyframes show as small pops.
- **Tiles** Trading, Data, JARVIS, Planner, Money: `tiles.sh area t0 dur loopsec crop width`, a calm slice of the area's own film, there and back on a cosine.
- **Personal** = its page's own loop (`hs-personal-full.mp4`, lane h-personal), cropped. **Agency** = a slow push in and out of its first street picture with the lit shop (`hs-agency-street.webp`, first version on branch night-1225-h-agency; the later one is dark until windows are lit, too empty at 170 px).

## The two newer Home pictures (Chart, Obsidian)

`two_tiles.cpp` is a small ray tracer: one file, no assets. `two_tiles.sh chart 48` and `two_tiles.sh obsidian 36` render 91 pictures, mirror them to a six-second loop
and write `renaissance/assets/hs-home-a-<id>.mp4` (600 x 666, 30 fps) and `.webp`. Limits (`tests/test_home_a.py`): still under 80 KB, loop under 800 KB.
A quick look at one picture: `./two_tiles obsidian OUT 180 8 45 45`. After a new render raise `PIC` in `renaissance/home-a.js`, or phones keep the old picture.
