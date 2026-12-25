# m-crypto, the long lab: does order flow have a real mechanism? (2026-12-25)

**In plain words.** We ran the frozen order flow rules on almost seven years of Bitcoin and Ether futures trades, where every trade says who was the aggressor.
Four of them (S10 follow big trades, D04 big against small lots, D08 one-sided price shock, D03 toxic flow) made a little money at NQ-sized costs. But when we ran
the same setups WITHOUT the order flow condition, they did about as well: **none of the six best rules shows that knowing who buys and who sells adds anything**
to price and volume. All seven rules that fade the flow (absorption, divergence, exhaustion, trapped traders) lost money. D08 has lost after costs in the main session in both 2025 and 2026.
**In $:** no reason to pay for, build or fund an order flow rule because of this. And one NQ tick year is too short to prove one: if an effect were as small as
here, a single rule has at most about a 1 in 4 chance of showing it in a year. **My pick for the NQ year: none.** The 23 stay frozen and run as planned, with no head start.

METHOD ONLY: crypto numbers, never an NQ result, no suggestion to trade crypto. At Binance's real taker fee (0.05% a side) every rule loses money (column below).

## Ranking of the 23
Main session = 09:30-16:00 New York, both coins together. R = the amount risked. "Without flow" = same price / volume setup, flow condition false. P = rough stand-in, NOT the rule
(S07-S09 as written need 5-10 book levels: **not run**). S06 and S08P / S09P only have quotes for 2023-05-16 to 2024-03-30, S07P 2023-26.

