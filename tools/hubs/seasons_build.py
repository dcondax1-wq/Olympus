"""Data hub "Seasons" (wave 12-26, lane d-history): does the month, the weekday or the hour matter, nq/hubs/seasons.json.

Three rings, two questions each. `way` = which direction, `size` = how far.
  month    12, Nasdaq Composite since 1971 (FRED NASDAQCOM): the month's change; size = the average daily move inside it
  weekday   5, the same series: close to close; size = the average daily move
  hour     23, NQ futures since Oct 2021 (data/NQ_5m.csv, 6 PM to 5 PM New York): open to close of the hour; size = high minus low

Luck is measured, not assumed: the labels are shuffled 5,000 times (months inside their own year, weekdays inside their own week, hours inside
their own day, so bull years and wild weeks stay where they were). `band` = the largest gap of the WHOLE ring that 95 of 100 shuffles stay
under. A bar inside the band is what a wheel without any memory shows too. `p` = how often luck gives a gap as large as the ring's largest.
Each bar is also given for the first and the second half of its history.

  say      the sayings people trade by (sell in May, Santa, September, turn of the month ...): the days they name against all other days,
           both halves, and how often random days do as well; ten questions at once, so a saying needs p under 0.05 / count (Holm).
           real = that, and the years since 1999 alone also beat luck; faded = that, but not since 1999; maybe = only without the count

    python -X utf8 tools/hubs/seasons_build.py [--offline] [--out X]

Only averages are published. On an error, or with --offline, the last good file stays. Tests: python -X utf8 tests/test_w26_d-history.py
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import pandas as pd
from dateutil.easter import easter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from canyon_build import ROOT, composite, save            # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "seasons.json")
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WD = ["Mon", "Tue", "Wed", "Thu", "Fri"]
HR = [(18 + i) % 24 for i in range(23)]
NS = 5000


def shuffle_rows(m, rng):
    """each row's own values in a new order (missing cells stay missing and in place)"""
    k = np.where(np.isfinite(m), rng.random(m.shape), np.inf)
    src = np.argsort(k, axis=1)                                 # valid values first, in random order
    rank = np.cumsum(np.isfinite(m), axis=1) - 1
    out = np.take_along_axis(np.take_along_axis(m, src, 1), np.maximum(rank, 0), 1)
    return np.where(np.isfinite(m), out, np.nan)


def ring(m: np.ndarray, blocks: np.ndarray, n=NS, seed=1226) -> dict:
    """m: rows = year / week / day, columns = the labels. Gap = the column's average minus the average of its rows (an even wheel is 0)."""
    rng = np.random.default_rng(seed)

    def gaps(x):
        return np.nanmean(x - np.nanmean(x, axis=1, keepdims=True), axis=0)
    real = gaps(m)
    luck = np.array([np.abs(gaps(shuffle_rows(m, rng))).max() for _ in range(n)])
    band = float(np.percentile(luck, 95))
    top = np.abs(real).max()
    h = [gaps(m[blocks == b]) for b in (0, 1)]
    # the honest test: the first half names its strongest label, only that one is asked in the second half (one question, one direction)
    j = int(np.abs(h[0]).argmax())
    sg, late = np.sign(h[0][j]), m[blocks == 1]
    w = np.array([gaps(shuffle_rows(late, rng))[j] for _ in range(n)])
    test = {"i": j, "first": float(h[0][j]), "then": float(h[1][j]), "p": float((1 + (sg * w >= sg * h[1][j]).sum()) / (n + 1))}
    return {"gap": real, "avg": np.nanmean(m, axis=0), "n": np.isfinite(m).sum(0), "band": band, "p": float((1 + (luck >= top).sum()) / (n + 1)),
            "half": h, "test": test, "r": float(np.corrcoef(h[0], h[1])[0, 1])}


