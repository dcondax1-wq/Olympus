# STUDIOAI, night to 2 January 2027: the writer

**State: done and working inside STUDIO's real stage (phone 402x874, desk 1440x900) against a pretend provider. No real key was here. STUDIO's code already loads it by itself; the patch below makes an AI page as easy to change as a key-free one.**

## What he can now do (with his own free Google or Groq key)
- "Build me a website for a roofing company in Portland": the key-free page stands at once; behind it the AI plans and writes a whole new one (8 to 12 parts, 950 to 2,200 words, own look, quote calculator, real questions, five or more extras with the reason), checks and repairs it, and it comes in as the next version. "Go back" brings the first one.
- "Make www.example.com better" (Google key only): Google opens that public page, its name, services, hours and true claims are kept, every sentence is written new and what was weak is fixed. A page for a shop he wants to win is one sentence. If the page cannot be opened, the plan says so.
- "Build a website for our wedding in Savannah in June", "my portfolio as a designer", "a website for our church", "a landing page for my app", "an online store for candles", "a website about wolves": each gets its own parts, form and phone bar (a wedding has the day hour by hour and an answer form, never prices, hours or a Call button).
- The same for a business plan, deck, trip, menu, training or meal plan, as a whole new page. A game is played once out of sight first; a broken one goes back to the AI with its error, twice broken is never shown.
- "Make flash cards about the human heart", "a quiz about the Roman empire", "write a letter to my landlord about the broken heater", "a toast", "a checklist for a garage sale", "a study plan for the GED", "a plan to earn 500 dollars a month", "a week of instagram posts for my window washing business", "a poem about my grandfather's old boat" and then "make it a song", "a sales email to a bakery about a website" with its two follow-ups, "an ad script for a car wash", "a cold call script", "10 hooks for videos about knife sharpening", "a price list for my knife sharpening business": here the AI writes only the words into PAPERS' own tested page (one short call). Every fact on a card is read a second time and doubtful ones go; what he did not say is a gap; "Warmer", "Add sunscreen", "scissors are 9" still need no AI, "softer" and "mention my old green van" do. Nothing is ever sent, he copies it.
- **New, anything else, made whole** (nobody had a page for these, he got chat text): "make a timeline of the space race", "a recipe for banana bread", "a crossword about space" (playable, our program lays the grid), "a word search", "bingo cards for a baby shower", "a survey for my customers", "a sign-up sheet", "a family tree", "a newsletter", "a comparison of iphone and android", "a welcome book for my airbnb", "a job ad for a cashier", "a bio", "an article about bees", "a book outline", "a list of business ideas", "a worksheet about fractions", "a scavenger hunt". An empty sheet stands at once and stays usable if the AI fails; ticks, answers and letters are kept after a reload; "the wifi name is Casa Blu" fills that gap. Without a key these are not heard, as today. His own trades, accounts, tasks, notes and weeks are never a subject.
- "Stop" while it writes, and later "write it fresh" or "use the AI" on any page that already stands (also one he made before he had a key).
- Never sent to the AI: debt, savings, budget, resume, agreement, spreadsheet, chart, habits, week, invoice, business card. Those stay PAPERS' pages on his device.
- The finished page is measured out of sight: text that cannot be read, anything wider than the phone and a button in the colour of its ground are put right, and again after "make it darker" or a new look.
- On an AI page, without AI and without a key: "make it darker", "another font", "bigger headlines", "show me three looks", "another photo at the top", "the address is 14 Elm Street", and his own photos. With the key: "add a part about our team", "make the prices funnier", "translate it into Spanish".
- His phone, mail, street and passwords never go to the AI: our code puts them in afterwards. What he did not say is a marked blank or the word "example".

## Wire
1. STUDIO took the first half in with 82d3af5e. What came after it is a small patch: `git apply docs/os/brief/night-0102/studioai-studio.patch` (`studio/index.js` on STUDIO's 8f8c7b28, also fits the join of 2:50 AM; one line each in `studio/kinds/learn.js` and `posts.js`, eight small spots in `copy.js`, on PAPERS' 5dc670a2). It brings: the new kind (`./ai/any.js`); a sentence said in the first second after opening waits for the writer and is not lost; `pour()`, the AI's words go into a letter, cards, a list, a quiz, posts, a poem, a song, a sales mail, a script, first lines; "stop", "write it fresh", "use the AI"; "a portfolio website", "a page about the history of chess", "an app that counts how much water I drink" are heard (today: no answer at all); "make www... better" also right after the page opened; the name that fits better is offered with a button ("Call it Glassful").
   Without it: no timelines, recipes, crosswords and so on; letters, cards, checklists, quizzes, posts, poems, mails and scripts get no AI words, and those sentences stay without an answer.
2. After the patch: `NODE_PATH=$(npm root -g) node tests/studioai/wired.cjs` must say 13 of 13 (12 s, real phone-sized browser; it fails without the patch). Nothing else is needed.

## Files
New: `tools/web_public/jarvis/studio/ai/` `index, wire, words, plan, marks, mend, look, kit, photos, ours, head, nature, fill, probe, any, sorts, puzzles .js`; `tests/test_studio_ai.mjs`, `tests/test_studio_ai_page.cjs`, `tests/studioai/` (`pretend, byhand .mjs`, `look, seen, instudio, wired .cjs`). No existing file was changed.

## Tests
`node tests/test_studio_ai.mjs` 96 of 96 (1 s). `NODE_PATH=$(npm root -g) node tests/test_studio_ai_page.cjs` 13 of 13 in a real browser (15 s). With the patch in: STUDIO's own 2934 and 36, PAPERS' own 152, 1199 and 5, none failed. By hand: a tree service (Groq's short way, 7 answers, 1,274 words), a barber shop (Gemini, 2 answers, 1,718 words), a bike deck, a cat game, an app page with a working water counter, each looked at on both sizes; barber, deck and game also inside STUDIO's stage with changes, photo, three looks, undo, reload and the saved file.

## Decided alone
- Our own shelf photos come first, then Wikimedia Commons with the credit in the foot, then the trade's shelf again, a drawn ground last. An AI that invents another shop name is overruled: the name he sees stays.
- Only free models; the paid one he may have is never used here.

## Only his key, phone or computer can show
How good the real Google and Groq models write with these instructions, and how long it takes (pretend: 2 s; real guess one to three minutes). Real Commons photos (this machine got a 429 and did not try again). Safari on his iPhone.

## Did not work, or seen elsewhere
- The barber rehearsal still said "Denver" because its answers were recorded for Denver; a real answer is told the town.
- STUDIO: "build me a website like an old newspaper for a roofing company in Portland with a gift card part" finds no trade and picks one; with a key the AI's page is right, without one it is a made-up shop.
- PAPERS: with a checklist open, "add milk to my tasks" lands on that checklist; it should go to his tasks. "Call me at 555-201-3344" in a business plan is read as $555 a sale. "A cat catches fish" became the swinging game about yarn. The coach asked for an update of `STATE.md`; tonight's orders forbid it, so the state is here.
