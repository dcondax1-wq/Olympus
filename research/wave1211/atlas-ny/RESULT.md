# WAVE 1211 atlas-ny: ATLAS NY sweep-and-reclaim, every trade taken apart: RESULT

**Verdict: REJECT. None of the 12 pre-registered skip rules passes, so no change to the member.** The member's own record is the real finding:
**2021-25 it loses $11,531 at today's ATLAS cost (PF 0.90, 327 trades); at the measured +4.9 ticks it is about break-even (-$2,603).**
12 months (Dec 2025-Dec 3 2026): 59 trades, 1.3/week, 54% win, PF 2.06, +$13,317 = $1,232/month, max DD -$3,143 ($500 risk, live cost).
Most of that money comes from Jan-Jun 2026, the period its settings were picked on: +$11,312. The only true out-of-sample stretch, Jul-Dec 3: 22 trades, PF 1.41, +$2,272 ($612/month).
Why it loses: 56% of losers never got to +0.5R (the reclaim failed at once); 23% reached +1R and then hit the stop; 13 of the 20 biggest losers were against the 1-hour trend and 7 came at or after 11:00.
Closest rule: S11, no entries from 11:00. It turns 2021-25 break-even (+$445) and adds $623 in Jan-Jun, but loses $351 in Jul-Dec, and p = 0.017 is above the 0.0042 bar. Same answer as the 2026-11-24 dead-hours test: REJECT.

Design (committed before any result): `DESIGN.md` (commit f41295dd). Code: `autopsy.py` (ledger, causes, rules), `posthoc.py`.
Files: `ledger.csv.gz` (all 378 trades 2021-11..2026-12-03 with the shared WAVE 1211 feature columns; join key `id`),
`results.json`, `losers_top20.md` (the 20 biggest losers of the 12 months, bar by bar, in R; no raw prices), `posthoc.json`.

## Setup tested (exactly the live key, `second_model.json` sr_nyreclaim)
NY 09:30-12:00 ET, a level of the day (PDH/PDL, overnight, Asia, London, prior week, opening range) is swept after an
inducement, and a 5m close with a body of at least 0.3 ATR reclaims it within 4 bars. Market entry at the next open, stop
1 tick beyond the sweep, 2R target, 15-minute check, 1 trade a day. Generator: `tools/second_sr.run_key`, the same code
`engine/second.py` runs live. Size: $500 risk (micros = floor(500 / (stop x $2))). Costs: sim = 1 tick in and 1 tick out;
live = `engine/costs.py` ATLAS, 12 ticks in and 10 out on stops / time exits; meas = 4.9 ticks in, 10 out.

## Baseline (no change)
| span | cost | trades | /wk | win % | PF $ | net $ | $/month | max DD $ |
|---|---|---|---|---|---|---|---|---|
| 12m | sim | 59 | 1.3 | 54.2 | 2.36 | 15,469 | 1,431 | -2,773 |
| 12m | live | 59 | 1.3 | 54.2 | 2.06 | 13,317 | 1,232 | -3,143 |
| 12m | meas | 59 | 1.3 | 54.2 | 2.18 | 14,312 | 1,324 | -3,011 |
| 2021-25 | sim | 327 | 1.52 | 35.8 | 1.10 | 9,834 | 192 | -7,473 |
| 2021-25 | live | 327 | 1.52 | 35.5 | 0.90 | -11,531 | -225 | -19,850 |
| 2021-25 | meas | 327 | 1.52 | 35.8 | 0.98 | -2,603 | -51 | -13,254 |
| 2026 Jan-Jun (its pick period) | live | 29 | 1.14 | 65.5 | 3.32 | 11,312 | 1,871 | -1,061 |
| 2026 Jul-Dec 3 (out of sample) | live | 22 | 1.41 | 45.5 | 1.41 | 2,272 | 612 | -3,143 |
| 2026 Jul-Dec 3 (out of sample) | meas | 22 | 1.41 | 45.5 | 1.49 | 2,616 | 704 | -3,011 |

By year at live cost: 2021 +$556 | 2022 -$3,917 | 2023 -$4,708 | 2024 -$4,162 | 2025 +$880 | 2026 +$13,584 (win rate 34-40% each
year before 2026, 57% in 2026). A 2R target needs about 36% wins plus costs just to break even.

### Eval speed, this member alone (a fresh eval started on every session; open losses count)
| span | eval, risk | median days to pass | pass / fail % in 10 days | pass / fail % in 30 days (live) | same, meas cost |
|---|---|---|---|---|---|
| 12m | 50K $500 | 29 | 2.3 / 0.0 | 21.2 / 13.6 | 24.7 / 13.6 |
| 12m | 25K $250 | 33 | 0.5 / 0.0 | 18.2 / 7.1 | 23.2 / 7.1 |
| 2021-25 | 50K $500 | 29.5 | 0.1 / 8.8 | 7.1 / 52.0 | 7.9 / 47.2 |
| 2021-25 | 25K $250 | 33.5 | 0.0 / 6.6 | 5.6 / 48.8 | 6.4 / 40.0 |
| 2026 Jan-Jun | 50K $500 | 25 | 3.9 / 0.0 | 32.3 / 0.0 | 37.8 / 0.0 |
| 2026 Jul-Dec 3 | 50K $500 | 19 (late starts only) | 0.0 / 0.0 | 0.0 / 55.1 | 0.0 / 55.1 |
At 1.3 trades a week this member alone can never pass in 7-10 days: the pass rate within 10 days is 0-4% in every span.

