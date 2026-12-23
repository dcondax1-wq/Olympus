# d-pm: backtest like a fund manager (lane d-pm, wave 5, night 12-23). Research only.

PREREG 78a79087 (committed before any run). Nothing in engine/, server.py, live_model*.json or config/ touched; no orders, no arming.
Trading stays OFF to Tue 01-05 (owner 12-22). Full tables: `TABLES.md`. Code: `streams.py`, `fills.py`, `scorecard.py`,
`sizing.py`, `table.py` (re-run all in ~2 min: see the end).

## Blunt answer first
1. **What was wrong in our backtests, and how much.** The fill mechanics (fast-bar slippage, limit queue, which-hits-first inside
   a bar) barely matter: IBX moves less than $50 over 5 years, ATLAS -$1,574 in 2021-25 and -$54 in 2026. **The one flaw that
   matters is the entry price.** Our backtests buy at the 5-minute open + 1 tick. ATLAS's 3 real fills came in 10-16 ticks worse
   (tools/atlas_fills, 2026-11-20). IBX enters with the same kind of order (market, just after a 5m close, on a breakout).
   - ATLAS 2021-25 at $250 a trade: **+$12,318 in the backtest, +$400 at 3 ticks a side, -$15,688 at 6, -$36,368 at 10.** Its
     long-run edge is gone at 3 ticks. 2026 survives even 10 ticks ($29,439 -> $24,872).
   - IBX 2021-25: +$13,263 -> +$10,816 at 6 ticks, +$8,848 at 10. Jul-Oct 2026: +$336 -> +$89. IBX bends but keeps its edge.
   - Why ATLAS is so sensitive: tight stops (median 31 pts) = about 5 micros a trade, so every tick costs 5x. Costs already eat
     $17,652 of ATLAS's $59k gross; at 1.5x costs its 5-year net drops $41,757 -> $32,931.
   - Smaller fixes, all made in this lane's code: 16 ATLAS trades are listed twice in `research/anatomy/trades_atlas.json` (two
     members on the same bar; live holds one position). That file feeds s-prop, s-funded and d-business. The MFFU sims also dropped
     trades on 3 holiday half-days (ATLAS -$287). And "$250 risk" is really $205-239 on average, because micros are whole numbers.
