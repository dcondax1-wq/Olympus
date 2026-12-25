# Worlds: the loops behind home-b.html

Each world is the last picture of its tab film, kept alive: no fade to black, no end title, and a move that starts and ends in the same place.

    ./loop.sh trading 240 14        # name, frames, samples per pixel, [kbit/s] -> renaissance/assets/hs-world-trading.mp4 + .webp
    ./enc.sh trading                # encode again from the kept master (OUT/w_trading/all.mkv)
    python3 worlds.py trading still ...   # one picture; see the usage line in worlds.py

- `OUT` = scratch folder for the masters. 1080 x 2348, 8 s; JARVIS 60 fps, the rest 30.
- Scenes come from `../intros` (build it first, see its README).
- Only **Trading** is used by home-b today: its page draws the candles live, so there was no picture to share. Every other world shows the same
  file as the page behind it (`PICS` in `renaissance/home-b.js`). The other scenes here still render, if a full-height loop is ever wanted
  (`today` needs `ASCENT`, `agency` needs `STREET` when they are not in this folder's neighbours).
- One key frame per loop. A second one makes a small jump in the middle; the loop point itself is no larger than normal movement.
- Trading's master was brightened before the last encode (`colorlevels` rimax/gimax/bimax 0.80, still and loop alike).
