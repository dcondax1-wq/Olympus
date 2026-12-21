# Foundry lane ICT: RESULT (2026-12-21, paper research, no tuning)

PREREG `7bd18bf6` (committed alone before any run). 10 public ICT / smart-money models, each on 5m (NQ 2021-10..2026-12-17,
ES 2025-04 on) and on 1m (NQ 2026; 2021-25 1m when it lands). **60 variants** counted (main + 2 neighbours x 10 x 2 bar sizes;
SMT 1m registered but not runnable: there is no ES 1-minute data). $250 risk a trade, size follows the stop, costs in
($1.90/micro round trip + 1 tick every fill). Look-ahead check (`lookahead_check.py`): every sampled signal rebuilt identically
from bars cut at its decision time (5m 250/250, 1m 213/213).

## In plain words
1. **0 survivors. 0 pending.** All 19 runnable versions FAIL (results.json). The 1-minute versions do not rescue ICT: every 1m
   version already fails a 2026 window, so the 2021-25 1-minute data cannot turn any of them into a survivor.
2. The famous ones lose: Silver Bullet 5m -$60/month 2021-25 and loses all of 2026; ICT 2022 model -$384/month and loses everywhere
   (1m: -$1,056/month Jan-Jun); Judas swing loses every window; SMT NQ-vs-ES loses about $2,000/month in 2026 (PF 0.55).
3. 1 minute helps Silver Bullet a little: 1m SB is the only one with money in every 2026 window (+$311 / +$6 / +$504 a month),
   but PF 1.10 / 1.00 / 1.19 (needs 1.15) and a random-direction copy does as well 24% of the time (p 0.24). Not an edge.
4. **Closest: Power of Three / AMD on 5m** (Asia range, London takes one side, NY closes back over the midnight open, stop beyond
   the London extreme, 2R): green every year 2021-26 (+$2.9k, +$4.2k, +$0.9k, +$1.8k, +$1.3k, +$5.3k), +$222/month 2021-25 (PF 1.21),
   2026 H1 +$604/month (PF 2.24), Jul-Oct +$66 (PF 1.15, 11 trades), fresh +$725 (3 trades); placebo p 0.015 / 0.005; ES 2025 +$5.1k;
   both neighbours +$11k. It FAILS on: deflated Sharpe 0.50 (needs 0.95 after 60 tries) and 1.0-1.8 trades a week (needs 2-4).
   Its 1m twin loses Jul-Oct (-$225/month) and ES lost $5.2k Jul-Oct. Thin, slow, not proven: a paper watch at most, not a bot.
5. Nothing here beats or adds to live LIT. Correlation with LIT/ATLAS days is about 0 for all of them.

