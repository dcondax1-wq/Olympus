# DESIGN lane, night 12-30: JARVIS alive

Branch `night-1230-design`. Pictures: `docs/os/brief/night-1230/design/` (made-up data; left = before, right = after).

## What he can now do
- **Open JARVIS:** one line that matters, the reactor, one field, two quiet buttons. The eight parts are points of light until he taps "My numbers", or the globe. "Just JARVIS" folds them; it remembers.
- **Talk:** ticks round the globe follow his real voice level, the reactor leans to it. While JARVIS speaks they follow the sound. Red = warning. One ring = done.
- **Ask:** his question stands large, under it what JARVIS does by name, the newest in the light. No spinner.
- **See it in light:** an answer with numbers comes together out of the reactor as a hologram, with its source. Slow finger = turn, tap = the detail in words, flick = put aside.
- **Say:** "show me that again", "bring that back", "put that aside", "put them side by side", "turn it", "clear the screen".
- **Notices:** one line of light at the left edge. Tap = he says it and why. Swipe or Dismiss = gone for good, also after a restart.
- **Laptop:** his work left, the talk in the middle, the hologram right. **Phone sideways:** words left, light right. **iPhone text size** up to 150 % is followed.
- Shapes: path, line, bars, week, compare, split, gauge, steps, day, person or client card, a photo with what was found marked.

## Wire (exact lines, for the lead)
1. `renaissance/more.html`: line 25 `jarvis-reactor.css?v=6` -> `?v=7`; line 195 `jarvis-reactor.js?v=9` -> `?v=10`; line 197 `jarvis-home.js?v=21` -> `?v=22`. Without this his phone keeps the old files.
2. `sw.js`: add `renaissance/jarvis-holo.js?v=1` and `renaissance/jarvis-edge.js?v=1` beside `jarvis-reactor.js`, and raise the cache name.
3. MIND, a hologram: `dispatchEvent(new CustomEvent('jarvis:show', { detail: { kind, title, unit, data, from, beside } }))`, the kinds of `docs/JARVIS_FULL.md`, plus
   `card` `{ name, sub, rows: [[k, v]] }` and `photo` `{ src, marks: [{ x, y, w, h, label }] }` (0..1 of the picture; `src` only data:, blob: or our own site). Missing numbers = nothing is drawn.
   Sentences about the screen: `const t = window.JHOLO.hear(q); if (t) ...` gives his reply or null. The typed and spoken field of more.html already asks it first.
4. NOTICE: `jarvis:notice` `{ id, text, why, ask, level }` (`level: 'bad'` = red). Keep `id` the same for the same matter. Listen to `jarvis:notice:gone` `{ id }` and `jarvis:notice:heard` `{ id }`.
5. LIVE: `window.JTALK_SLOT`: `open()`, `words(you, he)`, `note(text)`, `eye(stream or null)`, `mute(on)`, `shut()`. Buttons to listen to: `#jtMute`, `#jtSee`, `#jtEnd`. Voice level: `jarvis:level` `{ in, out }` 0..1.
6. `renaissance/os/jarvis-plus.js` line 57 loads `today.js?v=2`, the others `?v=3`: make it `?v=3` (the module runs twice today).

## Tests
- New `tests/test_jarvis_holo.cjs` 45/45 (31 s): exact numbers, turn, tap, aside, back, side by side, sleep, notices, talk slot, 320 px, largest letters, laptop.
- Green: reactor 42/42 (one check now accepts the hologram in place of the flat pane), page 46/46, home 66/66, parts 42/42, tiles 11/11, screen 18/18, big 11/11, hello 4/4, brief (catalog) 4/4,
  j-room page 29/29, j-room 24/24, core live 21/21, figure 24/24, monitor pictures 680/680, hud 24/24, v-super 21/21, no gold 12/12 with `renaissance/more.html` in dark and light, architecture, theme switch, no Greek theme, no BLITZ, smoke 11/11.
- Red before me too, checked on the base commit: `test_jarvis_brief.mjs` 23/24 (a dated clock check), `test_w26_q_speed.py` 2 fails (`jarvis/now.js` builds a clock formatter per call; `today.js` twice, line 6 above).
- Red before me too: `test_jarvis_answers.py` 7/8. more.html answers 149 of 190 bank questions as the bank expects (78.4 %, it wants 95 %), the same 149 on the base commit; /jarvis/ 188 of 190.
  Many misses are old expected prices or a missing "Open" link, a few are real ("premarket high" finds nothing): for MIND.
- `catalog/test_hello.cjs` failed once with two other browser suites running, and passed 4/4 alone.

## Only his phone can show
- 60 fps on the iPhone 16 Pro. Here: about 2 ms of script a frame (median), under 1.5 ms of layout for a whole hologram, asleep when still. The graphics chip was not measured.
- The lean to his real voice, the iPhone keyboard over a hologram, and his own text size (tested with made-up levels and sizes).

## Left
- A question that sends no `jarvis:step` shows only the question while he thinks: every tool should send one.
- Numbers inside a hologram do not grow with the iPhone text size; the same words under it do.
- Without 3D graphics the small reactor's ring of words is too small to read.
