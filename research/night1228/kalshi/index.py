"""N: S&P / Nasdaq. N1 quarter-hour clocks and N2 late-day momentum on NQ futures 5-minute bars (Oct 2021 - Dec 2026). -> index.json"""
import csv, json, sys, os, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
R = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
def load(f):
    X = collections.defaultdict(dict)
    for r in csv.DictReader(open(f"{R}/data/{f}")):
        t = int(float(r["time"])); e = D.datetime.fromtimestamp(t, ET)
        if e.weekday() < 5 and 9 * 60 + 30 <= e.hour * 60 + e.minute < 16 * 60: X[str(e.date())][e.hour * 60 + e.minute] = (float(r["open"]), float(r["close"]), float(r["high"]), float(r["low"]))
    return {d: v for d, v in X.items() if len(v) >= 76}
NQ, ES = load("NQ_5m.csv"), load("ES_5m.csv"); PER = {"2021-23": ("2021", "2023-12-31"), "2024-25": ("2024", "2025-12-31"), "2021-25": ("2021", "2025-12-31"), "2026 Jan-Jun": ("2026-01", "2026-06-30"), "2026 Jul-Dec": ("2026-07", "2026-12-31")}
out = {"days": {"NQ": len(NQ), "ES": len(ES)}}; pick = lambda P: [d for d in sorted(NQ) if PER[P][0] <= d <= PER[P][1]]
px = lambda X, d, m: X[d][m][0] if m in X[d] else X[d][m - 5][1] if m - 5 in X[d] else None        # price at clock minute m
N1 = []
for q in range(26):
    a = 570 + 15 * q; row = dict(open=f"{a // 60:02d}:{a % 60:02d}")
    for P in PER:
        u = [px(NQ, d, a + 15) > px(NQ, d, a) for d in pick(P) if px(NQ, d, a) and px(NQ, d, a + 15) and px(NQ, d, a + 15) != px(NQ, d, a)]; row[P] = [len(u), round(float(np.mean(u)), 4), round((2 * sum(u) - len(u)) / len(u) ** .5, 2)]
    N1.append(row)
out["N1"] = N1; out["N1 picked"] = [r for r in N1 if abs(r["2021-25"][2]) >= 2.5 and (r["2021-23"][2] > 0) == (r["2024-25"][2] > 0)]
ds = sorted(NQ); prev = {b: a for a, b in zip(ds, ds[1:])}; O = {d: NQ[d][570][0] for d in ds}; C = {d: NQ[d][955][1] for d in ds if 955 in NQ[d]}
mv = collections.defaultdict(list); noise = {}                                    # noise area: mean |move from the open| at that minute over the 14 days before (research/noise27)
for d in ds:
    for m in (900, 930, 945):
        p = px(NQ, d, m)
        if p:
            h = [v for _, v in mv[m][-14:]]
            if len(h) == 14 and d in prev and prev[d] in C:
                s = float(np.mean(h)); noise[(d, m)] = 1 if p > max(O[d], C[prev[d]]) * (1 + s) else -1 if p < min(O[d], C[prev[d]]) * (1 - s) else 0
            mv[m].append((d, abs(p / O[d] - 1)))
N2 = []
for m in (900, 930, 945):
    for nm in ("since yesterday's close", "first half hour", "outside the noise area"):
        row = dict(at=f"{m // 60}:{m % 60:02d}", signal=nm)
        for P in PER:
            u = []
            for d in pick(P):
                p = px(NQ, d, m)
                if d not in prev or prev[d] not in C or d not in C or not p or C[d] == p: continue
                s = np.sign(p - C[prev[d]]) if nm[0] == "s" else np.sign(px(NQ, d, 600) - C[prev[d]]) if nm[0] == "f" else noise.get((d, m), 0)
                if s: u.append((C[d] > p) == (s > 0))
            row[P] = [len(u), round(float(np.mean(u)), 4) if u else None]
        N2.append(row)
out["N2"] = N2; json.dump(out, open(HERE + "/index.json", "w"), indent=1)
if __name__ == "__main__": print(out["days"]); [print(r["open"], r["2021-25"], r["2021-23"][1], r["2024-25"][1], r["2026 Jan-Jun"], r["2026 Jul-Dec"]) for r in N1]; print("picked", [r["open"] for r in out["N1 picked"]]); [print(r) for r in N2]
