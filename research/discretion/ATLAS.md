# NQ Market Atlas (2026-12-22)

How NQ really moves, measured on 1,269 full trading days. A fact is kept only if it says the same thing in both periods:
**LEARN** 2021-11 .. 2024-12 (779 days) and **CHECK** 2025-01 .. 2026-12-21 (490 days). Every line shows **LEARN / CHECK**
and, where there is a condition, the **normal rate** for all days next to it.
Rules were written first (`PREREG.md`, commit 6c8fede8). Re-run: `python -X utf8 research/discretion/atlas.py` (6 s) ->
`facts.json` (every number), `size_model.json`, `UNSTABLE.md` (every failed fact, one line each).
Research only. Trading is OFF. Nothing here is a strategy and nothing was switched on.

**ADR** = the average RTH range of the last 20 days (09:30-16:00). It was ~240 pts in 2021-24, ~350 pts in 2025-26 and ~650 pts
now (Dec 2026). Sizes are given in ADR units so they stay true as NQ's price changes. "0.30 ADR" = ~105 pts at a 350-pt ADR.

## Honest summary
- **1,856 facts measured, 233 stable (13%).** Most of the stable ones are simple base rates (how often, when, how far).
- Of 1,616 "condition changes the odds" facts, **83 are stable**. With shuffled conditions only 1-9 pass (avg 6), so about
  **1 in 14 of the 83 could still be luck.**
- **Not stable (do not use):** NQ vs ES divergence ("SMT"), any trend / mean-reversion pattern in 5-60 min returns, the VIX regime
  changing the day's size relative to its 20-day average, the open type predicting the close, a big first hour predicting the
  rest of the day, and event days being bigger (true in 2021-24, gone in 2025-26).
- The market is close to a coin flip on *direction*. What is stable is **where** and **when**: which levels get reached, which
  part of the day holds the high or low, and how levels behave **after an open-drive**.

---

## 1. What to read BEFORE the open (known at 09:30)

| # | Fact | LEARN | CHECK |
|---|---|---|---|
| 1 | Today's RTH range vs the 20-day average (ADR): 25th / 50th / 75th percentile | 0.72 / 0.93 / 1.20 ADR | 0.70 / 0.91 / 1.25 ADR |
| 2 | Same for the full 18:00-17:00 day (median) | 1.13 ADR | 1.22 ADR |
| 3 | Big overnight (ON range in the top third, > 0.72 ADR): RTH range median | 1.08 ADR (normal 0.93) | 1.03 ADR (normal 0.91) |
| 4 | Gap UP (> 0.1 ADR): prior-day HIGH touched | 59% (normal 45%) | 63% (normal 47%) |
| 5 | Gap DOWN: prior-day HIGH touched | 26% (normal 45%) | 21% (normal 47%) |
| 6 | Gap DOWN: prior-day LOW touched | 61% (normal 43%) | 57% (normal 36%) |
| 7 | Gap UP: prior-day LOW touched | 25% (normal 43%) | 20% (normal 36%) |
| 8 | Open ABOVE the prior-day high: prior-day LOW touched | 14% | 8% |
| 9 | Open BELOW the prior-day low: prior-day HIGH touched | 6% | 10% |
| 10 | Small gap (within 0.1 ADR): prior close touched | 94% | 93% |
| 11 | Gap up / gap down: prior close touched (gap filled) | 54% / 55% | 49% / 48% |
| 12 | Gap UP: overnight high touched | 81% (normal 65%) | 72% (normal 60%) |
| 13 | Gap DOWN: overnight low touched | 73% (normal 62%) | 69% (normal 54%) |
| 14 | London (02:00-08:00) high OR low taken out in RTH | 100% | 99% |
| 15 | London high taken out: after gap down / open below the PDL | 55% / 48% (normal 73%) | 60% / 55% (normal 73%) |
| 16 | London low taken out: after gap up / gap down | 57% / 82% (normal 71%) | 56% / 80% (normal 66%) |
| 17 | London BOTH sides taken out | 43% | 40% |
| 18 | High-VIX regime (top third of the last year): prior-WEEK low touched | 26% (normal 18%) | 28% (normal 18%) |
| 19 | Low-VIX regime: prior-week low touched | 12% | 13% |

