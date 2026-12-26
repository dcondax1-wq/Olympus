# WIRE: lane d-trade (branch night-1225-d-trade, on top of night-1225-d-core)

Eleven hub modules for the shell of lane d-core, category Trading. Pages already exist: `renaissance/hub.html?id=<id>`. No page, registry or service-worker file was touched.

| id | what it shows |
|---|---|
| trading-hq | five accounts, four kinds of result kept apart, live weeks, what is next |
| nq-market | 30 sessions with the next expected range, where days turn, look-alike days, which forecasts are worth something |
| trading-performance | the tested record: curve, fall from the high, nine ways to cut it, best and worst moment, real fills |
| trading-behavior | hand closes, missed signals and why, losing streaks, the clock, his own ratings (phone only) |
| strategies | LIT and ATLAS by quarter and lately, paper ideas, Deep Field, what failed |
| quant-research | the funnel, every idea as a dot, what stops them, findings with search, the queue |
| market-regime | every session on a map of fear and trend, what each corner did to the bots |
| risk | simulator of 1,000 quarters, room of each account, do the bots lose together, the tails |
| trade-journal | live trades and tested record, search, one trade opened, a note (phone only) |
| economy | calendar, NQ at every past release, rates, company reports |
| market-discoveries | findings in one line each: holds up, emerging, unexplained, fading, ruled out |

## The lead wires
1. **Precache** (service worker): `renaissance/intel/hubs/_trade.js?v=1`, `_trade.css?v=1`, the eleven `renaissance/intel/hubs/<id>.js`, and `renaissance/intel/data/trade-days.json`, `trade-trades.json`, `trade-events.json`, `trade-research.json`, `trade-form.json` (300 KB together, unpacked). The JSON better network first.
2. **At every ship** run `python tools/intel_trade_build.py` before `tools/intel_build.py` (2 s, no network). `--check` writes nothing.
3. **Test:** `python tests/test_d_trade.py` (needs node; the browser part runs when Playwright is there).
4. **Registry (lane d-core's file):** `trading-behavior` can go from "needs" to "partial": most of it already has data, only his own ratings are missing. `trading-performance` and `trading-hq` say "Live: it runs on real data now": performance is a tested record that ends on its own date, so "partial" with that reason is more exact.

## Numbers other hubs may use (`core.metric`)
`strategies.form.lit`, `strategies.form.atlas`, `risk.tightest`, `trading-behavior.taken`, `economy.cpi.hour`. They are defined when a trading hub or its preview has loaded.

## Open
- The tested record ends on Oct 14; ranges after it show the whole record and say so. `research/anatomy` needs a rebuild to move it on.
- `nq/markets_daily.json` ends on Dec 22, one session behind `nq/hubs/terrain.json`; the page prints both dates.
- The strategies hub reads `deepfield/data/strategies.json` (1.1 MB) after the page is drawn. A short summary file from Deep Field would be lighter.
- `deepfield/data/unknown.json` did not exist yet; Market discoveries reads it when it comes (items with title / text / n / p).
- **Two files, two live totals: fixed at the builder.** `nq/week_review.json` lost every trade the PC's short feed no longer held when it was built (the ATLAS and LIT copies on Zlarior 50K and 25K #2 of Dec 2, 3, 4, 9). `tools/week_review.py` now also takes each account's own fills from `trading/trades.json` (rows with `src: live`); same dollars on all those days. `trades.json` still lacks three rows the PC feed had: Rapid EOD 25K Nov 30 (-$140.40) and Dec 1 (-$101.90), Zlarior 25K #2 Dec 15 (+$0.20); it is rebuilt from the PC's day folders, so they are not typed in by hand. The hubs read `trades.json` and never add the two. The dollars are booked prices: the account balance is the truth, and Headquarters says so.
- `tests/test_nq_week.py`: two builder checks (Nov 16 and Nov 9 weeks) failed before this change and still do: the results they expect are not in the output for those old days.
- One row says a trade ended at its target with a result of -$16 (Dec 4, ATLAS 25K); shown as the file has it.
- The research app is called Deep Field on screen. Its folder is one constant, `DEEP` in `_trade.js` ('deepfield/' until the rename).
