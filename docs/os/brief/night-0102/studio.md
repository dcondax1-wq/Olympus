# STUDIO: a whole website from four words (branch `night-0102-studio`)

**What he can now do, in his words**
- "Build me a website": a finished 9 to 13 section page at once (name, menu, prices, calculator, questions, hours, form, phone bar), one line of what was assumed, one open question with a pick. Same for 88 kinds of pages (newest: coach, driving school, lessons, yard sale, farm, tailor / print / repair, storage, escape room / bowling, notary, security): "make a website for a plumber / my mexican restaurant / mom's 60th birthday / my online course".
- Then just talk: "its called Sip", "make it darker", "tacos are 4 dollars", "add a photo booth for 200 a day", "he has been doing it for 30 years", "we close at 11", "take out the calculator", "put the menu first", "I don't like the blue", "the buy link is ...", "undo", "show me my websites", "save it" (one file that works offline).
- What an owner says in passing goes on the page: "its 30 a person" (the calculator follows), "kids under 6 are free", "she speaks Spanish", "we close at midnight on weekends", "the couch is sold", "we are hiring".
- His own day stays his: "i have a dentist appointment tomorrow at 3", "add milk", "make it 5pm" never land on an open page (65 such sentences are in the test).
- On the page he can tap a part and say what it should be. Blanks (phone, address) are marked and never invented.

**Wire (for the lead)**
- **Ship the joined state, never this branch alone:** GUARD's `workshop.patch` (wall in the saved file, "stop" ends the writing, a broken AI answer never replaces the page, danger refused by the workshop too) is in the join and not in this branch. Merged with `2f858aa9`: no conflict, `test_breakers_making` 34/34, `test_breakers_file` 5/5.
- Nothing else to wire: `jarvis/extra/make.js` (ours) opens the studio and sets `window.JSTUDIO`; the old shops editor stands behind it. Workers and publisher need no change (`.js` and `.webp` under `jarvis/` are kept already).
- `docs/os/brief/night-0102/studioai-studio.patch` of STUDIOAI is **already in this branch: do not apply it again**.
- PAPERS, STUDIOAI, FXSTAGE, BRAIN, HANDS merged clean with this branch in a trial join (only new files meet).

**Files:** `jarvis/studio/{index,stage,store,shelf,assets}.js`, `studio/site/**` (talk: `read.js edit.js spoken.js exact.js told.js event.js color.js`; page: `build.js parts.js css.js code.js dress.js food.js`; what an owner says about the shop: `daily.js`; one file a trade in `packs/`, how-to in `packs/README.md`), `studio/img/**` (photos, plus three pool pictures computed here), `jarvis/extra/make.js`, rows in `docs/ASSETS_LICENSES.md`.

**Tests:** `test_n0102_studio.mjs` 4,105 ok, `test_n0102_studio.cjs` (browser) 50 ok, `test_n0101_site_edit.mjs` 125/125, `test_jarvis_site60.mjs` 390 ok. Trial join with `2f858aa9` (the newest join): no conflicts, all 21 unit suites and the studio browser suite green there.
- **Expect red after the join:** `test_n0102_brain_make_page.cjs` (BRAIN) puts a pretend studio in the page; the real one wins, so its "Here it is" wording fails though the right things are made. Its "no page error" line sees `serviceWorker ... sandboxed`: that is the test browser's own `serviceWorkers: 'block'` inside our closed frame, not the page.

**In progress / next** (for STATE.md, the lead writes it): STUDIO is finished and pushed; next = own photos per section, photos for the weak trades below, a private school of its own (it uses the tutor's words).

**Decided tonight (nobody to ask)**
- Prices, hours and offers on a page are examples and say so. No reviews, licence numbers or years are made up; when he says one, it goes on with "only leave it if it is true".
- Online orders and bookings are a request form; for money he needs his own link and says it once.
- A page "for my notes / list" stays with the planner. A trade he names beats the look he had.
- Pages run 730 to 1,530 words; most are 1,150 to 1,450, a little over the 1,200 in the brief.

**Only his phone, key or Mac can show**
- Real speed: here (software drawing) a first site takes about 5 s, a change 1 to 2 s. Saving the file to Files on an iPhone. Microphone sentences. With his free AI key: Spanish, and words written fresh.

**Did not work / doubts**
- With a page open, "another one for a barber" is not understood yet; "make me another one for a barber" is.
- Three sentences within 150 ms: the last lands on the newest site. Weak photos: dentist, daycare, tattoo, salon, bike, junk, tree (no tree photos). Food truck page is a taco truck.
- Fixed late: "make it darker" made the cleaner, heating and yard pages unreadable (white on light), and a color did not reach the first screen of the painter, heating and yard pages. Looked at 20 older designs in two and 12 newer ones in four colors after that. Two word rules that iPhones before iOS 16.4 cannot read are gone from our files; other JARVIS files use the same kind, so this was no risk of ours alone.
- Invented names were not checked against real companies. The ten newest trade texts were read by nobody but their writer. Still a general page: estate sale company, art gallery, dog breeder, generator install.
- Photos: skitterphoto.com and some NASA previews answered 403, not used. "Free to use" of the Picography pictures is that site's word. Maker names were painted out on 5 pictures. 3D car: "Car Concept" by Eric Chadwick, CC BY 4.0, credit in the foot of the page.
