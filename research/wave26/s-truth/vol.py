"""Exploratory: do ATLAS's trades do better when the market moves more? NQ's mean daily range over the 20 sessions BEFORE the trade, in points (the tape is back-adjusted, so a % would be wrong); thirds fixed on
2021-25. Net R at CM costs per third, plus a shuffle p (months shuffled, so clustered days are not counted as independent). True price level. -> vol.json"""
import json, os
import numpy as np, pandas as pd
import lib as L
from ranges import W, TMP

T = json.load(open(os.path.join(TMP, "T_true.json")))
B = L.book(T, W)
df = L.tape()
day = pd.to_datetime(df.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
g = df.groupby(day.values)
r = (g.high.max() - g.low.min())[g.size() > 100]
v = r.rolling(20).mean().shift(1)
rng = np.random.default_rng(3)
out = {"tries": 0}
for k, U in (("BOOK", B), *((m, T[m]) for m in L.MEM)):
    f = pd.DataFrame([{"day": u["day"], "R": L.rr(u, "CM"), "R1": L.rr(u, "C1")} for u in U if L.SINCE <= u["day"] <= L.END])
    f["v"] = f.day.map(v)
    f = f.dropna()
    old = f[f.day < "2026"]
    c = np.quantile(old.v, [1 / 3, 2 / 3])
    o = out[k] = {"cuts_points": [round(float(x)) for x in c]}
    for p, q in (("2021-25", old), ("2026 Jul-Dec", f[f.day >= "2026-07-01"])):
        i = np.searchsorted(c, q.v)
        o[p] = {n: {"n": int((i == j).sum()), "R_CM": round(float(q.R[i == j].mean()), 3) if (i == j).any() else None, "R_C1": round(float(q.R1[i == j].mean()), 3) if (i == j).any() else None} for j, n in enumerate(("calm", "middle", "wild"))}
    rho = old.v.corr(old.R, method="spearman")
    mon = old.day.str[:7]
    ms, vm = mon.unique(), old.v.groupby(mon).mean()
    code = pd.Categorical(mon, categories=ms).codes
    x = vm.reindex(ms).to_numpy()
    real = np.corrcoef(x[code], old.R)[0, 1]
    null = [np.corrcoef(rng.permutation(x)[code], old.R)[0, 1] for _ in range(2000)]
    o["2021-25 link"] = {"rank_corr": round(float(rho), 3), "p_months_shuffled": round((1 + sum(n >= real for n in null)) / 2001, 3)}
    out["tries"] += 1
json.dump(out, open("vol.json", "w"), indent=1)
for k, x in out.items(): print(k, x)

# is it one window, one year or one direction? (all rows shown)
rows = {}
hh = pd.concat([pd.Series([u["day"] for u in U]) for U in (B,)])
for name, U in (("BOOK", B), ("MD", T["MD"])):
    f0 = pd.DataFrame([{"day": u["day"], "R": L.rr(u, "CM"), "d": u["dir"], "usd": L.usd(u, "CM")} for u in U if L.SINCE <= u["day"] <= L.END])
    for w in (5, 10, 20, 40, 60):
        f = f0.assign(v=f0.day.map(r.rolling(w).mean().shift(1))).dropna()
        old = f[f.day < "2026"]
        cut = old.v.quantile(2 / 3)
        hi = old[old.v >= cut]
        rows[f"{name} last {w} days"] = {"cut_points": round(float(cut)), "wild_R": round(float(hi.R.mean()), 3), "rest_R": round(float(old[old.v < cut].R.mean()), 3)}
        if w == 20:
            rows[f"{name} by year"] = {y: {"wild": [int(len(a)), round(float(a.R.mean()), 3) if len(a) else None], "rest": [int(len(b)), round(float(b.R.mean()), 3) if len(b) else None]}
                                       for y in ("2021", "2022", "2023", "2024", "2025", "2026") for a, b in [(f[(f.day.str[:4] == y) & (f.v >= cut)], f[(f.day.str[:4] == y) & (f.v < cut)])]}
            rows[f"{name} by side"] = {s: [round(float(hi[hi.d == d].R.mean()), 3), round(float(old[(old.v < cut) & (old.d == d)].R.mean()), 3)] for s, d in (("buy", 1), ("sell", -1))}
rows["NQ range now (20 days to the end of the tape)"] = round(float(r.tail(20).mean()))
rows["share of days above the cut by year"] = {y: round(100 * float((v[v.index.str[:4] == y] >= 347).mean())) for y in ("2021", "2022", "2023", "2024", "2025", "2026")}
out["checks"] = rows
json.dump(out, open("vol.json", "w"), indent=1)
for k, x in rows.items(): print(k, x)
