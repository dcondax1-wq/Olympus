"""FRESHNESS SLA (ASC-088): one table of how old each published JSON may get, and an alarm when one is older.

The table is SLA (below) plus every CRONOS task file (tools/cronos/registry.py max_age_h, weekday hours). For each file the
newest honest time it states about itself is read (t / asof / built_at / generated_at / built / updated). A file that states
no time is "nodate" (waiting for data: never guessed, never counted as fresh). Statuses: fresh | stale | nodate | missing | sample (placeholder file).

    python tools/freshness.py                 print the table
    python tools/freshness.py --write         write tools/web_public/olympus/sla.json (the site reads it: olympus/asof.js)
    python tools/freshness.py --check         exit 1 when any file is a breach (stale, nodate or missing)
    python tools/freshness.py --root DIR --now EPOCH   (tests)

Ages count weekday hours when weekday is true (nightly jobs do not run on weekends), else calendar hours.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
ET = ZoneInfo("America/New_York")
PUBLIC = os.path.join(HERE, "web_public")
OUT_REL = "olympus/sla.json"
TIME_KEYS = ("t", "asof", "as_of", "built_at", "generated_at", "built", "made", "date", "updated")
NIGHTLY, WEEKLY, MONTHLY = 36.0, 5 * 24.0 + 36.0, 30 * 24.0

# path (relative to tools/web_public) -> (max age in hours, weekday hours?, label). CRONOS task files are added below.
SLA = {
    "nq/strategies.json": (WEEKLY, True, "Strategy research"),
    "nq/brief.json": (NIGHTLY, True, "NQ brief"),
    "nq/data_health.json": (NIGHTLY, True, "Data health"),
    "nq/bias.json": (NIGHTLY, True, "Daily bias"),
    "nq/core.json": (WEEKLY, True, "NQ core numbers"),
    "status_feed.json": (NIGHTLY, True, "PC status feed"),
    "trading/trades.json": (NIGHTLY, True, "Trades"),
    "colosseum/extra.json": (WEEKLY, True, "Colosseum"),
    "colosseum/fixture.json": (WEEKLY, True, "Colosseum"),
    "archive/index.json": (WEEKLY, True, "Archive"),
    "brain/learn.json": (WEEKLY, True, "Brain learning"),
    "kalshicity/edges.json": (NIGHTLY, False, "Kalshi edges"),
    "odeon/trades.json": (WEEKLY, True, "ODEON reels"),
    "olympus/people.json": (MONTHLY, False, "People roster"),
    "business/decisions.json": (WEEKLY * 2, False, "Decisions"),
    "business/fleet_plan.json": (MONTHLY, False, "Fleet plan"),
    "kalshi/k8.json": (WEEKLY, False, "Kalshi K8"),
    "nq/weekahead.json": (WEEKLY, True, "Week ahead"),
    "business/week.json": (WEEKLY, True, "Week review"),
    "jarvis/agents-now.json": (24.0, False, "Agents list"),
}


def table() -> dict:
    t = {k: {"max_h": v[0], "weekday": v[1], "label": v[2]} for k, v in SLA.items()}
    try:
        from tools.cronos.registry import TASKS
        for k in TASKS:
            for f in k.files:
                if f == "jarvis.json":
                    continue
                t.setdefault(f"{k.app}/{f}", {"max_h": k.max_age_h, "weekday": k.cadence != "frequent", "label": k.name})
    except Exception:
        pass
    return t


def parse_time(v):
    """epoch seconds from a number, an ISO string, 'YYYY-MM-DD HH:MM[ ET|UTC]' or 'YYYY-MM-DD' (noon-agnostic: end of that day); None if unreadable."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)) and math.isfinite(v) and v > 0:
        return float(v) / 1000 if v > 1e11 else float(v)
    if not isinstance(v, str):
        return None
    s = v.strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?)?\s*(Z|UTC|ET|EST|EDT|[+-]\d{2}:?\d{2})?$", s)
    if not m:
        return None
    y, mo, d, hh, mi, ss, tz = m.groups()
    try:
        if hh is None:
            return dt.datetime(int(y), int(mo), int(d), 23, 59, tzinfo=ET).timestamp()   # a date alone: the end of that day, ET (never later than it says)
        zone = ET if tz in ("ET", "EST", "EDT") else dt.timezone.utc
        if tz and re.match(r"[+-]", tz):
            sign = 1 if tz[0] == "+" else -1
            zone = dt.timezone(sign * dt.timedelta(hours=int(tz[1:3]), minutes=int(tz[-2:])))
        return dt.datetime(int(y), int(mo), int(d), int(hh), int(mi), int(ss or 0), tzinfo=zone).timestamp()
    except ValueError:
        return None


def file_time(obj):
    """the file's own stated time: the first of TIME_KEYS that parses (top level, then one level down in meta/generated blocks)."""
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        obj = {}
    if not isinstance(obj, dict):
        return None
    for scope in [obj] + [obj[k] for k in ("meta", "generated", "info") if isinstance(obj.get(k), dict)]:
        for k in TIME_KEYS:
            t = parse_time(scope.get(k))
            if t:
                return t
    return None


def age_hours(t, now, weekday):
    if t is None or now < t:
        return 0.0 if t is not None else None
    if weekday:
        from tools.cronos.fresh import business_hours
        return business_hours(t, now)
    return (now - t) / 3600.0


def evaluate(root=PUBLIC, now=None):
    now = float(now if now is not None else dt.datetime.now(dt.timezone.utc).timestamp())
    files, breaches = {}, 0
    for rel, s in sorted(table().items()):
        p = os.path.join(root, *rel.split("/"))
        row = {"label": s["label"], "max_h": round(s["max_h"], 1), "weekday": bool(s["weekday"]), "asof": None, "age_h": None}
        if not os.path.isfile(p):
            row["status"] = "missing"
        else:
            try:
                with open(p, encoding="utf-8") as fh:
                    obj = json.load(fh)
            except Exception:
                obj, row["status"] = None, "nodate"
            t = file_time(obj)
            if isinstance(obj, dict) and obj.get("sample") is True:
                row["status"] = "sample"          # placeholder numbers: never fresh, whatever date they carry
            elif t is None:
                row["status"] = "nodate"
            if row.get("status") is None:
                a = age_hours(t, now, s["weekday"])
                row.update(asof=dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), age_h=round(a, 1),
                           status="fresh" if a <= s["max_h"] else "stale")
        if row["status"] != "fresh":
            breaches += 1
        files[rel] = row
    return {"v": 1, "built": dt.datetime.fromtimestamp(now, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "breaches": breaches, "files": files}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=PUBLIC)
    ap.add_argument("--now", type=float, default=None)
    a = ap.parse_args(argv)
    rep = evaluate(a.root, a.now)
    if a.write:
        out = os.path.join(a.root, *OUT_REL.split("/"))
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=1, sort_keys=True)
            fh.write("\n")
    for rel, r in rep["files"].items():
        if r["status"] != "fresh" or not a.check:
            print(f"{r['status']:8} {rel:34} max {r['max_h']:>6}h  age {r['age_h']}  asof {r['asof']}")
    print(f"{rep['breaches']} breach(es) of {len(rep['files'])}")
    return 1 if a.check and rep["breaches"] else 0


if __name__ == "__main__":
    sys.exit(main())
