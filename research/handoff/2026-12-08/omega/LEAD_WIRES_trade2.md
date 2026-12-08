# LEAD WIRES: screen helper TRADE, round 2 (branch night-omega-trade2)

New files: `omega/hades.html`, `hades.css?v=1`, `hades.js?v=1`, `omega/hadesdata.js`, `omega/ribbon3d.js`.
Changed files: `omega/titan.html` (now loads titan.css?v=2 and titan.js?v=2), `titan.css`, `titan.js`.
Test: `tests/test_omega_trade2.py` (20 checks, about 20 s, no network).

## 1. sw.js (app dir / precache)
- Add omega/hades.html, hades.css?v=1, hades.js?v=1, omega/hadesdata.js and omega/data/nemesis.json (the page's only data file).
- Bump titan.css and titan.js to ?v=2.
- `omega/ribbon3d.js` is fetched only when the owner taps 3D. Precache it or not, as you prefer.

## 2. Publishing
- Hades reads `omega/data/nemesis.json` through the kit's getJSON (ROOT + 'omega/data/nemesis.json').
- Make sure the publish step copies `omega/data/` to the site. Without that file the page shows "waiting for data" everywhere, with no numbers.
- The backtest size is not in nemesis.json: LIT at $800 risk up to a 20-pt stop, ATLAS at $250 a trade. The page states it from research/atomic/ROUND2.md, with the source named.
- If the research job adds a `size` field to nemesis.json, the page uses that field instead.

## 3. Navigation and catalog
- Hades uses nav `trading`. Its back link goes to Titan.
- Titan has a "How tough are the bots? ›" card under Bots that links to hades.html.
- Catalog / map row: Hades | Trading | `omega/hades.html` | How tough are the live bots? Stress tests (worse fills, late entries, missed trades, costs, settings), overfitting, regimes, forecast. Backtest research, not money.
- run_area: add `AREAS["olympus"].append("omega_trade2")`.

## 4. Titan 3D ribbon (directive §38)
- The 3D chip appears only when OlyPerf tier is 'full', and only in Immersive. It is off by default and never remembered.
- It draws the same bars as the flat chart's current view: real OHLC candles plus a translucent band through the closes. It uses plain WebGL through OlyPerf.gl, draws only on demand, and turns by a sideways drag.
- It falls back to the flat chart, with a note, when there is no WebGL, when the context is lost, or when the tier drops.
