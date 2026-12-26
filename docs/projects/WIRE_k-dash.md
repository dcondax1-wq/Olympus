# Wire: k-dash (Kalshi Lab page)

- **Page:** `kalshilab/index.html`. Title "Kalshi Lab". Line: "Which Kalshi prices look wrong after costs. Paper only." Area: trading (back link and tab bar come from `renaissance/chrome.js`).
- **Tile:** next to the Kalshi one (Trading area + the Everything list).
- **Precache:** `kalshilab/index.html`, `kalshilab/kalshilab.css?v=1`, `kalshilab/js/app.js?v=1`, `kalshilab/js/charts.js?v=1`, `kalshilab/js/model.js?v=1`. Never precache `kalshilab/data/*`: the page must see new files.
  When a js file changes, bump `?v=` in index.html AND in the imports at the top of app.js and charts.js.
- **Data:** reads `kalshilab/data/{state,scan,paper,strategies,calib,sims}.json`, then the copy on the `pc` branch, and keeps the newer. Re-reads every 3 minutes while open.
- **Research summary:** `kalshilab/data/summary.md` if there is one, else `docs/kalshilab/EXECUTIVE_SUMMARY.md` on the `pc` branch. Nothing to do once k-edge is landed.
- **Test:** `python -m tests.test_k_dash` (under 30 s, no network). Made-up test numbers live in `tests/kalshilab_fixtures.py` only, never on the site.
- **Private:** his balance is typed on the phone (`localStorage 'kalshilab.equity'`) and only turns percents into dollars there.
- **Checked with the real files** of k-engine (13741fe2) and k-edge (67f48543) on Dec 25, about 19:05 ET. The engine's committed files write limits and chances as 0 to 1, its code now writes percents: the page reads both.
- **Open:** no paper bet has settled, so the equity, drop, return, rolling and expected-against-real charts were only seen with made-up test numbers. Not seen on a real iPhone (Chromium at 402x874 and 1440x900 only).