def out(r, d, up=None):
    f = lambda a: [round(float(x), d) for x in a]
    o = {"gap": f(r["gap"]), "avg": f(r["avg"]), "n": [int(x) for x in r["n"]], "band": round(r["band"], d + 1), "p": round(r["p"], 4), "half": [f(x) for x in r["half"]], "r": round(r["r"], 2),
         "test": {"i": r["test"]["i"], "first": round(r["test"]["first"], d), "then": round(r["test"]["then"], d), "p": round(r["test"]["p"], 4)}}
    if up is not None:
        o["up"] = [round(float(x)) for x in up]
    return o


def up_share(m):
    return 100 * np.nanmean(np.where(np.isfinite(m), m > 0, np.nan), axis=0)


def months(s):
    last = s.groupby(s.index.to_period("M")).last()
    r = 100 * (last / last.shift() - 1)
    r = r.iloc[1:-1] if s.index[-1].day < 28 else r.iloc[1:]                 # the running month is not finished
    a = 100 * np.log(s).diff().abs()
    a = a.groupby(a.index.to_period("M")).mean().reindex(r.index)
    piv = lambda x: x.groupby([x.index.year, x.index.month]).first().unstack().reindex(columns=range(1, 13))
    return piv(r), piv(a)


def weekdays(s):
    r = 100 * (s / s.shift() - 1).iloc[1:]
    wk = (r.index - pd.to_timedelta(r.index.dayofweek, unit="D"))
    m = pd.Series(r.values, index=pd.MultiIndex.from_arrays([wk, r.index.dayofweek])).unstack().reindex(columns=range(5))
    return m[m.notna().sum(axis=1) >= 2]


