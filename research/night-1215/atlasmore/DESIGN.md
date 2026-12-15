# night-1215 atlasmore: more money from ATLAS, safely (PRE-REGISTERED, committed before any result)

Paper research only. No live config, no bot code, no live_model*.json, no second_model.json change. Owner-approved eval sizing
(two_week room_f 0.4 kept to session 80) is NOT changed: other sizes are what-ifs only.

## Read first (not redone)
- docs/TESTED_AND_REJECTED.md: "ATLAS deep edge" (11-15), "ATLAS funded 25K day limit" (10-31: max 3/4 a day +$44 H1 / $0 H2,
  re-entry, partials), "B-holds" (10-27), "ATLAS more money" (11-19, 14 variants on the funded 25K), "More trades" (11-25:
  A5 MACD 2 a day, A6 S/R 2 a day, A1-A7 loosenings all lose a 2026 half), second-ema neighbours (Mondays too: H1 +36.5R vs
  +43.7R, H2 +12.0R vs +17.2R), "One position vs stacking a 2nd entry" (12-02, NO), WAVE 1211 reentry / shield / eval-speed.
- research/wave1211/eval-speed (12-11): fresh-eval odds for ATLAS-25K / ATLAS-50K / STACK at E0..E10 (golden trades to 10-14).
- research/writeups/one-account-combo-final-2026-11-19.md: ATLAS at HALF size on the 50K while in the eval = the pick.
=> Part (b) "ATLAS setups currently filtered out" is ALREADY TESTED: day caps (A5, A6, funded max 3/4), Mondays, 2nd position,
   re-entry, loosenings. Per the strategy-test skill step 1: say so and stop. No (b) variant is re-run here.

## What is NEW here
1. Start from TODAY's real accounts (board.py 2026-12-14 22:28 ET), not a fresh eval:
   - Builder 50K eval: +$1,565, room $1,486 (peak +$2,079), $1,435 to pass. Runs LIT today.
   - Builder 25K #2 eval: $0, no trade yet. Runs LIT today.
   - ATLAS Builder 25K FUNDED: +$635 (MFFU from $0), room $752 (peak +$883), first payout $250 at $1,350, then $1,000 at $2,100.
2. Trades through 2026-12-11 (LIT slump included): golden 12-07 book (to 10-16) + the live-param twins re-run tonight
   (tools/livegap lit_twin / atlas_twin, NQ1! + PC bars to 12-11), joined exactly like research/handoff/2026-12-07/fresh/run.py
   (ATLAS 10-19..10-25 left out: no sizable record).
3. The whole FLEET on the same paths (one bootstrap path drives all 3 accounts at once), so the cost of putting the same ATLAS
   trades on more accounts (they lose together) is measured, not assumed.

## Engine (fixed)
research/wave1211/eval-speed/evalspeed.py Eval / Funded classes (MFFU Builder rules, owner payout plan: first at MFFU's minimum,
then the max request, close after payout 4) + its ACCTS (50K $91.80 rebuy $91.80; 25K $63 first / $43 rebuy).
Eval sizing E0 = today (40% of the room, capped by the bot's base qty, one-winner size-down). Funded = today's live preset.
Day order inside a session: LIT first, then ATLAS (as eval-speed). A lost funded account or a failed eval is rebought at the
owner's price and restarts as an eval with the same bots. 5-session block bootstrap, 2,000 paths, seed 15, 126 sessions (6 mo),
common random numbers across fleet configs.
Costs: kit (1 tick every fill + $1.90/micro RT; twin rows as the twin prices them) AND "measured": ATLAS golden rows pay
+4.9 ticks per micro per trade extra ($2.45/micro; AEGIS item 4). LIT unchanged in both.

## Splits
2026H1 (Jan-Jun) | 2026H2 (Jul 1 - Dec 11) | 2021-25 (Oct 2021 - Dec 2025) | RECENT (Oct 15 - Dec 11: LIT slump; stress only,
~8 weeks, never used to pick).

## Fleet configs (6, counted; Holm over 5 comparisons vs F0)
| id | 50K eval | 25K #2 eval | ATLAS funded 25K |
|---|---|---|---|
| F0 today | LIT | LIT | ATLAS |
| F1 | LIT + ATLAS at HALF size while in eval (combo-final rule), full once funded | LIT | ATLAS |
| F2 | LIT | ATLAS only | ATLAS |
| F3 | LIT + ATLAS half (as F1) | ATLAS only | ATLAS |
| F4 | LIT + ATLAS half (as F1) | LIT + ATLAS half | ATLAS |
| F5 | ATLAS only | ATLAS only | ATLAS (LIT off everywhere) |

## Measured per config x split x cost
Fleet $/month after the 80% split minus every eval fee (6 months); its 10th percentile; each eval's pass % within 10 / 20 / 40
sessions and fail % within 20 / 40, median sessions to pass; P(ATLAS funded lost within 40); FLEET RISK = P(2 or more accounts
fail / are lost within 40 sessions) and P(all 3); trades/week, PF, net $, $/month, max DD of each bot stream per split (1 MNQ).

## Decision rule (fixed now)
A config is an owner card only if: fleet $/month > F0 in 2026H1 AND 2026H2 (paired path difference, Holm p < 0.05 over 5),
2021-25 not worse than F0 by more than $50/month, 2026H2 FLEET RISK (2+ within 40) at most 5 points above F0, and the gain
keeps its sign at the measured cost. Ranked by 2026H2 $/month. Otherwise: report, no card.

## Part C: eval sizing what-ifs (report only, never a change)
On the ATLAS-only 25K #2 eval (F2's eval) and the 50K combo (F1's eval): E0 today (40%), E1 25%, E2 55%, E7 anti-martingale,
and on the 50K ATLAS at 100% / 50% (F1) / 25% of its size. Pass 10 / 20, fail 20 / 40, $/month. 2026H1 / 2026H2 / 2021-25.

## Not modelled (stated)
One position at a time and MFFU cross-account no-hedge skips (LIT long on one account while ATLAS short on another: the live
multi_account guard skips the later one); intraday open-loss path; MFFU 7-day inactivity; the Rapid accounts (other lanes).
