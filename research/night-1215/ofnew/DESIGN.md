# Order-flow FILTERS round 2 (night-1215-ofnew, 2026-12-15) - PRE-REGISTERED before any outcome was computed

Lead's brief: order-flow ideas that are (1) documented by serious researchers / practitioners, (2) NOT among the 17 methods of
`research/ofhunt-2026-12-14/PRO_METHODS.md` nor the earlier LIT / ATLAS filter packs, (3) testable on what we hold, preferably as a
FILTER on LIT / ATLAS (more $ per trade) rather than a new entry. Paper research only: nothing here trades, sizes, arms, routes or
touches live config. Code: `engine/of_new.py` (frozen by sha256 in `engine/of_new_night.py`).

## What was already tested (not repeated)

| idea in the brief | already tested as | verdict |
|---|---|---|
| delta exhaustion at the LIT sweep extreme (filter) | AEGIS R03 sweep exhaustion (0 of 9), of-filter F1/F3 absorbed at the sweep (12-01), of2 (12-07), of-edge AB (PC) | no: LIT wins when flow is AGAINST it |
| large-lot prints at session extremes | LF large-lot fade F132 PF 0.75 (PC year), TRIDENT AL, of-edge LL (b20 with d), of-filter F2 blocks against | no |
| cumulative delta divergence (vs price) | of2 S1, OF6, brain P4 / P6d, of-filter F5 | no |
| cumulative delta divergence vs ES | **not testable**: the PC records NQ ticks only (no ES order flow anywhere) | - |
| volume-at-price acceptance / rejection of PRIOR value | value_area_reentry, Dalton 80% rule, filters-levels V06 (prior-day VA edge ahead), of2 S7 | no |
| opening-range delta | HC first-hour CVD (a standalone entry, PC F96 PF 1.22); of-edge GS (Globex CVD) / D6 at entries | HC fail; GS pending on the PC |

## The four new reads (each a SKIP rule on LIT and on ATLAS = 8 tests)

| key | read | source | keep the trade when |
|---|---|---|---|
| VP | **flow toxicity (VPIN)**: sum \|buy - sell\| / sum volume over the last 12 closed 5m bars, ranked against the same clock time on the 20 days before | Easley, Lopez de Prado, O'Hara (2012) "Flow Toxicity and Liquidity in a High-frequency World", *Review of Financial Studies* 25(5) (built and tested on E-mini S&P futures; also "The Microstructure of the Flash Crash", *J. Portfolio Mgmt* 2011) | rank < 0.80 (not toxic: one-sided informed flow makes a sweep more likely to keep going, which a fade-the-sweep entry cannot survive) |
| EX | **excess (a thin tail) at the sweep extreme** vs acceptance there: share of the volume traded between the sweep extreme X and the entry that traded in the outer 25% next to X, from the last bar within 2 ticks of X to the last closed bar | Steidlmayer (CBOT Market Profile); Dalton, Jones & Dalton, *Mind Over Markets* (excess / tails end an auction; volume and time at an extreme = acceptance) | share <= 0.20 (a tail: the auction at the extreme is over) |
| VA | **the sweep extreme outside today's developing value area** (70% of the current Globex session's volume at price, from 18:00 ET) | Steidlmayer; Dalton (responsive activity outside value returns to value) | long: X < VAL; short: X > VAH |
| OR | **opening-range order-flow imbalance**: (buy - sell) / (buy + sell) over 09:30-09:55; only entries 10:00-15:59 ET | Crabel (1990) *Day Trading with Short Term Price Patterns and Opening Range Breakout*; Dalton (initiative activity in the opening period sets the day's direction) | imbalance x direction >= 0 (the opening initiative is with the trade) |

Exact definitions: the docstring of `engine/of_new.py`. Only bars CLOSED before the entry are used (bar open + 5 min <= entry time).
A feature that cannot be measured (no bars, no reference days, OR before 10:00) leaves the trade untouched and out of that test.

## Honesty note (what was looked at before freezing)

- The earlier packs' results (above) and the literature. Nothing about these four reads' outcomes on any LIT / ATLAS trade.
- ONE features-only pass (no R, no P&L, no outcome) on the cloud's entries to (a) catch a price-basis problem and (b) set EX's cut:
  * the LIT ledger is on the chart file's basis minus 276.75 points (the 12-11 Dec->Mar roll adjustment; checked on all 631 LIT
    trades), ATLAS on the chart file's basis, the order-flow summaries on the real contract: each entry now carries its last 6
    closed 5m closes (`ref`, its own basis) and the code aligns by their median difference (refused if they spread > 6 points);
  * EX share on 99 measured in-sample entries: 10/25/50/75/90th pct 0.08 / 0.12 / 0.20 / 0.26 / 0.33 (the bar proxy: 0.11 / 0.16 /
    0.20 / 0.25 / 0.29). Cut **0.20** = the median and below the 0.25 an even spread would give;
  * keep shares (in-sample, features only): VP 68% LIT / 78% ATLAS, EX 50% / 51%, VA 74% / 56%, OR 4 LIT / 15 ATLAS measured;
  * the bar proxy agrees with the real flow on 63% (VP), 69% (EX), 90% (VA), 47% (OR) of the in-sample entries. OR's proxy is
    no better than a coin: its 2021-25 proxy line is reported but carries no weight.