| rank | rule | family | trades US / all | R before | R after NQ-sized costs | R after real Binance fees | PF after | side p | flow against the same setup without flow, all sessions (95% range, p) | main session 2025-26: R before / after (trades) | class |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | S10 BLK follow the big trades | LARGE | 2663 / 7973 | +0.112 | +0.087 | -0.12 | 1.15 | 0.0002 | -0.030 (-0.076 to +0.015, 0.905) | +0.071 / +0.047 (751) | REAL and PAYS |
| 2 | D04 SMD big lots vs small lots, follow the big | LARGE | 535 / 1195 | +0.215 | +0.122 | -0.76 | 1.21 | 0.0002 | +0.040 (-0.048 to +0.129, 0.186) | +0.115 / +0.046 (182) | REAL and PAYS |
| 3 | D08 INF one-sided-flow shock continues | CONFIRM | 1348 / 5024 | +0.104 | +0.085 | -0.08 | 1.16 | 0.0180 | +0.035 (-0.010 to +0.080, 0.065) | -0.050 / -0.066 (384) | REAL and PAYS |
| 4 | D03 VPIN toxic informed flow continues | TOXIC | 1654 / 4643 | +0.121 | +0.063 | -0.62 | 1.11 | 0.0002 | +0.022 (-0.031 to +0.075, 0.211) | +0.137 / +0.077 (479) | REAL |
| 5 | S05 CVDC CVD confirms the breakout | CONFIRM | 2360 / 7366 | +0.070 | +0.044 | -0.17 | 1.07 | 0.0010 | +0.031 (-0.011 to +0.073, 0.077) | +0.071 / +0.048 (665) | WEAK + |
| 6 | D09 POCM pullback to a migrating developing POC | VALUE | 1567 / 5129 | +0.084 | +0.030 | -0.46 | 1.05 | 0.0482 | -0.024 (-0.076 to +0.027, 0.824) | +0.138 / +0.078 (416) | WEAK + |
| 7 | S03 STK stacked imbalances 3x300% continuation | CONFIRM | 3429 / 10179 | +0.119 | +0.065 | -0.41 | 1.1 | 0.0014 | not tested | +0.104 / +0.059 (989) | WEAK + |
| 8 | D11 PBS P/b profile bar at a 60-min extreme | EXHAUSTION | 3032 / 9148 | +0.010 | -0.118 | -1.57 | 0.83 | 0.2124 | not tested | +0.000 / -0.121 (889) | NOISE |
| 9 | S04 EXH exhaustion print / finished auction | EXHAUSTION | 3023 / 9015 | -0.009 | -0.102 | -1.19 | 0.85 | 0.2569 | not tested | +0.034 / -0.050 (876) | NOISE |
| 10 | S01 DIV CVD divergence at a new session high/low | DIVERGENCE | 2448 / 7375 | -0.088 | -0.243 | -2.53 | 0.67 | 0.2102 | not tested | -0.143 / -0.287 (732) | NOISE |
| 11 | D06 META metaorder persistence | CONFIRM | 3282 / 9864 | +0.073 | +0.044 | -0.23 | 1.07 | 0.0606 | not tested | +0.070 / +0.043 (965) | NOISE |
| 12 | D10 INT trade-intensity burst | CONFIRM | 2985 / 9182 | -0.002 | -0.025 | -0.23 | 0.92 | 0.6201 | not tested | -0.054 / -0.073 (813) | NOISE |
| 13 | D05 IMOMF intraday momentum confirmed by flow | CONFIRM | 1700 / 5550 | +0.069 | -0.009 | -0.74 | 0.98 | 0.1802 | not tested | +0.088 / -0.015 (474) | NOISE |
| 14 | D01 OIR 30-min order-imbalance continuation | OFI | 1499 / 4626 | +0.001 | -0.036 | -0.39 | 0.94 | 0.3047 | not tested | -0.055 / -0.093 (387) | NOISE |
| 15 | S08P PULL offers pulled at a breakout (DOM) | BOOK | 383 / 1132 | +0.175 | +0.134 | -0.32 | 1.22 | 0.0404 | not tested | no data | NOISE |
| 16 | S06 OFI order-flow imbalance burst (book) | OFI | 437 / 1233 | -0.054 | -0.095 | -0.64 | 0.74 | 0.9314 | not tested | no data | NOISE |
| 17 | S07P BKI 5-level book imbalance before a move | BOOK | 898 / 2267 | -0.022 | -0.085 | -0.74 | 0.88 | 0.9016 | not tested | +0.108 / +0.034 (434) | NOISE |
| 18 | D02 IMPR impact-residual absorption | ABSORPTION | 704 / 2540 | -0.053 | -0.116 | -0.99 | 0.83 | 0.7530 | not tested | -0.048 / -0.112 (199) | NOISE |
| 19 | D07 LIQ balanced-flow shock fades | FADE | 218 / 559 | -0.141 | -0.243 | -1.92 | 0.69 | 0.9366 | not tested | -0.179 / -0.272 (53) | NOISE |
| 20 | S02 ABS absorption at the session extreme | ABSORPTION | 2333 / 7499 | +0.009 | -0.057 | -0.69 | 0.91 | 0.8310 | not tested | -0.022 / -0.086 (635) | NOISE |
| 21 | S09P WALL big resting order holds (iceberg/wall) | BOOK | 131 / 321 | -0.034 | -0.128 | -1.66 | 0.81 | 0.7169 | not tested | no data | NOISE (too few) |
| 22 | D12 ESL ES flow leads NQ | OFI | 1490 / 4298 | -0.066 | -0.162 | -1.13 | 0.75 | 0.9940 | not tested | -0.068 / -0.155 (472) | NOISE |
| 23 | S11 IBOF failed IB break with trapped aggressors | TRAPPED | 1142 / 3604 | -0.059 | -0.107 | -0.59 | 0.85 | 0.9722 | not tested | -0.094 / -0.141 (316) | NOISE |

Pick rule: class REAL or better AND flow beats the same setup without flow. Nothing qualifies. This line was written after the first table was seen, so it is not blind (PREREG addendum D and E).
The order says little: m-futures' ranking on China futures differs. PF after costs there, index / commodities: S10 0.66 / 0.86, D04 0.54 / 0.72, D08 1.38 (only 5 trades) / 1.01.
S08P looks good (+0.18 R) but its raw p is 0.04 on 383 trades, it does not repeat in the other sessions, and it is not the real rule.