## Numbers (main parameter set; $/month 2021-25 / 2026 H1 / Jul 1-Oct 16 / fresh Oct 17-Dec 17; PF same order)
| id | model (source) | $/month | PF | trades/wk | placebo p side / time | DSR | ES 2025 net | 50K / 25K pass in 60 sessions | verdict, main reason |
|---|---|---|---|---|---|---|---|---|---|
| S1-5m | Silver Bullet 10-11 (ICT 2023) | -60 / -312 / -229 / -131 | 0.92 / 0.48 / 0.74 / 0.65 | 0.5-1.2 | 0.55 / 0.70 | 0.00 | +$359 | 2% / 13% | FAIL, loses every window |
| S1-1m | same, 1m | - / +311 / +6 / +504 | - / 1.10 / 1.00 / 1.19 | 3.8-4.7 | 0.24 / 0.16 | 0.04 | - | 4% / 22% | FAIL, PF < 1.15, placebo |
| S2-5m | ICT 2022 Mentorship | -384 / -413 / -978 / -418 | 0.79 / 0.73 / 0.56 / 0.70 | 1.7-2.6 | 0.82 / 0.71 | 0.00 | -$6,790 | 0% / 13% | FAIL everywhere |
| S2-1m | same, 1m | - / -1,056 / +15 / -1,001 | - / 0.70 / 1.00 / 0.70 | 4.1-4.3 | 0.91 / 0.69 | 0.00 | - | 0% / 14% | FAIL |
| S3-5m | Judas swing NY open (ICT 2016-17) | -218 / -91 / -807 / -539 | 0.88 / 0.95 / 0.56 / 0.57 | 1.6-2.5 | 0.71 / 0.87 | 0.00 | -$18,752 | 5% / 23% | FAIL everywhere |
| S3-1m | same, 1m | - / -40 / -700 / -69 | - / 0.98 / 0.71 / 0.95 | 2.0-3.1 | 0.44 / 0.59 | 0.00 | - | 4% / 11% | FAIL |
| **S4-5m** | **Power of Three / AMD (ICT)** | **+222 / +604 / +66 / +725** | **1.21 / 2.24 / 1.15 / inf** | 0.3-1.8 | **0.015 / 0.005** | 0.50 | **+$5,106** | 9% / 31% | FAIL: DSR, too few trades |
| S4-1m | same, 1m | - / +912 / -225 / +843 | - / 2.77 / 0.55 / 7.78 | 0.6-1.2 | 0.010 / 0.005 | 0.55 | - | 0% / 36% | FAIL: loses Jul-Oct |
| S5-5m | London killzone reversal | -162 / -157 / -66 / +678 | 0.87 / 0.85 / 0.93 / 1.88 | 1.2-1.6 | 0.52 / 0.47 | 0.00 | +$9,310 | 4% / 14% | FAIL |
| S5-1m | same, 1m | - / -347 / +96 / +604 | - / 0.87 / 1.04 / 1.29 | 3.0-3.5 | 0.46 / 0.29 | 0.01 | - | 0% / 19% | FAIL |
| S6-5m | SMT NQ vs ES | -376 / -1,992 / -2,122 / -1,420 | 0.51 / 0.56 / 0.55 / 0.64 | 0.9-5.1 | 0.89 / 0.67 | 0.00 | -$26,726 | 0% / 2% | FAIL everywhere |
| S6-1m | same, 1m | not runnable (no ES 1m data) | | | | | | | NOT RUN |
| S7-5m | CISD after a key-level sweep (ICT 2023-24) | -313 / -253 / +382 / -38 | 0.74 / 0.69 / 1.53 / 0.95 | 1.0-1.6 | 0.97 / 0.93 | 0.00 | +$113 | 0% / 10% | FAIL |
| S7-1m | same, 1m | - / +62 / -718 / +851 | - / 1.03 / 0.76 / 1.47 | 2.9-3.8 | 0.37 / 0.24 | 0.01 | - | 10% / 23% | FAIL |
| S8-5m | Turtle Soup (Raschke & Connors 1995) | +20 / -55 / +68 / +115 | 1.13 / 0.75 / 1.95 / 1.90 | 0.1-0.3 | 0.13 / 0.04 | 0.02 | +$3,080 | 0% / 1% | FAIL, 0.25 trades/wk |
| S8-1m | same, 1m | - / -67 / -4 / -259 | - / 0.70 / 0.97 / 0.00 | 0.2-0.3 | 0.81 / 0.85 | 0.00 | - | 0% / 0% | FAIL |
| S9-5m | ICT Turtle Soup at PDH/PDL | -2 / +268 / -378 / -127 | 1.00 / 1.50 / 0.27 / 0.00 | 0.1-1.0 | 0.31 / 0.05 | 0.01 | -$10,113 | 2% / 19% | FAIL |
| S9-1m | same, 1m | - / -130 / -417 / -380 | - / 0.85 / 0.39 / 0.00 | 0.3-1.0 | 0.90 / 0.83 | 0.00 | - | 0% / 0% | FAIL |
| S10-5m | NY AM reversal of the London H/L | +105 / -159 / -745 / -498 | 1.08 / 0.79 / 0.27 / 0.00 | 0.5-2.2 | 0.40 / 0.38 | 0.01 | -$3,643 | 12% / 25% | FAIL, loses all 2026 |
| S10-1m | same, 1m | - / +405 / -1,496 / +315 | - / 1.18 / 0.54 / 1.17 | 2.7-4.0 | 0.81 / 0.53 | 0.00 | - | 11% / 17% | FAIL |

Evals: Builder 50K ($3,000 target, $2,000 EOD trailing) and 25K ($1,500, $1,000), $250 fixed risk, a fresh eval started at every
session (5m: 2021-26; 1m: 2026), pass within 60 sessions. Best $ per pass: S4-5m 50K $1,043, 25K $204 (at $91.80 / $63).
Neighbours, ES periods, month shares, correlations and every trade of the main sets: results.json / runs_all.json.

## Already rejected before (not a repeat: this is the 1-minute re-test + the full gauntlet)
2026-11-20 (ICT ATM, SMT, Judas), 11-23 popular ICT (10 models, 5m, 2R), 11-25 ICT lab 1 + 2, 12-21 textbook LIT. They all ran on
5m only. Today's answer to "they live or die on 1-minute entries": on 2026, 1-minute entries do NOT save them: every 1m version fails
at least one 2026 window; only Silver Bullet 1m is positive in all three, at PF 1.00-1.19.

## Re-run when the PC's 1-minute 2021-25 arrives (data/nt_hist)
`python -X utf8 tools/nt_hist_1m.py build && python -X utf8 research/foundry/ict/run.py --only1m && python -X utf8 research/foundry/ict/report.py`
(build writes data/ltf/NQNT_1m.csv; run.py joins it in front of data/NQ_1m.csv; same rules, same 60-variant count.)
