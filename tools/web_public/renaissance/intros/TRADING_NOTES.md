# Trading intros: three examples (day-1217-intro-trading)

The owner asked (12-17) for an intro made for each dashboard. These are three different ideas for **Trading**. Each one plays full screen
over `renaissance/trading.html`, then dissolves straight into the page. Nothing links them yet: the owner picks one, then the lead wires it.

Key frames (390x844 at 2x, WebP): `research/design/1217/intro_shots/trading-a-1..3.webp`, `-b-`, `-c-` (start, middle, end).

| | Name | For the owner (one line) | Length |
|---|---|---|---|
| A | **Summit rise** | Yesterday's NQ price draws itself as one glowing line, then the camera swings round and that line becomes the top of a snowy mountain range. The summit lands on the Trading page's own mountain peak. | 4.1 s |
| B | **Candle canyon** | You fly fast down a canyon whose two walls are the last 3 days of real NQ and ES candles, past a gate for each day. The floor lights up on the busiest bars. You stop on today's price. | 4.2 s |
| C | **Five bots wake** | Yesterday's price draws a glowing ring around today's NQ price. Then each of your accounts lights up one by one, showing its real state and $. The lights fly into the bot light at the top of the page. | 4.3 s |

## The real data each one uses
- **A**: `nq/dataroom.json` `nq1` (the last 1,440 one-minute closes). The ridge line and the mountain crest are those closes, sampled every 2nd minute. The faint contour lines sit on real 100-point NQ levels. The two ranges behind are the two sessions before it, from `nq5` 5-minute closes. The moving clock is each bar's own ET time. The price that flies into the header is the PC's live NQ price, from ren-live.js.
- **B**: `nq5` (left wall) and `es5` (right wall), about 828 bars each, so the last 3 sessions. Each candle is its own open, high, low and close on a dark pillar, so the wall's skyline is the price. The floor lights' width and glow are each bar's real NQ volume: about 5x the median volume makes it flare. The gates sit where each session starts (6 PM ET) and carry their real day. The live NQ price shows at the end.
- **C**: `nq1` closes wrapped into the ring, with ticks on each real hour. From the PC's live report (ren-live.js): the price, and each account's on / armed state (the PC's `ar` block). It also shows "in a trade" (the bot cards' position), the account name, and profit against its goal (the same goals the Data room uses: 50K eval $3,000, 25K eval $1,500, ATLAS's first payout $1,350). Room is shown only when the report carries it. The end pill says the real "n/m armed".
- **Missing numbers show nothing.** A price that is not there in 1.2 s is left out, and so are its labels. If there are no accounts, C says "Waiting for the PC report". The hidden paper bot is never shown: the kit uses `window.OLY_HIDDEN` or the Data room's own hide filter, and the file never names it. No account ids appear. Account names come from the PC report, with the bot's name from `names.js`.
- Prices: the shapes use the bars, but every price shown is the live one, because the bars' contract month can differ. Header text matches the page's own format (`NQ 27,596`).
- **Honest variance:** the PC report has two copies. The full live report lists every account (5 today); the slimmer cloud copy can arrive first and list only Zlarior and ATLAS. C shows whichever arrives inside the 1.2 s limit, so on some opens it shows 2 lights, not 5.

## How it plugs in (for the lead)
- `intros/trading-<a|b|c>.html?theme=dark|light`. Framed, it posts `{dr:'intro-start'}` on its first drawn frame and `{dr:'intro-done', id}` at the end, on three quick taps / Esc, or at once when there is reduced motion, no WebGL, no bars, or no frame within 3 s. Both go to `location.origin`.
- **The frame box must be transparent** (not black like data.html's `.dt-intro`). The intro dissolves itself over its last 0.32 s to transparent, so the page underneath shows through. Then the box can simply be removed on `intro-done`; a 0.3 s fade is harmless. A working harness: `intros/_handoff.html?id=trading-a&theme=dark` (the real trading.html in a frame, with the intro framed over it the data.html way). It is a dev test page, linked from nowhere.
- `?theme=light`: the last 0.36 s fades through the light page colour `#f3f2ef` (a guess: trading.html has no light theme yet), then dissolves. Change `PAGE_BG` in `trading-kit.js` if the real light colour differs.
- The hand-off targets are the page's measured spots: header `NQ …` at the column's left, 18 px down; bot-light dot 18 px in, 114 px down; the mountain peak at about 50% x 23.5% (portrait). The column is 24 px sides, 552 px max on wide screens. If trading.html's layout moves, these numbers move with it (A: `want`, C: `DOT`, all: `ctx.col()`).
- Film mode `?rec=1`: `window.F(t)` renders exactly t, and `window.READY` is set once data, scene and fonts are up. No rAF, Math.random or clock in any visual (seeded rng plus t). Frames were captured at t = 0, 0.4 … end.

## Perf
- One WebGLRenderer, EffectComposer and UnrealBloom (at half size), MSAA 4x when the GPU can do it on a phone. dpr is capped at 2. If the first frames are slow, a lite tier kicks in: dpr 1.25, bloom at quarter size, no MSAA. `?tier=lite` forces it. Everything is disposed after `intro-done`.
- A: one height field of about 1,600 x 81 vertices (lite 1,060 x 51) plus 3 lines. B: about 5,800 boxes as 7 instanced meshes (one draw call each). C: sprites plus about 10 lines. All three hit their time from the first drawn frame. On this container's software GL they run slowly (frames drop, the clock stays right). I could not test a real iPhone here.

## Checked
- Every example in `?rec=1` at 390x844, every 0.4 s, looked at frame by frame. There were four or more look-and-fix passes each, plus 1280x800 frames.
- Hand-off over the real trading.html (dark), and over the light page colour (light): it dissolves cleanly, the header label lands on the page's own, and the messages arrive in order.
- Reduced motion (done at once), three quick taps skip (owner 2026-12-18: no Skip button, no "tap to skip" anywhere; one or two taps do nothing), standalone Play again. No page errors. The only console errors are the 404s for `home.json` / `money/truth.json`, which are not in this checkout (trading.html gets the same here).
- The theme guard and the privacy guard tests pass.

## Unfinished / to know
- The light theme colour is a guess (see above). trading.html does not have a light mode yet.
- B's last candles are the busiest bars of the session, so they bloom bright at the end. That is intended (bloom on real volume), but it can be toned down in `heat()`.
- On a wide desktop, C's ring and roster are small: portrait comes first.
