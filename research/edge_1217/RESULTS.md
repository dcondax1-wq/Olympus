# Night 1217 edge tests: results (paper research only, nothing live changed)

Pre-registered in `DESIGN.md` (commit 4682c249) before any run. Data: TradingView NQ1! 5m 2021-10-18 .. 2026-12-15 (complete RTH
sessions), costs in ($2.90 a micro round trip = MFFU $1.90 + 1 tick each side). Spans: 2021-25 / **2026 Jan-Jun (pick)** /
**2026 Jul-Oct (check)** / Nov-Dec 15 (extra). Bar for a "candidate for the owner's yes": net > 0 and PF >= 1.15 in all three spans,
>= 10 trades in each 2026 half, coin-flip placebo Holm p < 0.05, 2-4 trades a week.

## Bottom line
| What | Result |
|---|---|
| New Market Profile rules (real TPO time profiles, never used as a trade condition here) | **0 of 3 pass** |
| Dalton next-day setups never tested here (spike rules, neutral-extreme day) | **0 of 2 pass** |
| Helper C08: drift before 10:00 ET releases (Kurov et al. 2019) | real in 2021-25 (58% vs 51% on other days), gone in 2026; trade version Holm 0.86: **REJECTED** |
| Helper C06 (NQ + ES part): noise-area momentum basket | NQ / ES daily P&L corr 0.73 (kill line 0.6), ES alone -$15,430: **KILLED** (a basket needs gold / crude) |
| The inventory's last NQ gaps: DIX as a direction, open location vs value, Stochastic / CCI / Supertrend / Ichimoku / Heikin-Ashi | **0 of 7 pass**; the open-location table has no lead |
| Helper v2.1 ideas testable now: C11 multi-day balance break, C20 Dalton open-type gate, C23 conditional gap-and-go | **0 of 12 pass**; C23 = the regime flip in one line (NQ -$9,104 a micro 2021-25, PF 1.39 / 1.42 in 2026) |
| A regime switch on the flippers (trade a rule only while its own last 40 signals made money) | **0 of 14 pass**: cuts 2021-25 losses, cannot make a flipper pass (turns on late, too few 2026 trades) |
| Predictability map (every time of day, 34 cells) | only lead = big opening move -> continues to the close; the repo's known Drive-T effect (real, too thin for prop risk) |
| How strong must a real edge be? (bar_power.py, synthetic edges, 20-pt stops) | at 3 trades a week the bar passes a true PF 1.20 (after costs) strategy **21%** of the time, PF 1.37 58%, PF 1.80 92%; a 50K eval in 10 sessions passes only 25-35% even at PF 1.80 |
| NQ minis instead of micros ($4.68 a mini vs $19 for 10 micros) | halves the cost, rescues **nothing**: the 7 earlier AMT rules lose even at ZERO cost in at least one span |
| Other markets (MCL, MGC, M2K, MYM, 6E; ZN is not traded at MFFU) | **needs data**: none in the repo, no free legit intraday futures source reachable; ready: one line `python -X utf8 tools/other_markets_battery.py all` after the owner's NinjaTrader export |
| Research helper candidates (v1 + v2.1, 22 ideas) | testable ones run (C06, C08, C11, C20, C23): **0 pass**; 12 market-specific rule groups (34 variants) are wired for the export |

**Every rule tested tonight in one protocol table (trades/week, PF, net $, $/month, max DD, $400-risk $, eval speed, placebo):
`TABLE.md`** (generated from the result files by `results_table.py`, no hand-copied numbers).

## 1. Tested tonight: Market Profile on real TPO (time) profiles
Every earlier AMT test here used a volume profile approximated from 5m bars. A TPO profile only needs each 30-minute period's
high and low, which the 5m bars give exactly, so 2021-25 gets the same profile as 2026. Row size = ADR14 / 40 (median 6.25 pts in
2021-25, 9.5 in 2026, 15.75 in Nov-Dec). How often the conditions occur: excess high 45-60% of sessions, excess low 47-65%, poor
high 12-20%, poor low 7-11%, P-shape 7-23%, b-shape 8-10%.

Per micro (n / trades a week / PF / net $ / $ a month / max DD $):

