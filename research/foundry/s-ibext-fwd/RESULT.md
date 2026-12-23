# s-ibext-fwd: red team of s-ibext, the first CG-1 pass (2026-12-23). Verdict: numbers CONFIRMED, edge FRAGILE. Forward paper: YES.

Research only: no rule changed, nothing in engine/ or live files touched, no orders. Scripts: `redteam.py` -> `redteam.json` (~20 s),
`selection.py` -> `selection.json` + `cells_cg1.csv` (~6 min on 4 CPUs; needs night-1223-d-playbook's `research/discretion/d-playbook/`,
fetched from that branch, not committed here).

**Plain words.** The s-ibext numbers are real: the re-run gives the same 456 trades byte for byte, there is no look-ahead, and
1-minute bars, a 1-minute late fill and 3 ticks of slippage barely move it. But the reason to believe it is weak. It was the
best of d-playbook's 300 cells, and when every playbook signal is given a **random side**, the 300 cells still produce about
**8 "good in both periods" cells on average (the real playbook found 8)**, and the best random cell looks as good as IB_EXT or
better 42-62% of the time. Such a best-of-300 random pick passes CG-1 (without the ES check) **17-46%** of the time, against 0.7%
for one random strategy. The cell itself, as d-playbook found it, **fails CG-1** (Jul-Oct 2026 -$334); s-ibext's news-day skip,
added after the pick, turns that into +$336, and over all other periods the skip cost money. 2026 windows go negative after
dropping their 3-5 best trades. Keep it as a forward paper test only; never live.

## Verdict: FRAGILE (not BROKEN)
| question | answer |
|---|---|
| numbers right? | yes: every period net, the trades file (sha f75fedef94d0db09), placebo, ES, neighbours, MFFU all reproduce exactly |
| look-ahead? | none: gap / ADR20 known at 09:30, IB complete at 10:30 (first signal bar starts 10:30), news days are scheduled releases |
| survives execution? | yes: 1m = 5m exactly in 2026; 1 min late + 3 ticks every fill: 2026 +$5,547 (was +$6,308), Jul-Oct +$187 |
| survives selection? | **no clear evidence**: random-side worlds look like the real playbook; Reality Check p 0.10 (0.046 only if the post-hoc news skip counts as one free extra) |
| survives the news skip being post-hoc? | **no**: without it Jul-Oct is -$334 = CG-1 fail; the skip lost $336 in 2021-25 and $1,549 in 2026 H1 |
| concentration | 2021-25 solid (drop top 5 trades: +$10,692); 2026 H1 / Jul-Oct negative after dropping 5 / 3 trades |
| why not BROKEN | every year 2022-26 positive, 2021-25 holds without its best trades, studentised RC p ~0.05-0.10 (borderline, not zero) |

## 1. Re-run: confirmed exactly
| period ($250 risk) | trades | net $ | PF | committed |
|---|---|---|---|---|
| 2021-10..2025-12 | 367 | +13,263 | 1.45 | +13,263 |
| 2026 H1 | 45 | +2,303 | 1.51 | +2,303 |
| Jul 1-Oct 16 | 28 | +336 | 1.11 | +336 |
| FRESH Oct 17-Dec 17 | 16 | +3,879 | 7.15 | +3,879 |
| 2026 all (to 12-22) | 90 | +6,308 | 1.74 | +6,308 |
`run.py` re-run (24 s) writes results.json identical to the committed one except the hand-added `cg1` block; trades_main.csv
byte-identical. DSR n=1 = 1.00 ($250) / 0.9999 (1 MNQ), Sharpe 1.62 / 1.54 a year. Placebo 0.0033 / 0.0033, ES +$4,501, neighbours
+$10,289..+$14,186: all match.

