"""Rule B of PREREG.md: the published noise-area day trade (research/noise27 rule P) and a 5-minute opening range, on any session. One micro."""
import collections
import math
import random

import numpy as np
import pandas as pd

SP = [("2021-25", "2021-01-01", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("Jul-Oct 16", "2026-07-01", "2026-10-16"), ("since Oct 17", "2026-10-17", "2099-12-31")]
FILLS = ((1, 1), (4, 2), (8, 4))


class Days:
    """Full sessions of 5-minute bars as [day, bar] arrays. f: time (UTC seconds, bar open), open, high, low, close, volume."""

    def __init__(self, f, o, c, tick, floor=0.):
        self.o, self.tick, self.floor, self.nb = o, tick, floor, (c - o) // 5
        et = pd.to_datetime(f["time"].to_numpy(), unit="s", utc=True).tz_convert("America/New_York"); hm = np.asarray(et.hour * 60 + et.minute)
        k = (hm >= o) & (hm < c); f = f[k]; hm = hm[k]; day = np.asarray(et.strftime("%Y-%m-%d"))[k]
        cut = np.flatnonzero(np.r_[True, day[1:] != day[:-1], True]); X = f[["open", "high", "low", "close", "volume"]].to_numpy(float)
        self.days, R, pc = [], [], []; last = np.nan; self.short = 0
        for a, b in zip(cut[:-1], cut[1:]):
            if b - a == self.nb and hm[a] == o and hm[b - 1] == c - 5: self.days.append(str(day[a])); R.append(X[a:b]); pc.append(last)
            else: self.short += 1
            last = X[b - 1, 3]
        A = np.array(R) if R else np.zeros((0, self.nb, 5)); self.O, self.H, self.L, self.C, self.V = (A[:, :, i] for i in range(5)); self.PC = np.array(pc)
        v = self.V if self.V.sum() else np.ones_like(self.V); self.VW = np.cumsum((self.H + self.L + self.C) / 3 * v, axis=1) / np.maximum(np.cumsum(v, axis=1), 1)
        mv = np.abs(self.C - self.O[:, :1]); self.sig = np.full_like(mv, np.nan)
        for i in range(14, len(mv)): self.sig[i] = mv[i - 14:i].mean(axis=0)
        ok = np.isfinite(self.sig) & np.isfinite(self.PC)[:, None]
        up, lo = np.maximum(self.O[:, 0], self.PC)[:, None], np.minimum(self.O[:, 0], self.PC)[:, None]
        self.UB, self.LB = np.where(ok, up + self.sig, np.nan), np.where(ok, lo - self.sig, np.nan)
        self.TU, self.TL = np.fmax(self.UB, self.VW), np.fmin(self.LB, self.VW)          # the trail for longs / shorts
        self.checks = [j for j in range(self.nb) if (o + 5 * j + 5) % 30 == 0]
        self.use = [j for j in self.checks if o + 5 * j + 5 >= o + 30 and o + 5 * j + 5 <= c - 60]
        self.trail_at = set(self.checks); self.fast = {}

    def row(self, k):                                                                  # plain lists: the walk is a tight loop
        if k not in self.fast: self.fast[k] = tuple(x[k].tolist() for x in (self.O, self.H, self.L, self.C, self.TU, self.TL))
        return self.fast[k]


def walk(B, k, j, d, stop, trail=True, tgt=None):
    """In at the open of bar j+1 (1 tick worse), out at the stop (1 tick worse), the target, or the open of the last bar."""
    nb, tk = B.nb, B.tick
    if j + 1 >= nb - 1: return None
    O, H, L, C, TU, TL = B.row(k); e = O[j + 1] + d * tk; s = stop
    if (e - s) * d <= 0: return None
    risk = (e - s) * d; T = TU if d == 1 else TL
    for i in range(j + 1, nb - 1):
        if (L[i] <= s) if d == 1 else (H[i] >= s):
            return dict(k=k, j=j, dir=d, risk=risk, stop0=stop, pts=((min(O[i], s) if d == 1 else max(O[i], s)) - d * tk - e) * d, exit="STOP", x=i)
        if tgt is not None and ((H[i] > tgt) if d == 1 else (L[i] < tgt)): return dict(k=k, j=j, dir=d, risk=risk, stop0=stop, pts=(tgt - e) * d, exit="TARGET", x=i)
        if trail and i in B.trail_at and (C[i] - T[i]) * d > 0 and (T[i] - s) * d > 0: s = T[i]
    return dict(k=k, j=j, dir=d, risk=risk, stop0=stop, pts=(O[nb - 1] - d * tk - e) * d, exit="END", x=nb - 1)


def noise(B):
    W = []
    for k in range(len(B.days)):
        free = 0
        for j in B.use:
            if j < free or not math.isfinite(B.UB[k, j]): continue
            c = B.C[k, j]; d = 1 if c > B.UB[k, j] else -1 if c < B.LB[k, j] else 0
            if not d: continue
            e = B.O[k, j + 1] + d * B.tick; mn = max(B.floor, .25 * B.sig[k, j])
            w = walk(B, k, j, d, min(B.TU[k, j], e - mn) if d == 1 else max(B.TL[k, j], e + mn))
            if w: W.append(w); free = w["x"] + 1
    return W


def orb(B):
    W = []
    for k in range(len(B.days)):
        c, o = B.C[k, 0], B.O[k, 0]; d = 1 if c > o else -1 if c < o else 0
        if not d: continue
        s = B.L[k, 0] if d == 1 else B.H[k, 0]; e = B.O[k, 1] + d * B.tick
        w = walk(B, k, 0, d, float(s), False, e + d * 10 * (e - s) * d)
        if w: W.append(w)
    return W


def usd(B, W, ti, to, pv, comm):
    return np.array([(w["pts"] - (ti - 1) * B.tick - ((to - 1) * B.tick if w["exit"] == "STOP" else 0)) * pv - comm for w in W])


def twins(B, W, rule, pv, comm, n=400, seed=5):
    real = usd(B, W, 4, 2, pv, comm).sum(); r = random.Random(seed); hit = 0; tot = []
    for _ in range(n):
        T = []
        for w in W:
            d = 1 if r.random() < .5 else -1; j = r.choice(B.use) if rule == "noise" else 0; e = B.O[w["k"], j + 1] + d * B.tick
            t = walk(B, w["k"], j, d, e - d * w["risk"], rule == "noise", None if rule == "noise" else e + 10 * d * w["risk"])
            if t: T.append(t)
        s = usd(B, T, 4, 2, pv, comm).sum(); tot.append(s); hit += s >= real
    return dict(p=round((hit + 1) / (n + 1), 4), average=round(float(np.mean(tot))))


def table(B, W, pv, comm, ti=4, to=2):
    x = usd(B, W, ti, to, pv, comm); dy = np.array([B.days[w["k"]] for w in W]); out = {}
    yrs = [(y, f"{y}-01-01", f"{y}-12-31") for y in sorted({d[:4] for d in B.days})]
    for n, a, z in (*SP, *yrs, ("all", "0", "9")):
        nd = sum(a <= d <= z for d in B.days); p = x[(dy >= a) & (dy <= z)] if len(x) else x
        if not nd: continue
        e = np.cumsum(p) if len(p) else np.zeros(1); g = -p[p < 0].sum()
        out[n] = dict(days=nd, trades=len(p), net=round(float(p.sum())), month=round(float(p.sum()) / (nd / 21)), pf=round(float(p[p > 0].sum() / g), 2) if g else None,
                      win=round(100 * float((p > 0).mean())) if len(p) else 0, worst_drop=round(float((e - np.maximum.accumulate(np.r_[0, e])[1:]).min())))
    return out


def one(a):
    """(frame, session spec, floor, rule, twins) -> result of one test (a function so four can run side by side)."""
    f, s, floor, rule, n = a; B = Days(f, s["o"], s["c"], s["tick"], floor); W = (noise if rule == "noise" else orb)(B)
    r = dict(market=s["name"], sym=s["sym"], rule=rule, sessions=len(B.days), short_sessions=B.short, first=B.days[0] if B.days else None, last=B.days[-1] if B.days else None)
    r["fills"] = {f"{ti}/{to}": table(B, W, s["pv"], s["comm"], ti, to) for ti, to in FILLS} if W else {}
    r["stop_median_usd"] = round(float(np.median([w["risk"] for w in W])) * s["pv"]) if W else None
    r["twins"] = twins(B, W, rule, s["pv"], s["comm"], n) if len(W) >= 20 else dict(p=1., average=0)
    return r


def verdicts(R):
    """PREREG: four spans positive at 4/2 and p < 0.05 after Holm over 4 tests."""
    o = sorted(R, key=lambda r: r["twins"]["p"]); alive = True
    for i, r in enumerate(o): alive = alive and r["twins"]["p"] < .05 / (4 - i); r["beats_luck"] = alive
    for r in R:
        t = r["fills"].get("4/2", {}); have = [n for n, *_ in SP if t.get(n, {}).get("days", 0) >= 30]; bad = [n for n in have if t[n]["net"] <= 0]; miss = [n for n, *_ in SP if n not in have]
        r["why"] = [f"loses in {n} (${t[n]['net']:,})" for n in bad] + ([] if r["beats_luck"] else [f"random entries do as well {100 * r['twins']['p']:.0f} times in 100"]) + [f"no data for {n}" for n in miss]
        r["verdict"] = "DEAD" if bad else "NOT ENOUGH DATA" if miss else "ALIVE" if r["beats_luck"] else "DEAD"
    return R


def bar_range(f, o=570, c=960):
    et = pd.to_datetime(f["time"].to_numpy(), unit="s", utc=True).tz_convert("America/New_York"); hm = np.asarray(et.hour * 60 + et.minute); k = (hm >= o) & (hm < c)
    return (f["high"] - f["low"])[k].groupby(np.asarray(et.strftime("%Y-%m-%d"))[k]).median()


def floor_of(f, s, nq):
    """NQ's 10-point smallest stop x (this market's median 5-minute range / NQ's, on the days both have)."""
    a, b = bar_range(f, s["o"], s["c"]), bar_range(nq); i = a.index.intersection(b.index)
    return 10. * float((a.loc[i] if len(i) >= 20 else a).median() / (b.loc[i] if len(i) >= 20 else b).median())
