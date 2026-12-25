"""Own rebuild of k-ai-03 (morning odds from distance) with stronger rivals.  python -X utf8 check_k_ai_odds.py
Question: does the distance table hold on 2025-26, by day, against better rivals than one average rate, and is yesterday's level special?"""
import numpy as np, pandas as pd, sys, os
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(R, "research", "structure"))
from bars import load
C = [0, .1, .2, .3, .45, .6, .8, 1.0, 1.4, 99]
d = load("NQ", "5m"); r = d[(d.mins >= 570) & (d.mins < 960)]
g = r.groupby("day").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("close", "size"))
g = g[(g.n == 78) & (g.index >= "2021-10-18")]
g["px"] = d[d.mins == 515].set_index("day")["close"].reindex(g.index)
g["adr"] = (g.h - g.l).rolling(20).mean().shift(1)
rows = []
for k in "hlc":
    lv = g[k].shift(1); mir = 2*g.px - lv
    rows.append(pd.DataFrame(dict(day=g.index, k=k, dist=(lv-g.px).abs()/g.adr, up=(lv > g.px), y=((g.l <= lv) & (lv <= g.h))*1., m=((g.l <= mir) & (mir <= g.h))*1., px=g.px, adr=g.adr)))
x = pd.concat(rows).dropna(subset=["dist"]).reset_index(drop=True)
x["b"] = np.searchsorted(C, x.dist, side="right")-1
L = x.day.astype(str) < "2025"; T = ~L
rate = lambda key: x.set_index(key).index.map(x[L].groupby(key).y.mean()).to_numpy(float)
x["p"] = rate("b"); x["avg"] = x[L].y.mean(); x["kind"] = rate("k")
x["mirror_p"] = x.b.map(x[L].groupby("b").m.mean())
t = x[T].copy(); rng = np.random.default_rng(7)
print("rows", len(t), "days", t.day.nunique(), "touch rate", round(t.y.mean(), 3))
def skill(a, b, s=t, y="y"):
    e = pd.DataFrame(dict(day=s.day, a=(s[a]-s[y])**2, b=(s[b]-s[y])**2)).groupby("day")[["a", "b"]].sum().to_numpy()
    q = [1-e[j, 0].sum()/e[j, 1].sum() for j in rng.integers(0, len(e), (2000, len(e)))]
    return f"{1-e[:,0].sum()/e[:,1].sum():+.3f} [{np.percentile(q,2.5):+.3f} {np.percentile(q,97.5):+.3f}]"
print("Brier table", round(((t.p-t.y)**2).mean(), 4), "average", round(((t.avg-t.y)**2).mean(), 4), "rate per level", round(((t.kind-t.y)**2).mean(), 4))
print("skill vs average  ", skill("p", "avg")); print("skill vs per level", skill("p", "kind"))
for y in ("2025", "2026"): print(" ", y, skill("p", "avg", t[t.day.astype(str).str[:4] == y]))
for k in "hlc": print("  level", k, skill("p", "avg", t[t.k == k]))
D = (x.y-x.m).groupby(x.day).mean().to_numpy(); q = [D[j].mean() for j in rng.integers(0, len(D), (2000, len(D)))]
print("real level minus mirror price at the same distance: %+.3f [%+.3f %+.3f]" % (D.mean(), *np.percentile(q, [2.5, 97.5])))
print("skill vs table made from mirror prices", skill("p", "mirror_p"))
z = t.groupby("b").agg(said=("p", "mean"), was=("y", "mean"), n=("y", "size")); print(z.round(3).to_string())
