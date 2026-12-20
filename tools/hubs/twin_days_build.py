"""Twin days data (day-1219-hubs): the past NQ sessions whose shape is closest to the last finished session, and what the market did
the session after each one. -> tools/web_public/nq/hubs/twin_days.json for the Data hub 'Twin days'.

    python -X utf8 tools/hubs/twin_days_build.py
    python -X utf8 tools/hubs/twin_days_build.py --out path/twin_days.json --k 5

Bars: data/NQ_15m.csv (CME NQ1! futures, epoch seconds). A session = 18:00 ET to 17:00 ET, named by its end date. Its shape = the
close every 30 min minus the session open, in units of the 20-session average range (so a quiet year and a wild year compare). Twins =
the k past sessions with the smallest RMS distance to the last session's shape (only sessions before it). "Next" = the session right
after each twin, on the same scale, so it can be drawn as the ghost that peels off.

Honest score (walk-forward, only past sessions as candidates): for every session since 2022, did the twins' majority (next session up or
down) call the real next session right? Stored next to 'always up' so the phone can say whether it beats a coin. Context, never a signal.
Market data only (no account, no bot). Run by tools/hubs/nightly.py (step "datahubs"); checked by tests/test_hub_gamma_build.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "data", "NQ_15m.csv")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "twin_days.json")
EVENTS = os.path.join(ROOT, "data", "news", "events.csv")          # FOMC / CPI / jobs / PPI ... (engine/news_official.py, official sites)
EARN = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "earnings.json")   # the 8 heavyweights' report dates (earnings_build.py)
ET = ZoneInfo("America/New_York")
FLAT = 0.1                       # a next session that moved less than a tenth of a normal day's range is "flat"
STEPS = 46                       # 30-min closes in a 23-hour session (18:00 -> 17:00 ET)
ATR_N = 20


def sessions_from_bars(rows) -> list:
    """rows: iterable of (epoch, o, h, l, c) -> [{"d", "o", "h", "l", "c", "path": [46 closes or None]}] in date order."""
    out, cur = [], None
    for t, o, h, l, c in rows:
        e = dt.datetime.fromtimestamp(t, ET)
        mins = e.hour * 60 + e.minute
        day = (e.date() + dt.timedelta(days=1)) if mins >= 18 * 60 else e.date()
        if e.hour == 17:
            continue                                     # the daily break
        if day.weekday() >= 5:
            continue
        if cur is None or cur["d"] != day.isoformat():
            cur = {"d": day.isoformat(), "o": o, "h": h, "l": l, "c": c, "slots": [None] * STEPS, "n": 0}
            out.append(cur)
        cur["h"], cur["l"], cur["c"] = max(cur["h"], h), min(cur["l"], l), c
        cur["n"] += 1
        since = (mins - 18 * 60) % (24 * 60) + 15         # minutes from 18:00 to this bar's close
        k = min(STEPS - 1, max(0, (since - 1) // 30))
        cur["slots"][k] = c
    good = []
    for s in out:
        if s["n"] < 70:                                   # holidays / half days / holes: not a full session
            continue
        p, last = [], s["o"]
        for v in s["slots"]:
            last = v if v is not None else last
            p.append(last)
        good.append({"d": s["d"], "o": s["o"], "h": s["h"], "l": s["l"], "c": s["c"], "path": p})
    return good


def read_bars(path: str):
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                yield int(float(r["time"])), float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])
            except (KeyError, TypeError, ValueError):
                continue


def shapes(sess: list) -> list:
    """Each session's path minus its open, over the 20-session average range before it (None for the first 20)."""
    out = []
    for i, s in enumerate(sess):
        if i < ATR_N:
            out.append(None)
            continue
        atr = sum(x["h"] - x["l"] for x in sess[i - ATR_N:i]) / ATR_N
        out.append({"atr": atr, "v": [(p - s["o"]) / atr for p in s["path"]]} if atr > 0 else None)
    return out


