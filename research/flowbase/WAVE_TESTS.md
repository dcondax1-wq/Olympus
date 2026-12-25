# Luck check over the whole study

Tests run: **293** (d-fills 108, d-leadlag 80, d-nqflow 50, k-ai 14, k-options 36, k-pros 5). With a p value: 267.
Benjamini-Hochberg at 5% over all 293 (a test without a p counts as p = 1): **54 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs.

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| d-leadlag | d-leadlag-t78 | B3 bars repeat to 2026-10-16 | 0.0002938 | 0.00386 stands | 71994 | B3 ES->NQ night lag 1: net -1.94 USD |
| d-fills | d-fills-T01 | limit-then-market | 0.0005 | 0.00386 stands | 2726 | -1.213 ticks vs market; nq 10 s |
| d-fills | d-fills-T02 | limit-then-market | 0.0005 | 0.00386 stands | 2726 | -1.238 ticks vs market; nq 30 s |
| d-fills | d-fills-T03 | limit-then-market | 0.0005 | 0.00386 stands | 2726 | -1.383 ticks vs market; nq 60 s |
| d-fills | d-fills-T09 | limit-then-market with last bar | 0.0005 | 0.00386 stands | 1348 | -1.772 ticks vs market; nq 60 s |
| d-fills | d-fills-T13 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -0.912 ticks nq size 2 offset 0 10 s |
| d-fills | d-fills-T14 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -0.947 ticks nq size 2 offset 0 30 s |
| d-fills | d-fills-T15 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -1.003 ticks nq size 2 offset 0 60 s |
| d-fills | d-fills-T17 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -0.716 ticks nq size 4 offset 0 10 s |
| d-fills | d-fills-T18 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -0.722 ticks nq size 4 offset 0 30 s |
| d-fills | d-fills-T19 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -0.764 ticks nq size 4 offset 0 60 s |
| d-fills | d-fills-T21 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -0.935 ticks nq size 1 offset 2 10 s |
| d-fills | d-fills-T22 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -1.127 ticks nq size 1 offset 2 30 s |
| d-fills | d-fills-T23 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -1.277 ticks nq size 1 offset 2 60 s |
| d-fills | d-fills-T25 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -0.635 ticks nq size 1 offset 4 10 s |
| d-fills | d-fills-T26 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -0.768 ticks nq size 1 offset 4 30 s |
| d-fills | d-fills-T33 | limit-then-market direction (description) | 0.0005 | 0.00386 stands | 1348 | -1.596 ticks nq diff_with_1m_bar 10 s |
| d-fills | d-fills-T34 | limit-then-market direction (description) | 0.0005 | 0.00386 stands | 1378 | -0.839 ticks nq diff_against 10 s |
| d-fills | d-fills-T35 | limit-then-market direction (description) | 0.0005 | 0.00386 stands | 275 | -1.971 ticks nq diff_with_big_1m_bar 10 s |
| d-fills | d-fills-T36 | limit-then-market direction (description) | 0.0005 | 0.00386 stands | 1378 | -1.002 ticks nq diff_against 60 s |
| d-fills | d-fills-T37 | limit-then-market direction (description) | 0.0005 | 0.00386 stands | 275 | -2.171 ticks nq diff_with_big_1m_bar 60 s |
| d-fills | d-fills-T45 | delay cost in signal direction (description) | 0.0005 | 0.00386 stands | 1363 | 1.212 ticks nq 0.25 s with_last_1m_bar |
| d-fills | d-fills-T46 | delay cost in signal direction (description) | 0.0005 | 0.00386 stands | 275 | 1.607 ticks nq 0.25 s with_last_5m_bar_at_5m_open |
| d-fills | d-fills-T47 | delay cost in signal direction (description) | 0.0005 | 0.00386 stands | 1363 | 1.051 ticks nq 0.75 s with_last_1m_bar |
| d-fills | d-fills-T48 | delay cost in signal direction (description) | 0.0005 | 0.00386 stands | 275 | 1.822 ticks nq 0.75 s with_last_5m_bar_at_5m_open |
| d-fills | d-fills-T49 | delay cost in signal direction (description) | 0.0005 | 0.00386 stands | 1363 | 0.98 ticks nq 2.75 s with_last_1m_bar |
| d-fills | d-fills-T51 | delay cost in signal direction (description) | 0.0005 | 0.00386 stands | 1363 | 0.87 ticks nq 5 s with_last_1m_bar |
| d-fills | d-fills-T71 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -1.085 ticks mnq size 40 offset 0 10 s |
| d-fills | d-fills-T72 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2725 | -1.646 ticks mnq size 40 offset 0 30 s |
| d-fills | d-fills-T73 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -2.01 ticks mnq size 40 offset 0 60 s |
| d-fills | d-fills-T77 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -1.206 ticks mnq size 1 offset 2 60 s |
| d-fills | d-fills-T85 | limit-then-market other size or price (description) | 0.0005 | 0.00386 stands | 2726 | -1.804 ticks mnq size 1 offset 8 60 s |
| d-fills | d-fills-T88 | limit-then-market direction (description) | 0.0005 | 0.00386 stands | 1370 | -0.82 ticks mnq diff_against 10 s |
| d-fills | d-fills-T90 | limit-then-market direction (description) | 0.0005 | 0.00386 stands | 1370 | -1.3 ticks mnq diff_against 60 s |
| d-fills | d-fills-T95 | price after limit fill (description) | 0.0005 | 0.00386 stands | 2707 | -0.739 ticks mnq 1s |
| d-fills | d-fills-T96 | price after limit fill (description) | 0.0005 | 0.00386 stands | 2707 | -0.817 ticks mnq 5s |
| k-pros | T1b_lowrvol_range | pros-rules | 0.0005 | 0.00386 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | 0.0005 | 0.00386 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| d-fills | d-fills-T05 | limit-then-market | 0.001 | 0.00715 stands | 2726 | -0.505 ticks vs market; mnq 10 s |
| d-fills | d-fills-T29 | limit-then-market other size or price (description) | 0.001 | 0.00715 stands | 2726 | -0.389 ticks nq size 1 offset 8 10 s |
| d-fills | d-fills-T41 | price after limit fill (description) | 0.001 | 0.00715 stands | 2669 | -0.348 ticks nq 1s |
| d-leadlag | d-leadlag-t34 | Q3 repeat no overlap | 0.001252 | 0.00873 stands | 3379 | ES 2t delay 5s hold 1s: before costs -0.2425 USD; net -3.1391 USD |
| k-options | Q1 | primary | 0.0015 | 0.0102 stands | 1018 | 0.99 % squared error cut |
| d-leadlag | d-leadlag-t35 | Q3 repeat no overlap | 0.001781 | 0.0119 stands | 1641 | ES 2t delay 5s hold 5s: before costs -0.8083 USD; net -3.6532 USD |
| d-fills | d-fills-T04 | limit-then-market | 0.002 | 0.0127 stands | 2726 | -1.393 ticks vs market; nq 300 s |
| d-fills | d-fills-T06 | limit-then-market | 0.002 | 0.0127 stands | 2726 | -0.693 ticks vs market; mnq 30 s |
| d-fills | d-fills-T07 | limit-then-market | 0.003 | 0.0183 stands | 2726 | -0.766 ticks vs market; mnq 60 s |
| d-fills | d-fills-T27 | limit-then-market other size or price (description) | 0.003 | 0.0183 stands | 2726 | -0.87 ticks nq size 1 offset 4 60 s |
| d-fills | d-fills-T42 | price after limit fill (description) | 0.004 | 0.0239 stands | 2669 | -0.378 ticks nq 5s |
| d-nqflow | level PD / extreme | cell | 0.004672 | 0.0274 stands | 60 | 64.2% continue |
| d-fills | d-fills-T56 | limit-then-market other size or price (description) | 0.007 | 0.0402 stands | 2726 | -0.609 ticks mnq size 2 offset 0 30 s |
| d-fills | d-fills-T24 | limit-then-market other size or price (description) | 0.008 | 0.0442 stands | 2726 | -1.282 ticks nq size 1 offset 2 300 s |
| d-fills | d-fills-T69 | limit-then-market other size or price (description) | 0.008 | 0.0442 stands | 2726 | -1.017 ticks mnq size 20 offset 0 60 s |
| d-fills | d-fills-T76 | limit-then-market other size or price (description) | 0.009 | 0.0488 stands | 2725 | -0.832 ticks mnq size 1 offset 2 30 s |
| d-nqflow | hour 15 / all heavy flow | cell | 0.009758 | 0.0519 | 75 | 34.7% continue |
| d-leadlag | d-leadlag-t37 | Q3 repeat no overlap | 0.009927 | 0.0519 | 231 | ES 4t delay 1ms hold 1s: before costs 1.9037 USD; net -2.019 USD |
| d-leadlag | d-leadlag-t31 | Q3 repeat no overlap | 0.0103 | 0.0529 | 3379 | ES 2t delay 1s hold 1s: before costs -0.1883 USD; net -3.0893 USD |
| d-fills | d-fills-T30 | limit-then-market other size or price (description) | 0.012 | 0.0586 | 2726 | -0.645 ticks nq size 1 offset 8 30 s |
| d-fills | d-fills-T39 | limit-then-market direction (description) | 0.012 | 0.0586 | 1378 | -1.219 ticks nq diff_against 300 s |
| d-fills | d-fills-T65 | limit-then-market other size or price (description) | 0.012 | 0.0586 | 2726 | -0.834 ticks mnq size 10 offset 0 60 s |
| d-fills | d-fills-T50 | delay cost in signal direction (description) | 0.016 | 0.0769 | 275 | 1.298 ticks nq 2.75 s with_last_5m_bar_at_5m_open |
| d-leadlag | d-leadlag-t11 | Q3 ES jump | 0.01646 | 0.0778 | 4279 | ES 2t delay 5s hold 5s: before costs -0.2905 USD; net -3.2205 USD |
| d-leadlag | d-leadlag-t60 | B2 bars | 0.01769 | 0.0823 | 107 | B2 ES->NQ big moves 09:30-10:30: net 21.92 USD |
| d-leadlag | d-leadlag-t06 | Q3 ES jump | 0.01867 | 0.0855 | 4279 | ES 2t delay 100ms hold 60s: before costs -0.853 USD; net -3.7731 USD |
| d-fills | d-fills-T81 | limit-then-market other size or price (description) | 0.02 | 0.0902 | 2726 | -1.063 ticks mnq size 1 offset 4 60 s |
| d-nqflow | hour 12 / extreme | cell | 0.02096 | 0.093 | 50 | 65.0% continue |
| d-leadlag | d-leadlag-t08 | Q3 ES jump | 0.02287 | 0.1 | 4279 | ES 2t delay 1s hold 5s: before costs -0.3277 USD; net -3.2538 USD |
| d-nqflow | hour 10 / extreme | cell | 0.02334 | 0.101 | 111 | 61.3% continue |
| d-fills | d-fills-T68 | limit-then-market other size or price (description) | 0.025 | 0.106 | 2726 | -0.789 ticks mnq size 20 offset 0 30 s |
| d-fills | d-fills-T38 | limit-then-market direction (description) | 0.026 | 0.109 | 1348 | -1.57 ticks nq diff_with_1m_bar 300 s |
| d-fills | d-fills-T97 | price after limit fill (description) | 0.028 | 0.115 | 2706 | -0.595 ticks mnq 30s |
| d-nqflow | hour 12 / BREAK | cell | 0.02826 | 0.115 | 39 | 65.4% continue |
| d-fills | d-fills-T57 | limit-then-market other size or price (description) | 0.029 | 0.116 | 2726 | -0.659 ticks mnq size 2 offset 0 60 s |
| d-leadlag | d-leadlag-t10 | Q3 ES jump | 0.02964 | 0.117 | 4279 | ES 2t delay 5s hold 1s: before costs -0.133 USD; net -3.0608 USD |
| d-leadlag | d-leadlag-t09 | Q3 ES jump | 0.02983 | 0.117 | 4279 | ES 2t delay 1s hold 60s: before costs -0.9025 USD; net -3.8169 USD |
| d-leadlag | d-leadlag-t12 | Q3 ES jump | 0.03317 | 0.128 | 4279 | ES 2t delay 5s hold 60s: before costs -0.853 USD; net -3.7678 USD |
| d-fills | d-fills-T84 | limit-then-market other size or price (description) | 0.034 | 0.129 | 2725 | -0.94 ticks mnq size 1 offset 8 30 s |
| d-leadlag | d-leadlag-t32 | Q3 repeat no overlap | 0.03451 | 0.13 | 1641 | ES 2t delay 1s hold 5s: before costs -0.4605 USD; net -3.2982 USD |
| d-leadlag | d-leadlag-t03 | Q3 ES jump | 0.03693 | 0.137 | 4279 | ES 2t delay 1ms hold 60s: before costs -0.7993 USD; net -3.8038 USD |
| d-fills | d-fills-T55 | limit-then-market other size or price (description) | 0.04 | 0.145 | 2726 | -0.361 ticks mnq size 2 offset 0 10 s |
| d-fills | d-fills-T108 | delay cost in signal direction (description) | 0.04 | 0.145 | 275 | 5.945 ticks mnq 15 s with_last_5m_bar_at_5m_open |
| d-fills | d-fills-T16 | limit-then-market other size or price (description) | 0.042 | 0.15 | 2726 | -0.875 ticks nq size 2 offset 0 300 s |
| d-fills | d-fills-T40 | limit-then-market direction (description) | 0.043 | 0.152 | 275 | -1.76 ticks nq diff_with_big_1m_bar 300 s |
| d-nqflow | hour 09:30 / TOUCH | cell | 0.04688 | 0.162 | 18 | 27.8% continue |
| d-fills | d-fills-T101 | delay cost in signal direction (description) | 0.047 | 0.162 | 1371 | 0.387 ticks mnq 0.75 s with_last_1m_bar |
| d-fills | d-fills-T31 | limit-then-market other size or price (description) | 0.05 | 0.17 | 2726 | -0.74 ticks nq size 1 offset 8 60 s |
| d-fills | d-fills-T74 | limit-then-market other size or price (description) | 0.053 | 0.178 | 2726 | -1.51 ticks mnq size 40 offset 0 300 s |
| d-nqflow | hour 10 / TOUCH | cell | 0.05478 | 0.181 | 30 | 66.7% continue |
| d-fills | d-fills-T93 | limit-then-market direction (description) | 0.055 | 0.181 | 1370 | -1.117 ticks mnq diff_against 300 s |
| d-leadlag | d-leadlag-t13 | Q3 ES jump | 0.05749 | 0.187 | 258 | ES 4t delay 1ms hold 1s: before costs 1.344 USD; net -2.5628 USD |
| d-fills | d-fills-T75 | limit-then-market other size or price (description) | 0.06 | 0.193 | 2726 | -0.497 ticks mnq size 1 offset 2 10 s |
| d-fills | d-fills-T107 | delay cost in signal direction (description) | 0.064 | 0.204 | 1371 | 1.565 ticks mnq 15 s with_last_1m_bar |
| k-options | R4 | rule | 0.0647 | 0.204 | 699 | $15943 all years; p = larger of placebo side 0.0647 and time 0.005 |
| k-options | Q4 | primary | 0.0722 | 0.225 | 1290 | -8.4 bp per sd |
| d-leadlag | d-leadlag-t66 | B3 bars | 0.08146 | 0.25 | 80088 | B3 ES->NQ night lag 1: net -3.15 USD |
| d-fills | d-fills-T64 | limit-then-market other size or price (description) | 0.082 | 0.25 | 2726 | -0.548 ticks mnq size 10 offset 0 30 s |
| d-fills | d-fills-T61 | limit-then-market other size or price (description) | 0.088 | 0.266 | 2726 | -0.545 ticks mnq size 5 offset 0 60 s |
| d-nqflow | place FAR | cell | 0.08933 | 0.266 | 696 | 46.0% continue |
| d-nqflow | hour 10 / BREAK | cell | 0.08985 | 0.266 | 81 | 59.3% continue |
| d-fills | d-fills-T99 | delay cost in signal direction (description) | 0.095 | 0.278 | 1371 | 0.264 ticks mnq 0.25 s with_last_1m_bar |
| d-nqflow | hour 12 / all heavy flow | cell | 0.09823 | 0.285 | 276 | 45.1% continue |
| d-fills | d-fills-T20 | limit-then-market other size or price (description) | 0.105 | 0.301 | 2726 | -0.73 ticks nq size 4 offset 0 300 s |
| d-nqflow | P6 at an extreme minus elsewhere | primary | 0.1059 | 0.301 | 409 | 6.3 points |
| d-nqflow | gamma high / extreme | cell | 0.1106 | 0.312 | 186 | 57.8% continue |
| d-leadlag | d-leadlag-t24 | Q3 ES jump | 0.1188 | 0.332 | 258 | ES 4t delay 5s hold 60s: before costs -4.0426 USD; net -7.055 USD |
| k-options | Q6 | primary | 0.1229 | 0.337 | 1096 | -6.0 bp per sd |
| d-fills | d-fills-T67 | limit-then-market other size or price (description) | 0.123 | 0.337 | 2726 | -0.412 ticks mnq size 20 offset 0 10 s |
| d-nqflow | hour 14 / BREAK | cell | 0.1246 | 0.337 | 31 | 37.1% continue |
| d-nqflow | hour 15 / extreme | cell | 0.1253 | 0.337 | 17 | 29.4% continue |
| d-leadlag | d-leadlag-t18 | Q3 ES jump | 0.1284 | 0.342 | 258 | ES 4t delay 100ms hold 60s: before costs -4.8973 USD; net -7.9601 USD |
| d-leadlag | d-leadlag-t21 | Q3 ES jump | 0.1304 | 0.343 | 258 | ES 4t delay 1s hold 60s: before costs -4.9399 USD; net -7.993 USD |
| d-fills | d-fills-T103 | delay cost in signal direction (description) | 0.131 | 0.343 | 1371 | 0.557 ticks mnq 2.75 s with_last_1m_bar |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.1475 | 0.382 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| k-options | Q3 | primary | 0.156 | 0.401 | 1248 | -8.0 bp per sd |
| d-leadlag | d-leadlag-t49 | Q4 gap | 0.1595 | 0.406 | 262 | gap 1s ahead 100ms: net -3.0851 USD |
| d-nqflow | L1 strong bar at an extreme, all years | long | 0.1653 | 0.418 | 8526 | 50.8% continue |
| d-nqflow | hour 15 / BREAK | cell | 0.171 | 0.428 | 13 | 30.8% continue |
| d-nqflow | day so far BALANCED / extreme | cell | 0.1748 | 0.434 | 172 | 56.1% continue |
| d-fills | d-fills-T80 | limit-then-market other size or price (description) | 0.191 | 0.465 | 2725 | -0.516 ticks mnq size 1 offset 4 30 s |
| d-fills | d-fills-T08 | limit-then-market | 0.192 | 0.465 | 2726 | -0.71 ticks vs market; mnq 300 s |
| d-fills | d-fills-T60 | limit-then-market other size or price (description) | 0.193 | 0.465 | 2726 | -0.368 ticks mnq size 5 offset 0 30 s |
| d-leadlag | d-leadlag-t74 | B2 bars repeat to 2026-10-16 | 0.1953 | 0.465 | 105 | B2 ES->NQ big moves 15:00-16:00: net 8.69 USD |
| d-leadlag | d-leadlag-t77 | B2 bars repeat to 2026-10-16 | 0.196 | 0.465 | 119 | B2 NQ->ES big moves 15:00-16:00: net 1.28 USD |
| d-leadlag | d-leadlag-t72 | B2 bars repeat to 2026-10-16 | 0.1995 | 0.465 | 86 | B2 ES->NQ big moves 09:30-10:30: net 11.09 USD |
| d-fills | d-fills-T28 | limit-then-market other size or price (description) | 0.2 | 0.465 | 2726 | -0.672 ticks nq size 1 offset 4 300 s |
| d-fills | d-fills-T63 | limit-then-market other size or price (description) | 0.2 | 0.465 | 2726 | -0.287 ticks mnq size 10 offset 0 10 s |
| d-leadlag | d-leadlag-t05 | Q3 ES jump | 0.2106 | 0.486 | 4279 | ES 2t delay 100ms hold 5s: before costs -0.1637 USD; net -3.0928 USD |
| k-options | Q2-1100 | half-hour | 0.221 | 0.506 | 1040 | 0.054 interaction |
| d-leadlag | d-leadlag-t48 | Q3 repeat no overlap | 0.2241 | 0.509 | 76 | ES 4t delay 5s hold 60s: before costs -6.5132 USD; net -9.3934 USD |
| d-nqflow | hour 14 / extreme | cell | 0.2336 | 0.526 | 45 | 41.1% continue |
| k-options | Q5 | primary | 0.236 | 0.528 | 62 | 20.2 bp |
| k-options | Q2-1000 | half-hour | 0.2398 | 0.53 | 1040 | 0.046 interaction |
| d-leadlag | d-leadlag-t79 | B3 bars repeat to 2026-10-16 | 0.2407 | 0.53 | 71994 | B3 NQ->ES night lag 1: net -4.77 USD |
| k-options | Q2-1330 | half-hour | 0.243 | 0.53 | 1040 | -0.047 interaction |
| d-leadlag | d-leadlag-t14 | Q3 ES jump | 0.2444 | 0.53 | 258 | ES 4t delay 1ms hold 5s: before costs 1.5678 USD; net -2.2973 USD |
| d-nqflow | place BREAK | cell | 0.2504 | 0.538 | 307 | 53.9% continue |
| d-nqflow | hour 09:30 / BREAK | cell | 0.2519 | 0.538 | 67 | 58.2% continue |
| d-nqflow | place NEAR | cell | 0.2536 | 0.538 | 163 | 45.4% continue |
| d-nqflow | hour 13 / BREAK | cell | 0.2557 | 0.539 | 33 | 60.6% continue |
| d-leadlag | d-leadlag-t23 | Q3 ES jump | 0.2581 | 0.54 | 258 | ES 4t delay 5s hold 5s: before costs -0.7364 USD; net -3.8225 USD |
| d-nqflow | hour 10 / all heavy flow | cell | 0.2634 | 0.547 | 305 | 53.4% continue |
| d-leadlag | d-leadlag-t01 | Q3 ES jump | 0.2706 | 0.558 | 4279 | ES 2t delay 1ms hold 1s: before costs 0.0708 USD; net -2.9457 USD |
| d-nqflow | P1 heavy flow into an extreme | primary | 0.2747 | 0.562 | 409 | 53.4% continue |
| d-fills | d-fills-T86 | limit-then-market other size or price (description) | 0.276 | 0.562 | 2726 | -1.035 ticks mnq size 1 offset 8 300 s |
| d-nqflow | hour 11 / BREAK | cell | 0.2932 | 0.585 | 43 | 40.7% continue |
| k-options | R5 | rule | 0.2935 | 0.585 | 124 | $1710 all years; p = larger of placebo side 0.2935 and time 0.2537 |
| d-nqflow | day range high / extreme | cell | 0.2949 | 0.585 | 222 | 54.5% continue |
| d-leadlag | d-leadlag-t54 | Q4 gap | 0.2954 | 0.585 | 238 | gap 5s ahead 1s: net -2.879 USD |
| k-options | Q2-1200 | half-hour | 0.3057 | 0.601 | 1040 | -0.043 interaction |
| d-fills | d-fills-T52 | delay cost in signal direction (description) | 0.335 | 0.648 | 275 | 0.749 ticks nq 5 s with_last_5m_bar_at_5m_open |
| d-nqflow | hour 13 / extreme | cell | 0.3363 | 0.648 | 39 | 59.0% continue |
| d-nqflow | hour 12 / TOUCH | cell | 0.3367 | 0.648 | 11 | 63.6% continue |
| d-leadlag | d-leadlag-t15 | Q3 ES jump | 0.3383 | 0.648 | 258 | ES 4t delay 1ms hold 60s: before costs -3.0843 USD; net -6.8961 USD |
| k-options | Q2-1230 | half-hour | 0.3406 | 0.648 | 1040 | -0.053 interaction |
| d-leadlag | d-leadlag-t25 | Q3 repeat no overlap | 0.3506 | 0.663 | 3379 | ES 2t delay 1ms hold 1s: before costs 0.0699 USD; net -2.9241 USD |
| d-leadlag | d-leadlag-t51 | Q4 gap | 0.3538 | 0.665 | 262 | gap 1s ahead 5s: net -4.3656 USD |
| d-leadlag | d-leadlag-t76 | B2 bars repeat to 2026-10-16 | 0.369 | 0.689 | 507 | B2 NQ->ES big moves 10:30-15:00: net -2.92 USD |
| d-leadlag | d-leadlag-t02 | Q3 ES jump | 0.3728 | 0.691 | 4279 | ES 2t delay 1ms hold 5s: before costs -0.1294 USD; net -3.1471 USD |
| d-nqflow | VIX high / extreme | cell | 0.3888 | 0.716 | 131 | 54.2% continue |
| d-leadlag | d-leadlag-t57 | B1 bars | 0.3945 | 0.721 | 18858 | B1 NQ next 1 min on (beta*ES - NQ) of the 5m bar just closed: net -0.61 USD |
| k-options | Q2-1430 | half-hour | 0.396 | 0.721 | 1040 | -0.049 interaction |
| d-leadlag | d-leadlag-t28 | Q3 repeat no overlap | 0.4079 | 0.738 | 3379 | ES 2t delay 100ms hold 1s: before costs -0.0685 USD; net -2.9707 USD |
| d-fills | d-fills-T70 | limit-then-market other size or price (description) | 0.414 | 0.74 | 2726 | -0.544 ticks mnq size 20 offset 0 300 s |
| d-nqflow | P3 buying at highs | primary | 0.4144 | 0.74 | 208 | 53.8% continue |
| d-fills | d-fills-T78 | limit-then-market other size or price (description) | 0.421 | 0.748 | 2726 | -0.561 ticks mnq size 1 offset 2 300 s |
| d-leadlag | d-leadlag-t29 | Q3 repeat no overlap | 0.4312 | 0.758 | 1641 | ES 2t delay 100ms hold 5s: before costs -0.2246 USD; net -3.0639 USD |
| d-leadlag | d-leadlag-t42 | Q3 repeat no overlap | 0.4322 | 0.758 | 76 | ES 4t delay 100ms hold 60s: before costs -5.6382 USD; net -8.5513 USD |
| d-fills | d-fills-T83 | limit-then-market other size or price (description) | 0.435 | 0.759 | 2726 | -0.209 ticks mnq size 1 offset 8 10 s |
| d-leadlag | d-leadlag-t45 | Q3 repeat no overlap | 0.4378 | 0.759 | 76 | ES 4t delay 1s hold 60s: before costs -5.5461 USD; net -8.4592 USD |
| d-leadlag | d-leadlag-t63 | B2 bars | 0.4458 | 0.761 | 83 | B2 NQ->ES big moves 09:30-10:30: net -0.71 USD |
| d-nqflow | hour 11 / extreme | cell | 0.4459 | 0.761 | 62 | 44.4% continue |
| d-nqflow | VIX low / extreme | cell | 0.4466 | 0.761 | 278 | 53.1% continue |
| d-leadlag | d-leadlag-t41 | Q3 repeat no overlap | 0.4515 | 0.761 | 171 | ES 4t delay 100ms hold 5s: before costs -1.2675 USD; net -4.3386 USD |
| d-nqflow | hour 14 / all heavy flow | cell | 0.456 | 0.761 | 252 | 47.4% continue |
| k-options | R3 | rule | 0.4577 | 0.761 | 244 | $680 all years; p = larger of placebo side 0.4577 and time 0.194 |
| d-fills | d-fills-T59 | limit-then-market other size or price (description) | 0.458 | 0.761 | 2726 | -0.154 ticks mnq size 5 offset 0 10 s |
| d-nqflow | level DAY / extreme | cell | 0.4598 | 0.761 | 261 | 52.9% continue |
| d-nqflow | P4 selling at lows | primary | 0.4685 | 0.769 | 201 | 53.0% continue |
| d-leadlag | d-leadlag-t64 | B2 bars | 0.4696 | 0.769 | 595 | B2 NQ->ES big moves 10:30-15:00: net -3.32 USD |
| d-leadlag | d-leadlag-t38 | Q3 repeat no overlap | 0.4743 | 0.772 | 171 | ES 4t delay 1ms hold 5s: before costs 1.2266 USD; net -2.5959 USD |
| d-leadlag | d-leadlag-t59 | B1 bars | 0.4867 | 0.788 | 18857 | B1 NQ next 5 min on (beta*ES - NQ) of the 5m bar just closed: net -3.15 USD |
| k-pros | T2a_midday_eff | pros-rules | 0.4895 | 0.788 | 16510 | A -0.0032; B -0.0255; worse p of the two |
| d-fills | d-fills-T54 | delay cost in signal direction (description) | 0.495 | 0.79 | 275 | 0.822 ticks nq 15 s with_last_5m_bar_at_5m_open |
| d-fills | d-fills-T100 | delay cost in signal direction (description) | 0.496 | 0.79 | 275 | 0.298 ticks mnq 0.25 s with_last_5m_bar_at_5m_open |
| d-nqflow | P2 heavy minus light flow, same places | primary | 0.5057 | 0.799 | 409 | 2.3 points |
| d-fills | d-fills-T87 | limit-then-market direction (description) | 0.507 | 0.799 | 1356 | -0.187 ticks mnq diff_with_1m_bar 10 s |
| d-leadlag | d-leadlag-t62 | B2 bars | 0.5127 | 0.803 | 127 | B2 ES->NQ big moves 15:00-16:00: net 3.71 USD |
| d-fills | d-fills-T58 | limit-then-market other size or price (description) | 0.545 | 0.849 | 2726 | -0.369 ticks mnq size 2 offset 0 300 s |
| d-leadlag | d-leadlag-t65 | B2 bars | 0.5524 | 0.856 | 136 | B2 NQ->ES big moves 15:00-16:00: net -1.38 USD |
| d-leadlag | d-leadlag-t43 | Q3 repeat no overlap | 0.5701 | 0.879 | 231 | ES 4t delay 1s hold 1s: before costs 0.4773 USD; net -2.5991 USD |
| d-leadlag | d-leadlag-t27 | Q3 repeat no overlap | 0.5735 | 0.88 | 306 | ES 2t delay 1ms hold 60s: before costs 1.2247 USD; net -1.6108 USD |
| d-fills | d-fills-T105 | delay cost in signal direction (description) | 0.58 | 0.881 | 1371 | 0.276 ticks mnq 5 s with_last_1m_bar |
| d-leadlag | d-leadlag-t73 | B2 bars repeat to 2026-10-16 | 0.5806 | 0.881 | 509 | B2 ES->NQ big moves 10:30-15:00: net -1.36 USD |
| d-fills | d-fills-T66 | limit-then-market other size or price (description) | 0.583 | 0.881 | 2726 | -0.327 ticks mnq size 10 offset 0 300 s |
| d-fills | d-fills-T11 | price after limit fill | 0.591 | 0.886 | 2669 | -0.196 ticks mid vs fill; nq 60 s |
| d-leadlag | d-leadlag-t33 | Q3 repeat no overlap | 0.5925 | 0.886 | 306 | ES 2t delay 1s hold 60s: before costs 0.9714 USD; net -1.8265 USD |
| d-leadlag | d-leadlag-t58 | B1 bars | 0.5965 | 0.887 | 18857 | B1 NQ next 2 min on (beta*ES - NQ) of the 5m bar just closed: net -0.81 USD |
| d-nqflow | day range low / extreme | cell | 0.605 | 0.888 | 187 | 52.1% continue |
| d-leadlag | d-leadlag-t36 | Q3 repeat no overlap | 0.6064 | 0.888 | 306 | ES 2t delay 5s hold 60s: before costs 1.3276 USD; net -1.4654 USD |
| d-leadlag | d-leadlag-t07 | Q3 ES jump | 0.6103 | 0.888 | 4279 | ES 2t delay 1s hold 1s: before costs -0.0287 USD; net -2.9576 USD |

Voided, counted as p = 1:

- k-ai/A2-with-the-break: the p comes from a fill rule that both the lane and the skeptic call wrong on 5-minute bars; the sign flips with the rule
