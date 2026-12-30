# The JARVIS page: one look, the violet reactor (owner 2026-12-29: "It should only be one, and it should be that very detailed purple screen we had")

`renaissance/more.html` is the only JARVIS on every device. The command room (12-25), the full-screen supercomputer (12-25) and the first cyan core are gone; `super.html` only leads to
`more.html` and takes the question along. The old look's notes: `docs/JARVIS_OLD_LOOK.md`.

| Part | File |
|---|---|
| the engine (`window.ROOM`), the pane of light, the parts round the core, the head-up lines | `renaissance/jarvis-reactor.js` + `.css` |
| the core itself (do not change its look, colours or detail) | `jarvis/core-visual.js`, design "nexus" |
| the sky behind: globe, dust, floor | `renaissance/reactor-scene.js` |
| the numbers of his computer | `renaissance/reactor-stats.js`, `reactor-panels.js` |
| what each screen shows: his real data | `renaissance/jarvis-screens.js`, `reactor-screens.js`; more facts: `live-screens.js` + `live-draw.js` |
| the page: line, questions, answer, talks | `renaissance/jarvis-home.js`, `jarvis-ask.js`, `jarvis-thread.js`, `jarvis-home.css` |
| his Obsidian, in Settings | `renaissance/jarvis-notes.js` |
| the button and the sheet on every other page | `renaissance/jarvis-mini.js`, `jarvis/anywhere*.js` |
| the whole engine inside the page, no Mac needed (Python in the browser, records on the phone) | `jarvis/pocket/`, built by `tools/pocket_build.py` after every change in `core/`; the page's side: `renaissance/os/phone.js`, `jarvis-plus.js` |
| which side answers: his live numbers = the page, everything else = the engine, and the engine again when the page gave up | `PAGE`, `GAVE_UP` in `renaissance/os/jarvis-plus.js` |
| the answers drawn large (money, a word, the news, a call, lists) | `renaissance/jarvis-views.js`, `jarvis-big.js`, `jarvis-pins.js`, `jarvis-call.js`, `jarvis-try.js` |
| the first sentence of the morning | `core/hello.py`, `renaissance/jarvis-hello.js` |

## The engine's shape
```js
ROOM.mount(canvas, { still?, onTap(id), onReady() }) -> room
room.set('idle'|'listen'|'think'|'answer'|'speak'|'alert')     // eased, any order, any time
room.level(0..1)                                               // the microphone or his voice, moves the machine
room.screens([{ id, name, draw(ctx, w, h, t, data), data }])   // the monitors; draw is canvas 2D into a texture, redrawn only when data changes or it is in front
room.focus(id | null, visual?)                                 // that monitor flies to him and unfolds; `visual` (jarvis/visuals.js shape) is drawn on it with the exact numbers
room.rect() -> { x, y, w, h }                                  // where the front monitor is on the page, so words can sit under it, never on it
room.stop() / room.start() / room.destroy() / room.lost
ROOM.ink(g)                                                     // the three inks the pictures are drawn with
```
Screens, with real data (nothing on file = that monitor says so in plain words, never a made-up curve): Trading (the last recorded session's candles), Accounts (each one to its goal, room left), Payout
(ATLAS's way to the first $250), Planner (his next things: read on this phone only, never sent), Data (gamma, volatility, liquidity), Agency (leads, sites), The bots (state, paused until), News and events, Personal (only a closed lock until he asks). The
order puts what matters today in front.


## Hard lines
Black ground, violet and lilac as light only; no gold, no blue, no purple background, nothing Greek; dark in both modes, the sheet on light pages follows light mode. No pulse, no shake, nothing over the core that dims
it, nothing follows the gyro. 60 pictures a second on his iPhone and MacBook; it rests when hidden or untouched. Private things (Planner, bills, Personal, notes) never leave the device. Nothing on any screen
invites a trade. Tests: `node tests/test_jarvis_reactor.cjs`, `test_jarvis_parts.cjs`, `test_jarvis_page.cjs`, `test_w26_j-room_page.cjs`, `test_jarvis_notes.cjs`, `test_jarvis_core_live.cjs`.
