# FXSTAGE: the film (night to Jan 2, branch night-0102-fxstage)

## What he can do now
- **"Jarvis, wake up"** (also "come online", "boot up", "rise and shine"): the reactor builds itself, then every panel comes on one by one from its side with a small tone, and one true line ("Good morning, sir. Online and ready."). "Wake me up at seven" stays a question.
- **"Make me a website for ..."**, a business plan, a trip, a pitch deck (with STUDIO and PAPERS joined; slides come as a fan, the rest as a page): the core makes room, each finished part flies out of it as a glass plate with its real name, locks into a turning model, and the model lies down into the real page. Hide, Escape or a new question give the screen back at once.
- **Any longer question**: each real step lights a part of a ring round the globe; on the computer the last three stand under it in words.
- **"Jarvis, take over the screen"** while a job runs: its own steps as a tower of glass floors, lit when truly done. Gone at once when the job needs his yes, stops or breaks. A running job also lights the ring.
- **When somebody speaks**: low tones move the bottom of the globe, high ones the top, all the way round, from the real sound. Never opens the microphone for it.
- **Sounds**: begin, each part from its side (climbing notes), done, fold, a low hum while he builds. Silent while the microphone is open, a third as loud while he speaks.
- Faults fixed: letters stretched up to 5 times and plates over the command bar while the page lands (both in the drawn version for machines without a strong graphics chip; the bar in both), white flash on a website, "resting" while still working, hard edge across computer answers, job plan hidden under the side panels on the computer.

## Wire (lead)
1. Small gap, not mine: "make me a website for X" typed in the first seconds, before the page's engine is loaded (`JARVIS_SMART.plus`), writes a sales TEXT (act.js draft). Once it is loaded all six wordings I tried go to the maker, and with STUDIO joined to the studio. Best: the page holds such a sentence until `plus` is there. (My push 9ab5c644 called this a general fault. That was wrong: my test server had not loaded the engine.)
2. Offline list / sw.js: `renaissance/jarvis-build.js?v=1`, `renaissance/jarvis-build.css?v=1` (loaded the first time something is built).
3. New `?v=`: `renaissance/jarvis-{reactor.css,reactor.js,october.css,october-phone.css,voice.js,scenes.js}`, `renaissance/reactor-scene.js`, `jarvis/say.js`, `jarvis/voice-sounds.js`.
4. `jarvis/voice-mode1.js`, in `sound(pcm, r)` after the line ending `rms = Math.sqrt(s / pcm.length);` (tried: an 800 Hz tone lands in band 11 of 24):
   `if (Q.phase !== 'speaking') safe(() => { if (win.JBANDS) win.dispatchEvent(new CustomEvent('jarvis:bands', { detail: { bands: win.JBANDS(pcm, r) } })); });`
5. STUDIO calls `JBUILD` already and needs no change: its layer (`.jst`) waits unseen until the model lies on `.ar`. APPFACE bundles `mountBuild` already: its workshop test passes with this version (99 of 99, joined in a scratch copy).
6. Small, PAPERS' file: `studio/kinds/logo.js` still says "colour" in a part name and two lines he can read.

## Files
New: `renaissance/jarvis-build.{js,css}`, `tests/test_jarvis_build.cjs`. Changed: the files under 3. No `jarvis-orbit` file: the ring lives in `reactor-scene.js`, so no extra GL context. In all: sky, core, and the build scene only while it runs (20 builds in a row give every context back). FXHOLO's 3D layer is dropped when a build starts.

## Tests
`test_jarvis_build.cjs` 76 of 76 (scene 23, computer 24, phone 23, sound 6). october 57/57, october_phone 54/54 (two to-do checks fail now and then on a busy machine, on the old code too), reactor 43/43, look 61/61, holo 46/46, site60 464, say 28/28, say_heard 5/5, w26_j_voice 98, catalog/test_screen 18/18, no_gold / no_greek / theme_switch 3/3. Catalog test_voice J162 and J163 fail; J162 fails the same on the old code, J163 stopped at the time limit there and is not compared.
The October 7 screen at rest was compared by eye with pictures from before the night, both sizes: the same.

Used on trial join 2 with this branch on top, both sizes: website, deck, business plan, trip, tracker, game, logo; a question halfway; two orders at once; nonsense; offline; 12 requests in a row on the phone size. No page error, no layer or light engine left over. Memory does not grow with films: the page alone goes to 98 MB in 40 seconds on this branch and to 107 MB with every team joined (knowledge loaded while it is quiet).

Lead's last two points: (1) "where is Tokyo" ends with Tokyo in the middle, a pin, rings and its name, Yokohama and Osaka beside it; seen at 32 and 41 seconds on a machine without a graphics chip. The picture with empty ocean is the flight still under way (it was the same at 13 seconds). Nothing changed in FXHOLO's files. (2) The cut-off line after "wake up" was the preview of his words, left standing in the command bar: it is no longer in the bar and goes when the words are heard.

## Only his devices can show
60 frames a second on the iPhone (no graphics chip here: about 7 a second, script 0.5 to 3 ms a frame), how the sounds feel on his speakers, his real voice in the globe.

## Decided alone
The job tower never comes by itself, because his Stop and his Yes live on the job's own screen. The phone's system voice has no pitch to read, so the old quiet line stays there.
