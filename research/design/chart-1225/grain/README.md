# The grain (chart look B)

Every 5-minute bar is built from the volume recorded at each price. One speck = a fixed number of contracts, always written on screen.
Violet left = sold, ice right = bought, thin candle in the middle. Open `index.html` from the folder.

| state | shows |
|---|---|
| none | the story, about 70 seconds: calm day, rewind, Tuesday plays, a plan is drawn, the level is swept, the trade reaches the goal, calm |
| `?s=plan` `on` `won` | Tuesday Dec 22: 10:13 (level swept), 10:16 (in the mock trade), 10:19 (goal reached) |
| `?s=calm` | last session, Wednesday Dec 23, 1-hour bars |
| `?s=wide` | all of Tuesday in 5-minute bars |

`window.look.set(state)` does the same from code.

## What is real
- Volume, bought / sold and open / high / low / close: `nq/of_strip.json` of Dec 22 (from this repo's history) and Dec 23. One GPU grain is 2 contracts on Dec 22
  (175,436 grains) and 1 contract on Dec 23 (233,893). Zooming changes how many contracts one speck stands for; the count is carried across prices, so a
  bar's specks per side equal contracts / contracts-per-speck within one.
- The price inside a forming bar follows the 1-minute bars. The recording holds totals per price and 5 minutes, **not single trades**: the landing order
  inside a bar, and high before low inside a minute, are only for show. The page says so (tap the speck line).
- Plans, sentences, dollars and win counts: the plan lane's `nq/mockups.json` read through its `planner_core.js` (branch night-1225-chart-plan, 6eb5399a; both copied, not edited).
  All of ATLAS's rules that are awake while volume was recorded (9:30 on) appear: New York turn-back and fading push. London pullback ends at 9:30, so it never shows in these two sessions.
- A plan changes only when a 5-minute bar closes. The second a level went or the goal was reached comes from the 1-minute path, so the goal shows at 10:17, not at the 10:20 bar close.
- The counts are the plan lane's `hist0` (up to before the replayed days, costs in): New York turn-back 144 won, 232 lost; fading push 78 won, 311 lost. That share of the goal zone's specks is lit.
- A plan the rules would refuse as it stands (too deep, goal too close) gets its line and sentence, never a goal or a road.
- The two dashed roads are as bright as their odds and end with their dollars and count. In the replay neither is favoured before it happens.
- A speck starts to fall only after its volume has traded, and drifts for a moment before it settles exactly on its price.
- Glow follows the volume at each price. The files count big prints per bar only, not per price, so no single big trade is lit.
- The mock-up, the sphere beside the words, the dust and the sparks (level taken, goal hit) are a drawing, not contracts. The top left corner stays empty for the bot's face.

## Files
`core.js` maths, no screen (atoms, packing). `plans.js` turns the plan lane's data into what is drawn. `gl.js` WebGL2: grains, mock-up, glow. `look.js` camera, clock, story, hands, words.
`build_data.py` makes `data.js`. The lead's live data needs `day.bars` with `cells`, `day.min` (1-minute path) and the mock-ups file; see `build_data.py` for the fields.

## Checks
`node test_exact.js` (specks vs contracts, both days, all bar sizes), `node test_plans.js` (every shown plan equals the plan lane's, never early), `node test_screen.js [402|1440|still]` (speck places read back from the GPU against the price axis, touch, words, reduced motion).
Not measured: speed on a real iPhone. The page lowers its own resolution, then drops the glow, if frames run slow.