def _dist(a, b) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) / len(a))


def twins_for(i: int, sess: list, sh: list, k: int) -> list:
    """The k closest earlier sessions to session i that have a next session (also earlier than i). -> [(dist, j)]."""
    me = sh[i]["v"]
    c = [(_dist(me, sh[j]["v"]), j) for j in range(ATR_N, i - 1) if sh[j] and sh[j + 1]]
    c.sort()
    return c[:k]


def score(sess: list, sh: list, k: int, since: str = "2022-01-01", recent_n: int = 20) -> dict:
    """Walk-forward: twins' majority next-session direction vs the real one. Also: the last `recent_n` calls one by one, the last 60,
    and the rate by how strongly the twins agreed (5-0, 4-1, 3-2 for k = 5)."""
    hits = tries = up = 0
    rows, agree = [], {}
    for i in range(ATR_N + 60, len(sess) - 1):
        if sess[i]["d"] < since or not sh[i] or not sh[i + 1]:
            continue
        tw = twins_for(i, sess, sh, k)
        if len(tw) < k:
            continue
        ups = sum(1 for _, j in tw if sess[j + 1]["c"] > sess[j + 1]["o"])
        real = sess[i + 1]["c"] > sess[i + 1]["o"]
        call = ups * 2 > k
        tries += 1
        up += real
        hits += call == real
        key = f"{max(ups, k - ups)}-{min(ups, k - ups)}"
        a = agree.setdefault(key, [0, 0])
        a[0] += call == real
        a[1] += 1
        rows.append({"d": sess[i + 1]["d"], "call": "up" if call else "down", "real": "up" if real else "down", "right": call == real})
    last60 = rows[-60:]
    return {"hits": hits, "tries": tries, "always_up": up, "since": since,
            "last60": [sum(r["right"] for r in last60), len(last60)], "recent": rows[-recent_n:],
            "agree": {kk: agree[kk] for kk in sorted(agree, reverse=True)},
            "what": "Walk-forward since " + since[:4] + ": the twins' majority (next session up or down) vs what happened; only "
                    "sessions before each day were candidates. 'Always up' is the naive call."}


def read_events(path: str = EVENTS, earn_path: str = EARN) -> dict:
    """date -> short plain names of that day's scheduled releases (official calendar + the 8 heavyweights' reports). {} when missing."""
    out: dict = {}

    def add(d, name):
        lst = out.setdefault(d, [])
        if name not in lst:
            lst.append(name)
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                d, ev = (r.get("date") or "").strip(), (r.get("event") or "").strip()
                if not d or not ev or (r.get("impact") or "high").strip().lower() != "high":
                    continue
                add(d, short_event(ev))
    except OSError:
        pass
    try:
        with open(earn_path, encoding="utf-8") as fh:
            for c in json.load(fh).get("cos", []):
                for iso in c.get("releases") or []:
                    add(iso[:10], f"{c.get('tick')} report")
    except (OSError, ValueError, AttributeError):
        pass
    return out


def short_event(ev: str) -> str:
    e = ev.lower()
    for key, name in (("fomc minutes", "Fed minutes"), ("fomc", "Fed decision"), ("non-farm", "Jobs report"), ("payroll", "Jobs report"),
                      ("core cpi", "CPI"), ("cpi", "CPI"), ("ppi", "PPI"), ("pce", "PCE"), ("gdp", "GDP"), ("ism", "ISM"),
                      ("unemployment claims", "Jobless claims"), ("jolts", "Job openings"), ("retail sales", "Retail sales")):
        if key in e:
            return name
    return ev.split("(")[0].strip()[:28]


