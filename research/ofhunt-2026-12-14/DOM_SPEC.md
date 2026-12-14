# DOM (order book) for the order-flow research: what exists, what is missing, and the tests waiting for it (night-ofhunt 2026-12-14)

## Today: zero depth history

- `NQ_depth5m.csv.gz` = **0 days** in every order-flow folder the cloud holds (53 of-days + 7 December days), and nothing in the
  PC's status post says the book is being recorded. NinjaTrader keeps no depth history, so every day not recorded is lost for good.
- From tonight the PC tells us: the hunt pack's ext line `ofh` carries `"dp"` = how many summary days have a depth file
  (engine/of_hunt_night.depth_days; read-only count, no new recorder code). `dp: 0` = still nothing recorded.

## The recorder path ALREADY EXISTS (built 2026-12-07 / 12-09, OFF unless enabled)

| piece | what it does |
|---|---|
| `ninjatrader/LE_DepthRec.cs` (NinjaScript AddOn) | OnMarketDepth for the NQ front contract: top-10 bid / ask price + size snapshot at most every 250 ms when the book moved, an immediate row on a big change (best price moved, or a top-3 level changed >= BigLots), plus FLOW between rows: contracts added / removed in the top 10 per side and the depth-event count. `Documents\NinjaTrader 8\le_depth\NQ_<ET day>.csv`. Read-only (no Account / Order / ATI), every call in try/catch, writes nothing under 10 GB free, records only while `le_depth\enabled.txt` exists |
| `engine/depthrec.py` | enable / disable (the flag + `instruments.txt`, re-written at the roll), install (copies the AddOn outside 01:50-16:00 ET, flat), nightly ingest -> `data/depth/NQ_<day>.parquet` (~10 MB a day; raw CSV ~50 MB kept 2 days; pauses under 12 GB free, resumes over 15 GB) and a per-day book summary (sessions, thin / thick overnight book, pulled / stacked / held at LIT's levels at the first touch) |
| `engine/ofsum.depth_summary` | per 5m bar: snapshots n, bid5 / ask5 (mean top-5 size), imb (top-5 imbalance), bmax / amax (biggest single level = wall / iceberg proxy), pull_b / pull_a and stack_b / stack_a (a top-3 level at the same price shrinking / growing by >= 20 lots and >= 50% while the best bid did not move), spread, imb1 (best-queue imbalance), ofi (Cont-Kukanov-Stoikov order-flow imbalance), dep1. Written as `days/<day>/of/NQ_depth5m.csv.gz` next to the bars + footprint, so it travels with the summaries the cloud already receives |
| `engine/depthstream.py` | the owner's phone view of the live book over his private link (no file writes) |

**What is missing is only the switch:** `python -X utf8 -m engine.wsbrain setup` on the PC (after 16:00 ET, flat; it runs
`depthrec.set_enabled(True)` + `depthrec.install()`), then NinjaTrader > NinjaScript Editor > F5 once. It has been on the owner's
list since 2026-12-07 (docs/STATE_HISTORY.md). Under the 2026-11-26 owner rule (he never types commands) the lead should either
send it through the PC's remote-update path or put it on the owner's list as the one F5 step; nothing in this helper changes it.

## What a forward DOM recorder needs (spec, already met by LE_DepthRec + ofsum)

1. NinjaTrader `OnMarketDepth` (MarketDepth Bids / Asks, operations Add / Update / Remove) for the NQ front contract, rolled.
2. Per 5 minutes, per side: mean size at the top 5 and top 10 levels, the largest single level (wall), levels pulled and stacked
   (>= 20 lots and >= 50% change at an unchanged price), contracts added / removed in the top 10, best-queue imbalance, OFI.
3. At named levels (PDH / PDL, overnight high / low, IB, VWAP bands): the size resting AT the level in the 60 s before the first
   touch and whether it was pulled / stacked / held (depthrec summary "levels").
4. Volume traded at a price vs the most ever displayed there (iceberg / refill proxy) = footprint (we have) / bmax-amax (above).
   A sure iceberg read needs CME market-by-order data (a native iceberg keeps its OrderID on refresh): not available, not planned.
5. Disk: ~10 MB a day stored, 60-day retention (engine/tick_retention); writes stop under 10-12 GB free.

## Tests waiting for >= 60 recorded RTH sessions (pre-registered now; nothing has been run, there is no data)

Mechanics as DESIGN.md (1 micro, $2.90, stop 1 tick beyond the signal extreme, 2R, 15:55 out); each vs its no-depth twin;
pick on the first half of the depth sessions, check on the second; Holm over the 4.
- **D1 pulled-ahead break:** a 5m bar closes beyond PDH / ONH (PDL / ONL) for the first time and that bar's depth shows
  pull_a >= 2 and stack_b >= 1 (mirror for lows) -> trade the break; stop beyond the bar.
- **D2 wall-backed fade (absorption + resting size):** the AB price event (new session extreme, weak close) where the opposite-side
  wall amax (bmax at a low) >= 3x the session's median amax so far -> fade; stop beyond the bar.
- **D3 book tilt at existing entries:** for every HC / DF / hunt-pack signal: the signal bar's mean imb (top-5) with the trade vs
  against -> mean R difference (YES - NO), permutation p.
- **D4 OFI confirmation:** the SZ / VB / LV events taken only when the signal bar's ofi is with the trade.
The literature (LITERATURE.md) expects depth to help **execution** (seconds) far more than a 5-minute signal, so the first real
use is likely the entry inside the minute, not a new strategy.
