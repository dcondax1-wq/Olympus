# APPMAKE report (night 2027-01-02)

**In the Claude app one sentence now makes a finished thing. All four app branches are joined here and green.** With a stand-in model writing from the real prompts it made a whole roofing website (10 parts, calculator, stain picker, rain calendar), a fox game and a yard sale flyer. Real Claude in the app has not run it yet.

| Say this | What happens | Calls of his plan |
|---|---|---|
| "build me a website for a roofing company" | name, look, drawn opening, 9 to 12 parts, 5 or more extras with the reason, one question with its own pick | 7 to 8 |
| "now make a matching flyer" / "a business card for them" / "make the whole set" | same name, look, phone number, services | 1 each |
| "make them an invoice" | written TO that business, the finished work as lines, his own data as blanks | 1 |
| "a logo and a website for a bakery" | both, one after the other, same look | 1 + 8 |
| business plan, deck, trip, game, menu, letter, resume, budget, workout, quiz ... | the same way; plans and sheets count by themselves | 1 to 6 |
| "darker", "another look", "the phone is ...", "undo", "call it ..." | at once | 0 |
| photo + "make me a website from this" / "add this photo" | stands in the page (after Wire 1) | 0 extra |
| "save it as Word / PowerPoint / Excel / PDF" | file from his tap | 0 |
| "put it online" | order on his yes sheet, one hand-over to Claude Code | 0 |

## Wire (lead)
1. `git apply docs/os/brief/night-0102/appmake-wire.patch` (`make/view.js`, `mind/index.js`): photos reach the maker, and the measuring sees when something lies over words. Tested joined. Without it all else works and photos stay off.
2. APPMIND's Wire 1 (two Notion tools in `tools/jarvis_deep.py` and both lists of `docs/JARVIS_DEEP.md`) and its Wire 2 (`tests/test_jarvis_deep.py`) belong together: left to you, because the guard test is not mine. Not done here.
3. `downloads` is newly declared: the app may ask him for permission once.
4. A "put it online" order arrives as `<<<MADE THING ...>>>`: unpack with `node tools/jarvis_deep/make/online.mjs`. Making a link public still needs his own word.

## Changed files
`tools/jarvis_deep/make/**` (new: kin.js, pics.js; not view.js), `mind/order.js`, `tools/jarvis_deep.py`, `docs/JARVIS_DEEP.md`, `tests/test_n0102_appmake_*`. Merged in: night-0102-appmind, night-0102-appface.

## Tests
ear 324, maker 212, files 46, online 14, built page (phone and computer, Wire 1 applied) 63, `tests.test_jarvis_deep` 44. With everything merged: APPMIND 23 + 64 + 132 + 66 + 133, APPFACE 99. Offline build and privacy check clean.

## Only his phone can show
Real answer lengths and waiting times (the stand-in needed 9 minutes for the website), the closed frame and the share sheet in the iPhone app, how good real Claude's drawings are, real photos from his camera.

## What did not work, or is not proven
- The stand-in's website had 2,200 words, twice too long. Writers now get a word budget for each part; that and the other prompt fixes from the trial have NOT been tried with a model again.
- "Put it online" takes 64,000 bytes: a page with photos must be saved as a file and given to Claude Code. No map, live weather or sending form inside a made page.
- Saving as a Claude Doc is not built (another permission; files cover it).
- The skill `artifact-capabilities` does not exist here; I read the same documents through `describe_capabilities`.
- Two helpers used (files, stand-in writer). STATE.md untouched as ordered: the lead adds "APPMAKE done, waits for the join".
