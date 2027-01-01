# SCREEN, night of 01-01 (branch `night-0101-screen`)

## What he can do now
- Open JARVIS: the reactor is there in the first half second (a still picture of our own 3D core), then the live one takes over in place.
- Say **"what is a stop loss"**: the question alone, then one short line and More. The command room steps back and stays lit behind it.
- On a computer: eight screens, each one icon, one number, one picture. Name on hover or tap. All words back: Settings, "Few words on the screen".
- Say **"calm view"** at night: it is dark and draws nothing while the engine starts.
- The core: light on the inside of the rings, depth in the dark parts, no beat, no shake, no flicker. The ring's plates fill up with the steps of a job.
- Old bug fixed: the reactor went blank for one frame when the page changed its picture quality (old: 2 of 3 changes; now 0 of 3).

## Numbers (same counter and machine for both; this machine has NO graphics chip)
| | Before | Now |
|---|---|---|
| Words at rest, phone / 1440 wide (wall numbers not counted) | 13 / 39 | 13 / 11 |
| Words in 4 answers before More | not counted with this test | all under 15 |
| Reactor picture loaded / 3D on, phone | none / 1.5 s | 0.2 to 0.3 s / 1.4 to 1.5 s |
| Engine ready: first, second, third visit | 9.6, 4.9, 2.1 s | 8.6, 2.5, 1.6 s |
| Frames a second, phone thinking (2 runs) | 19.0, 22.9 | 20.2, 22.2 |
| Frames a second, 1440 thinking | 10.3, 11.3 | 10.9 |
| Night view, pictures drawn in 14 s while the engine starts | 13 | 2 at most |
| Files on a first open (limit 270) | 268 | 269 |

60 frames a second is NOT shown here: software drawing cannot reach it. What is shown: the new look costs no more than the old one.

## Wire (files I do not own)
- `sw.js` offline list: add `renaissance/jarvis-walls.js?v=1`, `renaissance/jarvis-reactor-sky.js?v=1`, `renaissance/jarvis-reactor-still.webp`; `reactor-scene.js` is no longer loaded by the page (the reactor test still reads it, keep the file).
- Raise `?v=`: `jarvis-reactor.js`, `jarvis-reactor.css`, `jarvis-few.js`, `jarvis-home.js`, `os/phone.js` (in `more.html`), `core-visual.js` (in `jarvis-reactor.js`).
- `olympus/render.js:368` (nobody's): the quality governor resizes after a draw and empties the canvas. Other 3D pages can blink the same way; redraw after `size(false)` there.
- `jarvis-voice.js:52` (VOICE): "No voice here yet." stays over an answer where the browser has no voice: 4 words.
- `tests/run_jarvis.sh`: add `node tests/test_n0101_screen_page.cjs` (about 30 s).

## Changed files
`renaissance/`: more.html, jarvis-reactor.js, jarvis-reactor.css, jarvis-few.js, jarvis-home.js, os/phone.js; new: jarvis-reactor-sky.js, jarvis-walls.js, jarvis-reactor-still.webp. `jarvis/core-visual.js`. `tools/films/jarvis_first/` (makes the still). `tests/test_jarvis_reactor.cjs` (one check added, one now turns few words off first), new `tests/test_n0101_screen_page.cjs`.

## Tests
- Green: n0101_screen 14/14, reactor 43/43, look 61/61, few_words 31/31, page 47/47, holo 45/45, parts 42/42, tiles 11/11, first_seconds 9/9, short 14/14, notes 12/12, pocket_page 11/11, pocket_offline 4/4, monitor_draw 680/680, no_gold 9/9, no Greek theme, theme switch, small_phone (was red: "Talk" 37 px wide, now 44).
- Red before too (same checks in the old copy): w26_start_by 19/23, w26_j_cap 20/21, pocket_speed 13/14 (six questions; once green in the old copy), news_page and w26_j-room_page (click timeouts), phone_budget (jarvis/index.html), core_mind (6 here; the old copy was red too, but not on exactly the same checks). jarvis_visuals 398/401 is on the known list.
- Not mine by reading, not proven in the old copy: jarvis_talk 348/351 (wording of three spoken answers: "morning jarvis", "Hey Jarvis, you up?", "stop order and a limit order"; no file of mine writes them). core_live 20/21 twice, then green alone: one 44 px check on a list that was closing.
- NOT run: sw_pages, fast_tabs, no_old_nav and the browser half of phone_budget (no Playwright for Python here).

## Only a real device can show
60 frames a second and heat on the iPhone; the still-to-live handover on Safari; the walls' angle on a real wide screen.
