"""engine/dol_map.py (DOL engine, research/dol-engine-2026-12-01): look-ahead free map, probabilities in [0, 1],
walk-forward never trains on the future.

  python -X utf8 -m tests.test_dol_map
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from engine import dol_map as DM  # noqa: E402

RES = []


def check(name, cond, detail=""):
    RES.append((name, bool(cond)))
    print(("ok   " if cond else "FAIL ") + name + (f"  ({detail})" if detail and not cond else ""))


def bars(nlast=7000):
    df = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time").tail(nlast)
    return [df[k].to_numpy() for k in ("time", "open", "high", "low", "close")]


def sig(m):
    keys = ("kind", "tier", "side", "level", "dist_pts", "dist_atr", "age_h", "touches", "swept", "obstacles", "clear",
            "merged", "htf_align", "disp")
    return (m["asof"], round(m["price"], 6), round(m["atr"], 9), tuple(sorted(m["htf"].items())), m["mod"],
            sorted(tuple(round(x[k], 9) if isinstance(x[k], float) else x[k] for k in keys) for x in m["pools"]))


def test_no_lookahead():
    t, o, h, l, c = bars()
    M = DM.DolMap(t, o, h, l, c)
    rng = np.random.default_rng(3)
    ns = [len(t) - 1500, len(t) - 900, len(t) - 455, len(t) - 120]
    for n in ns:
        a = M.at(n)
        for trial in range(2):
            o2, h2, l2, c2 = (x.astype(float).copy() for x in (o, h, l, c))
            k = len(t) - n
            shock = rng.normal(0, 60, k).cumsum() + (1 if trial == 0 else -1) * 400
            o2[n:] = c[n - 1] + shock
            c2[n:] = o2[n:] + rng.normal(0, 10, k)
            h2[n:] = np.maximum(o2[n:], c2[n:]) + rng.uniform(0, 30, k)
            l2[n:] = np.minimum(o2[n:], c2[n:]) - rng.uniform(0, 30, k)
            M2 = DM.DolMap(t, o2, h2, l2, c2)
            b = M2.at(n)
            check(f"map at bar {n} unchanged when bars after it change (trial {trial})", sig(a) == sig(b))
        tr = DM.DolMap(t[:n], o[:n], h[:n], l[:n], c[:n]).at(n)
        check(f"map at bar {n} equals the map built from the truncated history", sig(a) == sig(tr))
    m = M.at(len(t))
    un = [x for x in m["pools"] if not x["swept"]]
    check("map has pools on both sides", any(x["side"] > 0 for x in un) and any(x["side"] < 0 for x in un))
    check("unswept high pools lie above price, low pools below",
          all((x["level"] - m["price"]) * x["side"] > 0 for x in un))
    check("pool kinds are known", all(x["kind"] in DM.KINDS for x in m["pools"]))


def test_probs():
    t, o, h, l, c = bars(4000)
    M = DM.DolMap(t, o, h, l, c)
    X, y = [], []
    for n in range(400, len(t) - 200, 24):
        m = M.at(n)
        un = [x for x in m["pools"] if not x["swept"]]
        r = 2 * m["atr"]
        lab, _ = M.labels(n, m["price"], r, un)
        X += [DM.features(x, r, m["atr"], m["mod"]) for x in un]
        y += lab
    check("labels are 0/1 with both classes", set(y) == {0, 1}, str(set(y)))
    mdl = DM.DrawModel.fit(X, y)
    m = M.at(len(t) - 10)
    ps = DM.draw_probs(m, 30.0, mdl)
    check("probabilities in [0, 1]", ps and all(0.0 <= p <= 1.0 for p in ps), str(ps[:5]))
    check("no model -> None (caller falls back)", all(p is None for p in DM.draw_probs(M.at(len(t) - 10), 30.0, None)))
    near = min((x for x in m["pools"] if not x["swept"]), key=lambda x: x["dist_pts"])
    far = max((x for x in m["pools"] if not x["swept"]), key=lambda x: x["dist_pts"])
    check("nearest pool more likely than the farthest", near["prob"] > far["prob"], f"{near['prob']} vs {far['prob']}")
    bd = DM.best_draw(m, 30.0)
    check("best_draw returns a pool with a probability", bd is None or bd["prob"] is not None)
    rt = DM.DrawModel.from_json(mdl.to_json())
    check("model JSON round trip", np.allclose(rt.predict(X[:50]), mdl.predict(X[:50])))


def test_walk_forward():
    rng = np.random.default_rng(1)
    start = DM.month_start("2024-01")
    rt = np.sort(rng.uniform(start, DM.month_start("2024-09"), 30000))
    X = rng.normal(size=(len(rt), 4))
    y = (X[:, 0] + rng.normal(size=len(rt)) > 0).astype(int)
    months = ["2024-0%d" % i for i in range(1, 10)]
    W = DM.walk_forward(X, y, rt, months, min_rows=1000, min_span_days=60)
    check("no model before enough history", W["2024-01"] is None and W["2024-02"] is None)
    fitted = [m for m in months if W[m] is not None]
    check("models from month 3 on", len(fitted) >= 6, str(fitted))
    check("every model trained only on labels resolved before its month",
          all(W[m].trained_until < DM.month_start(m) for m in fitted))
    y2 = y.copy()
    cut = DM.month_start("2024-06")
    y2[rt >= cut] = 1 - y2[rt >= cut]
    W2 = DM.walk_forward(X, y2, rt, months, min_rows=1000, min_span_days=60)
    same = all(np.allclose(W[m].w, W2[m].w) and abs(W[m].b - W2[m].b) < 1e-12 for m in fitted if m <= "2024-06")
    diff = any(not np.allclose(W[m].w, W2[m].w) for m in fitted if m > "2024-06")
    check("flipping future labels leaves earlier months' models identical", same)
    check("... and does change later months' models", diff)


def main():
    test_no_lookahead()
    test_probs()
    test_walk_forward()
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
