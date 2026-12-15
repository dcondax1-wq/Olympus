# night-1215 atlasmore: more money from ATLAS, safely. RESULT

**Verdict: PASS for one owner yes/no; everything else FAIL or already tested.**
- **PASS (owner card): put ATLAS on the Builder 50K next to LIT, at HALF size while it is an eval** (F1 = the existing,
  built-OFF combo switch `engine/combo50k.py`). From today's 50K (+$1,565, $1,435 to go) it passes within 20 trading days
  **76%** of the time in a Jul-Dec-like market vs **42%** with LIT alone, and **58% vs 0%** if the LIT slump of Oct 15 - Dec 11 continues.
  Whole fleet: **+$346 a month** (Jul-Dec 2026-like), +$434 (Jan-Jun-like), -$11 (2021-25-like), after every eval fee.
- **PASS but marginal: the same combo also on the 25K #2** (F4, `engine/combo25.py`): +$467 / +$618 / -$19 a month, but in a
  2021-25 market 2+ accounts die within 40 days 62% of the time (today 18%) and it is WORSE than ATLAS-only on the 25K #2 if the
  LIT slump goes on. Advice: only after the 50K passes.
- **FAIL: ATLAS alone on the 25K #2 (F2 / F3) and ATLAS alone everywhere (F5):** more money in 2026 (+$49 / +$395 / +$172 a
  month) but fleet risk too high (2+ accounts lost within 40 days 6.9-8.6% vs 0.1% in Jul-Dec; 81-88% in 2021-25).
- **(b) ATLAS setups filtered out (day caps, 2 a day, Mondays, a 2nd position, re-entry, loosenings): already tested and
  rejected** (TESTED_AND_REJECTED: 10-31 day limit, 11-15 deep edge, 11-25 more-trades A1-A7, 12-02 stacking, second-ema
  "Mondays too", WAVE 1211 reentry). Not re-run (strategy-test step 1). Nothing new to add there.
- **(c) Eval sizing what-ifs (report only, today's 0.4 sizing unchanged):** smaller (25%) is nearly free and much safer;
  bigger (55%) buys a few days and multiplies fails. ATLAS at half size on the 50K is the right size (full size: +$15 a month,
  fails 0.1 -> 5.3%).

Pre-registered: `DESIGN.md` (commit 5a440938) before any result. Code: `fleet.py` (42 s, 4 cores). Numbers: `results.json`.
Post-hoc check (labelled): `posthoc_top5.py` / `posthoc_top5.json`.

## Data and engine
- Trades: the shared kit's golden 12-07 book (LIT 631 + ATLAS 1,288 backtest trades per MNQ to 10-16) + tonight's re-run of the
  live-param twins (`tools/livegap` lit_twin / atlas_twin on NQ1! + PC bars to **2026-12-11**, `twins_1215.json`): LIT 15 and
  ATLAS 24 new trades. ATLAS Oct 19-23 left out (no sizable record), as the 12-07 fresh run did. Futures only.
- Engine: WAVE 1211 eval-speed's MFFU Builder Eval / Funded rules (owner payout plan: $250 first, then the max, close after
  payout 4), the owner's prices (50K $91.80, 25K $63 / $43 rebuy), eval sizing E0 = today (two_week 0.4), funded = today's
  presets. The 3 accounts run on the SAME 2,000 bootstrap paths (5-day blocks, 126 sessions = 6 months), so ATLAS losing on
  several accounts at once is counted. Start = today's real accounts (board 12-14 22:28 ET): 50K +$1,565 (room $1,486),
  25K #2 $0, ATLAS funded +$635 (room $752).
- Costs: kit (1 tick every fill + $1.90/micro) and measured (ATLAS +4.9 ticks a trade). Every verdict holds at both.
- **One deviation from DESIGN.md (found before reading any verdict):** eval-speed's Funded account can never die (its size shrinks
  with the room forever), so the funded ATLAS 25K showed 0% loss even in 2021-25. I added the live bot's $100 stuck stop
  (funded room < $100 = lost, rebuy). Same for every config, so the comparisons do not change; the fleet-risk numbers do.

## The streams (1 MNQ, costs in, kit)
| bot | Jan-Jun 2026: trades/wk, PF, net, $/mo, max DD | Jul 1 - Dec 11 2026 | 2021-25 | Oct 15 - Dec 11 (slump) |
|---|---|---|---|---|
| LIT | 3.12, PF 2.72, $4,754, $780, -$781 | 2.21, PF 1.82, $2,144, $398, -$694 | 2.36, PF 1.01, $154, $3, -$3,229 | 1.35, **PF 0.04, -$694**, -$394/mo |
| ATLAS | 4.38, PF 2.83, $8,161, $1,339, -$714 | 3.32, PF 2.54, $5,011, $931, -$541 | 5.20, PF 1.17, $6,993, $136, -$2,843 | 3.24, **PF 1.91, +$1,466**, +$832/mo |
At the measured cost ATLAS 2021-25 = PF 1.10 (+$82/mo per MNQ, -$300/mo at its base size).

