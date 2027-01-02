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
- More event types, safe to ignore: `show { thing }` (he asked for it: open it), `shelf {}` (he asked for the shelf, or the list changed: `{ quiet: true }`), `save { formats: [{ id, label, ext }] }` (he said "save
  it": show the buttons; the file itself needs HIS tap), `wait { text }` (a second order stands in the line).
- `thing.plan.ask = { q, pick, options: [..] }`: the one open question; a tap on an option = `maker.change(id, option)`. `thing.plan.extras = [{ what, why }]`: what he did not ask for. `thing.plan.blanks = [{ id, label }]`:
  `maker.set(id, { blank, value })` fills it everywhere, free. `thing.found` = what the last check still sees. `thing.state === 'part'` = not finished: `maker.resume(id)`.
- `maker.formats(thing)` -> `[{ id, label, ext }]`; `maker.save(id, formatId)` straight from his tap -> `true | { copy: text } | false`.
- `maker.looks(id)` -> two other looks `[{ name, css }]`, free; `maker.wear(id, n)` takes one.

## For the mind (APPMIND)
```js
const job = maker.hear(text, { open, about, last });     // synchronous and free. null = not for the maker. open = id on the screen or null. about = lines he told you of himself (they never go to the web). last = the turn before
```
- Ask it BEFORE the order rule. It never takes "plan my week / day", "research x", "what is a website", "how do I ...", "make a call", jokes, poems, mails, trading.
- `job.text` = the line to answer with at once. `job.done` -> `thing | null`, never rejects. `job.reply` -> `{ text, say, follow: ['...', '...'] }` when it is over: say it. `job.do` = make, change, undo, redo, show, shelf, save, online, stop, ask.
- A question that runs beside it: `maker.talking(true)` ... `maker.talking(false)` keeps one line to Claude free for it. Only `job.stop()` or `maker.stop()` ends a making.
- A finished long text (deep research) goes on the shelf without a call: `await maker.keep({ title, text, sources })` -> thing (kind doc: Word, PDF, web page).
- `order`: give `{ page(x) }` of `mind/order.js` (`createOrders(...)`), it shows him everything before anything leaves.

## Kinds
site, deck, plan (business plan that counts), doc (letter, resume, report, guide, proposal ...), trip, game, tool, logo, flyer (also menu, card, invitation), sheet (invoice, budget, price list), days (workout, meals, study), quiz.