## 2. Selection bias (the main risk)
d-playbook ran 9 setups x 12 contexts = 300 cells (224 eligible) on data to 2026-12-22, so FRESH was inside the window it was picked
in. IB_EXT x gapdir=with ranked 2nd by d-playbook's own ranking (min avg R of the two periods) and 1st by p-value; s-ibext then added
a news-day skip.

**A. CG-1 on all 224 eligible cells** ($250 risk; neighbours = target 1.5R / 2.5R for every setup; ES = d-playbook's own code on ES 5m;
placebo 200 runs each):
| check | cells passing |
|---|---|
| 1 net > 0 in 2021-25, 26H1, Jul-Oct, all 2026 | 7 |
| 2 placebo side and time p <= 0.05 (run on cells passing the other 5) | 2 of 2 |
| 3 DSR n=1 >= 0.95 | 15 |
| 4 ES net > 0 | 65 |
| 5 both neighbours net > 0 in 2021-25 | 45 |
| 6 best month <= 40% | 28 |
| **all six** | **2**: IB_EXT x time 12:00-14:00 (+$4,803 / +$941 / +$189 / +$2,413) and OPEN_DRIVE_A x VIX change flat (+$7,525 / +$120 / +$1,124 / +$1,158) |
**IB_EXT x gapdir=with itself fails** (Jul-Oct -$334). At ~0.7% false passes per random strategy, 224 cells expect ~1.6 lucky passes: 2 is what chance gives.

**B. Random-entry worlds (400 random-side + 400 random-day worlds, all 300 cells rebuilt exactly like d-playbook):**
| | real playbook | random side (p50 / p95) | random day (p50 / p95) |
|---|---|---|---|
| "good in both" cells | **8** | 8.1 mean (max 28) | 5.0 mean (max 19) |
| any cell passing BH (FDR 10%) | 0 | 0% of worlds | 0% of worlds |
| best cell's min avg R | 0.153 (IB_EXT) | 0.170 / 0.274 | 0.145 / 0.267 |
| odds the random best beats IB_EXT (min avg R) | | **62%** | **44%** |
| lowest cell p-value | 0.073 (IB_EXT) | 0.082 / 0.023 (p5) | 0.117 / 0.038 (p5) |
| odds the random best beats IB_EXT (p-value) | | **42%** | **21%** |
| the picked cell passes CG-1 items 1, 3, 6 | | 38% (by min R) / 51% (by p) | 23% / 29% |
| the picked cell passes CG-1 without ES (placebo 100 runs) | | **33% / 46%** | **17% / 21%** |
Random best-of-300 picks make +$4,400 / +$2,550 (2021-25 / 2026, median) at $250 risk: s-ibext's +$13,263 / +$6,308 is better than
the median random pick but inside the spread. Placebo tests on the picked cell are not selection-aware: they pass a random pick 20-45% of the time.

**C. White's Reality Check / Hansen SPA** (daily $ at $250 risk, 1,340 days, stationary bootstrap, mean block 10, 2,000 draws):
| set | best | t | naive p | RC p (mean) | RC p (studentised) | SPA_c p |
|---|---|---|---|---|---|---|
| 300 cells | IB_EXT x gapdir with | 3.45 | 0.0003 | 0.18 | **0.105** | **0.097** |
| 300 cells + s-ibext (news skip) | s-ibext | 3.68 | 0.0001 | 0.18 | 0.046 | 0.044 |
The second row treats the news skip as one free extra candidate; it was chosen after seeing the cell, so 0.10 is the honest number.

## 3. Look-ahead and timing: clean, one calendar gap
- Signals start at the 10:30 bar (0 before the IB ends); all 457 entries are the very next 5m bar. ADR20 = the prior 20 RTH ranges
  (max error 0 vs a recompute), PDC = the prior day's RTH close (error 0). Stop (IB mid) and target are known at the signal close.
