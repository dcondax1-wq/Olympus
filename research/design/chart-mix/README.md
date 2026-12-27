# Five charts on one page (preview, Sat 12-26)

Owner 12-26: "Can we do a mix of ideas? ... Give 5 very good ideas", then "Visualize them ... I want accurate previews" and "I wanna see this 3D chart looking amazing on every device".
Private page: https://claude.ai/artifact/XQ2hc3Nb3EV95RG7jCjR9F (#desk, #next, #detect, #coach, #teach). Nothing is on the site: he picks a number first.

- `shared/` the frame, the chart, the candle reader (`shared/brain/reader.js`), the planner of ATLAS's rules. `desk/ next/ detect/ coach/ teach/` one mode each (`logic.js` = the words and numbers, `mode.js` = the look, `test.js` = its checks).
- NOT here on purpose: recorded prices and what was made from them (`shared/data.js`, `shared/nq_bars.js`, `next/hist.js`, `*/history.js`, `coach/data_coach.js` ...). This repo is public. They are inside the private page's own `data.js`; the `build_*.py` files make them again from the PC's recordings and `data/`.
- `pack/pack.py` puts it into four files (index.html, app.css, app.js, data.js); `pack/see.cjs` photographs every mode on nine screen sizes; `pack/states.cjs` taps through all five.
- Wiring after his pick: nq/terminal.html, live prices only over his private link ("Connect my PC" -> nq/pair.html), `Mock-up. Trading is off.` stays while trading is off. Hard lines: docs/CHART_1225.md on branch night-1225-chart-plan.
- Honest limits shown on the page: it explains candles, it does not predict the next one; the levels end like a coin flip (52 in 100 against 54 for a random price).