## The test that decided it: with flow against without flow
| rule | trades: with flow / same setup without | R before: with / without | A: flow adds (95% range), p | B: after price twins (95% range), p | A in US / EU + ASIA | flow adds? |
|---|---|---|---|---|---|---|
| S10 | 7973 / 4359 | +0.071 / +0.101 | -0.030 (-0.076 to +0.015), 0.9053 | -0.089 (-0.139 to -0.039), 0.9998 | -0.007 (p 0.568) / -0.042 (p 0.930) | not shown |
| D08 | 5024 / 5214 | +0.076 / +0.041 | +0.035 (-0.010 to +0.080), 0.0649 | +0.038 (-0.012 to +0.088), 0.0681 | +0.092 (p 0.013) / +0.010 (p 0.362) | not shown |
| S05 | 7366 / 6825 | +0.067 / +0.036 | +0.031 (-0.011 to +0.073), 0.0766 | +0.014 (-0.032 to +0.060), 0.2746 | -0.011 (p 0.615) / +0.051 (p 0.028) | not shown |
| D09 | 5129 / 4334 | +0.090 / +0.114 | -0.024 (-0.076 to +0.027), 0.8242 | -0.017 (-0.074 to +0.041), 0.7151 | -0.041 (p 0.807) / -0.017 (p 0.708) | not shown |
| D04 | 1195 / 8986 | +0.115 / +0.075 | +0.040 (-0.048 to +0.129), 0.1864 | +0.094 (-0.001 to +0.190), 0.0263 | +0.110 (p 0.059) / -0.025 (p 0.664) | not shown |
| D03 | 4643 / 4920 | +0.095 / +0.073 | +0.022 (-0.031 to +0.075), 0.2111 | +0.034 (-0.023 to +0.090), 0.1219 | +0.034 (p 0.236) / +0.015 (p 0.324) | not shown |

One calendar day counts as one unit, both coins and all sessions together. Closest: D08, better in the US session (p 0.013) but not in the other two sessions, p 0.065 overall. "Not shown" is not
"proven zero": the ranges still allow up to about 0.08 R for D08, S05 and D03, and 0.13 R for D04 (few trades).

An earlier control (nearest price look-alikes, `tables_control.md`) had said flow adds +0.05 to +0.11 R. **That was wrong.** Lane z-skeptic showed it gives a positive answer even to rules that never look
at flow, because look-alikes of an extreme minute are less extreme. My own calibration used random signals and missed it.

## Why does going with the move win at all, when short moves reverse?
The gain comes late. After S10 the average drift in the main session is not distinguishable from zero at 5 minutes (+1 scaled point, t 0.8), +6 at 15 minutes (t 2.8) and +16 at 60 minutes (t 4.2). The trades
run to a 2R target, a stop or 15:55, so they hold long enough to get it; a study of the next few minutes will not. The same setup without flow makes as much per trade, which fits m-learn's finding that flow adds almost nothing over price.

## Year by year
Per year, US session, both coins: PF after costs / mean R before / mean R after / side p (n)

