# Order-flow FILTERS round 2 on LIT / ATLAS (night-1215-ofnew, 2026-12-15) - in-sample smoke + the PC's nightly full-year test

Paper research only. Nothing here trades, sizes, arms, routes or touches live config. Pre-registered in `DESIGN.md` + `engine/of_new.py`
(commit 31527b18) BEFORE any outcome; this run: `python -X utf8 research/night-1215/ofnew/run.py` -> `results.json`.

## Answer in one paragraph

**No new order-flow filter makes LIT or ATLAS more money. In-sample verdict: FAIL on 7 of 8, the 8th (LIT + value area) is
+$176 in-sample and loses on every bar-proxy check.** Most of the brief's examples were already tested here (delta exhaustion at
the sweep, large lots at extremes, CVD divergence, prior value area); ES delta divergence cannot be tested (the PC records NQ ticks
only). Four reads that ARE new and well documented were frozen as skip rules: VPIN flow toxicity (Easley / Lopez de Prado / O'Hara,
built on E-mini futures), excess tail at the sweep extreme and sweep outside today's developing value area (Steidlmayer / Dalton
Market Profile), opening-range order-flow imbalance (Crabel / Dalton). On the cloud's real order flow (2026-07-24..11-20, ~17
weeks, 39 LIT + 64 ATLAS trades) skipping by them **costs** -$670 to -$11,299; the same pattern as 12-01 / 12-07: the trades the
textbook read says to skip are LIT's and ATLAS's BEST trades. The real test (the PC's ~108 LIT + 156 ATLAS trades Nov 2025 - Jul
22 2026 on its own tick summaries) is wired and runs nightly from the first PC update after landing; expect it to confirm the no.

## What is new vs already tested (the brief's examples)

| idea | status |
|---|---|
| delta exhaustion at the LIT sweep extreme as a filter | already tested: AEGIS R03 (0 of 9), of-filter F1 / F3 (12-01), of2 (12-07), of-edge AB (PC) - not repeated |
| large-lot prints at session extremes | already tested: LF fade (PC year PF 0.75), TRIDENT AL, of-edge LL, of-filter F2 - not repeated |
| cumulative delta divergence vs ES | **cannot test**: no ES order flow exists (the PC records NQ only) |
| acceptance / rejection of the PRIOR value area | already tested (value_area_reentry, 80% rule, filters-levels V06) - **today's developing** value area is new: VA |
| opening-range delta imbalance | HC (first-hour CVD) tested as an entry; as a LIT / ATLAS filter it is new: OR |
| (new) VPIN flow toxicity | new: VP |
| (new) excess / thin tail at the sweep extreme | new: EX |

## IN-SAMPLE SMOKE (real order flow, cloud, 2026-07-24..11-20: noise-sized, never a verdict)

$ at the earlier packs' convention: LIT $500 a trade, ATLAS $250. "Filter adds $" = minus the skipped trades' $ (negative = the
filter costs money). Eval = rolling starts, 40% of the room a trade, LIT Builder 50K / ATLAS Builder 25K.

