# FXHOLO, night to Jan 2: answers as real 3D light

Branch `night-0102-fxholo`, all pushed, works by itself. The final join of 3:02 AM holds it only up to `9b00b5f8`; the newer commits (house and roof, whole phone screen when taken apart, shapes saved for offline) merge into `9d40aee4` without a conflict, and words, kinds, ways, daily, hard, rise and answers are all green there. Every shape turns by finger and by words: "turn it", "take it apart", "zoom in", "the next one", "back", "what does the ... do", "close it".

## What he can now do (say it)
| Say | Gets |
|---|---|
| "where is France", "show me Tokyo", "how far is it from Lisbon to Tokyo" | the Earth turns, flies there, pins it; 247 countries and 1,329 cities, offline too |
| "how does my strategy work", then "next" | his LIT setup in 8 steps of candles, always marked "an example". Also "what is a fair value gap", "what is an order block", "what is a liquidity sweep" |
| "show me a house", "show me a roof", "how does a gutter work", "what is flashing" | 18 parts with a plain sentence each, good for showing somebody |
| "how does an engine / a jet / a watch / a rocket / a phone work", "show me an atom" | runs, and comes apart with names |
| "show me the heart / lungs / skeleton / brain / eye", "where is the liver" | real scanned shapes (BodyParts3D), the heart opened |
| "show me caffeine / DNA / a water molecule" | lit balls and sticks, 81 molecules |
| "show me Saturn", "the solar system", "what is a black hole" | planets, the system, a black hole |
| "who is ..." | the face from Wikipedia forms out of light (needs the net) |
| "how are my accounts", "how much did I lose", "how did LIT do", "how much can I lose today", "my week" | solid bars; the big number is now the one in the sentence, bars have one scale, the MFFU deadline is in the week |
On a phone, taken apart = the whole screen; "back to the words" brings the answer back.

## Wire (lines for files that are not mine)
- `tools/jarvis_deep/face/build.py`: the Claude-app copy must bundle the lazy `import()`s of `jarvis-holo3d.js`, `holo3d/things.js`, `visuals-light.js`, and put `heart.bin`, `brain.bin`, `body.bin` inside. Without it that copy shows the older drawn pictures.
- `jarvis-edge.js` `SIGN`: the new kinds show the bars icon. `Object.assign(SIGN, { earth: SIGN.place, route: SIGN.place, planet: SIGN.place, solar: SIGN.place, portrait: SIGN.person, road: SIGN.steps, setup: SIGN.line });`
- `sw.js`: nothing. The page saves the shape files itself 25 s after opening (`jarvis/visuals-keep.js`, about 1.7 MB, once).
- BRAIN: "how did LIT do in the last three months" answers with the 50K balance; "how much can I lose today" does not say the daily loss limit; "what's on my list" answers the shopping list.
- STATE.md: one line from the lead please (the brief keeps it shut for me).

## Decided alone
"show me a house" is the hologram, "show me the house" still opens the page. The setup lesson is never drawn from his trades. Charts rise by themselves on a computer only. "close it" says nothing beside a trade picture. One Wikipedia request with the public name only. Lungs and the right temporal lobe are rebuilt or mirrored where the scan had holes (written in the licences).

## Files
New: `renaissance/jarvis-holo3d.js`, `renaissance/holo3d/*` (21), `renaissance/jarvis-rich-light.js`, `jarvis/{visuals-light,visuals-keep,places,molecules,space,atoms,house}.js`, `tools/make_holo_{body,molecules,places}.py`, 5 tests. Changed: `jarvis-holo.js`, `jarvis-holo-{kinds,solid}.js`, `jarvis-rich.{js,css}`, `visuals.js`, `visuals-{answer,holo}.js`, `docs/ASSETS_LICENSES.md`.

## Tests
`test_n0102_holo_words.mjs` 313/313, `_places` 869/869, `_molecules` 2703/2703, `_light.cjs` kinds 76/76, ways 21/21, daily 18/18, hard 8/8 (no WebGL, lost graphics, interrupted, twice at once, offline, after a reload), `_rise.cjs` 28/28, `test_n0101_holo_shapes` 31/31, `_answers` 39/39, `test_jarvis_picture` 50/50, `test_p0101_screen_page` 55/55, `test_jarvis_october` 56/56 and phone 54/54, no gold 9/9, no Greek theme passes.
Red, not mine: `test_jarvis_visuals.mjs` 398/401 (the same 3 fail on the untouched base: brain yesterday, AI brain grade, last session's candles); `test_jarvis_holo.cjs` "a notice" is red now and then (3 of 5 runs on the untouched base too).

## Only his phone can show
60 frames a second and the real graphics chip, a real Wikipedia face, his voice. Here everything ran on a software renderer.
