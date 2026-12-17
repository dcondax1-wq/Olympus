"""Night 1217, ADDENDUM D (DESIGN.md, commits 865f183d + acced62b, written before this run): the research helper's CANDIDATES
v2.1 ideas testable on data we have. C11 multi-day balance break (ShadowTrader), C20 Dalton open-type gate, C23 conditional
gap-and-go. Paper research only.

    python -X utf8 research/edge_1217/helper_v2.py        # -> results_helper_v2.json
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
_s = importlib.util.spec_from_file_location("edge1217_tpo", os.path.join(HERE, "tpo.py"))
tpo = importlib.util.module_from_spec(_s)
_s.loader.exec_module(tpo)
_a = importlib.util.spec_from_file_location("amt1215", os.path.join(ROOT, "research", "day-1215-amt", "amt.py"))
amt = importlib.util.module_from_spec(_a)
_a.loader.exec_module(amt)

TICK = 0.25
MKT = {"NQ": {"pv": 2.0, "cost": 2.90, "path": os.path.join(ROOT, "data", "NQ_5m.csv")},
       "ES": {"pv": 5.0, "cost": 4.40, "path": os.path.join(ROOT, "data", "ES_5m.csv")}}
SPANS = {"pre2026": ("2021-10-18", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-10-31"),
         "NovDec": ("2026-11-01", "2026-12-31")}
BAR = ("pre2026", "2026H1", "2026H2")
PERIOD_ENDS = list(range(5, 54, 6))           # bars whose close ends a 30-min period, the last at 14:00 (bar 53)


def walk(x, i, d, entry, stop, tgt, window=True):
    """Position on from bar i's open (= entry). Returns (pts, worst) or None if the risk is outside 4-120 (window=True)."""
    risk = (entry - stop) * d
    if risk <= 0 or (window and not (tpo.MIN_RISK <= risk <= tpo.MAX_RISK)):
        return None
    pts, worst, kind, bar = tpo._exit_scan(x, i, d, entry, stop, tgt if tgt is not None else entry + d * 1e9)
    return pts, worst, kind, risk


def trade(x, i, d, stop, tgt, M, window=True, mirror_tgt=True):
    if i >= len(x.o):
        return None
    entry = x.o[i]
    r = walk(x, i, d, entry, stop, tgt, window)
    if r is None:
        return None
    pts, worst, kind, risk = r
    ftgt = None if tgt is None else entry - (tgt - entry)
    fr = walk(x, i, -d, entry, entry + d * risk, ftgt, False)
    fpts = fr[0] if fr else pts
    return {"day": x.date, "d": d, "risk": float(risk), "pts": float(pts), "worst": float(worst), "kind": kind, "ebar": int(i),
            "usd": float(pts * M["pv"] - M["cost"]), "usd_flip": float(fpts * M["pv"] - M["cost"]), "R": float(pts / risk)}


# ============================================================================================== open types (C20)
def open_type(days, k):
    x = days[k]
    p = x.prev
    if p is None or k < 20 or len(x.o) < 8:
        return None
    R = float(np.median([d.H - d.L for d in days[k - 20:k]]))
    tol, drv = 0.05 * R, 0.20 * R
    O = x.o[0]
    hi, lo = x.h[:6].max(), x.l[:6].min()
    up, dn = hi - O, O - lo
    c30 = x.c[5]
    ihi, ilo = int(np.argmax(x.h[:6])), int(np.argmin(x.l[:6]))
    if dn <= tol and up >= drv and c30 >= O + 0.5 * up:
        return "OD"
    if up <= tol and dn >= drv and c30 <= O - 0.5 * dn:
        return "OD"
    if dn > tol and ilo < ihi and up >= drv and c30 >= O + 0.5 * up:
        return "OTD"
    if up > tol and ihi < ilo and dn >= drv and c30 <= O - 0.5 * dn:
        return "OTD"
    inside = p.L <= O <= p.H
    if inside:
        return "OAIR"
    if (O > p.H and c30 > p.H) or (O < p.L and c30 < p.L):
        return "OAOR-acc"
    return "OAOR"


# ============================================================================================== C11
_VA = {}


def va(x):
    if x.date not in _VA:
        poc, vah, val = amt.profile(x.h, x.l, x.v)
        _VA[x.date] = (vah, val)
    return _VA[x.date]


def balance(x, N):
    chain, p = [], x.prev
    for _ in range(N):
        if p is None:
            return None
        chain.append(p)
        p = p.prev
    for a, b in zip(chain[:-1], chain[1:]):
        ah, al = va(a)
        bh, bl = va(b)
        ov = min(ah, bh) - max(al, bl)
        if ov < 0.5 * min(ah - al, bh - bl):
            return None
    return max(q.H for q in chain), min(q.L for q in chain)


