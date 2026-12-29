"""Less noisy looks at the same K8 windows: the metal's own move (Kalshi's start and end price) in units of a normal quarter hour, FIND against NEW, next to every other clock. -> drift.json"""
import json, sys, os, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
M = markets(["GOLD", "SILVER"]); out = {}; H = collections.defaultdict(list)
for m in sorted(M, key=lambda m: m["o"]):                     # a normal move = mean absolute move of the same clock over the 20 days before
    m["mv"] = 1e4 * (m["ev"] / m["fs"] - 1) if m["fs"] == m["fs"] and m["ev"] == m["ev"] else None
    h = H[(m["s"], m["h"])]; m["n"] = m["mv"] / np.mean(np.abs(h[-20:])) if m["mv"] is not None and len(h) >= 5 and np.mean(np.abs(h[-20:])) > 0 else None
    if m["mv"] is not None: h.append(m["mv"])
def T(x): x = np.clip(np.array(x, float), -4, 4); return dict(n=len(x), mean=round(float(x.mean()), 3), t=round(float(x.mean() / (x.std(ddof=1) / len(x) ** .5)), 2))
L = [("GOLD", "05:15", -1), ("GOLD", "16:45", 1), ("SILVER", "16:45", 1), ("SILVER", "05:15", -1), ("SILVER", "16:00", -1)]
for s, h, g in L:
    for b, (a, z) in (("FIND", FIND), ("NEW", NEW)): x = [g * m["n"] for m in M if m["s"] == s and m["h"] == h and a <= m["d"] <= z and m["n"] is not None]; bp = [g * m["mv"] for m in M if m["s"] == s and m["h"] == h and a <= m["d"] <= z and m["mv"] is not None]; out[f"{s} {h} {b}"] = dict(T(x), mean_bp=round(float(np.mean(bp)), 2))
for b, (a, z) in (("FIND", FIND), ("NEW", NEW)):
    d = collections.defaultdict(list)
    for s, h, g in L[:3]:
        for m in M:
            if m["s"] == s and m["h"] == h and a <= m["d"] <= z and m["n"] is not None: d[m["d"]].append(g * np.clip(m["n"], -4, 4))
    out[f"three live legs, day by day, {b}"] = T([np.mean(v) for v in d.values()])
C = collections.defaultdict(lambda: ([], []))
for m in M:
    if m["n"] is not None: C[(m["s"], m["h"])][0 if m["d"] <= FIND[1] else 1].append(m["n"])
k = [k for k, v in C.items() if len(v[0]) >= 40 and len(v[1]) >= 15 and k not in {(s, h) for s, h, _ in L}]; x = np.array([T(C[i][0])["mean"] for i in k]); y = np.array([T(C[i][1])["mean"] for i in k]); out["other clocks: how much of a FIND drift is there again in NEW (slope)"] = dict(clocks=len(k), slope=round(float((x * y).sum() / (x * x).sum()), 3))
json.dump(out, open(HERE + "/drift.json", "w"), indent=1)
for a, b in out.items(): print(a, b)
