"""s-mix: the gap opening-range rule (IBX), written from s-redteam's rule card (rt.py: ib_ext, fill). -> list of trades with the open loss"""
import csv, datetime as dt, json, os
from zoneinfo import ZoneInfo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
NY, FEE = ZoneInfo("America/New_York"), 1.90


def trades():
    a = np.loadtxt(os.path.join(ROOT, "data", "NQ_5m.csv"), delimiter=",", skiprows=1)
    T = a[:, 0].astype(np.int64); O, H, L, C = a[:, 1:5].T
    hrs = T // 3600
    off = {int(h): int(dt.datetime.fromtimestamp(int(h) * 3600, NY).utcoffset().total_seconds()) for h in np.unique(hrs)}
    loc = T + np.array([off[int(h)] for h in hrs]); M = (loc % 86400) // 60; D = (loc + 21600) // 86400
    rolls = np.array(sorted(int(r["switch_t"]) for r in json.load(open(os.path.join(ROOT, "data", "NQ_rolls.json")))["rolls"]))
    S = np.searchsorted(rolls, T, side="right")
    news = {r["date"] for r in csv.DictReader(open(os.path.join(ROOT, "data", "news", "events.csv"), encoding="utf-8")) if r["impact"] == "high"}
    cut = np.r_[0, np.flatnonzero(np.diff(D)) + 1, len(T)]
    out, rng, pc = [], [], None
    for s0, z in zip(cut[:-1], cut[1:]):
        r = s0 + np.flatnonzero((M[s0:z] >= 570) & (M[s0:z] < 960))
        if not len(r):
            continue
        day, last, adr = (dt.date(1970, 1, 1) + dt.timedelta(days=int(D[s0]))).isoformat(), pc, np.mean(rng[-20:]) if len(rng) >= 20 else None
        rng.append(H[r].max() - L[r].min()); pc = C[r[-1]]
        ib = r[M[r] < 630]
        if last is None or adr is None or M[r[0]] != 570 or len(ib) < 12 or len(r) < 20 or day in news:
            continue
        hi, lo = H[ib].max(), L[ib].min(); mid, gap = (hi + lo) / 2, (O[r[0]] - last) / adr
        if abs(gap) < 0.10:
            continue
        s = 1 if gap > 0 else -1
        i = next((int(i) for i in r if 630 <= M[i] < 901 and ((C[i] > hi) if s > 0 else (C[i] < lo))), None)
        if i is None:
            continue
        e = i + 1
        if e + 1 >= len(T) or D[e] != D[i] or S[e] != S[i] or S[e + 1] != S[e] or M[e] >= 955 or (O[e] - mid) * s <= 0:
            continue
        goal, j, low = C[i] + s * 2 * abs(C[i] - mid), e, 0.0
        while True:
            if (L[j] <= mid) if s > 0 else (H[j] >= mid):
                px, why = (mid if j == e else (min(mid, O[j]) if s > 0 else max(mid, O[j]))), "STOP"; break
            low = min(low, (L[j] - O[e]) if s > 0 else (O[e] - H[j]))
            if (H[j] >= goal) if s > 0 else (L[j] <= goal):
                px, why = (goal if j == e else (max(goal, O[j]) if s > 0 else min(goal, O[j]))), "TARGET"; break
            if j + 1 >= len(T) or D[j + 1] != D[e] or S[j + 1] != S[e] or M[j + 1] >= 955:
                px, why = C[j], "FLAT"; break
            j += 1
        pts = (px - O[e]) * s
        out.append({"day": day, "entry_t": int(T[e]), "exit_t": int(T[j]) + 300, "dir": s, "risk": abs(O[e] - mid), "goal": abs(goal - O[e]),
                    "usd1": pts * 2 - 1.0 - FEE, "mae": min(low, pts) * 2 - 1.0 - FEE, "exit": why})
    return out


if __name__ == "__main__":
    X = trades()
    for a, z in (("2021-10-18", "2025-12-31"), ("2026-01-01", "2026-12-17")):
        v = [t["usd1"] * min(40, max(1, int(250 / (t["risk"] * 2)))) for t in X if a <= t["day"] <= z]
        print(a, z, len(v), round(sum(v)))
