# Luck check over the whole study

Tests run: **668** (a-reader 7, b-stops 123, d-leadlag 44, d-nqbook 210, d-nqflow 50, k-ai 14, k-options 36, k-pros 5, m-crypto 58, m-futures 121). With a p value: 455.
Benjamini-Hochberg at 5% over all 668 (a test without a p counts as p = 1): **17 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs. k-pros T1b and T2b only say how far price moves, not which way; the m-futures ones are far smaller than the spread; the m-crypto ones say that going with the move paid in crypto, not that order flow works (no with / without flow test stands).

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| m-futures | m-futures-A-COM-A2-1m | BOOK | 0 | 0 stands | 99620 | 0.214 bp gross |
| m-futures | m-futures-A-COM-A2-5m | BOOK | 0 | 0 stands | 95738 | 0.215 bp gross |
| b-stops | F1-35 | EQ vr | 2.87e-10 | 6.39e-08 stands | 5804 | -0.2047 |
| b-stops | F1-05 | PD vr | 2.34e-06 | 0.000391 stands | 1027 | 0.135 |
| b-stops | F4-12 | all named sweeps, 3R race stop_atr | 2.01e-05 | 0.00246 stands | 9724 | -0.0637 |
| b-stops | F4-01 | all named sweeps, 3R race depth | 2.21e-05 | 0.00246 stands | 9724 | -0.0535 |
| m-futures | m-futures-A-COM-A8-1m | CONTROL | 4e-05 | 0.00382 stands | 99158 | -0.186 bp gross |
| b-stops | F1-38 | R100 rec30 | 4.97e-05 | 0.00415 stands | 3726 | -0.0335 |
| m-crypto | S10-primary-US-both | m-crypto-primary | 0.0002 | 0.0121 stands | 2663 | +0.112 R gross |
| m-crypto | D04-primary-US-both | m-crypto-primary | 0.0002 | 0.0121 stands | 535 | +0.215 R gross |
| m-crypto | D03-primary-US-both | m-crypto-primary | 0.0002 | 0.0121 stands | 1654 | +0.121 R gross |
| b-stops | F1-41 | R100 vr | 0.000308 | 0.0171 stands | 3726 | 0.0345 |
| m-futures | m-futures-A-IDX-A2-1m | BOOK | 0.00036 | 0.0185 stands | 7397 | -0.206 bp gross |
| k-pros | T1b_lowrvol_range | pros-rules | 0.0005 | 0.0223 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | 0.0005 | 0.0223 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| m-futures | m-futures-A-COM-A3-1m | CONFIRM | 0.00061 | 0.0255 stands | 71576 | -0.0745 bp gross |
| m-crypto | S05-primary-US-both | m-crypto-primary | 0.001 | 0.0393 stands | 2360 | +0.070 R gross |
| m-crypto | S03-primary-US-both | m-crypto-primary | 0.0014 | 0.052 | 3429 | +0.119 R gross |
| k-options | Q1 | primary | 0.0015 | 0.0527 | 1018 | 0.99 % squared error cut |
| b-stops | F4-02 | all named sweeps, 3R race minutes_beyond | 0.0023 | 0.0768 | 9724 | -0.0597 |
| d-nqbook | d-nqbook-T16 | 6 signed trades 60s | 0.004 | 0.127 | 2647 | -0.222 pts gross (6 signed trades 60s, 5s) |
| d-nqflow | level PD / extreme | cell | 0.005187 | 0.154 | 60 | 64.2% continue |
| m-futures | m-futures-A-COM-A1-30m | OFI | 0.00533 | 0.154 | 89970 | 1.35 bp gross |
| d-nqflow | hour 15 / all heavy flow | cell | 0.005527 | 0.154 | 74 | 33.8% continue |
| b-stops | F4-04 | all named sweeps, 3R race bar_range | 0.0068 | 0.182 | 9724 | -0.0321 |
| d-nqbook | d-nqbook-T06 | 2 depth imbalance 10 levels | 0.01 | 0.256 | 2362 | 3.689 pts gross (2 depth imbalance 10 levels, 300s) |
| m-futures | m-futures-A-COM-A7-30m | LARGE | 0.01036 | 0.256 | 84602 | 1.17 bp gross |
| m-futures | m-futures-A-IDX-A1-5m | OFI | 0.01583 | 0.378 | 8669 | 1.01 bp gross |
| d-leadlag | d-leadlag-t11 | Q3 ES jump | 0.01646 | 0.379 | 4279 | ES 2t delay 5s hold 5s: before costs -0.2905 USD; net -3.2205 USD |
| d-leadlag | d-leadlag-t60 | B2 bars | 0.01769 | 0.388 | 107 | B2 ES->NQ big moves 09:30-10:30: net 21.92 USD |
| m-crypto | D08-primary-US-both | m-crypto-primary | 0.018 | 0.388 | 1348 | +0.104 R gross |
| d-leadlag | d-leadlag-t06 | Q3 ES jump | 0.01867 | 0.39 | 4279 | ES 2t delay 100ms hold 60s: before costs -0.853 USD; net -3.7731 USD |
| m-futures | m-futures-B-IDX-S03 | CONFIRM | 0.01999 | 0.399 | 608 | 4.46 bp gross |
| d-nqflow | hour 12 / extreme | cell | 0.02031 | 0.399 | 50 | 65.0% continue |
| m-futures | m-futures-B-IDX-D05 | CONFIRM | 0.02135 | 0.408 | 89 | -5.54 bp gross |
| b-stops | F1-42 | R100 retake | 0.0222 | 0.412 | 3344 | -0.0221 |
| d-leadlag | d-leadlag-t08 | Q3 ES jump | 0.02287 | 0.413 | 4279 | ES 2t delay 1s hold 5s: before costs -0.3277 USD; net -3.2538 USD |
| d-nqflow | hour 10 / extreme | cell | 0.02364 | 0.416 | 111 | 61.3% continue |
| d-nqbook | d-nqbook-T42 | level absorption V=50 | 0.0245 | 0.42 | 25 | 0.28 (0.5 = nothing; level absorption V=50: share that goes back) |
| m-crypto | D04-sibling-B | m-crypto-sibling | 0.0263 | 0.432 | 10181 | +0.094 R added by flow |
| d-nqflow | hour 12 / BREAK | cell | 0.02714 | 0.432 | 39 | 65.4% continue |
| m-futures | m-futures-A-COM-A6-30m | EXHAUSTION | 0.02715 | 0.432 | 2170 | -2.21 bp gross |
| d-leadlag | d-leadlag-t10 | Q3 ES jump | 0.02964 | 0.453 | 4279 | ES 2t delay 5s hold 1s: before costs -0.133 USD; net -3.0608 USD |
| d-leadlag | d-leadlag-t09 | Q3 ES jump | 0.02983 | 0.453 | 4279 | ES 2t delay 1s hold 60s: before costs -0.9025 USD; net -3.8169 USD |
| m-futures | m-futures-A-IDX-A8-5m | CONTROL | 0.03194 | 0.468 | 7895 | 1.13 bp gross |
| d-nqbook | d-nqbook-T33 | 8-point mark | 0.0322 | 0.468 | 540 | 0.557 (0.5 = nothing; 8-point mark: stop_share) |
| d-leadlag | d-leadlag-t12 | Q3 ES jump | 0.03317 | 0.471 | 4279 | ES 2t delay 5s hold 60s: before costs -0.853 USD; net -3.7678 USD |
| d-nqbook | d-nqbook-T03 | 1 queue imbalance | 0.0357 | 0.497 | 4461 | 0.635 pts gross (1 queue imbalance, 300s) |
| d-leadlag | d-leadlag-t03 | Q3 ES jump | 0.03693 | 0.503 | 4279 | ES 2t delay 1ms hold 60s: before costs -0.7993 USD; net -3.8038 USD |
| m-futures | m-futures-A-COM-A4-1m | DIVERGENCE | 0.03878 | 0.518 | 2598 | 0.279 bp gross |
| b-stops | F2-49 | volume big rec30 | 0.0398 | 0.519 | 4761 | -0.0323 |
| m-crypto | S08P-primary-US-both | m-crypto-primary | 0.04039 | 0.519 | 383 | +0.175 R gross |
| d-nqflow | hour 09:30 / TOUCH | cell | 0.04347 | 0.545 | 18 | 27.8% continue |
| d-nqbook | d-nqbook-T17 | 6 signed trades 60s | 0.0442 | 0.545 | 2610 | -2.084 pts gross (6 signed trades 60s, 60s) |
| m-futures | m-futures-B-IDX-S04 | EXHAUSTION | 0.04485 | 0.545 | 446 | -2.34 bp gross |
| d-nqflow | place FAR | cell | 0.04675 | 0.554 | 684 | 45.3% continue |
| m-crypto | D09-primary-US-both | m-crypto-primary | 0.04819 | 0.554 | 1567 | +0.084 R gross |
| b-stops | F1-37 | R100 ov60 | 0.0482 | 0.554 | 3726 | 0.1471 |
| m-futures | m-futures-A-COM-A5-1m | ABSORPTION | 0.04975 | 0.554 | 5012 | -0.132 bp gross |
| b-stops | F2-31 | touch 2+ rec30 | 0.0498 | 0.554 | 5801 | 0.0167 |
| d-leadlag | d-leadlag-t13 | Q3 ES jump | 0.05749 | 0.629 | 258 | ES 4t delay 1ms hold 1s: before costs 1.344 USD; net -2.5628 USD |
| d-nqflow | hour 10 / TOUCH | cell | 0.05839 | 0.629 | 30 | 66.7% continue |
| m-crypto | D06-primary-US-both | m-crypto-primary | 0.06059 | 0.637 | 3282 | +0.073 R gross |
| d-nqbook | d-nqbook-T14 | 5 signed trades 10s | 0.0632 | 0.637 | 2613 | -0.936 pts gross (5 signed trades 10s, 60s) |
| m-futures | m-futures-B-COM-S06 | OFI | 0.06324 | 0.637 | 5004 | -0.387 bp gross |
| k-options | R4 | rule | 0.0647 | 0.637 | 699 | $15943 all years; p = larger of placebo side 0.0647 and time 0.005 |
| m-crypto | D08-sibling-A | m-crypto-sibling | 0.0649 | 0.637 | 10238 | +0.035 R added by flow |
| m-futures | m-futures-A-COM-A1-5m | OFI | 0.06648 | 0.637 | 106857 | 0.231 bp gross |
| m-crypto | D08-sibling-B | m-crypto-sibling | 0.0681 | 0.637 | 10238 | +0.038 R added by flow |
| d-nqbook | d-nqbook-T29 | 10 iceberg refills 60s | 0.0682 | 0.637 | 3068 | 1.488 pts gross (10 iceberg refills 60s, 60s) |
| d-nqbook | d-nqbook-T05 | 2 depth imbalance 10 levels | 0.0685 | 0.637 | 2383 | 0.935 pts gross (2 depth imbalance 10 levels, 60s) |
| m-futures | m-futures-A-IDX-A5-15m | ABSORPTION | 0.06865 | 0.637 | 360 | 2.28 bp gross |
| b-stops | F1-14 | AS rec30 | 0.0704 | 0.644 | 1839 | -0.0328 |
| k-options | Q4 | primary | 0.0722 | 0.649 | 1290 | -8.4 bp per sd |
| a-reader | a-reader-H7 | a-reader arguing both sides helps | 0.0729 | 0.649 | 600 | +0.0011 Brier gain |
| b-stops | F1-12 | ON retake | 0.074 | 0.65 | 1154 | -0.0714 |
| m-crypto | S05-sibling-A | m-crypto-sibling | 0.0766 | 0.665 | 14191 | +0.031 R added by flow |
| m-futures | m-futures-A-COM-A7-60m | LARGE | 0.07761 | 0.665 | 61773 | 1.31 bp gross |
| m-futures | m-futures-B-COM-S07 | BOOK | 0.08014 | 0.678 | 816 | -1.35 bp gross |
| d-leadlag | d-leadlag-t66 | B3 bars | 0.08146 | 0.68 | 80088 | B3 ES->NQ night lag 1: net -3.15 USD |
| m-futures | m-futures-B-IDX-S01 | DIVERGENCE | 0.08264 | 0.682 | 299 | 0.912 bp gross |
| d-nqbook | d-nqbook-T01 | 1 queue imbalance | 0.0857 | 0.698 | 4509 | -0.072 pts gross (1 queue imbalance, 5s) |
| d-nqflow | hour 10 / BREAK | cell | 0.08897 | 0.715 | 81 | 59.3% continue |
| b-stops | F4-05 | all named sweeps, 3R race minutes_from_0930 | 0.0899 | 0.715 | 9724 | 0.0409 |
| d-nqbook | d-nqbook-T39 | after a 20-point move | 0.0945 | 0.743 | 30 | -3.72 pts gross (after a 20-point move, with it, 60s) |
| m-futures | m-futures-A-COM-A3-5m | CONFIRM | 0.09968 | 0.774 | 69292 | -0.111 bp gross |
| b-stops | F1-19 | LO ov60 | 0.1062 | 0.815 | 1723 | -0.1317 |
| d-nqflow | P6 at an extreme minus elsewhere | primary | 0.1081 | 0.821 | 406 | 6.3 points |
| d-nqbook | d-nqbook-T19 | 7 large aggressors 10s | 0.1095 | 0.822 | 2762 | -0.16 pts gross (7 large aggressors 10s, 5s) |
| m-futures | m-futures-A-COM-A8-30m | CONTROL | 0.1118 | 0.827 | 82428 | 0.749 bp gross |
| d-nqbook | d-nqbook-T31 | 8-point mark | 0.1127 | 0.827 | 540 | 0.543 (0.5 = nothing; 8-point mark: volume) |
| d-nqflow | hour 15 / extreme | cell | 0.1183 | 0.831 | 17 | 29.4% continue |
| d-leadlag | d-leadlag-t24 | Q3 ES jump | 0.1188 | 0.831 | 258 | ES 4t delay 5s hold 60s: before costs -4.0426 USD; net -7.055 USD |
| m-futures | m-futures-B-COM-D08 | CONFIRM | 0.1189 | 0.831 | 700 | 4.76 bp gross |
| d-nqflow | gamma high / extreme | cell | 0.1202 | 0.831 | 183 | 57.7% continue |
| m-crypto | D03-sibling-B | m-crypto-sibling | 0.1219 | 0.831 | 9563 | +0.034 R added by flow |
| m-futures | m-futures-B-COM-S11 | TRAPPED | 0.1221 | 0.831 | 1041 | -1.4 bp gross |
| k-options | Q6 | primary | 0.1229 | 0.831 | 1096 | -6.0 bp per sd |
| d-nqbook | d-nqbook-T10 | 4 signed trades 1s | 0.1232 | 0.831 | 2738 | -0.1 pts gross (4 signed trades 1s, 5s) |
| m-futures | m-futures-A-IDX-A5-30m | ABSORPTION | 0.126 | 0.838 | 297 | 3.22 bp gross |
| d-leadlag | d-leadlag-t18 | Q3 ES jump | 0.1284 | 0.838 | 258 | ES 4t delay 100ms hold 60s: before costs -4.8973 USD; net -7.9601 USD |
| b-stops | F2-37 | bar size mid rec30 | 0.13 | 0.838 | 4761 | -0.0157 |
| d-leadlag | d-leadlag-t21 | Q3 ES jump | 0.1304 | 0.838 | 258 | ES 4t delay 1s hold 60s: before costs -4.9399 USD; net -7.993 USD |
| m-futures | m-futures-A-COM-A2-15m | BOOK | 0.1304 | 0.838 | 85374 | 0.134 bp gross |
| d-nqflow | hour 12 / all heavy flow | cell | 0.1341 | 0.849 | 270 | 45.4% continue |
| d-nqbook | d-nqbook-T18 | 6 signed trades 60s | 0.1347 | 0.849 | 2531 | 3.747 pts gross (6 signed trades 60s, 300s) |
| m-futures | m-futures-A-COM-A6-15m | EXHAUSTION | 0.1379 | 0.855 | 2812 | -0.969 bp gross |
| a-reader | a-reader-H3 | a-reader guide helps | 0.1394 | 0.855 | 600 | +0.0012 Brier gain |
| d-nqflow | hour 14 / BREAK | cell | 0.1395 | 0.855 | 31 | 37.1% continue |
| m-futures | m-futures-A-COM-A1-15m | OFI | 0.143 | 0.868 | 100344 | 0.426 bp gross |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.1475 | 0.888 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| k-options | Q3 | primary | 0.156 | 0.925 | 1248 | -8.0 bp per sd |
| d-nqbook | d-nqbook-T20 | 7 large aggressors 10s | 0.1565 | 0.925 | 2747 | -1.0 pts gross (7 large aggressors 10s, 60s) |
| d-leadlag | d-leadlag-t49 | Q4 gap | 0.1595 | 0.933 | 262 | gap 1s ahead 100ms: net -3.0851 USD |
| m-futures | m-futures-A-COM-A4-60m | DIVERGENCE | 0.1607 | 0.933 | 769 | 2.14 bp gross |
| d-nqflow | L1 strong bar at an extreme, all years | long | 0.1653 | 0.952 | 8526 | 50.8% continue |
| b-stops | F1-01 | PD ov60 | 0.1686 | 0.955 | 1027 | 0.3656 |
| d-nqflow | hour 15 / BREAK | cell | 0.1701 | 0.955 | 13 | 30.8% continue |
| d-nqbook | d-nqbook-T09 | 3 order flow imbalance 10s | 0.1702 | 0.955 | 2383 | 3.399 pts gross (3 order flow imbalance 10s, 300s) |
| b-stops | F1-06 | PD retake | 0.1717 | 0.956 | 902 | -0.1127 |
| m-crypto | D05-primary-US-both | m-crypto-primary | 0.1802 | 0.992 | 1700 | +0.069 R gross |
| m-futures | m-futures-A-IDX-A8-15m | CONTROL | 0.1813 | 0.992 | 7415 | 1.26 bp gross |
| d-nqflow | day so far BALANCED / extreme | cell | 0.1827 | 0.992 | 172 | 56.1% continue |
| m-crypto | D04-sibling-A | m-crypto-sibling | 0.1864 | 1 | 10181 | +0.040 R added by flow |
| b-stops | F2-28 | touch 1 rec30 | 0.1962 | 1 | 8483 | -0.0325 |
| b-stops | F1-21 | LO go | 0.1969 | 1 | 1685 | -0.0411 |
| d-nqflow | hour 09:30 / BREAK | cell | 0.2067 | 1 | 66 | 59.1% continue |
| m-futures | m-futures-A-IDX-A1-1m | OFI | 0.2095 | 1 | 9014 | 0.149 bp gross |
| m-futures | m-futures-A-IDX-A1-30m | OFI | 0.2095 | 1 | 7159 | 1.71 bp gross |
| m-futures | m-futures-A-COM-A6-60m | EXHAUSTION | 0.2096 | 1 | 1147 | -2.08 bp gross |
| m-crypto | S01-primary-US-both | m-crypto-primary | 0.2102 | 1 | 2448 | -0.088 R gross |
| d-leadlag | d-leadlag-t05 | Q3 ES jump | 0.2106 | 1 | 4279 | ES 2t delay 100ms hold 5s: before costs -0.1637 USD; net -3.0928 USD |
| m-crypto | D03-sibling-A | m-crypto-sibling | 0.2111 | 1 | 9563 | +0.022 R added by flow |
| m-crypto | D11-primary-US-both | m-crypto-primary | 0.2124 | 1 | 3032 | +0.010 R gross |
| m-futures | m-futures-A-IDX-A3-5m | CONFIRM | 0.2124 | 1 | 6130 | 0.307 bp gross |
| m-futures | m-futures-B-IDX-S06 | OFI | 0.2148 | 1 | 562 | -0.808 bp gross |
| m-futures | m-futures-A-COM-A3-30m | CONFIRM | 0.2182 | 1 | 50966 | 0.303 bp gross |
| d-nqbook | d-nqbook-T40 | after a 20-point move | 0.2197 | 1 | 30 | -11.53 pts gross (after a 20-point move, with it, 300s) |
| m-futures | m-futures-B-COM-D01 | OFI | 0.22 | 1 | 1492 | 1.92 bp gross |
| k-options | Q2-1100 | half-hour | 0.221 | 1 | 1040 | 0.054 interaction |
| b-stops | F1-43 | R500 ov60 | 0.2219 | 1 | 953 | 0.165 |
| m-futures | m-futures-B-COM-S10 | LARGE | 0.2225 | 1 | 3160 | 1.51 bp gross |
| d-nqbook | d-nqbook-T30 | 10 iceberg refills 60s | 0.2242 | 1 | 3068 | 3.323 pts gross (10 iceberg refills 60s, 300s) |
| d-nqflow | hour 11 / BREAK | cell | 0.2255 | 1 | 42 | 39.3% continue |
| m-futures | m-futures-B-IDX-D07 | FADE | 0.2294 | 1 | 58 | 3.14 bp gross |
| d-nqbook | d-nqbook-T08 | 3 order flow imbalance 10s | 0.2324 | 1 | 2445 | 1.314 pts gross (3 order flow imbalance 10s, 60s) |
| m-futures | m-futures-A-IDX-A1-15m | OFI | 0.2344 | 1 | 8048 | 1.1 bp gross |
| d-nqbook | d-nqbook-T25 | 9 cancels against pulled side 10s | 0.2347 | 1 | 2483 | 0.253 pts gross (9 cancels against pulled side 10s, 5s) |
| k-options | Q5 | primary | 0.236 | 1 | 62 | 20.2 bp |
| d-nqflow | hour 10 / all heavy flow | cell | 0.237 | 1 | 302 | 53.6% continue |
| k-options | Q2-1000 | half-hour | 0.2398 | 1 | 1040 | 0.046 interaction |
| m-futures | m-futures-A-COM-A1-60m | OFI | 0.2429 | 1 | 66849 | 0.898 bp gross |
| k-options | Q2-1330 | half-hour | 0.243 | 1 | 1040 | -0.047 interaction |
| m-futures | m-futures-A-IDX-A5-5m | ABSORPTION | 0.2443 | 1 | 392 | 0.792 bp gross |
| d-leadlag | d-leadlag-t14 | Q3 ES jump | 0.2444 | 1 | 258 | ES 4t delay 1ms hold 5s: before costs 1.5678 USD; net -2.2973 USD |
| m-futures | m-futures-B-COM-D10 | CONFIRM | 0.2497 | 1 | 4853 | -0.476 bp gross |
| m-futures | m-futures-A-COM-A7-15m | LARGE | 0.2499 | 1 | 93805 | 0.32 bp gross |
| d-nqflow | place BREAK | cell | 0.2499 | 1 | 305 | 53.9% continue |
| d-nqbook | d-nqbook-T37 | 8-point mark | 0.2519 | 1 | 540 | 0.47 (0.5 = nothing; 8-point mark: seconds) |
| d-nqflow | hour 14 / extreme | cell | 0.2543 | 1 | 45 | 41.1% continue |
| m-crypto | S04-primary-US-both | m-crypto-primary | 0.257 | 1 | 3023 | -0.009 R gross |
| b-stops | F1-29 | PW vr | 0.257 | 1 | 205 | 0.1178 |
| d-leadlag | d-leadlag-t23 | Q3 ES jump | 0.2581 | 1 | 258 | ES 4t delay 5s hold 5s: before costs -0.7364 USD; net -3.8225 USD |
| d-nqflow | hour 13 / BREAK | cell | 0.2646 | 1 | 33 | 60.6% continue |
| d-leadlag | d-leadlag-t01 | Q3 ES jump | 0.2706 | 1 | 4279 | ES 2t delay 1ms hold 1s: before costs 0.0708 USD; net -2.9457 USD |
| b-stops | F4-09 | all named sweeps, 3R race atr_to_adr | 0.2707 | 1 | 9724 | -0.0529 |
| m-futures | m-futures-B-COM-S01 | DIVERGENCE | 0.2717 | 1 | 1379 | -0.597 bp gross |
| m-crypto | S05-sibling-B | m-crypto-sibling | 0.2746 | 1 | 14191 | +0.014 R added by flow |
| b-stops | F1-02 | PD rec30 | 0.2755 | 1 | 1027 | -0.0706 |
| m-futures | m-futures-A-COM-A7-5m | LARGE | 0.2885 | 1 | 99591 | 0.116 bp gross |
| k-options | R5 | rule | 0.2935 | 1 | 124 | $1710 all years; p = larger of placebo side 0.2935 and time 0.2537 |
| m-futures | m-futures-B-COM-D02 | ABSORPTION | 0.2943 | 1 | 460 | -1.78 bp gross |
| d-nqflow | P1 heavy flow into an extreme | primary | 0.2953 | 1 | 406 | 53.3% continue |
| d-leadlag | d-leadlag-t54 | Q4 gap | 0.2954 | 1 | 238 | gap 5s ahead 1s: net -2.879 USD |
| b-stops | F4-13 | LIT trades, R depth | 0.3004 | 1 | 511 | -0.0786 |
| b-stops | F1-24 | LO retake | 0.3033 | 1 | 1591 | -0.0361 |
| m-futures | m-futures-B-IDX-S10 | LARGE | 0.3047 | 1 | 252 | -2.68 bp gross |
| m-crypto | D01-primary-US-both | m-crypto-primary | 0.3047 | 1 | 1499 | +0.001 R gross |
| k-options | Q2-1200 | half-hour | 0.3057 | 1 | 1040 | -0.043 interaction |
| m-futures | m-futures-A-COM-A5-5m | ABSORPTION | 0.3059 | 1 | 4768 | -0.164 bp gross |
| m-futures | m-futures-A-COM-A8-5m | CONTROL | 0.3063 | 1 | 96587 | 0.142 bp gross |
| d-nqbook | d-nqbook-T28 | 10 iceberg refills 60s | 0.3084 | 1 | 3068 | 0.094 pts gross (10 iceberg refills 60s, 5s) |
| d-nqflow | day range high / extreme | cell | 0.3109 | 1 | 219 | 54.3% continue |
| d-nqbook | d-nqbook-T02 | 1 queue imbalance | 0.3169 | 1 | 4501 | -0.15 pts gross (1 queue imbalance, 60s) |
| b-stops | F4-21 | LIT trades, R atr_to_adr | 0.317 | 1 | 511 | 0.1287 |
| m-futures | m-futures-B-IDX-S09 | BOOK | 0.3263 | 1 | 120 | 1.27 bp gross |
| d-nqflow | hour 12 / TOUCH | cell | 0.3336 | 1 | 11 | 63.6% continue |
| d-nqbook | d-nqbook-T24 | 8 triggered stops 10s | 0.3357 | 1 | 2681 | -1.145 pts gross (8 triggered stops 10s, 300s) |
| d-leadlag | d-leadlag-t15 | Q3 ES jump | 0.3383 | 1 | 258 | ES 4t delay 1ms hold 60s: before costs -3.0843 USD; net -6.8961 USD |
| k-options | Q2-1230 | half-hour | 0.3406 | 1 | 1040 | -0.053 interaction |
| d-nqbook | d-nqbook-T41 | level absorption V=20 | 0.3459 | 1 | 162 | 0.457 (0.5 = nothing; level absorption V=20: share that goes back) |
| d-leadlag | d-leadlag-t51 | Q4 gap | 0.3538 | 1 | 262 | gap 1s ahead 5s: net -4.3656 USD |
| b-stops | F2-36 | bar size small fade | 0.36 | 1 | 4549 | 0.0486 |
| m-futures | m-futures-A-COM-A4-5m | DIVERGENCE | 0.3617 | 1 | 2420 | 0.345 bp gross |
| m-futures | m-futures-A-IDX-A7-1m | LARGE | 0.3626 | 1 | 9256 | -0.0828 bp gross |
| b-stops | F1-17 | AS vr | 0.3645 | 1 | 1839 | 0.0361 |
| m-futures | m-futures-B-COM-D05 | CONFIRM | 0.3669 | 1 | 2155 | -0.808 bp gross |
| b-stops | F4-07 | all named sweeps, 3R race levels_together | 0.3697 | 1 | 9724 | -0.0297 |
| d-nqflow | hour 11 / extreme | cell | 0.3706 | 1 | 61 | 43.4% continue |
| b-stops | F4-15 | LIT trades, R volume | 0.3709 | 1 | 511 | 0.0533 |

Kept apart (398): cost measurements and repeats of tests counted above. They answer 'how much does it cost', not 'is there an edge';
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
