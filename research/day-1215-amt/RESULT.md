# AMT / Market Profile lane (day-1215-amt): RESULT 2026-12-15

**Answer: NO. None of the famous Market Profile setups makes money on NQ as a fixed rule.** Each was tested on 2021-25 and on both
halves of 2026. This includes the 7 setups not tested here before: Dalton's Open Rejection Reverse and Open Test Drive, the
overnight-inventory correction, the naked multi-day POC magnet, the multi-day balance breakout, the look-above-and-fail at a
balance edge, and value-migration continuation. All 7 failed. None is positive in all 3 periods, none beats random coin-flip
directions (best placebo p 0.18; after correcting for testing 7 rules, Holm p = 1.0 for every one), and the total is -$7,564 per
micro over 5 years. The rest of the AMT playbook (80% rule x4, IB break / extension / fade, opening drive, gap rules, failed
auction at the value edge, single prints, poor highs / lows, LVN, prior-day POC) was already tested and rejected in this repo.
The web record agrees: no rigorous public test exists, the "80%" rule measures 40-62%, and Dalton himself says the 80% rule
without context is "little better than a coin flip". **Owner decision: none needed. Nothing to switch on; spend the order-flow
day on the tick-data lane (day-1215-flow), not on profile rules built from bars.**

Pre-registered in `DESIGN.md` and `amt.py`, commit e8f33f9c, before any run. Run: `python -X utf8 research/day-1215-amt/amt.py`
(about 1 min) writes `results.json`. Engine checks: `python -X utf8 research/day-1215-amt/test_amt.py`.
- Data: `data/NQ_5m.csv` (back-adjusted NQ1!), 2021-10-18 .. 2026-12-11. The volume profile is built from 5m bars, which is an
  approximation of a real TPO or tick profile.
- Costs: $2.90 per micro round trip, including 1 tick of slippage each side.
- Stops: 1 tick beyond the structure extreme. One trade per rule per day; 2R target unless the rule names one. Flat at 15:55.

## Playbook
See `PLAYBOOK.md`: 16 known setups, with source, published rule, the data each needs, and whether this repo tested it, with our
number.

## Results (per MNQ micro; "@ $400" = a fixed $400 risk a trade; spans 2021-25 / 2026 Jan-Jun / 2026 Jul-Dec 11)

| rule | trades/wk | win % | PF | net $ per micro | $/month per micro | max DD per micro | $/month @ $400 risk | total net, placebo p, Holm p |
|---|---|---|---|---|---|---|---|---|
| ORR open rejection reverse | 0.99 / 0.77 / 0.31 | 33 / 53 / 29 | 0.77 / **1.98** / 0.79 | -3,920 / +1,400 / -171 | -79 / +239 / -31 | -4,394 / -481 / -630 | -133 / +159 / -104 | -$2,691, 0.75, 1.0 |
| OTD open test drive | 0.85 / 0.41 / 0.22 | 40 / 40 / 20 | 1.01 / 0.73 / 0.15 | +115 / -332 / -720 | +2 / -57 / -133 | -2,096 / -992 / -720 | -10 / -148 / -133 | -$937, 0.53, 1.0 |
| ONI overnight inventory correction | 0.44 / 0.41 / 0.44 | 28 / 20 / 40 | 0.80 / 0.50 / 1.88 | -1,074 / -612 / +524 | -22 / -105 / +97 | -1,436 / -796 / -340 | -121 / +20 / +89 | -$1,163, 0.84, 1.0 |
| NPOC naked POC magnet | 1.15 / 0.45 / 0.44 | 27 / 9 / 30 | 0.94 / 0.24 / 0.96 | -804 / -689 / -38 | -16 / -118 / -7 | -2,204 / -904 / -668 | -307 / -453 / -99 | -$1,531, 0.76, 1.0 |
| BALGO balance breakout | 0.18 / 0.12 / 0.04 | 38 / 100 / 100 | 0.98 / - / - | -49 / +675 / +174 | -1 / +115 / +32 | -1,065 / 0 / 0 | -7 / +231 / +64 | +$800, 0.18, 1.0 |
| BALFAIL look above / below and fail | 0.23 / 0.12 / 0.04 | 19 / 0 / 0 | 0.59 / 0 / 0 | -1,281 / -208 / -80 | -26 / -36 / -15 | -1,317 / -208 / -80 | -165 / -183 / -59 | -$1,569, 0.95, 1.0 |
| VMIG value-migration continuation | 0.62 / 0.41 / 0.53 | 35 / 60 / 17 | 0.99 / 1.43 / 0.38 | -42 / +226 / -657 | -1 / +39 / -121 | -961 / -415 / -754 | -71 / +413 / -426 | -$473, 0.72, 1.0 |

