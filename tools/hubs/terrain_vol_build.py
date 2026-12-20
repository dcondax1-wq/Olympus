"""Data hubs 01 + 02 (day-1220-hubs-terrain, owner 12-20: "What else can you do to all the data hubs to make each one look better with
more information?" then "Build all hubs."): the files of Market terrain (nq/hubs/terrain.json) and Volatility weather (nq/hubs/vol.json).

  terrain  the expected range for the next session from VXN (price x VXN / 100 / sqrt(252): the options market's one-day move), the
           same band for each of the last 10 sessions (from the VXN close the evening before) and how often NQ stayed inside it
           (250 sessions); the newest session's overnight high / low (6 PM -> 9:30 AM ET) and opening range (9:30 -> 10:00 AM ET);
           weekday norms: the usual full-session range of each weekday (last 52 weeks) and the usual range by each hour of the session,
           so the page can say "today so far vs a usual Monday by this time".
  vol      the last 30 closes of VIX / VXN / VIX3M / VIX9D (fresh from CBOE's free daily history files, the data/ CSVs when CBOE does
           not answer), the term structure VIX9D -> VIX -> VIX3M in plain words (contango = calm curve, backwardation = fear now),
           the expected move, "when VXN was near today's level NQ's next day range was usually X to Y points" (2021 on), a storm
           level 0..1 from the VXN level, and a 5-session forecast (calm / breezy / stormy from the VXN level + that day's
           high-impact events in data/news/events.csv; CME holidays closed).

    python -X utf8 tools/hubs/terrain_vol_build.py                       # both files (fetches 4 small CBOE files)
    python -X utf8 tools/hubs/terrain_vol_build.py --hub vol --out X     # one hub (nightly.py: --out nq/hubs/<id>.json picks the hub)
    python -X utf8 tools/hubs/terrain_vol_build.py --offline             # no network: the data/ CSVs only

NQ = futures bars only (data/NQ_5m.csv, NinjaTrader / TradingView NQ1!), never Yahoo / CFD. Free public CBOE files, no key. Reads no
account file, imports nothing from the bot, writes no $ figure. A source it cannot read keeps the old file (nightly.py) and the page
shows the file's age. Each file has a plain one-sentence "headline". Tests: python -X utf8 -m tests.test_terrain_vol_build.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import io
import json
import math
import os
import statistics
import sys
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
ET = ZoneInfo("America/New_York")
UA = "Mozilla/5.0 (compatible; data-hub-builder/1.0)"
CBOE = ("https://cdn-api.cboe.com/api/global/us_indices/daily_prices/{n}_History.csv",
        "https://cdn.cboe.com/api/global/us_indices/daily_prices/{n}_History.csv")
WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WD_LONG = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SQ252 = math.sqrt(252)


# ---------------------------------------------------------------- small helpers
def q(xs: list, p: float) -> float | None:
    """The p-quantile (0..1) of xs, linear between points; None when empty."""
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def r1(x):
    return None if x is None else round(float(x), 1)


def expected_move(price: float, vol: float) -> float:
    """The options market's one-day move in points: price x vol / 100 / sqrt(252) (about 68% of days close inside it)."""
    return price * vol / 100.0 / SQ252


def session_day(t: int) -> str:
    """A CME session opens 6 PM ET and belongs to the next day (the bar at Sunday 18:00 is Monday's)."""
    return dt.datetime.fromtimestamp(t + 6 * 3600, ET).date().isoformat()


def et_min(t: int) -> int:
    e = dt.datetime.fromtimestamp(t, ET)
    return e.hour * 60 + e.minute


# ---------------------------------------------------------------- CME calendar (full closures / short days; no import of the bot)
def _easter(y: int) -> dt.date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7  # noqa: E741
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    return dt.date(y, mo, (h + l - 7 * m + 114) % 31 + 1)


def _nth(y, m, wd, n):
    d = dt.date(y, m, 1) + dt.timedelta(days=(wd - dt.date(y, m, 1).weekday()) % 7)
    if n > 0:
        return d + dt.timedelta(weeks=n - 1)
    last = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
    return last - dt.timedelta(days=(last.weekday() - wd) % 7)


def _observed(d: dt.date) -> dt.date:
    return d - dt.timedelta(days=1) if d.weekday() == 5 else d + dt.timedelta(days=1) if d.weekday() == 6 else d


