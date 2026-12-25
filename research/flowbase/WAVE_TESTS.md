# Luck check over the whole study

Tests run: **756** (a-reader 7, b-stops 123, d-leadlag 44, d-nqbook 210, d-nqflow 50, k-ai 14, k-options 36, k-pros 5, m-crypto 58, m-futures 121, m-learn 88). With a p value: 543.
Benjamini-Hochberg at 5% over all 756 (a test without a p counts as p = 1): **38 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs. k-pros T1b and T2b only say how far price moves, not which way; the m-futures ones are far smaller than the spread; the m-crypto ones say that going with the move paid in crypto, not that order flow works (no with / without flow test stands). Most m-learn ones say that crypto price moves partly reverse. Without the m-learn rows, F4-02, Q1 and S03 would just miss 5%, so read those three as borderline.

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| m-futures | m-futures-A-COM-A2-1m | BOOK | below 0.001 | below 0.001 stands | 99620 | 0.214 bp gross |
| m-futures | m-futures-A-COM-A2-5m | BOOK | below 0.001 | below 0.001 stands | 95738 | 0.215 bp gross |
| m-learn | skill-L_PF_5 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0579 |
| m-learn | skill-T_PF_5 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0622 |
| m-learn | skill-T_PF_15 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0651 |
| m-learn | skill-N_PF_5 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0584 |
| m-learn | skill-N_PF_15 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0614 |
| m-learn | skill-L_PF_15 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0608 |
| m-learn | skill-T_PF_1 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.086 |
| m-learn | skill-N_PF_1 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.084 |
| m-learn | skill-L_PF_1 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0788 |
| m-learn | skill-T_PF_60 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0579 |
| m-learn | skill-N_PF_60 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0494 |
| m-learn | skill-L_PF_60 | skill (prereg) | below 0.001 | below 0.001 stands | 1243670 | rank corr 0.0482 |
| b-stops | F1-35 | EQ vr | below 0.001 | below 0.001 stands | 5804 | -0.2047 |
| m-learn | money-T_PF_1_99-mnqlike | money (prereg) | below 0.001 | below 0.001 stands | 12312 | 0.896 bp net a trade |
| m-learn | added-T_PFR-PF_1 | flow added (prereg) | below 0.001 | below 0.001 stands | 2160 | rank corr +0.0035 |
| b-stops | F1-05 | PD vr | below 0.001 | below 0.001 stands | 1027 | 0.135 |
| m-learn | money-T_PF_5_99-mnqlike | money (prereg) | below 0.001 | below 0.001 stands | 12226 | 1.878 bp net a trade |
| b-stops | F4-12 | all named sweeps, 3R race stop_atr | below 0.001 | below 0.001 stands | 9724 | -0.0637 |
| b-stops | F4-01 | all named sweeps, 3R race depth | below 0.001 | below 0.001 stands | 9724 | -0.0535 |
| m-futures | m-futures-A-COM-A8-1m | CONTROL | below 0.001 | 0.00137 stands | 99158 | -0.186 bp gross |
| b-stops | F1-38 | R100 rec30 | below 0.001 | 0.00163 stands | 3726 | -0.0335 |
| m-learn | money-N_PF_1_99-mnqlike | money (prereg) | below 0.001 | 0.00207 stands | 12696 | 1.108 bp net a trade |
| m-learn | added-L_PFR-PF_5 | flow added (prereg) | below 0.001 | 0.00342 stands | 2160 | rank corr +0.0007 |
| m-crypto | S10-primary-US-both | m-crypto-primary | below 0.001 | 0.0054 stands | 2663 | +0.112 R gross |
| m-crypto | D04-primary-US-both | m-crypto-primary | below 0.001 | 0.0054 stands | 535 | +0.215 R gross |
| m-crypto | D03-primary-US-both | m-crypto-primary | below 0.001 | 0.0054 stands | 1654 | +0.121 R gross |
| b-stops | F1-41 | R100 vr | below 0.001 | 0.00803 stands | 3726 | 0.0345 |
| m-futures | m-futures-A-IDX-A2-1m | BOOK | below 0.001 | 0.00907 stands | 7397 | -0.206 bp gross |
| k-pros | T1b_lowrvol_range | pros-rules | below 0.001 | 0.0118 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | below 0.001 | 0.0118 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| m-futures | m-futures-A-COM-A3-1m | CONFIRM | below 0.001 | 0.014 stands | 71576 | -0.0745 bp gross |
| m-crypto | S05-primary-US-both | m-crypto-primary | 0.001 | 0.0222 stands | 2360 | +0.070 R gross |
| m-crypto | S03-primary-US-both | m-crypto-primary | 0.0014 | 0.0302 stands | 3429 | +0.119 R gross |
| k-options | Q1 | primary | 0.0015 | 0.0315 stands | 1018 | 0.99 % squared error cut |
| b-stops | F4-02 | all named sweeps, 3R race minutes_beyond | 0.0023 | 0.047 stands | 9724 | -0.0597 |
| m-learn | money-N_PF_5_99-mnqlike | money (prereg) | 0.00244 | 0.0485 stands | 12350 | 1.423 bp net a trade |
| d-nqbook | d-nqbook-T16 | 6 signed trades 60s | 0.004 | 0.0775 | 2647 | -0.222 pts gross (6 signed trades 60s, 5s) |
| m-learn | money-L_PF_5_99-mnqlike | money (prereg) | 0.00416 | 0.0786 | 12274 | 1.243 bp net a trade |
| m-learn | added-L_PF-P_5 | flow added (prereg) | 0.00518 | 0.0934 | 2160 | rank corr +0.0007 |
| d-nqflow | level PD / extreme | cell | 0.00519 | 0.0934 | 60 | 64.2% continue |
| m-futures | m-futures-A-COM-A1-30m | OFI | 0.00533 | 0.0937 | 89970 | 1.35 bp gross |
| d-nqflow | hour 15 / all heavy flow | cell | 0.00553 | 0.095 | 74 | 33.8% continue |
| b-stops | F4-04 | all named sweeps, 3R race bar_range | 0.0068 | 0.114 | 9724 | -0.0321 |
| m-learn | money-L_PF_1_99-mnqlike | money (prereg) | 0.00972 | 0.16 | 12356 | 0.714 bp net a trade |
| d-nqbook | d-nqbook-T06 | 2 depth imbalance 10 levels | 0.01 | 0.161 | 2362 | 3.689 pts gross (2 depth imbalance 10 levels, 300s) |
| m-futures | m-futures-A-COM-A7-30m | LARGE | 0.0104 | 0.163 | 84602 | 1.17 bp gross |
| m-futures | m-futures-A-IDX-A1-5m | OFI | 0.0158 | 0.244 | 8669 | 1.01 bp gross |
| d-leadlag | d-leadlag-t11 | Q3 ES jump | 0.0165 | 0.249 | 4279 | ES 2t delay 5s hold 5s: before costs -0.2905 USD; net -3.2205 USD |
| d-leadlag | d-leadlag-t60 | B2 bars | 0.0177 | 0.262 | 107 | B2 ES->NQ big moves 09:30-10:30: net 21.92 USD |
| m-crypto | D08-primary-US-both | m-crypto-primary | 0.018 | 0.262 | 1348 | +0.104 R gross |
| d-leadlag | d-leadlag-t06 | Q3 ES jump | 0.0187 | 0.266 | 4279 | ES 2t delay 100ms hold 60s: before costs -0.853 USD; net -3.7731 USD |
| m-learn | money-T_PF_15_99-mnqlike | money (prereg) | 0.0199 | 0.267 | 9088 | 1.1 bp net a trade |
| m-futures | m-futures-B-IDX-S03 | CONFIRM | 0.02 | 0.267 | 608 | 4.46 bp gross |
| d-nqflow | hour 12 / extreme | cell | 0.0203 | 0.267 | 50 | 65.0% continue |
| m-learn | nq-L_PF_5 | NQ look (prereg, in-sample) | 0.0205 | 0.267 | 23552 | rank corr 0.0152; -3.42 $ net a micro a trade |
| m-learn | nq-T_P_5 | NQ look (prereg, in-sample) | 0.0205 | 0.267 | 23552 | rank corr 0.0161; -2.44 $ net a micro a trade |
| m-learn | added-T_PF-P_1 | flow added (prereg) | 0.0212 | 0.269 | 2160 | rank corr +0.0007 |
| m-futures | m-futures-B-IDX-D05 | CONFIRM | 0.0214 | 0.269 | 89 | -5.54 bp gross |
| b-stops | F1-42 | R100 retake | 0.0222 | 0.275 | 3344 | -0.0221 |
| d-leadlag | d-leadlag-t08 | Q3 ES jump | 0.0229 | 0.279 | 4279 | ES 2t delay 1s hold 5s: before costs -0.3277 USD; net -3.2538 USD |
| d-nqflow | hour 10 / extreme | cell | 0.0236 | 0.284 | 111 | 61.3% continue |
| d-nqbook | d-nqbook-T42 | level absorption V=50 | 0.0245 | 0.289 | 25 | 0.28 (0.5 = nothing; level absorption V=50: share that goes back) |
| m-crypto | D04-sibling-B | m-crypto-sibling | 0.0263 | 0.305 | 10181 | +0.094 R added by flow |
| d-nqflow | hour 12 / BREAK | cell | 0.0271 | 0.305 | 39 | 65.4% continue |
| m-futures | m-futures-A-COM-A6-30m | EXHAUSTION | 0.0272 | 0.305 | 2170 | -2.21 bp gross |
| m-learn | money-T_PF_60_90-mnqlike | money (prereg) | 0.0274 | 0.305 | 31196 | 0.851 bp net a trade |
| d-leadlag | d-leadlag-t10 | Q3 ES jump | 0.0296 | 0.322 | 4279 | ES 2t delay 5s hold 1s: before costs -0.133 USD; net -3.0608 USD |
| d-leadlag | d-leadlag-t09 | Q3 ES jump | 0.0298 | 0.322 | 4279 | ES 2t delay 1s hold 60s: before costs -0.9025 USD; net -3.8169 USD |
| m-learn | added-L_PF-P_15 | flow added (prereg) | 0.0303 | 0.323 | 2160 | rank corr +0.0006 |
| m-futures | m-futures-A-IDX-A8-5m | CONTROL | 0.0319 | 0.328 | 7895 | 1.13 bp gross |
| d-nqbook | d-nqbook-T33 | 8-point mark | 0.0322 | 0.328 | 540 | 0.557 (0.5 = nothing; 8-point mark: stop_share) |
| m-learn | nq-T_PF_5 | NQ look (prereg, in-sample) PRIMARY | 0.0329 | 0.328 | 23552 | rank corr 0.0139; -2.09 $ net a micro a trade |
| d-leadlag | d-leadlag-t12 | Q3 ES jump | 0.0332 | 0.328 | 4279 | ES 2t delay 5s hold 60s: before costs -0.853 USD; net -3.7678 USD |
| m-learn | added-T_PFR-PF_15 | flow added (prereg) | 0.0334 | 0.328 | 2160 | rank corr +0.0007 |
| m-learn | nq-L_P_5 | NQ look (prereg, in-sample) | 0.0334 | 0.328 | 23552 | rank corr 0.0167; -3.33 $ net a micro a trade |
| d-nqbook | d-nqbook-T03 | 1 queue imbalance | 0.0357 | 0.346 | 4461 | 0.635 pts gross (1 queue imbalance, 300s) |
| d-leadlag | d-leadlag-t03 | Q3 ES jump | 0.0369 | 0.353 | 4279 | ES 2t delay 1ms hold 60s: before costs -0.7993 USD; net -3.8038 USD |
| m-futures | m-futures-A-COM-A4-1m | DIVERGENCE | 0.0388 | 0.366 | 2598 | 0.279 bp gross |
| b-stops | F2-49 | volume big rec30 | 0.0398 | 0.371 | 4761 | -0.0323 |
| m-crypto | S08P-primary-US-both | m-crypto-primary | 0.0404 | 0.372 | 383 | +0.175 R gross |
| d-nqflow | hour 09:30 / TOUCH | cell | 0.0435 | 0.393 | 18 | 27.8% continue |
| d-nqbook | d-nqbook-T17 | 6 signed trades 60s | 0.0442 | 0.393 | 2610 | -2.084 pts gross (6 signed trades 60s, 60s) |
| m-learn | added-L_PFR-PF_15 | flow added (prereg) | 0.0442 | 0.393 | 2160 | rank corr +0.0005 |
| m-futures | m-futures-B-IDX-S04 | EXHAUSTION | 0.0448 | 0.394 | 446 | -2.34 bp gross |
| d-nqflow | place FAR | cell | 0.0467 | 0.406 | 684 | 45.3% continue |
| m-crypto | D09-primary-US-both | m-crypto-primary | 0.0482 | 0.409 | 1567 | +0.084 R gross |
| b-stops | F1-37 | R100 ov60 | 0.0482 | 0.409 | 3726 | 0.1471 |
| m-futures | m-futures-A-COM-A5-1m | ABSORPTION | 0.0498 | 0.414 | 5012 | -0.132 bp gross |
| b-stops | F2-31 | touch 2+ rec30 | 0.0498 | 0.414 | 5801 | 0.0167 |
| m-learn | added-L_PFR-PF_60 | flow added (prereg) | 0.0509 | 0.418 | 2160 | rank corr +0.001 |
| m-learn | money-N_PF_15_99-mnqlike | money (prereg) | 0.057 | 0.462 | 9519 | 1.272 bp net a trade |
| d-leadlag | d-leadlag-t13 | Q3 ES jump | 0.0575 | 0.462 | 258 | ES 4t delay 1ms hold 1s: before costs 1.344 USD; net -2.5628 USD |
| d-nqflow | hour 10 / TOUCH | cell | 0.0584 | 0.464 | 30 | 66.7% continue |
| m-learn | money-T_PF_60_99-mnqlike | money (prereg) | 0.0589 | 0.464 | 4734 | 2.23 bp net a trade |
| m-crypto | D06-primary-US-both | m-crypto-primary | 0.0606 | 0.472 | 3282 | +0.073 R gross |
| d-nqbook | d-nqbook-T14 | 5 signed trades 10s | 0.0632 | 0.483 | 2613 | -0.936 pts gross (5 signed trades 10s, 60s) |
| m-futures | m-futures-B-COM-S06 | OFI | 0.0632 | 0.483 | 5004 | -0.387 bp gross |
| k-options | R4 | rule | 0.0647 | 0.486 | 699 | $15943 all years; p = larger of placebo side 0.0647 and time 0.005 |
| m-crypto | D08-sibling-A | m-crypto-sibling | 0.0649 | 0.486 | 10238 | +0.035 R added by flow |
| m-futures | m-futures-A-COM-A1-5m | OFI | 0.0665 | 0.49 | 106857 | 0.231 bp gross |
| m-crypto | D08-sibling-B | m-crypto-sibling | 0.0681 | 0.49 | 10238 | +0.038 R added by flow |
| d-nqbook | d-nqbook-T29 | 10 iceberg refills 60s | 0.0682 | 0.49 | 3068 | 1.488 pts gross (10 iceberg refills 60s, 60s) |
| d-nqbook | d-nqbook-T05 | 2 depth imbalance 10 levels | 0.0685 | 0.49 | 2383 | 0.935 pts gross (2 depth imbalance 10 levels, 60s) |
| m-futures | m-futures-A-IDX-A5-15m | ABSORPTION | 0.0687 | 0.49 | 360 | 2.28 bp gross |
| b-stops | F1-14 | AS rec30 | 0.0704 | 0.497 | 1839 | -0.0328 |
| k-options | Q4 | primary | 0.0722 | 0.505 | 1290 | -8.4 bp per sd |
| a-reader | a-reader-H7 | a-reader arguing both sides helps | 0.0729 | 0.506 | 600 | +0.0011 Brier gain |
| b-stops | F1-12 | ON retake | 0.074 | 0.509 | 1154 | -0.0714 |
| m-crypto | S05-sibling-A | m-crypto-sibling | 0.0766 | 0.518 | 14191 | +0.031 R added by flow |
| m-learn | money-L_PF_15_99-mnqlike | money (prereg) | 0.0768 | 0.518 | 10039 | 0.762 bp net a trade |
| m-futures | m-futures-A-COM-A7-60m | LARGE | 0.0776 | 0.519 | 61773 | 1.31 bp gross |
| m-futures | m-futures-B-COM-S07 | BOOK | 0.0801 | 0.531 | 816 | -1.35 bp gross |
| d-leadlag | d-leadlag-t66 | B3 bars | 0.0815 | 0.536 | 80088 | B3 ES->NQ night lag 1: net -3.15 USD |
| m-futures | m-futures-B-IDX-S01 | DIVERGENCE | 0.0826 | 0.539 | 299 | 0.912 bp gross |
| d-nqbook | d-nqbook-T01 | 1 queue imbalance | 0.0857 | 0.554 | 4509 | -0.072 pts gross (1 queue imbalance, 5s) |
| d-nqflow | hour 10 / BREAK | cell | 0.089 | 0.57 | 81 | 59.3% continue |
| b-stops | F4-05 | all named sweeps, 3R race minutes_from_0930 | 0.0899 | 0.571 | 9724 | 0.0409 |
| d-nqbook | d-nqbook-T39 | after a 20-point move | 0.0945 | 0.595 | 30 | -3.72 pts gross (after a 20-point move, with it, 60s) |
| m-futures | m-futures-A-COM-A3-5m | CONFIRM | 0.0997 | 0.623 | 69292 | -0.111 bp gross |
| b-stops | F1-19 | LO ov60 | 0.106 | 0.658 | 1723 | -0.1317 |
| d-nqflow | P6 at an extreme minus elsewhere | primary | 0.108 | 0.664 | 406 | 6.3 points |
| d-nqbook | d-nqbook-T19 | 7 large aggressors 10s | 0.11 | 0.668 | 2762 | -0.16 pts gross (7 large aggressors 10s, 5s) |
| m-futures | m-futures-A-COM-A8-30m | CONTROL | 0.112 | 0.676 | 82428 | 0.749 bp gross |
| d-nqbook | d-nqbook-T31 | 8-point mark | 0.113 | 0.676 | 540 | 0.543 (0.5 = nothing; 8-point mark: volume) |
| d-nqflow | hour 15 / extreme | cell | 0.118 | 0.69 | 17 | 29.4% continue |
| d-leadlag | d-leadlag-t24 | Q3 ES jump | 0.119 | 0.69 | 258 | ES 4t delay 5s hold 60s: before costs -4.0426 USD; net -7.055 USD |
| m-futures | m-futures-B-COM-D08 | CONFIRM | 0.119 | 0.69 | 700 | 4.76 bp gross |
| d-nqflow | gamma high / extreme | cell | 0.12 | 0.69 | 183 | 57.7% continue |
| m-crypto | D03-sibling-B | m-crypto-sibling | 0.122 | 0.69 | 9563 | +0.034 R added by flow |
| m-futures | m-futures-B-COM-S11 | TRAPPED | 0.122 | 0.69 | 1041 | -1.4 bp gross |
| k-options | Q6 | primary | 0.123 | 0.69 | 1096 | -6.0 bp per sd |
| m-learn | money-N_PF_60_99-mnqlike | money (prereg) | 0.123 | 0.69 | 6306 | 1.555 bp net a trade |
| d-nqbook | d-nqbook-T10 | 4 signed trades 1s | 0.123 | 0.69 | 2738 | -0.1 pts gross (4 signed trades 1s, 5s) |
| m-futures | m-futures-A-IDX-A5-30m | ABSORPTION | 0.126 | 0.701 | 297 | 3.22 bp gross |
| d-leadlag | d-leadlag-t18 | Q3 ES jump | 0.128 | 0.704 | 258 | ES 4t delay 100ms hold 60s: before costs -4.8973 USD; net -7.9601 USD |
| b-stops | F2-37 | bar size mid rec30 | 0.13 | 0.704 | 4761 | -0.0157 |
| d-leadlag | d-leadlag-t21 | Q3 ES jump | 0.13 | 0.704 | 258 | ES 4t delay 1s hold 60s: before costs -4.9399 USD; net -7.993 USD |
| m-futures | m-futures-A-COM-A2-15m | BOOK | 0.13 | 0.704 | 85374 | 0.134 bp gross |
| d-nqflow | hour 12 / all heavy flow | cell | 0.134 | 0.717 | 270 | 45.4% continue |
| d-nqbook | d-nqbook-T18 | 6 signed trades 60s | 0.135 | 0.717 | 2531 | 3.747 pts gross (6 signed trades 60s, 300s) |
| m-futures | m-futures-A-COM-A6-15m | EXHAUSTION | 0.138 | 0.727 | 2812 | -0.969 bp gross |
| a-reader | a-reader-H3 | a-reader guide helps | 0.139 | 0.727 | 600 | +0.0012 Brier gain |
| d-nqflow | hour 14 / BREAK | cell | 0.14 | 0.727 | 31 | 37.1% continue |
| m-futures | m-futures-A-COM-A1-15m | OFI | 0.143 | 0.74 | 100344 | 0.426 bp gross |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.147 | 0.756 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| m-learn | added-T_PF-P_15 | flow added (prereg) | 0.148 | 0.756 | 2160 | rank corr +0.0004 |
| m-learn | nq-L_PF_15 | NQ look (prereg, in-sample) | 0.151 | 0.766 | 23376 | rank corr 0.011; -4.28 $ net a micro a trade |
| k-options | Q3 | primary | 0.156 | 0.784 | 1248 | -8.0 bp per sd |
| d-nqbook | d-nqbook-T20 | 7 large aggressors 10s | 0.157 | 0.784 | 2747 | -1.0 pts gross (7 large aggressors 10s, 60s) |
| d-leadlag | d-leadlag-t49 | Q4 gap | 0.16 | 0.793 | 262 | gap 1s ahead 100ms: net -3.0851 USD |
| m-futures | m-futures-A-COM-A4-60m | DIVERGENCE | 0.161 | 0.794 | 769 | 2.14 bp gross |
| d-nqflow | L1 strong bar at an extreme, all years | long | 0.165 | 0.811 | 8526 | 50.8% continue |
| b-stops | F1-01 | PD ov60 | 0.169 | 0.818 | 1027 | 0.3656 |
| d-nqflow | hour 15 / BREAK | cell | 0.17 | 0.818 | 13 | 30.8% continue |
| d-nqbook | d-nqbook-T09 | 3 order flow imbalance 10s | 0.17 | 0.818 | 2383 | 3.399 pts gross (3 order flow imbalance 10s, 300s) |
| b-stops | F1-06 | PD retake | 0.172 | 0.818 | 902 | -0.1127 |
| m-learn | nq-T_PF_15 | NQ look (prereg, in-sample) | 0.172 | 0.818 | 23376 | rank corr 0.0108; -2.49 $ net a micro a trade |
| m-learn | added-T_PFR-PF_60 | flow added (prereg) | 0.174 | 0.822 | 2160 | rank corr +0.0008 |
| m-learn | money-T_PF_15_90-mnqlike | money (prereg) | 0.176 | 0.826 | 73735 | 0.165 bp net a trade |
| m-learn | added-L_PF-P_60 | flow added (prereg) | 0.178 | 0.831 | 2160 | rank corr +0.0005 |
| m-crypto | D05-primary-US-both | m-crypto-primary | 0.18 | 0.836 | 1700 | +0.069 R gross |
| m-futures | m-futures-A-IDX-A8-15m | CONTROL | 0.181 | 0.836 | 7415 | 1.26 bp gross |
| d-nqflow | day so far BALANCED / extreme | cell | 0.183 | 0.837 | 172 | 56.1% continue |
| m-crypto | D04-sibling-A | m-crypto-sibling | 0.186 | 0.849 | 10181 | +0.040 R added by flow |
| b-stops | F2-28 | touch 1 rec30 | 0.196 | 0.886 | 8483 | -0.0325 |
| b-stops | F1-21 | LO go | 0.197 | 0.886 | 1685 | -0.0411 |
| m-learn | nq-T_P_15 | NQ look (prereg, in-sample) | 0.198 | 0.886 | 23376 | rank corr 0.0121; 0.17 $ net a micro a trade |
| d-nqflow | hour 09:30 / BREAK | cell | 0.207 | 0.902 | 66 | 59.1% continue |
| m-futures | m-futures-A-IDX-A1-1m | OFI | 0.21 | 0.902 | 9014 | 0.149 bp gross |
| m-futures | m-futures-A-IDX-A1-30m | OFI | 0.21 | 0.902 | 7159 | 1.71 bp gross |
| m-futures | m-futures-A-COM-A6-60m | EXHAUSTION | 0.21 | 0.902 | 1147 | -2.08 bp gross |
| m-crypto | S01-primary-US-both | m-crypto-primary | 0.21 | 0.902 | 2448 | -0.088 R gross |
| d-leadlag | d-leadlag-t05 | Q3 ES jump | 0.211 | 0.902 | 4279 | ES 2t delay 100ms hold 5s: before costs -0.1637 USD; net -3.0928 USD |
| m-crypto | D03-sibling-A | m-crypto-sibling | 0.211 | 0.902 | 9563 | +0.022 R added by flow |
| m-crypto | D11-primary-US-both | m-crypto-primary | 0.212 | 0.902 | 3032 | +0.010 R gross |
| m-futures | m-futures-A-IDX-A3-5m | CONFIRM | 0.212 | 0.902 | 6130 | 0.307 bp gross |
| m-futures | m-futures-B-IDX-S06 | OFI | 0.215 | 0.904 | 562 | -0.808 bp gross |
| m-futures | m-futures-A-COM-A3-30m | CONFIRM | 0.218 | 0.904 | 50966 | 0.303 bp gross |
| m-learn | added-T_PF-P_5 | flow added (prereg) | 0.219 | 0.904 | 2160 | rank corr +0.0002 |
| d-nqbook | d-nqbook-T40 | after a 20-point move | 0.22 | 0.904 | 30 | -11.53 pts gross (after a 20-point move, with it, 300s) |
| m-futures | m-futures-B-COM-D01 | OFI | 0.22 | 0.904 | 1492 | 1.92 bp gross |
| k-options | Q2-1100 | half-hour | 0.221 | 0.904 | 1040 | 0.054 interaction |
| b-stops | F1-43 | R500 ov60 | 0.222 | 0.904 | 953 | 0.165 |
| m-futures | m-futures-B-COM-S10 | LARGE | 0.222 | 0.904 | 3160 | 1.51 bp gross |
| d-nqbook | d-nqbook-T30 | 10 iceberg refills 60s | 0.224 | 0.906 | 3068 | 3.323 pts gross (10 iceberg refills 60s, 300s) |
| d-nqflow | hour 11 / BREAK | cell | 0.226 | 0.907 | 42 | 39.3% continue |
| m-futures | m-futures-B-IDX-D07 | FADE | 0.229 | 0.918 | 58 | 3.14 bp gross |
| m-learn | added-T_PFR-PF_5 | flow added (prereg) | 0.232 | 0.919 | 2160 | rank corr +0.0002 |
| d-nqbook | d-nqbook-T08 | 3 order flow imbalance 10s | 0.232 | 0.919 | 2445 | 1.314 pts gross (3 order flow imbalance 10s, 60s) |
| m-futures | m-futures-A-IDX-A1-15m | OFI | 0.234 | 0.919 | 8048 | 1.1 bp gross |
| d-nqbook | d-nqbook-T25 | 9 cancels against pulled side 10s | 0.235 | 0.919 | 2483 | 0.253 pts gross (9 cancels against pulled side 10s, 5s) |
| k-options | Q5 | primary | 0.236 | 0.919 | 62 | 20.2 bp |
| d-nqflow | hour 10 / all heavy flow | cell | 0.237 | 0.919 | 302 | 53.6% continue |
| k-options | Q2-1000 | half-hour | 0.24 | 0.924 | 1040 | 0.046 interaction |
| m-futures | m-futures-A-COM-A1-60m | OFI | 0.243 | 0.924 | 66849 | 0.898 bp gross |
| k-options | Q2-1330 | half-hour | 0.243 | 0.924 | 1040 | -0.047 interaction |
| m-futures | m-futures-A-IDX-A5-5m | ABSORPTION | 0.244 | 0.924 | 392 | 0.792 bp gross |
| d-leadlag | d-leadlag-t14 | Q3 ES jump | 0.244 | 0.924 | 258 | ES 4t delay 1ms hold 5s: before costs 1.5678 USD; net -2.2973 USD |

