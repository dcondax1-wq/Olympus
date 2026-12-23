# s-combo result (2026-12-23): CG-1 PASS (main verdict, gate of 12-23); old tier WATCH. The every-year-positive, uncorrelated book makes money in all 4 periods, but 2026 H1 is thin (PF 1.05)

**Plain words.** Rule M (PREREG a3f5f577, 2021-25 numbers only) screened 36 foundry rules. Only 6 were profitable in EVERY
2021-25 year; walking them by Sharpe with a 0.30 correlation cap gave 4 members: **O5** opening drive/fade after a big overnight move
(Dalton), **WVB** Williams volatility breakout swing, **S4-5m** Power of Three, **ACDC** Fisher ACD C. At $250 risk a trade the book
made **+$1,124 (2026 H1), +$2,278 (Jul 1-Oct 16), +$1,656 (fresh Oct 17-Dec 17)**: positive everywhere (s-book lost -$404 in Jul-Oct),
placebo p 0.005 / 0.005, deflated Sharpe 0.99. Not STRONG: 2026 H1 PF 1.05 (needs 1.15). About **$400/month in 2026** (vs $1,100 in
2021-25), ~7 trades a week. **WVB holds overnight and over weekends: no MFFU account allows it.**
The intraday part (O5 + S4 + ACDC, which is exactly the 0.20-cap neighbour A-) is better in 2026 (PF 1.26 / 1.22 / 1.58,
+$5,077 in 2026, ~$470/month, max DD $2,310) and clears every STRONG number on its own, **but it is a neighbour seen after the run,
so it counts as sensitivity, not a pick.** Both go to forward paper tracking; neither is a live change.
**Payouts:** weak. A- reaches a first payout from a Builder 50K eval 18% (all years) / 20% (2026) of the time; 78-82% blow first.
Adding it to ATLAS lowers ATLAS's 2026 payout odds (51% -> 34%), raises the all-years odds a little (9% -> 10%). **Do not add to ATLAS.**

## CG-1 (main verdict, WAVE2_BRIEF "Gate update 2026-12-23", s-gatecheck 1d262ca3): **A PASS, A- PASS**
| check | A (pre-registered) | A- (neighbour, sensitivity) |
|---|---|---|
| 1 net > 0: 2021-25 / H1 / Jul-Oct / all 2026 | +57,311 / +1,124 / +2,278 / +5,058 | +33,480 / +2,473 / +1,110 / +5,077 |
| 2 raw placebo side / time <= 0.05 | 0.005 / 0.005 | 0.01 / 0.005 |
| 3 DSR (n = 1) >= 0.95 | 0.9999 | 0.9999 |
| 4 ES net > 0, all ES data (2025-04..2026-12) | +8,368 (WVB -2,775) | +11,143 |
| 5 both neighbours > 0 in 2021-25 | +33,480 / +55,558 | +33,480 (cap 0.10, same set) / +57,311 |
| 6 best month <= 40% | 16% | 17% |
CG-1 pass = forward paper + red team, never live (false-pass ~0.7% per strategy). A- is still a post-run neighbour: the pre-registered
pass is A; A- is the version an MFFU account could actually trade. Compare: s-regime RG-MAIN (range-day-gated book, WATCH) made
+$6,564 / +$4,973 / +$826 in 2026 at its own sizing; s-book failed (Jul-Oct -$404).
MFFU note: night-1223-s-funded's sim code is identical to s-prop's; its fix is ATLAS's open-loss (mae_r) sign in the loader. This run
gives every trade (ATLAS too) the default open loss min(R, -0.5R), so it does not carry that bug; real ATLAS open losses would make
the ATLAS rows a little worse.

