# PAPERS, night of 2027-01-02

**He can now say (no key, made at once, then changed by talking):**
- Money: "make me a plan to make 5000 a month" (sales, talks, messages a day), "I want to save 3000 for a car by June", "make a debt payoff plan", "make me a budget for 3000 a month", "make an invoice for 3 hours of design at 80 for Harbor Cafe".
- Business: "make me a business plan for a coffee shop" (live table), "make a pitch deck for my dog walking business" (real PowerPoint file), "design a logo for Summit Ridge Roofing", "write a proposal for Blue Cafe", "write a contract for a website for 1500 dollars".
- Numbers: "make a client tracker", "make a spreadsheet for my expenses" (real Excel file, sums are formulas), "bar chart of sales: January 10, February 20".
- Print: flyer, poster, sign, invitation, certificate, coupon, business card, menu.
- Me: "plan a 5 day trip to Rome", "make me a workout plan", "make me a meal plan for 5 days", "make a habit tracker", "make me a week plan", "make a packing list for a beach trip", "write a resignation letter", "make me a resume", "write a best man speech for Sam", "quiz me on capitals", "make flashcards for Spanish", "make a study plan for my biology exam in 3 weeks".
- Fun: "make me a game" (three games: one for two people on one phone).

**Wire (STUDIO, `studio/index.js`; without these it still works)**
1. Load words: `import { gate } from './kinds/gate.js';` and line 105 `if (!kinds && (gate(raw) || /^(?:hey |...` so that "quiz me", "chart of 10, 20 and 50", "I want to lose weight", "save up 3000" also open the kinds.
2. Files: in `api.file()` for a thing that is no site: `const kept = localStorage.getItem('olympus.made.keep.' + e.id) || ''; const F = K.files(h.spec, kept);` each is `{ name, type, text | bytes, w?, h? }`. The first is the one he wants (xlsx, pptx, svg); `kept` puts what he typed on the page into it. An svg has w and h, for a PNG through a canvas.
3. Full height: `K.build(spec).full` true (games, deck, quiz, cards) = the frame takes the whole stage.
4. Online only, optional: `K.enrich(spec, { json, signal })` gives a better spec for trip and deck, or null.
5. `spec.ask` is `{ q, picks, pick }`: `pick` is the spoken line, `picks` are buttons; `K.follow` holds the same buttons.

**Decided myself:** emails stay with the old letters desk; "plan my week / my day" stays with his Planner; a wish with trading words gets no money plan; prices, rates and names I added are called examples or a guess on the page.

**Files:** `studio/kinds/**` (new), `tests/papers/**` (new). Nothing else changed. `core/tools_personal.py` and `drafts.js` untouched.

**Tests:** TESTS

**Only his phone can show:** the feel of the games under a thumb, saving a file into Files, printing. PowerPoint and Excel files were opened in LibreOffice only.

**Not good yet:** `enrich` was never tried against the real Wikipedia (it refused this machine, 429); never listened to by voice; no song, poem or story.
