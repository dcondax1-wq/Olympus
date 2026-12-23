# s-ibext RESULT: IB extension in the gap's direction, no news days = **CG-1 PASS** (old gauntlet: WATCH)

## Main verdict: CG-1 (WAVE2_BRIEF "Gate update 2026-12-23") = PASS, all six
| # | rule | result | ok |
|---|---|---|---|
| 1 | net > 0 in 2021-25, 2026 H1, Jul1-Oct16, all 2026 | +$13,263 / +$2,303 / +$336 / +$6,308 | yes |
| 2 | placebo side and time p <= 0.05 | 0.0033 / 0.0033 | yes |
| 3 | DSR (n=1) >= 0.95 | 1.00 ($250 risk), 0.9999 (1 MNQ) | yes |
| 4 | ES net > 0 over all ES data (2025-04..2026-12) | +$4,501 ($250 risk), +$3,286 (1 MES) | yes |
| 5 | both neighbours net > 0 in 2021-25 | all 4 positive (+$10.3k..+$14.2k) | yes |
| 6 | best month <= 40% | 11.8% | yes |
CG-1 PASS = forward paper + red team, never live (luck passes ~0.7% of random strategies). The MFFU numbers stand: night-1223-s-funded's
sim file is byte-identical to s-prop's, and its fix was ATLAS's MAE sign in s-prop's loader. This lane measures MAE from 5m bars.

## Old gauntlet (reference): WATCH

Research only, nothing changes a bot. PREREG `043650cd` (committed before any run). Code `run.py`, numbers `results.json`,
trades `trades_main.csv`. NQ 5m futures 2021-10-18 .. 2026-12-22, costs in ($1.90 a micro + 1 tick every fill).

## Plain words
- The rule: if NQ opens with a gap (>= 10% of a normal day), wait for the 09:30-10:30 range (IB). The first 5-minute close
  beyond the IB **in the gap's direction** (10:30-15:00) = enter next bar; stop at the IB middle, target 2R, flat 15:55.
  Skip FOMC / CPI / NFP days. One trade a day at most, about **1.7 trades a week**.
