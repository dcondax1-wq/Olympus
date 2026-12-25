# Look C: the river

Open `index.html` from the folder. It tells the story by itself; `?s=plan | sweep | on | won | lost | calm | wide | lean` opens a state, `&d=2026-12-04` another session.

**What the light means**
- Edges of the water = each bar's exact high and low, at the middle of the bar. Brightness = volume. Ice = buyers lead, violet = sellers lead, grey-white = bought / sold not recorded.
- Each thread carries the same share of the bar's contracts, so threads bunch at the prices where most traded. The sideways drift between bars is drawn, not data.
- The land = volume at price added up to that moment (nothing from later). The rock texture is decoration; its height is the volume.
- A level = a shoreline. The first trade through it sends one wave over it, once.
- Branches = ATLAS's level rule. The blue branch is as wide as the share of trades that won, the violet one as the share that lost. Under 10 past trades: thin, and it says so.

**What is exact and what is estimated**
- Before the sweep, entry and stop are not known yet. They say "about" / "near": the level plus or minus the median distance of all earlier trades on that side. From the signal on they are the rule's own numbers.
- Money is one micro, $1.90 costs and one tick on the stop. Won / lost counts carry heavier fills (`engine/costs.py`, 12 ticks in, 10 out on a stop).
- Inside a minute only open, high, low and close are recorded; the glide between them is drawn.
- Only ATLAS's level rule (`sr_nyreclaim`) is here, not its EMA and MACD rules: lane "plan" owns those.
- Bought / sold: Dec 22 and 23 only (the days with a public order-flow file). Dec 4 and 8 have volume, not sides.

**Files**: `core.js` maths and words (no page needed), `gl.js` WebGL2, `ui.js` page, fingers, story, `data.js` built by `tools/build_data.py`.
To plug in another feed, give `ui.js` the brief's shape plus `mins` (one-minute bars); `mock[].est` is `[[t, entry, stop, target, allowed]]`.

**Checks**: `node tests.js` (reads the drawn edges back from the pixels, looks for look-ahead, forbidden channels, text size), `node tools/touch.js DIR` (hold, pinch, drag, double tap, tap a level, reduced motion).
Not checked: speed on a real iPhone (the page lowers its own resolution if frames run late).
