# Foundry lane AUCTION: result (2026-12-21)

**0 survivors of 11.** Auction Market Theory / Market Profile rules (Dalton, Steidlmayer), canonical definitions, no tuning,
PREREG 98a17de7. 33 variants on NQ (11 main + 22 neighbours), the same 11 mains replayed on ES. Profiles built from 5m bars
(the 1-minute re-run is the real test; see the bottom). $250 risk a trade, costs in ($1.90 a micro + 1 tick each fill).

Closest 3:
1. **OD Open-Drive** (go with a first-30-min drive, stop past the 09:30 open, out 15:55): PF 1.40 / 1.13 / 2.71 / 1.43,
   +$6,739 / +$348 / +$2,178 / +$790 (2021-25 / 2026 H1 / Jul-Oct / fresh); placebo p 0.01 side / 0.02 time; both neighbours
   positive everywhere. Fails: 2026 H1 PF 1.13 (< 1.15), deflated Sharpe 0.48, ES 2025 -$1,842 (PF 0.38), 0.8 trades/week,
   eval pass 50K 2% / 25K 18%. The one lead worth the 1-minute re-run.
2. **POC magnet inside value** (A-period close inside yesterday's value, far from the POC -> target the POC): PF 1.80 / 1.93 /
   1.78 / 1.41 (+$6,876 / +$179 / +$600 / +$183), time placebo p 0.005. Fails: 0.4 trades/week (4-5 trades per 2026 span),
   side placebo p 0.08, DSR 0.24, ES -$1,150, one month = 50% of the profit.
3. **IBW wide IB -> fade the failed IB break to the IB mid**: PF 1.07 / 3.02 / 5.51 / 0.17 (+$1,992 / +$6,177 / +$3,651 /
   -$1,355). Fails: 2021-25 PF 1.07, fresh loses, placebo side p 0.49, one month = 66% of profit.

The rest (2021-25 / H1 / Jul-Oct / fresh PF): D80 80% rule 0.93 / 0.79 / 1.65 / 0.00; VAA value acceptance 0.93 / 1.09 / 0.82 /
1.66 (ES 2025 -$7,578); SPF single-print fill 1.06 / 0.23 / 9.98 / 0.38 (one 144R trade on a 6-tick stop = 116% of profit);
PHL poor high/low repair 0.91 / 0.16 / 0.16 / 1.51; OTD 1.18 / 0.42 / 0.57 / 1.57; ORR 1.08 / 1.02 / 0.37 / 1.70; IBN narrow-IB
extension 1.07 / 1.65 / 0.40 / 1.52; ONI overnight inventory 1.07 / 1.36 / 0.58 / 0.69. None passes the placebo + DSR lines.
Correlation with live LIT/ATLAS days is ~0 for all (|r| <= 0.06). Every number: results.json.

This repeats the earlier rejections of the same family (TESTED_AND_REJECTED 2026-11-17 .. 12-17) with one canonical definition
each and the foundry gauntlet: on 5m-built profiles, AMT rules are not an edge on NQ. Nothing adopted.

Caveats: ES 5m data starts 2025-04-14, so the "ES 2021-25" check is Apr-Dec 2025. The eval odds ignore the soft daily pause.
Size min 1 micro, so wide-stop trades risk more than $250 (OD and ONI mostly 1 micro).

## Re-run on the new data (one command each)
- 1-minute profiles (when data/nt_hist/NQ_1m.csv + ES_1m.csv land): `python research/foundry/auction/run.py --profile 1m`
  -> results_1m.json (the verdict of record, same 33 variants).
- Order-flow confirm (when data/of_private fp1 lands): `python research/foundry/auction/run.py --profile 1m --of`
  (11 more variants; the delta column hook in of_variants() must be wired to the fp1 format first).
