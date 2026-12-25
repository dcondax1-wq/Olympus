# Luck check over the whole study

Tests run: **482** (b-stops 123, d-leadlag 44, d-nqbook 210, d-nqflow 50, k-ai 14, k-options 36, k-pros 5). With a p value: 294.
Benjamini-Hochberg at 5% over all 482 (a test without a p counts as p = 1): **8 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs.

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| b-stops | F1-35 | EQ vr | 2.87e-10 | 1.38e-07 stands | 5804 | -0.2047 |
| b-stops | F1-05 | PD vr | 2.34e-06 | 0.000564 stands | 1027 | 0.135 |
| b-stops | F4-12 | all named sweeps, 3R race stop_atr | 2.01e-05 | 0.00266 stands | 9724 | -0.0637 |
| b-stops | F4-01 | all named sweeps, 3R race depth | 2.21e-05 | 0.00266 stands | 9724 | -0.0535 |
| b-stops | F1-38 | R100 rec30 | 4.97e-05 | 0.00479 stands | 3726 | -0.0335 |
| b-stops | F1-41 | R100 vr | 0.000308 | 0.0247 stands | 3726 | 0.0345 |
| k-pros | T1b_lowrvol_range | pros-rules | 0.0005 | 0.0301 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | 0.0005 | 0.0301 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| k-options | Q1 | primary | 0.0015 | 0.0803 | 1018 | 0.99 % squared error cut |
| b-stops | F4-02 | all named sweeps, 3R race minutes_beyond | 0.0023 | 0.111 | 9724 | -0.0597 |
| d-nqbook | d-nqbook-T16 | 6 signed trades 60s | 0.004 | 0.175 | 2647 | -0.222 pts gross (6 signed trades 60s, 5s) |
| d-nqflow | level PD / extreme | cell | 0.004672 | 0.188 | 60 | 64.2% continue |
| b-stops | F4-04 | all named sweeps, 3R race bar_range | 0.0068 | 0.252 | 9724 | -0.0321 |
| d-nqflow | hour 15 / all heavy flow | cell | 0.009758 | 0.321 | 75 | 34.7% continue |
| d-nqbook | d-nqbook-T06 | 2 depth imbalance 10 levels | 0.01 | 0.321 | 2362 | 3.689 pts gross (2 depth imbalance 10 levels, 300s) |
| d-leadlag | d-leadlag-t11 | Q3 ES jump | 0.01646 | 0.496 | 4279 | ES 2t delay 5s hold 5s: before costs -0.2905 USD; net -3.2205 USD |
| d-leadlag | d-leadlag-t60 | B2 bars | 0.01769 | 0.5 | 107 | B2 ES->NQ big moves 09:30-10:30: net 21.92 USD |
| d-leadlag | d-leadlag-t06 | Q3 ES jump | 0.01867 | 0.5 | 4279 | ES 2t delay 100ms hold 60s: before costs -0.853 USD; net -3.7731 USD |
| d-nqflow | hour 12 / extreme | cell | 0.02096 | 0.511 | 50 | 65.0% continue |
| b-stops | F1-42 | R100 retake | 0.0222 | 0.511 | 3344 | -0.0221 |
| d-leadlag | d-leadlag-t08 | Q3 ES jump | 0.02287 | 0.511 | 4279 | ES 2t delay 1s hold 5s: before costs -0.3277 USD; net -3.2538 USD |
| d-nqflow | hour 10 / extreme | cell | 0.02334 | 0.511 | 111 | 61.3% continue |
| d-nqbook | d-nqbook-T42 | level absorption V=50 | 0.0245 | 0.513 | 25 | 0.28 (0.5 = nothing; level absorption V=50: share that goes back) |
| d-nqflow | hour 12 / BREAK | cell | 0.02826 | 0.553 | 39 | 65.4% continue |
| d-leadlag | d-leadlag-t10 | Q3 ES jump | 0.02964 | 0.553 | 4279 | ES 2t delay 5s hold 1s: before costs -0.133 USD; net -3.0608 USD |
| d-leadlag | d-leadlag-t09 | Q3 ES jump | 0.02983 | 0.553 | 4279 | ES 2t delay 1s hold 60s: before costs -0.9025 USD; net -3.8169 USD |
| d-nqbook | d-nqbook-T33 | 8-point mark | 0.0322 | 0.571 | 540 | 0.557 (0.5 = nothing; 8-point mark: stop_share) |
| d-leadlag | d-leadlag-t12 | Q3 ES jump | 0.03317 | 0.571 | 4279 | ES 2t delay 5s hold 60s: before costs -0.853 USD; net -3.7678 USD |
| d-nqbook | d-nqbook-T03 | 1 queue imbalance | 0.0357 | 0.593 | 4461 | 0.635 pts gross (1 queue imbalance, 300s) |
| d-leadlag | d-leadlag-t03 | Q3 ES jump | 0.03693 | 0.593 | 4279 | ES 2t delay 1ms hold 60s: before costs -0.7993 USD; net -3.8038 USD |
| b-stops | F2-49 | volume big rec30 | 0.0398 | 0.619 | 4761 | -0.0323 |
| d-nqbook | d-nqbook-T17 | 6 signed trades 60s | 0.0442 | 0.666 | 2610 | -2.084 pts gross (6 signed trades 60s, 60s) |
| d-nqflow | hour 09:30 / TOUCH | cell | 0.04688 | 0.683 | 18 | 27.8% continue |
| b-stops | F1-37 | R100 ov60 | 0.0482 | 0.683 | 3726 | 0.1471 |
| b-stops | F2-31 | touch 2+ rec30 | 0.0498 | 0.686 | 5801 | 0.0167 |
| d-nqflow | hour 10 / TOUCH | cell | 0.05478 | 0.733 | 30 | 66.7% continue |
| d-leadlag | d-leadlag-t13 | Q3 ES jump | 0.05749 | 0.749 | 258 | ES 4t delay 1ms hold 1s: before costs 1.344 USD; net -2.5628 USD |
| d-nqbook | d-nqbook-T14 | 5 signed trades 10s | 0.0632 | 0.8 | 2613 | -0.936 pts gross (5 signed trades 10s, 60s) |
| k-options | R4 | rule | 0.0647 | 0.8 | 699 | $15943 all years; p = larger of placebo side 0.0647 and time 0.005 |
| d-nqbook | d-nqbook-T29 | 10 iceberg refills 60s | 0.0682 | 0.805 | 3068 | 1.488 pts gross (10 iceberg refills 60s, 60s) |
| d-nqbook | d-nqbook-T05 | 2 depth imbalance 10 levels | 0.0685 | 0.805 | 2383 | 0.935 pts gross (2 depth imbalance 10 levels, 60s) |
| b-stops | F1-14 | AS rec30 | 0.0704 | 0.808 | 1839 | -0.0328 |
| k-options | Q4 | primary | 0.0722 | 0.809 | 1290 | -8.4 bp per sd |
| b-stops | F1-12 | ON retake | 0.074 | 0.811 | 1154 | -0.0714 |
| d-leadlag | d-leadlag-t66 | B3 bars | 0.08146 | 0.873 | 80088 | B3 ES->NQ night lag 1: net -3.15 USD |
| d-nqbook | d-nqbook-T01 | 1 queue imbalance | 0.0857 | 0.884 | 4509 | -0.072 pts gross (1 queue imbalance, 5s) |
| d-nqflow | place FAR | cell | 0.08933 | 0.884 | 696 | 46.0% continue |
| d-nqflow | hour 10 / BREAK | cell | 0.08985 | 0.884 | 81 | 59.3% continue |
| b-stops | F4-05 | all named sweeps, 3R race minutes_from_0930 | 0.0899 | 0.884 | 9724 | 0.0409 |
| d-nqbook | d-nqbook-T39 | after a 20-point move | 0.0945 | 0.911 | 30 | -3.72 pts gross (after a 20-point move, with it, 60s) |
| d-nqflow | hour 12 / all heavy flow | cell | 0.09823 | 0.928 | 276 | 45.1% continue |
| d-nqflow | P6 at an extreme minus elsewhere | primary | 0.1059 | 0.966 | 409 | 6.3 points |
| b-stops | F1-19 | LO ov60 | 0.1062 | 0.966 | 1723 | -0.1317 |
| d-nqbook | d-nqbook-T19 | 7 large aggressors 10s | 0.1095 | 0.969 | 2762 | -0.16 pts gross (7 large aggressors 10s, 5s) |
| d-nqflow | gamma high / extreme | cell | 0.1106 | 0.969 | 186 | 57.8% continue |
| d-nqbook | d-nqbook-T31 | 8-point mark | 0.1127 | 0.97 | 540 | 0.543 (0.5 = nothing; 8-point mark: volume) |
| d-leadlag | d-leadlag-t24 | Q3 ES jump | 0.1188 | 0.982 | 258 | ES 4t delay 5s hold 60s: before costs -4.0426 USD; net -7.055 USD |
| k-options | Q6 | primary | 0.1229 | 0.982 | 1096 | -6.0 bp per sd |
| d-nqbook | d-nqbook-T10 | 4 signed trades 1s | 0.1232 | 0.982 | 2738 | -0.1 pts gross (4 signed trades 1s, 5s) |
| d-nqflow | hour 14 / BREAK | cell | 0.1246 | 0.982 | 31 | 37.1% continue |
| d-nqflow | hour 15 / extreme | cell | 0.1253 | 0.982 | 17 | 29.4% continue |
| d-leadlag | d-leadlag-t18 | Q3 ES jump | 0.1284 | 0.982 | 258 | ES 4t delay 100ms hold 60s: before costs -4.8973 USD; net -7.9601 USD |
| b-stops | F2-37 | bar size mid rec30 | 0.13 | 0.982 | 4761 | -0.0157 |
| d-leadlag | d-leadlag-t21 | Q3 ES jump | 0.1304 | 0.982 | 258 | ES 4t delay 1s hold 60s: before costs -4.9399 USD; net -7.993 USD |
| d-nqbook | d-nqbook-T18 | 6 signed trades 60s | 0.1347 | 0.999 | 2531 | 3.747 pts gross (6 signed trades 60s, 300s) |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.1475 | 1 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| k-options | Q3 | primary | 0.156 | 1 | 1248 | -8.0 bp per sd |
| d-nqbook | d-nqbook-T20 | 7 large aggressors 10s | 0.1565 | 1 | 2747 | -1.0 pts gross (7 large aggressors 10s, 60s) |
| d-leadlag | d-leadlag-t49 | Q4 gap | 0.1595 | 1 | 262 | gap 1s ahead 100ms: net -3.0851 USD |
| d-nqflow | L1 strong bar at an extreme, all years | long | 0.1653 | 1 | 8526 | 50.8% continue |
| b-stops | F1-01 | PD ov60 | 0.1686 | 1 | 1027 | 0.3656 |
| d-nqbook | d-nqbook-T09 | 3 order flow imbalance 10s | 0.1702 | 1 | 2383 | 3.399 pts gross (3 order flow imbalance 10s, 300s) |
| d-nqflow | hour 15 / BREAK | cell | 0.171 | 1 | 13 | 30.8% continue |
| b-stops | F1-06 | PD retake | 0.1717 | 1 | 902 | -0.1127 |
| d-nqflow | day so far BALANCED / extreme | cell | 0.1748 | 1 | 172 | 56.1% continue |
| b-stops | F2-28 | touch 1 rec30 | 0.1962 | 1 | 8483 | -0.0325 |
| b-stops | F1-21 | LO go | 0.1969 | 1 | 1685 | -0.0411 |
| d-leadlag | d-leadlag-t05 | Q3 ES jump | 0.2106 | 1 | 4279 | ES 2t delay 100ms hold 5s: before costs -0.1637 USD; net -3.0928 USD |
| d-nqbook | d-nqbook-T40 | after a 20-point move | 0.2197 | 1 | 30 | -11.53 pts gross (after a 20-point move, with it, 300s) |
| k-options | Q2-1100 | half-hour | 0.221 | 1 | 1040 | 0.054 interaction |
| b-stops | F1-43 | R500 ov60 | 0.2219 | 1 | 953 | 0.165 |
| d-nqbook | d-nqbook-T30 | 10 iceberg refills 60s | 0.2242 | 1 | 3068 | 3.323 pts gross (10 iceberg refills 60s, 300s) |
| d-nqbook | d-nqbook-T08 | 3 order flow imbalance 10s | 0.2324 | 1 | 2445 | 1.314 pts gross (3 order flow imbalance 10s, 60s) |
| d-nqflow | hour 14 / extreme | cell | 0.2336 | 1 | 45 | 41.1% continue |
| d-nqbook | d-nqbook-T25 | 9 cancels against pulled side 10s | 0.2347 | 1 | 2483 | 0.253 pts gross (9 cancels against pulled side 10s, 5s) |
| k-options | Q5 | primary | 0.236 | 1 | 62 | 20.2 bp |
| k-options | Q2-1000 | half-hour | 0.2398 | 1 | 1040 | 0.046 interaction |
| k-options | Q2-1330 | half-hour | 0.243 | 1 | 1040 | -0.047 interaction |
| d-leadlag | d-leadlag-t14 | Q3 ES jump | 0.2444 | 1 | 258 | ES 4t delay 1ms hold 5s: before costs 1.5678 USD; net -2.2973 USD |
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
| d-nqflow | P1 heavy flow into an extreme | primary | 0.2747 | 1 | 409 | 53.4% continue |
| b-stops | F1-02 | PD rec30 | 0.2755 | 1 | 1027 | -0.0706 |
| d-nqflow | hour 11 / BREAK | cell | 0.2932 | 1 | 43 | 40.7% continue |
| k-options | R5 | rule | 0.2935 | 1 | 124 | $1710 all years; p = larger of placebo side 0.2935 and time 0.2537 |
| d-nqflow | day range high / extreme | cell | 0.2949 | 1 | 222 | 54.5% continue |
| d-leadlag | d-leadlag-t54 | Q4 gap | 0.2954 | 1 | 238 | gap 5s ahead 1s: net -2.879 USD |
| b-stops | F4-13 | LIT trades, R depth | 0.3004 | 1 | 511 | -0.0786 |
| b-stops | F1-24 | LO retake | 0.3033 | 1 | 1591 | -0.0361 |
| k-options | Q2-1200 | half-hour | 0.3057 | 1 | 1040 | -0.043 interaction |
| d-nqbook | d-nqbook-T28 | 10 iceberg refills 60s | 0.3084 | 1 | 3068 | 0.094 pts gross (10 iceberg refills 60s, 5s) |
| d-nqbook | d-nqbook-T02 | 1 queue imbalance | 0.3169 | 1 | 4501 | -0.15 pts gross (1 queue imbalance, 60s) |
| b-stops | F4-21 | LIT trades, R atr_to_adr | 0.317 | 1 | 511 | 0.1287 |
| d-nqbook | d-nqbook-T24 | 8 triggered stops 10s | 0.3357 | 1 | 2681 | -1.145 pts gross (8 triggered stops 10s, 300s) |
| d-nqflow | hour 13 / extreme | cell | 0.3363 | 1 | 39 | 59.0% continue |
| d-nqflow | hour 12 / TOUCH | cell | 0.3367 | 1 | 11 | 63.6% continue |
| d-leadlag | d-leadlag-t15 | Q3 ES jump | 0.3383 | 1 | 258 | ES 4t delay 1ms hold 60s: before costs -3.0843 USD; net -6.8961 USD |
| k-options | Q2-1230 | half-hour | 0.3406 | 1 | 1040 | -0.053 interaction |
| d-nqbook | d-nqbook-T41 | level absorption V=20 | 0.3459 | 1 | 162 | 0.457 (0.5 = nothing; level absorption V=20: share that goes back) |
| d-leadlag | d-leadlag-t51 | Q4 gap | 0.3538 | 1 | 262 | gap 1s ahead 5s: net -4.3656 USD |
| b-stops | F2-36 | bar size small fade | 0.36 | 1 | 4549 | 0.0486 |
| b-stops | F1-17 | AS vr | 0.3645 | 1 | 1839 | 0.0361 |
| b-stops | F4-07 | all named sweeps, 3R race levels_together | 0.3697 | 1 | 9724 | -0.0297 |
| b-stops | F4-15 | LIT trades, R volume | 0.3709 | 1 | 511 | 0.0533 |
| d-leadlag | d-leadlag-t02 | Q3 ES jump | 0.3728 | 1 | 4279 | ES 2t delay 1ms hold 5s: before costs -0.1294 USD; net -3.1471 USD |
| d-nqflow | VIX high / extreme | cell | 0.3888 | 1 | 131 | 54.2% continue |
| d-leadlag | d-leadlag-t57 | B1 bars | 0.3945 | 1 | 18858 | B1 NQ next 1 min on (beta*ES - NQ) of the 5m bar just closed: net -0.61 USD |
| k-options | Q2-1430 | half-hour | 0.396 | 1 | 1040 | -0.049 interaction |
| b-stops | F2-02 | hour 18-02 go | 0.4009 | 1 | 3458 | -0.0097 |
| b-stops | F1-32 | EQ rec30 | 0.4056 | 1 | 5804 | -0.0453 |
| d-nqbook | d-nqbook-T13 | 5 signed trades 10s | 0.4124 | 1 | 2651 | 0.115 pts gross (5 signed trades 10s, 5s) |
| d-nqflow | P3 buying at highs | primary | 0.4144 | 1 | 208 | 53.8% continue |
| d-nqbook | d-nqbook-T34 | 8-point mark | 0.4166 | 1 | 540 | 0.519 (0.5 = nothing; 8-point mark: spread) |
| d-nqbook | d-nqbook-T07 | 3 order flow imbalance 10s | 0.4249 | 1 | 2464 | 0.207 pts gross (3 order flow imbalance 10s, 5s) |
| d-nqbook | d-nqbook-T11 | 4 signed trades 1s | 0.4326 | 1 | 2714 | -0.221 pts gross (4 signed trades 1s, 60s) |
| b-stops | F1-39 | R100 go | 0.4445 | 1 | 3620 | 0.0156 |
| d-leadlag | d-leadlag-t63 | B2 bars | 0.4458 | 1 | 83 | B2 NQ->ES big moves 09:30-10:30: net -0.71 USD |
| d-nqflow | hour 11 / extreme | cell | 0.4459 | 1 | 62 | 44.4% continue |
| d-nqflow | VIX low / extreme | cell | 0.4466 | 1 | 278 | 53.1% continue |
| d-nqbook | d-nqbook-T45 | after a stop burst | 0.4544 | 1 | 151 | -0.77 pts gross (after a stop burst, with it, 60s) |
| d-nqflow | hour 14 / all heavy flow | cell | 0.456 | 1 | 252 | 47.4% continue |
| b-stops | F2-04 | hour 02-05 rec30 | 0.4562 | 1 | 2097 | -0.0327 |
| k-options | R3 | rule | 0.4577 | 1 | 244 | $680 all years; p = larger of placebo side 0.4577 and time 0.194 |
| d-nqbook | d-nqbook-T22 | 8 triggered stops 10s | 0.4591 | 1 | 2712 | 0.095 pts gross (8 triggered stops 10s, 5s) |
| d-nqflow | level DAY / extreme | cell | 0.4598 | 1 | 261 | 52.9% continue |
| d-nqflow | P4 selling at lows | primary | 0.4685 | 1 | 201 | 53.0% continue |
| d-leadlag | d-leadlag-t64 | B2 bars | 0.4696 | 1 | 595 | B2 NQ->ES big moves 10:30-15:00: net -3.32 USD |
| b-stops | F4-22 | LIT trades, R day_run | 0.4738 | 1 | 511 | 0.0775 |
| b-stops | F1-11 | ON vr | 0.4789 | 1 | 1305 | 0.0093 |
| d-nqbook | d-nqbook-T47 | after a 20+ resting order | 0.4806 | 1 | 147 | 1.42 pts gross (after a 20+ resting order, towards its side (away from it), 60s) |
| d-leadlag | d-leadlag-t59 | B1 bars | 0.4867 | 1 | 18857 | B1 NQ next 5 min on (beta*ES - NQ) of the 5m bar just closed: net -3.15 USD |
| k-pros | T2a_midday_eff | pros-rules | 0.4895 | 1 | 16510 | A -0.0032; B -0.0255; worse p of the two |
| b-stops | F2-41 | bar size big go | 0.4955 | 1 | 4629 | -0.0053 |
| d-nqflow | P2 heavy minus light flow, same places | primary | 0.5057 | 1 | 409 | 2.3 points |
| d-nqbook | d-nqbook-T46 | after a stop burst | 0.5074 | 1 | 149 | -1.43 pts gross (after a stop burst, with it, 300s) |
| d-leadlag | d-leadlag-t62 | B2 bars | 0.5127 | 1 | 127 | B2 ES->NQ big moves 15:00-16:00: net 3.71 USD |
| b-stops | F2-01 | hour 18-02 rec30 | 0.5277 | 1 | 3475 | -0.0348 |
| b-stops | F2-19 | VIX low rec30 | 0.5403 | 1 | 5964 | -0.0112 |
| d-leadlag | d-leadlag-t65 | B2 bars | 0.5524 | 1 | 136 | B2 NQ->ES big moves 15:00-16:00: net -1.38 USD |
| b-stops | F2-29 | touch 1 go | 0.5533 | 1 | 8289 | -0.0202 |
| b-stops | F1-03 | PD go | 0.568 | 1 | 1008 | -0.0152 |
| d-nqbook | d-nqbook-T36 | 8-point mark | 0.5851 | 1 | 540 | 0.514 (0.5 = nothing; 8-point mark: depth_behind) |
| d-nqbook | d-nqbook-T04 | 2 depth imbalance 10 levels | 0.5864 | 1 | 2387 | 0.037 pts gross (2 depth imbalance 10 levels, 5s) |
| d-leadlag | d-leadlag-t58 | B1 bars | 0.5965 | 1 | 18857 | B1 NQ next 2 min on (beta*ES - NQ) of the 5m bar just closed: net -0.81 USD |
| d-nqflow | day range low / extreme | cell | 0.605 | 1 | 187 | 52.1% continue |
| d-leadlag | d-leadlag-t07 | Q3 ES jump | 0.6103 | 1 | 4279 | ES 2t delay 1s hold 1s: before costs -0.0287 USD; net -2.9576 USD |
| d-nqflow | hour 13 / all heavy flow | cell | 0.6115 | 1 | 257 | 51.6% continue |
| d-nqflow | L2 the flow sessions minus the rest | long | 0.6123 | 1 | 491 | 1.3 points |
| d-nqbook | d-nqbook-T43 | zone absorption | 0.6131 | 1 | 17 | 5.39 pts gross (zone absorption, against the flow, 60s) |
| d-nqbook | d-nqbook-T35 | 8-point mark | 0.6176 | 1 | 540 | 0.487 (0.5 = nothing; 8-point mark: depth_ahead) |
| b-stops | F2-48 | volume mid fade | 0.619 | 1 | 4418 | 0.1457 |
| d-nqflow | hour 09:30 / all heavy flow | cell | 0.6218 | 1 | 142 | 47.9% continue |
| d-leadlag | d-leadlag-t68 | POSTHOC bars | 0.6222 | 1 | 279 | POSTHOC NQ own big bar -> NQ next bar 09:30-10:30: net -0.07 USD |
| b-stops | F2-20 | VIX low go | 0.625 | 1 | 5761 | -0.0042 |
| b-stops | F1-18 | AS retake | 0.6416 | 1 | 1699 | -0.0752 |
| b-stops | F2-08 | hour 05-09:30 go | 0.6419 | 1 | 3424 | -0.03 |
| b-stops | F2-51 | volume big fade | 0.6532 | 1 | 4297 | -0.0294 |
| d-nqbook | d-nqbook-T27 | 9 cancels against pulled side 10s | 0.6573 | 1 | 2366 | -1.437 pts gross (9 cancels against pulled side 10s, 300s) |
| b-stops | F2-45 | volume small fade | 0.6596 | 1 | 4442 | 0.0709 |
| b-stops | F1-23 | LO vr | 0.6704 | 1 | 1723 | -0.0233 |
| d-nqbook | d-nqbook-T21 | 7 large aggressors 10s | 0.6708 | 1 | 2706 | 0.784 pts gross (7 large aggressors 10s, 300s) |
| b-stops | F2-09 | hour 05-09:30 fade | 0.6737 | 1 | 3354 | 0.148 |
| b-stops | F2-03 | hour 18-02 fade | 0.6759 | 1 | 3206 | 0.0264 |
| b-stops | F2-13 | hour 10:30-14 rec30 | 0.6811 | 1 | 2113 | -0.0038 |
| k-options | Q2-1400 | half-hour | 0.6835 | 1 | 1040 | -0.024 interaction |
| b-stops | F4-03 | all named sweeps, 3R race volume | 0.6882 | 1 | 9724 | -0.006 |
| d-leadlag | d-leadlag-t55 | Q4 gap | 0.6949 | 1 | 238 | gap 5s ahead 5s: net -3.7466 USD |
| b-stops | F1-44 | R500 rec30 | 0.6967 | 1 | 953 | -0.015 |
| d-nqflow | day so far WITH / extreme | cell | 0.6972 | 1 | 236 | 51.7% continue |
| b-stops | F1-25 | PW ov60 | 0.7139 | 1 | 205 | 0.2841 |
| d-nqflow | place TOUCH | cell | 0.7272 | 1 | 102 | 52.0% continue |
| k-options | Q2 | primary | 0.7278 | 1 | 12480 | 0.0054 interaction |
| b-stops | F2-46 | volume mid rec30 | 0.7292 | 1 | 4761 | -0.017 |
| b-stops | F2-22 | VIX mid rec30 | 0.7294 | 1 | 3738 | -0.0049 |
| d-nqbook | d-nqbook-T32 | 8-point mark | 0.7366 | 1 | 540 | 0.509 (0.5 = nothing; 8-point mark: net_share) |
| d-nqbook | d-nqbook-T48 | after a 20+ resting order | 0.7378 | 1 | 143 | -5.76 pts gross (after a 20+ resting order, towards its side (away from it), 300s) |
| d-nqflow | level ON / extreme | cell | 0.7384 | 1 | 88 | 47.7% continue |
| b-stops | F1-48 | R500 retake | 0.7465 | 1 | 850 | 0.0059 |
| d-nqflow | P5 BREAK minus TOUCH | primary | 0.7465 | 1 | 307 | 1.9 points |
| b-stops | F1-26 | PW rec30 | 0.7471 | 1 | 205 | -0.0904 |
| d-nqbook | d-nqbook-T26 | 9 cancels against pulled side 10s | 0.7708 | 1 | 2440 | 0.382 pts gross (9 cancels against pulled side 10s, 60s) |
| d-leadlag | d-leadlag-t53 | Q4 gap | 0.7738 | 1 | 238 | gap 5s ahead 100ms: net -2.8748 USD |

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