Plain reading: **the gap tells you which side of yesterday's range is in play.** After a gap down the prior-day high is reached only
~1 day in 4-5 and the low ~3 in 5; mirror after a gap up. A gap is filled only about half the time (a coin flip).

Size of the day: a model using VIX, VXN, VIX9D, overnight range and recent ranges explains ~half the day-to-day size in LEARN
(R2 0.52) and still 0.40 in CHECK (the plain 20-day average: 0.36 / 0.21), so it RANKS days well, **but its bands are NOT stable:**
in 2025-26 it over-called the size by ~13% (63% of CHECK days came in under its middle line, should be 50%). Use row 1's bands
(times the 20-day average), not the model's point numbers. The only band set that held its calibration is the plain 20-day one
for the full day. (Candidate 3 below.)

## 2. What to read in the FIRST HOUR (09:30-10:30)

| # | Fact | LEARN | CHECK |
|---|---|---|---|
| 20 | The first hour holds the day's high OR low | 78% | 82% |
| 21 | The first 30 minutes holds the high or low | 61% | 65% |
| 22 | The first hour holds BOTH (no break later) | 3% | 5% |
| 23 | Initial balance (first hour) broken on ONE side only / BOTH sides | 75% / 22% | 77% / 18% |
| 24 | First-hour range as a share of the final RTH range (median) | 59% | 64% |
| 25 | RTH high in the 09:30 bucket / 10:00 / 15:30 (last 30 min) | 30% / 9% / 21% | 31% / 9% / 16% |
| 26 | RTH low in the 09:30 bucket / 10:00 / 15:30 | 31% / 10% / 17% | 35% / 12% / 12% |
| 27 | 11:00-15:00 buckets: each holds the high or the low only | 3-7% | 2-7% |
| 28 | The rest of the day (10:30-16:00) moves the same way as the first hour | 56% | 54% |
| 29 | The 30-min range is broken on BOTH sides later | 39% | 35% |

**Open types** (first 30 min, mechanical Dalton): open-drive 17% / 18%, open-test-drive 36% / 35%, open-rejection-reverse 7% / 6%,
open-auction 41% / 41%. On an **open-drive** the opposite 30-min extreme is broken later only 38% / 27% of days (normal 47% / 41%),
and the London low (for any drive) is taken 60% / 60% (normal 71% / 66%); London both sides 26% / 26% (normal 43% / 40%).
What the open type does NOT tell you (unstable): whether the day closes in the drive's direction (60% / 59% vs 55% / 53%,
not significant), or a bigger / smaller day.

Plain reading: **the day's high or low is in the first hour 4 days out of 5, and the other extreme comes most often in the last
hour.** The middle of the day (11:00-15:00) rarely makes a new extreme. A strong first hour does NOT mean the rest of the day
follows (56% for any first hour, the same 57% / 56% for a big one).

## 3. Levels (first touch of the level in RTH, what the next 15 / 30 min do)

"Hold 30" = every 5-min close for 30 min stays beyond the level (a real break). "Reject 30" = back on the side it came from after
30 min. The rest is chop. "Follow" = the median extra move in the next hour, in ADR units.

| Level | Touched | Hold 30 | Reject 30 | Follow after a hold / after a reject |
|---|---|---|---|---|
| Prior-day high | 45% / 47% | 26% / 26% | 46% / 49% | 0.34 / 0.38 ; 0.30 / 0.30 ADR |
| Prior-day low | 43% / 36% | 23% / 27% | 48% / 51% | (unstable) ; 0.38 / 0.34 |
| Prior close | 63% / 55% | 22% / 18% | 47% / 54% | 0.39 / 0.32 ; 0.33 / 0.36 |
| Overnight high | 65% / 60% | 24% / 26% | 47% / 49% | 0.36 / 0.31 ; 0.34 / 0.33 |
| Overnight low | 62% / 54% | 24% / 18% | 47% / 51% | 0.42 / 0.50 ; 0.35 / 0.35 |
| RTH open (retest from 09:35) | 83% / 79% | 21% / 20% | 51% / 50% | 0.44 / 0.44 ; 0.37 / 0.35 |
| VWAP (from 10:00) | 93% / 94% | 19% / 21% | 52% / 51% | 0.39 / 0.42 ; 0.34 / 0.29 |
| IB high (from 10:30) | 61% / 61% | 26% / 21% | 43% / 50% | 0.27 / 0.27 ; 0.23 / 0.22 |
| IB low (from 10:30) | 58% / 52% | 23% / 18% | 46% / 53% | (unstable) ; 0.28 / 0.27 |
| Week open | 39% / 34% | 27% / 24% | (unstable) | 0.43 / 0.39 ; 0.34 / 0.36 |
| Prior-week high | 23% / 21% | 19% / 22% | 51% / 53% | (unstable) ; 0.24 / 0.29 |
| Prior-week low | 18% / 18% | 24% / 31% | 48% / 48% | (unstable) ; 0.43 / 0.42 |
| Round 100 above / below the open | 72% / 78%, 72% / 78% | 22% / 27%, 23% / 24% | 47% / 45%, 47% / 50% | ~0.40-0.51 ; ~0.35-0.37 |

