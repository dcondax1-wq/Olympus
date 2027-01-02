# STUDIOAI, night to 2 January 2027: the writer

**State: in progress, every push works by itself. Nothing of it is on his page until the lead wires it (Wire below).**

## What he can now do (with his own free Google or Groq key)
- "Build me a website for a roofing company in Portland": one sentence becomes a plan, then a whole written page, part by part while he watches: 8 to 12 parts, 950 to 2,200 words, its own look, drawings, a quote calculator that counts, six or more real questions, hours, form, foot, phone bar, five or more extras with the reason.
- "Write me a business plan for a coffee cart in Denver", a deck, trip, menu, budget, quiz, training plan: the same way; every number can be changed and the rest counts again.
- On an open page: "make it darker", "bigger headlines", "another font", "another photo at the top", "the phone number is ..." need no AI and no key. "Add a part about our team", "make the prices funnier", "translate it into Spanish" ask the AI and change only that.
- What he did not say is a marked blank or the word "example", never an invented review, licence, year, customer or number. His phone, mail, address and passwords never go to the AI: our code puts them in afterwards.

## Wire
- STUDIO, `studio/index.js`: `import { createWriter, full, lean, inline, settle } from './ai/index.js'; const writer = createWriter({ shelf });` `writer.ready()` false = key-free build. `writer.write({ kind, text, spec, plan, brief: kind.brief, signal, onStep, onPlan, onSection: (s, i) => show(i.thing) })`. The same id can come twice (photo arrived, repair): replace it. An error has `.plain` (one line for him), `.need === 'key'`, `.stopped`.
- Changing a thing the writer made (`thing.by`): `writer.quick({ thing, text })` first (at once, no key), else `await writer.change({ thing, text, signal, onStep, onSection })` -> a new thing, `thing.said` = what changed. Undo = keep the old one. `writer.looks(thing)` = three other looks at once.
- Keep `lean(thing)` in storage (no pictures, under 90 KB), open with `await full(lean)`, show and save with `inline(thing)`. After taking out or moving a part yourself: `settle(thing)`.
- **`make/frame.js:60` cuts html at 80,000 characters.** Letters and photos are data inside the page, so a written page is 200 to 900 KB: without this line the page ends in the middle. `.slice(0, 80000)` -> `.slice(0, 4000000)` for the studio (`wrap(html, { max })` is enough).
- `shelf: async (words, { used, big }) => ({ src: 'data:..', title, by?, licence?, source? }) | null` = STUDIO's own pictures, asked only when Wikimedia Commons has nothing.

## Files
New, nothing else touched: `tools/web_public/jarvis/studio/ai/` `index, wire, words, plan, marks, mend, look, kit, photos, probe .js`; `tests/test_studio_ai.mjs`, `tests/test_studio_ai_page.cjs`, `tests/studioai/` (`pretend.mjs` = the pretend providers, `look.cjs` = pictures of a real answer, `byhand.mjs` = play the AI by hand).

