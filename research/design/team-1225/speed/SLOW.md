# Slowest pages and the exact fix, per lane (t-speed, 12-24 19:40 ET, pc 1ae4cd7a)

Phone: 390 x 844 at 3x, CPU 4x slower, 4G. Budget: usable under 2 s, no freeze over 200 ms, 55+ fps. 56 pages measured, all open; the full
table is `pc_before.md`. PROVEN = the fix was made on a copy of the site and measured next to pc in the same minute. A `.patch` here applies with
`git apply research/design/team-1225/speed/<name>.patch` (then bump versions).

| # | page | lane | now | cause | fix | status |
|---|---|---|---|---|---|---|
| 1 | agency/factory/ | t-agency | usable 3.3 s, freeze 2.2 s, scroll 17 fps | `agency/factory/index.html:45` draw() builds all 4,821 cards at once, again on each key typed | 24 cards at a time, more near the end, typing waits 150 ms: `agency.patch` | PROVEN: 0.15 s, no freeze, 60 fps; search and filters give the same counts |
| 2 | nq/ | t-trading | usable 1.9 to 6.8 s (3 runs), freeze 0.8 to 0.9 s, 49 ms script per frame untouched, 970 KB, 157 files, layout shift 0.6 to 0.9 | `nq/index.html:343-350` starts pillars/hero.js, fx10, nq/motion3d, stage3d + deck3d and olympus/motion3d after load; the freezes sit in `olympus/motion3d.js:222` card() and `:253` cards() (style recalculated per card) | delete those loaders, keep the cinema hero as the one effect; reserve heights for the late cards | PROVEN for speed: freeze 890 -> 211 ms, script 49 -> 16 ms per frame, 970 -> 854 KB. NOT fixed by it: the layout shift (0.6 -> 1.6 in one run) |
| 3 | nq/replay.html | t-terminal | scroll 31 fps, 10 to 14 ms script per frame | `nq/replay.js:74` update() rebuilds clock, steps and totals every frame while playing | rebuild only when the bar changes: `terminal-replay.patch` | PROVEN: 31 -> 45 fps, 14 -> 6.5 ms |
| 4 | hubs/terrain | t-hubs-a | freeze 0.49 s | `s_terrain.js:41` makes a new Intl.DateTimeFormat for every 5-minute bar (called at :116) | one formatter for the file: `hubs-a-terrain.patch` | PROVEN: 487 -> 308 ms |
| 5 | first tap on every page with olympus.js + sfx (replay, call, journal, brains, nq ...) | t-feel | the first tap waits 160 to 230 ms | `olympus/sfx.js:181` ensureCtx() computes the 2.8 s reverb (makeIR :187) inside the tap | compute it 400 ms later: `feel-sfx.patch` | PROVEN on agency/call.html: 214 -> 102 ms |
| 6 | hubs/calendar | t-hubs-a | freeze 0.34 to 0.38 s | `s_calendar.js:13` new Intl.DateTimeFormat on each etParts() call | one formatter: `hubs-a-calendar.patch` | measured 344 -> 281 ms, together with a second change that is not in the patch |
| 7 | renaissance/brainview.html | t-dataroom | freeze 0.49 s | `brainview.js:133` makeLayout() (700 + 120 rounds) runs in one block, 265 ms of it | make it async and give the page a breath between steps 1 to 4 (`await new Promise(r => setTimeout(r))`), or store the finished layout in kgraph.json at build time | traced, fix not tried |
| 8 | renaissance/data.html | t-dataroom | 1,044 KB, freeze 0.28 s (painting) | the ten `hubs/poster-*.jpg` = 846 KB | save them again as JPEG quality 68, same 720 x 794 (tests check that size): 381 KB | size computed; check the look at 3x |
| 9 | renaissance/more.html | t-jarvis | 21 fps untouched here | `jarvis/hud.js:149` paint() draws 5 full-size layers 30 times a second; hiding that canvas = 60 fps | draw the still grid layer once on its own canvas; add no blur or second canvas over it | cause proven; a real iPhone GPU may already manage |
| 10 | nq/terminal.html, hubs/scout | t-terminal, t-hubs-b | 24 to 42 fps, 12 to 19 fps here | 3 to 3.6 Mpx canvases repainted every frame: `terminal.js:803`, `s_scout.js:1983` | replay and calm wall at 30 fps: scout `PERF.raf(loop, { always: true, fps: 30 })`; terminal `terminal-chart.patch` (stops measuring the canvas each draw, 24 -> 28 fps) | likely, needs his phone |

Also over budget: the other hubs (vol, brain, liquidity, gamma, twins, earnings, rates), graph.html and dataroom.html freeze 220 to 340 ms once, at
the first 3D frame. Most of that is shader compiling and the first upload, which here runs on the processor: not a verdict. **Tried and
rejected:** `renderer.compileAsync()` before the first frame (hubs.js) made gamma worse (usable 1.12 -> 1.59 s); taking `drawWeb` out of scout changed nothing.

Fine as they are: Home (0.5 s), Trading (0.5 s), MFFU, Bots HQ, Planner, Money, Personal, Agency and 27 more.

## What this machine cannot measure (no graphics card)
- How fast an iPhone draws 3D, blur and big canvases: here the processor does it, so those pages show 2 to 20 fps and that number means nothing.
  They are judged on script time only, with the draw calls switched off.
- 120 Hz, heat, Low Power Mode, Safari itself (this is Chromium), and video playback on the phone.
- The intro films: skipped (`?intro=0`), they belong to t-intros. Live PC data: the PC is off, so pages were measured in their resting state.
- The real answer for those: the built-in phone meter (`?meter=1`, or hold two fingers 1.5 s) on his iPhone.

Repeat: `python -X utf8 tools/speed_robot.py --jobs 2 --why` (about 15 min, all pages); against pc: `--before <pc copy>/tools/web_public --rounds 3 --check`.
