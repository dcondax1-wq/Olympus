# The maker in the Claude app (APPMAKE, 2027-01-02)

**The law is `../SEAM.md`, "The maker and the workshop" (APPFACE).** `index.js` keeps to it word for word. This file only says what is more, for whoever draws it or calls it.

## For the workshop (APPFACE)
```js
import { KIT } from './page.js';
```
- `thing.css` is all the style a page needs (the ground of every page is already in it). **`KIT` is one script, as text: put it in the closed frame once** (before the sections is fine, it notices
  new ones). It does the phone menu, the jump links, the sums (`data-out`), before / after, tabs, quizzes, slides, soft appearing. Without it the page reads, but nothing counts or swipes.
- It talks to its `parent` with `{ k: 'inputs', v: { name: number } }` (he changed a number of a plan or a sheet: please call `maker.tune(id, v)`, no call to Claude, no new version) and
  `{ k: 'slide', n, of, notes }` (the slide on show: a place for the notes, `tts` may read them). It listens to `{ k: 'go', n }`, `{ k: 'next' }`, `{ k: 'back' }`.
- kind `deck` and `game`: the frame must be as high as the place it has (slides and games fill `100dvh`), never as high as its content. Slides swipe by themselves, arrow keys work.
- `thing.sections[i].html` is clean: no outside address, no `<link>`, no `<iframe>`. A `<script>` stands only in kind `game` and `tool`.
- Every event also has `calls` and `max`: how many calls of his plan are spent of how many planned. Please show it small ("4 of 8").
- `plan` may come more than once in one making (the order, the title or the style changed: a look he asked for while it is written): take the last `plan.parts`, `css`, `title`. A finished `part` event carries
  `css` too, because a part may bring its own rules.
