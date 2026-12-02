"""End-of-day grade of the Market Brain (brain-live 2026-12-02): runs every hub grader on one finished day and writes ONE small
file the phone reads, tools/web_public/nq/hubs/today_grade.json ("today the brain called 9 of 13 right"). Read-only on data.

    python -X utf8 tools/hubs/grade_all.py                     the latest finished day in data/
    python -X utf8 tools/hubs/grade_all.py --day 2026-11-25    one day
    python -X utf8 tools/hubs/grade_all.py --print             print, write nothing

Counted = only the calls the hubs PROVED beat a naive guess out of sample (the brain's honest score card):
  dayplan      every yes/no piece with edge (side called right) + the range pieces with edge (inside the middle half)
  intermarket  the range forecast inside its 80% band (regime + direction do not beat naive: listed, never counted)
  liquidity    the named draw level reached (the call is "reached" when its P >= 50%, else "not reached")
  news         each release's p80 move band held, at 15 and 60 min
A grader that fails (data missing, day not in its data) is listed with its error and counts nothing. Never raises.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "today_grade.json")


def _r(x, n=0):
    try:
        return round(float(x), n) if n else int(round(float(x)))
    except (TypeError, ValueError):
        return None


def dayplan_part(g: dict) -> dict:
    items = []
    for _k, p in (g.get("pieces") or {}).items():
        if not isinstance(p, dict) or "skip" in p or p.get("hit") is None or p.get("edge") is False:
            continue
        if isinstance(p.get("q"), list) and len(p["q"]) == 3:
            items.append({"name": p.get("name"), "call": f"{_r(p['q'][0])}-{_r(p['q'][2])} pts", "got": f"{_r(p.get('y'))} pts",
                          "hit": bool(p["hit"])})
        elif isinstance(p.get("p"), (int, float)):
            yes = p["p"] >= 0.5
            items.append({"name": p.get("name"), "call": f"{'yes' if yes else 'no'} ({_r(p['p'] * 100)}%)",
                          "got": "yes" if p.get("y") == 1 else "no", "hit": bool(p["hit"])})
    return {"items": items}


def intermarket_part(g: dict) -> dict:
    items, note = [], "regime and direction calls do not beat a naive guess: not counted"
    band = g.get("range_band")
    if isinstance(band, list) and len(band) == 2 and g.get("range_in_band") is not None:
        items.append({"name": "Day range in its 80% band", "call": f"{_r(band[0])}-{_r(band[1])} pts (~{_r(g.get('range_fc'))})",
                      "got": f"{_r(g.get('range_actual'))} pts", "hit": bool(g["range_in_band"])})
    return {"items": items, "note": note}


def liquidity_part(g: dict) -> dict:
    d = g.get("draw")
    items = []
    if isinstance(d, dict) and d.get("reached") is not None and isinstance(d.get("p"), (int, float)):
        yes = d["p"] >= 0.5
        items.append({"name": f"Draw to {d.get('name')} {d.get('price')}", "call": f"{'reached' if yes else 'not reached'} ({_r(d['p'] * 100)}%)",
                      "got": "reached" if d["reached"] else "not reached", "hit": bool(d["reached"]) == yes})
    note = None
    if g.get("touched") is not None and g.get("expected_touched") is not None:
        note = f"{g['touched']} of {g.get('levels')} levels touched (model expected {g['expected_touched']})"
    return {"items": items, "note": note}


def news_part(g: dict) -> dict:
    items = []
    for e in g.get("events") or []:
        for h in (15, 60):
            b = e.get(f"h{h}")
            if isinstance(b, dict) and b.get("in80") is not None:
                items.append({"name": f"{e.get('time')} {e.get('name')}: {h}-min run", "call": f"under {_r(b.get('p80'))} pts (4 in 5)",
                              "got": f"{_r(b.get('real'))} pts", "hit": bool(b["in80"])})
    return {"items": items, "note": None if g.get("events") else "no release on the calendar that day"}


TITLES = {"dayplan": "Day plan", "intermarket": "Other markets", "liquidity": "Liquidity", "news": "News"}


def _latest_day() -> str | None:
    try:
        import dayplan_model as M
        full = M.day_table(M.load_bars())
        done = full[full["y_rth_rng"].notna()]
        return done["day"].iloc[-1].isoformat()
    except Exception:  # noqa: BLE001
        return None


def _run(hid: str, day: str):
    if hid == "dayplan":
        import grade_dayplan as G
        import dayplan_model as M
        edge = {}
        sp = os.path.join(ROOT, "research", "dayplan", "score.json")
        if os.path.exists(sp):
            with open(sp, encoding="utf-8") as fh:
                edge = {k: v.get("edge", False) for k, v in json.load(fh).items()}
        return G.grade(day, edge=edge or None), dayplan_part
    if hid == "intermarket":
        import grade_intermarket as G
        return G.grade(day), intermarket_part
    if hid == "liquidity":
        import grade_liquidity as G
        return G.grade(day), liquidity_part
    import grade_news as G
    return G.grade(day), news_part


def combine(day: str, parts: dict, now: float | None = None) -> dict:
    """parts = {hub id: grader dict or {"error": ...}} -> the today_grade.json shape (pure: tested without data)."""
    fns = {"dayplan": dayplan_part, "intermarket": intermarket_part, "liquidity": liquidity_part, "news": news_part}
    hubs, right, calls = [], 0, 0
    for hid in ("dayplan", "liquidity", "intermarket", "news"):
        g = parts.get(hid)
        row = {"id": hid, "title": TITLES[hid], "right": 0, "calls": 0, "items": []}
        if not isinstance(g, dict) or g.get("error"):
            row["note"] = f"not graded: {str((g or {}).get('error') or 'no result')[:100]}"
        else:
            try:
                p = fns[hid](g)
            except Exception as e:  # noqa: BLE001
                p = {"items": [], "note": f"not graded: {e.__class__.__name__}"}
            row["items"] = p["items"]
            row["right"] = sum(1 for x in p["items"] if x["hit"])
            row["calls"] = len(p["items"])
            if p.get("note"):
                row["note"] = p["note"]
        right += row["right"]
        calls += row["calls"]
        hubs.append(row)
    stamp = dt.datetime.fromtimestamp(now if now is not None else time.time(), dt.timezone.utc).astimezone().isoformat(timespec="seconds")
    return {"id": "today_grade", "day": day, "asof": stamp, "right": right, "calls": calls,
            "text": f"the brain called {right} of {calls} right" if calls else "no scored calls",
            "note": "Only calls proven to beat a naive guess out of sample count. Direction is a coin flip and is never graded as a call.",
            "hubs": hubs, "src": "tools/hubs/grade_all.py"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="grade every Market Brain hub on one finished day -> nq/hubs/today_grade.json")
    ap.add_argument("--day", default=None)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--print", action="store_true", dest="just_print")
    a = ap.parse_args(argv)
    day = a.day or _latest_day()
    if not day:
        print("no finished day in the data")
        return 1
    parts = {}
    for hid in ("dayplan", "intermarket", "liquidity", "news"):
        try:
            g, _ = _run(hid, day)
            parts[hid] = g
        except Exception as e:  # noqa: BLE001
            parts[hid] = {"error": f"{e.__class__.__name__}: {str(e)[:80]}"}
    res = combine(day, parts)
    s = json.dumps(res, ensure_ascii=False, indent=1, default=str)
    if a.just_print:
        print(s)
        return 0
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(s + "\n")
    os.replace(tmp, a.out)
    print(f"{day}: {res['text']} -> {os.path.relpath(a.out, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