| Rule | 2021-25 | 2026 Jan-Jun (pick) | 2026 Jul-Oct (check) | Nov-Dec 15 | placebo p (Holm) | verdict |
|---|---|---|---|---|---|---|
| EXF excess holds (fade the first test of yesterday's tail) | 222 / 1.06 / 0.92 / -$657 / -$13 / -$2,118 | 29 / 1.18 / 1.15 / +$283 / +$48 / -$1,039 | 20 / 1.16 / 1.08 / +$84 / +$21 / -$412 | 5 / 0.83 / 0.93 / -$22 | 0.010 (0.030) | REJECTED |
| PRB poor extreme breaks | 42 / 0.20 / 1.34 / +$737 / +$15 / -$806 | 2 / 0.08 / 0.56 / -$80 | 2 / 0.12 / 1.36 / +$62 | 3 / 0.50 / 2.50 / +$269 | 0.101 (0.202) | REJECTED (too rare) |
| SHAPE P / b next-day continuation | 108 / 0.52 / 1.39 / +$2,105 / +$42 / -$771 | 13 / 0.53 / 0.80 / -$207 | 6 / 0.35 / 0.00 / -$639 | 1 / +$314 | 0.256 (0.256) | REJECTED |
| control POF poor extreme fade | 45 / 0.22 / 1.06 / +$45 | 4 / 0.16 / 2.07 / +$107 | 3 / 0.17 / 4.35 / +$159 | 2 / +$96 | 0.001 | control (too rare) |
| control EXB excess extreme breaks | 155 / 0.74 / 0.92 / -$726 | 23 / 0.93 / 1.53 / +$797 | 15 / 0.87 / 1.48 / +$586 | 2 / -$349 | 0.150 | control |
| PORT (candidates positive with PF >= 1.10 in Jan-Jun = EXF only) | = EXF | | | | | REJECTED |

At a fixed $400 risk a trade (25K-size): EXF -$18,799 / -$2,956 / -$1,219 (PF 0.67 / 0.59 / 0.74: its small-stop trades are the
losers), PRB +$4,335 / +$351 / +$361 (2 trades a half), SHAPE +$2,803 / -$475 / -$2,047. MFFU eval (risk 0.4 x room, a start on
every session): no rule passes a Builder 50K within 10 sessions more than 3.4% of the time (they trade ~1 a week); 0% fail
(the 40%-of-room sizing shrinks to 0 micros before the floor). Overlap with LIT + ATLAS days: daily correlation 0.00-0.04.

- **EXF (excess holds).** Dalton: a tail of 2+ single prints at the day's extreme = the auction ended there with conviction, so the
  next test should hold. The fade does beat its coin-flip twin (placebo p 0.01, Holm 0.03: going WITH the tail retest is worse), but
  it does not make money. Per micro the gross edge is ~0 in 2021-25 (-0.03 pt a trade) and +3.5 to +6.3 pts in 2026 against 1.45 pts
  of costs (PF 0.92 / 1.15 / 1.08; with minis 0.96 / 1.17 / 1.11). At the repo's sizing (fixed $ risk, size follows the stop) it
  loses in EVERY span: -0.16 / -0.16 / -0.14 R a trade, because its small-stop trades are the losers. REJECTED.
- **PRB (poor extreme breaks).** A flat, tail-less extreme is "unfinished business", so a break should run. 2021-25 PF 1.34 on 42
  trades, but only 4 trades in all of 2026 Jan-Oct (2026's wide ranges leave few poor extremes that today's session breaks before
  noon). Fails the trade count by a mile. REJECTED (the opposite control EXB, breaks through EXCESS, made money in 2026 and lost in
  2021-25: Dalton's poor-vs-excess split does not hold up as a trade rule).
- **SHAPE (P / b continuation).** Yesterday's P-shaped (short covering) or b-shaped (long liquidation) profile, trade its
  direction from 10:00. 2021-25 PF 1.39 (+$2,105 a micro), then 2026 Jan-Jun PF 0.80 and Jul-Oct 0 of 6. The same 2021-25-only
  shape as most rejected ideas. REJECTED.

## 1b. Tested tonight: two Dalton next-day setups never tested here (addendum A, results_dalton.json)
Per micro (n / trades a week / PF / net $):

| Rule | 2021-25 | 2026 Jan-Jun | 2026 Jul-Oct | placebo p (Holm 2) | verdict |
|---|---|---|---|---|---|
| SPIKE: a late-day spike (final hour >= 0.15 ADR beyond the day's range, close in it); next day go with it if bar 0 closes above the spike, against it if below its base | 68 / 0.33 / 0.79 / -$1,061 | 7 / 0.28 / 0.57 / -$337 | 1 / 0.06 / - / +$344 | 0.50 (0.50) | REJECTED |
| NEX: neutral day (IB broken both ways) closing in its outer 15% -> next day with the close from 10:00 | 87 / 0.42 / 1.19 / +$975 | 5 / 0.20 / 0.84 / -$58 | 4 / 0.23 / 1.59 / +$158 | 0.19 (0.39) | REJECTED |

At $400 risk SPIKE -$4,429 / -$1,490 / +$688, NEX -$872 / -$729 / -$566 (avg -0.25 to -0.40 R in 2026). Both are rare (0.2-0.4 a
week) and lose the pick half. Dalton's spike rules and neutral-extreme days do not carry a mechanical edge on NQ.

## 1c. Research helper candidates our data can test (addendum B)
- **C08, drift before 10:00 ET releases** (ISM manufacturing / services, Conference Board confidence, UMich preliminary; dates
  derived by rule and checked against the repo's calendar: ISM Nov 2 / Nov 4, CB Oct 27 / Nov 24 all match; 247 release days).
  Hit test on 5m: the 09:40 -> 10:00 move points the right way for the 10:00 -> 10:05 release move **57.9% of 164 release days in
  2021-25** (+5.9 pts a day) vs 50.7% of 687 ordinary days (binomial p ~ 0.02): the published effect is visible. In 2026 it is gone:
  56.5% of 23 (mean -6.1 pts) in Jan-Jun, 45.5% of 11 (-12.0 pts) in Jul-Oct, 33% of 6 in Nov-Dec. The tradeable 1m version (enter
  09:58, out 10:05 / 10:15, $3.90 a micro with news slippage; 2026 only, 1m bars start 2025-12-29): best k 1.0 / 10:05 PF 1.16 / 2.01
  (+$123 / +$223 a micro, +$123 / +$764 at $400 risk: the stops are ~105 pts, so $400 buys 1 micro), 0.8 trades a week, coin-flip
  placebo p 0.22, **Holm 0.86** (4 variants). REJECTED: too rare, too small, not separable from chance, decayed (the paper's sample
  ends 2014; early-access practices stopped in 2013). ES check (the helper asked for ES and NQ separately; ES 5m from 2025-04-14,
  c08_es.json): release-day hit 52% of 25 (Apr-Dec 2025), 60% of 20 / 67% of 12 in the 2026 halves, but the average move the right
  way is +0.1 to +1.7 ES pts against ~0.9-1.4 pts of costs: not tradeable either.
- **C06, noise-area momentum basket (NQ + ES part)**: the repo's NQ rule `na_vm125_1000_n99_fixed` unchanged on ES (MES $5/pt),
  2025-04-14 .. 2026-12-15, $500 risk: NQ alone +$41,199 (PF on days 1.51, max DD -$10,133), **ES alone -$15,430** (0.81, -$20,190),
  50/50 basket at $250 each +$12,984 (DD -$7,597). Daily P&L correlation NQ vs ES 0.73 (0.63-0.89 by span) > the 0.6 kill line:
  **KILLED**. Two equity indices are one bet; the basket idea only works with markets that move differently (gold, crude), which
  needs the export.

## 1d. The inventory's last NQ gaps (addendum C, results_leftovers.json)
Per micro (n / trades a week / PF / net $), 2021-25 / 2026 Jan-Jun / Jul-Oct:

| Rule | 2021-25 | 2026 Jan-Jun | 2026 Jul-Oct | Nov-Dec | p (Holm) | verdict |
|---|---|---|---|---|---|---|
| DIXL: prior DIX in its top 20% (1 y) -> long 09:30-15:55 | 264 / 1.26 / 1.23 / +$9,069 | 5 / 0.20 / 9.53 / +$890 | 27 / 1.57 / 0.82 / -$774 | 0 | 0.068 (0.14) random days | REJECTED |
| DIXS: prior DIX in its bottom 20% -> short | 176 / 0.84 / 1.08 / +$2,067 | 46 / 1.87 / 1.06 / +$620 (DD -$6,284) | 12 / 0.70 / 2.81 / +$3,195 | 17 / +$2,733 | 0.16 (0.16) | REJECTED |
| STOCH 14,3,3 (5m) | 4,156 / 19.9 / 0.92 / -$18,017 | 432 / 17.6 / 0.94 / -$2,191 | 291 / 16.9 / 1.10 / +$2,291 | 0.85 | 0.69 (1.0) | REJECTED |
| CCI 20 | 4,096 / 19.6 / 0.90 / -$21,257 | 452 / 18.4 / 0.91 / -$3,464 | 291 / 16.9 / 1.03 / +$741 | 0.67 | 0.85 (1.0) | REJECTED |
| SUPERTREND 10,3 | 1,773 / 8.5 / 1.06 / +$5,559 | 202 / 8.2 / 1.04 / +$666 | 148 / 8.6 / 0.76 / -$3,041 | 0.95 | 0.035 (0.18) | REJECTED |
| ICHIMOKU 9/26/52 | 1,389 / 6.6 / 0.95 / -$3,837 | 167 / 6.8 / 0.90 / -$1,354 | 116 / 6.7 / 1.30 / +$2,319 | 0.89 | 0.44 (1.0) | REJECTED |
| HEIKIN-ASHI color change | 1,709 / 8.2 / 0.92 / -$6,944 | 219 / 8.9 / 1.17 / +$2,755 | 119 / 6.9 / 1.34 / +$2,847 | 0.94 | 0.35 (1.0) | REJECTED |

- **DIX** (dark-pool buying share, data/GEX_1d.csv): only ever used here as a filter. As a next-day direction it is the 2021-25
  bull-market drift with a tilt (long on every day made +$4,382 a micro in 2021-25; the top-20% days made +$9,069), and in
  Jul-Oct 2026 the high-DIX longs lost (PF 0.82). Not stable.
- **Open location vs yesterday's TPO value area** (the Dalton / mypivots open-location table): no cell is a lead. 2021-25 opens
  inside value drift up +15.9 pts (t 1.67) and opens above value drift down (-13.6 / -36.0 pts), but 2026 flips most cells
  (e.g. open below VAL: +81 pts on 9 days in Jan-Jun, -125 pts on 12 days in Jul-Oct).
- **Indicator families** (Williams %R = an unsmoothed stochastic): 5-20 trades a week with PF 0.90-1.06 in 2021-25; the 2026 Jul-Oct
  winners (Heikin-Ashi 1.34, Ichimoku 1.30) are the same strategies that lost 2021-25. Nothing to keep.

## 1e. Research helper CANDIDATES v2.1, the ones testable now (addendum D, results_helper_v2.json)
Per micro (n / trades a week / PF / net $); "2021-25" = Apr-Dec 2025 for ES:

| Rule | 2021-25 | 2026 Jan-Jun | 2026 Jul-Oct | Nov-Dec | p (Holm) | verdict |
|---|---|---|---|---|---|---|
| C11 N2 go (2-day balance, 2 half-hour closes outside -> target 2 x width) | 124 / 0.59 / 1.20 / +$1,649 | 5 / 0.20 / 2.59 / +$333 | 5 / 0.29 / 5.56 / +$510 | 1 / -$222 | 0.18 (0.92) | REJECTED (5 trades a half) |
| C11 N2 fail (look above / below and fail -> other end) | 99 / 0.47 / 1.29 / +$1,798 | 5 / 0.20 / 0.16 / -$436 | 3 / 0.17 / 0.00 / -$355 | 2 / -$240 | 0.45 (1.0) | REJECTED |
| C11 N3 go / fail | 38 / 1.10 / +$231 ; 28 / 0.88 / -$257 | 1 ; 0 | 1 ; 1 | - | 0.13 / 0.65 | REJECTED |
| C11 N2 go / fail with the C20 gate | 100 / 1.05 / +$342 ; 29 / 1.22 / +$415 | 4 / 2.21 ; 4 / 0.29 | 3 / +$621 ; 3 / 0.00 | - | 0.39 / 0.60 | REJECTED |
| C20: 10:00 drive (09:30-10:00 >= 0.15 ADR, stop 0.6 ADR, to 15:55) | 604 / 2.89 / 1.16 / +$10,986 | 82 / 3.33 / 1.02 / +$326 | 53 / 3.08 / 1.03 / +$225 | 16 / 0.77 / -$1,175 | 0.15 (0.23) | REJECTED |
| C20: the same, only on OD / OTD / OAOR-accepted opens | 554 / 2.65 / 1.18 / +$11,285 | 69 / 2.80 / 1.05 / +$532 | 49 / 2.85 / 1.05 / +$382 | 16 / -$1,175 | 0.12 (0.23) | REJECTED (gate adds +0.02-0.03 PF) |
| C23 gap-and-go NQ, no fill in 30 min | 257 / 1.23 / 0.70 / -$9,104 | 33 / 1.34 / 1.39 / +$1,532 | 25 / 1.45 / 1.42 / +$1,017 | 9 / 5.56 / +$4,606 | 0.38 (1.0) | KILLED (loses 2021-25) |
| C23 gap-and-go NQ, 60 min | 230 / 1.10 / 0.68 / -$8,655 | 33 / 1.12 / +$431 | 21 / 2.69 / +$2,051 | 9 / +$2,407 | 0.52 (1.0) | KILLED |
| C23 gap-and-go ES, 30 / 60 min | 47 / 0.56 / -$1,629 ; 40 / 0.66 / -$912 | 0.73 / -$795 ; 0.64 / -$880 | 1.22 / +$326 ; 1.31 / +$390 | - | 0.84 / 0.53 | KILLED |

- C11's two-day balances are rare in 2026's wide ranges (5 go trades a half); in 2021-25 the go side made PF 1.20 at 0.6 a week.
- C20: Dalton's open types (NQ 2021-26: OD 279, OTD 436, OAIR 319, OAOR 24, OAOR accepted 169 sessions) add almost nothing as a gate.
- C23 is the cleanest picture of the problem: the same rule earns +$1,532 / +$1,017 a micro in the 2026 halves and loses -$9,104 in
  2021-25. That is the regime flip the helper describes (2026 trending / high-vol vs 2021-25), not an edge.

## 1f. A regime switch on the regime-flippers (addendum E, results_switch.json)
Almost everything flips sign between 2021-25 and 2026. Tested once (pre-registered, nothing tuned): a rule takes a signal only while
its own last 40 signals (taken or not) made money. 15 rules with >= 150 signals. Per micro PF / net $, 2021-25 | Jan-Jun | Jul-Oct:

| Rule | all signals | switched (trades / PF / net $) | p (Holm) |
|---|---|---|---|
| C23 gap-and-go NQ 30 min | 0.70 / -$9,104 \| 1.39 / +$1,532 \| 1.42 / +$1,017 | 42 / 0.45 / -$2,519 \| 10 / 1.29 / +$349 \| 25 / 1.42 / +$1,017 | 0.15 (1.0) |
| Heikin-Ashi | 0.92 / -$6,944 \| 1.17 / +$2,755 \| 1.34 / +$2,847 | 725 / 0.85 / -$5,449 \| 132 / 1.44 / +$4,176 \| 85 / 1.68 / +$3,730 | 0.21 (1.0) |
| DIX long | 1.23 / +$9,069 \| 9.53 / +$890 \| 0.82 / -$774 | 132 / 1.23 / +$3,599 \| 5 / 9.53 / +$890 \| 24 / 0.80 / -$868 | 0.13 (1.0) |
| 10:00 drive | 1.16 / +$10,986 \| 1.02 / +$326 \| 1.03 / +$225 | 382 / 1.26 / +$10,660 \| 58 / 0.95 / -$576 \| 11 / 0.34 / -$959 | 0.18 (1.0) |
| NQ opening drive (helper C02 v1-b, out 15:55) | 1.40 / +$18,353 \| 1.21 / +$1,706 \| 1.58 / +$3,138 | 294 / 1.58 / +$18,295 \| 48 / 1.21 / +$1,706 \| 25 / 1.32 / +$1,216 | 0.013 (0.18) |

0 of 14 pass (the control EXB is reported in the json). The switch cuts the 2021-25 damage (C23 -$9,104 -> -$2,519) but cannot
make a regime-flipper pass: it turns on late and off late, and in 2026 it leaves too few trades. The closest is again the NQ
opening drive (switched: PF 1.58 / 1.21 / 1.32, but 1.4 trades a week in Jul-Oct and Holm 0.18).

## 2. Look deeper: the NQ predictability map (predmap.md, predmap.json)
Instead of one more named setup: for each time of day, how far does NQ keep going (or snap back) after its 30% biggest moves, vs the
1.45 pts a micro round trip costs? 34 cells x 4 spans (mean forward pts in the move's direction, t-stat):

- **Only lead (same sign and > cost in all three spans): a big move from the 09:30 open, measured at 09:45 / 10:00 / 10:30 / 11:00,
  keeps going to the close**: +15.7 / +16.2 / +27.7 / +16.8 pts in 2021-25 (t 1.2-2.7), +24.7 / +25.9 / +18.1 / +2.2 in 2026 H1
  (t 0.1-0.6), +26.3 / +52.2 / +8.9 / +7.9 in Jul-Oct (t 0.2-1.4). This is the repo's known Drive-T / opening-drive effect
  (2026-12-07: PF 1.19 / 1.84 / 1.25, "real but thin", paper shadow). Not new; its noise (t < 1.5 in 2026) is why it cannot carry
  prop-firm size.
- Everything else is noise or flips sign between spans: the next-30-minute cells are all within +/- 1 to 28 pts with |t| < 2 and no
  consistent sign; the Gao first-30 -> last-30 cell is -2.3 / -2.0 / +12.4 (wrong sign 2021-25, as found 11-17); overnight -> RTH is
  a 2021-25-only reversal (-25 pts, t -2.0; = the rejected gap fade).
- **Cost wall** (gross edge a trade needs just to pay costs): 5-pt stop 0.29 R (minis 0.15 R), 10-pt 0.145 R (0.073), 20-pt
  0.072 R (0.037), 40-pt 0.036 R (0.018). The tight-stop families that died here needed 0.1-0.3 R of gross edge per trade; the map
  shows the only persistent effect is a drift of a few % of ADR that needs wide stops.

**Does doing well in one span predict the next? (span_consistency.json)** Across the 16 rules tested here with >= 8 trades in every
span (tonight's + the 7 day-1215 AMT rules + the helper's C02 / C10 run on NQ), the rank correlation of PF is +0.5 between 2021-25 and
each 2026 half, but almost all of it is ONE family: the only rules with PF >= 1.15 in all three spans are the four opening-drive
variants (C02 run at NQ's 09:30 open: 1.28 / 1.32 / 1.52 ... = the repo's 15-minute drive / Drive-T, already a paper shadow;
Holm 0.16-0.17, Nov-Dec 2026 PF 0.46-0.55, 1.86 trades a week in Jan-Jun, $2,000-4,700 drawdown per micro). Everything else that
looks good in one span is noise or regime. **Counter-check on ES (xmarket_ES_5m.json, MES, 2025-04-14 ..): the same opening drive
LOSES in 2026 (PF 0.67-0.71 Jan-Jun, 0.43-0.61 Jul-Oct, 0.43-0.79 Nov-Dec; costs only 1.7-4.3% of R) and is flat in Apr-Dec 2025
(0.83-1.10).** So even NQ's one consistent effect does not carry to its closest sister market over the same months: it is NQ's own
behaviour (or partly luck), not a general "index opening auction" law. The opening drive on gold, crude, Russell and Dow (C02 at
their own opens) is exactly what the export would test next; tonight's ES result says to expect less, not more.

## 2b. What edge is the hunt actually looking for? (bar_power.py, bar_power.json)
Synthetic strategies with a KNOWN edge (2R target / 1R stop, a 20-pt NQ stop = $40 a micro + $2.90 costs, N trades a week), run
through (a) the repo's proof bar (PF >= 1.15 and net > 0 in 2021-25, 2026 Jan-Jun and Jul-Oct, plus significance after 5 variants)
and (b) the MFFU Builder 50K eval at the owner-approved 0.4 x room sizing. % of simulated histories:

| true edge before costs (R a trade) | (a) passes the bar at 1 / 2 / 3 / 4 a week | (b) 50K eval pass in 10 sessions at 1 / 2 / 3 / 4 a week | (b) pass in 30 sessions |
|---|---|---|---|
| 0.00 (no edge) | 0 / 0 / 0 / 0 | 1.4 / 4.6 / 6.6 / 10.4 | 6.9 / 13.0 / 15.1 / 16.4 |
| +0.10 | 0.6 / 1.2 / 1.2 / 0.9 | 1.6 / 5.7 / 9.4 / 11.9 | 9.2 / 18.3 / 22.0 / 21.5 |
| +0.15 | 2.1 / 5.1 / 6.5 / 6.8 | 1.9 / 6.5 / 10.8 / 15.4 | 10.9 / 21.0 / 24.7 / 26.8 |
| +0.20 | 6.7 / 15.2 / 21.4 / 22.2 | 2.0 / 7.7 / 12.5 / 17.6 | 11.8 / 24.9 / 29.6 / 31.1 |
| +0.30 | 24.2 / 50.1 / 58.4 / 60.9 | 2.8 / 9.4 / 16.3 / 24.3 | 16.5 / 30.9 / 37.8 / 41.4 |
| +0.50 | 64.5 / 85.8 / 91.6 / 94.4 | 4.8 / 14.9 / 24.8 / 35.0 | 24.0 / 48.5 / 57.2 / 63.5 |

What this means in plain words:
- **The bar is built to accept only big edges.** Costs on a 20-pt stop are 0.07 R a trade, so the true PF after costs is: +0.15 R
  -> 1.12, +0.20 R -> 1.20, +0.30 R -> 1.37, +0.50 R -> 1.80. A real strategy with PF 1.20 after costs (+0.20 R before costs, about
  $600 a month at $400 risk and 3 trades a week) passes 1 time in 5; the bar reliably passes only PF ~1.4-1.8 strategies. Most
  misses happen on the short 2026 check windows (4-6 months = 50-80 trades). That is the price of never adopting a fluke after
  ~20,000 variants: deliberate, and the owner's rule. It also means the repo's "real but thin" near-misses (Drive-T, noise-area
  momentum, opening drive on quiet nights) are probably real edges of this size, not noise; what stops them is the next point.
- **The MFFU eval needs LIT-class edges.** With 0.4 x room sizing a strategy never fails, it gets STUCK (size shrinks to 0 micros):
  with no edge, 25-65% of 30-session paths end stuck. Even +0.5 R a trade at 3-4 a week passes in 10 sessions only 25-35% of the
  time (live LIT's 2-week pass is ~50% in 2026 because its 2026 trades average far more than +0.5 R with 2-8 R targets).
- So the hunt is not for "any edge": it is for a **second LIT-class edge (+0.5 R a trade or more)**, or for **several small edges on
  markets that move independently** (a basket), which needs the other-market data.

## 3. The NQ mini cost lever (minis.py, minis.json)
MFFU charges $4.68 a round trip for one NQ (= 10 micros of exposure) vs $19.00 for 10 MNQ: $1.47 instead of $2.90 a
micro-equivalent with the 1-tick slippage. Re-scored the 7 day-1215 AMT rules unchanged at micro cost / mini cost / ZERO cost:
**none passes even at zero cost** (gross PF 2021-25 / Jan-Jun / Jul-Oct: ORR 0.80 / 2.03 / 0.32, OTD 1.04 / 0.75 / 0.15, ONI 0.84 /
0.52 / 8.21 (5 trades), NPOC 0.99 / 0.25 / 0.70, BALGO 1.02 / 3 trades / 1, BALFAIL 0.62 / 0 / 0, VMIG 1.07 / 1.49 / 0.40). Those rules
have no edge to rescue. Minis are worth using anyway for any rule at >= 10 micros (the 50K eval sizes, stops under ~35 pts):
the LIT study (lit-money-batch2) put that at +$36 / +$12 a month for LIT.

## 4. Other markets
- Repo: no CL / GC / RTY / YM / 6E / ZN futures bars (data/, data/tv_exports, data/ltf, data/clean checked); ES 5m only from
  2025-04-14.
- Free legit source: cmegroup.com and stooq.com refuse from this container; EIA (eia.gov) has free NYMEX crude settlements but daily
  closes only (no intraday, no prop-legal day trade can be tested on them); FRED has spot prices, not futures. Yahoo / CFD sources are
  banned. **None exists** that meets the rules. (TradingView exports of GC1! / CL1! / 6E1! would be legal too, via
  `data/import_futures.py csv`, but come in small 5m chunks; the NinjaTrader export is one file per market.)
- **Ready for the owner's export (built and tested tonight):** `python -X utf8 tools/other_markets_battery.py all` (every exported
  market: MCL, MGC, M2K, MYM, 6E, with MFFU's real costs) or `... <SYM>` for one market (`tools/other_markets.py <SYM> --battery` is
  the same) runs: the 7 day-1215 AMT rules, tonight's TPO rules, and the research helper's market-specific rules (`xmarket.py`,
  next bullet), each with that market's tick, $ per point, costs and pit session, the same bar and a verdict line.
  `tools/other_markets.py <SYM>` (no flag) still runs LIT itself on the market. Checks: on NQ the battery reproduces
  research/day-1215-amt/results.json exactly (all 21 rule x span rows) and tonight's TPO results; selftests on synthetic gold /
  crude / euro exports; tests 25/25 (`tests.test_other_markets_battery`) + 33/33 (`tests.test_other_markets`).
- **ES demo (the one other market we have, MES, 2025-04-14 .. 2026-12-15):** 0 of 13 rules pass; none is positive in both 2026
  halves with PF >= 1.15 and all trade under 1.1 a week (research/other_markets/ES_battery.json).
- **The helper's v2.1 spec is wired (xmarket.py, 75a7ee39):** C02 volatility-state opening-range breakout (pit-open price +- 0.25 /
  0.5 x ATR14, first cross by 12:00, stop = the other side, out 14:25 crude / 13:25 gold; gated on 20-day realized vol in the top
  30% of its year) + the Drive-T port; C03 EIA R1 front-run / R2 fade / R3 break / R4 10:30-11:00 momentum; C07 on the 6E mini
  with a high-VIX variant and the daylight-saving shift of the fixes; new C14 gold "Asia up, US down" (vs always-long), C24 crude
  momentum into the settle, C25 gold flat-day breakout, C13 gold settlement momentum, C16 FOMC-day long euro. Not wired (documented
  in xmarket.py): C17 (its rule holds across MFFU's 16:10 close), C18 (discretionary node choice), C19 (needs 2010-20 history),
  C15 (an overlay once 3+ markets exist). MFFU's real round trips in the rules (MCL $1.16, MGC $2.20, 6E $5.12).
  Checks on the data we have: the vol-state ORB on NQ 1.21 / 1.17 / 0.79 (plain) and 1.03 / 0.95 / 0.94 (vol-gated), on ES 0.89 /
  1.04 / 0.61 and 0.73 / 0.88 / 0.30 (2021-25 / Jan-Jun / Jul-Oct): the gate does nothing on equity indices, which is what the
  helper expected (Lundstrom's result is about crude); crude and gold need the export.
- Costs: xmarket.py and `... battery all` use MFFU's instrument-list round trips (MCL $1.16, MGC $2.20, M6E $1.44, 6E $5.12,
  M2K / MYM $1.90). A single-market battery or LIT run still needs `--comm` (their default for MGC / MCL is the old $2.40 estimate):
  `--comm 1.16` for MCL, `--comm 2.20` for MGC.

## 5. Research helper candidates (night-1217-edge-research)
v1 (10 candidates, commit 77d0e01e): C08 and the NQ/ES part of C06 tested above (both rejected). v2.1 (22 candidates, commits
cdcc7479..6e5d962e): the three testable now (C11, C20, C23) tested above, 0 of 12 pass. C01 (LIT on MGC / MCL / M2K /
MYM), C02 (pit-open drive on gold / crude), C03 (crude EIA Wednesday), C07 (FX-fix cycle), C09 (6E London Asian-range break),
C10 (round-number cascades / bounces) need the owner's other-market export: **needs-data**. C04 / C05 need the PC's tick year
(NQ / ES order flow): **needs-data**. v2 / v2.1 landed early (22:40-23:00 ET): its testable ideas are section 1e, its market rules
are wired (section 4). v3 (03:00) and FINAL (a700d5c7, 04:00): no new candidates; "nothing left our NQ / ES data can test".

## 6. What data would change this verdict (and the owner's hands-only steps)
Nothing tested tonight passes; on NQ bars the honest reading is that the remaining edges are regime bets (works in 2021-25 or in
2026, not both) or real-but-thin effects (the opening drive) that a $1,000-2,000 trailing floor cannot carry. Three things could
change that, in this order:
1. **Other-market 1-minute history (biggest, 10 min a market):** NinjaTrader 8 > Tools > Historical Data > Export, Last, Minute 1,
   01/01/2021 to today, instruments `MCL ##-##` and `MGC ##-##` first (crude moves against NQ in 2026, gold ~0 correlation; MFFU
   round trips $1.16 / $2.20), then `M2K ##-##`, `MYM ##-##`, `6E ##-##` (docs/OTHER_MARKETS.md, steps 1-4). Then ONE line runs
   everything on every exported market: `python -X utf8 tools/other_markets_battery.py all` (AMT + TPO rules + the helper's market
   rules: 12 groups, 34 variants, MFFU costs built in), plus LIT itself per market: `python -X utf8 tools/other_markets.py MCL --comm 1.16` /
   `... MGC --comm 2.20`. What it would show: whether the volatility-state crude breakout (published +13-36 bps a day out of sample,
   only in volatile crude) and LIT hold on markets that do not move with NQ, which is the only way to build the basket that makes
   thin edges carry prop risk.
2. **The PC's order-flow tick year (one-time sign-in):** `python -X utf8 -m engine.ofgitpush --signin` on the PC (branch `of-store`
   does not exist yet, so nothing has been uploaded). It unlocks the frozen order-flow rules (trapped traders, initiative beyond
   value, CVD) on ~313 days instead of 53, and ES's deeper book.
3. **Time:** the bar_power table says the 2026 check windows (4-6 months) are too short to confirm a PF 1.2-1.4 edge. The
   near-misses already in paper shadow (Drive-T, the noise-area rule) need months of forward paper trades, not more backtests.

## Files
DESIGN.md (pre-registration + addenda A-D) · tpo.py -> results_tpo.json (batch 1), results_dalton.json (addendum A) · predmap.py ->
predmap.json / predmap.md · minis.py -> minis.json · c08_prerelease.py -> c08.json, c08_es.json · c06_basket.py -> c06.json ·
leftovers.py -> results_leftovers.json (addendum C) · helper_v2.py -> results_helper_v2.json (addendum D) · switch.py ->
results_switch.json (addendum E) · bar_power.py ->
bar_power.json · span_consistency.json · xmarket.py (other-market rules; NQ / ES checks xmarket_NQ_5m*.json, xmarket_ES_5m.json) ·
results_table.py -> TABLE.md · INVENTORY_TESTS.md (what was tested before, family -> verdict, gaps) · tools/other_markets_battery.py
(the one-command battery) + tests/test_other_markets_battery.py.