def c11(days, k, N, mode, M):
    x = days[k]
    br = balance(x, N)
    if br is None or len(x.o) < 60:
        return None
    BH, BL = br
    W = BH - BL
    prev_side = 0
    for e in PERIOD_ENDS:
        c = x.c[e]
        side = 1 if c > BH else -1 if c < BL else 0
        s0 = max(0, e - 5)
        go = side != 0 and side == prev_side
        if go:
            if mode == "go":
                lo2, hi2 = x.l[e - 11:e + 1].min(), x.h[e - 11:e + 1].max()
                if side > 0:
                    stop = max(BH - 0.25 * W, lo2) - TICK
                    tgt = BH + 2 * W
                else:
                    stop = min(BL + 0.25 * W, hi2) + TICK
                    tgt = BL - 2 * W
                return trade(x, e + 1, side, stop, tgt, M, window=True)
            return None                               # a GO came first: no FAIL that day
        if mode == "fail":
            up_probe = x.h[s0:e + 1].max() > BH and c <= BH
            dn_probe = x.l[s0:e + 1].min() < BL and c >= BL
            if up_probe and dn_probe:
                return None
            if up_probe:
                return trade(x, e + 1, -1, x.h[:e + 1].max() + TICK, BL, M, window=True)
            if dn_probe:
                return trade(x, e + 1, 1, x.l[:e + 1].min() - TICK, BH, M, window=True)
        prev_side = side
    return None


# ============================================================================================== C23 + DRV30
def gap_ratio(x):
    p = x.prev
    if p is None or not np.isfinite(x.adr):
        return None
    O = x.o[0]
    if not (O > p.H or O < p.L):
        return None
    return abs(O - p.c[-1]) / x.adr


def c23(days, k, T, q90, M, window=False):
    x = days[k]
    g = gap_ratio(x)
    if g is None or g > q90 or len(x.o) < 20:
        return None
    p = x.prev
    PC, O = p.c[-1], x.o[0]
    nb = 6 if T == 30 else 12
    d = 1 if O > p.H else -1
    if (d > 0 and x.l[:nb].min() <= PC) or (d < 0 and x.h[:nb].max() >= PC):
        return None
    entry = x.o[nb]
    dist = min((entry - PC) * d, 0.6 * x.adr)
    if dist <= 0:
        return None
    return trade(x, nb, d, entry - d * dist, None, M, window=window)


def drv30(days, k, M, gated):
    x = days[k]
    if not np.isfinite(x.adr) or len(x.o) < 8:
        return None
    mv = x.c[5] - x.o[0]
    if abs(mv) < 0.15 * x.adr:
        return None
    if gated and open_type(days, k) not in ("OD", "OTD", "OAOR-acc"):
        return None
    d = 1 if mv > 0 else -1
    return trade(x, 6, d, x.o[6] - d * 0.6 * x.adr, None, M, window=False)


