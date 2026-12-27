# JARVIS on every page: the notes

Every page downloads the button before he taps it (under 12 KB, checked), so the long comments live here and not in the files.

## `jarvis/anywhere.js`

```
JARVIS ON EVERY PAGE (owner 2026-12-25). Loaded by renaissance/theme.js after the page is idle. This file = the round button and the sheet
(with anywhere.css and renaissance/jarvis-mini.js, the small machine, under 12 KB); on the tap: anywhere-ask.js (what he answers) and
anywhere-stage.js (the slice of the command room). No numbers and no network here.
window.JARVIS_ANY = { never(path), path, face(el, state), open(), close(), place(), point(), root }
  face(el, state): the machine in el, states idle | listen | think | answer | speak | alert. el.jm = what draws it (the small machine or the stage).
  point(x, y): tap any number (anywhere-point.js, loaded then); also a finger held on a number. busy = that is on, the button stays away
  sel = the words he had marked when he opened it. No spot without words near the corner: it slides half off the right edge (28 px stay), so it never sits on a line being read. At rest the button draws nothing.
  NEVER: the one list of pages without him (films, full-screen 3D, client pages, his own page). Test: tests/test_jarvis_anywhere.py
```

## `renaissance/jarvis-mini.js`

```
THE SMALL MACHINE (owner 2026-12-25, the command room): the same light rings around the same glass core as renaissance/jarvis-room.js, drawn
with canvas 2D: the 56 px button and the sheet (jarvis/anywhere*.js), tools/jarvis_deep/. No WebGL, no network, no numbers.
  JARVIS_MINI.mount(el, { size, calm }) -> m      a canvas inside el; size in CSS px (default: el's own width)
  m.set('idle'|'listen'|'think'|'answer'|'speak'|'alert'|'hard')     eased, any order, any time
  m.level(0..1)   his voice or JARVIS's       m.wake()   one slow turn, then still       m.free()
BATTERY: at rest nothing runs at all (no frame loop, no CSS animation). A turn lasts about 3 s and ends by itself; it never runs while hidden
or off the screen; 30 frames a second when small. Reduce Motion (or calm): one still picture per state.
The geometry (radii, tilt, gimbals) is the room's own, so the two look like one thing. Test: tests/test_jarvis_anywhere.py
```
