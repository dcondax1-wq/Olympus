# APPFACE: he sees the thing being made (Claude-app JARVIS, night to 2027-01-02)

**What he can now do** (in the Claude app, phone and computer)
- "Make me a website for a roofing company in a rainy city": the workshop opens by itself. The planned parts stand as glass plates under the core, the first one flies out, lies down and becomes the real page;
  the rest grows word by word in the closed frame. On the screen: the step that really happens, "call 4 of 12", Stop.
- Ask something else while it is made: the answer comes, the making goes on. Close it: a small line "Making your website, 3 of 10" stays and opens it again.
- "phone view", "computer view", "full screen", "close it", "versions", "go to services": without a call. Buttons for the same.
- "Point at a part", tap it, say what should change: only that part. "Make it darker" = version 2 in the same place; Undo; every version opens again.
- Other looks (no call), Fill in what only he knows (phone, hours: no call), Save, Copy the code, Put online (through the mind's yes sheet), Finish it when something broke halfway.
- Slides: back, next, "1 of 4", the words to say beside them, Present = full screen.
- "Show me everything I made": the shelf, each with a cover in its own colours. Deleting asks first.

**Wire**
- `mind/index.js` (APPMIND): `createMaker({ ..., measure: env.measure })`. Without it the maker cannot look at its finished pages. Told them at 1:25.
- `tools/jarvis_deep/make/index.js` (APPMAKE): on my branch this is still their stub. Land APPMAKE's with it, otherwise a making sentence gets an ordinary answer.
- `renaissance/jarvis-build.js` (FXSTAGE) is bundled by `face/build.py` by itself once it is no stub. Small fault there: `start()` twice on one scene is ended by the old canvas's late `webglcontextlost`;
  I mount a fresh scene instead. Their fix: ignore that event when `e.target !== cv`.

**Changed files:** `tools/jarvis_deep/{deep.js,page.html,SEAM.md}`, `make/view.js`, `face/{workshop,scene,chimes,room,sheet,maker-pretend}.js`, `face/work.css`, `face/build.py`, `tests/test_n0102_appface_work.cjs`.

**Tests**
| Suite | Result |
|---|---|
| `tests/test_n0102_appface_work.cjs` (new: phone 402x874 and computer 1440x900, real browser) | 99 of 99 |
| `tests/test_p0101_appface_page.cjs` | 70 of 70 |
| `tests/test_p0101_appface_answer.cjs` | 55 of 55 |
| `tests/test_jarvis_deep.py` | 44 of 44 |
| no gold, no Greek theme | 3 of 3 |

Covered: stopped halfway, line broken at the plan and in the middle, two orders at once, nonsense, no network, reload, a hostile page (reaches nothing, cannot touch the page around it).

**Decided myself:** the page shows at the first words, not at the first finished part. A stopped change goes back to the version before. A second order waits behind the first.

**Not proven here:** all of this ran with a pretend maker (`face/build.py OUT --pretend`), never with the real Claude. Only his phone can show the speed of the glass scene, the sound, and whether the Claude app lets him save
a file (if not, it copies the page and says so).
