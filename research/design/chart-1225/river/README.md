# Look C: the river

Open `index.html` from the folder. It tells the story by itself (the last session, calm, then Dec 4 plays, then calm again); `?s=plan | sweep | on | won | lost | calm | wide | lean` opens a state, `&d=2026-12-04` another session.

**What the light means**
- Edges of the water = each bar's exact high and low, at the middle of the bar. Brightness = volume. Ice = buyers lead, violet = sellers lead, grey-white = bought / sold not recorded.
- Each thread carries the same share of the bar's contracts, so threads bunch at the prices where most traded. The sideways drift between bars is drawn, not data.
- The land = volume at price added up to that moment (nothing from later). The rock texture is decoration; its height is the volume.
- A level = a shoreline. The first trade through it sends one wave over it, once.
- Water breaking through a level = the first trade beyond it. It happens once.
- Two dashed roads = what a plan could do, never one line to the goal. The blue one is as wide and bright as the share of trades that won, the violet one as the share that lost; each ends with its $. Replay draws nothing ahead of its own time.

**What is exact and what is estimated**
- Every mock-up comes from the shared planner (lane "plan"): `plans.js` is its `mockups.json`, `planner_core.js` its code, both unedited copies. All three ATLAS rules are in it: turn-back at a level, fading push, London pullback. The page never works out a trade itself.
- Until the signal, entry, stop and $ are "about": the planner uses the setup's usual stop. From the signal on they are the rule's own numbers. One micro, costs in.
- History is per rule, as the planner counts it, up to that date (turn-back on Dec 4: won 144 of 376 since 2021, +$9 a trade after costs).
- Closed: the plans shown are the planner's for the next session.  When wired live, pass the clock (`next(now)`) so an old file draws nothing.
- Inside a minute only open, high, low and close are recorded; the glide between them is drawn.
- Bought / sold: Dec 22 and 23 only (the days with a public order-flow file). Dec 4 and 8 have volume, not sides: there the pale tint only means up or down, and the reader says so.
- If price goes through a level inside a 5-minute bar, the page says ATLAS is waiting for the close.

**Files**: `core.js` maths and words (no page needed), `gl.js` WebGL2, `ui.js` page, fingers, story, `data.js` built by `tools/build_data.py`.
To plug in another feed: the brief's shape plus `mins` (one-minute bars, from 2 AM ET), and `RIVER_PLANS` = the planner's `mockups.json`. The 3D button tilts the view; flat is the exact one.

**Checks**: `node tests.js` (reads the drawn edges back from the pixels, looks for look-ahead, forbidden channels, text size), `node tools/touch.js DIR` (hold, pinch, drag, double tap, tap a level, reduced motion).
Not checked: speed on a real iPhone (the page lowers its own resolution if frames run late).
