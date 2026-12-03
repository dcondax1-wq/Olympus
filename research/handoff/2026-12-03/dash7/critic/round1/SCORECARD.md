# Critic v7 round 1 — 13:33 ET, merged: origin/pc 780a811a + 16 heads (fixture = no-PC-report day)

dash7-{accounts 889be42e, brain 24d67256, chart 58f97d11, cockpit caf9308c, design 77b7bf84, features b8f09c67, film 5a111fc3, frame 61821779,
gl 95921e44, journal 2b1b4d2b, market fc676663, perf 32452d40, ports 7a10d495, system 1803ca93}, dash-core e355247a, dash-worlds 9ef1f12e.
0 console errors, 1 WebGL context, no sideways scroll, dock = the 11 v7 sections in brief order.
**Landing:** dash-core conflicts on tools/web_public/nq/v5.html (only frame may edit it) and payfan.json; dash7-frame conflicts with pc on v5.html;
lab/test files conflict for brain, chart, design, journal, market, perf (lane side taken).

Bar: would a sci-fi film art director put this on a starship bridge? Huge step from v6: Command now has a plasma core in a lit landscape with a sun,
Worlds has lit planets, Core a light fan out of a reactor, Journal a time tunnel, Ports a fiber bay, Market weather with rain.

| Screen | v7 | Biggest "still 2020 / broken" |
|---|---|---|
| Command | 7 | Day $ hero is a tiny grey bar above the core; orbit rings carry no account satellites (accounts are 4 flat chips under it) |
| Trade | 3 | **Cockpit renders as grey skeleton blocks (never fills)**; top half of the screen is loading placeholders |
| Accounts | 7 | Background mountains + a green particle stream show through/over the TODAY and NET tiles |
| Worlds | 7 | Sun glare sits on the 3-line mono caption (unreadable); bottom third of the stage dark/empty; Rapid #1 plate "—" |
| Brain | 8 | A gold arc/comet cuts across the Brain card and its title |
| Core | 8 | Terrain inside the fan card renders brown/olive (palette ban); "LIT eva" tab cut |
| Market | 8 | Rain streaks run over NORMAL and the expected-move text; glare on ±$634 |
| Ports | 8 | Brown terrain band at the top of the fiber bay |
| Journal | 8 | Time tunnel labels doubled/ghosted ("-$213" twice); SRC line is a mono wall |
| Perf | 7 | Gold arc crosses the title ("last Thu Dec 3" hidden); green particle stream over the ribbon |
| System | 4 | Half the screen is black void under one card; no server rack (brief: the PC as a glowing rack) |

## 5-line summary
1. v7 is a real jump: 8 of 11 screens now read as a sci-fi deck; 0 errors, 1 WebGL, dock correct.
2. P0: Trade's cockpit is stuck as grey skeleton blocks (cockpit/frame).
3. gl ambient draws OVER content: the gold session arc and a green particle stream cross titles, tiles and the Perf ribbon; terrain goes brown/olive behind glass (gl).
4. Empty space still: System (half screen void, no rack), Worlds stage bottom, Command day $ hero (tiny bar).
5. Top bar is still flat v6 pills (NO DATA / PC —): the first thing on every screen should be holo too (frame + design).
