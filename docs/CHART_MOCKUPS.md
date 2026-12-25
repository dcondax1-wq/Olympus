# The bot's mock-ups on the chart (lane plan, 2026-12-25)

A drawing of what ATLAS's own rules see, for ONE micro. Never an order, an arming or a size.

| Piece | What it is |
|---|---|
| `tools/mockups_build.py` | runs the engine's own functions on the recorded bars, writes `nq/mockups.json` (nightly, end of `tools/forward_paper.py`, about 25 s; oldest days drop out above 148 KB) |
| `tools/web_public/nq/mockups.json` | the recorded sessions, the next session's 2-3 scenarios, each setup's record, the sentences (`say`) |
| `tools/web_public/nq/planner_core.js` | the same rules in plain JS (`window.PLANNER`, or `require` in node); no DOM, no fetch |
| `tests/test_mockups.py` + `tests/mockups_parity.cjs` | trades = the engine's; no look-ahead; JS = Python at every bar |

## Use it in a page
```js
const P = PLANNER.open(mockupsJson, tradingStateJson);   // renaissance/trading_state.json = the published pause
P.day('2026-12-22', T)        // mock-ups as known at unix second T: replay = call it again as T moves
P.levels('2026-12-22', T)     // levels known at T: {id, name, px, k, taken}
P.next()                      // {day, opens, missing, notes, mock}: show `missing` and `notes`
P.live(bars, {now, ones})     // {ok, mock, levels, src}: bars [t,o,h,l,c] since 18:00 ET, the last may be forming
P.badge(now)                  // "Mock-up. Trading is off." while the pause is on
```
A mock: `id, kind (sr|macd|ema), side, state (waiting|close|on|won|lost|cancelled), level, px, when (the sentence), entry, stop, target,
r, risk $, win $, usd (at the end), hist {n, won, avg, since, h1, h2, old, note}, about, tOn, tEnd, steps`.

- Two roads, never one line to the target: `odds {ok, won, n, per1, text}` = this setup's own record, costs in (`per1` = $ made per $1 risked).
  `ok: false` (under 30 cases) = show `text` ("Too few to say."), draw no odds. The odds belong to the setup, not to this one plan.
- `size {q, label, risk, win}` = $ at the bot's own size rule on `label` ("a new funded 25K"): an example, say the label. Real accounts differ
  with their room, which is private. `null` = the size rule would skip it. `risk` / `win` on the mock itself stay for 1 micro.
- A refused plan (`cancelled`, `deep`, `nogoal`) has `odds: null` and `size: null`: draw no roads.
- `about: true` = estimated numbers (the dip has not finished): draw a zone. False = the real plan.
- Key a drawing by day + id: ids repeat across days.
- On live data show `src` ("from last night's numbers"). `late: true` = the file is a session old: draw nothing, say it waits for tonight's file.
- `usd` carries the backtest's costs ($1.90 + 1 tick a market fill). `hist.avg` is at ATLAS's real, worse fills; `hist.test` is the backtest's.
- Zlarior: only as `PLANNER.LIT.label`, off by default. No Zlarior setups are in the file.
