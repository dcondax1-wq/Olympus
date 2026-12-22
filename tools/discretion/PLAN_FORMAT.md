# Daily discretion plan: format and grading rules

Owner 2026-12-22: "study discretion, learning how the market moves". This is the honest test of it. **Paper only: trading
is OFF and nothing here places an order.**

Every trading day, before 09:30 ET, Claude writes a **conditional** NQ plan and commits it (the commit time is the proof
there was no hindsight). The next morning `tools/discretion/grade.py` scores it mechanically on 1-minute bars, and
`tools/discretion/scorecard.py` keeps the running total. Verdict after ~30 graded days.

```
python tools/discretion/plan.py 2026-12-22         check a plan before committing it
python tools/discretion/grade.py                   grade every plan that has bars now ("not graded yet" = come back later)
python tools/discretion/scorecard.py               print + write research/discretion/SCORECARD.md
```

## The file

`research/discretion/journal/<YYYY-MM-DD>.plan.json` (files named `EXAMPLE-*` are never counted):

```json
{
 "date": "2026-12-22",
 "written_at_et": "2026-12-22 08:45",
 "read": "Plain words: what happened yesterday / overnight, the levels that matter, what would change my mind.",
 "bias": "long",
 "expected_rth_range_pts": [250, 400],
 "max_trades": 2,
 "trades": [
  {"id": "A", "side": "long",
   "trigger": {"type": "pullback_to", "level": 21500, "from": "09:30", "until": "11:00"},
   "stop": 21460, "target": 21600,
   "why": "Yesterday's high, first test from above."}
 ]
}
```

| Field | Rule |
|---|---|
| `date` | the CME trading date (a weekday with a session) |
| `written_at_et` | `YYYY-MM-DD HH:MM` ET; before 09:30 ET that day AND before the earliest trigger window |
| `read` | short plain text, required |
| `bias` | `long` / `short` / `neutral` / `stand_aside` (stand_aside = `trades: []`) |
| `expected_rth_range_pts` | `[lo, hi]` points, 0 < lo <= hi: the 09:30-16:00 high minus low |
| `max_trades` | 1-3 fills at most (0-3 for stand_aside); up to 6 trades may be listed as scenarios |
| `trades[].id` | unique text |
| `trades[].side` | `long` / `short`, must match the trigger (table below) |
| `trigger.level`, `stop`, `target` | numbers on the 0.25 tick grid; long: stop < level < target; short: target < level < stop |
| `trigger.from`, `trigger.until` | `HH:MM` ET, from < until, inside the trading day 18:00 (evening before) -> 16:10. The window covers bars stamped `from` up to but not including `until`. An `HH:MM` at/after 18:00 is the evening before |
| `why` | plain words, required |

## Triggers (exactly these 5)

| Type | Side | Fires on the first bar in the window that... | Entry (1 tick slippage) |
|---|---|---|---|
| `break_above` | long | has high >= level + 1 tick | level + 1 tick; if the bar opened above the level: its open + 1 tick |
| `break_below` | short | has low <= level - 1 tick | level - 1 tick; if the bar opened below: its open - 1 tick |
| `pullback_to` | either | touches the level (long: low <= level, short: high >= level). The window's first bar must OPEN above the level (long) / below it (short), else the setup is void ("setup_not_met") | level 1 tick worse (never the better gap price) |
| `reclaim_above` | long | CLOSES above the level after some bar in the window traded 1 tick below it (the same bar may do both) | that bar's close + 1 tick |
| `reclaim_below` | short | CLOSES below the level after some bar in the window traded 1 tick above it | that bar's close - 1 tick |

## How a day is graded (deterministic, conservative)

- Bars: `data/NQ_1m.csv`, unix seconds UTC, bar OPEN stamps, ET = America/New_York (same as `engine/data.py`). Since
  2026-10-16 the rows come from the PC's MNQ chart (same prices, MNQ wicks; `data/SEAMS.md`).
- **One position at a time, at most `max_trades` fills.** Triggers are handled in time order; inside one bar break /
  pullback come before reclaim (which fires at the close), then plan order.
- A trigger that fires on a bar while a position is open (its entry bar through its exit bar) is **skipped for good**
  ("skipped_overlap"); one that fires after `max_trades` fills is "skipped_max_trades"; one that fires at/after the last
  entry minute (15:55 ET; 15 min before an early close) is "past_entry_cut". A window that ends without a fire is
  "not_triggered".
- **Exits:** stop and target are checked from the bar AFTER the entry bar. On the entry bar of a break / pullback only the
  stop counts (if the bar's range reaches the stop, it is a loss: we cannot know the order inside the bar). If one bar holds
  both stop and target, **the stop wins**. A stop gapped through fills at that bar's open; a target fills at the target,
  never better. A fill already at/past the target exits at once (costs only).
- **End of day:** still open = out at the close of the bar stamped 15:54 (i.e. at 15:55 ET). Early-close days: 5 min
  before the halt (Christmas Eve 2026: halt 13:15, out at 13:10; last entry 13:00). From `engine/cme_calendar`.
- **Money per 1 MNQ:** points x $2 minus $2.90 round trip.
- **Range:** actual RTH range (09:30 -> 16:00, or the halt) vs the band: `hit`, `too_high` (forecast above actual),
  `too_low` (forecast below actual).
- **Bias:** RTH close vs RTH open. long = closed up, short = closed down, neutral = moved less than 25% of the day's range
  from the open; stand_aside is not scored.
- **Proof:** the last git commit that touched the plan must be authored before its deadline (the earliest trigger window or
  09:30 ET, whichever is first) and the file unchanged since. Only `ok` plans count on the scorecard; `late`,
  `not_committed`, `changed_after_commit` are listed apart. `shallow_history` = a shallow clone whose history stops above
  the plan's commit (this repo gets ~300 commits a day): `git fetch --deepen=600`, then `grade.py` again (a no-argument
  run retries those days). The proof is stored in the result, so it is checked once.
- A day whose bars are not in the file yet: "not graded yet", nothing written, exit 0. Re-run the next morning after the
  data pull.

Result: `research/discretion/journal/<date>.result.json` (session facts, range / bias verdicts, every trade's status,
entry / exit bar times, points, R, $).
