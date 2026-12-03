=== DASH v6 "OLYMPUS DECK": the NQ dashboard, world-class edition (team of 15, lead = session_0157vZy9yroQd2RyVxNCbDwo) ===
OWNER (12-03, verbatim): "Launch tons more agents, you can make this look way better, it looks like 2000's. Everything you do should be highest quality possible, with 3D effects, and more organized. On the NQ dashboard we should have a brain, accounts section, data ports. Be creative."
GOAL: v5 works and tells the truth, but it LOOKS dated (flat boxes, walls of text). v6 = a 2026 pro trading command deck on an iPhone: depth, light, motion, 3D, clean hierarchy, one glance = the state of the money. Benchmarks for the bar: Apple Vision/visionOS glass, Linear, Robinhood Legend, TradingView mobile, a sci-fi HUD. Less text, more visual meaning; every number still real, with its age.

BASE: repo dcondax1-wq/Olympus. The v5 preview = branch dash-frame (nq/v5.html + x-frame.*) + the lane branches dash-<lane>. v6 work goes into the SAME preview page nq/v5.html (index.html stays untouched until the owner says "switch to v5"). Read: nq/v5.html, x-frame.js, x-design.*, your lane's x-<lane>.*, docs/ACCOUNT_RULES.md, scratch notes in research/handoff/2026-12-03/dash/.

PALETTE (owner rule): black depths, violet glow/outlines #9d59ee, bright gold accents #f1c14b, mint #77db89 for good, a clean red for bad. No cyan, brown, olive. $ first, R second.

SECTIONS (the new organization, the dock order): Command (overview) · Trade (cockpit + chart) · Accounts · Brain · Market · Data Ports · Journal · Perf · System.

TEAM (send_message to a teammate's session id directly for API questions; send decisions/conflicts to the lead):
 design   session_01EwJ4kPbNJG1w5Qs97Hkxyv  ART DIRECTOR: v6 design system (x-design v6)
 gl       (new, see roster msg)             ONE shared 3D engine (x-gl)
 brain    (new)                             Brain section (x-brain)
 ports    (new)                             Data Ports section (x-ports)
 motion   (new)                             performance + motion guardian
 critic   (new)                             design critic (screens + concrete fixes)
 frame    session_01EwJ4kQdPsAfCYb6FDoGWRJ  shell, dock, transitions, Command overview
 accounts session_01EwJ4kRvCRNYRJgnR2zTV52
 cockpit  session_01EwJ4kRBnGRdntxg1mX1wx1
 chart    session_01EwJ4kQd7EmTCbMp2WNDJ69
 market   session_01EwJ4kPhnFXZyjvUisTo6Tk
 perf     session_01EwJ4kPfbn8nbzFgNxQYKBN
 journal  session_01EwJ4kSdaKebCasSGTxBypn
 system   session_01EwJ4kQAapCbhEdbHMytX5h
 qa       session_01EwJ4kP1gFkRXvR1NXvmRG2  truth red-team

TIMELINE (ET): 11:15 design publishes x-design v6 (tokens, components, style-guide page nq/lab-style.html) AND gl publishes the x-gl API (nq/lab-gl.html). Lanes start restyling now from the brief below, then switch to the real tokens/API the moment they land (pull dash-design / dash-gl). 14:30 every lane pushes its v6 head + 390 screenshots. 15:00-16:00 critic + motion + qa rounds. ~16:30 the lead lands it into the preview and publishes. Report each head to the lead (short).

DESIGN LANGUAGE (design owns the details; everyone follows):
- Depth layers: a deep animated background (x-gl), glass panels (backdrop blur, violet rim light, gold hairline on focus), raised "hero" numbers. Cards tilt slightly in 3D with touch/gyro (CSS transform: perspective; off with reduced motion).
- Numbers: big tabular figures with a short odometer tick when they change; $ in white/mint/red, labels small caps muted. Max ~12 words of prose per card; detail behind a tap (sheet/expand).
- Icons: one custom SVG line icon set (design ships it). No emoji.
- Motion: 200-350 ms ease-out, springy dock, section transitions; nothing loops forever except the slow ambient background and live pulses.
- Ages everywhere: one tiny age chip style (live dot / "3 min" / STALE in red).

3D RULES (gl owns the engine):
- ONE WebGL context for the whole page: x-gl renders every 3D view into its element's rectangle on one shared canvas (scissor/viewport), pauses views off screen and when the tab is hidden, caps DPR at 2, uses three.js from nq/vendor or jarvis/three.module.min.js (vendored, no CDN). Lanes NEVER create their own WebGL context: they call NQX.gl.view(el, setupFn).
- CSS 3D (perspective, preserve-3d, layered shadows) is free to use for cards/flips/dock.
- Low-power mode + reduced motion + no WebGL = static posters/2D, still beautiful, never blank.

BUDGET v6 (motion enforces it): iPhone 390 px; first screen <= 600 KB and <= 40 requests; LCP < 2.0 s at 4x CPU throttle; scroll >= 55 fps at 4x throttle; no long task > 120 ms; CLS < 0.05; 1 WebGL context; lane js <= 80 KB (3D lanes <= 120 KB, excluding the shared three.js); taps >= 44 px; 0 console errors.

TRUTH (unchanged, qa enforces it): every number from real data with its age; one number lives in ONE place (account $ only in Accounts; the day $ in Command's hero comes from the same source as Accounts); stand-ins show "—", never a $ or a green verdict; no account ids/names/emails, no BLITZ (acctc / acctrb* / "BLITZ"); futures data only. Demo/fixture numbers must say DEMO.

FILES: your branch dash-<lane> (new lanes: dash-gl, dash-brain, dash-ports, dash-motion, dash-critic; branch them from origin/dash-frame). Touch only your files: nq/x-<lane>.js/.css, nq/lab-<lane>.html, tests/test_dash_<lane>.py, research/handoff/2026-12-03/dash6/<lane>/ (screenshots 390, deviceScaleFactor 2). Only frame edits v5.html / x-frame.*. Never edit nq/index.html, sw.js, tools/build_web_dashboard.py, jarvis/apps.js, the olympus.js APPS table, engine/, server.py, live_model*. Need a PC data field? Write it in your report; don't build it.
CODE: ES module or ES5-safe for Safari 16; textContent only; no new libraries except vendored ones and Google Fonts; no paid services. Tests: tests/test_dash_<lane>.py (Playwright Chromium pre-installed; chromium.launch() needs no options), python tests/smoke.py, then only your touched area. Never run test_win_scripts.
