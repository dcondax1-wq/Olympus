# Luck check over the whole study

Tests run: **99** (d-leadlag 44, k-ai 14, k-options 36, k-pros 5). With a p value: 29.
Benjamini-Hochberg at 5% over all 99 (a test without a p counts as p = 1): **3 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs.

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| k-pros | T1b_lowrvol_range | pros-rules | 0.0005 | 0.0248 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | 0.0005 | 0.0248 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| k-options | Q1 | primary | 0.0015 | 0.0495 stands | 1018 | 0.99 % squared error cut |
| k-options | R4 | rule | 0.0647 | 1 | 699 | $15943 all years; p = larger of placebo side 0.0647 and time 0.005 |
| k-options | Q4 | primary | 0.0722 | 1 | 1290 | -8.4 bp per sd |
| k-options | Q6 | primary | 0.1229 | 1 | 1096 | -6.0 bp per sd |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.1475 | 1 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| k-options | Q3 | primary | 0.156 | 1 | 1248 | -8.0 bp per sd |
| k-options | Q2-1100 | half-hour | 0.221 | 1 | 1040 | 0.054 interaction |
| k-options | Q5 | primary | 0.236 | 1 | 62 | 20.2 bp |
| k-options | Q2-1000 | half-hour | 0.2398 | 1 | 1040 | 0.046 interaction |
| k-options | Q2-1330 | half-hour | 0.243 | 1 | 1040 | -0.047 interaction |
| k-options | R5 | rule | 0.2935 | 1 | 124 | $1710 all years; p = larger of placebo side 0.2935 and time 0.2537 |
| k-options | Q2-1200 | half-hour | 0.3057 | 1 | 1040 | -0.043 interaction |
| k-options | Q2-1230 | half-hour | 0.3406 | 1 | 1040 | -0.053 interaction |
| k-options | Q2-1430 | half-hour | 0.396 | 1 | 1040 | -0.049 interaction |
| k-options | R3 | rule | 0.4577 | 1 | 244 | $680 all years; p = larger of placebo side 0.4577 and time 0.194 |
| k-pros | T2a_midday_eff | pros-rules | 0.4895 | 1 | 16510 | A -0.0032; B -0.0255; worse p of the two |
| k-options | Q2-1400 | half-hour | 0.6835 | 1 | 1040 | -0.024 interaction |
| k-options | Q2 | primary | 0.7278 | 1 | 12480 | 0.0054 interaction |
| k-options | Q2-1530 | half-hour | 0.7977 | 1 | 1040 | -0.021 interaction |
| k-options | Q2-1130 | half-hour | 0.8532 | 1 | 1040 | -0.007 interaction |
| k-pros | T3_paid_U | pros-rules | 0.9295 | 1 | 1288 | A +0.0026; B -0.0606; worse p of the two |
| k-options | R6 | rule | 0.9303 | 1 | 236 | $-9651 all years; p = larger of placebo side 0.9055 and time 0.9303 |
| k-options | Q2-1030 | half-hour | 0.9325 | 1 | 1040 | 0.003 interaction |
| k-options | Q2-1500 | half-hour | 0.9575 | 1 | 1040 | 0.003 interaction |
| k-options | A1 | post-hoc | 0.9744 | 1 | 1290 | t -0.03 |
| k-options | Q2-1300 | half-hour | 0.9746 | 1 | 1040 | 0.002 interaction |
| k-ai | A1-fade-first-touch | k-ai-journal-trade | 0.998 | 1 | 591 | -0.20 R, -$14.00 a trade per micro, PF 0.72 |

Voided, counted as p = 1:

- k-ai/A2-with-the-break: the p comes from a fill rule that both the lane and the skeptic call wrong on 5-minute bars; the sign flips with the rule
