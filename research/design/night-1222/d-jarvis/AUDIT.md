# Design wave 12-22, lane d-jarvis: JARVIS, planner, Agency / websites

Shots: `before/` and `after/`, 390 x 844, dark + light, 10 pages (`<page>_<theme>.png`). No page scrolls sideways at 390 px
before or after (the wide items are the scrolling chip / tab rows, on purpose).

| page | worst problems (before) | fix (after) |
|---|---|---|
| JARVIS `jarvis/index.html` | 4 effects at once on a phone: moving 3D sky + twinkling stars + spinning HUD + a scan sweep on every panel; scanlines behind the HUD text; 40+ labels under 13 px; Zlarior line cut off ("$1,544 to pass · $…") | stars twinkle and panels scan-sweep at Ultra only (2 of 4 effects gone at High); the 3D sky still moves (its rain / tilt / reactor are pinned by tests.test_jarvis_home on a phone: the owner decides sky vs HUD); no scanlines; HUD labels 13 px; the panel line wraps, so "$1,377 room" now shows |
| Agency tab `renaissance/agency.html` | 9,095 px long; 4 loud solid icon discs (purple / blue / green / orange) out-shout the numbers; 53 texts under 13 px | drafts and top leads start at 3 (was 5 / 6, "Show all" keeps every one): 7,550 px; one quiet tinted icon; captions, chips, scores 13 px (53 -> 8 small texts) |
| Websites HQ `agency/index.html` | each lead squeezed into a narrow column next to a tall Call button (5-line rows) | one card per lead, Call top right inside it, details full width: 7,325 -> 7,000 px |
| Planner `renaissance/planner.html` (Weekly Command) | the now-bead covered "3 AM" on the day arc; the saved note centred with its icon off on its own | hours sit under the arc ends; saved note left-aligned with the cards |
| Old planner `planner/`, Call copilot `agency/call.html`, Expert, Demos, Caller portal, Shortcuts | readable, no overflow; Call copilot long (forms + rules) | not changed this wave (next: fold Call copilot's "rules" and "You" forms behind a More) |
