"""Part B: the 192 candidate standards on the made-up strategies, the pick by PREREG's written rule, and the paper-forward stage.
python -X utf8 standard.py -> standard.json"""
import itertools, json, math, os
import numpy as np, pandas as pd
import core as K
D = pd.read_csv(os.path.join(K.HERE, "sims.csv.gz")); H = D[D["shape"] == "H"].copy()
G = {k: v.index for k, v in H.groupby(["cell", "tpw"])}; pos = {i: n for n, i in enumerate(H.index)}
IX = {k: np.array([pos[i] for i in v]) for k, v in G.items()}


def rules(t, y26, yrs, plat, tw, wo):
    m = (H.t >= t).to_numpy()
    if y26: m = m & (H.net26 > 0).to_numpy()
    if yrs: m = m & (H.yrs >= yrs).to_numpy()
    if plat: m = m & (H.plat >= 0.8).to_numpy()
    if tw: m = m & (H.ptw <= 0.05).to_numpy()
    if wo: m = m & (H.wo10 > 0).to_numpy()
    return m


def rates(m): return {k: 100 * float(m[ix].mean()) for k, ix in IX.items()}


rows = []
for g in itertools.product((1.0, 1.5, 2.0, 2.5), (0, 1), (0, 3, 4), (0, 1), (0, 1), (0, 1)):
    r = rates(rules(*g)); fp = max(r[(c, w)] for c in ("random", "PF1.00") for w in (1, 3, 5)); tun = max(r[("best of 10", w)] for w in (1, 3, 5))
    pw = float(np.mean([r[(c, w)] for c in ("PF1.20", "PF1.30") for w in (3, 5)])); nr = 1 + sum(1 for x in g[1:] if x)
    rows.append(dict(t=g[0], y26=g[1], yrs=g[2], plat=g[3], twins=g[4], wo10=g[5], worst_noise=round(fp, 2), best_of_10=round(tun, 2), power=round(pw, 2), rules=nr))
R = pd.DataFrame(rows); ok = R[(R.worst_noise <= 2.5) & (R.best_of_10 <= 20)].sort_values("power", ascending=False)
print(len(ok), "of", len(R), "gates meet both noise limits"); print(ok.head(12).to_string())
best = ok[ok.power >= ok.power.max() - 1].sort_values(["rules", "power"], ascending=[True, False]).iloc[0]; print("PICK", best.to_dict())
gp = tuple(best[["t", "y26", "yrs", "plat", "twins", "wo10"]]); m = rules(*gp); r = rates(m)
cells = ["random", "PF1.00", "PF1.10", "PF1.20", "PF1.30", "PF1.50", "best of 10", "best of 50", "best of 200", "dies 2025"]
T = {c: {w: round(r[(c, w)], 1) for w in (1, 3, 5)} for c in cells}; print(pd.DataFrame(T).T.to_string())
one = {}
for nm, mm in (("t>=2", H.t >= 2), ("t>=1.5", H.t >= 1.5), ("2026>0", H.net26 > 0), ("3 of 4 years", H.yrs >= 3), ("4 of 4 years", H.yrs >= 4), ("plateau", H.plat >= .8), ("twins", H.ptw <= .05), ("without best 10", H.wo10 > 0), ("both 2026 halves + 2021-25", H.house), ("worst fills > 0", H.worst > 0)):
    q = rates(mm.to_numpy()); one[nm] = {c: {w: round(q[(c, w)], 1) for w in (1, 3, 5)} for c in cells}
print("\neach rule alone, 3-5 a week mean % passing"); print(pd.DataFrame({nm: {c: np.mean([v[c][3], v[c][5]]) for c in cells} for nm, v in one.items()}).round(0).to_string())
# worth in $ a month on 1 MNQ of the made-up edges
mo = {f"{c} {w}/wk": round(float(H.mo.to_numpy()[IX[(c, w)]].mean())) for c in cells[:6] for w in (1, 3, 5)}; sh = {}
print("median $ a month", mo)
if __name__ == "__main__":
    json.dump(dict(pick=best.to_dict(), table=T, alone=one, usd_month=mo, n_meet=len(ok), top=ok.head(12).to_dict("records")), open(os.path.join(K.HERE, "standard.json"), "w"), indent=1, default=float)

# ---- tie-break table, tries table, forward stage (made-up strategies only)
tied = ok[ok.power >= ok.power.max() - 1]
print("\ntied gates and an edge that died in 2025 (mean % passing at 3 and 5 a week)"); tt = []
for _, b in tied.iterrows():
    q = rates(rules(*tuple(b[["t", "y26", "yrs", "plat", "twins", "wo10"]]))); tt.append({**b.to_dict(), "dead2025": round((q[("dies 2025", 3)] + q[("dies 2025", 5)]) / 2, 1)})
print(pd.DataFrame(tt).to_string())
FINAL = (1.0, 1, 0, 0, 1, 1)                                       # frozen in PREREG addendum 1
q = rates(rules(*FINAL)); TF = {c: {w: round(q[(c, w)], 1) for w in (1, 3, 5)} for c in cells}; print("\nFINAL standard", FINAL); print(pd.DataFrame(TF).T.to_string())
tries = {}
for n, c in ((1, "PF1.00"), (10, "best of 10"), (50, "best of 50"), (200, "best of 200")):
    for t in np.arange(1.0, 5.01, 0.1):
        m = rates(rules(round(t, 1), 1, 0, 0, 1, 1))
        if np.mean([m[(c, w)] for w in (3, 5)]) <= 2.5: break
    tries[n] = dict(t=round(float(t), 1), noise=round(float(np.mean([m[(c, w)] for w in (3, 5)])), 1), pf120=round(float(np.mean([m[("PF1.20", w)] for w in (3, 5)])), 1), pf130=round(float(np.mean([m[("PF1.30", w)] for w in (3, 5)])), 1))
print("\nt needed on 2021-25 so that at most 2.5% of the best-of-N no-edge picks pass"); print(pd.DataFrame(tries).T.to_string())
import gatesim as GS                                               # the same universe, for the paper-forward stage
rng = np.random.default_rng(7); fw = {}
for nm, tg in (("PF1.00", 1.0), ("PF1.20", 1.2), ("PF1.30", 1.3)):
    qq = GS.solve("H", tg); d, s, sd = GS.draw(rng, "H", 5, qq)
    pool = np.concatenate([GS.U["H"][1][x[2], x[0], x[1]] for x in (GS.draw(rng, "H", 5, qq) for _ in range(200))]); mu = pool.mean()
    ref = {"PF1.00": None}.get(nm, mu)
    for n in (30, 60, 100, 150, 250):
        X = rng.choice(pool, (8000, n)); net = X.sum(1); g = np.clip(X, 0, None).sum(1); l = -np.clip(X, None, 0).sum(1); e = np.cumsum(X, 1); dn = (np.maximum.accumulate(e, 1) - e).max(1)
        fw.setdefault(nm, {})[n] = dict(net_pos=round(100 * float((net > 0).mean()), 1), pf110=round(100 * float((g / l >= 1.1).mean()), 1), pf120=round(100 * float((g / l >= 1.2).mean()), 1), dd95=round(float(np.percentile(dn, 95))))
print("\npaper forward: % clearing"); print(json.dumps(fw, indent=0))
if __name__ == "__main__":
    J = json.load(open(os.path.join(K.HERE, "standard.json"))); J.update(final=dict(t=1.0, y26=1, twins=1, wo10=1), final_table=TF, tied=tt, tries=tries, forward=fw); json.dump(J, open(os.path.join(K.HERE, "standard.json"), "w"), indent=1, default=float)