## Members (rule M walk, 2021-25 equal-risk $; every rule must be > 0 in each year block)
| rule | 2021Q4-22 | 2023 | 2024 | 2025 | PF 21-25 | Sharpe | status |
|---|---|---|---|---|---|---|---|
| O5 opening drive/fade after big overnight move (s-overnight) | +4,415 | +247 | +9,334 | +4,490 | 1.62 | 1.23 | IN |
| ACDA Fisher ACD A (orb) | +9,573 | +911 | +5,177 | +3,296 | 1.22 | 1.17 | out: corr 0.33 with O5 |
| WVB Williams vol breakout swing (s-volbreak) | +8,957 | +4,893 | +4,612 | +5,368 | 1.24 | 1.11 | IN |
| DUAL Dual Thrust (orb) | +1,906 | +388 | +263 | +565 | 1.41 | 0.90 | out: corr 0.33 with WVB |
| S4-5m Power of Three (ict) | +7,161 | +899 | +1,803 | +1,316 | 1.21 | 0.84 | IN |
| ACDC Fisher ACD C (orb) | +278 | +345 | +390 | +2,802 | 1.26 | 0.53 | IN |
The other 30 had at least one losing year (e.g. C1 2022 -$1,122, auction-OD 2023 -$82, C8s 2025 -$2,602, O1 PF 1.04). Full walk:
results_full.json `candidates`. Trade counts match every lane's stored 2021-25 count (D4 362/365: 3 trades before ATR10 exists).

## Book A (equal $250 risk, costs in)
| period | trades | /wk | PF | net $ | $/month | max DD $ | win % |
|---|---|---|---|---|---|---|---|
| 2021-10..2025-12 (selection, not proof) | 1546 | 7.12 | 1.289 | +57,311 | +1,109 | 5,447 | 45.8 |
| 2026 H1 | 170 | 6.69 | **1.047** | +1,124 | +186 | 4,613 | 41.2 |
| 2026 Jul 1-Oct 16 | 107 | 6.86 | 1.161 | +2,278 | +613 | 5,143 | 43.0 |
| FRESH Oct 17-Dec 17 | 49 | 5.57 | 1.26 | +1,656 | +790 | 1,469 | 46.9 |
Gauntlet: periods all net > 0, PF floor fails in H1 | placebo side 0.005 / time 0.005 (book null = sum of member nulls, 200 draws;
members side/time: O5 0.18/0.015, WVB 0.06/0.01, S4 0.03/0.005, ACDC 0.13/0.025) | DSR 0.994 (n 5; 2026 alone 0.31) | ES 2021-25
(data from 2025-04) +$1,216 (WVB -$5,128) | neighbours A- +$33,480 / A+ +$55,558 over 2021-25 (both > 0) | top month 16% | PF 2026
combined 1.11 | max 3 open at once | corr LIT -0.02, ATLAS -0.01 | 50K pass 37% (7 days median), 25K 38% (6 days) [MFFU sim, all years]
| prop_note: WVB needs overnight + weekend holds, no MFFU account allows it.
**Tier: WATCH** (every period > 0, PF 1.29 over 2021-25 and 1.11 over 2026, placebo < 0.10, both neighbours > 0).
Per member in 2026: O5 -$1,129 / +$585 / -$893, WVB -$1,348 / +$1,168 / +$162, S4 +$3,590 / +$236 / +$1,477, ACDC +$12 / +$289 / +$910.

## Sensitivity: A- (cap 0.20) = O5 + S4-5m + ACDC, the intraday / MFFU-fit part
| period | trades | /wk | PF | net $ | $/month | max DD $ | win % |
|---|---|---|---|---|---|---|---|
| 2021-10..2025-12 | 786 | 3.62 | 1.34 | +33,480 | +648 | 3,871 | 44.8 |
| 2026 H1 | 82 | 3.23 | 1.255 | +2,473 | +409 | 1,939 | 45.1 |
| 2026 Jul 1-Oct 16 | 50 | 3.21 | 1.22 | +1,110 | +299 | 2,310 | 50.0 |
| FRESH Oct 17-Dec 17 | 22 | 2.5 | 1.584 | +1,494 | +713 | 991 | 50.0 |
Placebo side 0.01 / time 0.005, DSR 0.993 (2026 alone 0.56), ES members +$6,344, top month 17%, max 2 open, corr LIT/ATLAS ~0.00,
fits every MFFU account. Would read STRONG on these numbers, but: picked as a neighbour after seeing the book, O5 lost in 2026 H1 and
fresh on its own, and 2026 is 154 trades. Honest label: forward-track it next to A; a STRONG claim needs fresh data.