2. **Which strategy deserves how much risk** (fund view: size by each one's own swings, not a flat $250).
   - **ATLAS: about 1/3 of today's size (~$80 a trade on a 25K).** At $250 a trade, ATLAS swings $447 a day. A 25K with a $1,000
     trailing loss can hold about $125 a day. At vol-target size on a funded 25K, the chance of a first payout from $0 goes
     **78% -> 96% in a 2026-like market** and **16% -> 31% in a 2021-25-like one**. Blow-ups per 6 months drop **0.8 -> 0.09**
     (2026-like) and **7.2 -> 1.2** (2021-25-like). The cost is money: the 25K seat makes **$384 -> $315 a month** (2026-like).
     That fails the pre-registered rule (more $ AND not more blow-ups), so it is a card only.
   - **IBX: $250 is already right** (it swings $145 a day; vol target leaves it at 0.93x).
   - **RG-MAIN: about 0.4x.** It is the only stream where smaller beats flat under the rule, on all 3 seats. But it still loses
     on the 25K seat in a 2021-25 market (-$14 a month) and its top 5 trades carry 48% of its profit. Forward paper only.
   - **A-: 0.5x. PBIB / PBOD: about 1x**, but both are too small to pay out on MFFU (first payout from a 50K eval is 0-22%).
3. **Does a book beat ATLAS alone? On a normal account, yes. On MFFU, no.** All 6 together at $250 each are uncorrelated (daily
   correlations -0.02 to 0.26) and double the Sharpe (2.21 vs 1.11). In 2021-25 the book makes $1,788 a month where ATLAS makes
   $238. But MFFU's $1,000-2,000 trailing loss and payout caps bind first. Under the pre-registered rule, **no book beats ATLAS
   alone on any seat** (Builder 25K, Builder 50K, Rapid 25K; at most 2 of 4 market types). The book wins in a 2021-25 market
   (Builder 25K: +$131 vs -$36 a month, blow-ups 4.8 vs 7.2) and loses in 2026 (blow-ups 4.7 vs 0.8). Fund lesson: the book is
   insurance for when ATLAS's 2026 edge fades. Today it costs more blow-ups than it saves.

## 1. Backtest audit: every way it can mislead, its $ size, and the fix
$ = at $250 risk a trade, 2021-10-18 .. 2026-12-17 unless marked. "Fixed here" = in this lane's research code only.
| # | flaw | IBX | live ATLAS | fix |
|---|---|---|---|---|
| 1 | **Entry at the 5m open + 1 tick** (real market orders right after a 5m close fill later) | 2021-25 -$2,447 at 6 ticks / -$4,415 at 10 (Jul-Oct +$336 -> +$89) | **2021-25 -$11,918 at 3 ticks, -$28,006 at 6**; 2026 -$2,599 at 6 | report every stream at 1 / 3 / 6 / 10 ticks a side; judge at 6 until ATLAS has 10+ real fills (only 3 measured) |
| 2 | One uniform 1-tick slippage (fast bars slip more) | -$30 (4% of entries in fast bars) | -$1,574 2021-25 (293 fast entries, 320 fast stops), -$54 2026 | fixed here: +1 tick on market entries and stop exits in a fast bar (range >= 2x median of the last 20) |
| 3 | Limit orders fill on a touch, no queue | +$43 (the harness charges 1 tick on targets; touch-only targets are rare) | 1 of 223 targets only touched (11 could not be checked) | fixed here: a limit fills only when price trades 1 tick through, AT the limit |
| 4 | Stop and target inside one bar (which hit first?) | 0 such bars (stop 86 pts, target 2R) | 2026 units already walk 1m; before that, stop first | the harness already assumes the worst (stop first), so it understates if anything. Fixed here: 1m decides where data/NQ_1m.csv covers (2025-12-29 on) |
| 5 | $1.90 a micro with tight stops | costs $1,815 (2% of P&L); x1.5 = -$908 | **costs $17,652 (4.7% of P&L, ~5 micros on 31 pt stops); x1.5 = -$8,826** | show cost share + a 1.5x-cost line on every card; prefer wide-stop rules on MFFU |
| 6 | Rolls / contract seams | 0 roll exits; back-adjusted, never held across a seam | same; after 10-16 the bars are MNQ (wicks +/-0.3 pt): sweep-based stops see MNQ wicks | none needed for rolls. **Fixed here:** the MFFU calendar skipped 3 holiday half-days (ATLAS -$287, A- -$267, LIT -$422 dropped) |
| 7 | Picking the best of a grid | best of 300 playbook cells (s-ibext-fwd: a random best-of-300 passes CG-1 17-46% of the time); neighbours $10.3-14.2k vs $13.3k = no sharp peak | members tuned on 2026: 2026 $2,473/mo vs 2021-25 $238/mo, a 10x gap selection alone would produce | plan with the out-of-sample rate (2021-25), not 2026; keep CG-1's luck checks |
| 8 | Look-ahead (day type, VIX timing) | none: gap at 09:30, IB done 10:30, ADR20 / VIX from the prior day, scheduled news | none: VIX = prior close (tools/second_ema) | none of the 6 candidates uses the close-of-day "day type". d-playbook's `daytype` context does: never gate on it |
| 9 | Periods too short for 1-3 trades a week | t = 2 needs 158 trades at its 2021-25 edge (had 367: ok); 2026 windows of 30-60 trades cannot prove anything | t = 2 needs **6,571** trades at its 2021-25 edge (had 1,112, t 0.8): 2021-25 shows no proven edge | report "trades needed for t = 2" beside every period; never judge a 4-month window alone |
| 10 | "$250 risk" is not $250 | average real risk $221; 87 trades where 1 micro risks more than $250 | average real risk $215; R x $250 (fractional) would claim $52,229 vs $41,757 real | always size in whole micros (done in streams.py); never report R x $250 as dollars |
| 11 | Double-counted trades | none | **16 entries listed twice** in research/anatomy/trades_atlas.json (EMA + MACD on one bar); one position live | fixed here (dropped); s-prop / s-funded / d-business numbers are slightly off (same-day double risk) |
| 12 | Closed-trade drawdown only | max DD $1,940 closed / $1,970 with open loss | $9,638 / $9,711 | small at strategy level; the MFFU sims already count open losses |
| 13 | Judged alone, flat size, pass/fail | - | - | PM scorecard below (section 2) and per-stream risk (section 3) |

Fill-model re-run (`fills.py`; all switches off = the harness, row for row: identity check True):
| run ($250 a trade) | 2021-25 | 2026 H1 | Jul1-Oct16 | FRESH | all 2026 |
|---|---|---|---|---|---|
| IBX harness (today) | $13,263 / PF 1.45 | $2,303 / 1.51 | $336 / 1.11 | $3,879 / 7.15 | $6,518 / 1.78 |
| IBX realistic (fast + trade-through + 1m) | $13,276 / 1.45 | $2,302 / 1.51 | $336 / 1.11 | $3,879 / 7.15 | $6,518 / 1.78 |
| IBX realistic + 6 ticks a side | $10,816 / 1.35 | $2,089 / 1.45 | $199 / 1.06 | $3,807 / 6.90 | $6,095 / 1.71 |
| IBX realistic + 10 ticks a side | $8,848 / 1.28 | $1,919 / 1.41 | $89 / 1.03 | $3,749 / 6.70 | $5,757 / 1.66 |
| ATLAS golden fills (today) | $12,318 / 1.08 | $20,578 / 2.97 | $5,829 / 2.58 | $3,032 / 1.76 | $29,439 / 2.62 |
| ATLAS realistic | $10,744 / 1.07 | $20,530 / 2.96 | $5,823 / 2.58 | $3,032 / 1.76 | $29,385 / 2.62 |
| ATLAS realistic + 3 ticks a side | $400 / 1.00 | $19,923 / 2.83 | $5,590 / 2.44 | $2,888 / 1.70 | $28,401 / 2.50 |
| ATLAS realistic + 6 ticks a side | -$15,688 / 0.91 | $19,012 / 2.64 | $5,156 / 2.24 | $2,672 / 1.63 | $26,840 / 2.34 |
| ATLAS realistic + 10 ticks a side | -$36,368 / 0.81 | $17,798 / 2.42 | $4,690 / 2.04 | $2,384 / 1.53 | $24,872 / 2.15 |
On MFFU (Builder 25K seat, 6 months, 2026-like): ATLAS at 6 ticks makes $340 a month vs $384, with 1.08 vs 0.80 blow-ups. In a
2021-25 market it loses $85 a month with 9.9 blow-ups. IBX at 6 ticks: $58 vs $68 a month. A-, RG and PBIB/PBOD were not
re-simulated (their lanes left trade lists, not signal files). Their stops are 68-86 pts (1.4-2.7 micros), so they sit nearer
IBX than ATLAS.

## 2. PM scorecard (flat $250 a trade, whole micros, costs in; full table in TABLES.md)
| strategy | $/mo 2021-25 / 26H1 / Jul-Oct / FRESH | Sharpe (21-25 / 2026) | Sortino | MAR | max DD | days under water | worst month | top-5 trades share | daily swing at $250 | risk share / profit share in the 6-book |
|---|---|---|---|---|---|---|---|---|---|---|
| live ATLAS | $238 / $3,376 / $1,569 / $1,447 | 1.11 (0.40 / 4.17) | 2.67 | 0.82 | $9,621 | 526 | -$3,176 (2023-12) | 24% | $447 | 30% / 27% |
| IBX | $256 / $378 / $90 / $1,851 | 1.61 (1.46 / 2.17) | 3.01 | 1.92 | $1,940 | 231 | -$956 | 21% | $145 | 6% / 13% |
| A- | $578 / $368 / $716 / $2,165 | 1.59 (1.55 / 1.74) | 3.37 | 2.47 | $2,997 | 172 | -$1,731 | 24% | $294 | 20% / 25% |
| RG-MAIN | $479 / $1,163 / $1,479 / $791 | 0.98 (0.78 / 1.76) | 2.62 | 1.02 | $7,231 | 646 | -$4,355 | **48%** | $473 | **39% / 25%** |
| PBIB | $93 / $154 / $51 / $612 | 0.81 (0.70 / 1.20) | 1.53 | 0.68 | $1,990 | 265 | -$842 | **60%** | $106 | 3% / 5% |
| PBOD | $145 / $20 / $303 / -$214 | 0.83 (0.92 / 0.44) | 1.50 | 0.78 | $2,012 | 389 | -$968 | 36% | $119 | 3% / 5% |
| live LIT (reference) | $45 / $2,161 / $1,772 / -$585 | 0.94 (0.15 / 3.16) | 2.50 | 0.42 | $9,282 | **1,189** | -$1,580 | 42% | $265 | - |
Correlation to NQ's daily move: all between -0.15 and +0.05. None of these is a hidden "long Nasdaq" bet.
Marginal value (6-book at $250 each): drop ATLAS -$656 a month, Sharpe 2.21 -> 1.94. Drop A- -$618, Sharpe -> 1.93. Drop IBX -$310
and max DD **rises** $13.3k -> $14.9k. Drop RG: Sharpe 2.21 -> **2.24** and max DD $13.3k -> $10.5k. RG adds money but adds more
risk than it earns its share for.
Regime map (labels from the prior day only; same sign in 2021-25 AND 2026 marked): ATLAS loses when **VIX < 15** (-$5,031 /
-$1,344: both halves, 314 trades) and makes its money at VIX 15-20 (+$16,022 / +$26,987). IBX does best in high-vol and down-trend
days. RG's profit is the mid-vol tercile ($26.8k of $39k). These are hypotheses for a pre-registered test, not filters to switch on.

## 3. Sizing like a PM, fitted to MFFU (sizing.py; 2,000 paths a cell, s-funded corrected sim, owner's eval prices)
Builder 25K seat, 6 months, a new eval after every blow-up: **owner $/month net of fees / blow-ups per 6 months / P(any payout)**
| stream | sizing | avg risk a trade | 2021-25 market | 2026 H1 | Jul1-Oct16 | all 2026 | beats FLAT (rule) |
|---|---|---|---|---|---|---|---|
| ATLAS | FLAT | $215 | -$36 / 7.18 / 31% | $516 / 0.86 / 100% | $289 / 0.29 / 93% | $384 / 0.80 / 98% | - |
| ATLAS | VOL | $81 | -$14 / 1.22 / 11% | $418 / 0.06 / 100% | $245 / 0.02 / 94% | $315 / 0.09 / 97% | no (1 of 4) |
| ATLAS | KELLY | $79 | -$14 / 1.10 / 11% | $403 / 0.05 / 99% | $239 / 0.02 / 93% | $301 / 0.09 / 96% | no (1 of 4) |
| IBX | FLAT | $221 | $3 / 0.58 / 20% | $31 / 0.98 / 39% | -$14 / 2.13 / 15% | $68 / 1.03 / 53% | - |
| IBX | VOL | $215 | -$3 / 0.56 / 16% | $31 / 0.98 / 39% | -$11 / 1.96 / 17% | $70 / 0.97 / 54% | no (2 of 4) |
| RG | FLAT | $234 | -$31 / 3.50 / 13% | -$1 / 3.80 / 31% | -$17 / 3.16 / 18% | $2 / 3.00 / 27% | - |
| RG | VOL | $177 | -$14 / 2.04 / 14% | $83 / 1.84 / 55% | -$24 / 2.86 / 12% | $36 / 1.91 / 37% | **YES (3 of 4)** |
| A- | FLAT | $239 | $47 / 2.64 / 48% | $3 / 4.97 / 39% | $132 / 2.45 / 70% | $78 / 3.37 / 60% | - |
| ALL6 book | BOOK-FLAT ($250 each) | $226 | $51 / 10.78 / 71% | $446 / 5.21 / 97% | $372 / 6.09 / 94% | $437 / 4.74 / 98% | - |
| ALL6 book | BOOK-RB (risk budget) | $151 | **$131 / 4.82 / 73%** | $469 / 5.24 / 98% | $303 / 5.70 / 89% | $407 / 4.65 / 96% | no (1 of 4) |
| ATLAS + IBX | BOOK-FLAT | $216 | -$11 / 6.98 / 40% | $576 / 1.29 / 100% | $297 / 1.81 / 92% | $460 / 1.22 / 98% | - |
| ATLAS + IBX | BOOK-RB | $106 | $20 / 1.28 / 34% | $471 / 0.40 / 99% | $224 / 1.48 / 84% | $403 / 0.68 / 97% | no (1 of 4) |
First payout odds from $0 on a funded 25K (blown before it): ATLAS FLAT 16% / 78% (2021-25 / 2026 market), VOL **31% / 96%**
(blown 58% / 4% vs 84% / 22%). ATLAS+IBX BOOK-RB 50% / 83%. IBX FLAT 58% / 62%. Builder 50K eval -> first payout: ATLAS FLAT
5% / 58%, VOL 5% / 77%. ATLAS+IBX BOOK-RB 8% / 83%. Same pattern on the 50K and Rapid seats (TABLES.md).
Book vs ATLAS alone (pre-registered rule): **0 of 36 comparisons pass** (2 books x 2 sizings vs ATLAS FLAT / VOL / KELLY on 3 seats; best = 2 of 4 market types).

## How we judge a strategy from now on (proposal: a scorecard beside CG-1, not instead of its luck checks)
1. **CG-1 first** (luck: placebo, DSR, neighbours, ES, every period). A strategy that fails CG-1 never reaches the scorecard.
2. **Costs at 6 ticks a side** for every market-order entry right after a bar close (until ATLAS has 10+ real fills). Report
   1 / 3 / 6 / 10 ticks, and the 2021-25 net at 6 ticks must stay > 0.
3. **The PM card, one line per strategy:** $/month per period, Sharpe, Sortino, MAR, max DD $ AND days under water, worst month,
   top-5-trades share (> 40% = a red flag), "trades needed for t = 2" vs trades it had, daily swing at $250, correlation to the
   others and to NQ.
4. **Size from the swing, not a flat $250:** risk a trade = $250 x (account's daily allowance / the strategy's daily swing),
   allowance = trailing loss / 8 ($125 on a 25K), capped 0.25x-2x. Today: ATLAS ~0.3x, RG ~0.4x, A- ~0.5x, IBX / PBIB / PBOD ~1x.
5. **Book test before a second strategy goes on an account:** it must raise 6-month $/month without raising blow-ups in 3 of 4
   market types including 2021-25, on the account it would trade.
6. **Plan with the out-of-sample rate.** Use 2021-25 as the planning number, not 2026, for anything tuned on 2026.

## Yes/no cards (proposals only; nothing changes live; trading stays OFF)
- **Card A: ATLAS at vol-target size when trading resumes** (~1/3 of today's: about $80 a trade on a 25K, $130 on the 50K, whole
  micros, minimum 1). Funded 25K first payout from $0: 78% -> 96% (2026-like), 16% -> 31% (2021-25-like). Blow-ups per 6 months:
  0.8 -> 0.09 / 7.2 -> 1.2. Cost: about -$70 a month per 25K seat (2026-like). It fails the pre-registered "more money" rule, so
  it is a safety trade, not a profit trade. Same direction as s-size's card (ATLAS funded room 0.4 -> 0.2), only stronger.
  Owner's call.
- No card: books (no book beats ATLAS alone on MFFU), KELLY (same as VOL, with less money), RG (forward paper only).
- Research next (no card): (a) re-run every candidate's MFFU sim at 6 ticks; (b) ATLAS "off when prior VIX < 15" as a pre-registered
  CG-1 test (both halves negative, 314 trades; found here, so it needs fresh proof); (c) fix the 16 double entries in
  research/anatomy/trades_atlas.json at the source (the lead's call: s-prop / s-funded / d-business read it).

## Limits (honest)
- ATLAS's real-fill cost comes from **3 fills**. 6 ticks is a judgement between the backtest's 1 and the measured 10-16.
- Vol/Kelly multipliers use only past days, but the first 60 days of each stream trade at base size. The bootstrap reshuffles
  sized days, so a dynamic size can't react to a losing streak inside a path. That makes VOL/KELLY a little worse than real.
- A-, RG and PBIB/PBOD are not re-simulated with the fill model. FRESH ATLAS trades (Oct 20-Dec 17, 32 refresh trades) got no
  per-unit haircut (no unit path).
- The books ignore MFFU's one-position habits and the hedge rule: members on opposite sides at once would net on one account
  (not modelled). That is one more reason the book result is an upper bound.
- RG and A- dollar figures differ from their lanes' tables (whole micros here vs their R x $250).

## Re-run
`python -X utf8 research/discretion/d-pm/fills.py` (needs tools/atlas_fills, ~20 s) -> `scorecard.py` (~5 s) ->
`sizing.py --paths 2000` (~4 min on 4 CPUs) -> `table.py > TABLES.md`.
