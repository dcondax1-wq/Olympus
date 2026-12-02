# Factory round 3: pre-registration (2026-12-02, written and committed BEFORE any P&L run)

PAPER RESEARCH ONLY. Nothing here changes live_model*.json, the live strategy or sizing.

Goal: families that trade hours/days LIT (London 02-08, 79%) and ATLAS (NY morning) leave empty, built on the
Market Brain facts (range is forecastable, which levels get taken is forecastable, direction is not, gap-to-settle
fill rates by size, equal highs get run more than they hold). CPI first-move fades were NOT re-run (news playbook
2026-11-26 already rejected spike fade / first-move hold; and ~0.25 trades/week).

Protocol (no knobs per family): `python tools/factory/run.py <6 specs> --batch factory3-2026-12-02` (NQ 5m futures,
$250 risk, size follows the stop, $1.90/micro RT + 1 tick entry slip + 2 ticks stop/time exit, targets need 1 tick
through, same-bar stop+target = stop). Variant picked on 2026 Jan-Jun ONLY by net $; checked on Jul-Nov 2026 and
2021-25; 500-run direction-flip placebo on the hold-outs, Holm across the 6 families. Gates = research/factory/SPEC.md.

Extra numbers fixed now (tools/factory3_extra.py): stress = +1 tick entry and +1 tick exit per micro ($1.00/micro
more); 25K eval pass speed alone (factory) and as a third bot sharing the ATLAS 25K (ATLAS book + family daily $,
rolling Builder 25K, books end 2026-10-16) vs ATLAS alone; daily-$ correlation with LIT / ATLAS.

Round PASS for the owner = factory PASS (better than nothing on both 2026 halves AND 2021-25, Holm p < 0.05, adds to
LIT+ATLAS, |corr| with LIT and ATLAS < 0.3). A pass only becomes a yes/no paper-shadow proposal.

Range thresholds for the two exhaustion families (k) were set from the 2021-23 distribution of range-used / ADR at
10:30 (median 0.66, p75 0.86) and 13:30 (median 0.83, p75 1.05) only (no P&L looked at), to get ~2 trades/week.

| family | window ET | design hash | variants |
|---|---|---|---|
| `pm_eqh_run` | 13:30-15:15 | af11dd8ae879 | [{"tol": 0.03, "minrr": 1.0}, {"tol": 0.03, "minrr": 2.0}, {"tol": 0.06, "minrr": 1.0}, {"tol": 0.06, "minrr": 2.0}] |
| `pm_room_level_draw` | 13:30-15:15 | 9ea6da0db644 | [{"stop": "other", "minrr": 1.0}, {"stop": "other", "minrr": 1.5}, {"stop": "mid", "minrr": 1.0}, {"stop": "mid", "minrr": 1.5}] |
| `lc_room_level_draw` | 10:30-11:30 | 7b50219ef2ca | [{"stop": "other", "minrr": 1.0}, {"stop": "other", "minrr": 1.5}, {"stop": "mid", "minrr": 1.0}, {"stop": "mid", "minrr": 1.5}] |
| `lc_exhaustion_sweep` | 10:30-11:30 | 2cfac202dbb2 | [{"k": 0.7, "tgt": "mid"}, {"k": 0.7, "tgt": "2r"}, {"k": 0.85, "tgt": "mid"}, {"k": 0.85, "tgt": "2r"}] |
| `pm_exhaustion_sweep` | 13:30-15:25 | 743dd16f4766 | [{"k": 0.85, "tgt": "mid"}, {"k": 0.85, "tgt": "2r"}, {"k": 1.0, "tgt": "mid"}, {"k": 1.0, "tgt": "2r"}] |
| `sunday_gap_settle` | Sun 18:15/18:30 -> 02:00 | 822952b47df3 | [{"g": [0.05, 0.25], "bars": 3}, {"g": [0.05, 0.25], "bars": 6}, {"g": [0.1, 0.5], "bars": 3}, {"g": [0.1, 0.5], "bars": 6}] |

## pm_eqh_run

