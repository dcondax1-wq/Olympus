# Live NQ price in the Olympus app (night-1225-chart-live)

## Your 3 steps (once)
1. **PC:** double-click `tools\bat\LIVE_LINK.bat`. If a Tailscale page opens, do what it says (install, sign in or Enable HTTPS), then double-click it again. It ends with a square code on the screen.
2. **iPhone:** install the free **Tailscale** app, sign in with the **same** account, turn it on.
3. **Olympus app:** open the chart, tap **Connect my PC**, tap **Scan the code**, point the phone at the PC's screen.

| Question | Answer |
|---|---|
| Cost | $0. Tailscale's free personal plan, your own NinjaTrader feed, no card, no new service |
| Needs | the PC on, NinjaTrader open, the bot server running, Tailscale on at both ends |
| PC memory / speed | measured on a test machine: about 11 MB more in the bot server and 0.6 to 0.75% of one core while the chart is open. Not asked = no work. A small helper runs for about a second when the chart opens |
| PC off | the chart shows the last recorded session and says so. It goes live by itself when the PC is back |
| Turn it off | phone: Connect my PC > Disconnect this phone. PC: `tools\bat\UNDO_LIVE_LINK.bat` |

Scan inside the Olympus app, not with the iPhone's Camera app: the Camera opens Safari, and iPhones keep Safari and an installed app apart. If that happens the page
offers **Copy the link**; in the app tap Connect my PC, then **Paste the link**.

## How it works (for Claude)
| Piece | File |
|---|---|
| The chart's one data source | `tools/web_public/nq/chartdata.js`: `ChartData.create({}).subscribe(fn)`, `start()`, `stop()`, `state()`, `open(day)`, `setMock(list)` |
| Connect page + camera code reader | `nq/pair.html`, `pair.js`, `pair.css`, `nq/vendor/jsqr.js` (loaded only for the camera) |
| The two market-data routes | `engine/chartlink.py`: `GET /api/chartlink/bars`, `GET /api/chartlink/now`, installed by `server.py` in a try |
| Today's bars with volume at price | `engine/livefp.py`: its low-priority child also writes `data/livefp/chart.json` (all hours) |
| The code on the PC | `scripts/live_link.ps1` (last step), `tools/chart_pair.py` -> `%USERPROFILE%\.olympus\chart_pair.html` |
| Switch | off until LIVE_LINK writes `%USERPROFILE%\.olympus\chartlink.json`; `LE_CHARTLINK=0` = off whatever the file says |
| Tests | `python -X utf8 -m tests.test_chartlink` (`--only=g` = the whole way in Chromium), `tests.test_chartdata`, `tests.test_live_link` |

- **Asking about once a second, not a held-open stream.** iOS freezes an app in the background and a held stream dies without a word (and keeps a slot on the PC). A short question either
  answers or does not. Each answer carries running totals, so a lost or repeated one changes nothing.
- **The state** is the shape in `docs/CHART_1225.md` plus `src` (`link` / `post` / `file`), `sym`, `link` + `linkWhy` (none, connecting, ok, lost, old, off, nodata). `mode` is `live` only when the PC answered in the
  last 5 s and the last trade is at most 60 s old. `v`, `d`, `cells` are null where only prices are known (evening hours of the session, replay days).
- **trades:** empty when live (the link carries no account data). On recorded days they are the bots' rules on that day's bars: `src: 'test'`, not fills.
- **PUBLIC_PRICES** in `nq/terminal.js` is untouched. The public candles are written here (never newer than 10 minutes) but off unless a page passes `publicPrices: 'delayed'`.

## Honest limits
- Proven here with made ticks, recorded data, the real `server.py`, Chromium and a fake Tailscale. **Not yet seen:** a real iPhone, the real PC, the real Tailscale. First check Monday.
- Chrome / Edge on a computer may ask for "local network" permission or block it. iPhone Safari has no such prompt today. On the PC use the dashboard at localhost.
- On the day the contract rolls, today's older bars can still be the old contract; the forming bar never mixes two.
- The first open on a busy day can take a minute or two until older bars of the day show their volume. Prices are there at once.

What can go wrong, and what stops it: `docs/CHART_LIVE_REDTEAM.md`.
