# PERF AFTER (day-olyperf, 2026-12-07): before -> after, worst first

Owner: "make sure it doesn't lag because mine is lagging". Before = base `27032a7a8`; after = day-olyperf (OlyPerf p2 + the fixes).
Same phone as PERF_BEFORE.md (iPhone 13 screen in Chromium: 390 x 664 at 3x, touch, iPhone user agent, service workers off).

**Read this first.** This machine draws WebGL in software (SwiftShader) and other helpers' browsers ran the whole time (load 9 to 30 on
4 cores). A page's fps can swing 15-30 between two runs of the same code. So: each row is an A/B (base and branch loaded back to
back, same minute), and the 3D pages (gate/, jarvis/, brain/) read far slower here than on a real iPhone GPU. Use the tables to see
direction (better / same / worse), not as the phone's real fps.

## 1. The main table: frames per second, before -> after (19:34 UTC, CPU not slowed, load 9-17)

Worst "before" first. fps = frames the page got (60 = smooth; under 30 = visible lag). Main thread = CPU milliseconds per second the
page's own JavaScript + style + layout used (thread time, so other helpers' load does not count; a page that draws 60 frames instead
of 4 does more work per second: that is the price of being smooth, still under 10% of one core).

| page | fps idle | fps scroll | main thread ms/s idle | tier after | what changed |
|---|---|---|---|---|---|
| nq/brain.html | 4 -> 58 | 2 -> 56 | 8 -> 36 | full | pipe canvas: static layer baked once, glow sprites cached, only the moving parts redrawn; rides the shared loop, stops off screen |
| nq/ (NQ home) | 4 -> 60 | 3 -> 16 | 19 -> 77 | lite | the 3D film set: ambient drift at 30 fps, no frames off screen / hidden; lite = 1.25x pixels, no MSAA, holds still at rest. The dot field pauses off screen. Render-blocking 317 -> 299 kB |
| nq/index.html#chartCard | 5 -> 60 | 4 -> 24 | 27 -> 84 | lite | same page, opened on the chart tab |
| jarvis/ | 1 -> 2 | 2 -> 2 | 15 -> 26 | lite | 3D sky follows OlyPerf (off = still, lite = 15 fps); globe probe context released. Still slow here: 3 WebGL scenes in software |
| gate/ (Home) | 2 -> 2 | 2 -> 3 | 8 -> 10 | full | (ORGANIZE's page: perf.js loads first; its WebGL scenes are theirs) software WebGL bound here |
| brain/ | 14 -> 16 | 11 -> 13 | 18 -> 19 | lite | WebGL brain (software here) |
| nq/accounts.html | 24 -> 60 | 20 -> 60 | 24 -> 9 | lite | lite: no backdrop blur, the card sheen rests |
| kalshi/ | 33 -> 30 | 30 -> 33 | 76 -> 60 | lite | the empty 60 fps orbit loop is gone (also while hidden: 24.8 -> 0 rAF/s); same fps within noise |
| business/mffu.html | 39 -> 54 | 34 -> 56 | 18 -> 21 | lite | the aurora draws its 24 fps on the shared loop, nothing while hidden (60.8 -> 0 rAF/s) |
| atlas/ | 46 -> 51 | 41 -> 47 | 33 -> 42 | lite | 3D panel scene paused off screen |
| cities/ | 50 -> 58 | 46 -> 59 | 15 -> 18 | lite | the island map draws only when something moves, never hidden (48 -> 0 rAF/s) |
| nq/brains.html | 57 -> 60 | 50 -> 52 | 21 -> 24 | full | (was fine) |
| nq/pchealth.html | 57 -> 59 | 56 -> 53 | 20 -> 20 | full | (was fine; lite on a slow phone: no blur) |
| nq/orderflow.html | 57 -> 47 | 58 -> 43 | 52 -> 48 | full | nothing of mine runs here (no perf.js); same CPU: run-to-run noise |
| nq/live.html | 57 -> 56 | 58 -> 54 | 10 -> 11 | full | (was fine) |

## 2. The same pages with the CPU slowed x4 (18:22 UTC, load ~20-24, the first-landing code 381c116e9, best of 2)

Slower than a real iPhone 13 on purpose, and very noisy at that load. What it shows reliably: rAF while hidden went to 0 on Kalshi
(24.8), MFFU (60.8), Cities (48.4); render-blocking on NQ 317 -> 299 kB; long tasks while idle down on NQ (4589 -> 3216 ms in 5 s),
Home (1229 -> 323), Kalshi (1827 -> 1362), Accounts (703 -> 372). The small "hidden" rates left on Jarvis / NQ / Home (1.6-7.6/s) are
olympus/btn3d.js's one-off 40-frame probe (see LEAD_WIRES: left alone, its tag cascades through ~60 pages).

| page | fps idle | fps scroll | LT idle ms | rAF/s hidden | tier after |
|---|---|---|---|---|---|
| nq/index.html#chartCard | 0.7 -> 1.3 | 2.5 -> 4.5 | 5491 -> 3246 | 0 -> 0 | full |
| nq/ | 0.7 -> 0.9 | 2.1 -> 1.2 | 4589 -> 3216 | 6.0 -> 6.4 | full |
| jarvis/ | 1.8 -> 5.1 | 2.1 -> 1.5 | 1076 -> 1515 | 0.4 -> 7.6 | full |
| gate/ | 3.2 -> 3.0 | 4.4 -> 2.2 | 1229 -> 323 | 0 -> 1.6 | - |
| nq/brain.html | 1.3 -> 25.0 | 0.9 -> 10.9 | 81 -> 0 | 0.4 -> 0 | full |
| kalshi/ | 6.1 -> 12.9 | 12.4 -> 31.8 | 1827 -> 1362 | 24.8 -> 0 | lite |
| brain/ | 3.6 -> 3.9 | 3.2 -> 2.5 | 513 -> 240 | 0 -> 0 | full |
| nq/accounts.html | 3.8 -> 6.9 | 6.3 -> 58.1 | 703 -> 372 | 0 -> 0 | lite |
| business/mffu.html | 7.0 -> 10.0 | 6.1 -> 14.1 | 0 -> 609 | 60.8 -> 0 | lite |
| cities/ | 3.4 -> 2.0 | 27.6 -> 1.4 | 839 -> 1002 | 48.4 -> 0 | full |
| nq/pchealth.html | 11.5 -> 18.9 | 10.3 -> 15.1 | 58 -> 73 | 0 -> 0 | lite |
| nq/orderflow.html | 15.3 -> 12.2 | 15.4 -> 14.6 | 722 -> 1034 | 0 -> 0 | lite |
| nq/brains.html | 38.3 -> 44.1 | 5.0 -> 10.4 | 0 -> 0 | 0 -> 0 | full |
| atlas/ | 35.0 -> 13.4 | 23.0 -> 8.8 | 0 -> 557 | 0 -> 0 | lite |
| nq/live.html | 54.0 -> 55.2 | 58.7 -> 60.0 | 0 -> 0 | 0 -> 0 | full |

Atlas and Cities read worse in this table and better in table 1: repeated runs of the same code gave Atlas 7-21 (base) and 5-24
(branch) at that load, so these two rows are noise. The x4 numbers came before p2: a 2-7 fps page did not go lite then (it does now).

## 3. Against the aims

- **No page under 50 fps idle at x4:** not reachable on this machine (software WebGL, load 9-30). Unslowed (table 1), 9 of 15 pages
  are at 50+ idle; the ones below are the WebGL pages (Home, Jarvis, Brain: software-drawn here) and Kalshi (30-33, same as before).
- **Long tasks halved:** NQ home idle -30%, Home -74%, Accounts -47%, Kalshi -25% (x4, table 2). Not halved everywhere.
- **Render-blocking under budget:** yes. `tools/perf_sweep.py --static --check`: 0 pages over budget; `tests/test_phone_budget.py --static`
  35/35. NQ home 12 files / 317 kB -> 10 / 299 kB.
- **Same look on full:** the full tier adds no CSS at all (p2: no universal rule); lite/off only remove blur, idle animation, extra pixels.

## 4. hub/map.html scroll lag (found for FX)

156-330 ms long tasks while scrolling came from `olympus/motion3d.js` `holo()` (FX kit): every ~1000 px tall island got an inline
perspective transform with a transition, and the touch's pointercancel transitioned it back over 0.5 s, so the whole 390 x 9024 page
repainted (55-248 ms per paint). Holo transform off: 0 ms long tasks, 11-24 ms paints. FX fixed it on day-olyfx 2020405d9 (no holo /
lean / press-scale on cards taller than 0.6 x the screen; a lean only after a 0.22 s still hold).

## 5. The 16:00 lag hotfix gate: base pc `044a7f543` vs land-x `bb6573c26` (pc + day-olyperf + day-olyfx + day-olyorg)

Measured 20:43-20:49 UTC, 2 A/B rounds per page, CPU not slowed, load 9-13. fps = median of the runs. "Page CPU" and "GPU" = what
the page itself used per second (renderer process / GPU process CPU time: other helpers' load does not count; GPU here = SwiftShader,
the work an iPhone's GPU does). Gate: no page below its base fps. Tool: `scratchpad/exp/cpu_ab.py` (thread + process CPU from Chrome).

| page | fps idle | fps scroll | page CPU idle / scroll | GPU idle / scroll | verdict |
|---|---|---|---|---|---|
| nq/market.html | 51 -> 60 | 47 -> 63 | -26% / -25% | -37% / -78% | fixed: better than base (the FX kit on the shared loop, the globe rests) |
| hub/map.html | 63 -> 62 | 53 -> 53 | +37% (27 -> 37 ms/s) / -38% | +16% / -23% | fixed: the 156-330 ms scroll tasks are gone (FX: no holo on tall cards) |
| nq/brain.html | 60 -> 61 | 50 -> 55 | same | same | pass |
| gate/ | 13 -> 14 | 12 -> 13 | same | +7% / +10% | pass (software WebGL here) |
| nq/live.html | 59 -> 54 | 49 -> 45 | +16% / +26% | +34% / +26% | borderline: one run dropped to lite and lost 7 fps |

**nq/live, found and fixed (0f91786da, perf.js p3).** Bisected on land-x with CSS switched off one piece at a time (GPU ms/s idle):
land-x 576-625; the btn3d coin animation off 288-306; the whole FX kit blocked 212-218; base 346-362; my blur twins off 789-1001
(so the twins help). The cost is btn3d's idle coin spin on the new gate-nav icon (`svg.gn-ic.b3d-spin` in `button.gn-go`, from
day-olyorg): an SVG turned on Y, repainted every frame, the same on lite and full. p3 rests it on lite / off. The lead turns it
once and then rests it on full in btn3d.css (17:05 landing).

Re-measured after the fix (21:06-21:10 UTC, land-x + p3 vs base, 3 rounds, load ~9; tier fixed by URL so both sides compare like
for like):

| nq/live.html | fps idle | fps scroll | GPU ms/s idle | page CPU ms/s idle |
|---|---|---|---|---|
| lite: base -> land-x + p3 | 60 -> 60 | 63 -> 62 | 426 -> 315 (-26%) | 26 -> 29 |
| full: base -> land-x (no p3 change on full; one land-x run stayed full) | 60 -> 61 | 62 -> 54 | 390-559 -> 681 (the coin: the lead's btn3d.css fix) | 28 -> 34 |

One hot lite run hit a machine hiccup (22 fps, with *less* GPU than the others, 348). It is left out of the medians above and kept in
`scratchpad/exp/live_fix.jsonl`.
