# Look A: the glass chart
Open `index.html` (works from a plain folder). `?s=plan|sweep|on|won|calm|wide`; no `s` = the story. `&still` = no motion, `&dpr=2` pins the sharpness.

| file | what |
|---|---|
| `data.js` | made by `build_data.py`: recorded one-minute bars, levels, ATLAS's own trade from `engine/second.py` |
| `model.js` | the numbers: bars at any second of the day, volume at price, what a plan knew at that time; also takes the shared feed shape |
| `render.js` | raw WebGL2. World units are CSS pixels, so anything on the front face is exact when flat |
| `app.js` | camera, touch, words. `look.set(state)`, `look.setData(day or shared feed)` |
| `test_exact.js`, `test_hand.js` | `node <file>`: price to pixel under 1 px; touch, reader numbers, live feed |

Honest notes
- The Dec 2 trade is ATLAS's rules on recorded bars (a backtest trade), not a fill. History = `research/second/md_best.json`, costs in.
- Before the sweep the entry, stop and goal are estimates ("about"): the rule's smallest sweep (half an ATR), stop one tick beyond, goal one VIX day move or 8 to 1.
- Bar brightness = bought against sold where it was recorded (Dec 23, day session); elsewhere how much of the bar's range the body covers.
- Volume is MNQ contracts (data/SEAMS.md); bought / sold are NQ contracts. The reader names each.
- Volume at price spreads each minute's volume evenly over the prices it covered.
- Speed on a real iPhone is not measured: this machine has no graphics card. The page lowers its sharpness by itself when frames run slow.