| test | measured | kept / week | PF all -> kept | net $ all -> kept | $/month all -> kept | max DD $ all -> kept | skipped (n, mean R) | filter adds $ | p | eval pass % all -> kept | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LIT VP (skip toxic) | 37 | 1.6 | 2.39 -> 2.03 | 12,342 -> 5,994 | 3,352 -> 1,628 | -2,103 -> -2,868 | 12, +1.06R | **-6,349** | 0.77 | 81 -> 64 | FAIL |
| LIT EX (keep thin tail) | 36 | 1.1 | 2.42 -> 1.19 | 12,394 -> 1,096 | 3,366 -> 297 | -2,541 -> -2,034 | 18, +1.26R | **-11,299** | 0.94 | 89 -> 33 | FAIL |
| LIT VA (keep outside value) | 39 | 1.8 | 2.26 -> 3.18 | 11,826 -> 12,002 | 3,211 -> 3,259 | -2,541 -> -1,528 | 10, -0.04R | **+176** | 0.16 | 82 -> 83 | in-sample no-loss, proxy FAIL |
| LIT OR | 4 | 0.1 | - | 2,534 -> 1,864 | 688 -> 506 | 0 -> 0 | 2 | -670 | - | - | too few |
| ATLAS VP | 60 | 2.7 | 2.19 -> 2.41 | 8,540 -> 7,772 | 2,165 -> 1,970 | -1,303 -> -1,154 | 13, +0.24R | **-768** | 0.30 | 57 -> 53 | FAIL |
| ATLAS EX | 63 | 1.9 | 2.63 -> 2.29 | 11,262 -> 5,424 | 2,855 -> 1,375 | -1,225 -> -2,240 | 31, +0.75R | **-5,838** | 0.54 | 60 -> 50 | FAIL |
| ATLAS VA | 64 | 2.1 | 2.54 -> 2.00 | 11,008 -> 4,445 | 2,790 -> 1,127 | -1,303 -> -1,064 | 28, +0.94R | **-6,562** | 0.78 | 59 -> 50 | FAIL |
| ATLAS OR | 15 | 0.5 | 1.57 -> 0.76 | 1,038 -> -307 | 263 -> -78 | -920 -> -1,037 | 7, +0.77R | -1,345 | 0.90 | 14 -> 0 | FAIL |

Holm over the 8: 1.0 for all. Trades / week after the filter: LIT 1.1-1.8 (owner wants 2-4 total; LIT + ATLAS together stays ~3-4).

## Bar proxy (BVC + even volume at price on TradingView NQ1! 5m) - the 2021-25 check the protocol asks for

| test | 2021-25 filter adds $ (p) | 2025-11..2026-06 adds $ (p) | 2026-07..12 adds $ (p) |
|---|---|---|---|
| LIT VP | -893 (0.55) | -3,895 (0.42) | -4,614 (0.67) |
| LIT EX | **+6,781** (0.20) | -9,456 (0.38) | -548 (0.13) |
| LIT VA | -770 (0.51) | -10,942 (0.57) | -212 (0.10) |
| LIT OR | +124 (0.58) | -1,867 | -570 |
| ATLAS VP | +480 (0.30) | -8,383 (0.96) | -2,870 (0.64) |
| ATLAS EX | -1,820 (0.17) | -14,219 (0.34) | -5,156 (0.11) |
| ATLAS VA | -634 (0.24) | -2,764 (**0.03**, Holm 0.22) | -9,106 (0.83) |
| ATLAS OR | -4,681 (0.84) | -439 (0.12) | -2,414 (0.93) |

No filter adds money in all three periods. LIT EX's +$6,781 over 4 years (~$140 a month, p 0.20) flips to -$9,456 in 2026 H1 and
-$11,299 on the real flow. ATLAS VA's p 0.03 in H1 still COSTS $2,764 (it skips winners too, just smaller ones). The proxy agrees
with the real order flow on 63% (VP), 69% (EX), 90% (VA), 47% (OR) of the in-sample entries, so VA's proxy is a fair stand-in;
OR's is a coin toss.

## What it says (and does not)

- The four textbook "good trade" reads select WORSE LIT / ATLAS trades: the skipped trades average +0.24R to +1.26R. LIT's best
  trades come with toxic, one-sided flow (VP skipped +1.06R) and with volume BUILT at the sweep extreme (EX skipped +1.26R), i.e.
  the sweep traps a lot of aggressive volume. This is the 3rd pack to find "LIT wins when flow is against it" (12-01, 12-07).
