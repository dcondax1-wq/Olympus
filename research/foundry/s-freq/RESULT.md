# s-freq RESULT: d-playbook leans as intraday rules = **4 ideas pass CG-1, but the book only reaches 3.6 trades a week, not 5-10**

Research only, nothing changes a bot. PREREG `ad36725e` (committed before any run). Code `run.py`, numbers `results_full.json`
(`results.json` = foundry loader copy), every trade `trades_<rule>-<mgmt>_<size>.csv.gz`, auto table `table.md`.
NQ 5m futures 2021-10-18 .. 2026-12-22, costs in ($1.90 a micro + 1 tick every fill), flat 15:55, no high-impact news days.

## Blunt answer
- **Frequency goal missed.** The five leans are thin by construction (each 0.6-1.7 a week). The combined book, one position at a
  time, trades **3.6 a week**, not 5-10. Getting to 10 a week needs setups the playbook says don't work unfiltered.
- **CG-1: 10 of 24 variants pass, = 4 different ideas** (each passes at both $250 risk and 1 MNQ):
  1. **R1 IB break in the gap's direction, any time** (both managements). This is s-ibext again plus a few 15:00-15:45 breaks: **not new**.
  2. **R2 midday IB break, playbook management** (stop IB middle, 2R): 0.9 a week, ~$120/month.
  3. **R5 IB break after a VIX down day, Crabel management** (stop other side of the IB, hold to the close): 0.9 a week, ~$134/month.
  4. **BOOK-B: all five with the practitioners' management** (Crabel / Dalton hold-to-close, Raschke swing target): 3.6 a week,
     **+$31,729 over 5.2 years = ~$512/month at $250 risk**, max DD $3,195, every year 2021-2026 positive.
- **Big caveat, read before getting excited:** these leans were PICKED by d-playbook on this same data (all of 2021-10..2026-12-22,
  FRESH included), and d-playbook's own multiple-testing check found **0 significant cells out of 224**. CG-1's placebo does not
  know the context was chosen from 300 cells, so a pass here is weaker evidence than a normal CG-1 pass. There is no unseen data
  left. **The only real test is forward paper from today.** A pass = forward-paper candidate only, never live.
- **BOOK-B's 2026 is thin:** H1 +$212 (PF 1.02), Jul-Oct +$903 (PF 1.14); most of its 2026 money is FRESH Oct 17-Dec 17 (+$4,703).
  It passes CG-1 because CG-1 asks net > 0, not PF 1.15.
- **Fails:** R3 opening drive after a normal overnight range (loses 2026 H1 with both managements), R4 EMA20 pullback after a big
  overnight range (playbook management fails placebo/ES/neighbours/month at $250; Raschke swing target loses 2021-25), R5 with
  the 2R management (Jul-Oct -$322), BOOK-A (Jul-Oct -$76), R2 hold-to-close (one month = 52% of the money).
- Code check: the code reproduces all five d-playbook cells exactly (trade counts and $ at 1 MNQ: 411/108 +$10,121/+$6,830,
  212/45, 145/30, 237/59, 218/50). 1m intrabar check on 2026: identical $ on every strategy (no bar had stop and target both
  inside it; exits land on the same prices), so no 5m-bar artefact. Correlation with live LIT / ATLAS days: -0.03..+0.03 (independent).

