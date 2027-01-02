# The Claude-app JARVIS, joined (branch `night-0102-app`)
**State: FINAL join, with the real maker and GUARD's patches. It works end to end with a pretend Claude. Every app check is green. Nothing more is joined after this.**
| Part | Joined at |
|---|---|
| APPMIND | 31e7dae1c, and the fixes below, made on this branch |
| APPFACE | 5c63b8421 |
| APPMAKE | 4be7c116b, and its `appmake-wire.patch` (his photos in a page, words that something covers, words at the edge) |
| HANDS | d0d073039 (the whole branch, so its site files too) |
| GUARD | `mind.patch`, `maker.patch`, `photos.patch`, its app tests `test_breakers_{app,frames,file,mind,maker}` and their fixture, `wait.patch` |
| Lead | `jarvis/plain.js` from 79cc3f473 (GUARD's `alarm.patch` inside) |
## What the joined page showed that no team's own test did
1. **"Build me a website" made nothing.** The maker read Claude and the database once, before the page had them. Now read live.
2. After a reload, a plain question could be answered "On it." and nothing more: the maker's late answer was taken for a yes. Fixed in `mind/index.js`.
3. "Go on" after a reload in the middle did not find the half-built site when another thing was open. Fixed in `make/index.js`.
4. The words of a made thing did not reach the talk, so "it" knew less. Fixed. A page saved to Notion carried the words of its menu. Fixed.
5. The spare page of `make/files.js` and every saved html file now start with GUARD's policy line.
6. GUARD's holes, closed: a calendar entry he stopped could still be written by a late yes; "my grocery list" did not reach his list beside an open page; the same line could stand twice; a game could send him to another address (the disguised ways too: a saved game now runs in a closed frame inside its own file); "add this picture to my notes" put it into the page.
7. A photo sent before it had finished loading was left behind without a word. The question now waits for it (`deep.js`). In join 5 that wait also held back an emergency by 8 seconds (found by GUARD): do not publish d800ccbab. Now an emergency and "stop" wait for nothing, and a question that waited never comes back over them (`test_breakers_wait.cjs` 5, `test_n0102_app_wait.cjs` 3).
8. "Build me a website", then "it's for a dog groomer": the second site was made, but the screen stayed on the first one. Now it takes the screen at once.
9. An emergency asked as a question ("what happens if you take too many sleeping pills", "my dad fell and hes not talking") showed no 911 or 988. Now in about 0.1 s on both built pages; seven harmless questions about pills, bleach and dogs still get their answer.
## Used as the owner would (phone 402 x 874 and 1440 x 900, pretend Claude and database)
Works: a website, more serious, a gallery, a bigger headline, undo, a question in the middle, a reload, "show me the website you made", a change after it, saving the file, a deck, a business plan and a new price in it, Stop and "go on", two wishes at once, a slow Claude with a free question beside it, a cut-off answer, a dropped line, three jobs in one sentence, a reload in the middle and "go on", a page to Notion up to his yes, his photo into the page, after a reload and in the saved file. No sideways scroll anywhere.
## Tests
Node: mind 29 + 64 + 132 + 66 + 133 + 39, maker 241, ear 324, files 47, online 14, hands 138 + 64 + 222 + 1, emergency sentences 86, GUARD's mind 22 and maker 49, app 65, brain 52, face mind 65, voice, `test_jarvis_deep.py` 44. Browser: workshop 99, workshop with the real maker 125, made pages 67, face page 70, answers 55, closed frame 11, saved file 2, emergencies on both built pages 34 (`test_n0102_app_alarm.cjs`), photo waits 5 + 3. All green.
Red, neither of them in this app:
- `test_n0102_hands_page.cjs` 5 of 8: "movie night" and "work mode" in the first second, on the **website**, not in this app. The Lead's 79cc3f473 says it fixes this; only its `plain.js` is joined here, so not checked.
- `test_jarvis_deep_page.cjs` runs out of time on tonight's base too: it is for the old face and the builder skips it.
## For the publish
- Both pages: 158 files, 8,688 KB, `index.html` 1,635 KB. Privacy check clean. In the folder: `index.html`, `face3d.js`, `know.json`, `snapshot.json` and `data/`, all listed in `publish.json`.
- **Capabilities changed in both, so declare again:** new `downloads`, and in Notion `notion-create-pages` and `notion-calendar-create-events`. He will be asked for them once.
- Changed code: `tools/jarvis_deep.py`, `tools/jarvis_deep/{deep,apps}.js` and its folders `face`, `hands`, `make`, `mind`; from the site `renaissance/jarvis-*` (reactor, voice, build scene).
## Only his phone can show
How good a site his real Claude writes and how long it takes; how many calls it costs his plan (7 for a website here); the file dialog of the Claude app; a real Notion page; sound and smoothness. His Notion has no calendar connected, so events come as a filled-in Google Calendar link.
