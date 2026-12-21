# Foundry ORDER FLOW lane (day-1221-f-orderflow, 2026-12-21): 11 strategies pre-registered and built; verdict waits for the PC's year

Paper research only. Rules frozen in `PREREG.md` (commit **336b1732b**, committed alone before any run). Code: `of_lab.py`
(loaders, 11 detectors, 1-minute simulator with costs, placebos, eval odds), `run.py` (gauntlet + report), `test_of_lab.py`.

## Plain words
- **0 survivors so far, and no real verdict yet.** The pre-registered test needs the PC's 1-minute order-flow year (m1 / fp1 /
  bk1 in `data/of_private`), which has not landed in the cloud. When it does, one command grades all 11 (below).
- On the only real order flow the cloud has (89 used days of 5-MINUTE summaries, 2026-07-23..11-25, already seen by earlier
  lanes, no book, no ES), **none of the 7 runnable strategies even looks good**: best is S03 stacked imbalances, +$1,220 over
  4 months at $250 a trade (PF 1.10) but -$30 in the second half and both neighbours lose (-$985 / -$1,854). The textbook
  fades lose clearly: S04 exhaustion print -$6,385 (PF 0.52), S01 CVD divergence -$4,325 (PF 0.54). Same message as every
  earlier order-flow lane: NQ follows the flow more than it fades it, and nothing here beats random entries (placebo p 0.13-0.77).
- **2021-25 cannot be tested for order flow**: no ticks exist before the PC's year. The gauntlet uses the year's two halves,
  the H.PERIODS windows that hold >= 20 order-flow days, and ES where the PC recorded it.
- 4 strategies (S06-S09) use the order book (OFI, 5-level imbalance, pulling / stacking, walls / icebergs). They are the
  only truly new order-flow ideas left here (the book was never recorded before); they run only on the PC's bk1 files.

## Smoke numbers (IN-SAMPLE, 5-minute rows, NOT the pre-registered 1-minute test, never a verdict; $250 risk a trade, costs in)
| id | strategy (source) | trades | /wk | PF | net $ | half A / half B $ | placebo side / time | neighbours $ |
|---|---|---|---|---|---|---|---|---|
| S01 | CVD divergence at a new session high/low (Valtos, Axia) | 53 | 3.0 | 0.54 | -4,325 | -1,244 / -3,081 | 0.60 / 0.70 | -3,629 / -6,029 |
| S02 | absorption at the session extreme (Axia, Jigsaw) | 0 | 0 | - | 0 | - | - | never fires on 5-min rows (needs 1-min) |
| S03 | stacked imbalances 3 x 300% (NT8 Volumetric, Jigsaw / Axia) | 89 | 5.0 | 1.10 | +1,220 | +1,250 / -30 | 0.13 / 0.21 | -985 / -1,854 |
| S04 | exhaustion print / finished auction (Valtos, Dalton) | 76 | 4.3 | 0.52 | -6,385 | -2,098 / -4,288 | 0.45 / 0.63 | -5,712 / -6,385 |
| S05 | CVD confirms the breakout (Axia, Valtos) | 44 | 2.5 | 1.07 | +384 | -361 / +745 | 0.33 / 0.43 | +936 / +757 |
| S06-S09 | book: OFI burst (Cont-Kukanov-Stoikov), book imbalance (Gould-Bonart), pulling (Jigsaw), wall (Christensen-Woodmansey) | - | - | - | - | - | - | need bk1 |
| S10 | follow the big trades (tape reading) | 16 | 0.9 | 0.68 | -767 | -622 / -145 | 0.59 / 0.77 | -611 / -378 |
| S11 | failed IB break, trapped aggressors (Trader Dale, Dalton) | 12 | 0.7 | 0.82 | -250 | -57 / -193 | 0.39 / 0.58 | 0 / -219 |
Full tables (every gauntlet column, eval odds, LIT/ATLAS correlation): `RESULT_SMOKE.md`, `results_smoke.json`.
`results.json` holds these smoke numbers as a placeholder (status PENDING) until the real run overwrites it.

## Variants: 33 (11 x main + 2 neighbours). ES = the same 11 main rules (second-market check, not selection).

## The one command for the PC's data (rules stay frozen)
```
python -X utf8 tools/data_pull_private.py && python -X utf8 research/foundry/orderflow/run.py
```
(`tools/data_pull_private.py` lands with branch day-1221-exportall; attach `dcondax1-wq/olympus-data` with add_repo first.)
It writes `results.json` + `RESULT_REAL.md` with every gauntlet number; about 1-3 minutes per strategy for a year at 200 placebo draws.
Code checks: `python -X utf8 research/foundry/orderflow/test_of_lab.py`; end to end on fake files: `run.py --synthetic`.
