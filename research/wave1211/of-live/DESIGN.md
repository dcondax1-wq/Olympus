# WAVE 1211 lane of-live: DESIGN (committed BEFORE any result of this lane)

Paper / Sim only. Nothing here arms a real account; the eval lane is OFF until the owner types the live phrase himself.

## Facts already known when this file was written (not results of this lane)
- PC full-year order-flow verdict (2026-12-09, brief): HC 96 trades PF 1.22 +$1,973/micro, both 2026 halves positive;
  DF 69 PF 1.44 +$1,650 (halves + / -); LF fade PF 0.77. Frozen bar (engine/of_candidates.py): PF >= 1.30 + halves >= 0
  (+ HC beats its price-only twin HP). So by its OWN pre-registered bar HC = FAIL (PF), DF = FAIL (a negative half).
- The Sim practice lane (engine/of_lane.py) shows on=0 n=0 since 2026-11-28.

## (1) Why the Sim lane never traded - the check
Read the code path switch -> ops kick -> runner -> tick. Fix whatever blocks; the fix must make the PC's own update start it
with no owner step, Sim accounts only, and respect an owner OFF forever.

## (2) POSEIDON eval lane - the rule, frozen (no tuning)
- HC exactly as engine/of_candidates.signal("HC"): 09:30 open -> 10:25 close price change and the CVD (buy - sell) of the 12
  bars 09:30-10:25 have the same sign -> enter at 10:30 with them; stop 1 tick beyond the 09:30-10:25 range; ONE target 2R;
  else flat 15:55. Risk 3..200 pts. DF second, exactly as of_candidates.signal("DF") (fade a PDH/ONH/PDL/ONL sweep on a delta
  flip within 3 bars, stop 1 tick beyond, 2R, CAP 80). One trade a day, HC first (DF only if HC did not trade that day).
- Parity check: the live signal code must give the SAME trades as of_candidates on the 53 cloud tick days (bar for bar).
- Size: qty = floor(risk_usd / (risk_pts x $2 + $2.90)), 0 = skip, max_micros cap; PLAN.md step 2 says $100 on Zlarior 25K #2.
- Every MFFU rule: one position on the account (LIT / ATLAS on it first_in), no hedge across accounts, quiet days only
  (no entry when the account's LIT or ATLAS traded today), Tier-1 news, flat 15:55, kill, eval room stop.

## (3) Faster graduation - proposal G10 (pre-registered here, BEFORE any Sim trade of HC / DF exists)
Honest flag: this bar is written AFTER seeing HC's year PF 1.22. It is therefore an OWNER RISK DECISION, not proof.
- Sim proves EXECUTION, the year proves EDGE (30 Sim trades cannot tell PF 1.22 from PF 1.0: too few).
- G10 passes when ALL: (a) the PC's full-year out-of-sample HC: >= 60 trades, PF >= 1.15, each 2026 half net >= 0 (HC today:
  96, 1.22, ++ -> met); (b) the FIRST 10 Sim trades of HC/DF (from the first Sim trade): fills on average <= 2 ticks worse than
  the bar-open model, 0 order errors (no unprotected position, no missed flat, no double send), net $ > -3 x risk;
  (c) the paper ladder not stopped. Fail = stays Sim. Judged once on the first 10.
- Time cost to report: the old gate (lane A, 30 Sim trades) vs G10 (10 HC/DF Sim trades), in sessions and calendar date.

## Eval speed (reporting only, no rule choice)
Monte Carlo on a Builder 25K (+$1,500, $1,000 EOD trailing) and 50K (+$3,000, $2,000) at 1 micro and at the risk_usd sizes
$100 / $200 / $400: win prob matched to the year PF (2R wins: PF = 2p/(1-p) -> HC p = 0.379, DF p = 0.419), risk points drawn
from the 53-day trades of that rule, trade rate from the year (HC 96 / DF 69 in ~265 sessions), 5,000 paths, 60 trading days.
Report median days to pass, pass % and fail % within 10 and 30 trading days. Costs $2.90 / micro / trade inside the R.
Variants counted: 2 rules x 3 sizes x 2 accounts = 12 (reporting only, nothing is picked from them).
