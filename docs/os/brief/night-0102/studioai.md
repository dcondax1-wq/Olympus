# STUDIOAI, night to 2 January 2027: the writer

**State: done and working inside STUDIO's real stage (phone 402x874, desk 1440x900) against a pretend provider. No real key was here. STUDIO's code already loads it by itself; the patch below makes an AI page as easy to change as a key-free one.**

## What he can now do (with his own free Google or Groq key)
- "Build me a website for a roofing company in Portland": the key-free page stands at once; behind it the AI plans and writes a whole new one (8 to 12 parts, 950 to 2,200 words, own look, quote calculator, real questions, five or more extras with the reason), checks and repairs it, and it comes in as the next version. "Go back" brings the first one.
- "Make www.example.com better" (Google key only): Google opens that public page, its name, services, hours and true claims are kept, every sentence is written new and what was weak is fixed. A page for a shop he wants to win is one sentence. If the page cannot be opened, the plan says so.
- "Build a website for our wedding in Savannah in June", "my portfolio as a designer", "a website for our church", "a landing page for my app", "an online store for candles", "a website about wolves": each gets its own parts, form and phone bar (a wedding has the day hour by hour and an answer form, never prices, hours or a Call button).
- The same for a business plan, deck, trip, menu, training or meal plan, as a whole new page. A game is played once out of sight first; a broken one goes back to the AI with its error, twice broken is never shown.
- "Make flash cards about the human heart", "a quiz about the Roman empire", "write a letter to my landlord about the broken heater", "a toast", "a checklist for a garage sale", "a study plan for the GED", "a plan to earn 500 dollars a month": here the AI writes only the words into PAPERS' own tested page (one short call). Every fact on a card is read a second time and doubtful ones go; what he did not say is a gap; "Warmer", "Add sunscreen" still need no AI, "make it work for a rainy day" does.
- "Stop" while it writes, and later "write it fresh" or "use the AI" on any page that already stands (also one he made before he had a key).
- Never sent to the AI: debt, savings, budget, resume, agreement, spreadsheet, chart, habits, week, invoice, business card. Those stay PAPERS' pages on his device.
- On an AI page, without AI and without a key: "make it darker", "another font", "bigger headlines", "show me three looks", "another photo at the top", "the address is 14 Elm Street", and his own photos. With the key: "add a part about our team", "make the prices funnier", "translate it into Spanish".
- His phone, mail, street and passwords never go to the AI: our code puts them in afterwards. What he did not say is a marked blank or the word "example".

## Wire
1. `git apply docs/os/brief/night-0102/studioai-studio.patch` (`studio/index.js` on STUDIO's 41c530a0 and one line in `studio/kinds/learn.js` on PAPERS' 895ade69; the lines are: new `pour()` puts the AI's words into a letter, cards, a list; an AI's quiz question keeps its three wrong answers; `full()` waits for `mind()` before an AI page is opened; new `kept(e, t)`; `looks`, `choose`, `photo`, `change` ask `writer.looks / photo / quick` first when `h.big`; `write` gets his own sentence as `text: raw` (before, only what the reader understood went to the AI, so "like an old newspaper" was lost); `old()` hears "make www... better"; `plainer()` lets "a portfolio website" be heard (today it gets no answer at all); `rewrite` keeps an added or removed part inside STUDIO's own page, so "darker" still works on it; with a key "add a part about the garden" is written by the AI instead of an empty place; a game, logo or print stays PAPERS' tested one and the AI's is offered as "show the fresh version").
   Without it: his own photo, a look or a spoken change on an AI page silently brings back the key-free version, and "the address is ..." falls through.
2. After the patch: `NODE_PATH=$(npm root -g) node tests/studioai/wired.cjs` must say 8 of 8 (8 s, real phone-sized browser; it fails without the patch).
3. Nothing else. `frame.js` with STUDIO's `big` is enough; `index.js` of JARVIS needs no line of mine.

## Files
New: `tools/web_public/jarvis/studio/ai/` `index, wire, words, plan, marks, mend, look, kit, photos, ours, head, nature, fill, probe .js`; `tests/test_studio_ai.mjs`, `tests/test_studio_ai_page.cjs`, `tests/studioai/` (`pretend, byhand .mjs`, `look, seen, instudio, wired .cjs`). No existing file was changed.

## Tests
`node tests/test_studio_ai.mjs` 84 of 84 (1 s). `NODE_PATH=$(npm root -g) node tests/test_studio_ai_page.cjs` 11 of 11 in a real browser (12 s). By hand: a tree service (Groq's short way, 7 answers, 1,274 words), a barber shop (Gemini, 2 answers, 1,718 words), a bike deck, a cat game, each looked at on both sizes; barber, deck and game also inside STUDIO's stage with changes, photo, three looks, undo, reload and the saved file.

## Decided alone
- Our own shelf photos come first, then Wikimedia Commons with the credit in the foot, then the trade's shelf again, a drawn ground last. An AI that invents another shop name is overruled: the name he sees stays.
- Only free models; the paid one he may have is never used here.

## Only his key, phone or computer can show
How good the real Google and Groq models write with these instructions, and how long it takes (pretend: 2 s; real guess one to three minutes). Real Commons photos (this machine got a 429 and did not try again). Safari on his iPhone.

## Did not work, or seen elsewhere
- The barber rehearsal still said "Denver" because its answers were recorded for Denver; a real answer is told the town.
- STUDIO: "build me a website like an old newspaper for a roofing company in Portland with a gift card part" finds no trade and picks one; with a key the AI's page is right, without one it is a made-up shop. "Make a page about the history of chess" gets no answer.
- PAPERS: with a checklist open, "add milk to my tasks" lands on that checklist; it should go to his tasks. "Call me at 555-201-3344" in a business plan is read as $555 a sale. "A cat catches fish" became the swinging game about yarn.
- The coach asked for an update of `STATE.md`; tonight's orders forbid it, so the state is here.
