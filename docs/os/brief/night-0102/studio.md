# STUDIO: a whole website from four words (branch `night-0102-studio`)

**What he can now do, in his words**
- "Build me a website": a finished 9 to 13 section page at once (name, menu, prices, calculator, questions, hours, form, phone bar), one line of what was assumed, one open question with a pick. Same for 76 trades (newest: water damage, home care, funeral home, trucking, music, blog): "make a website for a plumber / my mexican restaurant / mom's 60th birthday / my online course".
- Then just talk: "its called Sip", "make it darker", "tacos are 4 dollars", "add a photo booth for 200 a day", "he has been doing it for 30 years", "we close at 11", "take out the calculator", "put the menu first", "I don't like the blue", "the buy link is ...", "undo", "show me my websites", "save it" (one file that works offline).
- His own day stays his: "i have a dentist appointment tomorrow at 3", "add milk", "make it 5pm" never land on an open page (65 such sentences are in the test).
- On the page he can tap a part and say what it should be. Blanks (phone, address) are marked and never invented.

**Wire (for the lead)**
- Nothing to wire: `jarvis/extra/make.js` (ours) opens the studio and sets `window.JSTUDIO`; the old shops editor stands behind it. Workers and publisher need no change (`.js` and `.webp` under `jarvis/` are kept already).
- `docs/os/brief/night-0102/studioai-studio.patch` of STUDIOAI is **already in this branch: do not apply it again**.
- PAPERS, STUDIOAI, FXSTAGE, BRAIN, HANDS merged clean with this branch in a trial join (only new files meet).

**Files:** `jarvis/studio/{index,stage,store,shelf,assets}.js`, `studio/site/**` (talk: `read.js edit.js spoken.js color.js`; page: `build.js parts.js css.js code.js dress.js food.js`; what an owner says about the shop: `daily.js`; one file a trade in `packs/`, how-to in `packs/README.md`), `studio/img/**` (photos, plus three pool pictures computed here), `jarvis/extra/make.js`, rows in `docs/ASSETS_LICENSES.md`.

**Tests:** `test_n0102_studio.mjs` 3,261 ok, `test_n0102_studio.cjs` (browser) 36 ok, `test_n0101_site_edit.mjs` 125/125, `test_jarvis_site60.mjs` 390 ok. On the 3:55 AM trial join of all teams: studio both the same, `papers/test_kinds.mjs` 152, studio AI 94, `test_n0102_brain_make.mjs` 103, all green.
- **Expect red after the join:** `test_n0102_brain_make_page.cjs` (BRAIN) puts a pretend studio in the page; the real one wins, so its "Here it is" wording fails though the right things are made. Its "no page error" line sees `serviceWorker ... sandboxed`: that is the test browser's own `serviceWorkers: 'block'` inside our closed frame, not the page.

**In progress / next** (STATE.md is the lead's tonight): see the last commit; next = more trades with own photos, his own photos per section.

**Decided tonight (nobody to ask)**
- Prices, hours and offers on a page are examples and say so. No reviews, licence numbers or years are made up; when he says one, it goes on with "only leave it if it is true".
- Online orders and bookings are a request form; for money he needs his own link and says it once.
- A page "for my notes / list" stays with the planner. A trade he names beats the look he had.
- Pages run 730 to 1,530 words; most are 1,150 to 1,450, a little over the 1,200 in the brief.

**Only his phone, key or Mac can show**
- Real speed: here (software drawing) a first site takes about 5 s, a change 1 to 2 s. Saving the file to Files on an iPhone. Microphone sentences. With his free AI key: Spanish, and words written fresh.

**Did not work / doubts**
- Three sentences within 150 ms: the last lands on the newest site. Weak photos: dentist, daycare, tattoo, salon, bike, junk, tree (no tree photos). Food truck page is a taco truck.
- Fixed late: two word rules that iPhones before iOS 16.4 cannot read stood in the code and would have stopped the maker there. Not tried on a real old iPhone.
- Invented names were not checked against real companies. Newest trade texts were not all reread by a second pair of eyes.
- Photos: skitterphoto.com and some NASA previews answered 403, not used. "Free to use" of the Picography pictures is that site's word. Maker names were painted out on 5 pictures. 3D car: "Car Concept" by Eric Chadwick, CC BY 4.0, credit in the foot of the page.
