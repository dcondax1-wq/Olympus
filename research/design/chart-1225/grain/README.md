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
- Plans: ATLAS's own sweep-and-reclaim rule (`engine/second.py`, `sr_nyreclaim`) run on `data/NQ_5m.csv`. It covers this one ATLAS rule, not the EMA or MACD ones.
- History: the same rule on every session 2021-10-20 to 2026-12-22, costs in: 383 trades, 149 won, +0.156 of the risk per trade. That share of the goal zone's specks is lit.
- Before the turn there is no real entry yet, so a waiting plan is drawn with the usual stop (38 points, the median of the 383) and says "Usual risk"; once the level is swept it uses the actual low so far.
- The two dashed roads are as bright as their odds (39 and 61 in 100). In the replay neither is favoured before it happens.
- A speck starts to fall only after its volume has traded, and drifts for a moment before it settles exactly on its price.
- Glow follows the volume at each price. The files count big prints per bar only, not per price, so no single big trade is lit.
- The mock-up's specks are a drawing, not contracts. They leave the empty top left corner, where the bot's face will sit.
- The Dec 22 plan agrees with the plan lane's `mockups.json` (entry, stop, goal, $155.10 after costs).

## Files
`core.js` maths, no screen (atoms, packing, plan states). `gl.js` WebGL2: grains, mock-up, glow. `look.js` camera, clock, story, hands, words.
`build_data.py` makes `data.js`. The lead's live data needs `day.bars` with `cells`, `day.min` (1-minute path) and `day.mock`; see `build_data.py` for the fields.

## Checks
`node test_exact.js` (specks vs contracts, both days, all bar sizes), `node test_screen.js` (speck places read back from the GPU against the price axis, touch, words, reduced motion).
Not measured: speed on a real iPhone. The page lowers its own resolution, then drops the glow, if frames run slow.