Kept apart (490): cost measurements and repeats of tests counted above. They answer 'how much does it cost', not 'is there an edge';
in one pool their tiny p values would make weak patterns look proven.

- b-stops: EQ ov3 (1)
- b-stops: EQ rec5 (1)
- b-stops: EQ vr (1)
- b-stops: R100 ov3 (1)
- b-stops: R100 rec5 (1)
- b-stops: R100 vr (1)
- b-stops: R500 ov3 (1)
- b-stops: R500 rec5 (1)
- b-stops: R500 vr (1)
- b-stops: named ov3 (1)
- b-stops: named rec5 (1)
- b-stops: named vr (1)
- d-fills: delay cost in signal direction (description) (20)
- d-fills: limit-then-market (8)
- d-fills: limit-then-market direction (description) (16)
- d-fills: limit-then-market other size or price (description) (52)
- d-fills: limit-then-market with last bar (2)
- d-fills: price after limit fill (2)
- d-fills: price after limit fill (description) (8)
- d-leadlag: B1 bars repeat to 2026-10-16 (3)
- d-leadlag: B2 bars repeat to 2026-10-16 (6)
- d-leadlag: B3 bars repeat to 2026-10-16 (2)
- d-leadlag: POSTHOC bars repeat to 2026-10-16 (1)
- d-leadlag: Q3 repeat no overlap (24)
- m-crypto: m-crypto-repeat (170)
- m-crypto: m-crypto-sensitivity (49)
- m-crypto: m-crypto-time-placebo (23)
- m-learn: 5m-bar models on crypto (12)
- m-learn: NQ look, six bad Friday bars repaired (after the look, same models) (12)
- m-learn: after the fact: no-flow comparison (48)
- m-learn: skill, comparison sets (20)

Voided, counted as p = 1:

- k-ai/A2-with-the-break: the p comes from a fill rule that both the lane and the skeptic call wrong on 5-minute bars; the sign flips with the rule
- m-crypto/S10-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D04-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D08-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D03-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S05-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D09-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S03-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D11-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S04-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S01-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D06-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D10-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D05-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D01-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S08P-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S06-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S07P-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D02-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D07-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S02-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S09P-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/D12-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
- m-crypto/S11-price-twin: biased control: also positive for rules that never look at flow (z-skeptic); replaced by the with / without flow test
