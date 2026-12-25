# The day dial (idea 8)
Open `index.html` (plain folder). It plays by itself; `?s=still` = first picture, also `open flat plan on won lost close ondial lost2 news`. `window.look = { set(state), setData(feed) }`.
- **Read it:** ring = the day clockwise from 6 PM. Outside in: volume, hours and sessions, candles between the levels, bought / sold. Glow = volume by price. White hand = now.
- **Fingers:** drag turns the hand, hold reads a spot, tap or pinch apart unrolls it flat, pinch further = bought / sold at each price, pinch together rolls it up, double tap fits.
- **Files:** `data.js`, `plans.js` (made by `build_data.py`), `model.js` numbers, `gl.js` light (WebGL2), `dial.js` the chart, `app.js` the page, `planner_core.js` unedited copy.
- **Exact:** every candle, volume, level, bought / sold (Dec 22, 23 from 9:30), plan, $ and odds. `node test_exact.js`, `node test_touch.cjs touch|story|sizes|cards`.
- **Not exact:** volume by price spreads each minute's contracts evenly over its range. Inside a minute the glide is drawn. Plans marked "about" are the planner's estimates.
- **Not recorded:** bought / sold overnight and on Dec 4 and 8: small dots, and the page says so. Volume is MNQ, bought / sold is NQ.
- The two roads show how often this setup won and lost before, not a forecast; where they end in time means nothing. Dial candles are 15 minutes, teeth 5; the button changes both.
- The scheduled-news files hold nothing for Dec 8, 22 and 23; Dec 4 has the jobs report.
- Not checked: speed on a real iPhone (it lowers its own sharpness if frames run late).
