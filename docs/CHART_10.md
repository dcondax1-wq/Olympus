# Ten detailed charts (owner 2026-12-25 ~4:25 PM ET)

Owner, after seeing the first three looks (glass, grain, river): "Chart I want more detailed like 10 different ideas."
So: MORE DETAIL, and ten ideas that are really different from each other. He taps through ten playable previews on his iPhone 16 Pro and picks one (or parts of several).
Read first: `CLAUDE.md`, `docs/CHART_1225.md` (the data shape, what every look must do, the hard lines: all still valid), `docs/CHART_MOCKUPS.md` (the bot's plans).
Reuse freely: `research/design/chart-1225/{glass,grain,river}/` (data builders, planner wiring, touch, tests). Do not copy their look.

## What "detailed" means here (every idea has ALL of this, shown its own way)
1. The candles or price itself, exact, with a price axis, New York times and the last price readable in one second at arm's length.
2. Volume, and bought against sold (delta) for every 5 minutes; volume by price for the day, with the day's most traded price and the value area.
3. The day's fair price (VWAP) and the named levels: yesterday's high / low / close, overnight high / low, London high / low, first 30 minutes, the open. A swept level shows when it was swept.
4. The sessions (Asia, London, New York) and the news times of that day (`nq/hubs/news.json`, `nq/econ_calendar.json`).
5. ATLAS's plans from `nq/mockups.json` through `nq/planner_core.js`: the level, the entry, the risk below and the goal above with $ and points, BOTH roads with the setup's real odds
   (never one line to the target; `odds` or `size` null = draw no roads), how often it worked before (n, won, $ a trade), and the live state (waiting, close, on, won, lost, cancelled).
6. A reader: press and hold anywhere = the exact numbers of that spot (time, open, high, low, close, bought, sold, distance to the nearest level, what the plan would say).
7. Zoom changes the DETAIL, not just the size: far = the day's shape; middle = candles, volume, levels; close = bought / sold numbers at each price.
8. One small "what matters now" line in plain words, from the data ("Price is 31 points under Wednesday's high. Buyers won the last 3 bars.").
Detail must stay calm: one thing leads the eye, the rest waits until asked. If it looks crowded or like a stock trading terminal template, it failed. If it looks empty, it failed too.

## The ten ideas (one lane each, branch `night-1225-c10-<lane>`, folder `research/design/chart-1225/c10/<lane>/`)
| # | lane | the idea |
|---|---|---|
| 1 | cockpit | **The cockpit.** You sit in a pilot's seat: candles on the curved windshield, around it real instruments that belong to trading: a speed dial for how fast price moves against a normal minute, a bought / sold balance beam, the day's range used so far against the normal day, a radar of the nearest levels above and below with points to each, a countdown to the bar's close. The densest one, still readable. |
| 2 | xray | **The X-ray.** Candles are solid until you lean in; then each one turns transparent and you see its inside: every price with bought and sold numbers, the price where most traded, where one side overran the other three to one, where big volume did not move price. Pinch is the lens. A scanner bar sweeps the day. |
| 3 | heat | **The heat wall.** The whole day as a thermal picture: time across, price up, brightness = contracts traded there. Shelves of heavy trading stay glowing and price bounces off or breaks through them; thin air is dark. Fine candles ride on top. Say "traded volume": we have no order book, never call it resting orders. |
| 4 | peaks | **The mountain range.** The day in true 3D: time runs away from you, price goes left to right, height = volume traded. Ridges are fair prices, valleys are the thin zones price falls through; levels are glass walls through the land; the price is a light flying the route. Two fingers turn it; one tap gives the flat exact chart from above. |
| 5 | ghosts | **Ghost days.** Today's candles in the middle of the 20 recorded days that looked most like it so far (built by a script from `data/NQ_5m.csv`, method written down, only days before it, no look-ahead). Their paths run on as thin ghosts into the empty right side: a cloud of what really happened next, with the counts ("13 of 20 closed higher, middle move +84 points") and how little that proves. ATLAS's plan sits inside the cloud. |
| 6 | front | **The front line.** Every bar is a fight: buyers' territory and sellers' territory press against each other along the price; delta moves the front, big volume piles up as troops at a price, a level is a wall that holds or breaks. Tug of war totals for the bar, the hour and the day. Elegant, abstract, no soldiers, no guns. |
| 7 | blueprint | **The blueprint.** The chart as an engineer's drawing that draws and measures itself: thin precise lines, dimension arrows with points and $ (sweep depth, stop distance, reward), numbered call-outs that explain in one short sentence what happened and what the bot waits for next, a parts list at the side (the setup's record). The one that teaches. |
| 8 | dial | **The day dial.** 24 hours as a watch made of light: the hand is now, the ring is the clock (Asia, London, New York arcs, news as ticks), price runs around as a fine candle ring, volume as teeth outside, delta as the inner ring, levels as thin circles price touches. A tap unrolls the dial into the flat chart with the same marks. A masterpiece watch, not a pie chart. |
| 9 | tower | **The tower.** The same market on four glass floors at once: 1 hour, 15 minutes, 5 minutes, 1 minute, lined up in time. A level drops as a beam through all floors; where floors agree the beam gets bright, where they disagree it breaks. Swipe up and down through the floors; the plan stands on its own floor and shows on the others. |
| 10 | movie | **The day as a film.** A director for the chart: a camera moves through a rich, detailed chart by itself and cuts to what mattered (the overnight low, the open, the sweep, the turn, the plan, the result) with short captions and a chapter strip. 40 to 60 seconds, pause anywhere and you hold a full detailed chart you can explore. Every chapter comes from the data by rule, for any day. |