Plain reading: **at the first touch, a level rejects about half the time and truly breaks only 1 time in 4-5.** That is the
normal rate for every level, so no level is "magic" on its own. What changes the odds is the open type:

| # | After an OPEN-DRIVE (known at 10:00) | LEARN | CHECK |
|---|---|---|---|
| 30 | Overnight HIGH first touch holds 30 min | 46% (normal 24%) | 58% (normal 26%) |
| 31 | Overnight high rejects 30 / overnight low rejects 30 | 23% / 28% (normal 47% / 47%) | 25% / 24% (normal 49% / 51%) |
| 32 | Prior-day high holds 30 / rejects 30 | 43% / 24% (normal 26% / 46%) | 38% / 28% (normal 26% / 49%) |
| 33 | Round 100 above holds 30 / rejects 30 | 50% / 21% (normal 22% / 47%) | 70% / 9% (normal 27% / 45%) |
| 34 | Round 100 below holds 30 / rejects 30 | 52% / 18% (normal 23% / 47%) | 41% / 23% (normal 24% / 50%) |
| 35 | Prior close holds 15 / rejects 30 | 49% / 25% (normal 33% / 47%) | 45% / 34% (normal 28% / 54%) |
| 36 | RTH open retouched at all | 45% (normal 83%) | 33% (normal 79%) |

| # | Other stable level facts | LEARN | CHECK |
|---|---|---|---|
| 37 | OPEN-AUCTION day: RTH open retest rejects within 15 min | 60% (normal 50%) | 59% (normal 52%) |
| 38 | OPEN-AUCTION day: the prior-day high rejects 30 | 59% (normal 46%) | 55% (normal 49%) |
| 39 | Open-auction: overnight high rejects 15 | 54% (normal 47%) | 57% (normal 47%) |
| 40 | Open-rejection-reverse / test-drive: RTH open retouched | 100% / 90% | 100% / 88% |
| 41 | Open below the PDL: a rejection at the RTH open follows 0.48 ADR | (normal 0.37) | 0.46 (normal 0.35) |

Plain reading: **on an open-drive day levels in the way tend to BREAK (about twice the normal rate) and rarely reject; on an
open-auction day levels tend to REJECT.** Same idea as Dalton's "drive = initiative, auction = responsive", now measured.

## 4. Event days (CPI, NFP, FOMC vs normal days)

Too few days to be sure (CPI 37 / 22, NFP 36 / 21, FOMC 25 / 16). Only 3 facts held:
| # | Fact | LEARN | CHECK |
|---|---|---|---|
| 42 | NFP day: full-day range (median) | 1.25 ADR (normal 1.09) | 1.46 ADR (normal 1.21) |
| 43 | Any CPI / NFP / FOMC day: the first hour holds the high or low | 64% (normal 80%) | 73% (normal 83%) |
| 44 | Any event day: London BOTH sides taken in RTH | 56% (normal 42%) | 47% (normal 39%) |

Not stable: "event days are bigger" (RTH +24% in 2021-24, +5% in 2025-26), CPI bigger, FOMC's extreme at 14:00-15:00
(52% vs 17% in LEARN, 31% vs 15% in CHECK: same direction but only 16 CHECK days, watch it).

## 5. Trend vs mean reversion, NQ vs ES: nothing stable

- Autocorrelation of 5 / 15 / 30 / 60-min returns in Asia, London, NY AM, NY PM, all VIX regimes: every value is between -0.05 and
  +0.05 and none holds in both periods (London 30 min -0.040 / -0.020 is the closest, it misses the size rule by a hair).
  In plain words: **NQ has no reliable intraday momentum or reversal at a fixed clock scale.**
