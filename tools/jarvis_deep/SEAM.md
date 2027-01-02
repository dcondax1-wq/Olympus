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
The maker's calls, events and the shape of a made thing: `make/SEAM.md` (APPMAKE). The mind creates it and keeps it as `mind.maker`; the face listens with `maker.on(...)` and shows the workshop
by itself, nobody has to open anything. A build whose mind has no `maker` gets one from the face (`deep.js`), which then hears with it before the mind. No `make/index.js` = all as before.
- `env.openThing() -> id | ''` the thing on the screen right now (for `hear(text, { open })`).
- The reply of a making: `{ text: job.said, job: job.id }`: its line stands in the workshop and is spoken, no answer pane opens over it.
- In the page: `window.JWORK.open(thing | id)`, `.close()`, `.shelf()`, `.current` (the open id or ''). The screen's own words ("full screen", "phone view", "computer view", "close it",
  "show me everything I made") are heard by the face first (`face/workshop.js own()`), without a call.
- `make/view.js`: `createView(host, {...})` the page on the screen, `measure(thing, [390, 1280])`. `face/scene.js`: the build scene, FXSTAGE's `renaissance/jarvis-build.js` when it is in the tree.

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
