=== DASH v7 "OLYMPUS 3000": the NQ deck, year-3000 edition (lead = session_0157vZy9yroQd2RyVxNCbDwo) ===
OWNER (12-03 10:50 ET, verbatim): "Looks like shit add effects 3D, UI, graphics it should look like the year 3000 with the code and looks to it. Get a huge team I want it done. Get a team on that a team adding features, adding super computers, worlds everything you can think of"
WHAT HE SAW: v6 live (nq/v5.html, le-public-v248): Command = flat glass boxes, a big -$424, 4 rings, 2 tiles, then half a screen of empty purple grid floor. Data Ports = a radial patch bay. Verdict: still a 2020 website. v7 must feel like a sci-fi command bridge from the year 3000 on an iPhone: depth you can fall into, light, particles, holograms, cinematic camera motion. Nothing flat, no empty floor, no walls of text. Every number still real, with its age.

BASE: repo dcondax1-wq/Olympus. Preview page nq/v5.html (index.html untouched until the owner says "switch to v5"). Lanes keep their branch dash-<lane> (new lanes: dash-worlds, dash-core, dash-features, branched from origin/dash-frame). Pull origin/dash-frame + origin/dash-gl + origin/dash-design often. Same file ownership, palette, truth and code rules as v6 (research/handoff/2026-12-03/dash6 notes; only frame edits v5.html / x-frame.*; never edit nq/index.html, sw.js, tools/build_web_dashboard.py, jarvis/apps.js, the olympus.js APPS table, engine/, server.py, live_model*).

THE v7 LOOK (design + gl own the details; everyone builds to it):
1. A WORLD, not a floor: the background is a living 3D NQ landscape (ridges = the real last-session NQ price path from the chart feed, glowing volume rivers, fog, god-rays, a horizon arc that is the session clock). Slow camera drift. The empty grid floor is banned.
2. HOLO PANELS: cards float at different depths as holographic glass: refraction/blur, an animated light that traces the card edge (conic sweep), HUD corner brackets, tiny mono micro-labels, a faint scan line when data refreshes. Parallax on scroll + gyro (off with reduced motion).
3. THE CORE: Command's hero is a 3D plasma reactor core whose colour/turbulence = the day's state (mint calm, red agitated, gold pulse = trade open); the day $ floats above it as raised light. Four orbital rings around it = the 4 accounts' progress (real %), each with a satellite; tap a ring -> Accounts.
4. POST-FX in the ONE shared WebGL context: bloom, slight chromatic edge, film grain, depth fog. DPR cap 2; low-power / reduced-motion / no-WebGL = beautiful posters, never blank.
5. DATA MATERIALIZES: numbers decode in (scramble -> value, 300 ms) when they change; mono font for data (Google Fonts: JetBrains Mono or Space Mono) + Space Grotesk for titles.
6. CINEMATIC NAV: each section is a "station" in the world; switching sections = a short camera flight/warp (250-400 ms), not a page swap. The dock is a floating holo bar.
7. Living data: Ports = fiber-optic cables with light pulses at each feed's real age; Brain = a neural net firing from the real decision log; Market = weather over the world (storm = VIX band); Perf = 3D equity ribbon; Journal = a trade-timeline tunnel; System = the PC as a glowing server rack.
NEW SECTIONS (dock order): Command · Trade · Accounts · Worlds · Brain · Core · Market · Ports · Journal · Perf · System.
 - WORLDS: the accounts as planets in orbit (size = balance, ring = drawdown room left, moons = payouts) around the NQ world; tap a planet -> its numbers. Real data only.
 - CORE (the supercomputer): a glowing compute core running the real simulations we already have (tools/fates/sim.py, payout / eval pass-odds research files): "N futures simulated: pass odds X%, median days to pass Y, payout $ fan" drawn as a fan of light paths. Numbers from files with their date; never invented.
 - FEATURES lane adds money features into the deck (real data only).

BUDGET v7 (motion enforces): iPhone 390 px; first screen <= 700 KB and <= 45 requests; LCP < 2.0 s at 4x CPU; no long task > 120 ms from our JS; CLS < 0.05; ONE WebGL context; heavy 3D loads after first paint; lane js <= 80 KB (3D lanes <= 140 KB excl. shared three.js); taps >= 44 px; 0 console errors.
TRUTH (qa enforces, unchanged): every number real with its age; one number lives in one place; stand-ins show "—"; no account ids/digits/names/emails, no BLITZ; futures data only; demo = DEMO. Decorative motion may be ambient, but anything that looks like data must BE data.

TIMELINE (ET, today): now start from this brief. 12:15 design publishes v7 tokens/components (nq/lab-style.html) and gl publishes the v7 engine API (post-FX, materials: plasma/holo/fiber/terrain, NQX.gl.station(name) camera flights) in research/handoff/2026-12-03/dash7/gl/API.md. 15:30 every lane pushes its v7 head + 390 screenshots (deviceScaleFactor 2) to research/handoff/2026-12-03/dash7/<lane>/. 15:30-16:45 critic + motion + qa rounds. ~17:15 the lead lands, ~17:30 publishes. Report heads to the lead in 3 lines (head, tests, what changed). Ask teammates directly (send_message to their session) for API questions; send decisions/conflicts to the lead.

TEAM:
 design   session_01EwJ4kPbNJG1w5Qs97Hkxyv   art director: v7 tokens, holo panel, edge sweep, HUD brackets, decode numbers, fonts
 gl       session_01EwJ4kTa3GvA7YMpDdaqmja   shared engine: post-FX, materials, terrain, station camera flights
 frame    session_01EwJ4kQdPsAfCYb6FDoGWRJ   shell, warp nav, holo dock, Command (core + orbit rings), wires Worlds/Core/Features
 worlds   (new)                              Worlds section + the background NQ landscape (with gl)
 core     (new)                              Core supercomputer section
 features (new)                              money features
 film     session_01EwJ4kR2uDqEhwMb3XtXZkQ   the 2-s first-visit boot sequence (from day-supercore)
 brain    session_01EwJ4kPR9dSotiVGQT5vyBH | ports session_01EwJ4kPokB97N7oiWr2g9aJ | cockpit session_01EwJ4kRBnGRdntxg1mX1wx1
 chart    session_01EwJ4kQd7EmTCbMp2WNDJ69 | accounts session_01EwJ4kRvCRNYRJgnR2zTV52 | market session_01EwJ4kPhnFXZyjvUisTo6Tk
 perf     session_01EwJ4kPfbn8nbzFgNxQYKBN | journal session_01EwJ4kSdaKebCasSGTxBypn | system session_01EwJ4kQAapCbhEdbHMytX5h
 motion   session_01EwJ4kTaxMQ8qfKbQXNdyNe   budget guardian | critic session_01EwJ4kPoVo7V34e3Lj2PwHy   the year-3000 bar | qa session_01EwJ4kP1gFkRXvR1NXvmRG2   truth