def market_day(d: dt.date) -> str:
    """'closed' (weekend, New Year's Day, Good Friday, Christmas), 'short' (a US holiday, the day after Thanksgiving or Christmas Eve:
    CME stops early, about 1 PM ET) or 'open'."""
    y = d.year
    if d.weekday() >= 5 or d in (_observed(dt.date(y, 1, 1)), _observed(dt.date(y, 12, 25)), _easter(y) - dt.timedelta(days=2)):
        return "closed"
    short = {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _nth(y, 5, 0, -1), _observed(dt.date(y, 6, 19)), _observed(dt.date(y, 7, 4)),
             _nth(y, 9, 0, 1), _nth(y, 11, 3, 4), _nth(y, 11, 3, 4) + dt.timedelta(days=1), dt.date(y, 12, 24)}
    return "short" if d in short else "open"


# ---------------------------------------------------------------- sources
def read_closes(path: str, col: str = "close") -> dict:
    """data/<X>_1d.csv (date,...,close) or CBOE_vol_1d.csv (date,vix9d,vix3m,...) -> {iso: value}."""
    out = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    v = float(r.get(col) or "")
                except ValueError:
                    continue
                if v > 0 and r.get("date"):
                    out[r["date"][:10]] = v
    except OSError:
        pass
    return out


def cboe_parse(raw: bytes) -> dict:
    """CBOE's history file (DATE,OPEN,HIGH,LOW,CLOSE or DATE,<NAME>, MM/DD/YYYY) -> {iso: close}."""
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8", "replace"))))
    if not rows or rows[0][0].strip().upper() != "DATE":
        raise ValueError("not a CBOE history file")
    head = [h.strip().upper() for h in rows[0]]
    ci = head.index("CLOSE") if "CLOSE" in head else len(head) - 1
    out = {}
    for r in rows[1:]:
        try:
            m, d, y = r[0].strip().split("/")
            v = float(r[ci])
        except (ValueError, IndexError):
            continue
        if v > 0:
            out[f"{int(y):04d}-{int(m):02d}-{int(d):02d}"] = v
    return out


def fetch(url: str, timeout: int = 30) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read()


def cboe_series(name: str, fallback: dict, offline: bool = False, getter=None) -> tuple:
    """{iso: close} for one CBOE index: CBOE's own file merged over the stored closes (CBOE wins). -> (closes, source word)."""
    if offline:
        return dict(fallback), "file"
    for u in CBOE:
        try:
            got = cboe_parse((getter or fetch)(u.format(n=name)))
            if len(got) > 20:
                return {**fallback, **got}, "cboe"
        except Exception:  # noqa: BLE001
            continue
    return dict(fallback), "file"


def read_bars(path: str, since: int = 0) -> list:
    """data/NQ_5m.csv -> [(t, o, h, l, c)] with t >= since (futures bars only)."""
    out = []
    with open(path, encoding="utf-8") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for r in rd:
            try:
                t = int(float(r[0]))
                if t < since:
                    continue
                out.append((t, float(r[1]), float(r[2]), float(r[3]), float(r[4])))
            except (ValueError, IndexError):
                continue
    out.sort()
    return out


def sessions_of(bars: list) -> list:
    """5-minute bars -> sessions oldest first: {d, wd, t0, o, h, l, c, hours: [cum range after hour 1..23], on_h, on_l, or_h, or_l, n}."""
    by: dict = {}
    for b in bars:
        by.setdefault(session_day(b[0]), []).append(b)
    out = []
    for d, bs in sorted(by.items()):
        if len(bs) < 40:
            continue
        day = dt.date.fromisoformat(d)
        prev = day - dt.timedelta(days=1)
        while prev.weekday() == 5:
            prev -= dt.timedelta(days=1)
        t_open = int(dt.datetime(prev.year, prev.month, prev.day, 18, 0, tzinfo=ET).timestamp())
        hi, lo, hours = -1e18, 1e18, [None] * 23
        on_h = on_l = or_h = or_l = None
        for b in bs:
            k = (b[0] - t_open) // 3600
            hi, lo = max(hi, b[2]), min(lo, b[3])
            if 0 <= k < 23:
                hours[k] = hi - lo
            m = et_min(b[0])
            if b[0] < t_open + 15.5 * 3600:                      # 6 PM -> 9:30 AM ET: the overnight
                on_h, on_l = max(on_h or -1e18, b[2]), min(on_l or 1e18, b[3])
            elif 570 <= m < 600:                                  # 9:30 -> 10:00 AM ET: the opening range
                or_h, or_l = max(or_h or -1e18, b[2]), min(or_l or 1e18, b[3])
        last = None
        for i in range(23):                                       # an hour with no bar keeps the range so far
            if hours[i] is None:
                hours[i] = last
            last = hours[i]
        out.append({"d": d, "wd": day.weekday(), "t0": t_open, "o": bs[0][1], "h": hi, "l": lo, "c": bs[-1][4], "hours": hours,
                    "on_h": on_h, "on_l": on_l, "or_h": or_h, "or_l": or_l, "n": len(bs), "t_last": bs[-1][0]})
    return out


