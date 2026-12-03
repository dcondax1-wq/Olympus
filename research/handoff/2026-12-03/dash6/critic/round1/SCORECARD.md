# Critic round 1 — first v6 heads (10:10 ET)

Build: dash-frame ab2c4eea + accounts 12f7fff4, brain a05bce6e, chart cab0ffcb, cockpit 2cf04a8b, design 41f6d71c, gl fc311061, journal 824cb1c9,
market 938b96e8, perf b7f353a3, ports 8a937ff0, system ed06dfc6. 11 merged clean, 0 conflicts, 0 console errors (390 + 1440), 1 WebGL context.
Dock = Command · Trade · Accounts · Brain · Market · Ports · Journal · Perf · System (brief order, correct). Big step up from round 0.

## P0 (blocks everything else)
**The shared x-gl canvas is in the page flow.** v5.html loads x-gl.js (data-gl-js) but never x-gl.css, so `.nqgl-canvas` is `position: static`,
844 px tall, above the top bar. At 390, opening any section but Command puts the top bar at y=904 (a black screen first; `03-accounts-390-screen.png`
is all black) and the 3D views draw at the wrong rectangles (blank hero in Perf, blank 500 px card in Ports). Fix: frame loads x-gl.css next to
x-gl.js, or x-gl.js sets the canvas's fixed style inline (safer: both). Probe: `#nqfTop` top at scroll 0 must be < 70 px on every section.

| Section | R0 | R1 | One line |
|---|---|---|---|
| Command | 4 | 6 | Real overview now (Today · Accounts rings · Brain · Ports). Today hero = 330 px of grey bar + NO DATA; red banner still 3 lines |
| Trade | 3 | 7 | Countdown ring hero + ghost candles = right idea. Double kicker TRADE/TRADE; cockpit card 40 px narrower than chart |
| Accounts | 6 | 7 | 2x2 glass tiles + 3 rings per vault read well. Ring labels 9-10 px; 4 vaults x 3 rings = repetitive, needs hierarchy |
| Brain | — | 7 | Two 3D brains (LIT violet / ATLAS gold) = the most "2026" thing on the page. "nothing made up" prose; NY window countdown duplicates Trade |
| Market | 6 | 7 | Roll row is now one line; clock ring strong. Kicker stack MARKET / LIVE CONTEXT / Market; Bots row wraps 2 lines in green |
| Data Ports | — | 5 | Great hero "3 of 15 feeds live"; then a blank 500 px card (3D not drawing, P0) and red DOWN cards; STALE and DOWN same red |
| Journal | 5 | 6 | +$944 hero good. Hero card has a 200 px empty chart area; double kicker JOURNAL/JOURNAL |
| Perf | 6 | 6 | Tiles fixed (3-col glass, only $ coloured). Hero card 280 px empty (ribbon not drawing, P0); gold age pill ≠ shared chip |
| System | 4 | 5 | One empty state now. Grey placeholder bar under MACHINE HEALTH; 7-line prose paragraph at the bottom |

## Cross-section consistency
- Kicker doubled in Trade, Journal, Data Ports (frame kicker + lane kicker), tripled in Market. Rule: frame owns the kicker; lanes start at the title.
- Top bar differs: Command shows logo · ◎ · PC…; other sections add an empty "—" pill and NO DATA. "PC …" still truncated everywhere.
- Age chips: shared grey-dot chip now in Command/Trade/Accounts/Brain ("no report"), but Perf uses a gold "to Nov 27 · 6 days old" pill, Journal a gold
  "partial" line, Ports "age —". One chip everywhere.
- Empty placeholders: 3 different "no number" marks (grey bar in Command Today + System, "—" text, "– coming"). Pick "—" text only.
- v5.html still loads x-design.css?v=2 / x-design.js?v=2: confirm design's v6 tokens are actually what ships.
- Truth to qa: Journal "+$944 net of 5 trades" vs Perf "+$1,762, 7 trades" on the same screen pair, without saying why they differ.
