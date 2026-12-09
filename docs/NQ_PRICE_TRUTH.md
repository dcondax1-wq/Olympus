# NQ price truth (PROJECT ASCEND 3.1-3.3, day-ascend-chart 2026-12-09)

Short version: the owner's screenshot (headline **26,431.25**, chart **~26,734**) was **not a contract roll**. Both numbers were the
same contract (**MNQ 12-26 · Dec**). The headline was the PC's price at **23:14 ET** on Mon Dec 8; the chart's last bar was **15:45 ET**
the same day. NQ fell 302.75 points in those 7.5 hours. The page showed the two numbers without their times, and the chart hid the
newer price.

## 1. Root cause, with evidence

### Where each number comes from

| Figure on screen | Source | Code |
|---|---|---|
| Headline price ("NQ 26,431.25", live page "Price now", Brain-now, Home hero) | the PC's **status post** `price` on the public ntfy status topic, every 15 min (10 in RTH), around the clock | `engine/lit_live.py` state `price` (LIT's last bar close) -> `engine/live_publish.py:184` -> `tools/pc_report.py full()` (`"price": L.get("price")`) -> `nq/nqbars.js pcNow()`, `nq/livecore.js price()`, `nq/marketcore.js tick()` |
| Chart candles + the gold last-price tag on the price axis (26,734), the 3D ribbon's "NQ 26,734" | the PC's **chart post** (`le-bars`, 180 five-minute bars) on the `-bars` topic | `tools/pc_report.py pack_bars / bars_due` -> `nq/nqchartfeed.js` -> `nq/nqbars.js unpack/model` -> `nq/nqchart.js`, `nq/cinema.js` |

Both read the **same** NinjaTrader files: `tools/pc_report.py bar_files()` and LIT both use `engine/ninjatrader.NinjaTraderBars`
`root_for("NQ")` = the MNQ LE_BarFeed / LE_Feed chart (`live_model.json` `"signal_root": "MNQ"`).

### The real posts (read from ntfy on 2026-12-09, the PC's signed posts of Dec 8)

| Post (ET) | Kind | Contract | Price |
|---|---|---|---|
| 15:45 | le-bars, 180 bars, last bar close | `"sym": "MNQ 12-26"` | **26,734.00** |
| 21:45 | le-live `price` | (not stated) | 26,503.50 |
| 22:30 | le-live `price` | (not stated) | 26,434.50 |
| **23:14** | le-live `price` | (not stated) | **26,431.25** |
| 23:29 | le-live `price` | (not stated) | 26,430.50 |

No chart post after 15:45: `tools/pc_report.py bars_due()` sends candles only "in the bots' hours (01:50-16:10 ET)" (the ntfy free
budget, ~24 chart posts a day). The status post keeps going all evening. So after 16:10 ET the chart freezes while the headline moves.

### Why it is not the roll

- The roll is **Thu Dec 10** (8 days before the Dec 18 expiry; `engine/ninjatrader.nt_instrument`, `engine/tickrec.front_names`). On
  Dec 8 everything was on Dec.
- The chart post says `MNQ 12-26`. The status price is LIT's own bar close from the same chart files.
- March trades ~1% **above** December (carry). A Dec/Mar mix-up would make the headline ~300 points **higher** than a Dec chart. It
  was 303 points **lower**, and the evening posts step down smoothly (26,503 -> 26,488 -> 26,462 -> 26,434 -> 26,431): a real move.

### What the screen did wrong (reproduced in a 390 px before / after screenshot from the real posts, clock frozen at Dec 8 23:20 ET)

1. The chart's own "Chart stopped 15:45 ET · NQ now 26,430.50" badge was **covered** by a second tag (`nq/motion3d.js` "NQ 26,430.50 · now"):
   two labels on top of each other, unreadable at 390 px.
2. The PC's price line (26,430.50) was **outside the price scale** (the bars ran 26,450-26,850), so it never showed. The only number on
   the axis was the gold **26,734** last-bar tag.
3. The stamp above the chart said "As of 23:29 ET (just now) · the public feed", right above bars that ended at 15:45.
4. No figure named its contract, and the headline / live page / 3D ribbon showed no time next to the price.

### The roll risk (the hunch, for Thursday)

From Dec 10 the PC's price is on **MNQ 03-27** while a cached chart post from Dec 9 is still **MNQ 12-26**. The old card would then
print "NQ now X (+300)" for a contract gap. That is now blocked (below).

## 2. The fix

