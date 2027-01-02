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

**Wire:** nothing by hand. APPMAKE, APPMIND and FXSTAGE (as pushed at about 1:45) are merged into this branch and work together; `face/build.py` bundles all of it. Land the four branches together: without APPMAKE's
`make/index.js` a making sentence only gets an ordinary answer.
- FXSTAGE, small fault, worked around here: a second `start()` on one scene can be ended by the old canvas's late `webglcontextlost`. Their fix: ignore it when `e.target !== cv`.

**Changed files:** `tools/jarvis_deep/{deep.js,page.html,SEAM.md}`, `make/view.js`, `face/{workshop,scene,chimes,room,sheet,maker-pretend}.js`, `face/work.css`, `face/build.py`, `tests/test_n0102_appface_{work,real}.cjs`.

**Tests**
| Suite | Result |
|---|---|
| `tests/test_n0102_appface_work.cjs` (new: phone 402x874 and computer 1440x900, real browser) | 99 of 99 |
| `tests/test_n0102_appface_real.cjs` (new: the real maker and mind, pretend Claude; website, plan, slides, game, invoice, letter) | 45 of 45 |
| `tests/test_p0101_appface_page.cjs` | 70 of 70 |
| `tests/test_p0101_appface_answer.cjs` | 55 of 55 |
| `tests/test_jarvis_deep.py` | 44 of 44 |
| no gold, no Greek theme | 3 of 3 |

Covered: stopped halfway, line broken at the plan and in the middle, two orders at once, nonsense, no network, reload, a hostile page (reaches nothing, cannot touch the page around it).

**Decided myself:** the page shows at the first words, not at the first finished part. A stopped change goes back to the version before. A second order waits behind the first.

**Found and fixed on the way:** on a slow machine the finished page could stay covered (a black window); it is now open after 3 seconds at the latest. Stop slipped away under the finger while the line was redrawn.

**Not proven here:** no real Claude wrote anything: how good the pages are and how long a making takes, only his app can show. The same for the speed of the glass scene and the sounds on his phone, whether the Claude app
lets him save a file (if not, it copies the page and says so), and coming back to the open thing after a reload (only the empty case is tested).
