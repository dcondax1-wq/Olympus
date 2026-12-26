"""Data hub "Expiry tower" (wave 12-26, lane d-expiry): do calendar days bend NQ, nq/hubs/expiry.json.

One session = 6 PM to 5 PM New York. Two questions for every kind of day:
  way   close to close in % (true price; the contract roll taken out)
  size  the session's high minus low against the average of the 20 sessions before it (1 = a normal day)
The kinds, fixed before the first run:
  days   opex (3rd Friday, the 8 months that are not a quarter), quad (3rd Friday of Mar Jun Sep Dec), vixexp (VIX settlement, 30 days before the
         next month's 3rd Friday), monthend, quarterend, first (first session of a month), prehol (before a market holiday), posthol (after one)
  weeks  opexweek (the week of every 3rd Friday), after (the week that follows it): the week's own move, and the average size of its days
Quarter ends are left out of monthend, quarters out of opex, so no kind hides inside another.

Luck: every date is swapped for a random ordinary date of the same year with the same weekday (weeks: a random week of the same year), 10,000
times. 10 kinds x 2 questions = 20 tests, Holm. Both halves of the history are given. Averages only; the tower gets size and direction per session.

Second check, added AFTER the first run because one kind passed (VIX settlement day, way): the same rule on days nobody looked at, the Nasdaq
Composite (FRED NASDAQCOM, daily closes) from the start of VIX futures (2004) to the day before our NQ history starts. A kind that passes on NQ
and is not there on those older days is called "once", not "real". No network = the block of the last good file stays.

    python -X utf8 tools/hubs/expiry_build.py [--offline] [--out X]        Tests: python -X utf8 tests/test_w26_d-expiry.py
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import sys
import urllib.request

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roundnum_build import ROOT, cli, holm                    # noqa: E402
from build_intermarket import is_trading_day, holidays        # noqa: E402
from tools.quant.true_levels import offsets                   # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "expiry.json")
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQCOM"
NS = 10000
DAYS = ["opex", "quad", "vixexp", "monthend", "quarterend", "first", "prehol", "posthol"]
WEEKS = ["opexweek", "after"]
ONE = dt.timedelta(days=1)


def step(d, n):
    while True:
        d += ONE * n
        if is_trading_day(d):
            return d


def third_friday(y, m):
    """the expiry session: the 3rd Friday, or the session before it when the market is closed"""
    d = dt.date(y, m, 1)
    d += ONE * ((4 - d.weekday()) % 7 + 14)
    return d if is_trading_day(d) else step(d, -1)


def vix_day(y, m):
    """VIX futures and options settle 30 days before the next month's 3rd Friday"""
    y2, m2 = (y + 1, 1) if m == 12 else (y, m + 1)
    f = dt.date(y2, m2, 1)
    f += ONE * ((4 - f.weekday()) % 7 + 14)
    d = (f if is_trading_day(f) else f - ONE) - ONE * 30
    return d if is_trading_day(d) else step(d, -1)


def kinds(d) -> list:
    """the kinds a session belongs to; only calendar facts, all known years ahead"""
    out, q = [], d.month % 3 == 0
    if d == third_friday(d.year, d.month):
        out.append("quad" if q else "opex")
    if d == vix_day(d.year, d.month):
        out.append("vixexp")
    n, p = step(d, 1), step(d, -1)
    if n.month != d.month:
        out.append("quarterend" if q else "monthend")
    if p.month != d.month:
        out.append("first")
    if any(d < h < n for h in holidays(d.year) | holidays(n.year)):
        out.append("prehol")
    if any(p < h < d for h in holidays(d.year) | holidays(p.year)):
        out.append("posthol")
    f = third_friday(d.year, d.month)
    mon = lambda x: x - ONE * x.weekday()                                    # noqa: E731
    if mon(d) == mon(f):
        out.append("opexweek")
    b = d - ONE * 7
    if mon(b) == mon(third_friday(b.year, b.month)):
        out.append("after")
    return out


