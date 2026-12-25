# Home-screen wave 12-25: preview

- `sheet-home.webp`: Home before, then A, B and C. `sheet-1.webp`, `sheet-2.webp`: every other page before / after. `sheet-light.webp`: light mode.
- `before/`, `after/`: single pictures, 402 x 874 at 2x, dark and light.
- `clips/`: one recording per page, about 9.5 s: the end of the film, the page, a finger using the new feature, a scroll. Personal has no film.
  Agency's clip still opens with its OLD intro (the new film is `../h-agency/street.mp4`, not wired in).
- Recorded in a test browser at 25 frames a second without a graphics card: a real phone is smoother. Not checked on a real iPhone.
- Make them again: `node tools/hs_shots.cjs --web tools/web_public --out DIR --pages trading,... --live --film --scale 1`.
