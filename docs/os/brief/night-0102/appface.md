# APPFACE: he sees the thing being made (Claude-app JARVIS, night to 2027-01-02)

**What he can now do** (in the Claude app, phone and computer)
- "Make me a website for a roofing company in a rainy city": the workshop opens by itself. The planned parts stand as glass plates under the core, light up as they are done, lie down and become the real page;
  the rest grows word by word in the closed frame. On the screen: the step that really happens, "call 4 of 12", Stop.
- Ask something else while it is made: the answer comes, the making goes on. Close it: a small line "Making your website, 3 of 10" stays and opens it again.
- "phone view", "computer view", "full screen", "close it", "versions", "go to services": without a call. Buttons for the same.
- "Point at a part", tap it, say what should change: only that part. "Make it darker" = version 2 in the same place; Undo; every version opens again.
- Other looks (no call), Fill in what only he knows (phone, hours: no call), Save, Copy the code, Put online (through the mind's yes sheet), Go on when something broke halfway.
- Slides: back, next, "1 of 4", the words to say beside them, Present = full screen.
- "Show me everything I made": the shelf, each as a small picture of itself. Deleting asks first.

**Wire:** nothing by hand. APPMAKE, APPMIND and FXSTAGE (as pushed at about 2:00) are merged into this branch and work together; `face/build.py` bundles all of it. Land the four branches together: without APPMAKE's
`make/index.js` a making sentence only gets an ordinary answer.
- FXSTAGE, small fault, worked around here: a second `start()` on one scene can be ended by the old canvas's late `webglcontextlost`. Their fix: ignore it when `e.target !== cv`.

**Changed files:** `tools/jarvis_deep/{deep.js,page.html,SEAM.md}`, `make/view.js`, `face/{workshop,scene,chimes,room,sheet,maker-pretend}.js`, `face/{work,face}.css`, `face/build.py`, `tests/test_n0102_appface_{work,real}.cjs`.

**Tests**
| Suite | Result |
|---|---|
| `tests/test_n0102_appface_work.cjs` (new: phone 402x874 and computer 1440x900, real browser) | 99 of 99 |
| `tests/test_n0102_appface_real.cjs` (new: real maker and mind, pretend Claude; six kinds of things, a real reload, a cut, silent and refusing Claude) | 119 of 119 |
| `tests/test_p0101_appface_{page,answer}.cjs`, `tests/test_jarvis_deep.py`, no gold and no Greek theme | 70, 55, 44 and 3, all pass |

Covered: stopped halfway, line broken at the plan and in the middle, two orders at once, nonsense, no network, reload, a hostile page (reaches nothing, cannot touch the page around it).

**Decided myself:** the page shows at the first words, not at the first finished part. A stopped change goes back to the version before. A second order waits behind the first.

**Second round (after the lead's note of 1:44):**
- Reload: the open thing stands there again with its versions, also when the app emptied the tab (`data/users/<uid>/_made`, per screen size, for an hour). "make it darker" and "undo" still mean it. Cut in the middle: what was done stands there with "Go on".
- Broken, out of limit or refused: everything stays, one plain line, one button ("Go on", or "Try again" for a change). Nothing for 20 seconds: it says so with the seconds. Stop keeps what is there.
- Look: the shelf, the versions and the other looks show the real page small instead of colour boxes (a still picture, no script, no network; a game shows its colours). The plates wait for the first real part before they lie down.
- Fixed: on a computer the shelf ran off the screen; after looking at the shelf "make it darker" could have meant the oldest thing on it.
- For APPMAKE (told them): the same sentence within 10 seconds after a making that broke is swallowed by the double-tap guard in `hear()`.

**Not proven here:** no real Claude wrote anything: how good the pages are and how long a making takes, only his app can show. Also open: speed of the glass scene and the sounds on his phone, whether the small pictures draw on an iPhone
(if not, the colour cover stays), whether the Claude app lets him save a file (if not, it copies the page and says so).