| rule | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| S10 | 0.99 / +0.02 / -0.00 / 0.26 (278) | 1.22 / +0.16 / +0.13 / 0.00 (411) | 0.95 / -0.01 / -0.03 / 0.55 (410) | 1.24 / +0.16 / +0.14 / 0.01 (422) | 1.47 / +0.28 / +0.26 / 0.00 (391) | 1.06 / +0.06 / +0.03 / 0.26 (390) | 1.10 / +0.08 / +0.06 / 0.34 (361) |
| D04 | 1.07 / +0.10 / +0.04 / 0.35 (51) | 1.45 / +0.38 / +0.23 / 0.09 (51) | 1.03 / +0.13 / +0.02 / 0.41 (65) | 1.44 / +0.39 / +0.24 / 0.02 (79) | 1.37 / +0.28 / +0.21 / 0.03 (107) | 1.36 / +0.28 / +0.20 / 0.02 (91) | 0.84 / -0.05 / -0.11 / 0.37 (91) |
| D08 | 1.12 / +0.08 / +0.06 / 0.12 (173) | 1.03 / +0.03 / +0.01 / 0.32 (162) | 1.37 / +0.21 / +0.19 / 0.02 (221) | 1.36 / +0.20 / +0.18 / 0.09 (213) | 1.51 / +0.27 / +0.25 / 0.03 (195) | 0.95 / -0.01 / -0.03 / 0.53 (194) | 0.81 / -0.09 / -0.10 / 0.95 (190) |
| D03 | 1.21 / +0.19 / +0.12 / 0.03 (168) | 0.87 / -0.04 / -0.09 / 0.30 (257) | 1.23 / +0.19 / +0.13 / 0.02 (259) | 1.12 / +0.12 / +0.07 / 0.09 (244) | 1.15 / +0.14 / +0.09 / 0.02 (247) | 1.19 / +0.18 / +0.12 / 0.02 (252) | 1.06 / +0.09 / +0.04 / 0.10 (227) |
| S05 | 0.92 / -0.02 / -0.05 / 0.48 (251) | 0.91 / -0.04 / -0.06 / 0.27 (399) | 1.33 / +0.22 / +0.18 / 0.01 (329) | 1.10 / +0.08 / +0.06 / 0.04 (331) | 1.13 / +0.10 / +0.08 / 0.04 (385) | 1.33 / +0.21 / +0.18 / 0.00 (357) | 0.84 / -0.09 / -0.11 / 0.98 (308) |
| D09 | 1.10 / +0.11 / +0.06 / 0.31 (172) | 0.99 / +0.04 / -0.01 / 0.23 (253) | 1.07 / +0.10 / +0.04 / 0.04 (224) | 0.83 / -0.08 / -0.12 / 0.92 (269) | 1.20 / +0.18 / +0.12 / 0.22 (233) | 0.99 / +0.05 / -0.00 / 0.25 (217) | 1.29 / +0.23 / +0.17 / 0.09 (199) |
| S03 | 1.13 / +0.15 / +0.08 / 0.08 (359) | 0.95 / +0.03 / -0.03 / 0.39 (521) | 1.30 / +0.24 / +0.18 / 0.00 (519) | 0.95 / +0.01 / -0.04 / 0.74 (517) | 1.25 / +0.20 / +0.15 / 0.02 (524) | 1.22 / +0.18 / +0.13 / 0.06 (516) | 0.97 / +0.02 / -0.02 / 0.59 (473) |
| D11 | 1.02 / +0.15 / +0.01 / 0.01 (304) | 0.82 / +0.02 / -0.12 / 0.09 (450) | 0.82 / +0.00 / -0.12 / 0.51 (459) | 0.80 / -0.03 / -0.14 / 0.89 (455) | 0.76 / -0.02 / -0.16 / 0.32 (475) | 0.77 / -0.03 / -0.16 / 0.92 (462) | 0.89 / +0.03 / -0.08 / 0.10 (427) |
| S04 | 0.85 / -0.02 / -0.10 / 0.26 (288) | 0.81 / -0.02 / -0.13 / 0.34 (489) | 0.94 / +0.06 / -0.04 / 0.18 (442) | 0.79 / -0.07 / -0.15 / 0.92 (443) | 0.75 / -0.07 / -0.18 / 0.85 (485) | 0.97 / +0.08 / -0.02 / 0.06 (472) | 0.87 / -0.02 / -0.09 / 0.20 (404) |
| S01 | 0.71 / -0.03 / -0.21 / 0.16 (226) | 0.69 / -0.01 / -0.22 / 0.13 (404) | 0.68 / -0.10 / -0.23 / 0.14 (339) | 0.71 / -0.09 / -0.21 / 0.63 (346) | 0.66 / -0.08 / -0.25 / 0.52 (401) | 0.59 / -0.17 / -0.31 / 0.67 (387) | 0.65 / -0.12 / -0.26 / 0.56 (345) |
| D06 | 1.18 / +0.14 / +0.11 / 0.03 (337) | 0.82 / -0.08 / -0.12 / 0.96 (486) | 1.21 / +0.15 / +0.12 / 0.03 (493) | 1.13 / +0.11 / +0.08 / 0.33 (492) | 1.09 / +0.08 / +0.05 / 0.49 (509) | 1.14 / +0.11 / +0.08 / 0.17 (501) | 1.00 / +0.03 / +0.00 / 0.29 (464) |
| D10 | 0.90 / -0.01 / -0.04 / 0.65 (334) | 0.84 / -0.03 / -0.05 / 0.68 (482) | 0.91 / -0.00 / -0.03 / 0.61 (437) | 1.13 / +0.06 / +0.04 / 0.12 (457) | 1.13 / +0.06 / +0.04 / 0.07 (462) | 0.85 / -0.02 / -0.04 / 0.53 (425) | 0.68 / -0.09 / -0.11 / 0.99 (388) |
| D05 | 0.85 / +0.00 / -0.07 / 0.28 (215) | 0.81 / -0.04 / -0.09 / 0.11 (244) | 0.98 / +0.07 / -0.01 / 0.47 (222) | 1.23 / +0.17 / +0.10 / 0.03 (272) | 1.03 / +0.08 / +0.02 / 0.45 (273) | 1.04 / +0.16 / +0.02 / 0.62 (248) | 0.89 / +0.01 / -0.05 / 0.73 (226) |
| D01 | 0.54 / -0.29 / -0.31 / 0.96 (176) | 1.02 / +0.06 / +0.01 / 0.11 (245) | 1.13 / +0.11 / +0.07 / 0.14 (234) | 0.99 / +0.03 / -0.01 / 0.65 (229) | 1.17 / +0.12 / +0.09 / 0.07 (228) | 0.84 / -0.06 / -0.09 / 0.71 (216) | 0.84 / -0.04 / -0.09 / 0.55 (171) |
| S08P | - | - | - | 1.24 / +0.18 / +0.14 / 0.04 (275) | 1.19 / +0.16 / +0.11 / 0.38 (108) | - | - |
| S06 | - | - | - | 0.77 / -0.04 / -0.08 / 0.92 (320) | 0.67 / -0.09 / -0.14 / 0.68 (117) | - | - |
| S07P | - | - | - | 0.68 / -0.20 / -0.23 / 0.97 (171) | 0.76 / -0.11 / -0.17 / 0.99 (293) | 1.08 / +0.13 / +0.05 / 0.16 (221) | 1.03 / +0.09 / +0.02 / 0.18 (213) |
| D02 | 0.72 / -0.13 / -0.19 / 0.87 (100) | 0.56 / -0.28 / -0.34 / 0.91 (97) | 1.05 / +0.09 / +0.03 / 0.57 (97) | 1.08 / +0.10 / +0.05 / 0.17 (139) | 0.66 / -0.15 / -0.24 / 0.96 (72) | 0.80 / -0.07 / -0.13 / 0.57 (98) | 0.86 / -0.03 / -0.09 / 0.11 (101) |
| D07 | 0.74 / -0.05 / -0.19 / 0.85 (25) | 1.29 / +0.34 / +0.20 / 0.24 (48) | 0.30 / -0.55 / -0.58 / 0.84 (36) | 0.46 / -0.34 / -0.45 / 0.93 (40) | 0.66 / -0.17 / -0.29 / 0.17 (16) | 0.50 / -0.34 / -0.41 / 0.79 (29) | 0.86 / +0.01 / -0.11 / 0.40 (24) |
| S02 | 1.02 / +0.09 / +0.01 / 0.12 (274) | 1.03 / +0.10 / +0.02 / 0.05 (331) | 0.83 / -0.06 / -0.12 / 0.61 (357) | 0.94 / +0.01 / -0.04 / 0.87 (387) | 0.87 / -0.03 / -0.09 / 0.96 (349) | 0.90 / +0.00 / -0.07 / 0.57 (322) | 0.85 / -0.04 / -0.10 / 0.92 (313) |
| S09P | - | - | - | 0.94 / +0.08 / -0.04 / 0.44 (88) | 0.59 / -0.26 / -0.31 / 0.89 (43) | - | - |
| D12 | 0.68 / -0.13 / -0.20 / 0.67 (102) | 0.87 / +0.02 / -0.08 / 0.13 (233) | 0.65 / -0.12 / -0.25 / 0.99 (228) | 0.65 / -0.15 / -0.23 / 0.95 (226) | 0.87 / +0.01 / -0.09 / 0.92 (229) | 0.73 / -0.09 / -0.18 / 0.93 (250) | 0.80 / -0.04 / -0.13 / 0.57 (222) |
| S11 | 0.60 / -0.24 / -0.28 / 0.95 (129) | 0.83 / -0.07 / -0.11 / 0.81 (191) | 0.99 / +0.05 / -0.01 / 0.66 (141) | 0.88 / -0.04 / -0.08 / 0.87 (163) | 0.96 / +0.03 / -0.03 / 0.65 (202) | 0.74 / -0.16 / -0.20 / 0.77 (162) | 0.89 / -0.03 / -0.08 / 0.60 (154) |