def build(sess: list, k: int = 5, do_score: bool = True, events: dict | None = None) -> dict:
    sh = shapes(sess)
    events = read_events() if events is None else events
    i = len(sess) - 1
    while i > ATR_N and not sh[i]:
        i -= 1
    if i <= ATR_N + k + 2:
        raise ValueError("not enough sessions")
    me, atr = sh[i], sh[i]["atr"]
    tw = twins_for(i, sess, sh, k)
    twins = []
    for d, j in tw:
        nx = sess[j + 1]
        nv = sh[j + 1]["v"]
        twins.append({"d": sess[j]["d"], "sim": round(max(0.0, 1 - d / 0.8) * 100), "rms": round(d, 3),
                      "path": [round(x, 3) for x in sh[j]["v"]],
                      "next_d": nx["d"], "next": [round(x, 3) for x in nv],
                      "next_move": round(nv[-1], 3), "next_hi": round(max(nv), 3), "next_lo": round(min(nv), 3),
                      "dow": dt.date.fromisoformat(sess[j]["d"]).strftime("%a"),
                      "day_pts": round(sess[j]["c"] - sess[j]["o"]), "day_rng": round(sess[j]["h"] - sess[j]["l"]),
                      "events": events.get(sess[j]["d"], [])[:4], "next_events": events.get(nx["d"], [])[:4],
                      "next_dir": "flat" if abs(nv[-1]) < FLAT else ("up" if nv[-1] > 0 else "down")})
    ups = sum(1 for t in twins if t["next_move"] > 0)
    bar = {x: sum(1 for t in twins if t["next_dir"] == x) for x in ("up", "flat", "down")}
    moves = sorted(t["next_move"] for t in twins)
    med = moves[len(moves) // 2]
    s = sess[i]
    out = {
        "id": "twin_days", "v": 1, "asof": s["d"], "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "src": "data/NQ_15m.csv (CME NQ1! futures)", "unit": "path = 30-min closes minus the session open, in 20-session average ranges",
        "today": {"d": s["d"], "atr": round(atr, 2), "open": s["o"], "close": s["c"], "move": round(me["v"][-1], 3),
                  "path": [round(x, 3) for x in me["v"]], "events": events.get(s["d"], [])[:4]},
        "twins": twins,
        "verdict": {"up": ups, "n": len(twins), "median_move": med, "median_pts": round(med * atr), "bar": bar, "flat_under": FLAT,
                    "say": (f"{ups} of {len(twins)} twins went up the next session" if ups * 2 > len(twins)
                            else f"{len(twins) - ups} of {len(twins)} twins went down the next session")},
    }
    if do_score:
        out["score"] = score(sess, sh, k)
    out["headline"] = headline(out)
    return out


def headline(d: dict) -> str:
    """One plain sentence for the shared strip: what the twins say today and how much to trust it."""
    v, sc = d["verdict"], d.get("score") or {}
    b, n = v["bar"], v["n"]
    lead = max(("up", "down", "flat"), key=lambda x: (b[x], x == "flat"))
    said = (f"{b[lead]} of {n} look-alike days " + {"up": "rose", "down": "fell", "flat": "went nowhere"}[lead] + " the next session")
    if b[lead] * 2 <= n:
        said = f"The {n} look-alike days were mixed ({b['up']} up, {b['down']} down, {b['flat']} flat) the next session"
    if sc.get("tries"):
        return said + f"; their calls have been right {round(100 * sc['hits'] / sc['tries'])}% of the time, about a coin flip, so context only."
    return said + "; context only."


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="NQ twin sessions -> nq/hubs/twin_days.json")
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--k", type=int, default=5)
    a = ap.parse_args(argv)
    try:
        d = build(sessions_from_bars(read_bars(a.src)), a.k)
    except (OSError, ValueError) as e:
        print(f"twin days: not built ({e})")
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, separators=(",", ":"))
    os.replace(tmp, a.out)
    sc = d.get("score") or {}
    print(f"twin days: {d['asof']} -> twins {', '.join(t['d'] for t in d['twins'])}; {d['verdict']['say']}; "
          f"walk-forward {sc.get('hits')}/{sc.get('tries')} (always up {sc.get('always_up')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
