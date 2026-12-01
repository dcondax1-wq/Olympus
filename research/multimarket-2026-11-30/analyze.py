import json, math, sys, os
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
B = json.load(open(os.path.join(ROOT, "research/factory/_books.json")))
SP = {"PICK": ("2026-01-01", "2026-06-30"), "CHECK": ("2026-07-01", "2026-11-26"), "REF": ("2025-04-14", "2025-12-31")}
RISK, PV, COMM = 250.0, 5.0, 1.90
def usd(t, extra_ticks=0):
    risk = t["risk_pts"]
    if not risk or risk <= 0: return None
    q = int(RISK // (risk * PV))
    if q < 1: return None
    pts = t["pts"] - extra_ticks * 0.25 * 2     # extra tick on entry and on exit
    return t["day"], q, q * pts * PV - q * COMM
def stats(rows, a, z):
    r = [x for x in rows if a <= x[0] <= z]
    if not r: return dict(n=0, wk=0, pf=0, net=0, mo=0, dd=0)
    p = np.array([x[2] for x in r]); d0 = np.datetime64(a); d1 = np.datetime64(z)
    wk = ((d1 - d0).astype(int) + 1) / 7
    g, l = p[p > 0].sum(), -p[p < 0].sum()
    c = np.cumsum(p); dd = float((c - np.maximum.accumulate(np.r_[0, c])[1:]).min())
    return dict(n=len(r), wk=round(len(r) / wk, 2), pf=round(g / l, 2) if l else 99, net=round(p.sum()), mo=round(p.sum() / (wk / 4.345)), dd=round(dd))
def daily(rows, a, z):
    d = {}
    for x in rows:
        if a <= x[0] <= z: d[x[0]] = d.get(x[0], 0) + x[2]
    return d
def corr(rows, a, z, book):
    days = [s for s in B["sessions"] if a <= s <= z]
    if len(days) < 20: return None
    d = daily(rows, a, z)
    x = np.array([d.get(s, 0.0) for s in days])
    y = np.array([sum(B["daily"][b].get(s, 0.0) for b in book) for s in days])
    if x.std() == 0 or y.std() == 0: return None
    return round(float(np.corrcoef(x, y)[0, 1]), 3)
res = {}
out = []
for k in ("k28", "k40", "k60"):
    T = json.load(open(f"out/{k}.json"))
    for m in ("EMA", "MD", "SR"):
        for st, ex in (("base", 0), ("stress", 1)):
            rows = [u for u in (usd(t, ex) for t in T[m]) if u]
            res[(k, m, st)] = rows
print("== per variant (base costs)")
for m in ("EMA", "MD", "SR"):
    for k in ("k28", "k40", "k60"):
        rows = res[(k, m, "base")]
        print(m, k, {s: (lambda d: f"n{d['n']} {d['wk']}/wk PF{d['pf']} ${d['net']} ${d['mo']}/mo DD{d['dd']}")(stats(rows, *SP[s])) for s in SP})
json.dump({"pick": {}}, open("/dev/null", "w"))
# pick per member on PICK net
final = {}
print("== picked")
for m in ("EMA", "MD", "SR"):
    best = max(("k28", "k40", "k60"), key=lambda k: stats(res[(k, m, "base")], *SP["PICK"])["net"])
    final[m] = best
    for st in ("base", "stress"):
        rows = res[(best, m, st)]
        print(m, best, st, {s: stats(rows, *SP[s]) for s in SP})
    rows = res[(best, m, "base")]
    print("  corr LIT/ATLAS CHECK(thru 10-16)/REF:", [(s, corr(rows, SP[s][0], min(SP[s][1], B["sessions"][-1]), ["LIT"]), corr(rows, SP[s][0], min(SP[s][1], B["sessions"][-1]), ["ATLAS"])) for s in ("PICK", "CHECK", "REF")])
print("== combined 3 members picked")
for st in ("base", "stress"):
    rows = sum((res[(final[m], m, st)] for m in final), [])
    print(st, {s: stats(rows, *SP[s]) for s in SP})
    if st == "base":
        print(" corr LIT", {s: corr(rows, SP[s][0], min(SP[s][1], B["sessions"][-1]), ["LIT"]) for s in SP}, "ATLAS", {s: corr(rows, SP[s][0], min(SP[s][1], B["sessions"][-1]), ["ATLAS"]) for s in SP})
        # adds: LIT+ATLAS book vs +ES
        for s in ("PICK", "CHECK", "REF"):
            a, z = SP[s][0], min(SP[s][1], B["sessions"][-1])
            days = [d for d in B["sessions"] if a <= d <= z]
            if not days: continue
            base = np.array([B["daily"]["LIT"].get(d, 0) + B["daily"]["ATLAS"].get(d, 0) for d in days])
            es = daily(rows, a, z); add = base + np.array([es.get(d, 0) for d in days])
            f = lambda v: (round(float(v.sum())), round(float((np.cumsum(v) - np.maximum.accumulate(np.r_[0, np.cumsum(v)])[1:]).min())), round(float(v.mean() / v.std() * math.sqrt(252)), 2))
            print("  adds", s, days[0], days[-1], "LIT+ATLAS net/DD/sharpe", f(base), "+ES", f(add))