def sessions(path=None) -> pd.DataFrame:
    d = pd.read_csv(path or os.path.join(ROOT, "data", "NQ_5m.csv"))
    t = d["time"].to_numpy(np.int64)
    d["day"] = (pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York") + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    d["off"] = offsets(t, "true")
    g = d.groupby("day").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), off=("off", "last"), n=("time", "size"))
    g = g[[is_trading_day(x.date()) for x in g.index]]
    g = g[g["n"] >= 100].copy()                                              # half sessions stay, broken ones go
    g["way"] = (g["c"] - g["c"].shift(1)) / (g["c"].shift(1) - g["off"]) * 100
    r = g["h"] - g["l"]
    g["size"] = r / r.rolling(20).mean().shift(1)
    g = g[g["size"].notna()].copy()
    g["k"] = [kinds(x.date()) for x in g.index]
    return g


def weeks(g) -> pd.DataFrame:
    key = (g.index - pd.to_timedelta(g.index.weekday, unit="D"))
    w = g.assign(w=key).groupby("w").agg(way=("way", "sum"), size=("size", "mean"), n=("way", "size"), k=("k", "first"))
    return w[w["n"] >= 3]


def test(T, mask, strata, ns=NS, seed=1226) -> dict:
    """mask days against random other days of the same stratum (year x weekday, or year)"""
    rng = np.random.default_rng(seed)
    v = T[["way", "size"]].to_numpy()
    real = v[mask].mean(0)
    acc, cnt, base = np.zeros((ns, 2)), int(mask.sum()), np.zeros(2)
    up = 0.0
    for s in np.unique(strata[mask]):
        k = int((mask & (strata == s)).sum())
        pool = np.flatnonzero((strata == s) & ~mask)
        if len(pool) < k:
            pool = np.flatnonzero(strata == s)
        ix = np.argsort(rng.random((ns, len(pool))), axis=1)[:, :k]
        acc += v[pool][ix].sum(1)
        base += v[pool].mean(0) * k
        up += (v[pool, 0] > 0).mean() * k
    luck, base = acc / cnt, base / cnt
    p = (1 + (np.abs(luck - base) >= np.abs(real - base) - 1e-12).sum(0)) / (ns + 1)
    lo, hi = np.percentile(luck, [2.5, 97.5], axis=0)
    o = {"n": cnt, "up": round(100 * float((v[mask, 0] > 0).mean())), "up_base": round(100 * up / cnt)}
    for i, q in enumerate(("way", "size")):
        o[q] = {"v": round(float(real[i]), 3), "base": round(float(base[i]), 3), "band": [round(float(lo[i]), 3), round(float(hi[i]), 3)], "p": round(float(p[i]), 4)}
    return o


def older(names, end, raw=None) -> dict:
    """the same dates on the Nasdaq Composite, 2004 to `end`: way only (a close has no high and low)"""
    if raw is None:
        with urllib.request.urlopen(URL, timeout=40) as r:
            raw = r.read()
    f = pd.read_csv(io.BytesIO(raw))
    s = pd.Series(pd.to_numeric(f["NASDAQCOM"], errors="coerce").values, index=pd.to_datetime(f.iloc[:, 0])).dropna()
    T = pd.DataFrame({"way": s.pct_change() * 100, "size": 1.0}).loc["2004-04-01":str(end - ONE)]
    ks = [kinds(x.date()) for x in T.index]
    st = (T.index.year * 10 + T.index.weekday).to_numpy()
    out = {"from": str(T.index[0].date()), "to": str(T.index[-1].date()), "source": "Nasdaq Composite closes, FRED"}
    for n in names:
        o = test(T, np.array([n in k for k in ks]), st)
        out[n] = {"n": o["n"], "up": o["up"], "up_base": o["up_base"], "way": o["way"]}
    return out