def prior(series: dict, day: str):
    """The newest (date, value) strictly before day."""
    ks = sorted(series)
    i = bisect.bisect_left(ks, day)
    return (ks[i - 1], series[ks[i - 1]]) if i else (None, None)


# ---------------------------------------------------------------- terrain
def build_terrain(ses: list, vxn: dict, now: dt.datetime) -> dict:
    if not ses:
        raise ValueError("no NQ sessions in the bars")
    full = [s for s in ses if s["n"] >= 200]                    # whole sessions (a 5-minute day has ~276 bars)
    last = ses[-1]
    px = last["c"]
    vd, vv = max(vxn.items()) if vxn else (None, None)
    exp = {"vxn": vv, "vxn_date": vd, "price": px, "pts": r1(expected_move(px, vv)) if vv else None}
    band = []
    for j in range(max(1, len(ses) - 250), len(ses)):
        s = ses[j]
        _, pv = prior(vxn, s["d"])
        if pv is None:
            continue
        anchor = ses[j - 1]["c"]
        m = expected_move(anchor, pv)
        band.append({"d": s["d"], "vxn": pv, "anchor": anchor, "pts": round(m, 1), "h": s["h"], "l": s["l"], "c": s["c"],
                     "close_in": abs(s["c"] - anchor) <= m, "range_in": s["h"] <= anchor + m and s["l"] >= anchor - m, "full": s["n"] >= 200})
    done = [b for b in band if b["full"]]
    pct = lambda k: round(100 * sum(b[k] for b in done) / len(done)) if done else None  # noqa: E731

    cut = (dt.date.fromisoformat(last["d"]) - dt.timedelta(weeks=52)).isoformat()
    norms = []
    for w in range(5):                                          # ranges as a share of that session's open, then at today's price
        xs = [s for s in full if s["wd"] == w and s["d"] > cut]
        rg = [(s["h"] - s["l"]) / s["o"] * px for s in xs]
        hours = [r1(q([s["hours"][k] / s["o"] * px for s in xs if s["hours"][k] is not None], 0.5)) for k in range(23)]
        norms.append({"wd": WD[w], "n": len(xs), "med": r1(q(rg, 0.5)), "p25": r1(q(rg, 0.25)), "p75": r1(q(rg, 0.75)), "by_hour": hours})

    s_rg = last["h"] - last["l"]
    nm = norms[last["wd"]] if last["wd"] < 5 else None
    ld = dt.date.fromisoformat(last["d"])
    complete = (now >= dt.datetime(ld.year, ld.month, ld.day, 17, 0, tzinfo=ET)) or (last["n"] >= 200 and et_min(last["t_last"]) >= 16 * 60 + 50)
    hours_in = min(23, max(1, (last["t_last"] + 300 - last["t0"]) // 3600))
    usual_now = nm["by_hour"][hours_in - 1] if nm and not complete else (nm["med"] if nm else None)
    latest = {"d": last["d"], "wd": WD_LONG[last["wd"]], "range": r1(s_rg), "complete": complete, "hours_in": hours_in,
              "usual_by_now": usual_now, "o": last["o"], "h": last["h"], "l": last["l"], "c": last["c"],
              "on_h": last["on_h"], "on_l": last["on_l"], "or_h": last["or_h"], "or_l": last["or_l"]}
    ratio = s_rg / usual_now if usual_now else None
    nxt = next_sessions(dt.date.fromisoformat(last["d"]), 1)
    nxt_d = nxt[0]["d"] if nxt else None
    head = (f"Expected range {'next session' if complete else 'today'}: plus or minus {exp['pts']:.0f} points (from VXN {vv:.1f}); "
            if exp["pts"] else "")
    if ratio:
        word = "wider than" if ratio > 1.15 else "narrower than" if ratio < 0.85 else "about"
        head += (f"{latest['wd']} {MON[ld.month - 1]} {ld.day} moved {s_rg:.0f} points, {word} a usual {latest['wd']}"
                 f"{' by this time' if not complete else ''} ({usual_now:.0f}).")
    return {"id": "terrain", "v": 1, "built": now.isoformat(timespec="seconds"), "asof": last["d"],
            "headline": head.strip() or "Waiting for NQ bars.", "expected": {**exp, "for": nxt_d if complete else last["d"]},
            "band": band[-10:], "band_stats": {"n": len(done), "close_in_pct": pct("close_in"), "range_in_pct": pct("range_in")},
            "latest": latest, "norms": norms, "norms_at_price": px, "days": [x for x in next_sessions(ld - dt.timedelta(days=1), 12) if x["state"] != "open"],
            "src": "data/NQ_5m.csv (NQ futures) + data/VXN_1d.csv / CBOE VXN"}


# ---------------------------------------------------------------- vol
LEVELS = ("calm", "breezy", "stormy")


def next_sessions(after: dt.date, n: int) -> list:
    """The next n weekdays after a session date with their market state (closed days kept, they still fill a weekday cell)."""
    out, d = [], after
    while len(out) < n:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            out.append({"d": d.isoformat(), "wd": WD[d.weekday()], "state": market_day(d)})
    return out


def read_events(path: str) -> list:
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("date") and r.get("event"):
                    out.append({"d": r["date"][:10], "time": (r.get("time_et") or "")[:5], "title": r["event"].strip(),
                                "impact": (r.get("impact") or "").strip().lower()})
    except OSError:
        pass
    return out


def short_event(t: str) -> str:
    t = t.split("(")[0].strip()
    for k, v in (("Non-Farm", "Jobs report"), ("FOMC rate", "Fed decision"), ("FOMC press", "Fed press"), ("FOMC minutes", "Fed minutes"),
                 ("CPI", "CPI"), ("PPI", "PPI"), ("GDP", "GDP"), ("PCE", "PCE"), ("Retail", "Retail sales")):
        if t.startswith(k) or k in t:
            return v
    return t[:18]


def build_vol(ses: list, series: dict, events: list, now: dt.datetime, srcs: dict) -> dict:
    vix, vxn, v9, v3 = series["vix"], series["vxn"], series["vix9d"], series["vix3m"]
    if not vxn or not vix:
        raise ValueError("no VIX / VXN closes")
    last30 = lambda s: [[k, round(s[k], 2)] for k in sorted(s)[-30:]]  # noqa: E731
    xd, xv = max(vxn.items())
    term_d = max(set(vix) & set(v9) & set(v3)) if set(vix) & set(v9) & set(v3) else None
    term = None
    if term_d:
        a, b, c = v9[term_d], vix[term_d], v3[term_d]
        if a < b < c:
            shape, words = "contango", "Calm curve (contango): traders expect less fear now than in 3 months."
        elif a > b > c:
            shape, words = "backwardation", "Fear right now (backwardation): traders pay more for protection this week than for 3 months."
        elif b > c:
            shape, words = "backwardation", "Fear right now (backwardation): VIX sits above the 3-month VIX."
        else:
            shape, words = "mixed", ("Mixed curve: the next 9 days look calmer than the month, the 3 months highest."
                                     if a < b else "Mixed curve: the next 9 days look busier than the month.")
        term = {"d": term_d, "vix9d": a, "vix": b, "vix3m": c, "shape": shape, "words": words, "ratio": round(b / c, 3)}

    px = ses[-1]["c"] if ses else None
    move = r1(expected_move(px, xv)) if px else None
    # analogs: VXN close on day D-1 within +-12% of today's -> the range of session D (whole sessions, 2021 on)
    rows = []
    for s in (ses if px else []):
        if s["n"] < 200:
            continue
        _, pv = prior(vxn, s["d"])
        if pv is not None:
            rows.append((pv, (s["h"] - s["l"]) / s["o"] * px))      # at today's price (NQ was 13-20k in 2021-24)
    near = [r for v, r in rows if abs(v / xv - 1) <= 0.12]
    analog = {"vxn": xv, "lo": round(xv * 0.88, 1), "hi": round(xv * 1.12, 1), "n": len(near), "p25": r1(q(near, 0.25)),
              "p50": r1(q(near, 0.5)), "p75": r1(q(near, 0.75)), "all_p50": r1(q([r for _, r in rows], 0.5)), "at_price": px} if (near and px) else None
    hist = sorted(v for k, v in vxn.items() if k >= "2021-01-01")      # the same window the headline names
    pctl = round(100 * bisect.bisect_left(hist, xv) / len(hist))
    base = 0 if pctl < 35 else 1 if pctl < 80 else 2
    storm = round(min(1.0, max(0.0, (xv - 14.0) / (40.0 - 14.0))), 3)
    after = dt.date.fromisoformat(ses[-1]["d"]) if ses else dt.date.fromisoformat(xd)
    fc = []
    for c in next_sessions(after, 5):
        ev = [e for e in events if e["d"] == c["d"] and e["impact"] in ("high", "medium")]
        hi = [e for e in ev if e["impact"] == "high"]
        lvl = min(2, base + (1 if hi else 0)) if c["state"] != "short" or hi else max(0, base - 1)   # a short holiday day is quieter
        if c["state"] == "closed":
            why, lvl_w = "Market closed (holiday).", "closed"
        else:
            lvl_w = LEVELS[lvl]
            why = (f"VXN {xv:.1f} is {'low' if base == 0 else 'normal' if base == 1 else 'high'} for NQ"
                   + (f"; {', '.join(short_event(e['title']) for e in hi)} at {hi[0]['time']} ET" if hi else "")
                   + ("; short holiday day, trading stops early (about 1 PM ET)" if c["state"] == "short" else "") + ".")
        fc.append({**c, "level": lvl_w, "why": why, "events": [{"t": short_event(e["title"]), "time": e["time"], "impact": e["impact"]}
                                                              for e in ev][:3]})
    head = f"VXN {xv:.1f} ({'calm' if base == 0 else 'normal' if base == 1 else 'stormy'} for NQ, higher than {pctl}% of days since 2021)"
    if move:
        head += f": the options market expects about plus or minus {move:.0f} points next session"
    if term:
        head += "; " + ("the curve is calm (contango)." if term["shape"] == "contango" else
                        "fear is concentrated right now (backwardation)." if term["shape"] == "backwardation" else "the curve is mixed.")
    else:
        head += "."
    return {"id": "vol", "v": 1, "built": now.isoformat(timespec="seconds"), "asof": xd, "headline": head,
            "latest": {"vix": [max(vix), vix[max(vix)]], "vxn": [xd, xv], "vix9d": [max(v9), v9[max(v9)]] if v9 else None,
                       "vix3m": [max(v3), v3[max(v3)]] if v3 else None},
            "rings": {"vix": last30(vix), "vxn": last30(vxn), "vix3m": last30(v3), "vix9d": last30(v9)},
            "term": term, "expected": {"price": px, "vxn": xv, "pts": move}, "analog": analog,
            "level": {"pctl": pctl, "word": LEVELS[base], "storm": storm}, "forecast": fc, "src": srcs}


# ---------------------------------------------------------------- main
def load(offline: bool = False, getter=None, data_dir: str = DATA) -> tuple:
    since = int((dt.datetime.now(ET) - dt.timedelta(days=6 * 365)).timestamp())
    bars = read_bars(os.path.join(data_dir, "NQ_5m.csv"), since)
    ses = sessions_of(bars)
    cv = os.path.join(data_dir, "CBOE_vol_1d.csv")
    series, srcs = {}, {}
    for key, name, path, col in (("vix", "VIX", "VIX_1d.csv", "close"), ("vxn", "VXN", "VXN_1d.csv", "close"),
                                 ("vix9d", "VIX9D", cv, "vix9d"), ("vix3m", "VIX3M", cv, "vix3m")):
        series[key], srcs[key] = cboe_series(name, read_closes(os.path.join(data_dir, path), col), offline, getter)
    return ses, series, srcs


def write(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Data hubs 01 + 02: nq/hubs/terrain.json + vol.json")
    ap.add_argument("--hub", choices=("terrain", "vol", "both"), default=None)
    ap.add_argument("--out", default=None, help="one output file (its name picks the hub when --hub is not given)")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    hub = a.hub or (os.path.splitext(os.path.basename(a.out))[0] if a.out else "both")
    if hub not in ("terrain", "vol", "both"):
        print(f"unknown hub {hub!r}")
        return 2
    now = dt.datetime.now(ET)
    ses, series, srcs = load(a.offline)
    events = read_events(os.path.join(DATA, "news", "events.csv"))
    for h in (("terrain", "vol") if hub == "both" else (hub,)):
        obj = build_terrain(ses, series["vxn"], now) if h == "terrain" else build_vol(ses, series, events, now, srcs)
        path = a.out if (a.out and hub != "both") else os.path.join(OUT_DIR, f"{h}.json")
        write(path, obj)
        print(f"{h}: {obj['headline']} -> {os.path.relpath(path, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
