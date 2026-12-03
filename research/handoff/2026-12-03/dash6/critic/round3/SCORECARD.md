# Critic round 3 — newest heads merged locally (10:49 ET, fixture = "no PC report" day)

Heads: frame eeddbf8d, accounts 5706b9da, brain 37876396, chart 01d7c8c2, cockpit a8ea847a, design 0da3eeae, gl 117a7302, journal 080eeab5,
market 01e47863, motion 0dfaebc0, perf 596ab97e, ports 17e0ba5d, system cbd0e4ab. 0 console errors, 1 WebGL, no sideways scroll, top bar within 390.
**Landing note:** dash-accounts and dash-market conflict with dash-frame on their own lab/test files (lab-accounts.html, lab-market.html,
tests/test_dash_market.py) because the publish-2 commit ee10b891 bumped versions in them. Merged here with the lane side winning (-X theirs).

Fixed since round 2: serif titles (only left in frame's old #planCard/#dayCard inside Trade), top-bar overflow, emoji (now only on More),
Journal clipping + 3 tiles + timeline + why-line, Ports patch bay draws (3D map), Perf ribbon, System gap, Trade -1.0R.

| Section | R2 | R3 | One line |
|---|---|---|---|
| Command | 8 | 7 | Rings + mini particle brains + 6/15 good. Today hero empty (dot + grey bar, no "—"); red banner squeezed to 3 lines beside its button |
| Trade | 6 | 7 | Entry-window ring + chart waiting state (ghost, now-line) read well. Old serif plan/day cards below |
| Accounts | 8 | 8 | Funded room hero + tiles. "0 OF 4 ARMED" in gold while there is no report: should be "—" |
| Brain | 7 | 8 | Dimmed brains when silent = right. Command mini brains match |
| Market | 8 | 7 | Ring now shows two overlapping rings (CSS ring + gl ring offset): ghosted, washed out |
| Data Ports | 6 | 8 | Patch bay 3D map draws. Node labels ~10 px grey, low contrast; rows carry chip + pill (2 marks) |
| Journal | 5 | 8 | Fixed. Hero chip "STALE Nov 18" contradicts "19 trades ... to Dec 3" |
| Perf | 8 | 8 | Ribbon draws (gl), dimmer than the SVG poster was; filter fade works |
| System | 7 | 8 | Clean waiting state, normal row link, one-line read-only note |

## 3 most visible (for the 16:30 publish)
1. Market session ring is doubled (CSS ring + gl ring misaligned), the hero of Market looks blurry. (market + gl)
2. Command Today hero on a no-report day is an empty card (dot + grey bar) while Accounts shows "TODAY +$298 · last numbers shown". Pick one
   rule: both show last numbers with the age chip, or both "—". (frame + accounts; truth → qa)
3. Old v5 cards still in Trade (#planCard "The plan for today", #dayCard "The bots' day") bring back serif headings and prose. (frame)
