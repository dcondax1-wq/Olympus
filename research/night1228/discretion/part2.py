"""Part 2: three plain plays x the early read, the shuffled-read check. python part2.py -> part2.json"""
from lane import *
M = Mkt(); R = M.R; h = held(); K = [int(r.k) for r in R.itertuples() if r.adr == r.adr and r.loc == r.loc and r.day not in h]; days = [M.B.days[k] for k in K]
R["ai_vs"] = 0
PL = {}
for clk in (10, 1030):
    side = R.otd if clk == 10 else R.ai
    for ex in ("hold", "2R"):
        PL[f"BREAK {clk} {ex}"] = [M.brk(k, clk, ex=ex) for k in K]; PL[f"PULL {clk} {ex}"] = [M.pull(k, clk, int(side[k]), ex) for k in K]
    PL[f"FADE {clk} far"] = [M.fade(k, clk) for k in K]; PL[f"FADE {clk} mid"] = [M.fade(k, clk, tg="mid") for k in K]
CTX = {10: ("ot", "loc", "orb"), 1030: ("ot", "ibw", "aiv")}; out = dict(days=len(K), base={}, cells={}); rng = np.random.default_rng(5); best = []; world = None; keep = []
yr = np.array(days) >= "2026"
for nm, W in PL.items():
    X = [w for w in W if w]; out["base"][nm] = dict(mid=score(X, days), worst=score(X, days, WORST))
    clk = int(nm.split()[1]); p = np.array([pnl(w) / (M.adr[w["k"]] * PV) if w else np.nan for w in W]); us = np.array([pnl(w) if w else np.nan for w in W]); ok = ~np.isnan(p)
    d = np.array([w["d"] if w else 0 for w in W])
    for c in CTX[clk]:
        lab = np.array(["with" if a and a == x else "against" if a else "none" for a, x in zip(R.ai.to_numpy()[K], d)]) if c == "aiv" else R[c].to_numpy()[K]
        for v in sorted(set(lab[ok])):
            m = ok & (lab == v)
            if m[~yr].sum() < 30 or m[yr].sum() < 10: continue
            A, B_ = us[m & ~yr], us[m & yr]; f = lambda x: dict(n=len(x), win=round(100 * (x > 0).mean()), pf=round(x[x > 0].sum() / max(1e-9, -x[x < 0].sum()), 2), net=round(x.sum()), avg=round(x.mean(), 1))
            t = lambda q: q.mean() / q.std(ddof=1) * math.sqrt(len(q)); out["cells"][f"{nm} | {c}={v}"] = dict(a=f(A), b=f(B_), t=round(float(t(p[m])), 2), min_t=round(float(min(t(p[m & ~yr]), t(p[m & yr]))), 2))
        keep.append((p, ok, lab, nm, c))
def best_of(shuffle):
    bt = bm = -9.
    for p, ok, lab, nm, c in keep:
        L = lab.copy()
        if shuffle: ix = np.flatnonzero(ok); L[ix] = lab[ix][rng.permutation(len(ix))]
        for v in set(lab[ok]):
            m = ok & (L == v); a, b = p[m & ~yr], p[m & yr]
            if len(a) < 30 or len(b) < 10: continue
            q = p[m]; bt = max(bt, q.mean() / q.std(ddof=1) * math.sqrt(len(q))); bm = max(bm, min(a.mean() / a.std(ddof=1) * math.sqrt(len(a)), b.mean() / b.std(ddof=1) * math.sqrt(len(b))))
    return bt, bm
real = best_of(False); Wd = np.array([best_of(True) for _ in range(1000)])
out["shuffled_reads"] = dict(cells=len(out["cells"]), real_best_t=round(real[0], 2), shuffled_best_t_p50_p95=[round(x, 2) for x in np.percentile(Wd[:, 0], (50, 95))], p_t=float((Wd[:, 0] >= real[0]).mean()),
                             real_best_min_t=round(real[1], 2), shuffled_min_t_p50_p95=[round(x, 2) for x in np.percentile(Wd[:, 1], (50, 95))], p_min_t=float((Wd[:, 1] >= real[1]).mean()))
json.dump(out, open(os.path.join(HERE, "part2.json"), "w"), indent=1, default=float)
for n, b in out["base"].items(): print(n, "||", line(b["mid"])); print("      worst fills:", line(b["worst"], ("2021-25", "all")))
print(out["shuffled_reads"])
for n, c in sorted(out["cells"].items(), key=lambda z: -z[1]["min_t"]): print(f"{n:38s} 21-25 {c['a']}  26 {c['b']}  t {c['t']} min {c['min_t']}")
