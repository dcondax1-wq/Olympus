# Strategy Factory: the spec contract (v1, 2026-11-30)

PAPER RESEARCH ONLY. A spec is one small Python file. The factory (`tools/factory/run.py`) runs the owner's proof protocol on it
(CLAUDE.md hard rules + `.claude/skills/strategy-test/SKILL.md`) and writes a verdict card to `research/factory/<name>/`.

    python tools/factory/run.py tools/factory/specs/orb_breakout.py            # one spec
    python tools/factory/run.py tools/factory/specs/*.py --batch nightly       # a batch: Holm across all specs in it

Put new specs in `tools/factory/specs/<name>.py` (lower_snake, file name = `DESIGN["name"]`). Check `docs/TESTED_AND_REJECTED.md`
first; an idea already rejected needs a new angle written in `DESIGN["new_angle"]`.

## 1. What a spec file must expose

```python
DESIGN = {                       # written BEFORE any run; the factory freezes a hash of it in the card (pre-registration)
    "name": "orb_breakout",      # = file name
    "hypothesis": "one sentence: why this should make money on NQ futures",
    "new_angle": "",             # only if a similar idea is in TESTED_AND_REJECTED.md
    "symbol": "NQ",              # NQ (MNQ $2/pt) | ES (MES $5/pt) | GC / MGC etc. only if data/<SYM>_<tf>.csv exists
    "tf": "5m",                  # bar size handed to signals(): 5m (2021-11 ->) | 1m (2026 only) | 15m | 1h
    "risk_usd": 250,             # $ risked per trade at the stop (size follows the stop; qty = floor(risk / per-micro risk))
    "entry_slip_ticks": 1,       # market entries; limit entries get 0 (filled only if price trades 1 tick through)
    "flat_by": "15:55",          # ET; any open trade is closed at the close of the last bar before this
    "variants": [{}],            # PRE-REGISTERED param dicts (max 12). The factory picks ONE on 2026 Jan-Jun only.
    "expect_trades_week": 3,     # what you expect (owner rule: 2-4 a week)
}

def signals(day_bars, context, params) -> list[dict]:
    ...
```

### `day_bars` (one CME session: 18:00 ET prior evening -> 17:00 ET)
A dict of numpy arrays, same length, in time order:
`t` (bar OPEN, unix seconds UTC), `o h l c v`, `mod` (ET minute of day of the bar open, 0-1439), plus `date` (str yyyy-mm-dd).

### `context`
| key | what |
|---|---|
| `date` | session date yyyy-mm-dd, `dow` 0=Mon |
| `prev` | prior session dict `{open, high, low, close, rth_high, rth_low, rth_close}` (None on the first day) |
| `daily` | list of the last 30 prior sessions' dicts (same keys), oldest first |
| `atr_d` | 14-session ATR of prior sessions (points) |
| `vix_prev` | prior day VIX close (None if missing) |
| `other` | dict of other symbols' `day_bars` for the same session if loaded (`DESIGN["other_symbols"] = ["ES"]`) |

### Each entry returned by `signals()`
```python
{"i": 37,               # index of the SIGNAL bar in day_bars (decided at its close)
 "dir": 1,              # 1 long, -1 short
 "stop": 18450.25,      # price; owner rule: 1 tick beyond the swept / structural extreme
 "target": 18520.0,     # price or None (then exit = time / flat_by)
 "entry": None,         # None = market at the open of bar i+1; a price = limit, valid `limit_bars` bars from i+1
 "limit_bars": 6,       # optional
 "exit_mod": None,      # optional ET minute-of-day time exit (e.g. 11*60)
 "tag": "long_orb"}     # optional free text, shows up in trades.csv
```
Rules the factory enforces (a broken rule = the spec gets verdict NO with the reason):
- **No look-ahead:** the factory re-runs `signals()` on `day_bars` cut right after bar `i` and the entry must still be there with the
  same dir / stop / target. Use only bars `<= i` to decide.
- Stop on the wrong side of the entry = trade skipped (counted). One position at a time per spec; entries while in a trade are skipped.
- Same-bar stop + target touch = the STOP is taken (pessimistic).
- Guards like `if len(bars) < N: return []` must not hide a signal that a cut day would still need: the check cuts the day at
  every signal (the example `vwap_fade` tripped this with `< 8` where its first signal bar needs only 7).
- Speed: the whole 2021-26 run of one spec takes ~1 s for a numpy spec; keep `signals()` vectorised or a short loop.

## 2. What the factory does (no knobs: same for every spec)
- **Data:** futures only (`data/<SYM>_<tf>.csv`: TradingView NQ1!/ES1! exports, NinjaTrader bars). No Yahoo, no CFD.
- **Costs** (`engine/costs.py`): $1.90 per micro round trip, entry slip `entry_slip_ticks` (market), stop / time exits 2 ticks,
  a target fills only if price trades 1 tick through it. MNQ $2/pt, MES $5/pt.
- **Splits:** PICK = 2026 Jan-Jun (the variant with the best net $ there; nothing else is looked at); CHECK = 2026 Jul-Nov;
  REF = 2021-25 where bars exist (NQ 5m from 2021-11, ES 5m from 2025-04).
- **Numbers per split:** trades, trades/week, win %, PF, net $, $/month, max DD $, avg $ a trade.
- **Evals:** rolling MFFU Builder 50K (target $3,000, $2,000 EOD trailing, lock at +$100) and Builder 25K ($1,500 / $1,000), a new eval
  started on every session (`engine/analytics.simulate_eval`): pass %, fail %, median sessions to pass. Owner prices $91.80 / $63:
  cost per pass = price / pass rate.
- **Placebo:** 500 runs that keep every trade's time, stop distance and target distance but flip the direction at random;
  p = share of placebo runs with net $ >= the real net on CHECK + REF (the hold-out). Holm across every spec in the batch.
- **Portfolio:** correlation of the spec's daily $ with LIT, ATLAS and BLITZ daily $ (stored backtest books, fixed $ risk) on each
  split, and whether LIT+ATLAS+spec has a better daily Sharpe AND a better net / max DD than LIT+ATLAS on Jul-Nov and 2021-25
  ("adds"). The books cache (`research/factory/_books.json`, rebuild `python tools/factory/books.py`, needs numba) ends 2026-10-16.

## 3. Verdict card (`research/factory/<name>/CARD.md` + `card.json` + `trades.csv`)
- **PASS** = PICK net > 0 and PF >= 1.2, CHECK net > 0 and PF >= 1.1, REF net > 0 and PF >= 1.05 (if REF has bars),
  1.5-5 trades/week on CHECK, Holm-adjusted placebo p < 0.05, no look-ahead, and it ADDS to the LIT+ATLAS book.
  A PASS is still only a yes/no card for the owner (live money is his call).
- **WATCH** = PICK and CHECK both net > 0 with PF >= 1.1 but misses one of: REF, Holm, trades/week, adds.
- **NO** = anything else. A NO in a batch gets a ready line for `docs/TESTED_AND_REJECTED.md` in the batch report.

Batch report: `research/factory/_batch/<tag>.md` / `.json` (one row per spec, Holm p, verdict).

## 4. Minimal spec (copy this)
```python
import numpy as np
DESIGN = {"name": "my_idea", "hypothesis": "...", "symbol": "NQ", "tf": "5m", "risk_usd": 250,
          "entry_slip_ticks": 1, "flat_by": "15:55", "variants": [{"k": 1.0}, {"k": 1.5}], "expect_trades_week": 3}

def signals(day_bars, context, params):
    m = day_bars["mod"]
    rth = np.where((m >= 9 * 60 + 30) & (m < 16 * 60))[0]
    if len(rth) < 2:
        return []
    i = rth[0]
    return [{"i": int(i), "dir": 1, "stop": day_bars["l"][i] - 0.25, "target": None}]
```
Tests for the factory: `python -X utf8 -m tests.test_factory` (or `python tests/run_area.py factory`).
Example batch result: `research/factory/_batch/example.md` (ORB and VWAP fade: both NO, matching the earlier lane-A / idea-mill rejections).