- Hypothesis: Equal highs / lows get run more often than they hold (Market Brain 2026-12-02); when the day's RTH equal highs (lows) are still untaken at 13:30-15:15, the day still has range room to reach them and a 5m bar pushes toward them, price runs the pool. Stop 1 tick beyond the push's structure low (high), one target = the pool (fills only if it trades 1 tick through, i.e. the pool is really run).
- New angle: Equal highs/lows were only used as TARGETS for LIT/ATLAS (dol-targets / dol-engine 2026-12-01); never as an afternoon entry family of their own, and never gated on range room.
- Spec: `tools/factory/specs/pm_eqh_run.py`

## pm_room_level_draw

- Hypothesis: Day range is forecastable and which prior levels get taken is forecastable (Market Brain 2026-12-02), direction is not: so trade only TOWARD the nearest untaken level (prior-day high/low, overnight high/low) when the day still has range room (14-day ADR minus range so far) to reach it. At 13:30-15:15 a 5m close beyond the 12:30-13:30 range toward that level starts the draw; stop 1 tick beyond the base range's other side (or its middle), one target = the level.
- New angle: midday_range_break (rejected) traded the lunch break in the MORNING's direction with an R target; here direction and target come only from the nearest untaken level inside the remaining range room (no trend guess).
- Spec: `tools/factory/specs/pm_room_level_draw.py`

## lc_room_level_draw

- Hypothesis: Day range is forecastable and which prior levels get taken is forecastable (Market Brain 2026-12-02), direction is not: so trade only TOWARD the nearest untaken level (prior-day high/low, overnight high/low) when the day still has range room (14-day ADR minus range so far) to reach it. At 10:30-11:30 (the London close) a 5m close beyond the 09:30-10:30 initial-balance range toward that level starts the draw; stop 1 tick beyond the base range's other side (or its middle), one target = the level.
- New angle: IB breakouts (edge hunt lane A, popular classic, rejected) traded every IB break with R targets; here direction and target come only from the nearest untaken level inside the remaining range room (no trend guess).
- Spec: `tools/factory/specs/lc_room_level_draw.py`

## lc_exhaustion_sweep

- Hypothesis: Day range is forecastable (Market Brain 2026-12-02): once the session (18:00 ->) has already travelled k x the 14-day ADR, a new session extreme made at 10:30-11:30 (London close, European desks square up) that closes back inside is a stop run with no room left to extend; fade it. Stop 1 tick beyond the sweep bar's extreme, one target (session midpoint, or 2R).
- New angle: LIT fades London liquidity sweeps with no range gate (79% of trades 02-08); DAPHNE / ICT sweep fades used prior levels. Here the swept level is the day's own extreme and the gate is 'range room used up' (ADR multiple), only at the London close.
- Spec: `tools/factory/specs/lc_exhaustion_sweep.py`

## pm_exhaustion_sweep

- Hypothesis: Day range is forecastable (Market Brain 2026-12-02): once the session (18:00 ->) has already travelled k x the 14-day ADR, a new session extreme made at 13:30-15:25 (NY afternoon) that closes back inside is a stop run with no room left to extend; fade it. Stop 1 tick beyond the sweep bar's extreme, one target (session midpoint, or 2R).
- New angle: LIT fades London liquidity sweeps with no range gate (79% of trades 02-08); DAPHNE / ICT sweep fades used prior levels. Here the swept level is the day's own extreme and the gate is 'range room used up' (ADR multiple), only in the NY afternoon (last-half-hour reversal at 15:30+ was rejected separately).
- Spec: `tools/factory/specs/pm_exhaustion_sweep.py`

## sunday_gap_settle

- Hypothesis: Gaps back to the prior settle are forecastable by size (Market Brain 2026-12-02: < 0.1 ADR 91% fill, 0.25-0.5 ADR 46%). At the Sunday 18:00 reopen, a gap of g x ADR from Friday's 16:00 settle that has not filled after the first 15 / 30 minutes is faded back to the settle. Stop 1 tick beyond the gap-side extreme of the Sunday open so far, one target = Friday's settle, time exit 02:00 ET (before LIT's London window).
- New angle: monday_weekend_gap (rejected) traded Monday's 09:30 RTH gap; third-strategy hunt faded the weekday 16-17 post-close move at the 18:00 reopen. The Sunday-evening weekend gap to settle, sized by ADR, was not tested.
- Spec: `tools/factory/specs/sunday_gap_settle.py`

