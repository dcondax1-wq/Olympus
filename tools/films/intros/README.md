# Five dashboard intros (previews, wired nowhere)

Same free renderer family as `../ascent` (ISPC + C++ + Python, no paid tool, no GPU). Each film is its own world and material.

| file | world | idea | real data |
|---|---|---|---|
| `trading.py` + `pins.ispc` | black glass pins | a light runs a session through the field; from above, the path is the chart | the shape of one real NQ cash session, 78 five-minute bars, scaled (no price, no date) |
| `data.py` (points only) | a storm of light | every point finds its place: one thread per session | traded volume by time of day, up to 120 real NQ sessions, scaled |
| `jarvis.py` + `gyro.ispc` | machined rings, glass core | six rings lock one by one, the core wakes | none |
| `planner.py` + `dawn.ispc` | a night planet | first light; 24 hour marks come on along the horizon | none (the planet is made up) |
| `week.py` + `week.ispc` | seven glass columns on black water | a wave of light runs through the week; it ends, without a fade, on the Personal page's own picture | none (the page pours his real levels in live) |
| `street.py` + `street.ispc` | a hill street of small shops after rain | one shop opens, the whole street lights, it settles to the one that is next | none |
| `money.py` + `coin.ispc` | a struck coin | it turns once, stands, one light crosses the engraving | none |

1. `bash build.sh` (first time it also runs `../ascent/setup.sh`), then `export OUT=/some/scratch/folder`.
2. `bash look.sh 270 586 12 trading money` = contact sheets in seconds (`T="0.3 1.0 ..."` picks the times).
3. `bash draft.sh money 432 940 30 6 _d` = small moving draft; `python3 motion.py $OUT/money_d.mkv` lists frames that jump.
4. `bash master.sh money 28` = 1080x2348, 60 fps, H.264 under 5 MB + poster, into `research/design/team-1225/intros/`.

`bash week.sh` = the Personal page's glass, its light (colour + alpha) and the 8 s loop, into `renaissance/assets/hs-personal-*`. The camera numbers in
`week.py` are repeated in `personal.js` glass(): change both. A loop needs a fixed noise seed, or the seam shows as a flicker.

Lessons: lamps at infinity flash a whole flat mirror at once, so give them a place (`coin.ispc` env); a camera that swings round needs its
angle unwrapped or it goes the long way; bloom is a share of the picture size, so judge it at full size; near points must fade before the lens.

Home screens: `OUT=/scratch bash jarvis_loop.sh 24` (about 6 min on 4 CPUs) renders the JARVIS hero: a 10 s loop that starts and ends on the film's last picture,
every frame twice (at rest on top, fully lit below); `renaissance/jarvis-rings.js` mixes the two live, so a voice moves real light.
`street.py` does not fade out: its last picture is the top of the Agency page. `street_hero.py still|loop|glow <assets>` makes that page's own
files from the same frame (the still, an 8 s loop that starts where the film ends, and the light of each other window cut out of real
renders so the page can switch them on one by one). `bash build.sh street` first.
`hs_trading.py` + `hs_trading.sh`: the Trading home screen's hero from the film's last camera, without the path (still, all-lit gaps, 8 s loop); the page draws the real session on it.
Home screens: `OUT=/scratch bash jarvis_loop.sh 24` (about 6 min on 4 CPUs) renders the JARVIS hero: a 10 s loop that starts and ends on the film's last picture,
every frame twice (at rest on top, fully lit below); `renaissance/jarvis-rings.js` mixes the two live, so a voice moves real light.
