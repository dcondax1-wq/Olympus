# Luck check over the whole study

Tests run: **19** (k-ai 14, k-pros 5). With a p value: 6.
Benjamini-Hochberg at 5% over all 19 (a test without a p counts as p = 1): **2 stand**.

A test that stands is a real pattern in its own market, not an NQ edge after costs.

| lane | test | family | raw p | corrected | n | effect |
|---|---|---|---|---|---|---|
| k-pros | T1b_lowrvol_range | pros-rules | 0.0005 | 0.00475 stands | 13970 | A -0.0924; B -0.0967; worse p of the two |
| k-pros | T2b_midday_range | pros-rules | 0.0005 | 0.00475 stands | 16510 | A -0.0876; B -0.1164; worse p of the two |
| k-pros | T1a_lowrvol_eff | pros-rules | 0.1475 | 0.934 | 13970 | A -0.0133; B -0.0137; worse p of the two |
| k-pros | T2a_midday_eff | pros-rules | 0.4895 | 1 | 16510 | A -0.0032; B -0.0255; worse p of the two |
| k-pros | T3_paid_U | pros-rules | 0.9295 | 1 | 1288 | A +0.0026; B -0.0606; worse p of the two |
| k-ai | A1-fade-first-touch | k-ai-journal-trade | 0.998 | 1 | 591 | -0.20 R, -$14.00 a trade per micro, PF 0.72 |

Voided, counted as p = 1:

- k-ai/A2-with-the-break: the p comes from a fill rule that both the lane and the skeptic call wrong on 5-minute bars; the sign flips with the rule
