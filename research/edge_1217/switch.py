"""Night 1217, ADDENDUM E (DESIGN.md, commit 40ac6e94, written before this run): an own-signal regime switch on tonight's
regime-flipping rules. A rule takes a signal only while the sum of its previous 40 signals' per-micro net (taken or not) is > 0.

    python -X utf8 research/edge_1217/switch.py        # -> results_switch.json
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _mod(name, path):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, path))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


tpo = _mod("e17_tpo", "tpo.py")
lo = _mod("e17_left", "leftovers.py")
hv = _mod("e17_h2", "helper_v2.py")
xm = _mod("e17_xm", "xmarket.py")

LOOK = 40
SPANS = tpo.SPANS
BAR = tpo.BAR_SPANS


def switched(T):
    """T sorted by day; returns the taken trades (the first LOOK signals are shadow only)."""
    T = sorted(T, key=lambda t: (t["day"], t.get("ebar", 0)))
    u = np.array([t["usd"] for t in T])
    out = []
    for i, t in enumerate(T):
        if i >= LOOK and u[i - LOOK:i].sum() > 0:
            out.append(t)
    return out


def stats(T, nd):
    if not T or not nd:
        return {"n": 0}
    u = np.array([t["usd"] for t in T])
    g, l = u[u > 0].sum(), -u[u < 0].sum()
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    return {"n": len(T), "per_wk": round(len(T) / (nd / 5.0), 2), "pf": round(g / l, 2) if l > 0 else None,
            "net": round(float(u.sum())), "mo": round(float(u.sum()) / (nd / 21.0)), "dd": round(dd)}


def main(seeds=1000):
    days = tpo.load()
    dates = [x.date for x in days]
    nd = {sp: len([d for d in dates if a <= d <= z]) for sp, (a, z) in SPANS.items()}
    rules = {}
    rules["EXF"] = tpo.trades(days, "EXF")
    rules["EXB (control)"] = tpo.trades(days, "EXB")
    # DIX: rebuild the taken-day trades with a coin-flip twin (= the same day the other way)
    # DIX (leftovers.dix_rules returns stats only): the per-day trades are rebuilt here the same way
    import bisect
    import pandas as pd
    g = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "GEX_1d.csv")).dropna(subset=["dix"]).sort_values("date")
    gd, gx = g.date.astype(str).tolist(), g.dix.astype(float).to_numpy()
    pct = np.full(len(gx), np.nan)
    for i in range(251, len(gx)):
        w = gx[i - 251:i + 1]
        pct[i] = (w < gx[i]).mean() + 0.5 * (w == gx[i]).mean()
    for name, side, sel in (("DIXL", 1, lambda p: p >= 0.80), ("DIXS", -1, lambda p: p <= 0.20)):
        T = []
        for x in days:
            if not np.isfinite(x.adr) or len(x.o) < 70:
                continue
            k = bisect.bisect_left(gd, x.date) - 1
            if k < 0 or not np.isfinite(pct[k]) or not sel(pct[k]):
                continue
            res = {}
            for d in (side, -side):
                pts, worst, kind, bar = tpo._exit_scan(x, 0, d, x.o[0], x.o[0] - d * x.adr, x.o[0] + d * 1e9)
                res[d] = pts * tpo.PV - tpo.COST
            T.append({"day": x.date, "usd": float(res[side]), "usd_flip": float(res[-side]), "ebar": 0})
        rules[name] = T
    dfr = lo.load_series()
    I = lo.indicators(dfr)
    for r in ("STOCH", "CCI", "SUPERTREND", "ICHIMOKU", "HEIKIN"):
        rules[r] = lo.ind_trades(dfr, I, r)
    M = hv.MKT["NQ"]
    q = [hv.gap_ratio(x) for x in days if "2021-01-01" <= x.date <= "2024-12-31"]
    q90 = float(np.quantile([v for v in q if v is not None], 0.90))
    for T_ in (30, 60):
        rules[f"C23 T{T_}-NQ"] = [t for k in range(len(days)) if (t := hv.c23(days, k, T_, q90, M))]
    rules["DRV30"] = [t for k in range(len(days)) if (t := hv.drv30(days, k, M, False))]
    rules["DRV30-gated"] = [t for k in range(len(days)) if (t := hv.drv30(days, k, M, True))]
    B = xm.load("NQ", None, "5m")
    for v in ("a", "b"):
        rules[f"C02v1-{v} (NQ drive port)"] = xm.c02(B, xm.MARKETS["NQ"], v)
    out = {}
    for name, T in rules.items():
        if len(T) < 150:
            continue
        S = switched(T)
        row = {"signals": len(T), "taken": len(S), "spans_all": {}, "spans_switched": {}}
        for sp, (a, z) in SPANS.items():
            row["spans_all"][sp] = stats([t for t in T if a <= t["day"] <= z], nd[sp])
            row["spans_switched"][sp] = stats([t for t in S if a <= t["day"] <= z], nd[sp])
        row["placebo_p"] = tpo.placebo_p(S, seeds) if S else None
        out[name] = row
    cands = [k for k in out if "control" not in k]
    for k, a in zip(cands, tpo.holm([out[k]["placebo_p"] or 1.0 for k in cands])):
        out[k]["holm_p"] = round(a, 4)
        Sx = out[k]["spans_switched"]
        ok = all(Sx[s].get("n", 0) and Sx[s]["net"] > 0 and (Sx[s]["pf"] or 0) >= 1.15 for s in BAR)
        ok = ok and Sx["2026H1"].get("n", 0) >= 10 and Sx["2026H2"].get("n", 0) >= 10 and a < 0.05
        ok = ok and all(2.0 <= (Sx[s].get("per_wk") or 0) <= 4.0 for s in ("2026H1", "2026H2"))
        out[k]["passes_bar"] = bool(ok)
    for k, r in out.items():
        A, Sx = r["spans_all"], r["spans_switched"]
        print(f"{k:28s} all: " + " | ".join(f"{A[s].get('pf')}/{A[s].get('net')}" for s in BAR)
              + "  -> switched: " + " | ".join(f"{Sx[s].get('n', 0)}/{Sx[s].get('pf')}/{Sx[s].get('net')}" for s in BAR)
              + f"  p {r['placebo_p']} holm {r.get('holm_p')} PASS {r.get('passes_bar')}")
    with open(os.path.join(HERE, "results_switch.json"), "w", encoding="utf-8") as fh:
        json.dump({"made": "2026-12-17", "design": "DESIGN.md addendum E (40ac6e94)", "lookback_signals": LOOK, "rules": out}, fh,
                  indent=1, default=float)
    return out


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