- It reproduces d-playbook's cell exactly (411 / 108 trades, +$10,121 / +$6,830 at 1 MNQ before the news skip).
- It makes money in every period and every year 2022-2026, beats random side AND random time (p 0.003 both), barely
  overlaps LIT / ATLAS (corr 0.01), and its neighbours all make money. **It misses STRONG on two things:** 2026 Jul-Oct is only
  PF 1.11 (+$336; needs 1.15) and the deflated Sharpe is 0.81 (needs 0.95) once all 315 variants (incl. d-playbook's 300 cells) are counted.
- At a fixed 1 MNQ the Jul-Oct period is PF 1.15 (+$455), so only the DSR fails there. Verdict stays WATCH (PREREG judges at $250 risk).
- Stops are wide (median 86 points), so $250 risk = ~1.4 micros: commission does NOT hurt this setup (unlike tight sweeps).
- Money: ~**$320/month at $250 risk**, $265 at 1 MNQ, $530 at 2 MNQ. Small and slow: a Builder 50K passes only ~30% of the time.

## Gauntlet ($250 risk a trade, the verdict sizing)
| period | trades | /week | win % | PF | net $ | $/month | max DD $ |
|---|---|---|---|---|---|---|---|
| 2021-10..2025-12 | 367 | 1.67 | 54% | 1.45 | +13,263 | +263 | 1,453 |
| 2026 H1 | 45 | 1.74 | 53% | 1.51 | +2,303 | +387 | 930 |
| 2026 Jul 1-Oct 16 | 28 | 1.81 | 39% | **1.11** | +336 | +95 | 1,253 |
| FRESH Oct 17-Dec 17 | 16 | 1.81 | 81% | 7.15 | +3,879 | +1,904 | 232 |
| (Dec 18-22, shown) | 1 | | 0% | | -210 | | |
| ALL | 456 | 1.69 | 54% | 1.52 | +19,780 | +319 | 1,940 |

By year: 2021 (Oct-Dec) +$28, 2022 +$6,308, 2023 +$1,955, 2024 +$2,687, 2025 +$2,285, 2026 +$6,308.

| check | result | need | pass |
|---|---|---|---|
| every period net > 0, PF >= 1.15 | Jul-Oct PF 1.11 | 1.15 | NO |
| placebo random side | p 0.0033 (300 runs) | < 0.05 | yes |
| placebo random time | p 0.0033 (300 runs) | < 0.05 | yes |
| deflated Sharpe, n = 315 | 0.81 (Sharpe 1.62 a year) | >= 0.95 | NO |
| ES, same rules (ES 5m starts 2025-04-14) | Apr-Dec 2025 +$519 PF 1.09 (55 tr); 2026 +$3,805 PF 1.45 | net > 0 | yes (thin) |
| neighbours 2021-25 (gap 0.05 / 0.15, target 1.5R / 2.5R) | +$10,289 / +$11,492 / +$12,928 / +$14,186 | all > 0 | yes |
| biggest month share | 11.8% (2026-11) | <= 40% | yes |
| corr with live LIT / ATLAS days | 0.004 / 0.011 | - | independent |
| WATCH: all periods > 0, PF 21-25 1.45 / 2026 1.74, placebo < 0.10, neighbours > 0 | all met | | **WATCH** |

## Sizing (same trades)
| sizing | 2021-25 net / PF | 2026 net / PF | Jul-Oct PF | $/month all | max DD all |
|---|---|---|---|---|---|
| $250 risk (avg 1.37 micros) | +$13,263 / 1.45 | +$6,308 / 1.74 | 1.11 | $319 | $1,940 |
| fixed 1 MNQ | +$9,786 / 1.42 | +$6,427 / 1.76 | 1.15 | $265 | $1,821 |
| fixed 2 MNQ | +$19,572 / 1.42 | +$12,854 / 1.76 | 1.15 | $530 | $3,642 |
DSR at 1 MNQ 0.76. ES at 1 MES: Apr-Dec 2025 -$153 (PF 0.93), so the ES check passes only with risk sizing.

## MFFU payout sim (s-prop's mffu_sim.py unchanged, 4000 bootstrap paths, 60 eval + 126 funded days)
Pool MAIN = 2021-10..2026-12; RECENT = 2026 only. s-prop sizing = Builder 50K $500 risk, the others $250.
| account, sizing, pool | pass eval | days to pass | first payout | days to 1st payout | blown before payout | owner $/month | EV per eval |
|---|---|---|---|---|---|---|---|
| Builder 50K, $500 risk, MAIN | 30% | 40 | 18% | 91 | 33% | $55 | +$241 |
| Builder 25K, $250 risk, MAIN | 36% | 38 | 21% | 88 | 37% | $36 | +$150 |
| Rapid 25K, $250 risk, MAIN | 24% | 41 | 11% | 110 | 33% | $28 | +$72 |
| funded 25K (ATLAS-like), $250, MAIN | - | - | 61% | 50 | 34% | $104 | +$621 |
| Builder 50K, $500 risk, RECENT | 36% | 39 | 24% | 87 | 29% | $83 | +$408 |
| Builder 25K, $250 risk, RECENT | 53% | 28 | 32% | 67 | 55% | $77 | +$398 |
| funded 25K, $250, RECENT | - | - | 62% | 34 | 37% | $147 | +$883 |
| Builder 50K, 2 MNQ, MAIN | 26% | 39 | 15% | 99 | 25% | $42 | +$163 |
| Builder 50K, 2 MNQ, RECENT | 55% | 29 | 35% | 67 | 51% | $173 | +$944 |
| Builder 25K, 1 MNQ, MAIN | 26% | 39 | 14% | 101 | 25% | $21 | +$61 |
| Builder 25K, 2 MNQ, MAIN | 43% | 23 | 19% | 53 | 76% | $43 | +$195 |
(1 MNQ on a 50K: 3% pass in 60 days: too small for the $3,000 target.) EV is positive in every account at s-prop sizing, but most
evals do not pass in 60 days: this is a slow add-on, not an eval passer on its own.

## prop_note
Fits every MFFU account (intraday, flat 15:55 ET, no overnight).

## What next (lead's call)
WATCH -> forward paper log (research/foundry/forward*) with the frozen rule in `run.py` `signals()`; at 1.7 trades a week,
40 forward trades take ~24 weeks. Re-run on the 2021-25 1-minute history when it lands: `python -X utf8 research/foundry/s-ibext/run.py`
(the 5m sim is the one judged; a 1m re-check would need `H.simulate_1m`, not wired yet).
