"""python facts.py DIR  -> facts.json: what 15-minute Bitcoin windows did since Jan 2021 (description only)"""
import sys, json, os, numpy as np, datetime as dt
from zoneinfo import ZoneInfo
W = np.load(sys.argv[1] + "/win.npz"); c, y, mv = W["close"], W["y"], W["move"]; day = c // 86400; rng = np.random.default_rng(3); u, di = np.unique(day, return_inverse=True)
def share(sel):
    a = np.bincount(di[sel], y[sel], len(u)); n = np.bincount(di[sel], minlength=len(u)); i = rng.integers(0, len(u), (1000, len(u))); b = a[i].sum(1) / n[i].sum(1); return [round(100 * a.sum() / n.sum(), 2), round(100 * np.percentile(b, 2.5), 2), round(100 * np.percentile(b, 97.5), 2), int(n.sum())]
ny = np.array([dt.datetime.fromtimestamp(int(t) - 900, ZoneInfo("America/New_York")) .hour for t in c]); dow = np.array([dt.datetime.fromtimestamp(int(t) - 900, ZoneInfo("America/New_York")).weekday() for t in c]); full = np.concatenate([[False] * 5, c[5:] - c[:-5] == 4500]); O = {"all": share(np.ones(len(c), bool))}
for k in (1, 2, 3, 5):
    up = full & np.all([np.roll(y, j) for j in range(1, k + 1)], 0); dn = full & np.all([~np.roll(y, j) for j in range(1, k + 1)], 0); O[f"up after {k} up"] = share(up); O[f"up after {k} down"] = share(dn)
sd = np.array([np.std(mv[max(0, i - 96):i]) if i > 96 else np.nan for i in range(len(mv))]); pm, ps = np.roll(mv, 1), np.roll(sd, 0); O["up after a big up window (2x normal)"] = share(full & (pm > 2 * ps)); O["up after a big down window (2x normal)"] = share(full & (pm < -2 * ps))
for h in range(24): O[f"NY hour {h}"] = share(ny == h)
for d, n in enumerate("Mon Tue Wed Thu Fri Sat Sun".split()): O[n] = share(dow == d)
for yr in range(2021, 2027): s = np.array([dt.datetime.utcfromtimestamp(int(t)).year == yr for t in c]); O[f"{yr} up"] = share(s); O[f"{yr} up after 1 up"] = share(s & full & np.roll(y, 1))
json.dump(O, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "facts.json"), "w"), indent=0); [print(k, v) for k, v in O.items()]