def nq_hours():
    """per session: open-to-close and high-minus-low of every hour, in points and in % of the session's first price"""
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    t = pd.to_datetime(d["time"], unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    d["day"], d["h"] = (t + pd.Timedelta(hours=6)).dt.normalize(), t.dt.hour
    d = d[(d.day.dt.dayofweek < 5) & (d.h != 17)]
    g = d.groupby(["day", "h"]).agg(o=("open", "first"), h_=("high", "max"), l=("low", "min"), c=("close", "last"), n=("open", "size"))
    g = g[g.n >= 9]                                              # at least nine of the twelve bars
    move, size = (g.c - g.o).unstack().reindex(columns=HR), (g.h_ - g.l).unstack().reindex(columns=HR)
    ok = move.notna().sum(axis=1) >= 18
    return move[ok], size[ok]


def es_check(h: int) -> dict:
    """the same hour on ES futures (their file starts in 2025) and on NQ over the same days: average points, share of days up"""
    r = {}
    for k in ("ES", "NQ"):
        d = pd.read_csv(os.path.join(ROOT, "data", k + "_5m.csv"))
        t = pd.to_datetime(d["time"], unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
        d, t = d[t.dt.hour == h], t[t.dt.hour == h]
        g = d.groupby(t.dt.date).agg(o=("open", "first"), c=("close", "last"))
        r[k] = g.c - g.o
    day = r["ES"].index.intersection(r["NQ"].index)
    f = lambda x: {"avg": round(float(x.mean()), 2), "up": round(100 * float((x > 0).mean()))}
    return {"h": h, "from": str(day[0]), "n": len(day), "es": f(r["ES"][day]), "nq": f(r["NQ"][day])}


def halves_of(idx, cut):
    return (np.asarray(idx) >= cut).astype(int)


def closed(y: int) -> set:
    """the days US stock markets are shut in year y (weekend rules as the exchange applies them)"""
    nth = lambda m, wd, k: pd.Timestamp(y, m, 1) + pd.offsets.WeekOfMonth(week=k - 1, weekday=wd) if pd.Timestamp(y, m, 1).dayofweek != wd else pd.Timestamp(y, m, 1) + pd.Timedelta(weeks=k - 1)
    last_mon = pd.Timestamp(y, 5, 31) - pd.Timedelta(days=pd.Timestamp(y, 5, 31).dayofweek)
    out = {nth(1, 0, 3), nth(2, 0, 3), pd.Timestamp(easter(y)) - pd.Timedelta(days=2), last_mon, nth(9, 0, 1), nth(11, 3, 4)}
    for m, d in ((1, 1), (6, 19), (7, 4), (12, 25)):
        t = pd.Timestamp(y, m, d)
        if t.dayofweek == 5 and m == 1:
            continue                                            # New Year on a Saturday: the Friday before stays open
        out.add(t - pd.Timedelta(days=1) if t.dayofweek == 5 else t + pd.Timedelta(days=1) if t.dayofweek == 6 else t)
    return out


def ahead(last: pd.Timestamp) -> pd.DatetimeIndex:
    """the sessions after `last`, to the end of the month after next (so 'last days of the month' are known)"""
    end = (last + pd.offsets.MonthEnd(3)).normalize()
    shut = closed(last.year) | closed(last.year + 1)
    return pd.DatetimeIndex([d for d in pd.bdate_range(last + pd.Timedelta(days=1), end) if d not in shut])


def patterns(i: pd.DatetimeIndex) -> list[tuple]:
    """name, the days it names, which way it says; i = every session, with complete months at the end"""
    ym = i.to_period("M")
    df = pd.DataFrame({"ym": ym}, index=i)
    nth = df.groupby("ym").cumcount().values                    # 0 = first trading day of the month
    left = df.groupby("ym").cumcount(ascending=False).values    # 0 = last
    mo, wd, dom = i.month.values, i.dayofweek.values, i.day.values
    gap = np.append((i[1:] - i[:-1]).days, 1)                   # calendar days to the next session
    hol = ((wd <= 3) & (gap > 1)) | ((wd == 4) & (gap > 3))
    opex = (wd == 4) & (dom >= 15) & (dom <= 21)
    wk = np.array(i.to_period("W-FRI").astype(str))
    return [
        ("May to October is weak: sell in May", (mo >= 5) & (mo <= 10), -1),
        ("September is the worst month", mo == 9, -1),
        ("December is strong", mo == 12, 1),
        ("Santa rally: last 5 days of the year and the first 2", ((mo == 12) & (left <= 4)) | ((mo == 1) & (nth <= 1)), 1),
        ("January is strong", mo == 1, 1),
        ("Turn of the month: the last day and the first 3", (left == 0) | (nth <= 2), 1),
        ("Mondays are weak", wd == 0, -1),
        ("Fridays are strong", wd == 4, 1),
        ("The day before a holiday is strong", hol, 1),
        ("Options week (third Friday) is strong", np.isin(wk, wk[opex]), 1),
    ]


def sayings(s: pd.Series) -> tuple[list[dict], list[dict]]:
    """each saying names some days; the days' average change against all other days, luck = the same pattern slid to every other place in the calendar (so
    clusters of days stay clusters). Second result: the next ten sessions and the sayings that point at them."""
    r = (100 * (s / s.shift() - 1)).iloc[1:]
    i, v = r.index, r.values
    fut = ahead(i[-1])
    K = patterns(i.append(fut))
    nxt = [{"d": str(d.date()), "s": [j for j, k in enumerate(K) if k[1][len(i) + t]]} for t, d in enumerate(fut[:10])]
    dy = i.year.values
    cut = 1999
    late = dy >= cut
    vl = v[late]

    def slide(x, m, sgn):
        """how often the same pattern of days, slid to every other place in the calendar, does at least as well"""
        c, k, F = len(x), m.sum(), np.fft.rfft(x)
        tot = np.fft.irfft(F * np.conj(np.fft.rfft(m.astype(float))), c)
        every = (tot / k - (x.sum() - tot) / (c - k))[5:c - 5]
        return float((1 + (sgn * every >= sgn * (x[m].mean() - x[~m].mean())).sum()) / (len(every) + 1))
    res = []
    for name, m, sgn in K:
        m = m[:len(i)]
        a, b = v[m].mean(), v[~m].mean()
        d = a - b
        k, p, p2 = m.sum(), slide(v, m, sgn), slide(vl, m[late], sgn)
        h = [float(v[m & x].mean() - v[~m & x].mean()) for x in (dy < cut, dy >= cut)]
        res.append({"t": name, "want": sgn, "in": round(float(a), 3), "rest": round(float(b), 3), "days": int(k), "up": round(100 * float((v[m] > 0).mean())), "up_rest": round(100 * float((v[~m] > 0).mean())),
                    "half": [round(x, 3) for x in h], "p": round(p, 4), "p2": round(p2, 4)})
    for j, x in enumerate(sorted(res, key=lambda x: x["p"])):   # Holm: the best saying must beat 0.05/10, the next 0.05/9 ...
        x["need"] = round(0.05 / (len(res) - j), 4)
    stop = False
    for x in sorted(res, key=lambda x: x["p"]):
        stop = stop or x["p"] > x["need"]
        good = all(h * x["want"] > 0 for h in x["half"])
        x["v"] = "luck" if x["p"] >= 0.05 or not good else "real" if not stop and x["p2"] < 0.05 else "faded" if not stop else "maybe"
    return res, nxt


def build(path=None, n=NS) -> dict:
    s = composite(path)
    mr, ma = months(s)
    w = weekdays(s)
    mv, sz = nq_hours()
    wa = w.abs()
    rel = lambda x: x.div(x.mean(axis=1), axis=0) * 100         # size: % of the usual move of that year / week / day
    hb = halves_of(mv.index, mv.index[len(mv) // 2])
    yb, wb = halves_of(mr.index, 1999), halves_of(w.index, pd.Timestamp("1999-01-01"))
    hm = mv.div(mv.abs().mean(axis=1), axis=0) * 100            # each day weighs the same: 2022's wild days do not drown the rest
    level = float(pd.read_csv(os.path.join(ROOT, "data", "NQ_1h.csv")).close.iloc[-1])
    R = {
        "month": {"k": MON, "way": out(ring(mr.values, yb, n), 2, up_share(mr.values)), "size": out(ring(rel(ma).values, yb, n), 1), "n": len(mr), "from": "1971-03", "to": str(s.index[-1].date()), "cut": "1999"},
        "weekday": {"k": WD, "way": out(ring(w.values, wb, n), 3, up_share(w.values)), "size": out(ring(rel(wa).values, wb, n), 1), "n": len(w), "from": str(s.index[0].date()), "to": str(s.index[-1].date()), "cut": "1999"},
        "hour": {"k": HR, "way": out(ring(hm.values, hb, n), 1, up_share(mv.values)), "size": out(ring(rel(sz).values, hb, n), 1), "n": len(mv), "from": str(mv.index[0].date()), "to": str(mv.index[-1].date()), "cut": str(mv.index[len(mv) // 2].date()),
                 "pts": [round(float(x), 1) for x in mv.mean()], "rng": [round(float(x)) for x in sz.iloc[-60:].median()]},
    }
    R["hour"]["es"] = es_check(HR[R["hour"]["way"]["test"]["i"]])
    say, nxt = sayings(s)
    return {"id": "seasons", "asof_et": str(mv.index[-1].date()), "shuffles": n, "rings": R, "say": say, "next": nxt, "nq_level": round(level),
            "source": "Months and weekdays: Nasdaq Composite, daily closes since 1971 (FRED, series NASDAQCOM). Hours: NQ futures, 5-minute bars (own files)"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Seasons hub file")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="no network: the last good file stays")
    a = ap.parse_args(argv)
    if a.offline:
        print("seasons: offline, kept the last good file")
        return 0 if os.path.exists(a.out) else 1
    try:
        d = build()
    except Exception as e:                                       # noqa: BLE001 - the last good file stays
        print("seasons: kept the last good file (%s: %s)" % (type(e).__name__, e))
        return 1
    print("seasons:", {k: (r["way"]["p"], r["size"]["p"]) for k, r in d["rings"].items()}, "to", d["asof_et"], save(d, a.out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
