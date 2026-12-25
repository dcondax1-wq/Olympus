# Luck check over the whole study

Tests run: **149** (d-leadlag 44, d-nqflow 50, k-ai 14, k-options 36, k-pros 5). With a p value: 123.
Benjamini-Hochberg at 5% over all 149 (a test without a p counts as p = 1): **2 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs.

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| k-pros | T1b_lowrvol_range | pros-rules | 0.0005 | 0.0372 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | 0.0005 | 0.0372 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| k-options | Q1 | primary | 0.0015 | 0.0745 | 1018 | 0.99 % squared error cut |
| d-nqflow | level PD / extreme | cell | 0.004672 | 0.174 | 60 | 64.2% continue |
| d-nqflow | hour 15 / all heavy flow | cell | 0.009758 | 0.291 | 75 | 34.7% continue |
| d-leadlag | Q3 ES>=2t delay 5s hold 5s | move before costs differs from 0 | 0.01646 | 0.316 | 4279 | -3.2205 |
| d-leadlag | B2 ES->NQ big moves 09:30-10:30 | effect differs from 0 | 0.01769 | 0.316 | 107 | 21.92 |
| d-leadlag | Q3 ES>=2t delay 100ms hold 60s | move before costs differs from 0 | 0.01867 | 0.316 | 4279 | -3.7731 |
| d-nqflow | hour 12 / extreme | cell | 0.02096 | 0.316 | 50 | 65.0% continue |
| d-leadlag | Q3 ES>=2t delay 1s hold 5s | move before costs differs from 0 | 0.02287 | 0.316 | 4279 | -3.2538 |
| d-nqflow | hour 10 / extreme | cell | 0.02334 | 0.316 | 111 | 61.3% continue |
| d-nqflow | hour 12 / BREAK | cell | 0.02826 | 0.317 | 39 | 65.4% continue |
| d-leadlag | Q3 ES>=2t delay 5s hold 1s | move before costs differs from 0 | 0.02964 | 0.317 | 4279 | -3.0608 |
| d-leadlag | Q3 ES>=2t delay 1s hold 60s | move before costs differs from 0 | 0.02983 | 0.317 | 4279 | -3.8169 |
| d-leadlag | Q3 ES>=2t delay 5s hold 60s | move before costs differs from 0 | 0.03317 | 0.329 | 4279 | -3.7678 |
| d-leadlag | Q3 ES>=2t delay 1ms hold 60s | move before costs differs from 0 | 0.03693 | 0.344 | 4279 | -3.8038 |
| d-nqflow | hour 09:30 / TOUCH | cell | 0.04688 | 0.411 | 18 | 27.8% continue |
| d-nqflow | hour 10 / TOUCH | cell | 0.05478 | 0.451 | 30 | 66.7% continue |
| d-leadlag | Q3 ES>=4t delay 1ms hold 1s | move before costs differs from 0 | 0.05749 | 0.451 | 258 | -2.5628 |
| k-options | R4 | rule | 0.0647 | 0.482 | 699 | $15943 all years; p = larger of placebo side 0.0647 and time 0.005 |
| k-options | Q4 | primary | 0.0722 | 0.512 | 1290 | -8.4 bp per sd |
| d-leadlag | B3 ES->NQ night lag 1 | effect differs from 0 | 0.08146 | 0.552 | 80088 | -3.15 |
| d-nqflow | place FAR | cell | 0.08933 | 0.558 | 696 | 46.0% continue |
| d-nqflow | hour 10 / BREAK | cell | 0.08985 | 0.558 | 81 | 59.3% continue |
| d-nqflow | hour 12 / all heavy flow | cell | 0.09823 | 0.585 | 276 | 45.1% continue |
| d-nqflow | P6 at an extreme minus elsewhere | primary | 0.1059 | 0.589 | 409 | 6.3 points |
| d-nqflow | gamma high / extreme | cell | 0.1106 | 0.589 | 186 | 57.8% continue |
| d-leadlag | Q3 ES>=4t delay 5s hold 60s | move before costs differs from 0 | 0.1188 | 0.589 | 258 | -7.055 |
| k-options | Q6 | primary | 0.1229 | 0.589 | 1096 | -6.0 bp per sd |
| d-nqflow | hour 14 / BREAK | cell | 0.1246 | 0.589 | 31 | 37.1% continue |
| d-nqflow | hour 15 / extreme | cell | 0.1253 | 0.589 | 17 | 29.4% continue |
| d-leadlag | Q3 ES>=4t delay 100ms hold 60s | move before costs differs from 0 | 0.1284 | 0.589 | 258 | -7.9601 |
| d-leadlag | Q3 ES>=4t delay 1s hold 60s | move before costs differs from 0 | 0.1304 | 0.589 | 258 | -7.993 |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.1475 | 0.646 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| k-options | Q3 | primary | 0.156 | 0.66 | 1248 | -8.0 bp per sd |
| d-leadlag | Q4 gap 1s ahead 100ms | forecast on the even half hours | 0.1595 | 0.66 | 262 | -3.0851 |
| d-nqflow | L1 strong bar at an extreme, all years | long | 0.1653 | 0.666 | 8526 | 50.8% continue |
| d-nqflow | hour 15 / BREAK | cell | 0.171 | 0.668 | 13 | 30.8% continue |
| d-nqflow | day so far BALANCED / extreme | cell | 0.1748 | 0.668 | 172 | 56.1% continue |
| d-leadlag | Q3 ES>=2t delay 100ms hold 5s | move before costs differs from 0 | 0.2106 | 0.754 | 4279 | -3.0928 |
| k-options | Q2-1100 | half-hour | 0.221 | 0.754 | 1040 | 0.054 interaction |
| d-nqflow | hour 14 / extreme | cell | 0.2336 | 0.754 | 45 | 41.1% continue |
| k-options | Q5 | primary | 0.236 | 0.754 | 62 | 20.2 bp |
| k-options | Q2-1000 | half-hour | 0.2398 | 0.754 | 1040 | 0.046 interaction |
| k-options | Q2-1330 | half-hour | 0.243 | 0.754 | 1040 | -0.047 interaction |
| d-leadlag | Q3 ES>=4t delay 1ms hold 5s | move before costs differs from 0 | 0.2444 | 0.754 | 258 | -2.2973 |
| d-nqflow | place BREAK | cell | 0.2504 | 0.754 | 307 | 53.9% continue |
| d-nqflow | hour 09:30 / BREAK | cell | 0.2519 | 0.754 | 67 | 58.2% continue |
| d-nqflow | place NEAR | cell | 0.2536 | 0.754 | 163 | 45.4% continue |
| d-nqflow | hour 13 / BREAK | cell | 0.2557 | 0.754 | 33 | 60.6% continue |
| d-leadlag | Q3 ES>=4t delay 5s hold 5s | move before costs differs from 0 | 0.2581 | 0.754 | 258 | -3.8225 |
| d-nqflow | hour 10 / all heavy flow | cell | 0.2634 | 0.755 | 305 | 53.4% continue |
| d-leadlag | Q3 ES>=2t delay 1ms hold 1s | move before costs differs from 0 | 0.2706 | 0.758 | 4279 | -2.9457 |
| d-nqflow | P1 heavy flow into an extreme | primary | 0.2747 | 0.758 | 409 | 53.4% continue |
| d-nqflow | hour 11 / BREAK | cell | 0.2932 | 0.759 | 43 | 40.7% continue |
| k-options | R5 | rule | 0.2935 | 0.759 | 124 | $1710 all years; p = larger of placebo side 0.2935 and time 0.2537 |
| d-nqflow | day range high / extreme | cell | 0.2949 | 0.759 | 222 | 54.5% continue |
| d-leadlag | Q4 gap 5s ahead 1s | forecast on the even half hours | 0.2954 | 0.759 | 238 | -2.879 |
| k-options | Q2-1200 | half-hour | 0.3057 | 0.772 | 1040 | -0.043 interaction |
| d-nqflow | hour 13 / extreme | cell | 0.3363 | 0.806 | 39 | 59.0% continue |
| d-nqflow | hour 12 / TOUCH | cell | 0.3367 | 0.806 | 11 | 63.6% continue |
| d-leadlag | Q3 ES>=4t delay 1ms hold 60s | move before costs differs from 0 | 0.3383 | 0.806 | 258 | -6.8961 |
| k-options | Q2-1230 | half-hour | 0.3406 | 0.806 | 1040 | -0.053 interaction |
| d-leadlag | Q4 gap 1s ahead 5s | forecast on the even half hours | 0.3538 | 0.824 | 262 | -4.3656 |
| d-leadlag | Q3 ES>=2t delay 1ms hold 5s | move before costs differs from 0 | 0.3728 | 0.855 | 4279 | -3.1471 |
| d-nqflow | VIX high / extreme | cell | 0.3888 | 0.868 | 131 | 54.2% continue |
| d-leadlag | B1 NQ next 1 min on (beta*ES - NQ) of the 5m bar just closed | effect differs from 0 | 0.3945 | 0.868 | 18858 | -0.61 |
| k-options | Q2-1430 | half-hour | 0.396 | 0.868 | 1040 | -0.049 interaction |
| d-nqflow | P3 buying at highs | primary | 0.4144 | 0.895 | 208 | 53.8% continue |
| d-leadlag | B2 NQ->ES big moves 09:30-10:30 | effect differs from 0 | 0.4458 | 0.909 | 83 | -0.71 |
| d-nqflow | hour 11 / extreme | cell | 0.4459 | 0.909 | 62 | 44.4% continue |
| d-nqflow | VIX low / extreme | cell | 0.4466 | 0.909 | 278 | 53.1% continue |
| d-nqflow | hour 14 / all heavy flow | cell | 0.456 | 0.909 | 252 | 47.4% continue |
| k-options | R3 | rule | 0.4577 | 0.909 | 244 | $680 all years; p = larger of placebo side 0.4577 and time 0.194 |
| d-nqflow | level DAY / extreme | cell | 0.4598 | 0.909 | 261 | 52.9% continue |
| d-nqflow | P4 selling at lows | primary | 0.4685 | 0.909 | 201 | 53.0% continue |
| d-leadlag | B2 NQ->ES big moves 10:30-15:00 | effect differs from 0 | 0.4696 | 0.909 | 595 | -3.32 |
| d-leadlag | B1 NQ next 5 min on (beta*ES - NQ) of the 5m bar just closed | effect differs from 0 | 0.4867 | 0.923 | 18857 | -3.15 |
| k-pros | T2a_midday_eff | pros-rules | 0.4895 | 0.923 | 16510 | A -0.0032; B -0.0255; worse p of the two |
| d-nqflow | P2 heavy minus light flow, same places | primary | 0.5057 | 0.942 | 409 | 2.3 points |
| d-leadlag | B2 ES->NQ big moves 15:00-16:00 | effect differs from 0 | 0.5127 | 0.943 | 127 | 3.71 |
| d-leadlag | B2 NQ->ES big moves 15:00-16:00 | effect differs from 0 | 0.5524 | 1 | 136 | -1.38 |
| d-leadlag | B1 NQ next 2 min on (beta*ES - NQ) of the 5m bar just closed | effect differs from 0 | 0.5965 | 1 | 18857 | -0.81 |
| d-nqflow | day range low / extreme | cell | 0.605 | 1 | 187 | 52.1% continue |
| d-leadlag | Q3 ES>=2t delay 1s hold 1s | move before costs differs from 0 | 0.6103 | 1 | 4279 | -2.9576 |
| d-nqflow | hour 13 / all heavy flow | cell | 0.6115 | 1 | 257 | 51.6% continue |
| d-nqflow | L2 the flow sessions minus the rest | long | 0.6123 | 1 | 491 | 1.3 points |
| d-nqflow | hour 09:30 / all heavy flow | cell | 0.6218 | 1 | 142 | 47.9% continue |
| d-leadlag | POSTHOC NQ own big bar -> NQ next bar 09:30-10:30 | effect differs from 0 | 0.6222 | 1 | 279 | -0.07 |
| k-options | Q2-1400 | half-hour | 0.6835 | 1 | 1040 | -0.024 interaction |
| d-leadlag | Q4 gap 5s ahead 5s | forecast on the even half hours | 0.6949 | 1 | 238 | -3.7466 |
| d-nqflow | day so far WITH / extreme | cell | 0.6972 | 1 | 236 | 51.7% continue |
| d-nqflow | place TOUCH | cell | 0.7272 | 1 | 102 | 52.0% continue |
| k-options | Q2 | primary | 0.7278 | 1 | 12480 | 0.0054 interaction |
| d-nqflow | level ON / extreme | cell | 0.7384 | 1 | 88 | 47.7% continue |
| d-nqflow | P5 BREAK minus TOUCH | primary | 0.7465 | 1 | 307 | 1.9 points |
| d-leadlag | Q4 gap 5s ahead 100ms | forecast on the even half hours | 0.7738 | 1 | 238 | -2.8748 |
| d-leadlag | Q3 ES>=4t delay 100ms hold 1s | move before costs differs from 0 | 0.7748 | 1 | 258 | -3.2876 |
| d-nqflow | hour 09:30 / extreme | cell | 0.7843 | 1 | 85 | 51.8% continue |
| d-leadlag | Q3 ES>=4t delay 1s hold 1s | move before costs differs from 0 | 0.7945 | 1 | 258 | -2.993 |
| k-options | Q2-1530 | half-hour | 0.7977 | 1 | 1040 | -0.021 interaction |
| d-leadlag | Q3 ES>=2t delay 100ms hold 1s | move before costs differs from 0 | 0.7992 | 1 | 4279 | -2.9471 |
| d-nqflow | hour 11 / TOUCH | cell | 0.8382 | 1 | 19 | 52.6% continue |
| k-options | Q2-1130 | half-hour | 0.8532 | 1 | 1040 | -0.007 interaction |
| d-leadlag | Q4 gap 1s ahead 60s | forecast on the even half hours | 0.8932 | 1 | 262 | -0.8561 |
| d-leadlag | Q3 ES>=4t delay 1s hold 5s | move before costs differs from 0 | 0.9018 | 1 | 258 | -2.9581 |
| d-leadlag | Q4 gap 5s ahead 60s | forecast on the even half hours | 0.9143 | 1 | 238 | 0.6378 |
| d-leadlag | Q3 ES>=4t delay 5s hold 1s | move before costs differs from 0 | 0.9191 | 1 | 258 | -3.1248 |
| d-nqflow | place MID | cell | 0.9288 | 1 | 335 | 50.3% continue |
| k-pros | T3_paid_U | pros-rules | 0.9295 | 1 | 1288 | A +0.0026; B -0.0606; worse p of the two |
| k-options | R6 | rule | 0.9303 | 1 | 236 | $-9651 all years; p = larger of placebo side 0.9055 and time 0.9303 |
| k-options | Q2-1030 | half-hour | 0.9325 | 1 | 1040 | 0.003 interaction |
| d-nqflow | gamma low / extreme | cell | 0.9546 | 1 | 223 | 49.8% continue |
| d-nqflow | hour 11 / all heavy flow | cell | 0.9563 | 1 | 296 | 49.8% continue |
| k-options | Q2-1500 | half-hour | 0.9575 | 1 | 1040 | 0.003 interaction |
| d-leadlag | Q4 gap 1s ahead 1s | forecast on the even half hours | 0.958 | 1 | 262 | -2.4172 |
| k-options | A1 | post-hoc | 0.9744 | 1 | 1290 | t -0.03 |
| k-options | Q2-1300 | half-hour | 0.9746 | 1 | 1040 | 0.002 interaction |
| d-leadlag | B2 ES->NQ big moves 10:30-15:00 | effect differs from 0 | 0.977 | 1 | 609 | -3.14 |
| d-leadlag | B3 NQ->ES night lag 1 | effect differs from 0 | 0.9814 | 1 | 80088 | -4.43 |
| d-leadlag | Q3 ES>=4t delay 100ms hold 5s | move before costs differs from 0 | 0.9937 | 1 | 258 | -3.1016 |
| k-ai | A1-fade-first-touch | k-ai-journal-trade | 0.998 | 1 | 591 | -0.20 R, -$14.00 a trade per micro, PF 0.72 |
| d-nqflow | hour 14 / TOUCH | cell | 1 | 1 | 14 | 50.0% continue |

Voided, counted as p = 1:

- k-ai/A2-with-the-break: the p comes from a fill rule that both the lane and the skeptic call wrong on 5-minute bars; the sign flips with the rule
