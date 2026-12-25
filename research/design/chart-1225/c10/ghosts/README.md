# Ghost days
Open `index.html` (plain folder, no network). It asks at 10:30 AM on Wed Dec 23, then plays that day through the cloud. `?s=still|calm|end|plan|on|won|lost|wide|near|news|full`, or `window.look.set(name)`.
- **Files:** `core.js` numbers (page and node), `draw.js` picture (canvas 2D), `app.js` fingers and words. Data: `library.js` (1,270 full sessions), `days.js`, `plans.js`, `score.js`; `planner_core.js` is an unedited copy.
- **Rebuild:** `ghosts.py` (picks and scores the look-alikes; its header is the method), then `build_data.py`.
- **Ghosts:** the 20 earlier sessions with the smallest average gap to this one from 6 PM to now, lined up on the price now, sized by each day's own normal range. Only days before the shown one, only closed bars.
- **What they prove: almost nothing.** Last 500 sessions, asked at 10:30: majority right 53.2% (margin about 5), always saying "higher" 55.5%, 20 days picked blind 50.5%. Four other times of day: 48.6% to 51.6%.
- **Exact:** candles, levels, volume, bought / sold (Dec 22 and 23, New York hours only; NQ contracts, while volume is MNQ), the planner's plans and records.
- **Not exact:** ghosts are kept in whole points and drawn smoothed; volume by price, and "traded, about", spread each minute evenly over its prices. Inside a minute only open, high, low, close are real.
- **Right of the line** the clock runs narrower than on the left. The two plan roads are the setup's own record in 20 tries, not a forecast. Dec 23 is recorded until 3:10 PM.
- **Checks:** `node test_exact.js`, `node test_hand.js`. Not checked: speed on a real iPhone (sharpness drops by itself when frames run slow).
