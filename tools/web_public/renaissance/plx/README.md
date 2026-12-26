# Planner parts: how to build one (wave 12-26)

A part is one file in this folder that adds something to the planner: a panel on a page, a full page of its own, or both.
The host (`host.js`) loads it, keeps it alive and catches its mistakes. You never edit a planner file.

## Start in two minutes
1. Copy `sample.js` to `plx/<id>.js`, change `id`, `title`, `line`, `slots`.
2. `cd tools/web_public && python3 -m http.server 8123`, open `http://127.0.0.1:8123/renaissance/plx/dev.html?m=<id>`.
3. `node tools/plx_check.mjs <id>` takes pictures (phone and desktop, dark and light, full and empty) and lists every fault.

`dev.html` options: `?m=focus,habits` (several) · `&data=normal|empty|huge` · `&now=2026-12-26T09:30` (pretend time) · `&theme=dark` ·
`&panel=0` (no tools) · `#x/<id>` (your page). Its data is made up and sits under `plxdev.*`; the real planner on the device is never touched.

## The contract
```js
export default {
  id: 'focus', title: 'Focus', line: 'One plain line', slots: ['today-mid'], order: 50,
  async mount(el, api) {},   // draw into el, once for each slot
  update(api) {},            // the planner redrew: read api.ui.A again, touch only what changed
  unmount() {},              // he turned it off (api.signal is already aborted)
  async page(el, api) {},    // optional: the full page, planner.html#x/focus
  glance(api) { return '2 left' },   // optional: your one line while you are folded (text; about 22 characters fit one line of the tile)
  fold: false,               // optional: false = open from the start, true = folded. Left out: the first part of a place is open, the others are folded
  hours: [17, 3],            // optional: only on its page from 5 PM until 3 AM by this phone's clock; its own page opens all day. The workshop always shows it
  updatePage(api) {},        // optional: your page is open and the planner drew again (an undo, a change in another tab); waits while he types
  closePage(api) {},         // optional: he left that page
};
```
Slots: `today-top today-mid today-end week-top week-end goals-top goals-end later-top more-top`. Lower `order` = higher up. He can turn a part
off and change the order (More, Planner parts). Draw nothing into `el` and the place stays closed: no empty box.
**The planner may not get longer.** Folded parts are small tiles, two beside each other (title + `glance`), and are not mounted until he taps them; his choice is
remembered. Use `fold: false` only when it earns the space, and keep an open part under about 200 px: the rest belongs on your page.

`api`:
| | |
|---|---|
| `C`, `ui` | `plancore.js` and `planui.js`, the planner's own copies. **Never import them yourself**: another `?v=` is a second store |
| `ui.A` | `A.tasks`, `A.st` (goals, habits, focus, prefs...). Read them fresh each time (an undo swaps the arrays). Change + `ui.commit('What happened')` = saved, redrawn, with Undo |
| `store(id, defaults)` | `get()` a copy, `set(v)` or `set((old) => new)` (`false` = the phone could not keep it), `on(fn)` returns `off`. Key `olympus.plx.<id>`; more than one: `focus.log`. Read another part's store if you like, never write it |
| `go(hash)` | `'x/focus'`, `'x/focus/now'`, `'daily'`, `'weekly'`, `'goals'`, `'tasks'`, `'more/habits'` |
| `now()` | `{ ms, day, min }` on this phone |
| `toast(text, undo)` · `sheet({ title, build(el, close) })` · `close()` | the planner's own message and sheet |
| `bus` | `on(event, fn)`, `emit('focus:done', data)`. The host sends `ready minute day theme show hide open close parts restored` |
| `el` `slot` `path` `id` | where this call draws; `slot` is `'page'` on a page, `path` = what follows `#x/<id>/` |
| `signal` | an AbortSignal: `addEventListener(..., { signal: api.signal })` cleans itself up |
| `every(ms, fn)` | a timer that stops with the part |
| `drag(true / false)` | hold the planner's redraw while a finger drags |
| `calm()` `dark()` | reduced motion on · dark theme on |

## Good to know
- Your `el` is **moved**, not remade, each time the planner redraws (every tick, every minute on Today). Timers, canvases, typed text and scroll stay.
- While he types in your field `update` waits until he leaves it.
- A throw in `mount`, `update` or `page` folds only your part into "This part stopped". Three late errors within 10 seconds do the same.
- Heavy work: draw first, load later (`import('./big.js?v=1')`, inside your own file). Aim: mount under 100 ms, update under 16 ms.
- Look: the `--wc-*` colours and sizes, `ui.wcPanel / wcBtn / wcRow...` (`../WC_UI.md`). Own css: `plx/<id>.css`, every rule under `.plx-<id>`, added once by your file.
- Text from him goes in with `text:`, never as html. Nothing leaves the phone.
- `localStorage` under your store key is in the backup by itself. Files or IndexedDB are not.

## Landing (the captain)
- `python tools/plx_manifest.py --apply` reads the parts in this folder and writes `manifest.json` (helpers never edit it).
- `planner.js` imports `plx/host.js` and calls `start`, `scan`, `page`, `leave` (the top of `host.js` says how).
- Places: `ui.slot('today-mid')` (planui.js) put into the page.
