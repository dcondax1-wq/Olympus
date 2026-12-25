"""Checks for base.py / power.py:  python -X utf8 research/flowbase/d-nqflow/test_nqflow.py  (needs data/pc_days only for the last two)."""
import copy, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B, power as P

ok = 0
def chk(c, m):
    global ok
    print("ok  " if c else "FAIL", m); ok += 0 if c else 1

def walk(n, seed=1, drift=0.0):
    r = np.random.default_rng(seed); S = []; d0 = pd.bdate_range("2024-01-01", periods=n)
    for k in range(n):
        p = 20000 + np.cumsum(r.normal(drift, 3, 78 * 40)).reshape(78, 40)
        o = np.r_[20000, p[:-1, -1]]; c = p[:, -1]
        h, l = np.maximum(p.max(1), o), np.minimum(p.min(1), o)
        S.append(dict(date=str(d0[k].date()), o=o, h=h, l=l, c=c, v=np.ones(78), f=r.normal(0, 100, 78) + 5 * (c - o), onh=20060., onl=19940., rh=h.max(), rl=l.min(), off=0.))
    return S

S = walk(300); e = B.events(S); hv = e[e.z.abs() >= 1]
days = sorted(e.date.unique()); W = B._boot(days)
c = B.cell(hv, days, W)
chk(abs(c["p"] - 50) < 3 * c["se"], f"random walk gives a coin: {c['p']} +- {c['se']}")
T = copy.deepcopy(S); n, i = 50, 40
for k in "ohlcf": T[n][k][i + 1:] = T[n][k][i + 1:] * 1.01 + 7
T[n]["rh"], T[n]["rl"] = T[n]["h"].max(), T[n]["l"].min()
a, b = e[(e.n == n) & (e.i <= i)], (lambda q: q[(q.n == n) & (q.i <= i)])(B.events(T))
f = ["s", "z", "pl", "ty", "u", "dayt", "vix", "gex", "wide"]
chk(a[f].reset_index(drop=True).equals(b[f].reset_index(drop=True)), "features do not change when the future changes")
M = copy.deepcopy(S)
for x in M:
    x["o"], x["c"], x["f"] = 40000 - x["o"], 40000 - x["c"], -x["f"]
    x["h"], x["l"] = 40000 - x["l"], 40000 - x["h"]
    x["onh"], x["onl"] = 40000 - x["onl"], 40000 - x["onh"]; x["rh"], x["rl"] = x["h"].max(), x["l"].min()
m = B.events(M)
chk(np.allclose(m.y, e.y) and (m.pl == e.pl).all(), "mirror market gives the mirror result")
# coverage of the day-clustered 95% band on days with a shared shock
r = np.random.default_rng(3); hit = nh = 0
for t in range(300):
    pd_ = np.clip(.5 + r.normal(0, .2, 84), 0, 1); k = r.poisson(5, 84); s = r.binomial(k, pd_)
    q = pd.DataFrame({"date": np.repeat(days[:84], k), "y": np.concatenate([[1.] * a + [0.] * (b - a) for a, b in zip(s, k)]), "u": 30., "m30": 0., "pts": 0.})
    c = B.cell(q, days[:84], B._boot(days[:84], t)[:400]); hit += c["lo"] <= 50 <= c["hi"]; nh += abs(c["p"] - 50) <= 1.96 * c["se_naive"]
chk(hit / 300 >= .90, f"day-clustered 95% band covers the truth {hit/3:.0f}% (naive band {nh/3:.0f}%)")
x = P.draw(np.array([200.] * 40 + [-100.] * 60), .5, 1000, r)
q, mu, sd = P.tilt(x, 1.3); g = x[x > 0].mean() * q / (-x[x <= 0].mean() * (1 - q))
chk(abs(g - 1.3) < 1e-9 and abs(mu - (q * 200 - (1 - q) * 100)) < 1e-6, "tilted pool has the exact profit factor and mean")
print("FAILED" if ok else "all passed"); sys.exit(ok)
