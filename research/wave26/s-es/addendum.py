"""Lane s-es, addendum 1 (parts G, H, I). python -X utf8 research/wave26/s-es/addendum.py <folder with nq.json h0..h4.json hcoarse.json es28.json> -> addendum.json"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import study as Y
Y.PER["2026"] = ("2026-01-05", "2026-12-23"); BK = ("ATLAS",) + Y.MEM + ("LIT",)


def books(G, M):
    ok = lambda L: [t for t in L if not M.straddles(t["entry_t"], t["exit_t"])]
    o = {m: ok(G[m]) for m in Y.MEM + ("LIT",) if m in G}; o["ATLAS"] = Y.book([dict(t, mem=m) for m in Y.MEM for t in o[m]]); return o


def main(S):
    J = lambda f: json.load(open(os.path.join(S, f))); rng = np.random.default_rng(27); NQ, ES = Y.Mkt("NQ"), Y.Mkt("ES"); R = {}
    base = J("nq.json"); base["LIT"] = J("litnq.json")["LIT"]; sets = {"normal": books(base, NQ), "coarse": books(J("hcoarse.json"), NQ), **{f"+{h} min": books(J(f"h{h}.json"), NQ) for h in range(5)}}
    R["score"] = {k: {m: Y.score(Y.own(T[m], "NQ"), "NQ") for m in BK} for k, T in sets.items()}
    g = lambda T: float(np.mean([t["gross_r"] for t in Y.inp(Y.own(T, "NQ"), "2026")])); R["H"] = {}
    for m in BK:
        x = [g(sets[f"+{h} min"][m]) for h in range(5)]; R["H"][m] = dict(gross_r=[round(v, 3) for v in x], avg_1_4=round(float(np.mean(x[1:])), 3), kept=round(float(np.mean(x[1:]) / x[0]), 2))
    key = lambda T: {(t["entry_t"] // 1800, t["dir"]) for t in Y.inp(T, "2026")}
    R["H_same_trades"] = {m: [round(len({k for k in key(sets["+0 min"][m]) if any((k[0] + e, k[1]) in key(sets[f"+{h} min"][m]) for e in (-1, 0, 1))}) / len(key(sets["+0 min"][m])), 2) for h in range(5)] for m in BK}
    R["C2_periods"] = {m: Y.score(Y.swap(sets["normal"][m], NQ, ES, 300 if m == "LIT" else 0)[0], "ES") for m in BK}
    R["I"] = {}
    for m in ("ATLAS",) + Y.MEM:
        T = Y.own(sets["normal"][m], "NQ"); w = list(Y.weeks(Y.inp(T, "P0"), "gross_r").values()); s = np.array([sum(x) for x in w]); n = np.array([len(x) for x in w]); r = {}
        for p in ("2026", "P2", "P3", "P4"):
            L = Y.inp(T, p); i = rng.integers(0, len(w), (Y.NBOOT, max(1, round(len(L) / n.mean())))); me = float(np.mean([t["gross_r"] for t in L]))
            r[p] = dict(n=len(L), gross_r=round(me, 3), range90=Y.rngs(Y.boot_mean(L, "gross_r", rng)), p_old_edge_gives_this=round(float((s[i].sum(1) / n[i].sum(1) >= me).mean()), 4))
        R["I"][m] = r
    json.dump(R, open(os.path.join(Y.HERE, "addendum.json"), "w"), indent=1, default=float); return R


if __name__ == "__main__":
    R = main(sys.argv[1]); f = lambda s: " | ".join(f"{p}: n{v['n']} gR{v['gross_r']} R{v['net_r']} PF{v['pf']} ${v['net']} dd{v['dd']}" for p, v in s.items() if p in ("P0", "P1", "P2", "P3", "P4", "2026"))
    for k, T in R["score"].items():
        for m in BK: print(k, m, f(T[m]))
    for k in ("H", "H_same_trades", "I"): [print(k, m, v) for m, v in R[k].items()]
    for m, v in R["C2_periods"].items(): print("C2", m, f(v))
