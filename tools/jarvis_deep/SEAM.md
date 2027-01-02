# The seam of the Claude-app JARVIS: APPFACE, APPBRAIN, APPHANDS (written by APPFACE, 2027-01-01)

One page, three parts. Nobody edits another team's files; each part is one ES module with one function. A part that is missing is
replaced by a small stand-in, so every branch builds and runs by itself.

| Part | File | Function | Stand-in until it is there |
|---|---|---|---|
| Face (screen, voice, talk) | `tools/jarvis_deep/{page.html,deep.js}`, `face/**` | entry of the page, calls the two others | |
| Mind (data, answers, memory, apps) | `tools/jarvis_deep/mind/index.js` (APPBRAIN) | `export async function createMind(env)` | `face/mind-now.js` (today's brain.js behind the same shape) |
| Hands (Mac / PC) | `tools/jarvis_deep/hands/index.js` (APPHANDS) | `export async function createHands(env)` | none: no hands, no buttons |

## What the face gives: `env`
```js
env = {
  use(name),                        // claude.use(name) or null, never throws; asked once per name
  cfg,                              // { trigger, built, site, computer, webLink }: computer = the installable build (hands, no web search)
  getJSON(path), // a file beside the page or null
  hands(),       // what createHands gave, or null. The mind hears with it first (hands.hear), once; null while he tapped a next question Claude wrote
  ui: {
    confirm({ title, text, yes, no, edit }) -> Promise<false | string>,   // he sees exactly what will happen. String = the (edited) text he said yes to. Only HIS tap or HIS spoken "yes" resolves it
    status(word),                   // one small word under the globe, e.g. 'Searching the web'
    panels(),                       // redraw the side panels: the mind's data is there or has changed
    say(text),                      // he says it (voice when on, always on the screen)
  },
}
```

## The mind: `createMind(env) -> mind` (resolves fast: load data behind it, call `env.ui.panels()` when it is there)
```js
mind.ask(text, { voice, images /* Blob[] */, hard, signal, onWords, onStep }) -> Promise<Reply>
   onWords(whole)                   // the WHOLE answer so far, not a piece; first call as early as you can (the voice starts with the first full sentence)
   onStep({ text, kind })           // kind: read | web | think | check | do | miss
Reply = {
  text,                             // plain words, "- " bullets, **bold**, ``` code ```, | tables |: the face draws them, never as markup
  say,                              // optional: what the voice says when it should be shorter than text
  sources: [{ title, url, age }],   // small chips; url only https, age like "2 h ago" or a date
  links:   [{ href, label }],       // doors to his pages
  pictures:[{ src, alt }],          // data: or blob: only (the page cannot load others)
  visual,                           // the shape of extras.js draw(): { kind, title, data, unit, from }
  follow:  ['...', '...'],          // at most two next questions
  from,                             // one small word: 'Claude', 'Web', 'Records', 'Memory'
  private,                          // true: not kept in the talk list
  error: { code, text },            // instead of throwing; text is what he reads. code 'cancelled' = he stopped it
}
mind.newTopic()                     // forget the thread
mind.ready                          // 'claude' | 'records' | 'off' (what can answer now)
mind.panels() -> {                  // what the October panels show; every field may be missing, the face then hides or says "--"
  asof, core: [{ k, v /* 0..100 */, t }], approvals: [{ id, text, yes(), no() }], todo: [{ id, text, due, pri, done, set(done) }], addTodo(text, { due, pri }),
  news: [{ date, time, title, impact, f, p }], kalshi: { label, value, note, tone }, accounts: [{ name, balance, room, goal }], line
}
mind.apps() -> [{ id, name, what, on, toggle() }]          // Gmail, Notion, Calendar
mind.memory -> { ok, list(), add(text), remove(id), clear() }
```
Memory orders ("remember that ..."), the send-to-Claude-Code order and mail drafts go through `ask` like everything else and use `ui.confirm` for his yes.

## The hands: `createHands(env) -> hands | null`
```js
hands.state      // 'installed' | 'can-install' | 'none'
hands.install()  // called straight from his click; the face draws the button only when `hands.button` has words, and only in the computer build (`cfg.computer`)
hands.onSummon(fn)   // Option+Space / Alt+J: the face comes up, stops talking, puts the cursor in the field
hands.note       // one line when something is missing, or ''
```
The numbers of his computer go to `window.JSTATS(s)` (and `window.JSTATS_LAST`); the SYSTEM CORE panel shows them instead of the page's own four bars.
Jobs register themselves in `window.JHANDS`; the mind calls them. `ask: 'first'` goes through `env.ui.confirm`.

## The maker and the workshop (2027-01-02: APPMAKE makes, APPMIND calls, APPFACE shows)
Who does what: the mind creates the maker and keeps it as `mind.maker`, hears with it before its order rule and answers with one line (`{ text: job.text, job }`: it stands in the workshop, no answer opens over
it); the face listens with `maker.on(...)` and shows the workshop **by itself**. A mind without a maker gets one from `deep.js`. What is more than this: `make/SEAM.md` (APPMAKE).
`env.openThing() -> id | ''` (the same as `env.ui.thing()`) = the thing on the screen, for `hear(text, { open })`. `env.measure(thing, widths)` = the face's closed frame, to be handed to `createMaker({ measure })`.
```js
// make/index.js
export function createMaker({ sample, db, uid, downloads, order, now, measure }) -> maker      // each may be null. order(thing) = the mind's "put it online" (his yes sheet)
   measure(thing, [390, 1280]) -> Promise<[{ width, height, over, small, dead, empty, pale, errors, faults: ['plain sentence'] }]>      // the face's closed frame, nothing shown. [] = it could not
maker.on(fn) -> off                 // EVERY event of every job goes here. fn must be allowed to throw
maker.hear(text, { open }) -> null | job            open = the id on the screen or null. May be a promise. null = not for the maker
maker.change(id, text) -> job       maker.stop(job?)        maker.undo(id) -> thing | null        maker.save(id, kind?) -> true | { copy: text } | false
maker.list() -> [{ id, kind, title, v, at }] (promise, newest first)        maker.open(id, v?) -> thing (promise)        maker.versions?(id) -> [{ v, at, note }]
maker.remove?(id)                   maker.online?(id) -> { text }           maker.set?(id, { title } | { blank, value }) -> thing | job
job = { id, thing: id of the thing, kind, title, text /* his line: what was assumed and the ONE open question */, done: Promise<thing | null>, stop() }
// events, always { type, job: job id, id: thing id }
start { kind, title, text, change? /* true = the open thing is being changed */ }
plan  { plan: { look, parts: [{ id, label, why? }], extras: [{ what, why }], blanks: [] }, css, title? }
part  { part: { id, label, html }, live? }          // live: true = these are the words so far (every 150 ms is enough); without it the part is finished
step  { text, kind? }                              // only what really happens now: "Looking at what good roofing sites show"
check { text?, faults?: [] }                       // the finished thing is being looked at
done  { thing, text?, credits? }                   // thing = { id, kind, title, v, spec, plan, css, sections: [{ id, label, html }], credits: [], at }
fail  { error: { code, text }, thing? }            // code 'cancelled' = he stopped it. thing = what stands, if anything stands
```
Order of sections = `plan.parts`. A section comes in with its `id` again = it replaces the old one. Scripts belong in a section's `html`; they run only in the closed frame, once the section is finished.
After a `fail` the workshop keeps what stands, with the words and one button: `maker.resume(id)`, or his own sentence again when a change broke. What stands open is kept as `{ open: { phone|wide: { id, t } } }` in `data/users/<uid>/_made` and comes back within an hour.
In the page: `window.JWORK.open(thing | id)`, `.close()`, `.shelf()`, `.current` (the open id or '').
The screen's own words ("full screen", "phone view", "close it", "show me everything I made") are heard by the face first (`face/workshop.js own()`), without a call.

## Build (APPBRAIN owns `tools/jarvis_deep.py`; the page itself is built by `face/build.py`)
`face/build.py` has one function: `write(folder, cfg) -> [module names]`. It writes `index.html` (styles, fonts, first picture and script inside) and
`face3d.js` (three.js and the reactor, loaded after the first picture) into `folder`, and finds `mind/index.js` and `hands/index.js` by itself.
In `tools/jarvis_deep.py`, `main()`: the `bundle(tmp)` block and `w("index.html", page(js, cfg))` become
```python
import importlib.util
_s = importlib.util.spec_from_file_location("jarvis_face_build", os.path.join(SRC, "face", "build.py")); face = importlib.util.module_from_spec(_s); _s.loader.exec_module(face)
have = face.write(folder, cfg)          # after os.makedirs(.../data)
```

## Capabilities (please put into CAPABILITIES and docs/JARVIS_DEEP.md)
Keep what is there and add `"speech": {}`. What was read in the contract today:
- `dictation`: desktop app and Chrome tab; every start needs his own tap or key, and it is deaf while Claude's voice talks. Good for tap-to-talk.
- `speech` (the browser's recogniser): claude.ai in a browser tab. The only one that can listen again by itself and hear him while JARVIS talks = real hands-free.
- iPhone Claude app: no microphone for a page in any way. There he uses the keyboard's microphone; the page sends by itself when he stops.
- `tts` and `dictation` exclude each other (`busy`); the face takes care of turns. The mind never speaks by itself.
