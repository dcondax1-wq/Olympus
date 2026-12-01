# BLITZ night lane (2026-12-01): higher PF without fewer trades? Pre-registration

PAPER RESEARCH ONLY. Nothing live touched; nothing in the repo checkout edited; blitz_rehearsal.json not touched.
Written BEFORE any variant was run. Numbers seen before writing: research/blitzmore/results.json (today's BLITZ: 2026 H1 PF 1.63
$912/mo, Jul-Nov PF 1.41 $662/mo, 2021-25 PF 1.06 $89/mo, 8.2-8.7 trades/week) and docs/TESTED_AND_REJECTED.md.

## Engine, data, costs
- Today's rule, ported in research/blitzmore/blitzmore.py `sim` (parity with tools/blitz25k_lib = engine/blitz.py checked there,
  re-checked at the top of results.json here): 14-day noise band around the 09:30 open, checks at 11:00 ... 15:30 (30 min), prior-range
  filter >= 0.8, stop 1.5 x ATR14 of 5m bars, trail 1.5R after +1R, out after 30 min, max 6 a day, -3R day stop, flat 15:55.
- Data: 2026 on NQ 1m (data/NQ_1m.csv: 2025-12-29 .. 2026-11-27, TradingView to Oct 16 then the PC's NinjaTrader bars).
  2021-25 on NQ 5m (no 1m before 2026; same rule on 5m bars, as every earlier BLITZ study). ES 5m starts 2025-04 only, so no ES idea.
- $150 risk a trade (1..20 micros), $1.90 a micro round trip, 1 tick on the entry and every stop / market exit; +1 tick each side
  sensitivity ($1.00 more a micro).
- Spans: PICK = 2026 Jan-Jun; CHECK = 2026 Jul-Nov 27 AND 2021-11..2025 (each year 2022-25 shown).

## The owner's list, checked against TESTED_AND_REJECTED first
- "Only trade with the higher-timeframe bias": daily-trend aligned (blitzmore M6), pre-9:30 bias machine / overnight direction
  (biasfilter 2026-11-28), 15m / 1h BOS filters (blitz-25k 2026-10-29) are REJECTED. NOT rejected for BLITZ: the WEEKLY bias -> B1 / B2.
- "Skip the first / last 15 minutes": BLITZ's first check is 11:00 and its last entry is 15:31 with flat at 15:55, so it never trades
  09:30-09:45 or 15:45-16:00 already. Run once as S0 to prove it is a no-op (not counted).
- "Dynamic target from the 1m ATR": fixed 2R (M11) and liquidity targets rejected; a 1m-ATR target is new -> B3.
- "Stop beyond the last swing": REJECTED (blitz-25k 2026-10-29: last 1m / 5m swing, the move's low, caps). Not re-run.
- "Max 2 losses a day": REJECTED family (blitzmore M2 2-loss pause, pillars V4 one loser and done, -3R day stop already). Not re-run.
- Added from the momentum-breakout literature (volume confirms a breakout): relative volume of the move -> B4 (new for BLITZ; the
  BLITZ first-hour-volume SIZE tilt and the PDH/PDL climax-volume gate were different rules).

## Variants (5 counted, Holm over 5; each = today's rule with ONE change, B5 the only combination)
- B1 weekly bias filter: skip a break against the prior ISO week's RTH direction (sign of the last RTH close of the prior week minus
  the first 09:30 open of the prior week, from NQ 5m for every span; no prior week = keep).
- B2 weekly bias SIZE (keeps every trade): $225 risk with the weekly bias, $75 against (no bias = $150).
- B3 dynamic target from the 1m ATR: target = fill +/- k x ATR14(1m) at the signal bar; trail / time exit unchanged. k is fixed by a
  formula on the PICK span only: k = 1.5 x median(stop pts / ATR14(1m)) over 2026 Jan-Jun signals, so the median target = 1.5R.
  2021-25 has no 1m: the 1m ATR there = ATR14(5m) x median(ATR14(1m) / ATR5) over Jan-Jun signals (so it is ~a fixed 1.5R there; said up front).
- B4 relative volume of the move: take the break only when the volume of the 30 minutes into the check is >= the mean of the same
  30-minute window over the prior 14 sessions (same timeframe bars). Volume seam: PC bars after 2026-10-16 carry MNQ volume; they are
  divided by the ratio of median RTH day volume (20 sessions after / 20 before the seam) before any comparison.
- B5 combination of every B1-B4 that survives PICK + CHECK (none -> = today, counted anyway).
- S0 (not counted) no entry 09:30-09:45 / 15:45-16:00: must equal today trade for trade.

## Scores per span
trades/week, win %, PF, net $, $/month, max DD $, +1-tick PF and $/month, MFFU Builder 25K / Rapid EOD 25K / 50K 40-session pass % /
fail % / median sessions to pass (research/moretrades span_stats, daily level, $150 a trade), each year 2022-25 $/month,
walk-forward vs today (research/blitzv2 walk).
Significance: sign-flip permutation (20,000) of the daily $ difference variant - today over every session 2021-11..2026-11, one-sided;
Holm over the 5. Placebo: filters (B1, B4) vs 500 random skips of the same share per span; B2 vs 500 shuffles of the with / against
labels; reported as the percentile of the variant's $/month.

## Verdict rules (fixed now)
- PICK (Jan-Jun 2026): PF > today's PF AND $/month >= today's.
- CHECK: Jul-Nov 2026 PF > today's AND $/month >= today's; 2021-25 $/month >= today's AND > 0.
- Trades: >= 75% of today's trades/week in every span (owner: "without fewer trades"). BLITZ is ~8/week, outside the 2-4 band
  for a stand-alone pillar; it is judged as an add-on lane as before.
- +1 tick: PF > 1.0 in all three spans.
- PASS = PICK + CHECK + trades + tick + Holm p <= 0.05 + 25K and 50K eval pass not lower and fail not higher in both 2026 halves.
- WATCH = PICK + CHECK + trades + tick but Holm > 0.05 (paper watch only, no card).
- NO = anything else. PASS would still only be a yes/no card for the owner, after BLITZ's own 40-trade paper gate.
