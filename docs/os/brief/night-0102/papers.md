# PAPERS, night of 2027-01-02

**He can now say (no key, made at once, then changed by talking):**
- Money: "make me a plan to make 5000 a month" (sales, talks, messages a day), "I want to save 3000 for a car by June", "make a debt payoff plan", "make me a budget for 3000 a month", "make an invoice for 3 hours of design at 80 for Harbor Cafe".
- Business: "make me a business plan for a coffee shop" (live table), "make a pitch deck for my dog walking business" (real PowerPoint file), "design a logo for Summit Ridge Roofing", "write a proposal for Blue Cafe", "write a contract for a website for 1500 dollars".
- Numbers: "make a client tracker", "make a spreadsheet for my expenses" (real Excel file, sums are formulas), "bar chart of sales: January 10, February 20".
- Print: flyer, poster, sign, invitation, certificate, coupon, business card, menu.
- Me: "plan a 5 day trip to Rome", "make me a workout plan", "make me a meal plan for 5 days", "make a habit tracker", "make me a week plan", "make a packing list for a beach trip", "write a resignation letter", "make me a resume", "write a best man speech for Sam", "quiz me on capitals", "make flashcards for Spanish", "make a study plan for my biology exam in 3 weeks".
- Words: "make 5 instagram posts for a bakery" (picture and caption each, copied by him, nothing is posted), "make a birthday card for my mom", "write a love poem", "write a rap about money".
- Selling: "write a sales email to a dentist who has no website" (two follow-ups, "less pushy", "shorter"), "write an ad script for a gym", "give me 10 hooks about coffee", "write a refund policy for my shop", "make a price list for a barber", "write a proposal for the corner barbershop, website for 900 plus 60 a month".
- His limits hold: "plan a weekend in Boston for 2 with 600 total" fits the 600 (careful style first, then fewer days, and it says so). "Plan my week: gym 3 times, 2 hours a day on my business" fills a sheet, his calendar is not touched.
- Fun: "make me a game" (three games: one for two people on one phone).

**Wire (STUDIO, `studio/index.js`; without these it still works)**
1. Load words: `import { gate } from './kinds/gate.js';` and line 105 `if (!kinds && (gate(raw) || /^(?:hey |...` so that "quiz me", "chart of 10, 20 and 50", "I want to lose weight", "save up 3000" also open the kinds.
2. Files: in `api.file()` for a thing that is no site: `const kept = localStorage.getItem('olympus.made.keep.' + e.id) || ''; const F = K.files(h.spec, kept);` each is `{ name, type, text | bytes, w?, h? }`. Offer them all by name ending; `kept` puts what he typed on the page into it. An svg has w and h, for a PNG through a canvas.
3. Full height: `K.build(spec).full` true (games, deck, quiz, cards) = the frame takes the whole stage.
4. Online only, optional: `K.enrich(spec, { json, signal })` gives a better spec for trip and deck, or null.
5. "open my spreadsheet" after a reload finds nothing: in the line with `open|bring up`, also match `kindOf(x).word` / `.label` against the words, not only the title.
6. `spec.ask` is `{ q, picks, pick }`: `pick` is the spoken line, `picks` are buttons; `K.follow` holds the same buttons.

**His own lists are safe:** with a thing open, words about his list, tasks, calendar, people, music, money or trades never change the page (`HIS` in `kinds/index.js`, 29 sentences against every kind). STUDIO should ask the same before its own `SITE.change`.

**After trial 1:** the wall is first in the head of every saved page (GUARD's papers test 5 of 5); American spelling, feet and miles; all ten points of EXAM answered in my kinds. `drafts.js`: nobody is greeted with his whole sentence, and "less pushy" works. The question and the tap answers are separate already: `spec.ask.q` is the question, `spec.ask.picks` the buttons, `spec.ask.pick` only the spoken line. Do not print `pick` beside the buttons.

**Decided myself:** emails stay with the old letters desk; "plan my week / my day" stays with his Planner; a wish with trading words gets no money plan; prices, rates and names I added are called examples or a guess on the page.

**Files:** `studio/kinds/**` (new), `tests/papers/**` (new). Nothing else changed. `core/tools_personal.py` and `drafts.js` untouched.

**Tests:** `test_kinds.mjs` 152 of 152; `test_ears.mjs` 1199 of 1199 (wishes as he says them, changes, sentences that must not be taken); `fit.cjs` 240 of 240 (320, 402, 768, 1440 wide); `use.cjs` 10 of 10 (typing, reload, offline, two at once); `test_enrich.mjs` 5 of 5. Also driven inside STUDIO's own stage (41c530a0), phone and computer: make, change, undo, no errors.

**Only his phone can show:** the feel of the games under a thumb, saving a file into Files, printing. PowerPoint and Excel files were opened in LibreOffice only.

**Not good yet:** `enrich` was never tried against the real Wikipedia (it refused this machine, 429); never listened to by voice; poems, songs and stories are a small set written in advance, so a rare subject gets the nearest one and says so until the AI writes; slides about an unknown subject are a frame with marked gaps; the third game was played by a bot to wave 3 only.
