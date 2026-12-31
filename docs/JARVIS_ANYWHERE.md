# JARVIS on every page: the notes

Every page downloads the button before he taps it (under 12 KB, checked), so the long comments live here and not in the files.

## `jarvis/anywhere.js`

```
JARVIS ON EVERY PAGE (owner 2026-12-25). Loaded by renaissance/theme.js after the page is idle. This file = the round button and the sheet
(with anywhere.css and renaissance/jarvis-mini.js, the small machine, under 12 KB); on the tap: anywhere-ask.js (what he answers) and
anywhere-stage.js (the slice of the reactor: the real core). No numbers and no network here.
window.JARVIS_ANY = { never(path), path, face(el, state), open(), close(), place(), point(), root }
  face(el, state): the machine in el, states idle | listen | think | answer | speak | alert. el.jm = what draws it (the small machine or the stage).
  point(x, y): tap any number (anywhere-point.js, loaded then); also a finger held on a number. busy = that is on, the button stays away
  sel = the words he had marked when he opened it. No spot without words near the corner: it slides half off the right edge (28 px stay), so it never sits on a line being read. At rest the button draws nothing.
  NEVER: the one list of pages without him (films, full-screen 3D, client pages, his own page). Test: tests/test_jarvis_anywhere.py
```

## `renaissance/jarvis-mini.js`

```
THE SMALL REACTOR (12-30: one look everywhere): the violet core, its pale ring and its dark ring as on the JARVIS page, drawn
with canvas 2D: the 56 px button and the sheet (jarvis/anywhere*.js), tools/jarvis_deep/. No WebGL, no network, no numbers.
  JARVIS_MINI.mount(el, { size, calm }) -> m      a canvas inside el; size in CSS px (default: el's own width)
  m.set('idle'|'listen'|'think'|'answer'|'speak'|'alert'|'hard')     eased, any order, any time
  m.level(0..1)   his voice or JARVIS's       m.wake()   one slow turn, then still       m.free()
BATTERY: at rest nothing runs at all (no frame loop, no CSS animation). A turn lasts about 3 s and ends by itself; it never runs while hidden
or off the screen; 30 frames a second when small. Reduce Motion (or calm): one still picture per state.
Red while he is heard, like the big core. Test: tests/test_jarvis_anywhere.py
```

## The voice side (2026-12-30)

| File | What it is |
|---|---|
| `jarvis/anywhere-do.js` | what he can DO on a page: mishearings, corrections, two commands in one sentence, scroll, tabs, links, filter, size, light. Presses tabs, links of this site, folded parts and search fields only; `DANGER` words are left alone |
| `jarvis/anywhere-house.js` | lights, music, warmth, scenes, alarm, the way home. `ROWS` is the one table; `jarvis/shortcuts.html` draws it. Kept in `jarvis.house.v1` |
| `jarvis/anywhere-wake.js` | "Hey JARVIS" and two claps while a page is open. Off until he says so. Keys `jarvis.wake` (word or claps), `jarvis.wake.net` = his yes to sound leaving the device |
| `jarvis/anywhere-ask.js` | `orders()` asks these three before the mind; the notice with Undo; the sign; driving mode |
| `renaissance/jarvis-voice.js` | the same house and the same switch on the JARVIS page (`around()`) |

- Holding the round button talks at once (`A.down`). After his first spoken words a tap on it listens at once too (`jarvis.any.voice`; `jarvis.any.listen` = `off` ends that).
- `A.close()` puts the page back where it was, so an action on the page closes the sheet first and acts after.
- A sentence heard with under 0.4 certainty is shown and asked first, never done.
- "Bigger" enlarges the parts of `main` except its header, so nothing leaves the screen sideways.
- A web page is not told whether a shortcut worked: he says "Asking your phone", never "done".
- Tests: `node tests/test_commands_lines.mjs`, `node tests/commands_voice.cjs [folder for pictures]`, `node tests/commands_siri.cjs`.

## The last thing he set (`jarvis/act-thread.js`)
"Set a timer for 10 minutes", "nah make it 15", "how long is left", "cancel it": one small memory of what "it" is, asked before the rules and before any AI. It knows timers, alarms, lights, dark or light, music, a text, the way somewhere, his speed, a waiting note and his Mac. Trades, bots and accounts are never "it": after a word about them this file stays out and the refusals answer. "Never mind" ends a timer only straight after it was set. Tests: `tests/test_jarvis_thread.mjs`, `tests/commands_voice.cjs` (thread), `tests/test_jarvis_talk.cjs do`.