## Form (so he can compare)
- `index.html` (opens from a plain folder, all files beside it, under 2 MB in all), `poster.jpg` (804x1748, the best real frame), `shots/` (max 5 jpgs), `README.md` (10 lines: files, data, what is exact, what is not).
- Opens straight into something beautiful with the newest full recorded session (Wed 2026-12-23), plays by itself, then hands over to his fingers; a small play / pause and a day picker (at least 3 recorded days, one with
  a plan that won and one that lost). `?s=still` = first picture without motion. `window.look = { set(state) }`.
- Raw WebGL2 or canvas 2D, no library, no outside request. 60 fps on an iPhone 16 Pro: DPR cap 2, adaptive quality, draw only what changed, stop when hidden, first picture under a second. Works at 402x874 and 1440x900.
  Top left 64x64 px stays empty (the back button), bottom 34 px free of controls. Touch targets 44 px. Reduced motion = still picture, all numbers there.
- Colors: black world, ice blue for up, violet for down, white for now; shape differs too, not color alone. No gold, amber, orange, green / red pair. Words 13 px or more, contrast 4.5:1, plain English (no "VAH", "POC", "FVG": say "most traded price", "value area", "gap").
- Text never sits on candles. Trading is off: "Mock-up. Trading is off." small and readable by the plans. No button that arms, orders or sizes.
- The engine must be able to run later inside `nq/terminal.html` on live data in the `chartdata.js` shape: keep data, drawing and page in separate files.
- Exact numbers: a small test (`test_exact.js`) proves that ten random drawn values equal the data files. Look at your own screenshots at least 6 times and be hard: would a film studio and a professional trader both want this on their wall?

## Time and messages
First still picture (poster.jpg pushed) by **17:05 ET (22:05 UTC)**, moving and touchable by **17:50 ET**, finished by **18:50 ET (23:50 UTC)**. Push early and often to your own branch only
(`git push https://github.com/dcondax1-wq/Olympus HEAD:refs/heads/night-1225-c10-<lane>`). Message the lead session at the first poster, at the first playable version and at the end, under 80 words each: the commit, what works, what does not.
Slow commands under about a minute; stop only programs you started. No model name in commits or files. Never touch bot code, `sw.js`, `nq/terminal.*`, `tools/build_web_dashboard.py`.
