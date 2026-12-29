# JARVIS becomes the command room (owner's pick, 2026-12-25 ~4:25 PM ET)

Owner: "Jarvis 3 (The command room should be its focus). Lock in on that one." Earlier: "build the Jarvis to its full potential ... have a cool visual look all around."
The picked look: `research/design/jarvis-1225/room/index.html` (raw WebGL2, 65 KB, one file; open it, play all states, read it). You stand in a dark round room: a machine of
light rings around a glass core floats in the middle, curved glass monitors hang around it, the floor mirrors them. The one you ask about flies to you and unfolds.
Now it becomes REAL: his own dashboards on the glass, his own numbers, his own voice, on every page. The smart part is done on `night-1225-jarvis-land` (your base): read `docs/JARVIS_FULL.md`
(contract and hard lines, all still valid), `renaissance/jarvis-ask.js`, `renaissance/more.html`, `jarvis/visuals.js`, `jarvis/anywhere.js`, `docs/JARVIS_API.md`.

## Lanes (branch `night-1225-room-<lane>`, start from `night-1225-jarvis-land`; stay inside your files)
| lane | builds | owns |
|---|---|---|
| core | the engine as a module: `renaissance/jarvis-room.js` (`window.ROOM`), and what is on each monitor: his REAL data, drawn sharp, never a fake | renaissance/jarvis-room.js, renaissance/jarvis-screens.js, tests/test_jarvis_room.* |
| page | the JARVIS page in the room: everything that works today (ask, talk, camera, key list, next questions, reminders, yes / no, pictures, links) placed in this world, no old look left | renaissance/more.html, jarvis-home.css, jarvis-ask.js, wcmore.js, tests/test_jarvis_page.cjs |
| mini | the room everywhere else: the 56 px button and the sheet on every page (`JARVIS_ANY.face(el, state)`), a small version of the machine that is the same thing, and the JARVIS page on Claude (`tools/jarvis_deep/`) in this look | jarvis/anywhere.js, anywhere.css, renaissance/jarvis-mini.js (new), tools/jarvis_deep/ |

## The engine's shape (core owns it; push a stub with this exact shape in the first 15 minutes so page and mini can build on it)
```js
ROOM.mount(canvas, { still?, onTap(id), onReady() }) -> room
room.set('idle'|'listen'|'think'|'answer'|'speak'|'alert')     // eased, any order, any time
room.level(0..1)                                               // the microphone or his voice, moves the machine
room.screens([{ id, name, draw(ctx, w, h, t, data), data }])   // the monitors; draw is canvas 2D into a texture, redrawn only when data changes or it is in front
room.focus(id | null, visual?)                                 // that monitor flies to him and unfolds; `visual` (jarvis/visuals.js shape) is drawn on it with the exact numbers
room.rect() -> { x, y, w, h }                                  // where the front monitor is on the page, so words can sit under it, never on it
room.stop() / room.start() / room.lost
```
Screens, with real data (nothing on file = that monitor says so in plain words, never a made-up curve): Trading (the last recorded session's candles), Accounts (each one to its goal, room left), Payout
(ATLAS's way to the first $250), Planner (his next things: read on this phone only, never sent), Data (gamma, volatility, liquidity), Agency (leads, sites), The bots (state, paused until), News and events, Personal (only a closed lock until he asks). The
order puts what matters today in front.

## What it must feel like
- Opening: the room is dark, the machine wakes, monitors light one after another in under 1.5 s (once per app open; after that it is simply there). He can type or talk from the first moment.
- Asking: the machine leans toward him and reacts to his real voice. Thinking: the rings turn with the real steps (`jarvis:step` names the monitor he is reading: that one lights). Answer: that monitor flies up and unfolds, the exact
  numbers draw themselves, the words sit below on black, easy to read. Tap a monitor = it comes to him with its numbers and an "Open" button. Never an automatic jump to another page.
- Depth and light like a film: reflections, soft focus behind, dust. Smooth: no shake, no pulse on a beat, no flashing.
- Words 15 px or more, one clear thing at a time, thumb reach for the mic and the text field, keyboard open must not cover the field or the answer.
- A phone with no signal, no key, reduced motion or a lost WebGL context still works: a still picture of the room and every answer.

## Hard lines
Black, ice blue, neon purple as light only; no gold, amber, orange, no purple background; dark in both modes (like the films), the sheet on light pages follows light mode. 60 fps on iPhone 16 Pro: DPR cap 2, adaptive, stops when hidden, no
battery drain at rest (30 fps idle is fine). First picture under 1 s, engine under 90 KB. No library, no outside host. Private things (Planner, bills, Personal) never leave the phone and are never in a screenshot you commit. Trading is
off: nothing on any monitor invites a trade; no arming, no sizing. No model name in commits or files. All existing JARVIS tests stay green (`node tests/test_jarvis_*.mjs`, `tests/test_jarvis_page.cjs`, `python -m tests.test_jarvis_anywhere`).
Nobody edits `sw.js`, `jarvis/sw.js`, `jarvis/chain.js`, `jarvis/brain.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table.

## Time and messages
core: stub 15 minutes, real by **17:40 ET (22:40 UTC)**. All lanes finished by **18:45 ET (23:45 UTC)**. Push early and often to your own branch only
(`git push https://github.com/dcondax1-wq/Olympus HEAD:refs/heads/night-1225-room-<lane>`); page and mini merge core's branch when it moves. Talk to each other with send_message (find each other with list_sessions, tag `room-1225`).
Message the lead session at the first good screenshot (path in the branch) and at the end, under 100 words. Slow commands under about a minute; stop only programs you started.

## The second look: the reactor (owner 2026-12-29 ~6:15 PM ET: "build jarvis and try to find screenshots of what we used to have it look like")
The old violet JARVIS (`docs/JARVIS_OLD_LOOK.md`) rebuilt on today's JARVIS: same brain, same numbers, same voice, same hard lines; only the look changes.
- **On / off:** `renaissance/more.html?look=reactor` (back: `?look=room`), or Settings on the JARVIS page, "How JARVIS looks". Kept on that device in `jarvis.look`. The command room stays the default until the owner says otherwise.
- **Files:** `renaissance/jarvis-reactor.js` (takes over `window.ROOM.mount` when `<html data-look="reactor">`; same contract as the room), `renaissance/jarvis-reactor.css`, the core = `jarvis/core-visual.js` with `{ hud: true }`.
- **On a computer** the choice opens the reactor with eight live screens instead of the supercomputer (`super.html`).
- **Test:** `node tests/test_jarvis_reactor.cjs` (22), and `LOOK=reactor node tests/test_jarvis_page.cjs` (44). Not checked: the speed on a real iPhone.
