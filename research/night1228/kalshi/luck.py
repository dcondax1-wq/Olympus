"""L2 / L3: how much of a clock's win rate survives (all gold / silver clocks), luck bar to Dec 28. Results only, no price needed. -> luck.json"""
import json, collections, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
M = markets(["GOLD", "SILVER"]); LEG = {("GOLD", "05:15"): 0, ("GOLD", "16:45"): 1, ("SILVER", "16:45"): 1, ("SILVER", "05:15"): 0, ("SILVER", "16:00"): 0, ("GOLD", "16:00"): 0}; LIVE = [("GOLD", "05:15"), ("GOLD", "16:45"), ("SILVER", "16:45")]
def cells(a, b, least):
    C = collections.defaultdict(list)
    for m in M:
        if a <= m["d"] <= b: C[(m["s"], m["h"])].append((m["d"], m["up"]))
    return {k: v for k, v in C.items() if len(v) >= least}
A, B = cells(*FIND, 40), cells(*NEW, 15); ks = [k for k in A if k in B]; out = {"clocks": len(ks), "find_days": len({m["d"] for m in M if FIND[0] <= m["d"] <= FIND[1]}), "new_days": len({m["d"] for m in M if NEW[0] <= m["d"] <= NEW[1]})}
up = lambda C, k: float(np.mean([u for _, u in C[k]]))
def shrink(keys):
    x = np.array([up(A, k) - .5 for k in keys]); y = np.array([up(B, k) - .5 for k in keys]); n = np.array([len(A[k]) for k in keys]); b = float((x * y).sum() / (x * x).sum())
    return dict(clocks=len(keys), slope=round(b, 3), spread_find=round(float(x.std()), 4), spread_if_all_luck=round(float(np.sqrt(.25 / n).mean()), 4), real_part_of_spread=round(float(max(0, 1 - (.25 / n).mean() / (x * x).mean())), 3))
out["shrink all clocks"] = shrink(ks); out["shrink without the six legs found"] = shrink([k for k in ks if k not in LEG])
out["shrink only strong clocks (z>=2 in FIND, not the six)"] = shrink([k for k in ks if k not in LEG and abs(up(A, k) - .5) * 2 * len(A[k]) ** .5 >= 2])
r = {}
for k, s in LEG.items():
    f, n = [u == bool(s) for _, u in A[k]], [u == bool(s) for _, u in B[k]]
    r[f"{k[0]} {k[1]} {'UP' if s else 'DOWN'}"] = dict(find_n=len(f), find_won=round(np.mean(f), 3), new_n=len(n), new_won=round(np.mean(n), 3), z_new=round((2 * sum(n) - len(n)) / len(n) ** .5, 2))
out["legs"] = r
def pool(keys, C): x = [u == bool(LEG[k]) for k in keys for _, u in C[k]]; return round(float(np.mean(x)), 4), len(x)
out["live 3"] = dict(find=pool(LIVE, A), new=pool(LIVE, B)); fw, nw = out["live 3"]["find"][0], out["live 3"]["new"][0]
out["live 3"]["share of the FIND surplus over a coin that was still there in NEW"] = round((nw - .5) / (fw - .5), 3)
# luck bar: gold and silver share one coin a window, best of all clocks and both sides, whole record
def luck(C, S=4000, seed=3):
    H = sorted({h for _, h in C}); g = np.random.default_rng(seed); Z = []
    for h in H:
        X, Y = dict(C.get(("GOLD", h), [])), dict(C.get(("SILVER", h), [])); D_ = sorted(set(X) | set(Y)); f = g.integers(0, 2, (S, len(D_))).astype(bool)
        for m in (X, Y):
            if m: has = np.array([d in m for d in D_]); u = np.array([m.get(d, False) for d in D_]); k = has.sum(); Z.append(np.abs(2 * ((f ^ u) & has).sum(1) - k) / k ** .5)
    return np.sort(np.stack(Z, 1), 1)
for nm, C in (("FIND", A), ("NEW", B), ("ALL", cells(FIND[0], NEW[1], 60))):
    Z = luck(C); t1, t3 = Z[:, -1], Z[:, -3:].mean(1); z = {k: (2 * sum(u for _, u in v) - len(v)) / len(v) ** .5 for k, v in C.items()}; order = sorted(z, key=lambda k: -abs(z[k]))
    zl = [z[k] * (1 if LEG[k] else -1) for k in LIVE]
    out["luck bar " + nm] = dict(clocks=len(C), best_by_luck_95=round(float(np.percentile(t1, 95)), 2), legs={f"{k[0]} {k[1]}": dict(z=round(z[k] * (1 if LEG[k] else -1), 2), rank=1 + order.index(k), luck_best_as_good=round(float((t1 >= z[k] * (1 if LEG[k] else -1)).mean()), 4)) for k in LEG},
        live3_mean_z=round(float(np.mean(zl)), 2), luck_best3_as_good=round(float((t3 >= np.mean(zl)).mean()), 4), top8=[[*k, "UP" if z[k] > 0 else "DOWN", len(C[k]), round(z[k], 2)] for k in order[:8]])
json.dump(out, open(HERE + "/luck.json", "w"), indent=1); print(json.dumps(out, indent=0).replace("\n", " ").replace("}, ", "},\n"))
