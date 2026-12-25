# Home A "Summit": how its pictures are made
- **Hero loop** (`renaissance/assets/hs-home-a.mp4` + `.webp`): `loop_home.sh W H 60 spp name` renders the last picture of the pink film as an 8 s loop that closes on itself
  (rings whole turns, snow whole lives, sky and camera on a sine). It needs the film's renderer from branch `night-1225-film` (`tools/films/ascent`): copy
  `loop_home.py`, `loop_home.sh`, `mount_loop.ispc`, `seam.py` in there, build `mount_loop.ispc` to `libmount_loop.so` the way its build script builds the others.
  `seam.py` measures the step last frame -> first frame against its neighbours. Encode as ONE keyframe group (H.264, 480 frames): more keyframes show as small pops.
- **Tiles** Trading, Data, JARVIS, Planner, Money: `tiles.sh area t0 dur loopsec crop width`, a calm slice of the area's own film, there and back on a cosine.
- **Personal** = its page's own loop (`hs-personal-full.mp4`, lane h-personal), cropped. **Agency** = a slow push in and out of its first street picture with the lit shop (`hs-agency-street.webp`, first version on branch night-1225-h-agency; the later one is dark until windows are lit, too empty at 170 px).
