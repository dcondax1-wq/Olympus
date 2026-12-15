# The order-flow data, as learned for this lane (day-1215-flow, 2026-12-15)

| what | where | span | grain | what it can test |
|---|---|---|---|---|
| 5m order-flow summaries (real ticks, quote-rule aggressor side) | PC `logs/datapipe/days/<day>/of/`; cloud copy: branch `night-1215-ofdata` store -> `data/pc_days/` (never committed) | **110 days 2026-07-23..12-11** (52.5 M trades summarised); 91 usable RTH sessions 07-23..11-26 (Dec 3-11 dropped by the frozen thin-session guard: the March contract roll, median bar volume ~126) | per 5m bar: o h l c, vol, buy, sell, unk, trade count, signed block volume b10 / b20 / b50 / bth, trade-sign persistence sac / sruns | delta, CVD, big-lot flow, bar-level absorption |
| 5m footprint | same folder, `NQ_fp5m.csv.gz` | same | per bar per tick: `k` = ticks above the bar's low, `b` = sell-aggressor lots, `a` = buy-aggressor lots, `u` = no side | volume at price, diagonal / stacked imbalances, exhaustion at the extreme tick, absorption at a level, profiles / POC / LVN |
| meta | `NQ_meta.json` | same | size histogram 1..199 + 200+, side-source shares, block threshold (99.5th pct of size, 5 prior days) | |
| PC tick year | PC only (`data/ticks`) | ~330 days Nov 2025.. | every trade with bid / ask | the PC grades packs on it nightly (of_cands, of_cont, of_edge, of_hunt, of_new, **of_flow**) |
| 1-minute order flow | PC builds `NQ_of1m` from tonight (`data/of1m.on`) | 0 days in the cloud | 1m bars + buy / sell | the absorption rules that never fire on 5m bars (below) |
| DOM (book) | recorder LE_DepthRec + engine/depthrec, **OFF** | **0 days** | top 10 levels every 250 ms + add / remove flow | icebergs, pulling / stacking, spoofing: detectors written (engine/dom_detect.py), no strategy claims |
| history 2021-10..2026-12 | `data/NQ_5m.csv` (TradingView NQ1!) | 1,331 sessions | 5m OHLCV only | price twins; bar delta via the calibrated proxy (r 0.71 per 5m bar, ~0.5 per 30m, ~0.1 per session) |

## Things learned from the data itself (measured here)
- **NQ 5m volume and range move together.** "High volume + small range" (the textbook absorption bar: vol >= 1.5x the 12-bar
  median AND range <= the median) is **26 of 5,752 RTH bars (0.45%)**, and **2** of 603 level touches. On 5m bars the classic
  absorption definition almost never happens; it is a seconds-to-1-minute event. It needs the 1m files (tonight on) or the DOM.
- **Order flow explains the SAME bar, not the next one** (Cont-Kukanov-Stoikov at 5m): corr(delta / volume, the bar's own move)
  **+0.47**; with the NEXT bar's move **-0.02**, the next 3 bars **-0.01**. The 10% most bought bars are followed by **-0.94 pts**,
  the 10% most sold by **+1.51 pts** (a small give-back, under the 1.45-pt round-trip cost per micro). Flow is a description of
  what just happened; it is not a 5-minute forecast. Same as the literature (OFI R^2 ~65% contemporaneous, out-of-sample R^2 < 0
  one minute ahead: Cont / Cucuringu / Zhang 2023).
- Volume roughly doubled after the 2026-10-17 seam in TradingView data (MNQ volume) but not in the PC summaries; rules here use
  per-session relative thresholds, so either is fine.
- The prior session's POC is usually already touched by 10:00 (the open is inside the prior range most days): the Dale volume-
  cluster rule (first touch after 10:00) fires ~0.4 times a week in price terms, once in 91 sessions with flow.
