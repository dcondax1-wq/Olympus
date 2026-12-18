# JARVIS intros: three examples (day-1217-intro-jarvis)

The owner asked (12-17) for an intro made for each dashboard. These are the three for JARVIS. Each one plays full screen over the
JARVIS page and ends by landing exactly on the HUD's own reactor ring before a short fade, so the cut feels planned.
None of them is linked from any page yet: the owner picks one, then the lead wires it into `jarvis/index.html`.

Try them (phone or desktop):
- `renaissance/intros/jarvis-a.html`, `jarvis-b.html`, `jarvis-c.html` (add `?theme=light` for the light ending)
- Key frames (start, middle, end): `research/design/1217/intro_shots/jarvis-{a,b,c}-{1,2,3}.webp`

| | Name | In plain words | Length |
|---|---|---|---|
| A | **Reactor boot** | The reactor builds itself: a spark lights the core, the rings fly in from deep space in 3D and lock into place one by one, a radar scan sweeps round while the bot's status lines light up, then "Good afternoon" and the bot's status type out under it. | 4.2 s |
| B | **Voice** | A cloud of light pulls together into a glowing sphere that moves like a voice speaking. Each word of the greeting swells it and appears underneath as it is "said". Then the sphere shrinks into the reactor's core and the rings appear around it. | 4.1 s |
| C | **Neural link** | Streaks of light rush in from every edge and become a 3D network. Its five hubs are your apps (Trading, Money, Planner, Agency, Data) and signals run between them. The core flares, the network folds into the reactor's rings, and the greeting types out. | 4.3 s |

## Real data (house rule: real only, nothing missing is ever drawn)
All three read the same live model the JARVIS HUD shows:
- framed over a page that already has it (`window.parent.REN.last.m`): instant, the exact numbers on the HUD;
- else `renaissance/ren-live.js` (importing it draws this phone's kept copy first, then the PC's live report), waiting at most 1.2 s.

| | Uses |
|---|---|
| all | the greeting from the real New York time of day (read once at start); the systems line from the PC's live report: "Bot running · 5 of 5 armed" (`ops.bot`, `ops.armed`); the NQ price under the core, in the HUD's own spot |
| A | + a status log (bot running, bars fresh, N of N armed, NQ price) and the four live arcs filled from the HUD's own numbers (`jarvis/hud.js dataOf`: Zlarior room and pass mark, ATLAS to payout, bots armed, the window) |
| B | the spoken words are the greeting + the systems line |
| C | the Trading hub shows "N of N armed", the Data hub the NQ price |

No data in 1.2 s: only the greeting shows, no numbers and no systems line. No account ids, no owner name and never the hidden bot.

## How it works (for the lead)
- Shared kit `intros/jarvis-kit.js`: one three.js renderer + EffectComposer + UnrealBloomPass (MSAA x4 on WebGL2), three.js and the
  addons from the repo only (`jarvis/three.module.min.js`, `olympus/three-addons/`). Fonts: `jarvis/orbitron.woff2` + Rajdhani.
- Messages to the parent (framed only, `location.origin`, in try/catch): `{dr:'intro-start'}` on the first drawn frame,
  `{dr:'intro-done', id:'jarvis-a'|'b'|'c'}` when the closing fade **starts** (or on skip) so the page's own fade runs in parallel.
- Hand-off, BOTH JARVIS pages (lead 12-17): `renaissance/more.html` (the JARVIS tab, primary: the compact HUD, canvas 300 x 438 at
  top 165 on a 390 x 844 phone) and `jarvis/index.html` (the full JARVIS). Framed over either, the kit finds the HUD (`.jhud .jhud-cv`),
  its boot line and NQ readout in the parent and lands on them; both checked (dark + light), rings land on the HUD's rings, no console
  errors, and over more.html the numbers come straight from the page's own live model (start in ~0.6 s). Standalone: `?on=more`
  previews the more.html layout, no flag the full JARVIS layout.
- Hand-off detail: when framed over `jarvis/index.html`, the kit measures the HUD's canvas, boot line and NQ readout in the parent (same origin)
  and lands the reactor on them; standalone it uses the HUD's layout (measured 12-17: canvas 336 x 457 at top 124 on a 390 x 844 phone).
- Wiring advice: copy `renaissance/data.html`'s frame code, but give the box and the iframe a **transparent** background and a 0.35 s fade
  (data.html uses black, which would add a dip to black). Checked in a test harness over `jarvis/index.html` (dark and `?theme=light`):
  the rings land on the HUD's rings, messages arrive in order, no console errors from the intros.
- `?theme=light`: the last 0.4 s wipe through the light page colour `#eef2f6` (set in `PAGE_BG` in the kit), then fade. If the light-mode
  lane picks another background, change that one value. `?theme=dark` (default) ends on the HUD's black.
- Skip (owner 2026-12-18: "don't have the tap to skip showing ... if I tap 3 times then it skips with no message on the screen"): nothing
  on screen says skip (no button, no hint); three quick taps (each within 450 ms of the last, all inside 1 s) or Esc / Space / Enter end it;
  one or two taps do nothing. Standalone: "Play again" at the end. The rest is `aria-hidden`.
- Reduced motion: nothing drawn, `intro-done` at once. No WebGL, or no first frame within 3 s: `intro-done` at once.
- Film mode `?rec=1`: no requestAnimationFrame; `window.F(t)` draws exactly time t; `window.READY` once data + fonts are in.
  Visuals use only a seeded random and t (no Math.random / Date.now / performance.now in any frame).

## Perf
- devicePixelRatio capped at 2; bloom at half resolution. If the first frames are slow (6 frames over 26 ms within the first 30), it
  drops to the lite tier: dpr 1.25, bloom at 35 %, no MSAA. `?tier=lite` forces it.
- A: ONE merged mesh for every ring piece (each piece flies in inside the vertex shader), about 1,400 dust points; ~10 draw calls.
- B: 10,000 points (5,200 lite) moved entirely in the vertex shader; 72 voice bars on the CPU.
- C: 175 nodes (95 lite), a few hundred links, 560 light streaks (300 lite), 260 signal dots, all small buffers updated on the CPU (~4,000 vertices).
- Everything (geometries, materials, textures, render targets, the WebGL context) is disposed at the end.
- Checked here in software WebGL (no GPU), so I could not measure real iPhone fps; the heaviest part is B's 10,000 points with bloom,
  which the lite tier halves.

## Unfinished / to know
- The 404s for `home.json` and `money/truth.json` in local tests are files only the published site has (the JARVIS page shows the same
  404s locally); the intros still got live numbers from the PC report.
- The JARVIS light mode does not exist yet (another lane); the light ending is built to its expected pale background and should be
  checked once that lands.
- The existing OLYMPUS intro in `jarvis/index.html` is untouched; replacing it with the winner is the lead's wiring.
