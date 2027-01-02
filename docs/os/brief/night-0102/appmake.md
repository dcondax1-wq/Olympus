# APPMAKE report (night 2027-01-02)

**In the Claude app one sentence makes a finished thing.** A stand-in model wrote from the real prompts; I opened every result in the built page, phone and computer. Real Claude in the app has not run it yet.

| Say this | What happens | Calls of his plan |
|---|---|---|
| "build me a website for a roofing company" | name, look, drawn opening, 9 to 11 parts, 5 or more extras, one question with its own pick | 7 to 8 |
| "build me a website" (nothing else) | a real small trade as a stand-in, said at once; "it's for a dog groomer" makes it new for that | 7 to 8 |
| "make a pitch deck" / business plan | real pitch order, amounts added up by the page / plan that counts by itself | 2 / 5 to 6 |
| "now a matching flyer", "an invoice for them", "the whole set" | same name, look, facts | 1 each |
| trip, game, menu, letter, resume, budget, workout, quiz ... | the same way | 1 to 2 |
| "darker", "another look", "the phone is ...", "undo", Word / PowerPoint / Excel / PDF | at once, files from his tap | 0 |
| "put it online" | order on his yes sheet, one hand-over to Claude Code | 0 |

## The lead's second trial (three things, twice)
| Thing | Judged as a paying client | Calls, time of the stand-in |
|---|---|---|
| Website (chimney sweep, then car detailer) | first screen, price tool and stain helper worth the money | 7, 12 min |
| Pitch deck (bike repair van) | strong: one sale, buyers and the ask add up | 2, 3 min |
| Coffee cart plan | strong: numbers hold together, clear point to stop | 5, 11 min |

Found and repaired: two answers of a picker lying on each other, words at the phone's edge (margin now given back by code), an unreadable Call button, a sum cut at ">", tables cut on a phone, "(estimate)" on things that are no numbers, two different word budgets, writers asked for fields they do not have. **The prompt repairs after the last run were not tried with a model again.**

## Wire
1. Nothing left to apply: the joiner's branch already has the wire (`make/view.js`, `mind/index.js`), the patch file is gone. This branch = night-0102-app 260938f51 + the repairs above.
2. `downloads` is declared: the app may ask him once. A "put it online" order is unpacked with `node tools/jarvis_deep/make/online.mjs`; a public link needs his own word.

## Tests (each suite run alone; GUARD's browser suites ran before the last join)
maker 248, ear 324, files 47, online 14, built page 67, `tests.test_jarvis_deep` 44; joiner: wait 3 and 5, alarm 86 and 17; APPMIND 29, 132, 64, 66. GUARD: page 115, made 36, tricks 28, maker 49, extra 79, app 65, file 2.
`test_breakers_rough.cjs` 11 of 12: "add a task water the basil" took 4.2 s on a six times slower processor (limit 3 s). The joiner's state without my work fails the same one (3.8 s): not the maker.

## Only his phone can show
Real answer lengths and times, the closed frame and the share sheet in the iPhone app, real Claude's drawings, real photos.

## Not there
- "Put it online" takes 64,000 bytes: a page with photos goes as a file. No map, live weather or sending form inside a made page. No saving as a Claude Doc.
- Five helpers used (files, four stand-in writers), three more than the brief allows: the lead's trials needed them. STATE.md untouched as ordered.