- The cloud now holds **112 order-flow day files, 2026-07-23..12-15** (the 12-15 data pull brought Jul 23 - Sep 26). All of them
  are in-sample forever: SAMPLE = 2026-07-23..2026-12-15.

## Data

- Trades: `entries.json` (frozen ledger, 380 trades): LIT 150 (2025-11-03..2026-12-03, live settings backtest, costs in) and ATLAS
  230 (2025-11-05..2026-12-09, its three members, stored book + the parity-checked fresh replay). `entries_2021_25.json`: LIT 499
  (5m) + ATLAS 1,087, 2021-10..2025-10, for the bar-proxy check only. R as stored (costs in). $: LIT at $500 a trade, ATLAS at $250
  (the convention of the earlier filter packs); eval runs at the owner's sizing (below).
- Real order flow: the cloud's 112 day files (IN-SAMPLE SMOKE ONLY); the PC's ~325 summary days (late 2025 on) = the real test,
  out of sample = entries before 2026-07-23 (~37 weeks, 108 LIT + 156 ATLAS trades if the PC's days cover them).
- Bar proxy: TradingView NQ1! 5m (`data/NQ_5m.csv`) with bulk volume classification (BVC, Easley et al. 2012) and each bar's
  volume spread over its range, on 2021-25 and both 2026 halves.

## Reports

Per feature x bot: trades measured, kept, skipped; kept vs all: trades/week, PF, net $, $/month, max DD $, win %, mean R; the skipped
trades' sum R and $ (the $ the filter adds = minus that); both 2026 halves; one-sided permutation p (kept minus skipped mean R,
2,000 label shuffles, seed 1215); Holm over the 8. Eval speed (cloud): rolling starts on every trade day, risk 40% of the room a
trade (owner-approved room_f 0.4), LIT on the Builder 50K (+$3,000, $2,000 EOD trailing), ATLAS on the 25K (+$1,500, $1,000):
pass / fail / undecided %, median trading days to pass, kept vs all. Bar proxy: the same table on 2021-25 and 2026 H1 / H2.

## Verdict (frozen here)

Real order flow, PC, entries OUTSIDE SAMPLE, per feature x bot: weak (W) while < 10 skipped or < 20 kept; **PASS** when the skipped
trades' sum R < 0 (the filter adds money), permutation p < 0.10, each 2026 half with >= 5 skipped has skipped sum R <= 0, and >= 50%
of the trades are kept; else FAIL. A PASS is a LEAD only: it also needs its bar proxy to add money on 2021-25 (cloud), the eval
run at size, a paper month and the owner's yes / no - never a live change from here. One PASS in 8 at p ~0.08 is what luck gives
~50% of the time; the Holm line says how much it means. The cloud's in-sample numbers are a smoke test, never a verdict.

## The PC (how the real test runs)

`engine/of_new_night.py` from `engine/tickrec.autopilot` after of_hunt (same safety as engine/of_hunt_night: only outside 09:25-16:10
ET on weekdays, bounded per kick and per night, ends >= 15 min before 02:00 ET, own files `logs/orderflow/ofnew_{result,tiny,state}.json`
only, summaries only, imports nothing that can trade, `LE_OFNEW=0` = off, never raises, refuses to run if `engine/of_new.py`'s
sha256 differs). Its <= 160-byte line rides the status post as ext block `ofn` (was 120 B in the first commit: 8 cells do not fit; a wiring detail, no rule changed).