- News calendar (`data/news/events.csv`): only scheduled releases (Fed / BLS calendars published months ahead): no look-ahead.
  **But CPI and NFP rows start in Oct 2023**: Oct 2021 - Sep 2023 the rule skipped FOMC days only. Filled in 46 CPI / NFP dates
  from the BLS schedules (each checked: the NQ 08:30 bar is 2.0-6x+ its usual size on every one): 2021-25 becomes **+$12,641**
  (351 trades, PF 1.45; the 16 skipped trades had made +$622). No other period changes.
- The news skip was added after the pick. Skip off vs on ($250): 2021-25 +$13,599 vs +$13,263; 26H1 +$3,852 vs +$2,303;
  **Jul-Oct -$334 vs +$336**; FRESH +$3,300 vs +$3,879. It helps only in the two late windows, and flips the one failing CG-1 check.
- FRESH (Oct 17-Dec 17) runs on NinjaTrader MNQ bars (data/SEAMS.md): wider wicks, but stops are ~86 pts wide, so no seam effect expected.

## 4. Execution (NQ 1m exists only from 2025-12-28: 1m checks are 2026)
| 2026 ($250 risk) | 26H1 | Jul-Oct | FRESH | 2026 all | PF all |
|---|---|---|---|---|---|
| 5m, 1 tick (published) | +2,303 | +336 | +3,879 | +6,308 | 1.74 |
| 1m, 1 tick | +2,303 | +336 | +3,879 | +6,308 | 1.74 |
| 1m, fill 1 minute late | +2,178 | +245 | +3,529 | +5,729 | 1.68 |
| 1m, 3 ticks every fill | +2,213 | +278 | +3,847 | +6,126 | 1.71 |
| 1m, 1 min late + 3 ticks | +2,088 | +187 | +3,497 | +5,547 | 1.65 |
All years on 5m: 2 ticks every fill 2021-25 +$12,728 (PF 1.43), 3 ticks +$12,193 (PF 1.41). No trade has stop and target inside one
5m bar (0), so bar order never decided a result.

## 5. Concentration
| period | as published | drop top 3 trades | drop top 5 trades | drop top 5 days |
|---|---|---|---|---|
| 2021-25 | +13,263 | +11,683 | +10,692 | +10,692 |
| 2026 H1 | +2,303 | +530 | **-302** | **-302** |
| Jul 1-Oct 16 | +336 | **-1,712** | **-2,433** | **-2,433** |
| FRESH | +3,879 | +1,637 | +873 | +873 |
| 2026 all | +6,308 | +3,421 | +2,231 | +2,231 |

| year | trades | net $ | PF | max DD $ | win % |
|---|---|---|---|---|---|
| 2021 (Oct-Dec) | 14 | +28 | 1.02 | 928 | 50.0 |
| 2022 | 108 | +6,308 | 1.84 | 1,040 | 56.5 |
| 2023 | 87 | +1,955 | 1.25 | 1,183 | 51.7 |
| 2024 | 78 | +2,687 | 1.44 | 1,453 | 55.1 |
| 2025 | 80 | +2,285 | 1.34 | 1,023 | 51.2 |
| 2026 (to 12-22) | 90 | +6,308 | 1.74 | 1,940 | 53.3 |
Longest losing run 7 trades; longest time under the equity peak 233 days; 21 of 62 months lose (worst 2024-09 -$956, best 2026-11 +$2,344);
max DD $1,940. 2022 (a bear year with big gaps) is a third of the 2021-25 profit.

## 6. Block bootstrap of daily $: odds the next 3 months (63 sessions) lose
| pool | block 5 | block 10 | block 20 | median 3-mo $ | 5% worst |
|---|---|---|---|---|---|
| 2021-10..2026-12 | **21%** | 21% | 21% | +$841 | -$851 |
| 2026 only | 16% | 17% | 18% | +$1,465 | -$938 |
(This assumes the edge is real; section 2 says it may not be.)

