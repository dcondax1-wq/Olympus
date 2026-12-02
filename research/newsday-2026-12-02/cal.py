"""Tier-1 calendar + the pre-registered filters (DESIGN.md). PAPER RESEARCH ONLY."""
import collections, csv, datetime as dt, os
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def events():
    """{date: [release minute-of-day ET, ...]} for CPI / NFP / PPI (08:30) and FOMC rate decision (14:00)."""
    ev = collections.defaultdict(set)
    kinds = collections.defaultdict(set)
    for r in csv.DictReader(open(os.path.join(ROOT, "data/news/events.csv"), encoding="utf-8")):
        e = r["event"]
        k = "CPI" if e.startswith("CPI") else "NFP" if e.startswith("Non-Farm Payrolls") else "PPI" if e.startswith("PPI") \
            else "FOMC" if e.startswith("FOMC rate decision") else None
        if k:
            h, m = map(int, r["time_et"].split(":"))
            ev[r["date"]].add(h * 60 + m)
            kinds[r["date"]].add(k)
    have = {d[:7] for d, s in kinds.items() if "NFP" in s}
    m = dt.date(2021, 1, 1)
    while m <= dt.date(2023, 12, 1):
        if m.isoformat()[:7] not in have:
            d = (m + dt.timedelta(days=(4 - m.weekday()) % 7)).isoformat()
            ev[d].add(510); kinds[d].add("NFP_rule")
        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return {d: sorted(v) for d, v in ev.items()}, kinds


EV, KINDS = events()


def et(ts):
    x = dt.datetime.fromtimestamp(int(ts), NY)
    return x.date().isoformat(), x.hour * 60 + x.minute


def drop(variant, t):
    """True if the pre-registered filter removes trade t (dict with day, entry_t)."""
    d, mod = et(t["entry_t"])
    if variant == "hour":
        return any(r - 5 <= mod < r + 60 for r in EV.get(d, ()))
    if variant == "rth":
        return d in EV and 570 <= mod < 960
    if variant == "day":
        return d in EV or str(t["day"]) in EV
    raise ValueError(variant)


def news_hit(t):
    """News-slippage stress: the trade's life [entry, exit] overlaps [release - 5, release + 15] min on a Tier-1 date."""
    a, b = int(t["entry_t"]), int(t["exit_t"])
    for ts in (a, b):
        pass
    days = {et(a)[0], et(b)[0]}
    for d in days:
        for r in EV.get(d, ()):
            y, mo, dd = map(int, d.split("-"))
            base = dt.datetime(y, mo, dd, tzinfo=NY).timestamp()
            lo, hi = base + (r - 5) * 60, base + (r + 15) * 60
            if a <= hi and b >= lo:
                return True
    return False


def holm(ps):
    k = sorted(ps, key=ps.get)
    out, run = {}, 0.0
    for i, n in enumerate(k):
        run = max(run, min(1.0, (len(k) - i) * ps[n]))
        out[n] = round(run, 4)
    return out


def coverage():
    c = collections.Counter()
    for d, ks in KINDS.items():
        for k in ks:
            c[(d[:4], k)] += 1
    return {f"{y} {k}": n for (y, k), n in sorted(c.items()) if y <= "2026"}
