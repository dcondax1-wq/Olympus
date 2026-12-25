# Worlds: the loops behind home-b.html

Each world is the last picture of its tab film, kept alive: no fade to black, no end title, and a move that starts and ends in the same place.

    ./loop.sh trading 240 14        # name, frames, samples per pixel, [kbit/s] -> renaissance/assets/hs-world-trading.mp4 + .webp
    ./enc.sh trading                # encode again from the kept master (OUT/w_trading/all.mkv)
    python3 worlds.py trading still ...   # one picture; see the usage line in worlds.py

- `OUT` = scratch folder for the masters. 1080 x 2348, 8 s; JARVIS 60 fps, the rest 30.
- Scenes come from `../intros` (build it first, see its README). Today is the pink summit from `../ascent` on branch `night-1225-film`:
  set `ASCENT` to that folder after building it.
- One key frame per loop. A second one makes a small jump in the middle; the loop point itself is no larger than normal movement.
- Personal is not rendered here: it is `hs-personal-loop.mp4` from the h-personal lane, moved down 210 px and faded to black at the bottom.