### Eval speed
Starts on every session, owner-approved size of 0.4 x room. Pass % within 10 / within 30 trading days:

| rule | Builder 25K (+$1,500, $1,000 EOD), 2021-25 / H1 / H2 | Builder 50K (+$3,000, $2,000 EOD), 2021-25 / H1 / H2 |
|---|---|---|
| ORR | 0 / 0 / 0 ; 2.8 / 0 / 0 | 0 / 1.1 / 0 ; 2.1 / 2.1 / 0 |
| OTD | 1.1 / 0 / 0 ; 2.3 / 0 / 0 | 1.1 / 0 / 0 ; 3.1 / 0 / 0 |
| ONI | 0.9 / 9.6 / 8.2 ; 1.6 / 9.6 / 17.6 | 0.9 / 9.6 / 8.2 ; 3.4 / 9.6 / 17.6 |
| NPOC | 4.3 / 0 / 0 ; 8.1 / 0 / 0 | 4.6 / 0 / 0 ; 8.1 / 0 / 0 |
| BALGO | 0 everywhere (0.1-0.2 trades a week) | 0 everywhere |
| BALFAIL | 0.8 / 0 / 0 ; 2.8 / 0 / 0 | 0.8 / 0 / 0 ; 2.8 / 0 / 0 |
| VMIG | 1.0 / 3.2 / 0 ; 3.3 / 19.1 / 0 | 1.0 / 3.2 / 0 ; 3.3 / 19.1 / 0 |

Fail % within 30 days is 0 in every cell, but only because of the sizing. At 0.4 x room the size shrinks with each loss until the
account sits stuck under 1 micro, so it stalls instead of breaching. In practice "not passed" here means a dead eval.

### Overlap with LIT / ATLAS
Only 8-15% of these rules' trade days are days when neither LIT nor ATLAS traded (ATLAS trades most days), so they add few new
trading days. Daily correlation with LIT + ATLAS is about 0 (-0.06 to +0.02).

### Frequency note
In 2026, many signals were skipped because the structure stop was over 120 pts (ORR 20 of 46, OTD 39 of 54, NPOC 11 of 32). NQ's
2026 ranges make opening-type stops too wide for a prop account even before the edge question.

## Survivors
**None.** Per DESIGN.md, a survivor needed net > 0 and PF >= 1.15 in all 3 periods, at least 10 trades in each 2026 half, and
Holm p < 0.05. So no paper lane module was built.
- ORR (H1 PF 1.98) and VMIG (H1 PF 1.43) are the textbook pattern seen across this repo: they win in 2026 Jan-Jun and lose in
  Jul-Dec and 2021-25. That is a one-period win, and a one-period win is a rejection.
- BALGO is the only rule positive overall (+$800), but on 4 trades in 2026, with p 0.18 and a flat 2021-25 (PF 0.98).

## What the owner should decide
**No decision.** Answer: **no** to adding any AMT / Market Profile setup, live or paper. Market Profile ideas may still help as
context for order-flow reads, which is how Dalton uses them. As mechanical bar rules they have now failed about 25 pre-registered
tests in this repo.
