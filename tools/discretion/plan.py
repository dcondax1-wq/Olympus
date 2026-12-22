"""Daily discretionary NQ plan: format, time helpers and validator (owner 2026-12-22 "study discretion"; paper only).

    python tools/discretion/plan.py research/discretion/journal/2026-12-22.plan.json     check one plan (exit 1 on errors)

A plan is research/discretion/journal/<YYYY-MM-DD>.plan.json, written and committed before 09:30 ET (format:
tools/discretion/PLAN_FORMAT.md). tools/discretion/grade.py grades it on data/NQ_1m.csv the next morning.
All clock times are ET wall clock (America/New_York). A trading date D runs 18:00 ET on the evening before -> 17:00 ET on D;
an "HH:MM" at or after 18:00 means the evening before D.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import cme_calendar as CAL  # noqa: E402  (no heavy imports: zoneinfo only)

ET = ZoneInfo("America/New_York")
TICK = 0.25
JOURNAL = os.path.join(ROOT, "research", "discretion", "journal")

BIASES = ("long", "short", "neutral", "stand_aside")
SIDES = ("long", "short")
# trigger type -> the side it must have (None = either side)
TRIGGERS = {"break_above": "long", "break_below": "short", "pullback_to": None,
            "reclaim_above": "long", "reclaim_below": "short"}
SESSION_OPEN = 18 * 60          # 18:00 ET the evening before = session minute 0
LAST_TIME = 16 * 60 + 10        # 16:10 ET: the latest "from" / "until" (MFFU flat time)
RTH_OPEN = 9 * 60 + 30
MAX_TRADES_LISTED = 6
TOP_KEYS = {"date", "written_at_et", "read", "bias", "expected_rth_range_pts", "max_trades", "trades"}
TRADE_KEYS = {"id", "side", "trigger", "stop", "target", "why"}
TRIGGER_KEYS = {"type", "level", "from", "until"}
_HHMM = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_WRITTEN = re.compile(r"^\d{4}-\d{2}-\d{2} ([01]\d|2[0-3]):[0-5]\d$")


class PlanError(ValueError):
    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


def hhmm_to_mod(s: str) -> int:
    """'HH:MM' -> ET minute of the clock day (0..1439)."""
    m = _HHMM.match(str(s))
    if not m:
        raise ValueError(f"bad time {s!r} (want HH:MM, 24-hour ET)")
    return int(s[:2]) * 60 + int(s[3:])


def mod_to_smin(mod: int) -> int:
    """ET minute of the clock day -> session minute (minutes since 18:00 ET the evening before)."""
    return mod - SESSION_OPEN if mod >= SESSION_OPEN else mod + (24 * 60 - SESSION_OPEN)


def smin_to_hhmm(smin: int) -> str:
    mod = (smin + SESSION_OPEN) % (24 * 60)
    return f"{mod // 60:02d}:{mod % 60:02d}"


def at_et(day: dt.date, hhmm: str) -> dt.datetime:
    """The ET datetime of an 'HH:MM' on trading date `day` (18:00-23:59 = the evening before)."""
    mod = hhmm_to_mod(hhmm)
    d = day - dt.timedelta(days=1) if mod >= SESSION_OPEN else day
    return dt.datetime(d.year, d.month, d.day, mod // 60, mod % 60, tzinfo=ET)


def parse_written(s: str) -> dt.datetime:
    if not _WRITTEN.match(str(s)):
        raise ValueError(f"written_at_et {s!r} must be 'YYYY-MM-DD HH:MM' (ET)")
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=ET)


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


def _on_tick(x) -> bool:
    return abs(float(x) / TICK - round(float(x) / TICK)) < 1e-9


def _sense_ok(side, level, stop, target) -> bool:
    return (stop < level < target) if side == "long" else (target < level < stop)


def validate(plan) -> tuple:
    """(errors, warnings): two lists of plain-word strings. No errors = gradeable."""
    errs, warns = [], []
    if not isinstance(plan, dict):
        return ["the plan must be a JSON object"], warns
    for k in sorted(TOP_KEYS - set(plan)):
        errs.append(f"missing '{k}'")
    for k in sorted(set(plan) - TOP_KEYS):
        warns.append(f"unknown key '{k}' (ignored)")
    day = None
    try:
        day = dt.date.fromisoformat(str(plan.get("date", "")))
        if day.weekday() >= 5:
            errs.append(f"date {day} is a weekend: no NQ session")
        elif CAL.full_closure(day):
            errs.append(f"date {day} is a CME full closure: no NQ session")
    except ValueError:
        errs.append(f"date {plan.get('date')!r} must be YYYY-MM-DD")
    written = None
    try:
        written = parse_written(plan.get("written_at_et", ""))
    except ValueError as e:
        errs.append(str(e))
    if not isinstance(plan.get("read"), str) or not plan.get("read", "").strip():
        errs.append("'read' must be a short non-empty text (the context in plain words)")
    elif len(plan["read"]) > 2000:
        errs.append("'read' is longer than 2000 characters: keep it short")
    bias = plan.get("bias")
    if bias not in BIASES:
        errs.append(f"bias {bias!r} must be one of {', '.join(BIASES)}")
    rng = plan.get("expected_rth_range_pts")
    if not (isinstance(rng, list) and len(rng) == 2 and all(_num(x) for x in rng) and 0 < rng[0] <= rng[1]):
        errs.append("expected_rth_range_pts must be [lo, hi] points with 0 < lo <= hi")
    mt = plan.get("max_trades")
    lo_mt = 0 if bias == "stand_aside" else 1
    if not (isinstance(mt, int) and not isinstance(mt, bool) and lo_mt <= mt <= 3):
        errs.append(f"max_trades must be a whole number {lo_mt}-3")
    trades = plan.get("trades")
    if not isinstance(trades, list):
        errs.append("'trades' must be a list (empty for stand_aside)")
        trades = []
    if bias == "stand_aside" and trades:
        errs.append("bias stand_aside means no trades: 'trades' must be []")
    if len(trades) > MAX_TRADES_LISTED:
        errs.append(f"at most {MAX_TRADES_LISTED} trades may be listed (max_trades caps the fills)")
    ids, earliest = set(), None
    for n, t in enumerate(trades):
        tag = f"trade {n + 1}"
        if not isinstance(t, dict):
            errs.append(f"{tag} must be an object")
            continue
        tid = t.get("id")
        if not isinstance(tid, str) or not tid.strip():
            errs.append(f"{tag}: 'id' must be a non-empty text")
        else:
            tag = f"trade '{tid}'"
            if tid in ids:
                errs.append(f"{tag}: duplicate id")
            ids.add(tid)
        for k in sorted(TRADE_KEYS - set(t)):
            errs.append(f"{tag}: missing '{k}'")
        for k in sorted(set(t) - TRADE_KEYS):
            warns.append(f"{tag}: unknown key '{k}' (ignored)")
        side = t.get("side")
        if side not in SIDES:
            errs.append(f"{tag}: side {side!r} must be long or short")
        if not isinstance(t.get("why"), str) or not t.get("why", "").strip():
            errs.append(f"{tag}: 'why' must say why in plain words")
        tr = t.get("trigger")
        if not isinstance(tr, dict):
            errs.append(f"{tag}: 'trigger' must be an object {{type, level, from, until}}")
            continue
        for k in sorted(TRIGGER_KEYS - set(tr)):
            errs.append(f"{tag}: trigger missing '{k}'")
        ttype = tr.get("type")
        if ttype not in TRIGGERS:
            errs.append(f"{tag}: trigger type {ttype!r} must be one of {', '.join(TRIGGERS)}")
        elif TRIGGERS[ttype] and side in SIDES and side != TRIGGERS[ttype]:
            errs.append(f"{tag}: {ttype} is a {TRIGGERS[ttype]} trigger, the side says {side}")
        prices_ok = True
        for k, v in (("trigger level", tr.get("level")), ("stop", t.get("stop")), ("target", t.get("target"))):
            if not _num(v):
                errs.append(f"{tag}: {k} must be a number")
                prices_ok = False
            elif not _on_tick(v):
                errs.append(f"{tag}: {k} {v} is not on the 0.25 tick grid")
        if prices_ok and side in SIDES and not _sense_ok(side, float(tr["level"]), float(t["stop"]), float(t["target"])):
            want = "stop < level < target" if side == "long" else "target < level < stop"
            errs.append(f"{tag}: a {side} needs {want} (stop on the losing side, target on the winning side)")
        smins = []
        for k in ("from", "until"):
            try:
                mod = hhmm_to_mod(tr.get(k, ""))
            except ValueError as e:
                errs.append(f"{tag}: trigger {k}: {e}")
                continue
            sm = mod_to_smin(mod)
            if sm > mod_to_smin(LAST_TIME):
                errs.append(f"{tag}: trigger {k} {tr[k]} is outside the 18:00-16:10 ET trading day")
            smins.append(sm)
        if len(smins) == 2:
            if smins[0] >= smins[1]:
                errs.append(f"{tag}: trigger from {tr['from']} must be before until {tr['until']}")
            else:
                if day is not None:
                    f_dt = at_et(day, tr["from"])
                    earliest = f_dt if earliest is None or f_dt < earliest else earliest
                if smins[1] <= mod_to_smin(RTH_OPEN):
                    warns.append(f"{tag}: the whole window is before the 09:30 open (overnight trade)")
                if day is not None and smins[0] >= mod_to_smin(CAL.entry_cut(day, 955)):
                    warns.append(f"{tag}: the window starts at or after the last entry minute: it can never fill")
    if written is not None and day is not None:
        open_dt = at_et(day, "09:30")
        if written >= open_dt:
            errs.append(f"written_at_et {plan['written_at_et']} must be before the 09:30 ET open of {day}")
        if earliest is not None and written >= earliest:
            errs.append(f"written_at_et {plan['written_at_et']} must be before the earliest trigger window "
                        f"({earliest.strftime('%Y-%m-%d %H:%M')} ET)")
        if written < open_dt - dt.timedelta(days=4):
            warns.append("written more than 4 days before the session")
    return errs, warns


def deadline(plan) -> dt.datetime:
    """The latest moment the plan may be committed: the earliest trigger window or 09:30 ET, whichever comes first."""
    day = dt.date.fromisoformat(plan["date"])
    out = at_et(day, "09:30")
    for t in plan.get("trades", []):
        out = min(out, at_et(day, t["trigger"]["from"]))
    return out


def load(path: str) -> tuple:
    """(plan, warnings); raises PlanError on a bad file or a plan with errors."""
    try:
        with open(path, encoding="utf-8") as f:
            plan = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise PlanError([f"cannot read {path}: {e}"])
    errs, warns = validate(plan)
    if errs:
        raise PlanError(errs)
    return plan, warns


def plan_path(date_or_path: str, journal: str = JOURNAL) -> str:
    if date_or_path.endswith(".json") or os.sep in date_or_path or "/" in date_or_path:
        return date_or_path
    return os.path.join(journal, f"{date_or_path}.plan.json")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 2
    bad = 0
    for a in argv:
        p = plan_path(a)
        try:
            _, warns = load(p)
            print(f"OK   {p}")
            for w in warns:
                print(f"     note: {w}")
        except PlanError as e:
            bad += 1
            print(f"BAD  {p}")
            for x in e.errors:
                print(f"     - {x}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
