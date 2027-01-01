# SCREEN: how an answer looks inside the October 7 screen (Fri 2027-01-01, branch `day-0101p-screen`)

| He says | What he sees |
|---|---|
| "how do tides work" (AI key in) | the words stream in on dark glass under the globe: first sentence big, headings, lists, a table, a drawing, sources as chips, which brain, two next questions. It scrolls by itself at reading speed; his finger takes over, the round arrow goes on |
| "who wrote Hamlet" | one plain line low on the screen, the big globe stays |
| "why is the sky blue" (no key) | the whole answer. Before: "Because air scatters blue light far more than red..." |
| "solve x^2 - 5x + 6 = 0", "write me a page with a button" | real maths; code in colour with Copy, and Run in a closed box without network |
| "open Spotify", "call K1 TRX9", "open my money page" | the button stands there at once (EXAM's hurt number 1) |
| a question that waits for his Yes | all of it, never half (GUARD) |

On a computer a wide button opens the answer over the whole middle. At rest the October picture is unchanged.

**The lead's five notes (read at 2:29 PM), done:**
- Ask box: 928 to 1288 px on a computer (1280 to 1728 wide), 238 px on the phone, the moment he clicks or types. Sent, emptied or left = the buttons are back. A mode click moves nothing. Kill never slips away under a slow press.
- What he can tap is a real button of 48 px, the first one filled: apps, Messages, calls, mail, yes and no.
- "..." then Settings lands right under the head (84 px), also while the page is still loading.
- 44 px for every finger on the phone, the picture unchanged (to-do fields 2 px taller; at Display Zoom 55 px).
- "Your planner, on this computer". One answer at a time: four phone orders after a long answer, each took its place.

## Wire
1. **`?v=` up:** in `renaissance/more.html` jarvis-few.js, jarvis-ask.js, jarvis-home.js, jarvis-october.js, jarvis-october.css, jarvis-october-phone.css, jarvis-reactor.css; in `jarvis-home.js` jarvis-picture.js and jarvis-screens.js; in `jarvis-picture.js` visuals-answer.js. New files start at `?v=1`.
2. **`jarvis/thread-day.js:41,52` and `renaissance/intel/mind.js:120`** still say "on this phone" on a computer. Not my files. The word: `typeof matchMedia === 'function' && !matchMedia('(max-width: 899px), (pointer: coarse)').matches ? 'computer' : 'phone'`.
3. **`tests/test_small_phone.cjs`**, last red ("Non-Farm Payrolls lies on ..."): a false alarm, the news list scrolls and is cut there (seen in a picture). After `const fs = ..., say = ...` leave out what its scrolling list hides: `for (let q = e.parentElement; q && q !== document.body; q = q.parentElement) if (/auto|scroll/.test(getComputedStyle(q).overflowY)) { const r = q.getBoundingClientRect(); for (let i = Q.length; i--;) if (Q[i].bottom <= r.top || Q[i].top >= r.bottom) Q.splice(i, 1); }` Run with that line: all good, 18 of 18.
4. **fd0b60533** showed "what can you do" in full and broke `test_few_words.cjs`. Short again; jokes, stories and songs stay whole.

## Files
New: `jarvis/rich/{parse,tex,code,draw,paint,index}.js`, `rich.css`, `renaissance/jarvis-rich.{js,css}`, `tests/test_p0101_screen_{parse.mjs,page.cjs}`, `RICH.md`, `screen-next.patch`. Changed: `more.html`, `jarvis-{few,ask,home,picture,october}.js`, `jarvis-{october,reactor}.css`.

## Tests
On day-0101p-all (merged 2:57 PM) + this branch: October computer 56/56, October phone 54/54, my page 55/55, few words 32/32, look 61/61, no gold 9/9, no Greek theme green. One step before: reactor 43/43, my reader 22/22.
- Red, not solved: `test_jarvis_page.cjs` stops in its room part, waiting for the "Keep talking, no taps" button under the line (it was 77/77 before the other teams' work came in). Likely cause: a tap on the microphone now starts the live talk, and `jarvis-talk.js:27` hides that button while it is on; the October checks got a patch for the same change, this test did not.
- `test_jarvis_holo.cjs` 45/46 beside other suites ("a notice: one line at the edge"), 46/46 alone before the merge; on the merged code 45/46 with one other suite beside it, not yet seen green there.
- Red with and without my work at 2:27 PM: `test_live_page.cjs` (a time limit), `test_n0101_hurts.cjs` (never finishes here).

## Only his devices can show
60 frames a second (this machine has no graphics card: phone size 16.7 ms in the middle, 50 ms at the slow end; computer size 83 ms), his finger against the self-scrolling on the iPhone, a real AI's markdown, the light that follows a real voice.

## Did not work
- Pictures come only from Wikipedia's own preview of a page that is a source; the outside address was never reached from here, only a pretend one.
- An answer from before today's visit comes back as plain words, its shape is kept only while the page is open.

**Next I would build:** keep the shape of old answers, and "show me that as a chart" on any answer.
