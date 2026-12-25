# Luck check over the whole study

Tests run: **99** (d-leadlag 44, k-ai 14, k-options 36, k-pros 5). With a p value: 73.
Benjamini-Hochberg at 5% over all 99 (a test without a p counts as p = 1): **3 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs.

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| k-pros | T1b_lowrvol_range | pros-rules | 0.0005 | 0.0248 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | 0.0005 | 0.0248 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| k-options | Q1 | primary | 0.0015 | 0.0495 stands | 1018 | 0.99 % squared error cut |
| d-leadlag | Q3 ES>=2t delay 5s hold 5s | move before costs differs from 0 | 0.01646 | 0.308 | 4279 | -3.2205 |
| d-leadlag | B2 ES->NQ big moves 09:30-10:30 | effect differs from 0 | 0.01769 | 0.308 | 107 | 21.92 |
| d-leadlag | Q3 ES>=2t delay 100ms hold 60s | move before costs differs from 0 | 0.01867 | 0.308 | 4279 | -3.7731 |
| d-leadlag | Q3 ES>=2t delay 1s hold 5s | move before costs differs from 0 | 0.02287 | 0.323 | 4279 | -3.2538 |
| d-leadlag | Q3 ES>=2t delay 5s hold 1s | move before costs differs from 0 | 0.02964 | 0.328 | 4279 | -3.0608 |
| d-leadlag | Q3 ES>=2t delay 1s hold 60s | move before costs differs from 0 | 0.02983 | 0.328 | 4279 | -3.8169 |
| d-leadlag | Q3 ES>=2t delay 5s hold 60s | move before costs differs from 0 | 0.03317 | 0.328 | 4279 | -3.7678 |
| d-leadlag | Q3 ES>=2t delay 1ms hold 60s | move before costs differs from 0 | 0.03693 | 0.332 | 4279 | -3.8038 |
| d-leadlag | Q3 ES>=4t delay 1ms hold 1s | move before costs differs from 0 | 0.05749 | 0.474 | 258 | -2.5628 |
| k-options | R4 | rule | 0.0647 | 0.493 | 699 | $15943 all years; p = larger of placebo side 0.0647 and time 0.005 |
| k-options | Q4 | primary | 0.0722 | 0.511 | 1290 | -8.4 bp per sd |
| d-leadlag | B3 ES->NQ night lag 1 | effect differs from 0 | 0.08146 | 0.538 | 80088 | -3.15 |
| d-leadlag | Q3 ES>=4t delay 5s hold 60s | move before costs differs from 0 | 0.1188 | 0.679 | 258 | -7.055 |
| k-options | Q6 | primary | 0.1229 | 0.679 | 1096 | -6.0 bp per sd |
| d-leadlag | Q3 ES>=4t delay 100ms hold 60s | move before costs differs from 0 | 0.1284 | 0.679 | 258 | -7.9601 |
| d-leadlag | Q3 ES>=4t delay 1s hold 60s | move before costs differs from 0 | 0.1304 | 0.679 | 258 | -7.993 |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.1475 | 0.718 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| k-options | Q3 | primary | 0.156 | 0.718 | 1248 | -8.0 bp per sd |
| d-leadlag | Q4 gap 1s ahead 100ms | forecast on the even half hours | 0.1595 | 0.718 | 262 | -3.0851 |
| d-leadlag | Q3 ES>=2t delay 100ms hold 5s | move before costs differs from 0 | 0.2106 | 0.864 | 4279 | -3.0928 |
| k-options | Q2-1100 | half-hour | 0.221 | 0.864 | 1040 | 0.054 interaction |
| k-options | Q5 | primary | 0.236 | 0.864 | 62 | 20.2 bp |
| k-options | Q2-1000 | half-hour | 0.2398 | 0.864 | 1040 | 0.046 interaction |
| k-options | Q2-1330 | half-hour | 0.243 | 0.864 | 1040 | -0.047 interaction |
| d-leadlag | Q3 ES>=4t delay 1ms hold 5s | move before costs differs from 0 | 0.2444 | 0.864 | 258 | -2.2973 |
| d-leadlag | Q3 ES>=4t delay 5s hold 5s | move before costs differs from 0 | 0.2581 | 0.881 | 258 | -3.8225 |
| d-leadlag | Q3 ES>=2t delay 1ms hold 1s | move before costs differs from 0 | 0.2706 | 0.893 | 4279 | -2.9457 |
| k-options | R5 | rule | 0.2935 | 0.914 | 124 | $1710 all years; p = larger of placebo side 0.2935 and time 0.2537 |
| d-leadlag | Q4 gap 5s ahead 1s | forecast on the even half hours | 0.2954 | 0.914 | 238 | -2.879 |
| k-options | Q2-1200 | half-hour | 0.3057 | 0.917 | 1040 | -0.043 interaction |
| d-leadlag | Q3 ES>=4t delay 1ms hold 60s | move before costs differs from 0 | 0.3383 | 0.963 | 258 | -6.8961 |
| k-options | Q2-1230 | half-hour | 0.3406 | 0.963 | 1040 | -0.053 interaction |
| d-leadlag | Q4 gap 1s ahead 5s | forecast on the even half hours | 0.3538 | 0.973 | 262 | -4.3656 |
| d-leadlag | Q3 ES>=2t delay 1ms hold 5s | move before costs differs from 0 | 0.3728 | 0.997 | 4279 | -3.1471 |
| d-leadlag | B1 NQ next 1 min on (beta*ES - NQ) of the 5m bar just closed | effect differs from 0 | 0.3945 | 1 | 18858 | -0.61 |
| k-options | Q2-1430 | half-hour | 0.396 | 1 | 1040 | -0.049 interaction |
| d-leadlag | B2 NQ->ES big moves 09:30-10:30 | effect differs from 0 | 0.4458 | 1 | 83 | -0.71 |
| k-options | R3 | rule | 0.4577 | 1 | 244 | $680 all years; p = larger of placebo side 0.4577 and time 0.194 |
| d-leadlag | B2 NQ->ES big moves 10:30-15:00 | effect differs from 0 | 0.4696 | 1 | 595 | -3.32 |
| d-leadlag | B1 NQ next 5 min on (beta*ES - NQ) of the 5m bar just closed | effect differs from 0 | 0.4867 | 1 | 18857 | -3.15 |
| k-pros | T2a_midday_eff | pros-rules | 0.4895 | 1 | 16510 | A -0.0032; B -0.0255; worse p of the two |
| d-leadlag | B2 ES->NQ big moves 15:00-16:00 | effect differs from 0 | 0.5127 | 1 | 127 | 3.71 |
| d-leadlag | B2 NQ->ES big moves 15:00-16:00 | effect differs from 0 | 0.5524 | 1 | 136 | -1.38 |
| d-leadlag | B1 NQ next 2 min on (beta*ES - NQ) of the 5m bar just closed | effect differs from 0 | 0.5965 | 1 | 18857 | -0.81 |
| d-leadlag | Q3 ES>=2t delay 1s hold 1s | move before costs differs from 0 | 0.6103 | 1 | 4279 | -2.9576 |
| d-leadlag | POSTHOC NQ own big bar -> NQ next bar 09:30-10:30 | effect differs from 0 | 0.6222 | 1 | 279 | -0.07 |
| k-options | Q2-1400 | half-hour | 0.6835 | 1 | 1040 | -0.024 interaction |
| d-leadlag | Q4 gap 5s ahead 5s | forecast on the even half hours | 0.6949 | 1 | 238 | -3.7466 |
| k-options | Q2 | primary | 0.7278 | 1 | 12480 | 0.0054 interaction |
| d-leadlag | Q4 gap 5s ahead 100ms | forecast on the even half hours | 0.7738 | 1 | 238 | -2.8748 |
| d-leadlag | Q3 ES>=4t delay 100ms hold 1s | move before costs differs from 0 | 0.7748 | 1 | 258 | -3.2876 |
| d-leadlag | Q3 ES>=4t delay 1s hold 1s | move before costs differs from 0 | 0.7945 | 1 | 258 | -2.993 |
| k-options | Q2-1530 | half-hour | 0.7977 | 1 | 1040 | -0.021 interaction |
| d-leadlag | Q3 ES>=2t delay 100ms hold 1s | move before costs differs from 0 | 0.7992 | 1 | 4279 | -2.9471 |
| k-options | Q2-1130 | half-hour | 0.8532 | 1 | 1040 | -0.007 interaction |
| d-leadlag | Q4 gap 1s ahead 60s | forecast on the even half hours | 0.8932 | 1 | 262 | -0.8561 |
| d-leadlag | Q3 ES>=4t delay 1s hold 5s | move before costs differs from 0 | 0.9018 | 1 | 258 | -2.9581 |
| d-leadlag | Q4 gap 5s ahead 60s | forecast on the even half hours | 0.9143 | 1 | 238 | 0.6378 |
| d-leadlag | Q3 ES>=4t delay 5s hold 1s | move before costs differs from 0 | 0.9191 | 1 | 258 | -3.1248 |
| k-pros | T3_paid_U | pros-rules | 0.9295 | 1 | 1288 | A +0.0026; B -0.0606; worse p of the two |
| k-options | R6 | rule | 0.9303 | 1 | 236 | $-9651 all years; p = larger of placebo side 0.9055 and time 0.9303 |
| k-options | Q2-1030 | half-hour | 0.9325 | 1 | 1040 | 0.003 interaction |
| k-options | Q2-1500 | half-hour | 0.9575 | 1 | 1040 | 0.003 interaction |
| d-leadlag | Q4 gap 1s ahead 1s | forecast on the even half hours | 0.958 | 1 | 262 | -2.4172 |
| k-options | A1 | post-hoc | 0.9744 | 1 | 1290 | t -0.03 |
| k-options | Q2-1300 | half-hour | 0.9746 | 1 | 1040 | 0.002 interaction |
| d-leadlag | B2 ES->NQ big moves 10:30-15:00 | effect differs from 0 | 0.977 | 1 | 609 | -3.14 |
| d-leadlag | B3 NQ->ES night lag 1 | effect differs from 0 | 0.9814 | 1 | 80088 | -4.43 |
| d-leadlag | Q3 ES>=4t delay 100ms hold 5s | move before costs differs from 0 | 0.9937 | 1 | 258 | -3.1016 |
| k-ai | A1-fade-first-touch | k-ai-journal-trade | 0.998 | 1 | 591 | -0.20 R, -$14.00 a trade per micro, PF 0.72 |

Voided, counted as p = 1:

- k-ai/A2-with-the-break: the p comes from a fill rule that both the lane and the skeptic call wrong on 5-minute bars; the sign flips with the rule
