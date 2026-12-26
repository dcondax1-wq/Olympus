"""Lane s-phase: gate, kept shares, shift-proof $. python -X utf8 research/wave26/s-phase/score.py <folder with nq.json, b*.json, t*.json, f*_*.json> -> results.json"""
import glob, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "s-es"))
import study as Y
from addendum import books
Y.PER = {"A": ("2021-10-18", "2023-12-31"), "B": ("2024-01-01", "2025-04-13"), "C": ("2025-04-14", "2025-12-31"), "D": ("2026-01-05", "2026-06-30"), "E": ("2026-07-01", "2026-12-23"),
         "2021-25": ("2021-10-18", "2025-12-31"), "2026": ("2026-01-05", "2026-12-23")}
MM = ("ATLAS",) + Y.MEM; P = list(Y.PER)


def mean_r(T, p, f="gross_r"): L = Y.inp(Y.own(T, "NQ"), p); return (float(np.mean([t[f] for t in L])) if L else np.nan), len(L)
def account(T, p, days):
    a, z = Y.PER[p]; L = Y.inp(Y.own(T, "NQ"), p); D = {}
    for t in L: q = Y.sized(t, "NQ", 250); D.setdefault(t["day"], []).append((q * t["usd"], q * t["w"] * 2))
    dd = [d for d in days if a <= d <= z]; x = np.array([sum(u for u, _ in D.get(d, ())) for d in dd]); e, y = (Y.eval25(D, days, a, z, k) for k in ("eval", "pay"))
    return dict(trades=len(L), month=x.sum() / Y.months(p), dd=Y.dd(x), eval=e["pass_pct"], pay=y["pass_pct"])


def main(S):
    NQ = Y.Mkt("NQ"); J = lambda f: books(json.load(open(f"{S}/{f}.json")), NQ); days = sorted(d for d in set(NQ.day) if d <= "2026-12-23"); R = {}
    norm = J("nq"); tab = lambda B, m: {p: [round(v, 3), n] for p in P for v, n in [mean_r(B[m], p)]}; R["normal"] = {m: tab(norm, m) for m in MM}
    big = {k: J(k) for k in ("b10_0", "b10_5", "b15_0", "b15_5", "b15_10")}; R["road1"] = {k: {m: tab(B, m) for m in MM} for k, B in big.items()}
    true = [J(f"t{h}") for h in range(5)]; F = {(s, h): J(f"f{s}_{h}") for s in range(1, 6) for h in range(1, 5) if os.path.exists(f"{S}/f{s}_{h}.json")}; R["fills"] = len(F)
    avg = lambda L, m, p: float(np.mean([mean_r(b[m], p)[0] for b in L])); tol = {"ATLAS": .12, **{m: .25 for m in Y.MEM}}
    R["benchmark_offset0_same_as_normal"] = all(mean_r(true[0][m], "2026") == mean_r(norm[m], "2026") for m in MM); R["true_each"] = {m: [round(mean_r(b[m], "2026")[0], 3) for b in true] for m in MM}
    R["gate"] = {m: dict(real=round(avg(true[1:], m, "2026"), 3), filled=round(avg(F.values(), m, "2026"), 3), by_fill=[round(avg([b for (s, h), b in F.items() if s == q], m, "2026"), 3) for q in sorted({s for s, _ in F})]) for m in MM}
    for m, g in R["gate"].items(): g["ok"] = abs(g["real"] - g["filled"]) <= tol[m]
    R["gate_passed"] = all(g["ok"] for g in R["gate"].values())
    R["road2"] = {m: {p: dict(normal=round(mean_r(norm[m], p)[0], 3), shifted=round(avg(F.values(), m, p), 3), shifted_net=round(float(np.mean([mean_r(b[m], p, "r")[0] for b in F.values()])), 3), normal_net=round(mean_r(norm[m], p, "r")[0], 3),
                              fills=[round(avg([b for (s, h), b in F.items() if s == q], m, p), 3) for q in sorted({s for s, _ in F})]) for p in P} for m in MM}
    for m in MM:
        for p in P: r = R["road2"][m][p]; r["kept"] = round(r["shifted"] / r["normal"], 2) if r["normal"] >= .05 else None
    sp = {}
    for nm, m in (("SP1 EMA alone", "EMA"), ("SP2 all three", "ATLAS")):
        sp[nm] = {}
        for p in ("2021-25", "2026"):
            N = account(norm[m], p, days); L = [account(b[m], p, days) for b in (true[1:] if p == "2026" else F.values())]; mix = {k: round(.2 * N[k] + .8 * float(np.mean([x[k] for x in L]))) for k in N}
            sp[nm][p] = dict(normal={k: round(v) for k, v in N.items()}, shift_proof=mix, month_range=[round(min(x["month"] for x in L)), round(max(x["month"] for x in L))])
    R["shift_proof"] = sp; json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1); return R


if __name__ == "__main__":
    R = main(sys.argv[1])
    for k in ("fills", "benchmark_offset0_same_as_normal", "gate_passed"): print(k, R[k])
    for k in ("normal", "true_each", "gate"): [print(k, m, v) for m, v in R[k].items()]
    for k, B in R["road1"].items(): [print(k, m, v) for m, v in B.items()]
    for m, B in R["road2"].items(): [print("road2", m, p, v) for p, v in B.items()]
    [print(k, p, v) for k, B in R["shift_proof"].items() for p, v in B.items()]