## Autopsy: why the losers lost
- **Mostly no follow-through, not a bad stop.** Across all 233 losers: 40% never reached +0.3R, 56% never reached +0.5R.
  23% (53 trades, -$28,018) went to +1R or more first, then hit the stop (exits lane: a breakeven at 1R is their question).
- **Pre-registered cause list (first match), all 233 losers:** into_level 161 (-$81,815), gave_back 53, stop_noise 9,
  counter_htf 5, late_entry 5, news 0. **Honest caveat:** "into_level" (a level within 1R ahead, counting VWAP and round 100s)
  is true for about 90% of WINNERS as well, so it explains nothing. With a 2R target there is almost always some level in
  the way. Measured one tag at a time, loser % vs winner % (all years), the only tags that lean toward losers are:
  against the 1h trend 48 vs 41 (-$48 vs +$50 a trade), ADX < 20 29 vs 22 (-$86 vs +$38), stop < 1 ATR 24 vs 20 (-$99 vs +$36),
  entry from 11:00 22 vs 13 (-$173 vs +$47), against both 1h and 1d 26 vs 20. They are all weak, and the sign flips in at least one 2026 half.
- **News is not a cause:** no high-impact release (CPI, NFP, PPI, FOMC) falls within 30 minutes of a 09:30-12:00 entry, so S1 skips nothing.
- **Side and level:** long reclaims +$11,030 (170 trades), short reclaims -$8,977 (208). Shorts after a sweep of the opening-range
  high lose most (orh -$8,000 on 74 trades; overnight high -$4,321 on 68). By hour: 09:xx -$2,997, 10:xx +$17,298, 11:xx -$12,249.
- **20 biggest losers of the 12 months** (`losers_top20.md`): all are full stops of -$450 to -$690. 13 of 20 were against the 1h
  trend, 7 of 20 came at or after 11:00, 6 of 20 reached +1R first (2025-12-09 got to +1.97R, a tick short of the 2R target,
  then reversed in 10 minutes), and 5 never went positive at all. The worst one (-$686 on a $500 plan) had a 15-pt stop: on 16 micros the
  live cost model's 20 extra ticks of slippage add $160 (-$526 at sim cost), so **small stops are hit hardest by the cost**.

## The 12 pre-registered skip rules (C_live; the PASS rule is in DESIGN.md; Bonferroni bar p < 0.0042)
| rule | 2021-25 net $ (base -11,531) | Jan-Jun (base 11,312) | Jul-Dec 3 (base 2,272) | placebo p | verdict |
|---|---|---|---|---|---|
| S1 news 30 min | -11,531 (skips none) | 11,312 | 2,272 | 1.0 | REJECT |
| S2 against 1h trend | -666 | 4,577 | 3,311 | 0.14 | REJECT (Jan-Jun loses $6.7k) |
| S3 against 1d trend | -3,721 | 4,111 | 1,202 | 0.26 | REJECT |
| S4 room < 1R | -9,576 | 1,705 | -1,449 | 0.98 | REJECT |
| S5 stop < 1 ATR | -1,591 | 7,559 | 2,161 | 0.051 | REJECT |
| S6 stop > 3 ATR | -14,053 | 11,312 | 2,272 | 0.91 | REJECT |
| S7 ADX < 20 | -1,789 | 9,003 | 3,380 | 0.10 | REJECT (Jan-Jun worse) |
| S8 15m MACD against | -7,474 | 4,133 | -2,181 | 0.79 | REJECT |
| S9 1h EMA stack against | -2,614 | 6,535 | 1,227 | 0.14 | REJECT |
| S10 VIX >= 25 | -11,592 | 10,142 | 1,376 | 0.66 | REJECT |
| S11 from 11:00 | +445 | 11,935 | 1,921 | 0.017 | REJECT (Jul-Dec worse, p too high) |
| S12 against VWAP | -1,232 | 4,932 | 841 | 0.32 | REJECT |
Variants tried: 12 pre-registered + 3 post-hoc = 15. Note: Jan-Jun 2026 is the member's own pick period, so "better in Jan-Jun"
is a weak check. Only Jul-Dec 3 (22 trades) is truly out of sample.

## Post-hoc (I saw the data first, so these are "watch" only and can never pass)
| idea | 2021-25 live | 12m live | Jul-Dec 3 live | placebo p |
|---|---|---|---|---|
| P1 longs only | +4,736 PF 1.09 | +5,643 (26 tr) | +954 | 0.040 |
| P2 no shorts at the opening-range high / overnight high | +4,721 PF 1.07 | +7,776 (38 tr) | +962 | 0.010 |
| P3 skip from 11:00 OR against the 1h trend | +4,167 PF 1.09 | +7,274 (26 tr) | +2,431 PF 2.36 | 0.065 |
Each turns 2021-25 from a loss into a small profit, but each cuts 2026 profit by 40-58%, and none clears the Bonferroni bar.

## What it means for money
- The NY reclaim's PF 2 is a 2026 Jan-Jun result. Over 5 years at today's cost it is a slow loser; at the measured fill cost it is about flat.
- Nothing in the trade features reliably tells a loser from a winner before entry. Its losses are mostly reclaims that fail at once, which no pre-entry filter tested here could see.
- No change tonight. Watch item: if Jul-Dec PF falls under 1.2 by Dec 31 (it is 1.41 on 22 trades), propose taking the member off
  ATLAS (the owner's yes/no). The fill-cost re-measure at 20 signals (AEGIS item 4) decides whether 2021-25 is -$11.5k or -$2.6k.
