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

## Wire
1. **BRAIN, two next questions at no extra cost:** `git apply docs/os/brief/day-0101p/screen-next.patch` (5 lines in `jarvis/agent.js`; fits day-0101p-all 84a3348b3). Without it the two buttons come from the answer's headings.
2. **`?v=` up:** in `renaissance/more.html` jarvis-few.js, jarvis-ask.js, jarvis-home.js, jarvis-october.js, jarvis-october.css, jarvis-reactor.css; in `renaissance/jarvis-home.js` jarvis-picture.js. New files start at `?v=1`. `sw.js` and `build_web_dashboard.py` name none of them, nothing to add.
3. **`tests/test_no_greek_theme.py`:** the line for `rich.css` and `jarvis-rich.css` is already on day-0101p-all. On my branch alone this test is red for that reason only.
4. **MAKE:** `JOCT.made(id, title)`, `JOCT.unmade(id)`, event `jarvis:unmade`. What an answer may carry: `RICH.md`.
5. **PHONE's page test** stops on the joined code at "open my planner": the page now really opens (DASH). The test is old there, not the page.

## Files
New: `jarvis/rich/{parse,tex,code,draw,paint,index}.js`, `rich.css`, `renaissance/jarvis-rich.{js,css}`, `tests/test_p0101_screen_{parse.mjs,page.cjs}`, `RICH.md`, `screen-next.patch`. Changed: `more.html`, `jarvis-{few,ask,home,picture,october}.js`, `jarvis-{october,reactor}.css`.

## Tests
- Final code: October computer 56/56, October phone 54/54, few words 32/32, my page 45/45, my reader 22/22, holo 46/46, no gold 9/9.
- On day-0101p-all 84a3348b3 + my branch + the patch: my page 45/45, few words 32/32, BRAIN page 58/58, front 120/120, hands 38/38, no gold and no Greek theme green.
- One step before the last two small fixes: look 61/61, reactor 43/43, page 77/77, agent live 10/10, breakers 115/115.
- Talk 348/351 while other suites ran (three timer lines, "no answer in 4 s"); that part alone 52/52. The old code had another single red there (350/351).
- Red with and without my work: `test_live_page.cjs` (line open, a time limit), `test_n0101_hurts.cjs` (never finishes here), LIVE's own page test (microphone, same on LIVE's branch).

## Only his devices can show
60 frames a second (this machine has no graphics card: phone size 16.7 ms in the middle, 50 ms at the slow end; computer size 83 ms), his finger against the self-scrolling on the iPhone, a real AI's markdown, the light that follows a real voice.

## Did not work
- Pictures come only from Wikipedia's own preview of a page that is a source; the outside address was never reached from here, only a pretend one.
- An answer from before today's visit comes back as plain words, its shape is kept only while the page is open.

**Next I would build:** keep the shape of old answers, and "show me that as a chart" on any answer.
