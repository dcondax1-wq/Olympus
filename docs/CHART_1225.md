# The chart: creative, live, with the bot's mock-ups (owner 2026-12-25 ~3:15 PM ET)

Owner: "start making the chart look visually creative. It should have live up to date data. And the bot should do mock ups on the chart, in a nice cool
way with effects. Be creative about the chart. Visually attractive. With a lot of brain power."
The chart = `tools/web_public/nq/terminal.html` ("NQ chart: the one chart"). Today: a clean but ordinary canvas chart, replay of recorded sessions, live only
over the PC's private link (`docs/LIVE_DASHBOARD.md`). Trading is OFF until his own words: a mock-up is a drawing, never an order.

## One data shape for all lanes (`nq/chartdata.js`, lane live owns it; look lanes start with the file version)
```js
{ mode: 'live'|'delayed'|'last', asOf /* unix s */, words /* "Live, 1 s ago" | "Closed. Wednesday's session." */, day, tf: 5, tick: 0.25,
  bars: [{ t /* New York wall time as unix s */, o,h,l,c, v, d, cells: [[price, bought, sold]] | null }], last,
  levels: [{ id, name /* "Wednesday's high" */, px, side: 'above'|'below', taken /* t or null */ }], vwap: [[t, px]], profile: [[price, vol]],
  trades: [{ bot, side, tIn, in, stop, target, tOut, out, r }],                       // real or paper trades that day
  mock:   [{ id, bot: 'ATLAS', side: 'long'|'short', state: 'waiting'|'close'|'on'|'won'|'lost'|'cancelled', level, when /* plain words */, entry, stop, target,
             r /* reward per 1 risked */, risk /* $ for one micro */, win /* $ */, hist: { n, won, avgR, since } | null, tOn, tEnd }] }
```
Recorded sessions: `nq/of_strip.json` and the replay's own day files (volume bought / sold at each 2-point price per 5 minutes), `data/NQ_5m.csv`, `data/NQ_1m.csv`.

## Lanes (branch `night-1225-chart-<lane>`)
| lane | builds |
|---|---|
| glass | look A: the chart as a lit glass sculpture you can lean into |
| grain | look B: every speck of light is real contracts traded at that price |
| river | look C: price as a river of light through a landscape of volume, with branching futures |
| live | the live data: his phone gets the PC's prices privately inside the normal Olympus app |
| plan | the bot's mock-ups: what ATLAS would do, computed by its real rules, for every recorded session and for the next one |

## What each look must do (same for all three, so he can compare)
- A real, usable chart first: price axis, times in ET, the last price, pinch to zoom, drag, double-tap to fit, a press-and-hold reader (time, open, high, low, close, bought,
  sold), 5m / 15m / 1h, every number exact. If a trader cannot read the price in one second, the look failed.
- It moves like it is alive: a new price slides in (never jumps), bars grow as they form, a level that gets swept reacts once (light breaks out of it), big
  volume lands with weight. Every effect has a cause in the data. No shake, no beat pulse, no flashing, no confetti.
- The bot's mock-up is the star. It draws itself: the level it watches lights up, a ghost of the setup appears (the sweep, the turn back, the entry), then the risk below and the reward above
  open as volumes of light, a path runs to the target, and the words say it plainly: "If NQ dips under 27,585 and closes back above, ATLAS would buy 27,592. Risk $21, goal $118."
  Live states: waiting (faint), close (brighter as price nears), on (solid), won / lost / cancelled (it resolves and fades). Several plans at once stay readable; tap one to focus.
  Always marked "Mock-up. Trading is off." in small readable text while trading is off. Never a button that places, arms or sizes anything.
- A replay of the day (play, scrub) where the mock-ups live through the session, and a calm state when the market is closed.
- Raw WebGL2 or canvas, no library, 60 fps on an iPhone 16 Pro (DPR cap 2, adaptive), first picture under a second, reduced motion = still picture, works at 402x874
  and 1440x900. Dark world: ice blue and violet on black; up / down readable without red and green alone. No gold, amber, orange. Words at least 13 px, contrast 4.5:1.
- Standalone folder `research/design/chart-1225/<lane>/` with `index.html` (opens from a plain folder, data beside it), `poster.jpg` (1206x2622), `shots/` (max 6 jpgs). `?s=plan|on|won|calm|wide`
  opens a state; without it the page tells the story by itself: calm chart -> the day plays -> a plan appears -> price sweeps the level -> the trade runs to the target -> calm.
  Top left 64x64 px stays empty. `window.look = { set(state) }`. Module split so the engine can later run inside nq/terminal.html.
- Judge your own screenshots hard, at least 5 rounds. The bar is a film studio's trading screen, not a web demo.

## Hard lines
Never a made-up price, trade or odd: mock-ups come from the rules, history counts from a run with costs. No order, arming, sizing words. No real-time NQ price on the public site or in this public
repo: live data only over his private link. No account ids, names, emails; no bot called BLITZ. Bot code (server.py, engine/, tools/pc_report.py) only on a branch, never landed by you.
Nobody edits: `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table, `nq/terminal.*` (the lead wires after his pick).
Read `CLAUDE.md` first. Commit small, push often to your branch only (`git push https://github.com/dcondax1-wq/Olympus HEAD:night-1225-chart-<lane>`). First still picture in 30 minutes, first
moving version in 70, finished by **18:30 ET (23:30 UTC)**. Message the lead session at the first still and at the end (under 120 words). No model name in commits or files.