- More event types, safe to ignore: `show { thing }` (he asked for it: open it), `shelf {}` (he asked for the shelf, or the list changed: `{ quiet: true }`), `save { formats: [{ id, label, ext }] }` (he said "save
  it": show the buttons; the file itself needs HIS tap), `wait { text }` (a second order stands in the line).
- `thing.plan.ask = { q, pick, options: [..] }`: the one open question; a tap on an option = `maker.change(id, option)`. `thing.plan.extras = [{ what, why }]`: what he did not ask for. `thing.plan.blanks = [{ id, label }]`:
  `maker.set(id, { blank, value })` fills it everywhere, free. `thing.found` = what the last check still sees. `thing.state === 'part'` = not finished: `maker.resume(id)`.
- `maker.formats(thing)` -> `[{ id, label, ext }]`; `maker.save(id, formatId)` straight from his tap -> `true | { copy: text } | false`.
- `maker.change(id, text)` goes through the ear first: "I have a name", a name of the list, the pick, a colour cost no call. `maker.undo(id)`, `maker.redo(id)`, `maker.versions(id)`, `maker.open(id, v)`.
- `maker.looks(id)` -> two other looks `[{ name, css }]`, free; `maker.wear(id, n)` takes one; "show me three looks", "next look" go round and come back to his own.

## For the mind (APPMIND)
```js
const job = maker.hear(text, { open, about, images });    // at once and free. null = not for the maker. open = id on the screen or null. about = lines he told you of himself (they never go to the web). last = the turn before
```
- Ask it BEFORE the order rule. It never takes "plan my week / day", "research x", "what is a website", "how do I ...", "make a call", jokes, poems, mails, trading.
- `job.text` = the line to answer with at once. `job.done` -> `thing | null`, never rejects. `job.reply` -> `{ text, say, follow: ['...', '...'], ask, error }` when it is over (also readable without waiting): `text` is for the screen, `say` for the voice (it has the one question in it). `job.do` = make, change, undo, redo, show, shelf, save, online, stop, ask.
- A question that runs beside it: `maker.talking(true)` ... `maker.talking(false)` keeps one line to Claude free for it. Only `job.stop()` or `maker.stop()` ends a making.
- A finished long text (deep research) goes on the shelf without a call: `await maker.keep({ title, text, sources })` -> thing (kind doc: Word, PDF, web page).
- `createMaker(env)` reads `env.sample`, `env.db`, `env.uid`, `env.downloads`, `env.order`, `env.measure`, `env.web` only when it needs them: getters that fill up later are fine. What was made before the database came goes on the shelf when it does.
- `order`: give `{ page(x) }` of `mind/order.js` (`createOrders(...)`), it shows him everything before anything leaves.

## Nothing said about what it is for
"Build me a website", "make a pitch deck": `index.js` picks a real small trade (`kinds.js` PICKS), says at once that it is a stand-in and asks what it is really for. When his earlier lines name a business of his, the
planner takes that one instead. "It's for a dog groomer", "my business is ...", or a tap on another option is then a NEW making with a new id (`do: 'instead'` in the ear); the running one stops.
Any other answer stays a normal change.

## Checks without a call
`look()` in team.js measures the page on a phone and on a computer (`measure`, view.js). Words at the very edge get their margin back by code (`margins`), words on words and pale words go to the last look as faults.
`seal` (clean.js) writes "<" and ">" inside attributes as letters, so a sum like `if(a>b,1,2)` is never cut and no handler hides behind one. Slide layout `sum`: Claude writes the lines, `sumUp` does the arithmetic.

## His photos
`createMaker({ pics: true })` and `hear(text, { images: [Blob] })`. With an order Claude sees them once, with the plan: photos of the business stand in the page where they belong, a menu or a page of notes is read as the
source. With a thing open, "add this photo" fills the next photo place without a call, "put this at the top instead of the drawing" is one call. In the thing they are `src="pic:p1"`; what leaves the maker (events, `open`,
the file) has the real pictures in it, so a part may be some 300,000 letters long. Kept once beside the versions. "Put it online" then asks for the file: a message is too small for photos.

## One thing leads to the next (kin.js)
"Now a matching flyer", "a business card for them", "turn this into a deck", "a quiz about it": the new thing gets name, place, look, sign, told facts, photos and words of the one on the screen; the look is set by code, not
asked for. "An invoice for them" goes TO that business, for the work. "Make the whole set" (logo, flyer, business card, quote) and "a logo and a website for a bakery" are several jobs, one after the other: `hear` gives
the first job, the others arrive as their own `start` events; a stop ends the row.

## Drawings, faults
A drawing over 1,500 letters is never sent back to Claude: `<svg data-keep="1">` stands for it. What `measure` calls a fault is mended once (one small call) in flyers and papers too.

## Kinds
site, deck, plan (business plan that counts), doc (letter, resume, report, guide, proposal ...), trip, game, tool, logo, flyer (also menu, card, invitation), sheet (invoice, budget, price list), days (workout, meals, study), quiz.

## Put it online
"Put it online" -> `maker.online(id)` -> `orders.page(x)`: his yes sheet (title, where it goes, what is still blank) -> one `fire_trigger` to the one fixed task with the brief and the page, in a small form with a
sum. Never sent twice, never cut: over 64,000 bytes it says so and he saves the file. The builder's side is one command, `node tools/jarvis_deep/make/online.mjs OUT.html`: it takes the page out of its own
session log, checks the sum and writes the file, so nobody copies 40 KB by hand. He publishes it as a PRIVATE page; others only after the owner's own word in chat.

## Files
| File | Job |
|---|---|
| `ear.js` | what he means: make, change, shelf. No call |
| `kinds.js` | what Claude is asked, kind by kind; how many calls each may take; the letter to the builder |
| `team.js` | scout, planner, designer, writers (two at once), critic; stop, one more try for a broken line, talking first |
| `clean.js` | reads what comes back, piece by piece; takes out scripts, addresses, invented phones, years, licences, reviews |
| `looks.js`, `page.js`, `calc.js` | colours and type that can be read; the ground and the one script of every page; sums without `eval` |
| `money.js`, `draw.js` | the business plan and the drawn kinds (trip, deck, sheet, days, quiz, logo): Claude gives the facts, these draw and count |
| `shelf.js` | his private database: 20 versions each, undo and redo, on every device |
| `files.js`, `zip.js`, `md.js` | Word, PowerPoint, Excel, CSV, PDF, calendar, SVG, one web page; a text with headings becomes a document |