# ============================================================================================== scoring
def stats(T, nd):
    if not T or not nd:
        return {"n": 0}
    u = np.array([t["usd"] for t in T])
    g, l = u[u > 0].sum(), -u[u < 0].sum()
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    return {"n": len(T), "per_wk": round(len(T) / (nd / 5.0), 2), "win": round(100 * float((u > 0).mean()), 1),
            "pf": round(g / l, 2) if l > 0 else None, "net": round(float(u.sum())), "mo": round(float(u.sum()) / (nd / 21.0)),
            "dd": round(dd), "avg_R": round(float(np.mean([t["R"] for t in T])), 3),
            "net400": round(float(sum(max(1, int(400 // (t["risk"] * PVS[t["m"]] + COSTS[t["m"]]))) * t["usd"] for t in T)))}


PVS = {k: v["pv"] for k, v in MKT.items()}
COSTS = {k: v["cost"] for k, v in MKT.items()}


def eval50(T, dates, M):
    """MFFU Builder 50K: +$3,000 before the $2,000 EOD trailing floor (locks at +$100), risk 0.4 x room, max 40 micros."""
    by = {}
    for t in T:
        by.setdefault(t["day"], t)
    res = []
    for i in range(len(dates)):
        bal, hi, out = 0.0, 0.0, None
        for n, day in enumerate(dates[i:i + 30], 1):
            floor = min(hi - 2000.0, 100.0)
            t = by.get(day)
            if t is not None:
                q = min(40, int(0.4 * (bal - floor) // (t["risk"] * M["pv"] + M["cost"])))
                if q >= 1:
                    if bal + q * (t["worst"] * M["pv"] - M["cost"]) <= floor:
                        out = ("F", n)
                        break
                    bal += q * t["usd"]
            if bal >= 3000.0:
                out = ("P", n)
                break
            hi = max(hi, bal)
        if out is None and i + 30 > len(dates):
            continue
        res.append(out or ("O", 30))
    if not res:
        return {}
    N = len(res)
    return {"pass10": round(100 * sum(1 for r, n in res if r == "P" and n <= 10) / N, 1),
            "fail10": round(100 * sum(1 for r, n in res if r == "F" and n <= 10) / N, 1),
            "pass30": round(100 * sum(1 for r, n in res if r == "P") / N, 1)}


def score(T, days, M, seeds):
    for t in T:
        t["m"] = "ES" if M is MKT["ES"] else "NQ"
    row = {"spans": {}, "eval50": {}}
    for sp, (a, z) in SPANS.items():
        ds = [x.date for x in days if a <= x.date <= z]
        TT = [t for t in T if a <= t["day"] <= z]
        row["spans"][sp] = stats(TT, len(ds))
        row["eval50"][sp] = eval50(TT, ds, M)
    row["placebo_p"] = tpo.placebo_p(T, seeds) if T else None
    return row


def bar_ok(row, p_adj):
    S = row["spans"]
    present = [s for s in BAR if S[s].get("n", 0) or s != "pre2026"]
    ok = all(S[s].get("n", 0) and S[s]["net"] > 0 and (S[s]["pf"] or 0) >= 1.15 for s in present)
    ok = ok and S["2026H1"].get("n", 0) >= 10 and S["2026H2"].get("n", 0) >= 10 and p_adj is not None and p_adj < 0.05
    ok = ok and all(2.0 <= (S[s].get("per_wk") or 0) <= 4.0 for s in ("2026H1", "2026H2"))
    return bool(ok)


def run_family(name, variants, seeds):
    out = {}
    for v, (T, days, M) in variants.items():
        out[v] = score(T, days, M, seeds)
    adj = tpo.holm([out[v]["placebo_p"] if out[v]["placebo_p"] is not None else 1.0 for v in variants])
    for v, a in zip(variants, adj):
        out[v]["holm_p"] = round(a, 4)
        out[v]["passes_bar"] = bar_ok(out[v], a)
        S = out[v]["spans"]
        print(f"{name} {v}: " + " | ".join(f"{s} n {S[s].get('n', 0)} wk {S[s].get('per_wk')} pf {S[s].get('pf')} net {S[s].get('net')}"
                                           for s in SPANS) + f" | p {out[v]['placebo_p']} holm {out[v]['holm_p']} PASS {out[v]['passes_bar']}")
    return out


def main(seeds=1000):
    nq = tpo.load(MKT["NQ"]["path"])
    es = tpo.load(MKT["ES"]["path"])
    M, E = MKT["NQ"], MKT["ES"]
    res = {"made": "2026-12-17", "design": "DESIGN.md addendum D (865f183d, acced62b)"}
    # C20 open-type counts (what share of days each type is)
    ot = [open_type(nq, k) for k in range(len(nq))]
    res["open_types_NQ"] = {t: int(sum(1 for o in ot if o == t)) for t in ("OD", "OTD", "OAIR", "OAOR", "OAOR-acc")}
    gate = {nq[k].date: ot[k] for k in range(len(nq))}
    # C11
    def c11T(N, mode, g=None):
        T = []
        for k in range(len(nq)):
            if g == "go" and gate.get(nq[k].date) not in ("OD", "OTD", "OAOR-acc"):
                continue
            if g == "fail" and gate.get(nq[k].date) != "OAIR":
                continue
            t = c11(nq, k, N, mode, M)
            if t:
                T.append(t)
        return T
    fam = {"N2-go": (c11T(2, "go"), nq, M), "N2-fail": (c11T(2, "fail"), nq, M), "N3-go": (c11T(3, "go"), nq, M),
           "N3-fail": (c11T(3, "fail"), nq, M), "N2-go-gated": (c11T(2, "go", "go"), nq, M),
           "N2-fail-gated": (c11T(2, "fail", "fail"), nq, M)}
    res["C11"] = run_family("C11", fam, seeds)
    # C20 gate on the 10:00 drive
    fam = {"DRV30": ([t for k in range(len(nq)) if (t := drv30(nq, k, M, False))], nq, M),
           "DRV30-gated": ([t for k in range(len(nq)) if (t := drv30(nq, k, M, True))], nq, M)}
    res["C20"] = run_family("C20", fam, seeds)
    # C23: 90th percentile of the 2021-24 qualifying gaps (NQ); ES uses its own pre-2026 qualifying gaps (2025)
    def q90(days, a, z):
        g = [gap_ratio(x) for x in days if a <= x.date <= z]
        g = [v for v in g if v is not None]
        return float(np.quantile(g, 0.90)) if g else np.inf
    qn, qe = q90(nq, "2021-01-01", "2024-12-31"), q90(es, "2025-01-01", "2025-12-31")
    res["C23_q90"] = {"NQ_2021_24": round(qn, 3), "ES_2025": round(qe, 3)}
    fam = {f"T{T}-{m}": ([t for k in range(len(dd)) if (t := c23(dd, k, T, q, MM))], dd, MM)
           for T in (30, 60) for m, dd, q, MM in (("NQ", nq, qn, M), ("ES", es, qe, E))}
    res["C23"] = run_family("C23", fam, seeds)
    side = {f"T{T}-NQ-window": ([t for k in range(len(nq)) if (t := c23(nq, k, T, qn, M, window=True))], nq, M) for T in (30, 60)}
    res["C23_side_window"] = run_family("C23side", side, seeds)
    with open(os.path.join(HERE, "results_helper_v2.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=float)
    print("open types NQ:", res["open_types_NQ"], "| C23 q90:", res["C23_q90"])
    return res


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