## 7. MFFU payout odds (s-funded's sim = s-ibext's mffu_sim.py, byte-identical; 4,000 paths, 60 eval + 126 funded days)
| account | pool | sizing | pass eval | days | first payout | days | blown first | owner $/mo | EV per account |
|---|---|---|---|---|---|---|---|---|---|
| Builder 50K eval ($91.80) | whole | $250 risk | 5% | 49 | **2%** | 128 | 1% | $3 | -$76 |
| Builder 50K eval | whole | 1 MNQ | 3% | 50 | 1% | 134 | 1% | $1 | -$85 |
| Builder 50K eval | whole | 2 MNQ | 26% | 39 | 15% | 99 | 24% | $42 | +$163 |
| Builder 50K eval | 2026 | $250 risk | 20% | 44 | 14% | 109 | 7% | $30 | +$87 |
| Builder 50K eval | 2026 | 2 MNQ | 55% | 29 | 35% | 67 | 51% | $173 | +$944 |
| Builder 25K eval ($63) | whole | $250 risk | 36% | 38 | **21%** | 88 | 37% | $36 | +$150 |
| Builder 25K eval | whole | 1 MNQ | 26% | 39 | 14% | 101 | 25% | $21 | +$61 |
| Builder 25K eval | whole | 2 MNQ | 43% | 23 | 19% | 53 | 76% | $43 | +$195 |
| Builder 25K eval | 2026 | $250 risk | 53% | 28 | 32% | 67 | 55% | $77 | +$398 |
| Rapid 25K eval ($97.20) | whole | $250 risk | 24% | 41 | 11% | 110 | 33% | $28 | +$72 |
| Rapid 25K eval | whole | 1 MNQ | 15% | 44 | 6% | 122 | 22% | $13 | -$17 |
| Rapid 25K eval | whole | 2 MNQ | 18% | 36 | 7% | 72 | 66% | $37 | +$122 |
| Rapid 25K eval | 2026 | $250 risk | 27% | 38 | 16% | 87 | 46% | $66 | +$297 |
| Funded 25K from $0 | whole | $250 risk | - | - | **61%** | 50 | 34% | $104 | +$621 |
| Funded 25K from $0 | whole | 1 MNQ | - | - | 56% | 62 | 31% | $76 | +$455 |
| Funded 25K from $0 | whole | 2 MNQ | - | - | 45% | 29 | 54% | $100 | +$600 |
| Funded 25K from $0 | 2026 | $250 risk | - | - | 62% | 34 | 37% | $147 | +$883 |
Full 24-row table (incl. 2026 at 1 MNQ) in `redteam.json` `7_mffu`. At $250 risk a Builder 50K almost never reaches its $3,000
target in 60 days (s-ibext's 30% used $500 risk). Only a funded 25K gives better-than-even first-payout odds, and only if the edge is real.

## 8. Forward paper tracking: YES (set up)
`forward/run.py` (s-regime-fwd pattern): imports s-ibext's run.py (never a copy), 3 frozen hashes in `forward/frozen.json` (rule:
build / signals / with_qty / sim + MAIN; simulator; news days before 2026-12-23), START 2026-12-23. **Parity passes** (`--parity`
reproduces +13,263 / +2,303 / +336 / +3,879). Decision pre-registered: at 40 forward trades net > 0, PF >= 1.15, forward placebo
random side AND random time p < 0.10; early reject at -$2,000 after 20; deadline 2027-12-31 (judged if >= 30 trades). ~1.7 trades a
week -> ~24 weeks (about June 2027). Nightly in research/runner/JOBS.md step 4. The one unseen trade 12-18..12-22 (-$210) is before START, not counted.
Test run with FWD_START=2026-10-17: 17 trades +$3,669 (FRESH + that trade), placebo 0.0099 / 0.0198: the machinery works.

Re-run: `python -X utf8 research/foundry/s-ibext-fwd/redteam.py`, `python -X utf8 research/foundry/s-ibext-fwd/selection.py`,
`python -X utf8 research/foundry/s-ibext-fwd/forward/run.py [--parity]`.