## What one NQ year can show
If the NQ effect were as large as here before costs: best single rule 23% (S03), S10 18%, D03 18%, D08 16%, D04 11%; the five leaders of the first table together 30%, about 5 years for 80% (`power.json`).

## Data and method
- 83 months of aggTrades per coin (about 89 GB, streamed), 320 days of quotes, three 6.5-hour sessions a day. Prices rescaled so a normal minute has NQ's range, sizes so it has NQ's volume; every changed number is in
  PREREG.md, written before the first run. The frozen rule code is imported unmodified; `test_lab.py` proves my loader gives it the same trades as its own loader.
- Aggressor sign check (delta share against price move, every sixth month): BTC same minute +0.64, next minute -0.014; ETH same minute +0.57, next minute -0.016. So flow explains its own minute and not the next one, as on NQ.
- **Data faults.** Binance's monthly files miss whole weekdays and repeat 2022-09-12/13 (BTC x2, ETH x4). My first check compared only minutes that exist and missed the gaps; m-learn caught it. 49 coin-days were rebuilt from the
  daily files; 26 sessions still differ slightly (short gaps, list in `repair.json`). Effect: no rule moved by more than 0.007 R, but S05 fell from REAL to WEAK and D12 from WEAK to NOISE.
- **The registered 99.9% price match failed:** 93-94% of minutes equal Binance's klines exactly, 99.1% within one scaled tick and 2% of volume. In the raw rows I checked, the cause was trades within about 65 ms of the minute's end.
- "Big" trades are common in crypto (26-81% of volume by year in trades of 10+ scaled lots), so S10 and D04 test big lots less sharply than NQ would. With 50+ lots D04 loses after costs.
- BTC and ETH move together: placebos flip both with one coin per day. Exits, stop / 2R target / 15:55 clock, %: S10 58/31/11, D04 61/35/4, D08 52/27/21, D03 57/31/11, S05 60/32/7.
- Tests: 300 rows in `tests.csv` with raw p (23 judged; repeats, sensitivities and after-the-fact controls marked).

Rerun: `sh run.sh --smoke` (under a minute), `sh run.sh` (everything).
