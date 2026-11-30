"""Part 2 of research/empire/fills/DESIGN.md. python -X utf8 research/empire/fills/fills2.py"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "research", "atlasfill")); sys.path.insert(0, os.path.join(ROOT, "research", "atlas2"))
import entries as E  # noqa
import atlas2 as A2  # noqa
TICK = 0.25
VAR = {"Y1": (0, 1), "Y2": (0, 2), "Y3": (0, 5), "Y4": (4, 2), "Y5": (4, 5)}

def limit_then_market(u, L, T, s, r):
    AF = A2._AF(); B5, B1 = AF._bars(); d = int(u["dir"]); et_ = int(u["entry_t"])
    k5, o = AF._open5(u); need = o * d + L * TICK - TICK
    j = int(np.searchsorted(B1.t, et_)); on1 = j < len(B1.t) and int(B1.t[j]) == et_
    fill_m = None; last_c = None
    if on1:
        for m in range(T):
            if j + m >= len(B1.t): break
            c = float(B1.c[j + m]) * d; last_c = c
            q = c if m == 0 else (float(B1.l[j + m]) if d == 1 else -float(B1.h[j + m]))
            if q <= need: fill_m = m; break
        end_t = et_ + 60 * (fill_m + 1 if fill_m is not None else T)
    else:
        return None, None, "n/a"                          # 5m bars only: a 1-5 min limit is not testable
    if fill_m is not None:
        D = max(L, 1); 
    else:
        D = max(1.0, round((last_c - o * d) / TICK))      # market chase at the timeout close
    if on1 and int(u["exit_t"]) < end_t:
        return None, None, "missed"                       # target / stop already printed before our (limit or timeout) entry
    return float(D), (fill_m is not None), "ok"

def main():
    AF = A2._AF(); s, r, n1 = E.calib(); U = AF.units(); old = json.load(open(E.OUT))["fixed"]
    res = {}; per = {}
    def run(name, fn):
        P = []; info = []
        for u in U:
            D = fn(u)
            if D is None: info.append((u, None)); continue
            P.append(E.price(u, D)); info.append((u, D))
        T = AF.to_T(P)
        for t in T: t["R_c"] = A2.r_cost(t)
        return T, info
    T0, i0 = run("X0", lambda u: E.giveaway(u, s, r)[0])
    base = A2.table(T0); res["X0"] = {sp: base[sp] for sp in A2.SPANS}
    for v, (L, T) in VAR.items():
        fills = []
        def fn(u):
            D, filled, st = limit_then_market(u, L, T, s, r)
            fills.append((u["day"], st, filled))
            return E.giveaway(u, s, r)[0] if st == "n/a" else D
        Tv, info = run(v, fn); tab = A2.table(Tv)
        row = {}
        for sp, (a, z) in A2.SPANS.items():
            f = [x for x in fills if a <= x[0] <= z]
            row[sp] = {**tab[sp], "limit_fill_pct": round(100 * sum(1 for x in f if x[2]) / max(1, len(f)), 1),
                       "missed_pct": round(100 * sum(1 for x in f if x[1] == "missed") / max(1, len(f)), 1), "vs_X0_net": tab[sp]["net"] - base[sp]["net"]}
        res[v] = row
        # $ split: trades in X0 but not in v = missed (winners/losers), trades in both = saved
        k0 = {(t["day"], t["src"]) if "day" in t else None for t in T0}
        print(v, {sp: (row[sp]["tpw"], row[sp]["pf"], row[sp]["net"], row[sp]["vs_X0_net"], row[sp]["limit_fill_pct"], row[sp]["missed_pct"]) for sp in A2.SPANS}, flush=True)
    print("X0", {sp: (res["X0"][sp]["tpw"], res["X0"][sp]["pf"], res["X0"][sp]["net"]) for sp in A2.SPANS})
    res["X1_ref"] = {sp: {k: old["X1"][sp][k] for k in ("tpw", "pf", "net")} for sp in A2.SPANS}
    json.dump(res, open(os.path.join(HERE, "fills2.json"), "w"), indent=1, default=float)
main()
