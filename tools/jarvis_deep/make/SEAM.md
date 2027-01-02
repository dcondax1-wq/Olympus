# The maker in the Claude app: who calls what (APPMAKE, 2027-01-02)

One sentence starts a small team of Claudes that makes a finished thing. `make/index.js` has no DOM and draws nothing; `make/frame.js` is the closed
frame a made thing runs in; `make/view.js` (APPFACE) is the workshop on the screen; the mind (APPMIND) creates the maker and hears with it.

## The mind: create it, hear first
```js
import { createMaker } from '../make/index.js';
const maker = createMaker({ get sample() {}, get db() {}, get uid() {}, get downloads() {}, order: orders, now, web: !cfg.computer });   // getters: each may be null until it is there
mind.maker = maker                                   // the face finds it here
const job = maker.hear(text, { open, about });       // BEFORE the order rule. open = id of the thing on the screen or ''. about = lines he told you about himself (never sent to the web)
if (job) { reply with job.said at once; the making goes on beside the talk; ui.say((await job.done).say) when it ends }
```
`hear` is synchronous and free: `null` = not for the maker. It never hears "plan my week / my day", "what is a website", "make a call", jokes, poems and mails.
Never pass the signal of a question into a job and never stop a job because a new question came: only `job.stop()`, a tap on Stop or the words "stop making it" end it.
`maker.talking(true / false)`: while he asks something else the maker keeps one of the two lines to Claude free for it.

## A job
```js
job = { id, do: 'make' | 'change' | 'undo' | 'redo' | 'open' | 'shelf' | 'save' | 'online' | 'stop' | 'ask', kind, title, said, state: 'wait' | 'run' | 'done' | 'fail' | 'stopped', calls, max, thing, stop(), done }
await job.done = { text, say, thing, ask: { q, pick, options } | null, follow: ['a sentence he can say', ...], error?: code }      // never rejects
```
`calls` of `max`: how many calls of his plan are spent, for the visible count. `do: 'shelf'` = show the shelf; `'save'` = show the save buttons (a file needs HIS tap); `'open'` = `thing` is the one he asked for.

## A made thing
```js
{ id, kind, title, v, at, spec, css, credits: [],
  plan: { look: { name, why, tokens }, parts: [{ id, label, why }], extras: [{ what, why }], blanks: [{ id, label }], assumed: '', ask: { q, pick, options } },
  sections: [{ id, label, html, notes? }], model?: numbers of a plan (the tables count by themselves), state: 'whole' | 'part', found: [what the check still sees] }
```
kind: site | deck | plan | doc | trip | game | tool | logo | flyer | sheet. Sections come in the order of the page; a section without `html` is still being made.

## Events: `const off = maker.on((e) => ...)`; every one is something that really happened
| e.type | with | when |
|---|---|---|
| start | job | the work begins (a waiting one starts later) |
| step | job, text, kind (read, web, think, do, check, miss) | one line of what is being done right now |
| plan | job, thing | look, parts, extras are decided; `thing.css` stands; sections are empty |
| part | job, thing, id, label, html, css, n, of | one section is finished or was made better (same id again = replace it) |
| grow | job, id, label, text | the letters of the section being written, at most 5 times a second (raw text: only `textContent`) |
| check | job, thing, found: [text], fixed: [text] | it was measured and read by the critic |
| done | job, thing, result | finished and on the shelf |
| fail | job, code, text, thing | ended early; what exists is kept (`state: 'part'`), "go on" finishes it |
| shelf | | the list changed |

## The view: the closed frame
```js
import { mountThing } from './frame.js';
const f = mountThing(host, thing, { W: window, onEvent });     // fills its host; the host decides the size (phone 390 wide, computer 1280 and scaled down)
f.set(thing)  f.css(css)  f.part(id, html)                     // live: the frame never goes white between two versions
await f.measure() -> { over, small, empty, dead, faint, errors, ... }      f.go(n), f.slide (decks)      f.kill()
onEvent: { k: 'inputs', v } he changed a number in a plan -> maker.tune(id, v)      { k: 'slide', n, of, notes }      { k: 'gone', why }
```
The maker measures by itself in a frame off the screen; the view need not.

## Shelf, versions, files
```js
maker.list() -> [{ id, kind, title, v, vs: [{ v, what, at }], at, state }]   newest first, from memory; await maker.ready once
await maker.open(id, v?) -> thing      maker.change(id, 'make the headline bigger') -> job      await maker.undo(id) / redo(id) -> thing
maker.files(thing) -> [{ id: 'html', label: 'Web page', ext }]       maker.save(id, fileId) -> Promise<{ ok, text }>     ONLY straight from his tap
maker.online(id) -> Promise<{ sent, text }>    asks him first, then hands the whole page to his builder      await maker.remove(id) / restore(id)      await maker.resume(id) -> job
maker.keep({ kind: 'doc', title, text, sources }) -> thing           a finished text of the mind (deep research) goes on the shelf without a call
```