| What | Where | Lands |
|---|---|---|
| One module answers "which contract, from when": `parseSym` ("MNQ 03-27" -> MNQH7 · Mar), `frontSym` (the bot's roll rule), `compare` (same contract = the move since the chart stopped; two contracts = "Different contracts ... Not compared", no number) | `tools/web_public/nq/pricetruth.js` (pure, node-tested) | site |
| Chart badge: "Chart stopped 15:45 ET at 26,734.00 · PC price 23:14 ET 26,431.25 (-302.75) · MNQ 12-26 · Dec". Across a roll: both contracts named, no difference, no "now" line | `nq/nqbars.js freshness()` (+ `pcNow` carries the contract) with `pricetruth.compare` passed in by `nq/nqchart.js` | site |
| The PC's price is always inside the price scale, its line labelled with its time ("PC 23:29") | `nq/nqchart.js age()` (`autoscaleInfoProvider`) | site |
| The duplicate "NQ ... · now" tag steps aside while the badge shows the PC price | `nq/motion3d.js price()` | site |
| The stamp names the bars' own time: "As of 23:29 ET ... · bars 15:45 ET" | `nq/nqchart.js stampNow()` | site |
| Live page "Price from": "the PC report · 23:29 ET · MNQ 12-26" | `nq/livecore.js price()`, `nq/live.js` | site |
| 3D ribbon tag: "NQ 26,734 · 15:50 ET" (the bar's time) | `nq/cinema.js` | site |
| The status post names its contract: `"psym": "MNQ 12-26"` (the LE_BarFeed / LE_Feed chart LIT reads; core key, ~20 bytes) | `tools/pc_report.py` (snapshot + `full()` + `CORE_KEYS`) | **PC, after hours** |

Until the PC runs the new `pc_report.py`, a post without `psym` is labelled by the roll date (`pricetruth.withSym`, "(by the roll
date)"), so a Dec chart and a post made after Dec 10 are still never compared. Nothing is hidden: the gap is shown with both times.

Red team of the `pc_report.py` change: one more key read from the dict `bar_files()` already returns (no new file read, no import),
inside the existing `try`; `None` when the bars are not NinjaTrader's (archive). Trading: none (the reporter only reads).

## 3. The real-time chart (3.1 + 3.2)

### What existed (reused)

- `ninjatrader/LE_TickRec.cs` appends every NQ trade (price, size, bid / ask at that print) to `Documents\NinjaTrader 8\le_ticks\NQ_<ET day>.csv`,
  flushed every second; `engine/tickrec.py` ingests days to `data/ticks/` and keeps `le_ticks\instruments.txt` on the front contract
  (rolls Dec 10 like the orders). `LE_DepthRec` writes 10-level depth snapshots (not used by the chart yet).
- The private link: `tailscale serve` -> the bot server (`server.py`, `engine/live_site.py`: tailnet only, GET only, never Funnel).
  The NQ chart already polls the bot's bars there every 3 s (`/api/live/state`, `nq/nqchart.js privPoll`).
- TradingView Lightweight Charts **5.2.1** is vendored (`nq/vendor/`, sha256 in `NOTICE`): reused, no CDN.

### Built

```
NinjaTrader --LE_TickRec--> le_ticks\NQ_<day>.csv --engine/tickstream.py (tail, 250 ms)--> /api/next/ticks/{history,stream,status}
   --(Tailscale, same origin, SSE)--> nq/rtchart.html: tickagg.js (pure) -> Lightweight Charts, painted once per animation frame
```

- **PC: `engine/tickstream.py`** (read-only). One reader of today's file: numbered trades (`epoch`, `seq`), a 60,000-trade ring, 1 s and
  1 m bars, prior days' 1 m bars from `data/ticks` of the **same contract only**. SSE: `hello`, `t` (batched trades), `hb` every 5 s,
  `reset`, `bye` after 15 min. Off switch `LE_TICKSTREAM=0` or `data/tickstream.json {"enabled": false}`. Lazy: the thread runs only while
  a phone asked in the last 2 minutes. Bounded: 1 MB per poll, <= 4 streams, partial lines <= 4 KB. Never raises. Mounted in `server.py`
  inside a `try`. **Lands after hours** (needs a server restart, which the owner's update does when flat).
- **Phone: `nq/rtchart.html` + `rtchart.js` + `rtchart.css` + `tickagg.js`**. History first (`base` tick / 1s / 1m), then the stream
  from the history's `seq`. Each trade updates one bar (OHLC + volume), the last price, bid, ask, spread (ticks), time and contract;
  `series.update()` per touched bar inside `requestAnimationFrame`, never a full redraw per trade.
- **Robustness:** duplicates skipped by `seq`; a late trade lands in its own bar and never moves a newer close back; a **gap** stops at
  the hole and reconnects from the last `seq` (the PC replays it from the ring); too far behind / PC restart / file rewritten = `reset`
  -> history again; **roll** = a new epoch -> the chart restarts on the new contract (never one candle across two contracts); heartbeat
  watchdog (15 s silent = reconnect); backoff 1-30 s; CME hours (17:00-18:00 ET halt, weekend) and "no trade for N min (holiday or a halt?)".
- **Freshness:** a badge that is LIVE only with a trade <= 10 s old (PC clock, skew-corrected); QUIET / Daily halt / Market closed /
  STALE (no heartbeat 15 s) / OFFLINE, always with "last trade N ago". The contract chip turns red if the recorder is on an old contract.
- **Diagnostics panel:** link, connected, contract + source, epoch, last seq, last event / heartbeat age, PC clock offset, trades/s,
  duplicates, late, gaps refilled, reconnects, resets, bars, the PC's own error line.
- **Timeframes:** tick, 1s, 5s, 15s, 30s, 1m, 2m, 3m, 5m, 15m, 30m, 1h, 4h (from 18:00 ET), D (CME day), W. The PC says which the data
  supports (`tfs`): D needs >= 5 recorded days of the contract, W >= 15; right after the Dec 10 roll only today's data exists.
- **3.3 core done:** full screen (fixed layer + Fullscreen API + landscape lock where allowed), pinch zoom / scroll history (the
  library), crosshair + OHLCV legend, return-to-live button, volume histogram, session shading (outside 09:30-16:00 ET), the bots'
  entries / exits / open stop / target / entry from the real trade rows (the status post's `at` block, `livecore.trades`). Tools
  panel (closed by default): horizontal levels (tap to place), price alerts (banner + vibration + notification if allowed), both kept on
  the phone only.

### Still to do (3.3)

Trendline, rectangle and R:R drawing tools; replay; saved layouts; screenshot / share; depth (LE_DepthRec) ladder; markers on the tick
timeframe (trade rows carry minute times only); ES and the other recorded roots; a link to the page from the NQ chart card and the
apps list (lead rows).

## 4. Licensing finding (CME data)

I am not a lawyer; this is what the code does, held against CME's usual terms: data less than 10 minutes old is **real-time**, and showing
it to anyone other than the licensed user is **redistribution** (it needs a CME distributor licence). Delayed data (>= 10 min) is
fee-free to display but still under CME's terms. The owner's NinjaTrader feed is licensed for his own non-professional use.

| Public surface (GitHub Pages / public ntfy topics, anyone with the link) | What it carries | Risk |
|---|---|---|
| Status topic (`status_feed.json` "topic", public on purpose) | `price`: LIT's last MNQ close, 0-15 min old, every 10-15 min, 24 h a day; `pc.glance` bot prices / levels | **real-time CME price, public** |
| Chart topic (`<topic>-bars`) | 180 MNQ 5-minute bars incl. the newest (forming) bar; hourly 01:50-16:10 ET and right after each entry / exit | **real-time bars at post time, public** |
| `nq/` pages (index, live, cinema, Brain now, gate home hero, omega) | display the two above | shows them to anyone who opens the site |
| Committed JSON (`nq/worlds_bars.json` Dec 2, `nq/of_strip.json` Nov 26 tick footprint, `liquidity_draws.json`) | days-old intraday bars / order flow | delayed / historical: low risk, still CME data |
| **New** `nq/rtchart.html` | on the public site: no price at all, makes no request; ticks only over the private link to the owner's own phone | none |

**Recommendation (owner yes / no, not done here):** move the live `price` and the chart post to the private link only, or have the PC
publish only figures >= 10 minutes old (drop the forming bar and the last 10 minutes from `le-bars`, post `price` with a 10-minute
delay and say "delayed 10 min" on the public pages). Either is a small `tools/pc_report.py` change; the private link keeps everything live.

## 5. Tests

- `python -X utf8 -m tests.test_tickstream` (38): reader bounds, partial lines, junk, rewrite, midnight, replay, roll, SSE, off switch,
  read-only, no trading import, never raises, idle stop, CPU per poll.
- `python -X utf8 -m tests.test_nq_rtchart` (40): aggregator dup / out-of-order / gap / buckets / DST / tick chart / hours / freshness;
  price truth on the real Dec 8 numbers and across the roll; static page rules; Chromium 390 px public + private (gap refill, quote,
  timeframes, diagnostics, full screen).
- Both are in `tests/run_area.py` area `nq`.

## 6. Markets + POSEIDON lab (PROJECT ASCEND 3.4 / 3.5, day-ascend-mkt 2026-12-09)

### What the PC really records (checked in the code, not assumed)

| Root | Recorded? | By |
|---|---|---|
| NQ, ES | yes, while `engine.tickrec enable` is on (`le_ticks\instruments.txt` = `NQ 12-26`, `ES 12-26`; rolls with `front_names`) | LE_TickRec, every print + the quote at that print |
| RTY, YM, CL, GC, ZN, 6E, VX | **only after** `python -X utf8 -m engine.wsbrain setup` added the Wall Street pack (`engine/xmkt.py`; STATE 12-07 still lists it as the owner's step). VX only if the prop feed carries CFE. | LE_TickRec, same format |
| NQ book (top 10, <= 4 rows/s + big-change rows, add / remove flow) | only after the same setup installs **LE_DepthRec** (+ F5) | `le_depth\NQ_<day>.csv` (else LE_TickRec's `le_ticks\depth\` when tick depth is on) |
| MNQ | not recorded separately: same index as NQ (LIT trades MNQ off the MNQ chart) | |

The pages never assume: the PC's own answer says per root `recorded` (instruments.txt) and whether today's file has a trade; anything else
is "not connected" with the one line that adds it.

### Built

| Piece | Where | Lands |
|---|---|---|
| Markets page: CME status, NY clock, Asia / London / New York session rings (the bot's boxes, `engine/depthrec.SESSIONS`), the NQ roll (= `pricetruth.frontSym`, Thu Dec 10), 9 futures rows, volatility (VIX, VXN, VIX / VIX3M, NQ ATR(14) in pts and $ per NQ / MNQ), liquidity (spread, top-5, imbalance), the high-impact calendar (news_week + econ_calendar, merged), data health, "Not shown, and why" (breadth, headlines, intraday gamma, cross-market) | `nq/markets.html/.js`, `nq/mktcore.js` (pure), `nq/mkt.css` | site |
| Public daily figures: NQ / ES daily closes of COMPLETE sessions (after 17:10 ET), VIX / VXN / VIX3M closes (after 16:30 ET), NQ ATR(14) | `tools/nqdash_export.markets_daily` -> `nq/markets_daily.json` (each cloud publish build; listed in `engine/generated_files`) | site |
| POSEIDON lab: DOM ladder, time & sales, CVD, aggressive buy / sell, order-flow imbalance (Cont-Kukanov-Stoikov), depth imbalance, large prints (>= 10 / 20 / 50 in ONE print, stated), trade intensity, volume at price + POC, depth heatmap (unknown outside the top 10 = dark, never 0), spread history, replenishment / withdrawal **estimated from 250 ms snapshots**; each view tagged observed / inferred / estimated; live (30 min) or any recorded day window (<= 120 min); research results (the embedded study list + the status post's `ods` nightly verdicts, private only) | `nq/poseidon-lab.html/.js/.css`, `nq/oflab.js` (pure) | site |
| PC book stream: `/api/next/depth/status, history, since, days, day` | `engine/depthstream.py` (mounted in `server.py` in a try) | **PC, after hours** |
| PC markets snapshot: `/api/next/markets/snapshot` (last trade per root from the file tail, the prior close = last trade before 17:00 ET by binary search, not the official settlement; never across the roll; the book; VIX + ATR from `data/`) | `engine/marketsnap.py` (mounted in the same try loop) | **PC, after hours** |

Licensing: the public Markets page shows daily closes of finished sessions only and makes no `/api` request; the public lab makes **no
request at all** (research list embedded in the page). Real-time prices, prints and depth only over the private link (`/site/...`).

### Red team (tests/test_depthstream.py, 53 checks)

Both modules: read-only (no write mode, no `os.remove`, imports nothing that trades; nothing in `engine/` imports them), GET only, off
switches `LE_DEPTHSTREAM=0` / `data/depthstream.json`, `LE_MARKETSNAP=0` / `data/marketsnap.json` (a broken file = on), never raise
(junk args, no folder, failing lookups). Depth stream: lazy thread (stops 2 min after the last ask; never starts when off), a big file is
entered at its last 384 KB (the ~50 MB day file is never read from the start), <= 512 KB per 250 ms poll, a 7,200-row ring, <= 2,400 rows
per answer, a rewritten file / new day / other recorder = new epoch. Day windows: one at a time (non-blocking lock -> "busy"), <= 120 min,
<= 60,000 prints, <= 4,800 snapshots (sampled, flow summed), 3 cached, a raw file > 400 MB never opened, day / start validated (no path
from the request reaches the disk: only `YYYY-MM-DD`). Snapshot: work only when asked, 3 s cache, <= 64 KB tail per root, <= 40 reads of
4 KB per prior close. One finding fixed while testing: the prior-close contract was taken from the day AFTER the 17:00 cut, which would
have compared Dec 9's 12-26 close with Dec 10's 03-27 price as "+300"; it is now the cut day's contract, so the roll is never a change.

Tests: `python -X utf8 -m tests.test_depthstream` (53), `python -X utf8 -m tests.test_nq_markets` (58: node rules, static, Chromium
390 + 375 public / private on FIXTURE data, a gap refilled, a recorded day). Both in `tests/run_area.py` area `nq` (+ `pc`).
