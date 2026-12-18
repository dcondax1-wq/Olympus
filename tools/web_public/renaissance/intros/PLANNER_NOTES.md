# Planner intros: three examples (day-1217-intro-planner)

Three full-screen intros for the Planner tab, for the owner to pick one. Each plays over `renaissance/planner.html` and ends on a
frame that is the page's own "Today" header, so the hand-off looks like one continuous shot. None of them is linked from any page yet:
the lead wires the chosen one (see "Wiring" below). Key frames (start, middle, end, light theme): `research/design/1217/intro_shots/planner-{a,b,c}-{1,2,3}.webp`.

| | Name | In plain words | Real data | Length |
|---|---|---|---|---|
| A | **Week unfolds** (`planner-a.html`) | This week's 7 days are dealt like cards and fanned out; today's card lifts forward, the rest fold away, and today's card opens into the planner page. | This week's real dates (Mon-Sun), today's real weekday and date. Days already gone are shown a little lighter. | 3.6 s |
| B | **Clock to day** (`planner-b.html`) | A 24-hour watch face: the hand sweeps from midnight to the time right now, the bots' trading windows draw in around the rim, then the dial unrolls into today's timeline and settles under "Today". | The real time now (read once), the 50K bot's entry hours and the NQ cash session for today in the phone's own time (the same source as the page's "Bots today": `plancore.botWindows`), the bot's name (`names.js`). Weekend: "Market closed today". | 4.2 s |
| C | **Ink and paper** | Warm paper under a soft light; a pen writes today's date by hand (each letter traced, then the ink fills), underlines it with a flourish, then the words lift off and become the page's header. | Today's real weekday, month and date. | 4.0 s |

No invented tasks, names or numbers anywhere; nothing from the owner's private planner data is read.

## How each one behaves (all three, shared code in `planner-kit.js`)
- Full screen (100vw x 100dvh, covers the notch), portrait first; checked at 390x844 and 1280x800.
- Skip (owner 2026-12-18): nothing on screen says skip (no button, no hint); three quick taps (each within 450 ms of the last, all inside
  1 s) or Esc / Space / Enter end it; one or two taps do nothing. The film itself is aria-hidden.
- Framed: sends `{dr:'intro-start', id}` on the first drawn frame and `{dr:'intro-done', id}` at the end or on a skip
  (targetOrigin `location.origin`). Measured over planner.html: start at 0.15-0.5 s, done at the film's length.
- Standalone: ends on the header frame with a "Play again" button.
- Reduced motion: draws nothing and sends intro-done at once. No WebGL, a failed build, or no first frame within 3 s: intro-done.
- `?theme=light|dark` (else the framing page's `data-theme`, else light). When framed it reads the page's real background colour and
  the real colours and positions of `#wcTitle` / `#wcSub`, so the last frame matches the page exactly in either theme (checked: the
  header area of the last frame vs the page underneath differs by 0 pixels in dark; in light only the search icon and tabs, which
  appear as the intro fades).
- Ending: the stage fades out in 0.32 s on the landing frame (the page's header on the page's background).
- Film mode `?rec=1`: `window.F(t)` draws exactly time t, `window.READY` once ready; `?at=2026-12-17T10:42` pins the date/time for
  repeatable films. Visuals never read Math.random / Date.now / performance.now (seeded rng + t).

## Performance
- One three.js renderer (from the repo, no CDN), device pixel ratio capped at 2. If frames 4-14 average over 24 ms the intro drops
  to the lite tier (dpr 1.25, quarter-size bloom, no MSAA). Everything (geometry, textures, render targets, the GL context) is
  disposed at the end.
- A: ~30 quads, bloom only in dark (on the highlighted edge). B: one instanced draw (~840 marks) + a few quads, bloom only in dark.
  C: one full-screen paper shader + 110 dust points (dark only); the handwriting is a 2D canvas layer (crisp type).
- Not measured on a real iPhone yet (only software WebGL here, which still ran every intro in real time).

## Wiring (for the lead; nothing is wired)
Copy data.html's intro block into planner.html with `src = 'intros/planner-X.html?theme=' + theme`. Give the frame box a
transparent background (the intro paints its own) and a fade of about 0.35 s on intro-done.

## Not done / notes
- B uses the bots' usual hours (no PC report inside the intro). ATLAS's window only shows on the page when the PC report is fresh,
  so it is not in the intro.
- C's pen glow follows the small italic words and the flourish exactly; on the big date number it is left off (the outline is traced
  but the browser cannot tell where along a letter the pen is).
- The dark planner is being built in another lane; dark was checked against a stand-in dark page (#0B0B0C background).
