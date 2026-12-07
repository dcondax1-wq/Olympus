# Order flow on 53 days (of2, 2026-12-07, paper only) - lead's copy of the helper's report

44 full RTH sessions 2026-09-27..11-26 (pick A to 10-30, check B after). 7 textbook ideas x 3 variants, rules fixed first (DESIGN.md). 1 MNQ, $2.90 costs, 2R or 15:55. NQ fell ~15% in the window.

| idea (best variant) | trades | PF | net $ | A / B $ | luck p | verdict |
|---|---|---|---|---|---|---|
| S1 delta divergence at PDH/PDL/ONH/ONL | 3-4 | 0 | -$331..-$633 | | 1.0 | dead |
| S2 absorption | 0 | | | | | never fired |
| S3 stacked imbalance follow | 24 | 0.64 | -$563 | -107 / -456 | 0.66 | no (fade worse) |
| S4 delta flip after sweep | 11 | 2.08 | +$681 | +543 / +138 | 0.14 | lead |
| S5 first-hour CVD agrees | 16 | 2.93 | +$2,098 | +1,713 / +385 | 0.04 | flow adds nothing: price alone +$3,142 |
| S6 large-lot fade | 20 | 1.68 | +$551 | +201 / +350 | 0.05 | lead (fragile to stop cap) |
| S7 value area / POC | 0-9 | 0.07-1.55 | -$1,147..+$521 | mixed | 0.29+ | no |

Trust: 10-29 trades each -> PF ranges huge (S4 0.7-7.3). 42 variants -> 2-4 p<0.10 expected by luck. A 10:30 vs 09:35 start flipped S3 from +$1,504 to -$563.

Order flow as a filter on LIT/ATLAS: NO. LIT wins when flow is AGAINST it at entry (+2.19R vs -0.29R): filters would have cost $3.7k-8.8k at live size. ATLAS: ~$0, halves disagree. Matches the 12-02 study (0/22).

Pre-registered for the PC 319-day test (of_candidates.py): DF delta flip after sweep, LF large-lot fade, HC first-hour CVD vs price-only twin HP. Pass = 30+ out-of-sample trades, PF>=1.3, net>0, both 2026 halves >=0.
Files: DESIGN.md run.py results_c80.json results_c200.json results_diag.json of_candidates.py log80.txt log200.txt
