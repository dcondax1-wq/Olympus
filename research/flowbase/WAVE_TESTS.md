# Luck check over the whole study

Tests run: **610** (a-reader 7, b-stops 123, d-leadlag 44, d-nqbook 210, d-nqflow 50, k-ai 14, k-options 36, k-pros 5, m-futures 121). With a p value: 420.
Benjamini-Hochberg at 5% over all 610 (a test without a p counts as p = 1): **13 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs. k-pros T1b and T2b only say how far price moves, not which way; the m-futures ones are far smaller than the spread.

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| m-futures | m-futures-A-COM-A2-1m | BOOK | 0 | 0 stands | 99620 | 0.214 bp gross |
| m-futures | m-futures-A-COM-A2-5m | BOOK | 0 | 0 stands | 95738 | 0.215 bp gross |
| b-stops | F1-35 | EQ vr | 2.87e-10 | 5.84e-08 stands | 5804 | -0.2047 |
| b-stops | F1-05 | PD vr | 2.34e-06 | 0.000357 stands | 1027 | 0.135 |
| b-stops | F4-12 | all named sweeps, 3R race stop_atr | 2.01e-05 | 0.00225 stands | 9724 | -0.0637 |
| b-stops | F4-01 | all named sweeps, 3R race depth | 2.21e-05 | 0.00225 stands | 9724 | -0.0535 |
| m-futures | m-futures-A-COM-A8-1m | CONTROL | 4e-05 | 0.00349 stands | 99158 | -0.186 bp gross |
| b-stops | F1-38 | R100 rec30 | 4.97e-05 | 0.00379 stands | 3726 | -0.0335 |
| b-stops | F1-41 | R100 vr | 0.000308 | 0.0209 stands | 3726 | 0.0345 |
| m-futures | m-futures-A-IDX-A2-1m | BOOK | 0.00036 | 0.022 stands | 7397 | -0.206 bp gross |
| k-pros | T1b_lowrvol_range | pros-rules | 0.0005 | 0.0254 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | 0.0005 | 0.0254 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| m-futures | m-futures-A-COM-A3-1m | CONFIRM | 0.00061 | 0.0286 stands | 71576 | -0.0745 bp gross |
| k-options | Q1 | primary | 0.0015 | 0.0654 | 1018 | 0.99 % squared error cut |
| b-stops | F4-02 | all named sweeps, 3R race minutes_beyond | 0.0023 | 0.0935 | 9724 | -0.0597 |
| d-nqbook | d-nqbook-T16 | 6 signed trades 60s | 0.004 | 0.152 | 2647 | -0.222 pts gross (6 signed trades 60s, 5s) |
| d-nqflow | level PD / extreme | cell | 0.004672 | 0.168 | 60 | 64.2% continue |
| m-futures | m-futures-A-COM-A1-30m | OFI | 0.00533 | 0.181 | 89970 | 1.35 bp gross |
| b-stops | F4-04 | all named sweeps, 3R race bar_range | 0.0068 | 0.218 | 9724 | -0.0321 |
| d-nqflow | hour 15 / all heavy flow | cell | 0.009758 | 0.287 | 75 | 34.7% continue |
| d-nqbook | d-nqbook-T06 | 2 depth imbalance 10 levels | 0.01 | 0.287 | 2362 | 3.689 pts gross (2 depth imbalance 10 levels, 300s) |
| m-futures | m-futures-A-COM-A7-30m | LARGE | 0.01036 | 0.287 | 84602 | 1.17 bp gross |
| m-futures | m-futures-A-IDX-A1-5m | OFI | 0.01583 | 0.418 | 8669 | 1.01 bp gross |
| d-leadlag | d-leadlag-t11 | Q3 ES jump | 0.01646 | 0.418 | 4279 | ES 2t delay 5s hold 5s: before costs -0.2905 USD; net -3.2205 USD |
| d-leadlag | d-leadlag-t60 | B2 bars | 0.01769 | 0.432 | 107 | B2 ES->NQ big moves 09:30-10:30: net 21.92 USD |
| d-leadlag | d-leadlag-t06 | Q3 ES jump | 0.01867 | 0.438 | 4279 | ES 2t delay 100ms hold 60s: before costs -0.853 USD; net -3.7731 USD |
| m-futures | m-futures-B-IDX-S03 | CONFIRM | 0.01999 | 0.445 | 608 | 4.46 bp gross |
| d-nqflow | hour 12 / extreme | cell | 0.02096 | 0.445 | 50 | 65.0% continue |
| m-futures | m-futures-B-IDX-D05 | CONFIRM | 0.02135 | 0.445 | 89 | -5.54 bp gross |
| b-stops | F1-42 | R100 retake | 0.0222 | 0.445 | 3344 | -0.0221 |
| d-leadlag | d-leadlag-t08 | Q3 ES jump | 0.02287 | 0.445 | 4279 | ES 2t delay 1s hold 5s: before costs -0.3277 USD; net -3.2538 USD |
| d-nqflow | hour 10 / extreme | cell | 0.02334 | 0.445 | 111 | 61.3% continue |
| d-nqbook | d-nqbook-T42 | level absorption V=50 | 0.0245 | 0.453 | 25 | 0.28 (0.5 = nothing; level absorption V=50: share that goes back) |
| m-futures | m-futures-A-COM-A6-30m | EXHAUSTION | 0.02715 | 0.487 | 2170 | -2.21 bp gross |
| d-nqflow | hour 12 / BREAK | cell | 0.02826 | 0.492 | 39 | 65.4% continue |
| d-leadlag | d-leadlag-t10 | Q3 ES jump | 0.02964 | 0.492 | 4279 | ES 2t delay 5s hold 1s: before costs -0.133 USD; net -3.0608 USD |
| d-leadlag | d-leadlag-t09 | Q3 ES jump | 0.02983 | 0.492 | 4279 | ES 2t delay 1s hold 60s: before costs -0.9025 USD; net -3.8169 USD |
| m-futures | m-futures-A-IDX-A8-5m | CONTROL | 0.03194 | 0.504 | 7895 | 1.13 bp gross |
| d-nqbook | d-nqbook-T33 | 8-point mark | 0.0322 | 0.504 | 540 | 0.557 (0.5 = nothing; 8-point mark: stop_share) |
| d-leadlag | d-leadlag-t12 | Q3 ES jump | 0.03317 | 0.506 | 4279 | ES 2t delay 5s hold 60s: before costs -0.853 USD; net -3.7678 USD |
| d-nqbook | d-nqbook-T03 | 1 queue imbalance | 0.0357 | 0.531 | 4461 | 0.635 pts gross (1 queue imbalance, 300s) |
| d-leadlag | d-leadlag-t03 | Q3 ES jump | 0.03693 | 0.536 | 4279 | ES 2t delay 1ms hold 60s: before costs -0.7993 USD; net -3.8038 USD |
| m-futures | m-futures-A-COM-A4-1m | DIVERGENCE | 0.03878 | 0.55 | 2598 | 0.279 bp gross |
| b-stops | F2-49 | volume big rec30 | 0.0398 | 0.552 | 4761 | -0.0323 |
| d-nqbook | d-nqbook-T17 | 6 signed trades 60s | 0.0442 | 0.595 | 2610 | -2.084 pts gross (6 signed trades 60s, 60s) |
| m-futures | m-futures-B-IDX-S04 | EXHAUSTION | 0.04485 | 0.595 | 446 | -2.34 bp gross |
| d-nqflow | hour 09:30 / TOUCH | cell | 0.04688 | 0.608 | 18 | 27.8% continue |
| b-stops | F1-37 | R100 ov60 | 0.0482 | 0.608 | 3726 | 0.1471 |
| m-futures | m-futures-A-COM-A5-1m | ABSORPTION | 0.04975 | 0.608 | 5012 | -0.132 bp gross |
| b-stops | F2-31 | touch 2+ rec30 | 0.0498 | 0.608 | 5801 | 0.0167 |
| d-nqflow | hour 10 / TOUCH | cell | 0.05478 | 0.655 | 30 | 66.7% continue |
| d-leadlag | d-leadlag-t13 | Q3 ES jump | 0.05749 | 0.674 | 258 | ES 4t delay 1ms hold 1s: before costs 1.344 USD; net -2.5628 USD |
| d-nqbook | d-nqbook-T14 | 5 signed trades 10s | 0.0632 | 0.71 | 2613 | -0.936 pts gross (5 signed trades 10s, 60s) |
| m-futures | m-futures-B-COM-S06 | OFI | 0.06324 | 0.71 | 5004 | -0.387 bp gross |
| k-options | R4 | rule | 0.0647 | 0.71 | 699 | $15943 all years; p = larger of placebo side 0.0647 and time 0.005 |
| m-futures | m-futures-A-COM-A1-5m | OFI | 0.06648 | 0.71 | 106857 | 0.231 bp gross |
| d-nqbook | d-nqbook-T29 | 10 iceberg refills 60s | 0.0682 | 0.71 | 3068 | 1.488 pts gross (10 iceberg refills 60s, 60s) |
| d-nqbook | d-nqbook-T05 | 2 depth imbalance 10 levels | 0.0685 | 0.71 | 2383 | 0.935 pts gross (2 depth imbalance 10 levels, 60s) |
| m-futures | m-futures-A-IDX-A5-15m | ABSORPTION | 0.06865 | 0.71 | 360 | 2.28 bp gross |
| b-stops | F1-14 | AS rec30 | 0.0704 | 0.716 | 1839 | -0.0328 |
| k-options | Q4 | primary | 0.0722 | 0.717 | 1290 | -8.4 bp per sd |
| a-reader | a-reader-H7 | a-reader arguing both sides helps | 0.0729 | 0.717 | 600 | +0.0011 Brier gain |
| b-stops | F1-12 | ON retake | 0.074 | 0.717 | 1154 | -0.0714 |
| m-futures | m-futures-A-COM-A7-60m | LARGE | 0.07761 | 0.74 | 61773 | 1.31 bp gross |
| m-futures | m-futures-B-COM-S07 | BOOK | 0.08014 | 0.752 | 816 | -1.35 bp gross |
| d-leadlag | d-leadlag-t66 | B3 bars | 0.08146 | 0.752 | 80088 | B3 ES->NQ night lag 1: net -3.15 USD |
| m-futures | m-futures-B-IDX-S01 | DIVERGENCE | 0.08264 | 0.752 | 299 | 0.912 bp gross |
| d-nqbook | d-nqbook-T01 | 1 queue imbalance | 0.0857 | 0.769 | 4509 | -0.072 pts gross (1 queue imbalance, 5s) |
| d-nqflow | place FAR | cell | 0.08933 | 0.772 | 696 | 46.0% continue |
| d-nqflow | hour 10 / BREAK | cell | 0.08985 | 0.772 | 81 | 59.3% continue |
| b-stops | F4-05 | all named sweeps, 3R race minutes_from_0930 | 0.0899 | 0.772 | 9724 | 0.0409 |
| d-nqbook | d-nqbook-T39 | after a 20-point move | 0.0945 | 0.801 | 30 | -3.72 pts gross (after a 20-point move, with it, 60s) |
| d-nqflow | hour 12 / all heavy flow | cell | 0.09823 | 0.821 | 276 | 45.1% continue |
| m-futures | m-futures-A-COM-A3-5m | CONFIRM | 0.09968 | 0.822 | 69292 | -0.111 bp gross |
| d-nqflow | P6 at an extreme minus elsewhere | primary | 0.1059 | 0.852 | 409 | 6.3 points |
| b-stops | F1-19 | LO ov60 | 0.1062 | 0.852 | 1723 | -0.1317 |
| d-nqbook | d-nqbook-T19 | 7 large aggressors 10s | 0.1095 | 0.859 | 2762 | -0.16 pts gross (7 large aggressors 10s, 5s) |
| d-nqflow | gamma high / extreme | cell | 0.1106 | 0.859 | 186 | 57.8% continue |
| m-futures | m-futures-A-COM-A8-30m | CONTROL | 0.1118 | 0.859 | 82428 | 0.749 bp gross |
| d-nqbook | d-nqbook-T31 | 8-point mark | 0.1127 | 0.859 | 540 | 0.543 (0.5 = nothing; 8-point mark: volume) |
| d-leadlag | d-leadlag-t24 | Q3 ES jump | 0.1188 | 0.865 | 258 | ES 4t delay 5s hold 60s: before costs -4.0426 USD; net -7.055 USD |
| m-futures | m-futures-B-COM-D08 | CONFIRM | 0.1189 | 0.865 | 700 | 4.76 bp gross |
| m-futures | m-futures-B-COM-S11 | TRAPPED | 0.1221 | 0.865 | 1041 | -1.4 bp gross |
| k-options | Q6 | primary | 0.1229 | 0.865 | 1096 | -6.0 bp per sd |
| d-nqbook | d-nqbook-T10 | 4 signed trades 1s | 0.1232 | 0.865 | 2738 | -0.1 pts gross (4 signed trades 1s, 5s) |
| d-nqflow | hour 14 / BREAK | cell | 0.1246 | 0.865 | 31 | 37.1% continue |
| d-nqflow | hour 15 / extreme | cell | 0.1253 | 0.865 | 17 | 29.4% continue |
| m-futures | m-futures-A-IDX-A5-30m | ABSORPTION | 0.126 | 0.865 | 297 | 3.22 bp gross |
| d-leadlag | d-leadlag-t18 | Q3 ES jump | 0.1284 | 0.865 | 258 | ES 4t delay 100ms hold 60s: before costs -4.8973 USD; net -7.9601 USD |
| b-stops | F2-37 | bar size mid rec30 | 0.13 | 0.865 | 4761 | -0.0157 |
| d-leadlag | d-leadlag-t21 | Q3 ES jump | 0.1304 | 0.865 | 258 | ES 4t delay 1s hold 60s: before costs -4.9399 USD; net -7.993 USD |
| m-futures | m-futures-A-COM-A2-15m | BOOK | 0.1304 | 0.865 | 85374 | 0.134 bp gross |
| d-nqbook | d-nqbook-T18 | 6 signed trades 60s | 0.1347 | 0.884 | 2531 | 3.747 pts gross (6 signed trades 60s, 300s) |
| m-futures | m-futures-A-COM-A6-15m | EXHAUSTION | 0.1379 | 0.895 | 2812 | -0.969 bp gross |
| a-reader | a-reader-H3 | a-reader guide helps | 0.1394 | 0.895 | 600 | +0.0012 Brier gain |
| m-futures | m-futures-A-COM-A1-15m | OFI | 0.143 | 0.909 | 100344 | 0.426 bp gross |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.1475 | 0.928 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| k-options | Q3 | primary | 0.156 | 0.964 | 1248 | -8.0 bp per sd |
| d-nqbook | d-nqbook-T20 | 7 large aggressors 10s | 0.1565 | 0.964 | 2747 | -1.0 pts gross (7 large aggressors 10s, 60s) |
| d-leadlag | d-leadlag-t49 | Q4 gap | 0.1595 | 0.97 | 262 | gap 1s ahead 100ms: net -3.0851 USD |
| m-futures | m-futures-A-COM-A4-60m | DIVERGENCE | 0.1607 | 0.97 | 769 | 2.14 bp gross |
| d-nqflow | L1 strong bar at an extreme, all years | long | 0.1653 | 0.988 | 8526 | 50.8% continue |
| b-stops | F1-01 | PD ov60 | 0.1686 | 0.988 | 1027 | 0.3656 |
| d-nqbook | d-nqbook-T09 | 3 order flow imbalance 10s | 0.1702 | 0.988 | 2383 | 3.399 pts gross (3 order flow imbalance 10s, 300s) |
| d-nqflow | hour 15 / BREAK | cell | 0.171 | 0.988 | 13 | 30.8% continue |
| b-stops | F1-06 | PD retake | 0.1717 | 0.988 | 902 | -0.1127 |
| d-nqflow | day so far BALANCED / extreme | cell | 0.1748 | 0.997 | 172 | 56.1% continue |
| m-futures | m-futures-A-IDX-A8-15m | CONTROL | 0.1813 | 1 | 7415 | 1.26 bp gross |
| b-stops | F2-28 | touch 1 rec30 | 0.1962 | 1 | 8483 | -0.0325 |
| b-stops | F1-21 | LO go | 0.1969 | 1 | 1685 | -0.0411 |
| m-futures | m-futures-A-IDX-A1-1m | OFI | 0.2095 | 1 | 9014 | 0.149 bp gross |
| m-futures | m-futures-A-IDX-A1-30m | OFI | 0.2095 | 1 | 7159 | 1.71 bp gross |
| m-futures | m-futures-A-COM-A6-60m | EXHAUSTION | 0.2096 | 1 | 1147 | -2.08 bp gross |
| d-leadlag | d-leadlag-t05 | Q3 ES jump | 0.2106 | 1 | 4279 | ES 2t delay 100ms hold 5s: before costs -0.1637 USD; net -3.0928 USD |
| m-futures | m-futures-A-IDX-A3-5m | CONFIRM | 0.2124 | 1 | 6130 | 0.307 bp gross |
| m-futures | m-futures-B-IDX-S06 | OFI | 0.2148 | 1 | 562 | -0.808 bp gross |
| m-futures | m-futures-A-COM-A3-30m | CONFIRM | 0.2182 | 1 | 50966 | 0.303 bp gross |
| d-nqbook | d-nqbook-T40 | after a 20-point move | 0.2197 | 1 | 30 | -11.53 pts gross (after a 20-point move, with it, 300s) |
| m-futures | m-futures-B-COM-D01 | OFI | 0.22 | 1 | 1492 | 1.92 bp gross |
| k-options | Q2-1100 | half-hour | 0.221 | 1 | 1040 | 0.054 interaction |
| b-stops | F1-43 | R500 ov60 | 0.2219 | 1 | 953 | 0.165 |
| m-futures | m-futures-B-COM-S10 | LARGE | 0.2225 | 1 | 3160 | 1.51 bp gross |
| d-nqbook | d-nqbook-T30 | 10 iceberg refills 60s | 0.2242 | 1 | 3068 | 3.323 pts gross (10 iceberg refills 60s, 300s) |
| m-futures | m-futures-B-IDX-D07 | FADE | 0.2294 | 1 | 58 | 3.14 bp gross |
| d-nqbook | d-nqbook-T08 | 3 order flow imbalance 10s | 0.2324 | 1 | 2445 | 1.314 pts gross (3 order flow imbalance 10s, 60s) |
| d-nqflow | hour 14 / extreme | cell | 0.2336 | 1 | 45 | 41.1% continue |
| m-futures | m-futures-A-IDX-A1-15m | OFI | 0.2344 | 1 | 8048 | 1.1 bp gross |
| d-nqbook | d-nqbook-T25 | 9 cancels against pulled side 10s | 0.2347 | 1 | 2483 | 0.253 pts gross (9 cancels against pulled side 10s, 5s) |
| k-options | Q5 | primary | 0.236 | 1 | 62 | 20.2 bp |
| k-options | Q2-1000 | half-hour | 0.2398 | 1 | 1040 | 0.046 interaction |
| m-futures | m-futures-A-COM-A1-60m | OFI | 0.2429 | 1 | 66849 | 0.898 bp gross |
| k-options | Q2-1330 | half-hour | 0.243 | 1 | 1040 | -0.047 interaction |
| m-futures | m-futures-A-IDX-A5-5m | ABSORPTION | 0.2443 | 1 | 392 | 0.792 bp gross |
| d-leadlag | d-leadlag-t14 | Q3 ES jump | 0.2444 | 1 | 258 | ES 4t delay 1ms hold 5s: before costs 1.5678 USD; net -2.2973 USD |
| m-futures | m-futures-B-COM-D10 | CONFIRM | 0.2497 | 1 | 4853 | -0.476 bp gross |
| m-futures | m-futures-A-COM-A7-15m | LARGE | 0.2499 | 1 | 93805 | 0.32 bp gross |
| d-nqflow | place BREAK | cell | 0.2504 | 1 | 307 | 53.9% continue |
| d-nqbook | d-nqbook-T37 | 8-point mark | 0.2519 | 1 | 540 | 0.47 (0.5 = nothing; 8-point mark: seconds) |
| d-nqflow | hour 09:30 / BREAK | cell | 0.2519 | 1 | 67 | 58.2% continue |
| d-nqflow | place NEAR | cell | 0.2536 | 1 | 163 | 45.4% continue |
| d-nqflow | hour 13 / BREAK | cell | 0.2557 | 1 | 33 | 60.6% continue |
| b-stops | F1-29 | PW vr | 0.257 | 1 | 205 | 0.1178 |
| d-leadlag | d-leadlag-t23 | Q3 ES jump | 0.2581 | 1 | 258 | ES 4t delay 5s hold 5s: before costs -0.7364 USD; net -3.8225 USD |
| d-nqflow | hour 10 / all heavy flow | cell | 0.2634 | 1 | 305 | 53.4% continue |
| d-leadlag | d-leadlag-t01 | Q3 ES jump | 0.2706 | 1 | 4279 | ES 2t delay 1ms hold 1s: before costs 0.0708 USD; net -2.9457 USD |
| b-stops | F4-09 | all named sweeps, 3R race atr_to_adr | 0.2707 | 1 | 9724 | -0.0529 |
| m-futures | m-futures-B-COM-S01 | DIVERGENCE | 0.2717 | 1 | 1379 | -0.597 bp gross |
| d-nqflow | P1 heavy flow into an extreme | primary | 0.2747 | 1 | 409 | 53.4% continue |
| b-stops | F1-02 | PD rec30 | 0.2755 | 1 | 1027 | -0.0706 |
| m-futures | m-futures-A-COM-A7-5m | LARGE | 0.2885 | 1 | 99591 | 0.116 bp gross |
| d-nqflow | hour 11 / BREAK | cell | 0.2932 | 1 | 43 | 40.7% continue |
| k-options | R5 | rule | 0.2935 | 1 | 124 | $1710 all years; p = larger of placebo side 0.2935 and time 0.2537 |
| m-futures | m-futures-B-COM-D02 | ABSORPTION | 0.2943 | 1 | 460 | -1.78 bp gross |
| d-nqflow | day range high / extreme | cell | 0.2949 | 1 | 222 | 54.5% continue |
| d-leadlag | d-leadlag-t54 | Q4 gap | 0.2954 | 1 | 238 | gap 5s ahead 1s: net -2.879 USD |
| b-stops | F4-13 | LIT trades, R depth | 0.3004 | 1 | 511 | -0.0786 |
| b-stops | F1-24 | LO retake | 0.3033 | 1 | 1591 | -0.0361 |
| m-futures | m-futures-B-IDX-S10 | LARGE | 0.3047 | 1 | 252 | -2.68 bp gross |
| k-options | Q2-1200 | half-hour | 0.3057 | 1 | 1040 | -0.043 interaction |
| m-futures | m-futures-A-COM-A5-5m | ABSORPTION | 0.3059 | 1 | 4768 | -0.164 bp gross |
| m-futures | m-futures-A-COM-A8-5m | CONTROL | 0.3063 | 1 | 96587 | 0.142 bp gross |
| d-nqbook | d-nqbook-T28 | 10 iceberg refills 60s | 0.3084 | 1 | 3068 | 0.094 pts gross (10 iceberg refills 60s, 5s) |
| d-nqbook | d-nqbook-T02 | 1 queue imbalance | 0.3169 | 1 | 4501 | -0.15 pts gross (1 queue imbalance, 60s) |
| b-stops | F4-21 | LIT trades, R atr_to_adr | 0.317 | 1 | 511 | 0.1287 |
| m-futures | m-futures-B-IDX-S09 | BOOK | 0.3263 | 1 | 120 | 1.27 bp gross |
| d-nqbook | d-nqbook-T24 | 8 triggered stops 10s | 0.3357 | 1 | 2681 | -1.145 pts gross (8 triggered stops 10s, 300s) |
| d-nqflow | hour 13 / extreme | cell | 0.3363 | 1 | 39 | 59.0% continue |
| d-nqflow | hour 12 / TOUCH | cell | 0.3367 | 1 | 11 | 63.6% continue |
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
| b-stops | F4-15 | LIT trades, R volume | 0.3709 | 1 | 511 | 0.0533 |
| d-leadlag | d-leadlag-t02 | Q3 ES jump | 0.3728 | 1 | 4279 | ES 2t delay 1ms hold 5s: before costs -0.1294 USD; net -3.1471 USD |
| m-futures | m-futures-B-COM-D07 | FADE | 0.3802 | 1 | 249 | 2.04 bp gross |
| m-futures | m-futures-B-IDX-D02 | ABSORPTION | 0.3842 | 1 | 51 | 3.41 bp gross |
| d-nqflow | VIX high / extreme | cell | 0.3888 | 1 | 131 | 54.2% continue |
| d-leadlag | d-leadlag-t57 | B1 bars | 0.3945 | 1 | 18858 | B1 NQ next 1 min on (beta*ES - NQ) of the 5m bar just closed: net -0.61 USD |
| k-options | Q2-1430 | half-hour | 0.396 | 1 | 1040 | -0.049 interaction |
| m-futures | m-futures-A-IDX-A4-30m | DIVERGENCE | 0.3992 | 1 | 230 | 1.8 bp gross |
| b-stops | F2-02 | hour 18-02 go | 0.4009 | 1 | 3458 | -0.0097 |
| m-futures | m-futures-A-COM-A2-60m | BOOK | 0.4038 | 1 | 42435 | -0.202 bp gross |
| b-stops | F1-32 | EQ rec30 | 0.4056 | 1 | 5804 | -0.0453 |
| d-nqbook | d-nqbook-T13 | 5 signed trades 10s | 0.4124 | 1 | 2651 | 0.115 pts gross (5 signed trades 10s, 5s) |
| d-nqflow | P3 buying at highs | primary | 0.4144 | 1 | 208 | 53.8% continue |
| d-nqbook | d-nqbook-T34 | 8-point mark | 0.4166 | 1 | 540 | 0.519 (0.5 = nothing; 8-point mark: spread) |
| m-futures | m-futures-A-IDX-A8-1m | CONTROL | 0.423 | 1 | 8085 | 0.191 bp gross |
| d-nqbook | d-nqbook-T07 | 3 order flow imbalance 10s | 0.4249 | 1 | 2464 | 0.207 pts gross (3 order flow imbalance 10s, 5s) |
| m-futures | m-futures-A-IDX-A2-30m | BOOK | 0.429 | 1 | 5028 | -0.412 bp gross |
| m-futures | m-futures-A-COM-A7-1m | LARGE | 0.4315 | 1 | 102099 | -0.0241 bp gross |
| d-nqbook | d-nqbook-T11 | 4 signed trades 1s | 0.4326 | 1 | 2714 | -0.221 pts gross (4 signed trades 1s, 60s) |
| m-futures | m-futures-A-COM-A6-1m | EXHAUSTION | 0.4352 | 1 | 3257 | 0.0729 bp gross |
| b-stops | F1-39 | R100 go | 0.4445 | 1 | 3620 | 0.0156 |
| d-leadlag | d-leadlag-t63 | B2 bars | 0.4458 | 1 | 83 | B2 NQ->ES big moves 09:30-10:30: net -0.71 USD |

Kept apart (156): cost measurements and repeats of tests counted above. They answer 'how much does it cost', not 'is there an edge';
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

Voided, counted as p = 1:

- k-ai/A2-with-the-break: the p comes from a fill rule that both the lane and the skeptic call wrong on 5-minute bars; the sign flips with the rule