## One table (net $, $/month, max DD over 2021-10-18..2026-12-22; MFFU = s-prop simulator, 4,000 paths, MAIN pool, eval pass % and median days)
CG-1 checks: 1 net > 0 in 2021-25, 2026 H1, Jul1-Oct16 and all 2026 | 2 placebo side and time p <= 0.05 (300 runs each) |
3 DSR n=1 >= 0.95 | 4 ES net > 0 (ES 5m from 2025-04-14) | 5 both neighbours net > 0 in 2021-25 | 6 best month <= 40%.
Management A = d-playbook's (setup stop, 2R). B = practitioner's (R1/R2/R5: stop 1 tick past the other side of the IB, hold to
15:55, Crabel 1990 / Dalton; R3: drive stop, hold to 15:55, Dalton; R4: target the day's swing extreme, Raschke & Connors 1995).
Sim sizing: "$250" = s-prop's (Builder 50K $500 risk, 25K accounts $250); "1 MNQ" = fixed. Owner prices: B50K $91.80, B25K $63, Rapid 25K $97.20.

| rule | mgmt | size | trades/wk | PF 21-25 / 2026 | net $ (all) | $/month | max DD $ | win % | 1 periods | 2 placebo | 3 DSR | 4 ES | 5 neighb. | 6 month | **CG-1** | B50K pass / days | B25K pass / days | R25K pass / days |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R1 IB break, gap direction, any time | A | $250 | 1.74 | 1.46 / 1.69 | +19,917 | +321 | 2,005 | 54 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 31% / 40d | 35% / 37d | 24% / 40d |
| R1 IB break, gap direction, any time | A | 1 MNQ | 1.74 | 1.43 / 1.72 | +16,430 | +265 | 1,886 | 54 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 3% / 48d | 26% / 40d | 16% / 44d |
| R1 IB break, gap direction, any time | B | $250 | 1.74 | 1.40 / 1.70 | +17,166 | +277 | 1,746 | 60 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 11% / 47d | 29% / 38d | 17% / 43d |
| R1 IB break, gap direction, any time | B | 1 MNQ | 1.74 | 1.39 / 1.70 | +16,645 | +269 | 1,746 | 60 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 4% / 49d | 28% / 38d | 15% / 44d |
| R2 Midday IB break | A | $250 | 0.88 | 1.37 / 1.78 | +7,466 | +120 | 1,969 | 51 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 10% / 44d | 12% / 42d | 5% / 46d |
| R2 Midday IB break | A | 1 MNQ | 0.88 | 1.45 / 1.79 | +6,954 | +112 | 1,582 | 51 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 0% / 46d | 7% / 42d | 1% / 47d |
| R2 Midday IB break | B | $250 | 0.88 | 1.54 / 1.38 | +7,667 | +124 | 2,401 | 55 | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | **fail** | 5% / 35d | 8% / 37d | 1% / 49d |
| R2 Midday IB break | B | 1 MNQ | 0.88 | 1.56 / 1.38 | +7,653 | +123 | 2,327 | 55 | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ | **fail** | 4% / 30d | 7% / 38d | 1% / 52d |
| R3 Opening drive, normal ON range | A | $250 | 0.60 | 1.26 / 1.07 | +3,787 | +61 | 2,367 | 43 | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | **fail** | 7% / 47d | 6% / 45d | 3% / 50d |
| R3 Opening drive, normal ON range | A | 1 MNQ | 0.60 | 1.31 / 1.10 | +3,292 | +53 | 2,080 | 43 | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ | **fail** | 0% | 3% / 45d | 1% / 52d |
| R3 Opening drive, normal ON range | B | $250 | 0.60 | 1.70 / 1.00 | +11,083 | +179 | 2,080 | 40 | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | **fail** | 20% / 35d | 18% / 36d | 1% / 54d |
| R3 Opening drive, normal ON range | B | 1 MNQ | 0.60 | 1.50 / 1.03 | +5,742 | +93 | 2,080 | 40 | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | **fail** | 0% / 53d | 7% / 42d | 0% / 38d |
| R4 EMA20 pullback, big ON range | A | $250 | 0.98 | 1.06 / 1.51 | +4,999 | +81 | 6,310 | 39 | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | **fail** | 19% / 32d | 18% / 31d | 12% / 34d |
| R4 EMA20 pullback, big ON range | A | 1 MNQ | 0.98 | 1.56 / 1.67 | +4,902 | +79 | 791 | 39 | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ | **fail** | 1% / 46d | 5% / 29d | 0% / 52d |
| R4 EMA20 pullback, big ON range | B | $250 | 0.97 | 0.86 / 1.43 | -2,409 | -39 | 10,405 | 32 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | **fail** | 19% / 27d | 18% / 28d | 1% / 46d |
| R4 EMA20 pullback, big ON range | B | 1 MNQ | 0.97 | 0.93 / 1.63 | +702 | +11 | 1,914 | 32 | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | **fail** | 0% | 0% / 39d | 0% / 42d |
| R5 IB break after VIX down day | A | $250 | 0.89 | 1.23 / 1.80 | +6,156 | +99 | 2,767 | 51 | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | **fail** | 4% / 47d | 10% / 42d | 4% / 47d |
| R5 IB break after VIX down day | A | 1 MNQ | 0.89 | 1.35 / 1.88 | +6,985 | +113 | 1,987 | 51 | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | **fail** | 0% / 50d | 10% / 42d | 4% / 44d |
| R5 IB break after VIX down day | B | $250 | 0.89 | 1.35 / 2.60 | +8,320 | +134 | 1,341 | 59 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 0% / 53d | 10% / 42d | 4% / 48d |
| R5 IB break after VIX down day | B | 1 MNQ | 0.89 | 1.35 / 2.60 | +8,204 | +132 | 1,105 | 59 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 0% / 48d | 10% / 43d | 4% / 47d |
| BOOK R1-R5 | A | $250 | 3.67 | 1.26 / 1.31 | +25,326 | +409 | 3,467 | 48 | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | **fail** | 40% / 23d | 41% / 23d | 29% / 29d |
| BOOK R1-R5 | A | 1 MNQ | 3.67 | 1.29 / 1.37 | +20,304 | +328 | 3,065 | 48 | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | **fail** | 10% / 45d | 40% / 31d | 26% / 37d |
| BOOK R1-R5 | B | $250 | 3.60 | 1.36 / 1.34 | +31,729 | +512 | 3,195 | 51 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 42% / 26d | 42% / 20d | 15% / 37d |
| BOOK R1-R5 | B | 1 MNQ | 3.60 | 1.35 / 1.34 | +24,288 | +392 | 2,699 | 51 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **PASS** | 14% / 41d | 40% / 30d | 21% / 39d |

## The passes in detail ($250 risk)
| strategy | period | trades | PF | net $ | max DD $ |
|---|---|---|---|---|---|
| BOOK-B | 2021-10..2025-12 | 798 | 1.36 | +25,911 | 3,195 |
| | 2026 H1 | 89 | 1.02 | +212 | 1,530 |
| | 2026 Jul 1-Oct 16 | 57 | 1.14 | +903 | 1,771 |
| | FRESH Oct 17-Dec 17 | 27 | 3.66 | +4,703 | 668 |
| R2-A midday IB | 2021-25 / H1 / Jul-Oct / FRESH | 199 / 20 / 13 / 6 | 1.37 / 1.71 / 1.31 / 3.77 | +5,540 / +1,176 / +189 / +561 | 1,969 |
| R5-B IB after VIX down | 2021-25 / H1 / Jul-Oct / FRESH | 198 / 20 / 12 / 9 | 1.35 / 2.08 / 1.02 / 13.91 | +4,980 / +1,308 / +19 / +2,013 | 1,341 |

By year, BOOK-B $250: 2021 (Oct-Dec) +$1,987, 2022 +$6,040, 2023 +$1,493, 2024 +$9,871, 2025 +$6,521, 2026 +$6,373.
BOOK-B mix (trades taken): R1 439, R3 163, R2 140, R4 119, R5 112. Stops are wide (median 128 points), so $250 = ~1.7 micros:
commission does not eat it. BOOK-B placebo: random side null mean +$607 (95th pct $13,029) vs actual $32,284; random time null
-$3,736 (95th $13,719); p 0.0033 both. DSR n=1 1.00 (Sharpe 1.39 a year). ES +$3,875 (305 trades). Neighbours +$23,109 / +$14,044.

## Money (MFFU, $250 sizing, MAIN pool)
- **BOOK-B: Builder 50K passes 42% in a median 26 trading days, Builder 25K 42% in 20 days, Rapid 25K 15%.** First payout odds
  only 18% (a 50K blows up before its first payout 72% of the time); EV per eval +$331 (50K) / +$157 (25K). BOOK-A is similar
  (B50K 40% / 23 days, EV +$402; Rapid 25K 29%).
- R1 (= s-ibext): B50K 31%. R2-A, R5-B alone: 10% or less, negative EV: too slow to pass anything alone.
- At 1 MNQ everything is too small for a 50K (3-14%); 25K ~26-40%.

## Red team (independent agent, read-only, 12-23)
No bugs that move $. Checked: no lookahead (ADR20 / overnight-range average shifted a day, overnight bars belong to the next
session, VIX uses only days before, IB done at 10:30, EMA / VWAP / swing target use only past bars); entry = next bar open + 1 tick
on all trades; R2 entries 12:00-13:55; book has 0 overlapping or duplicate trades, ties go in rule order; costs match exactly.
Two small caveats: the random-time placebo can move trades onto news days (which these setups avoid), so time p is slightly
optimistic; the placebo includes Dec 18-22 (1-2 trades). Neither is likely to flip a verdict (BOOK-B and R1 time p 0.0033; R5-B time p 0.013 has the least room).

## Forward paper tracker for BOOK-B (built 12-23, lead's ask)
`research/foundry/s-freq/forward/run.py` imports this lane's run.py (never a copy). 3 frozen hashes (rule, simulator, news days before
12-23) are in `forward/frozen.json`, and any edit stops the log. START 2026-12-23. Decision at 40 forward trades: net > 0, PF >= 1.15, placebo
side AND time p < 0.10. Early reject at -$2,000 after 20 trades. At ~3.6 trades a week that is ~11 weeks.
**Parity: OK.** `--parity` reproduces BOOK-B's four period nets exactly: +$25,911 / +$212 / +$903 / +$4,703.
Test run with START moved to 11-01 (scratch output, not kept): 22 trades, +$5,384. Placebo and the trade table work. The nightly
line is in research/runner/JOBS.md step 4.

## What this means / next
- For test power, the honest gain is BOOK-B: a 3.6-a-week book that passes CG-1, independent of LIT / ATLAS. Forward paper it
  (with s-ibext, which is its biggest part) from 12-23; judge it on new trades only. Never live from this.
- To reach 5-10 a week, a future lane needs new setups proven on their own, not more slices of the same 2021-26 data.