## MFFU payouts (s-prop mffu_sim.py, 4,000 bootstrap paths, $250 a trade on 25K, $500 on 50K; all years / 2026 only)
| book | account | first payout odds | median trading days to it | blown first | owner $/month | $ per account bought (6 mo, minus price) |
|---|---|---|---|---|---|---|
| A | Builder 50K eval->funded | 11% / 8% | 23 / 23 | 89% / 92% | $59 / $34 | $260 / $112 |
| A | Builder 25K eval->funded | 12% / 7% | 22 / 22 | 88% / 93% | $30 / $16 | $118 / $33 |
| A | Rapid 25K eval->funded | 4% / 2% | 43 / 46 | 85% / 89% | $22 / $9 | $34 / $-42 |
| A | Builder 25K funded (from $0) | 30% / 24% | 14 / 13 | 69% / 76% | $78 / $53 | $469 / $319 |
| A- | Builder 50K eval->funded | 18% / 20% | 38 / 47 | 82% / 78% | $88 / $93 | $435 / $466 |
| A- | Builder 25K eval->funded | 17% / 20% | 38 / 48 | 82% / 78% | $42 / $45 | $190 / $209 |
| A- | Rapid 25K eval->funded | 8% / 11% | 54 / 67 | 75% / 77% | $43 / $47 | $160 / $184 |
| A- | Builder 25K funded (from $0) | 39% / 46% | 19 / 22 | 60% / 54% | $93 / $105 | $557 / $632 |
| A- + ATLAS | Builder 50K eval->funded | 10% / 34% | 20 / 21 | 90% / 66% | $55 / $313 | $241 / $1,788 |
| A- + ATLAS | Builder 25K funded (from $0) | 28% / 57% | 13 / 13 | 72% / 43% | $80 / $273 | $483 / $1,636 |
| A + ATLAS | Builder 50K eval->funded | 9% / 20% | 18 / 15 | 91% / 79% | $53 / $186 | $229 / $1,023 |
| ATLAS alone | Builder 50K eval->funded | 9% / 51% | 30 / 27 | 91% / 49% | $44 / $498 | $170 / $2,894 |
| ATLAS alone | Builder 25K eval->funded | 9% / 53% | 29 / 27 | 91% / 47% | $21 / $255 | $64 / $1,469 |
| ATLAS alone | Builder 25K funded (from $0) | 23% / 72% | 19 / 17 | 77% / 28% | $55 / $345 | $330 / $2,072 |
(ATLAS here is a flat $250 a trade, so it differs a little from s-prop's stop-sized rows. All rows in results_full.json `mffu`.)
Why the book pays so rarely: ~$400-500 a month at $250 a trade with $2-5K drawdowns; an eval's trailing loss is hit before the target.

## Notes / deviations
- Variants: 5 (A, B = A + ATLAS, A- cap 0.20, A+ cap 0.40, B- = A- + ATLAS). The rule walked a pool of 36 rules that are
  themselves selected wave results: the lead's wave-total deflation applies.
- Placebo rebuild (PREREG): O5, S4-5m, ACDC rebuilt from their trades exactly (S4 2021-25 $11,075 vs $11,179). WVB's planned exit
  ("first profitable open") is not a fixed time, so the fixed-hold rebuild was wrong ($36,808 vs $23,831); WVB's signal is taken from
  its own lane code (s-volbreak wvb(), one-at-a-time, the lane's own placebo method), which rebuilds exactly. Found before the full run.
- D4 (IBS, no stop) $ at risk = its lane's own risk unit, ATR10 of the signal day (s-dailyrev qty()). It failed M1 anyway.
- The other lanes' folders (s-events, s-leadlag, s-overnight, s-prop, s-raschke, s-regime) were read from their night-1223 branches
  (not committed here). Re-run: `python -X utf8 research/foundry/s-combo/combo.py` (~12 min) then
  `python -X utf8 research/foundry/s-combo/neighbour_detail.py` and `make_results.py`.