## (a) ATLAS on more accounts: the fleet (3 accounts, $ a month to the owner after the 80% split and every eval fee, 6 months)
| config | Jan-Jun-like | **Jul-Dec-like** | 2021-25-like | slump-like | 2+ accounts lost in 40 days (Jul-Dec / 2021-25) | rule |
|---|---|---|---|---|---|---|
| F0 today (LIT 50K, LIT 25K #2, ATLAS funded) | $904 | **$313** | -$37 | $185 | 0.1% / 17.5% | - |
| **F1 + ATLAS half size on the 50K** | $1,338 (+$434) | **$658 (+$346)** | -$48 (-$11) | $359 (+$174) | 2.0% / 46.6% | **PASS** |
| F2 ATLAS alone on the 25K #2 | $958 (+$55) | $362 (+$49) | -$63 (-$25) | $290 (+$104) | 6.9% / 81.0% | FAIL (risk) |
| F3 F1 + F2 | $1,393 (+$489) | $707 (+$395) | -$74 (-$37) | $464 (+$278) | 8.6% / 87.8% | FAIL (risk) |
| F4 combo (half) on 50K AND 25K #2 | $1,521 (+$618) | **$779 (+$467)** | -$56 (-$19) | $381 (+$196) | 4.5% / 62.1% | PASS (marginal) |
| F5 ATLAS alone everywhere, LIT off | $1,146 (+$242) | $485 (+$172) | -$102 (-$64) | $621 (+$435) | 7.7% / 87.8% | FAIL (2021-25, risk) |
Measured cost: same signs, gains $20-40 a month smaller (F1 +$405 / +$325 / -$16; F4 +$575 / +$436 / -$27). Holm p < 0.001 for
every 2026 gain. Rule (fixed before): beats today in both 2026 halves, 2021-25 not worse by > $50/mo, Jul-Dec fleet risk
<= +5 points, same sign at measured cost.

**Each eval from today (pass within 10 / 20 / 40 trading days, fail within 40, median days):**
| account | Jan-Jun-like | Jul-Dec-like | 2021-25-like | slump-like |
|---|---|---|---|---|
| 50K, LIT alone (today) | 51 / 73 / 88%, fail 0.8%, 10 d | 22 / **42** / 64%, fail 0.3%, 22 d | 8 / 15 / 28%, fail 7.8% | **0 / 0 / 0%** |
| 50K, LIT + ATLAS half | 71 / 90 / 96%, fail 0.5%, 6 d | 50 / **76** / 89%, fail 0.1%, 10 d | 26 / 37 / 43%, fail 21.9% | 34 / **58** / 72%, fail 0% |
| 50K, ATLAS alone | 61 / 81 / 91%, fail 3.7% | 41 / 66 / 83%, fail 2.5% | 27 / 35 / 37%, fail 57.7% | 58 / 73 / 84%, fail 1.3% |
| 25K #2, LIT alone (today) | 43 / 65 / 81%, fail 1.4%, 12 d | 21 / 37 / 55%, fail 0.6%, 20 d | 5 / 10 / 19%, fail 15.2% | 0 / 0 / 0% |
| 25K #2, ATLAS alone | 51 / 69 / 81%, fail 9.8%, 8 d | 28 / 50 / 67%, fail 9.1%, 14 d | 20 / 24 / 26%, **fail 71.3%** | 37 / 55 / 68%, fail 3.8% |
| 25K #2, LIT + ATLAS half | 64 / 81 / 90%, fail 1.1%, 7 d | 40 / 61 / 74%, fail 0.4%, 12 d | 17 / 24 / 28%, fail 35.5% | 14 / 24 / 30%, fail 0% |
ATLAS funded 25K (same in every config): first payout $250 needs +$715; lost within 40 days 11% (Jul-Dec-like) / 82% (2021-25-like)
with the $100 stuck stop at today's $752 room.

**Post-hoc (not pre-registered), the honest catch:** without ATLAS's 5 best days of the half, F1's gain is **+$223** a month
(Jan-Jun) but only **+$27** (Jul-Dec); F4 +$299 / +$29. Same as the 11-19 combo study: in a Jul-Dec-like market the gain rests on
a few big ATLAS days (Oct 27, Nov 20, Dec 2 are 3 of the 5). The 50K PASS SPEED gain does not need them to be this large: it
comes from LIT's cold run (LIT alone cannot finish the 50K in the slump window at all).

## (b) Filtered-out ATLAS setups: already tested, not re-run
Day caps: MACD 2 a day (A5), S/R 2 a day (A6) lose a 2026 half (11-25); funded max 3 / 4 a day +$44 H1 / $0 H2 (10-31).
Mondays for the EMA member: +36.5R / +12.0R vs +43.7R / +17.2R (second-ema). A 2nd position at once: NO (12-02). Re-entry after a
stop: rejected (10-31, WAVE 1211 reentry). Loosenings A1-A7, deep-edge skips (16 variants): none. Direction: the EMA trend filter
neighbours (15m only / 1h only / +4h) all lower in 2026. Nothing left in this lane that is not on the rejected list.

## (c) Eval sizing what-ifs (REPORT ONLY; today's two_week room_f 0.4 kept to session 80 is not changed)
| what-if | fleet $/mo Jan-Jun / Jul-Dec / 2021-25 | that eval: pass in 20 d, fail in 40 d (Jul-Dec-like) | fail in 40 d (2021-25-like) |
|---|---|---|---|
| ATLAS-only 25K #2 at today's 40% (E0) | $958 / $362 / -$63 | 50%, 9.1% | 71.3% |
| ... 25% of the room (E1) | $952 / $354 / -$42 | 44%, **0.0%** | 22.4% |
| ... 55% (E2) | $973 / $373 / -$80 | 54%, 31.1% | 75.5% |
| ... anti-martingale 30% x2 after a win (E7) | $949 / $357 / -$63 | 54%, 4.7% | 70.5% |
| 50K combo at 40% (E0) | $1,338 / $658 / -$48 | 76%, 0.1% | 21.9% |
| ... 25% (E1) | $1,333 / $647 / -$30 | 71%, 0.0% | 0.1% |
| ... 55% (E2) | $1,378 / $679 / -$75 | 77%, 8.7% | 54.2% |
| ... anti-martingale (E7) | $1,339 / $654 / -$50 | 75%, 0.8% | 22.9% |
| 50K combo, ATLAS at FULL size | $1,357 / $673 / -$83 | 78%, 5.3% | 58.6% |
| 50K combo, ATLAS at 25% | $1,313 / $617 / -$42 | 62%, 0.1% | 9.2% |
In words: E1 (25%) gives up $5-10 a month in 2026 and cuts the 2021-25 fails sharply: a cheap insurance what-if for the owner,
not a change. Bigger sizes and ATLAS at full size buy 1-4 days and add many fails. ATLAS at half size is the right size.

## Ranked by $ a month (Jul-Dec-like) with the risk of failing an account
1. **F4 combo on both evals: +$467/mo**, but 4.5% (Jul-Dec) / 62% (2021-25) chance of losing 2+ accounts in 40 days, and the 25K #2
   gets slower than ATLAS-only if LIT stays cold. Second step, after the 50K passes.
2. F3 (FAIL, risk) +$395/mo.
3. **F1 combo on the 50K: +$346/mo**, 2.0% / 47% risk; the 50K passes in ~10 days instead of ~22, and 58% vs 0% in 20 days if the
   slump continues. **The pick.** Built: `engine/combo50k.py` (research/lab/combo_50k.json = exactly this rule), owner switch OFF.
4. F5 (FAIL) +$172/mo. 5. F2 (FAIL, risk) +$49/mo.

## Owner card (his call, live money; Claude never flips it)
"Turn on ATLAS at half size on the Builder 50K eval (the combo switch, built and tested OFF since Nov). Today the 50K is $1,435 from
passing and LIT is cold (last 10 trades PF 0.04). With ATLAS added: about 3 in 4 chances to pass within 4 weeks (LIT alone: 2 in 5;
0 if the slump goes on), about +$350 a month across the accounts. Risk: in a bad 2021-25-like market the 50K eval fails within
40 days 22% of the time instead of 8% (one $91.80 rebuy). YES / NO." STATE.md said "add only after the 50K passes": with LIT RED
that advice now costs the most, which is why the card is raised.

## Not modelled (honest limits)
One position at a time / first-in on a shared account and the no-hedge skips across accounts (the 11-19 combo study modelled them:
same direction of result, +$696 Jul-Oct); the intraday open-loss path; MFFU 7-day inactivity; the Rapid accounts. Inside a day LIT
is booked before ATLAS. The slump window is 37 sessions (stress only, never used to pick). The ~300 2026 trades are resampled:
path p-values overstate certainty; the agreement of the splits is the real test.
