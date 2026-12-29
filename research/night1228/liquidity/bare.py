"""stage F: LIT without its filters, 48 versions + the attack on the bare core. python -X utf8 bare.py -> bare.json, _cache/bare.pkl"""
import json, os, pickle, sys
from multiprocessing import Pool
import numpy as np
import liq as E, lit_ruler as LR
from lit_ruler import SF, L, OFF, ruler, CACHE, raw_target
from engine import lit
from engine.data import load
TG = {"VIX": {}, "2R": dict(classes=[], fallback_rr=2.), "3R": dict(classes=[], fallback_rr=3.), "15:55": dict(classes=[], fallback_rr=1000.)}
EN = {"limit60": dict(wait=12), "limit30": dict(wait=6), "market": {}}
HEAD = "F|cisd|limit60|VIX|1"

def market(sym, ref):
    if sym == "NQ": M, C = SF.F.market(ref, L["extra_boxes"]); return M, C, SF.F.bars(M, "1m"), SF.F.bars(M, "5m")
    M = lit.Market(bars=load("ES", "5m"), extra_boxes=L["extra_boxes"]); raw_target(M, "ES"); return M, lit.candidates(M, ref=ref), None, lit.bars_5m(M)

def shift(M, C, how):
    if how == "market": return [{**z, "mkt": {"t": int(M.t[z["entry_i"]]), "entry_d": float(M.o[z["entry_i"]] * z["dir"]), "stop_d": z["ext_d"] - L["stop_buf"], "tf": 5}} for z in C]
    if how == "through": return [{**z, "ref_d": min(float(z["ref_d"]), z["trig_c"]) - E.TICK} for z in C]
    return C

def go(a):
    sym, ref, en, tg, n, how = a; M, C, B1, B5 = MK[sym, ref]; P = {**L, **OFF, **TG[tg], **EN[en], "max_per_day": n, "ref": ref}
    P["tf"] = "1m" if how == "1m" and sym == "NQ" else "5m"                      # addendum 6: 5m fills in every year
    return a, lit.run_x(M, shift(M, C, "market" if en == "market" else how), P, SF.ALL if sym == "NQ" else None, B1=B1, B5=B5)

if __name__ == "__main__":
    MK = {(s, r): market(s, r) for s, r in (("NQ", "cisd"), ("NQ", "frac"), ("ES", "cisd"))}
    jobs = [("NQ", r, e, t, n, "") for r in ("cisd", "frac") for e in EN for t in TG for n in (1, 2)]; H = ("NQ", "cisd", "limit60", "VIX", 1)
    extra = [H + ("through",), H + ("1m",), ("ES",) + H[1:] + ("",)]
    with Pool(4) as p: R = dict(p.map(go, jobs + extra, chunksize=2))
    m, es = E.Mkt("NQ"), E.Mkt("ES"); ix = {d: k for k, d in enumerate(m.days)}; ie = {d: k for k, d in enumerate(es.days)}
    f = lambda T, c=E.MID, x=ix: [dict(w, k=x[w["day"]]) for w in ruler(T, c) if w["day"] in x and x[w["day"]] >= m.first]
    W = {"F|" + "|".join(map(str, a[1:5])): f(R[a]) for a in jobs}; G = {k: E.table(m, v) for k, v in W.items()}
    sp = ("2021-25", "2026 Jan-Jun", "2026 Jul-Dec"); print("version: $ a month 2021-25 / H1 / H2, trades a week, PF")
    for k in sorted(G): print(f"{k:28s}", *(f"{G[k][s]['mo']:+5d}" for s in sp), G[k]["2021-25"]["wk"], *(G[k][s]["pf"] for s in sp))
    pos = lambda *s: sum(all(G[k][x]["net"] > 0 for x in s) for k in G); print(len(G), "versions; make money 2021-25:", pos("2021-25"), "2026:", pos("2026"), "both:", pos("2021-25", "2026"), "all three spans:", pos(*sp))
    a = H + ("",); out = dict(grid=G, head=G[HEAD]); h = W[HEAD]; x = np.sort([w["usd"] for w in h if w["day"] < "2026"])
    print("\nBARE by year", {s: (v["n"], v["net"], v["pf"], v["dd"], v["lose_mo"]) for s, v in G[HEAD].items()})
    out["worst"] = {s: v["net"] for s, v in E.table(m, f(R[a], E.WORST)).items()}; out["through"] = {s: (v["n"], v["net"]) for s, v in E.table(m, f(R[H + ("through",)], (5, 2, 1))).items()}
    out["bars1m_2026"] = {s: v["net"] for s, v in E.table(m, f(R[H + ("1m",)])).items()}
    out["no_best10"] = round(x[:-10].sum()); out["t"] = round(x.mean() / x.std(ddof=1) * len(x) ** .5, 2)
    eT = R[("ES",) + H[1:] + ("",)]; ew = []
    for t in eT:                                                # MES: points x $5, same ticks
        q = t["qty"]; pts = (t["pnl"] + 1.4 * q) / q / 2; st = t["exit"] in ("STOP", "BE"); ew.append(dict(usd=(pts - 1 - (.25 if st else 0)) * 5 - 1.9, k=ie[t["day"]], day=t["day"]))
    out["ES"] = {s: (v["n"], v["net"], v["pf"]) for s, v in E.table(es, ew).items()}
    for k in ("worst", "through", "bars1m_2026", "no_best10", "t", "ES"): print(k, out[k])
    json.dump(out, open(os.path.join(E.HERE, "bare.json"), "w"), indent=0); pickle.dump(W, open(f"{CACHE}/bare.pkl", "wb"))