- The reversed rules (take only toxic / only accepted extremes) were NOT pre-registered; choosing them now would be fitting on
  these days. The PC's file reports kept AND skipped for every rule, so the reverse is visible there out of sample; if it holds
  (skipped mean R > kept mean R with the PC's p < 0.10 in both halves), that is a NEW pre-registration (a size-UP rule, not a skip),
  not a pass of this pack.
- 39 LIT trades is noise-sized; nothing here is a verdict. But nothing even looks like an edge on the proxy's 1,586 trades either.

## PENDING PC VERDICT (the real test)

Frozen bar (DESIGN.md): real order flow, entries OUTSIDE 2026-07-23..12-15 (the PC's ~108 LIT + 156 ATLAS trades from Nov 2025);
W while < 10 skipped or < 20 kept; PASS when the skipped sum R < 0, permutation p < 0.10, each 2026 half with >= 5 skipped
<= 0, >= 50% kept; else FAIL. A PASS is a lead only (then: proxy 2021-25, eval at size, a paper month, the owner's yes / no).

How it runs: `engine/of_new_night.pc_nightly` from the tick autopilot after of_hunt (only outside 09:25-16:10 ET weekdays, needs
>= 30 s of the night budget, ends >= 15 min before 02:00 ET, reruns only when a summary day changes; the cloud does a full run in
~2 s, the PC ~5-10 s). Own files only: `logs/orderflow/ofnew_{result,tiny,state}.json`. `LE_OFNEW=0` = off. Refuses to run if
`engine/of_new.py`'s sha256 changed. Status post ext block **`ofn`** (<= 160 B, before "ofh" in the ext tail):
`"ofn":{"n":240,"d":330,"LVP":"F31:-42",...}` = out-of-sample entries measured, summary days, then per bot x rule: verdict
P / F / W + skipped trades : $ the skip adds in $100s (LIT at $500, ATLAS at $250 a trade). Full numbers: PC
`logs/orderflow/ofnew_result.json`.

## Red team (bot-side code on the live PC)

| risk | finding / fix |
|---|---|
| slow / hang | tick autopilot only (its own process), never server.py or the recorder; quiet hours only; one load of the summaries (~325 day files: the cloud's 112 load in 1.4 s) + 380 entries; skipped when < 30 s of budget is left |
| raise | everything in one try/except -> {"ran": False, "error"}; the tickrec hook has its own try; a broken days folder -> ran False (tested) |
| writes outside logs/ | only `logs/orderflow/ofnew_{result,tiny,state}.json` via of_cands._wj (atomic); tested: exactly those 3 |
| reads | summaries only (bars + footprint) + the frozen ledger `research/night-1215/ofnew/entries.json`; imports of_cands / of_new only (ast test: nothing that can trade; server / live / lit_live / ninjatrader never import it) |
| status post | tiny fitted to <= 160 B (drops v, the OR cells, d, then the last cells); pc_report keeps only OFN_KEYS and drops a file > 200 B; ext TAIL before "ofh" (never moves another block); test_of_hunt's tail assertion now checks the last two |
| price basis | the ledger is on the chart basis (LIT = chart - 276.75), the summaries on the real contract: each entry carries its 6 ref closes, aligned by median, refused when they spread > 6 points (tested) |
| other packs' frozen verdicts | untouched (own files, no cache shared) |
| off switch | `LE_OFNEW=0` |

## Tests

`python -X utf8 -m tests.test_of_new` 34/34; `tests.test_of_hunt` 42/42; `tests.test_of_edge` 35/35 (added to `run_area pc`).
`tests/smoke.py` 10/11: `test_atlas_deep` fails 16/17 the same way WITHOUT this branch (pre-existing, `last_bullet 0.8` sizer check).

## For the lead

- Lands as code only (engine/of_new*.py, tickrec hook, pc_report "ofn", tests); no web_public / sw.js / phone row (an "ofn" row is
  the lead's choice).
- TESTED_AND_REJECTED line once the PC answers (suggested now): "2026-12-15 Order-flow filters round 2 on LIT / ATLAS
  (research/night-1215/ofnew/, DESIGN 31527b18): VPIN toxicity, excess tail at the sweep, sweep outside the developing value area,
  opening-range imbalance as skip rules; real flow Jul 24-Nov 20 (39 LIT / 64 ATLAS): 7 of 8 cost -$670..-$11,299 (skipped trades
  +0.24..+1.26R), LIT VA +$176 but its proxy loses 2021-25 / H1 / H2 (-$770 / -$10,942 / -$212). PC full-year verdict: ofn."
- Data note: the 12-15 cloud data pull brought order-flow days 2026-07-23..09-26 (60 days the cloud never had); `data/pc_days`
  now holds 112 day files. Every earlier pack's SAMPLE ends before them, so they are clean out-of-sample days for ofhunt / ofcont
  / of-edge if the lead wants a second look (not done here: not this lane).