- NQ makes a new high (or low) of the day and ES does not ("SMT"): that extreme stays the day's extreme 5% / 8% of the time vs 8% /
  8% when both make it; the next hour is the same. **SMT divergence predicts nothing.** (ES only exists from 2025-04, so this used
  2025-04..12 vs 2026; at a prior-day high / low there were only 10-14 cases.)

---

## Unstable list (most-asked beliefs, one line each; all 1,623 in `UNSTABLE.md`)
- Event days have bigger ranges: +24% in LEARN, +5% in CHECK.
- CPI day range: 1.09 vs 0.91 ADR in LEARN, 0.87 in CHECK (sign flips).
- FOMC high/low made 14:00-15:00: 52% / 31% vs 17% / 15% (CHECK n 16).
- High-VIX regime = bigger day vs the 20-day average: 0.97 / 0.97 vs 0.93 / 0.91 (under 10%).
- Small overnight range = small day: 0.84 / 0.71 vs 0.93 / 0.91 (effect doubled in CHECK: direction holds, size does not).
- Open-drive closes in its direction: 60% / 59% vs 55% / 53% (not significant).
- Open-drive = trend-close day: 43% / 34% vs 35% / 30% (not significant).
- Big first hour continues the rest of the day: 57% / 56% vs 56% / 54% (no extra).
- Gap direction tells which comes first, high or low: 49-51% everywhere.
- Prior-day low follow-through after a break: changed between periods.
- 5 / 15 / 30 / 60-min momentum or reversal (any session, any VIX): none.
- NQ vs ES divergence at a new high / low or at the prior-day high / low: none.
- Size model bands (VIX-based): rank days well, but over-call 2025-26 by ~13%.

## Candidates for a proper test (not adopted; each needs the full strategy-test protocol)
1. **Open-drive level break (continuation).** Rule: 09:30-09:55 is an open-drive (open within 10% of the 30-min range from
   one end, 09:55 close in the far 25%). After 10:00, the first touch of the next level in the drive's direction (overnight
   high/low, prior-day high/low, round 100) that then closes beyond it for 15 min -> enter in the drive's direction at the next
   bar open, stop 1 tick beyond the 30-min opposite extreme, one target. Why: holds 30 min ~2x the normal rate (46-70% vs
   22-27%) and rejects half as often, in both periods. Note: the AMT lane rejected plain opening-drive trades; this is the
   narrower "level in the way breaks" version and must beat that.
2. **Open-auction fade of the RTH open.** Rule: open-auction day (none of the other three types); after 10:00, the first touch
   of the 09:30 open -> fade it (sell from below / buy from above), stop 1 tick beyond the 15-min extreme after the touch,
   target the 10:00-onward extreme. Why: rejects 60% / 59% vs 50% / 52%, follow-through ~0.32-0.38 ADR. Must be re-measured from
   10:00 only (this atlas counted touches from 09:35).
3. **Size bands for the daily read (not a trade).** Rule: day-range bands = the VIX model refit each month on a rolling 2 years
   (intercept drift fixed), scored forward on paper against the plain 20-day bands of row 1. Why: the model ranks days far
   better (R2 0.40 vs 0.21 in CHECK) but its fixed calibration drifted.
4. **Gap-side target realism (for discretionary targets).** Rule: on a gap-down day never target the prior-day high (reached 26%
   / 21%), on a gap-up day never the prior-day low (25% / 20%); target the same-side levels (63-82% reached). Test as a target
   filter on the paper reads, not on the live bots.

Costs if any of these is ever tested in $: $2.90 per micro round trip incl. 1 tick each side; MNQ = $2 a point.

## How this was measured (short)
NQ 5-min bars (TradingView NQ1! back-adjusted; the PC's MNQ chart after 2026-10-16), times = bar open, New York time. Full RTH
days only. Round 100s use the true (unadjusted) price. VIX regime = prior close vs the last year's terciles. Events =
`research/quant/events/calendar_verified.csv` (verified CPI / NFP / FOMC; PPI days are excluded from "normal"; earnings not used,
history starts 2023-12). Stability rule (fixed before running): n >= 30 (20 for events / ES), base rates within 7 pts or 20%,
conditions must move the odds >= 3 pts (z >= 2) in LEARN, the same way and 0.5x-2x as much in CHECK.