def build(path=None, raw=None) -> dict:
    g = sessions(path)
    w = weeks(g)
    cut = g.index[len(g) // 2]
    K = {}
    for name in DAYS + WEEKS:
        T = g if name in DAYS else w
        m = np.array([name in k for k in T["k"]])
        st = (T.index.year * 10 + (T.index.weekday if name in DAYS else 0)).to_numpy()
        o = test(T, m, st)
        o["unit"] = "day" if name in DAYS else "week"
        o["half"] = [{q: [round(float(T[q][m & h].mean()), 3), round(float(T[q][~m & h].mean()), 3)] for q in ("way", "size")} | {"n": int((m & h).sum())}
                     for h in (T.index < cut, T.index >= cut)]
        K[name] = o
    adj = holm([K[k][q]["p"] for k in K for q in ("way", "size")])
    for i, (k, q) in enumerate((k, q) for k in K for q in ("way", "size")):
        s = [np.sign(h[q][0] - h[q][1]) for h in K[k]["half"]]
        K[k][q] |= {"holm": round(float(adj[i]), 4), "both": bool(s[0] == s[1]), "v2": "real" if adj[i] < 0.05 and s[0] == s[1] else "maybe" if K[k][q]["p"] < 0.05 else "luck"}
    try:
        back = older(DAYS, g.index[0].date(), raw)
    except Exception as e:                                                   # noqa: BLE001
        with open(OUT, encoding="utf-8") as fh:
            back = json.load(fh)["older"]
        print("expiry: older days kept from the last good file (%s)" % type(e).__name__)
    for k in DAYS:
        w1, b = K[k]["way"], back[k]["way"]
        if w1["v2"] == "real" and not ((b["v"] - b["base"]) * (w1["v"] - w1["base"]) > 0 and b["p"] < 0.05):
            w1["v2"] = "once"
    last = g.index[-1].date()
    nxt, d = {}, last
    while len(nxt) < len(DAYS + WEEKS) and (d - last).days < 200:
        d = step(d, 1)
        for k in kinds(d):
            nxt.setdefault(k, str(d))
    tower = []                                                               # one row per session: month index, place in the month, size, way, kinds
    y0, m0 = g.index[0].year, g.index[0].month
    code = {k: i for i, k in enumerate(DAYS + WEEKS)}
    for x, r in g.iterrows():
        d = x.date()
        f = third_friday(d.year, d.month)
        a = dt.date(d.year, d.month, 1)
        a = a if is_trading_day(a) else step(a, 1)
        z = step(dt.date(d.year + d.month // 12, d.month % 12 + 1, 1), -1)
        u = 0.5 * np.busday_count(a, d) / max(1, np.busday_count(a, f)) if d <= f else 0.5 + 0.5 * np.busday_count(f, d) / (np.busday_count(f, z) + 1)
        tower.append([(d.year - y0) * 12 + d.month - m0, round(float(u), 3), round(float(r["size"]), 2), round(float(r["way"]), 1), sum(1 << code[k] for k in r["k"]), str(d)[2:].replace("-", "")])
    return {"id": "expiry", "asof_et": str(last), "from": str(g.index[0].date()), "cut": str(cut.date()), "sessions": int(len(g)), "weeks": int(len(w)), "shuffles": NS, "tests": 2 * len(K),
            "all": {"way": round(float(g["way"].mean()), 3), "up": round(100 * float((g["way"] > 0).mean())), "range_pts": int(round(float((g["h"] - g["l"]).tail(20).mean()) / 5) * 5)},
            "older": back, "order": DAYS + WEEKS, "kinds": K, "next": nxt, "tower": tower, "source": "NQ futures, 5-minute bars, sessions 6 PM to 5 PM New York"}


if __name__ == "__main__":
    sys.exit(cli("expiry", build, OUT, lambda d: "%d sessions" % d["sessions"]))
