"""What the crowd expected before each inflation and jobs report (wave 12-26, lane d-macro), for the Release days hub.

Kalshi's public, read-only market data (no key, no login, no order). Before every report people trade "will it be above X?" at several X; the
last prices before the market shuts (about 5 minutes before the news) add up to the number the crowd expected. The same record holds the
figure as FIRST printed, which today's official tables no longer show for jobs.

  crowd    the chance of "above X" at each X (last trade; put in falling order when a stale price breaks it), then the average of that ladder;
           the open ends count half a step beyond the last X. None when fewer than 3 X traded or the ladder misses the middle (no X with a
           chance over 50% or none under).
  first    the printed figure (expiration value).
Settled months never change; a run stops at the newest month on file: tools/hubs/release_crowd.json.

    python -X utf8 tools/hubs/release_crowd.py      # 4 to 10 requests, one at a time
    python -X utf8 tools/hubs/release_crowd.py --old   # once: the reports before Dec 2022 as well
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.hubs import macro_core as M  # noqa: E402

API = "https://api.elections.kalshi.com/trade-api/v2"
OUT = os.path.join(M.HERE, "release_crowd.json")
SERIES = {"cpi": "KXCPI", "core": "KXCPICORE", "jobs": "KXPAYROLLS"}         # core = inflation without food and energy
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}


class Busy(Exception):
    """the source asked us to slow down and still says so after the waits: stop, keep what we have, go on next time"""


def get(path: str) -> dict:
    for i in range(15):
        try:
            time.sleep(1.2)
            return json.loads(M.fetch(API + path, 40))
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            try:
                wait = float(e.headers.get("x-ratelimit-reset") or 30)          # the source says how long until there is room again
            except ValueError:
                wait = 30
            time.sleep(min(60, wait) + 1 + 0.7 * (i % 5))
    raise Busy(path)


def month_of(event: str) -> str | None:
    m = re.search(r"-(\d\d)([A-Z]{3})", event)
    return "20%s-%02d" % (m[1], MON[m[2]]) if m and m[2] in MON else None


def falling(p: list) -> list:
    """the closest falling ladder (pool neighbours that break the order)"""
    out = []
    for v in p:
        out.append([v, 1])
        while len(out) > 1 and out[-2][0] < out[-1][0]:
            b, a = out.pop(), out.pop(); out.append([(a[0] * a[1] + b[0] * b[1]) / (a[1] + b[1]), a[1] + b[1]])
    return [v for v, n in out for _ in range(n)]


def expected(ladder: list, unit: float = 0.0) -> float | None:
    """ladder = [[X, chance above X]] -> the average the crowd's prices add up to. unit = the step the figure is printed in: inflation comes in
    tenths, so "above 0.3 but not above 0.4" is exactly 0.4, half a step over the middle of the two"""
    q = sorted(ladder)
    if len(q) < 3:
        return None
    x, p = [a for a, _ in q], falling([b for _, b in q])
    if p[0] < 0.5 or p[-1] > 0.5:
        return None
    lo, hi = x[1] - x[0], x[-1] - x[-2]
    e = (1 - p[0]) * (x[0] - lo / 2) + p[-1] * (x[-1] + hi / 2)
    return e + sum((p[i] - p[i + 1]) * (x[i] + x[i + 1]) / 2 for i in range(len(x) - 1)) + unit / 2


def figure(s) -> float | None:
    m = re.search(r"-?\d[\d,]*\.?\d*", str(s or ""))
    return float(m[0].replace(",", "")) if m else None


def read_event(kind: str, ev: str, ms: list) -> dict | None:
    ms = [m for m in ms if m.get("strike_type") == "greater" and m.get("result") in ("yes", "no") and m.get("floor_strike") is not None]
    traded = [m for m in ms if float(m.get("volume_fp") or m.get("volume") or 0) > 0]
    fig = next((figure(m.get("expiration_value")) for m in ms if figure(m.get("expiration_value")) is not None), None)
    if not ms:
        return None
    e = expected([[float(m["floor_strike"]), float(m["last_price_dollars"])] for m in traded], 0 if kind == "jobs" else 0.1)
    k = 1000 if kind == "jobs" else 1                                     # jobs in thousands
    yes, no = [float(m["floor_strike"]) for m in ms if m["result"] == "yes"], [float(m["floor_strike"]) for m in ms if m["result"] == "no"]
    ok = fig is not None and (not yes or fig > max(yes) - 1e-9) and (not no or fig <= min(no) + 1e-9)      # the figure must agree with how the bets were paid
    return {"exp": None if e is None else round(e / k, 1 if kind == "jobs" else 3), "first": fig / k if ok else None, "n": len(traded), "closed": max(m["close_time"] for m in ms), "ev": ev}


def coming(kind: str, today: str) -> dict | None:
    """the next report still open for bets: what its prices add up to right now (the middle of the best bid and ask)"""
    by = {}
    for m in get("/markets?status=open&limit=1000&series_ticker=" + SERIES[kind]).get("markets") or []:
        b, a = float(m.get("yes_bid_dollars") or 0), float(m.get("yes_ask_dollars") or 1)
        if m.get("strike_type") == "greater" and m.get("floor_strike") is not None and m["close_time"][:10] >= today and a - b <= 0.15:       # a wide gap is no opinion
            by.setdefault((m["close_time"], m["event_ticker"]), []).append([float(m["floor_strike"]), (a + b) / 2])
    for (close, ev), q in sorted(by.items())[:1]:
        e = expected(q, 0 if kind == "jobs" else 0.1)
        return None if e is None else {"month": month_of(ev), "exp": round(e / 1000) if kind == "jobs" else round(e, 2), "n": len(q), "day": close[:10], "asof": today}
    return None


def pages(path: str, stop: str) -> list:
    """every market of a series, newest first, until the months we already have"""
    out, cur = [], ""
    for _ in range(40):
        d = get(path + ("&cursor=" + cur if cur else ""))
        ms = d.get("markets") or []; out += ms; cur = d.get("cursor") or ""
        if not cur or not ms or (month_of(ms[-1]["event_ticker"]) or "9") < stop:
            break
    return out


OLD = {"cpi": ("CPI",), "core": ("CPICORE",), "jobs": ("PAYROLLS", "PAYROLL")}      # the names before the current series


def older(first: str = "2021-10", last: str = "2022-11") -> None:
    """once: the months before the current series, one report at a time (the source has no list of them). Old records carry X only in the name
    (CPICORE-22SEP-T0.5) and were all "above X": the payouts must agree with that, or the month has no figure"""
    out = M.load(OUT, {}) or {}
    try:
        for kind, names in OLD.items():
            have = out.setdefault(kind, {})
            for i in range(int(first[:4]) * 12 + int(first[5:]) - 1, int(last[:4]) * 12 + int(last[5:])):
                m = "%d-%02d" % (i // 12, i % 12 + 1)
                if m in have:
                    continue
                for nm in names:
                    ev = "%s-%s%s" % (nm, m[2:4], [a for a, b in MON.items() if b == i % 12 + 1][0])
                    ms = []
                    for q in get("/historical/markets?limit=200&event_ticker=" + ev).get("markets") or []:
                        x = re.search(r"-T(-?[\d.]+)$", q["ticker"])
                        if x:
                            ms.append(dict(q, strike_type="greater", floor_strike=float(x[1])))
                    r = read_event(kind, ev, ms) if ms else None
                    print(ev, len(ms), r and (r["exp"], r["first"], r["closed"][:10]), flush=True)
                    if r:
                        have[m] = r; break
            out[kind] = dict(sorted(have.items()))
    except (Busy, OSError, ValueError) as e:
        print("stopped, what came stays:", e)
    M.save(OUT, out)


def refresh() -> dict:
    out = M.load(OUT, {}) or {}
    out["src"] = "Kalshi public market data: the last prices before each report, and the figure as first printed"
    for kind, ser in SERIES.items():
        have = out.setdefault(kind, {})
        stop = max(have) if len(have) > 30 else "2021-01"
        by = {}
        try:
            for path in ("/markets?status=settled&limit=1000&series_ticker=", "/historical/markets?limit=1000&series_ticker="):
                for m in pages(path + ser, stop):
                    by.setdefault(m["event_ticker"], {})[m["ticker"]] = m
        except (Busy, OSError, ValueError) as e:
            print("Kalshi stopped answering, the months on file stay:", e)
        for ev, ms in by.items():
            if ev in {q["ev"] for q in have.values()}:
                continue
            r, m = read_event(kind, ev, list(ms.values())), month_of(ev)
            if r and m and (m not in have or r["n"] > have[m]["n"]):
                have[m] = r
        out[kind] = dict(sorted(have.items()))
    was, out["next"] = out.get("next") or {}, {}
    for kind in SERIES:
        try:
            q = coming(kind, time.strftime("%Y-%m-%d", time.gmtime()))
            if q:
                out["next"][kind] = q
        except (Busy, OSError, ValueError) as e:
            print("no new forecast for the next %s report, the last one stays:" % kind, e)
            if was.get(kind):                                                 # release_build drops it once its day has passed
                out["next"][kind] = was[kind]
    M.save(OUT, out)
    return out


if __name__ == "__main__":
    if "--old" in sys.argv:
        older()
    o = refresh()
    for k in SERIES:
        r = [x for x in o[k].values() if x["exp"] is not None and x["first"] is not None]
        print(k, len(o[k]), "months,", len(r), "with both figures")
