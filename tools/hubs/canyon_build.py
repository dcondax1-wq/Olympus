"""Data hub "The canyon" (wave 12-26, lane d-history): every Nasdaq drop since 1971, nq/hubs/canyon.json.

The Nasdaq Composite (FRED series NASDAQCOM, daily closes from 5 Feb 1971), not the Nasdaq-100 and not NQ: it is the long history. Its closes
stay out of this public repo: the file holds only what is derived from them (how far below the record, in percent, and dates).

  wk      for each week the deepest close, in tenths of a percent below the record so far (0 = the record was touched all week)
  drops   every fall of 10% or more from a record close until the next record close: depth, dates, days down, days back up
  ladder  of the falls that reached X%, how many went on to Y% before the next record, with the count
  after   where price stood 12 months later, by how deep it was, next to every day (the base rate)
  luck    the same daily moves in a random order, 2,000 histories: how deep the deepest canyon is when price has no memory
  half_up the first day a fall of 10% or more had climbed back half: how often a deeper low still came
  nq      NQ futures themselves since 2021 (data/NQ_1h.csv, 4 PM closes): the same falls in points, and how alike the two moved day by day

    python -X utf8 tools/hubs/canyon_build.py [--offline] [--out X]

On an error, or with --offline, the last good file stays. Tests: python -X utf8 tests/test_w26_d-history.py
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import urllib.request

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "canyon.json")
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQCOM"
STEPS = [5, 10, 15, 20, 30, 40, 50]
BINS = [(0, 1), (1, 5), (5, 10), (10, 20), (20, 35), (35, 100)]


def composite(path: str | None = None) -> pd.Series:
    """daily closes of the Nasdaq Composite; path = a saved copy (tests)"""
    if path:
        raw = open(path, "rb").read()
    else:
        with urllib.request.urlopen(URL, timeout=60) as r:
            raw = r.read()
    d = pd.read_csv(io.BytesIO(raw))
    s = pd.Series(pd.to_numeric(d["NASDAQCOM"], errors="coerce").values, index=pd.to_datetime(d.iloc[:, 0])).dropna()
    if len(s) < 13000 or s.index[0].year != 1971 or not s.index.is_monotonic_increasing or (s <= 0).any():
        raise ValueError("the FRED answer is not the full series (%d rows)" % len(s))
    return s


def nq_daily() -> pd.DataFrame:
    """NQ sessions from the hourly bars: 6 PM to 5 PM New York, named by the day they end on; the close is the 4 PM price (as the cash index)"""
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_1h.csv"))
    t = pd.to_datetime(d["time"], unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    d["day"], d["h"] = (t + pd.Timedelta(hours=6)).dt.normalize(), t.dt.hour
    c = d[(d.h >= 9) & (d.h < 16)].groupby("day").close.last()
    return c[c.index.dayofweek < 5]


def falls(s: pd.Series, least: float) -> list[dict]:
    """every stretch below a record close that reached `least` percent; back = None while it is still open"""
    v, idx, out = s.values, s.index, []
    i, n = 0, len(v)
    while i < n - 1:
        j = i + 1
        while j < n and v[j] < v[i]:
            j += 1
        if j > i + 1:
            k = i + 1 + int(np.argmin(v[i + 1:j]))
            dep = 100 * (1 - v[k] / v[i])
            if dep >= least:
                out.append({"top": str(idx[i].date()), "low": str(idx[k].date()), "back": str(idx[j].date()) if j < n else None,
                            "d": round(float(dep), 1), "down": int((idx[k] - idx[i]).days), "up": int((idx[j] - idx[k]).days) if j < n else None})
        i = j
    return out


def below(s):
    return 100 * (1 - s / s.cummax())


def ladder(f: list[dict]) -> list[dict]:
    """a finished or open fall counts at a step once it got there"""
    out = []
    for a in STEPS:
        has = [x["d"] for x in f if x["d"] >= a]
        out.append({"at": a, "n": len(has), "to": {str(b): sum(1 for d in has if d >= b) for b in STEPS if b > a}})
    return out


def halfway(s: pd.Series, least: float = 10) -> dict:
    """the first close that has climbed back half of a fall of `least`% or more (known on that day): did a deeper close still come before the
    next record, and how long did the rest take"""
    v, idx = s.values, s.index
    top, low, asked, rows = v[0], v[0], False, []
    for i in range(1, len(v)):
        if v[i] >= top:
            if rows and rows[-1]["back"] is None and asked:
                rows[-1]["back"] = int((idx[i] - rows[-1]["i"]).days)
            top = low = v[i]
            asked = False
            continue
        if v[i] < low:
            low = v[i]
            if asked:
                rows[-1]["deeper"] = True
        if not asked and 100 * (1 - low / top) >= least and v[i] - low >= (top - low) / 2:
            asked = True
            rows.append({"i": idx[i], "day": str(idx[i].date()), "deeper": False, "back": None})
    open_ = bool(asked)
    fin = rows[:-1] if open_ else rows
    ok = [r["back"] for r in fin if not r["deeper"]]
    return {"n": len(fin), "deeper": sum(r["deeper"] for r in fin), "back": int(np.median(ok)) if ok else None,
            "back_all": int(np.median([r["back"] for r in fin])), "now": rows[-1]["day"] if open_ else None, "now_deeper": rows[-1]["deeper"] if open_ else None}


def points(nq: pd.Series, f: list[dict]) -> list[dict]:
    """the same falls in NQ points: the bars are joined across contract changes by shifting older prices, so points are right and old percents are not"""
    out = []
    for x in f:
        w = nq[x["top"]:x["back"] or None]
        if not len(w) or x["top"] < str(nq.index[0].date()):
            continue
        run = w.cummax() - w
        k = run.idxmax()
        out.append({"top": str(w[:k].idxmax().date()), "low": str(k.date()), "pts": round(float(run.max()))})
    return out


def after(s: pd.Series, dd: pd.Series, days: int = 252) -> list[dict]:
    v, d = s.values, dd.values
    r, d = 100 * (v[days:] / v[:-days] - 1), d[:-days]
    runs = lambda m: int(np.sum(np.diff(np.concatenate([[0], m.astype(int)])) == 1))
    out = [{"k": "all", "n": len(r), "up": round(100 * float((r > 0).mean())), "med": round(float(np.median(r)), 1), "low": round(float(np.percentile(r, 10)), 1)}]
    for a, b in BINS:
        m = (d >= a) & (d < b)
        yrs = len(set(s.index[:-days][m].year))
        out.append({"k": [a, b], "n": int(m.sum()), "yrs": yrs, "runs": runs(m), "up": round(100 * float((r[m] > 0).mean())), "med": round(float(np.median(r[m])), 1), "low": round(float(np.percentile(r[m], 10)), 1)})
    return out


def shuffled(s: pd.Series, n: int = 2000) -> dict:
    """the same daily moves dealt in a random order: the deepest fall and the longest wait for a new record"""
    x, rng = np.diff(np.log(s.values)), np.random.default_rng(1226)
    dep, wait = [], []
    for _ in range(n):
        c = np.concatenate([[0], np.cumsum(rng.permutation(x))])
        top = np.maximum.accumulate(c)
        dep.append(100 * (1 - np.exp((c - top).min())))
        at = np.flatnonzero(c >= top)
        wait.append(np.diff(np.append(at, len(c))).max() / 252)
    dep, wait = np.array(dep), np.array(wait)
    dd = below(s)
    at = np.flatnonzero(dd.values <= 0)
    real_w = np.diff(np.append(at, len(s))).max() / 252
    return {"n": n, "deep": [round(float(np.percentile(dep, q))) for q in (5, 50, 95)], "real": round(float(dd.max()), 1), "p": round(float((dep >= dd.max()).mean()), 4),
            "wait": [round(float(np.percentile(wait, q)), 1) for q in (5, 50, 95)], "real_wait": round(float(real_w), 1), "pw": round(float((wait >= real_w).mean()), 4)}


def build(path=None) -> dict:
    s = composite(path)
    dd = below(s)
    f10, f5 = falls(s, 10), falls(s, 5)
    wk = dd.groupby(dd.index.to_period("W-FRI")).max()
    wk = wk.reindex(pd.period_range(wk.index[0], wk.index[-1], freq="W-FRI")).ffill()
    nq = nq_daily()
    both = pd.concat([np.log(s).diff(), np.log(nq).diff()], axis=1, join="inner").dropna()
    nd = below(nq)
    half = [[x for x in f10 if x["top"] < "1999"], [x for x in f10 if x["top"] >= "1999"]]
    done = [x for x in f10 if x["back"]]
    med = lambda k, a: int(np.median([x[k] for x in a])) if a else None
    small, big = [x for x in done if x["d"] < 20], [x for x in done if x["d"] >= 20]
    return {
        "id": "canyon", "asof_et": str(s.index[-1].date()), "from": str(s.index[0].date()), "source": "Nasdaq Composite, daily closes (FRED, series NASDAQCOM)",
        "week0": str(wk.index[0].end_time.date()), "wk": [int(round(10 * float(x))) for x in wk.values],
        "drops": f10, "now": {"d": round(float(dd.iloc[-1]), 1), "top": str(s.index[int(np.argmax(s.values))].date())},
        "ladder": ladder(f5), "halves": [{"k": k, "n": len(h), "n20": sum(x["d"] >= 20 for x in h)} for k, h in zip(("1971-98", "1999-2026"), half)],
        "after": after(s, dd), "luck": shuffled(s),
        "time": {"record": round(100 * float((dd <= 0).mean()), 1), "b10": round(100 * float((dd >= 10).mean())), "b20": round(100 * float((dd >= 20).mean()))},
        "typical": {"small": {"n": len(small), "down": med("down", small), "up": med("up", small), "d": round(float(np.median([x["d"] for x in small])), 1)},
                    "big": {"n": len(big), "down": med("down", big), "up": med("up", big), "d": round(float(np.median([x["d"] for x in big])), 1)}},
        "half_up": halfway(s),
        "nq": {"from": str(nq.index[0].date()), "to": str(nq.index[-1].date()), "close": round(float(nq.iloc[-1])), "record": round(float(nq.max())), "record_d": str(nq.idxmax().date()),
               "now": round(float(nd.iloc[-1]), 1), "deep": falls(nq, 5)[-1]["d"], "pts": points(nq, f10), "corr": round(float(both.corr().iloc[0, 1]), 3), "n": len(both)},
    }


def save(d: dict, out: str) -> int:
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, out)
    return os.path.getsize(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Canyon hub file")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="no network: the last good file stays")
    a = ap.parse_args(argv)
    if a.offline:
        print("canyon: offline, kept the last good file")
        return 0 if os.path.exists(a.out) else 1
    try:
        d = build()
    except Exception as e:                                       # noqa: BLE001 - the last good file stays
        print("canyon: kept the last good file (%s: %s)" % (type(e).__name__, e))
        return 1
    print("canyon:", len(d["drops"]), "drops of 10% or more to", d["asof_et"], save(d, a.out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
