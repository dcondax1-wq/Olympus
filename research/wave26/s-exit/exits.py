"""s-exit (wave 12-26): 27 ways out on ATLAS's fixed entries. PREREG.md (4e876c7a). Research only: nothing live reads this.

    python -X utf8 research/wave26/s-exit/exits.py check   # TODAY = the live route, to the cent
    python -X utf8 research/wave26/s-exit/exits.py run     # everything -> results.json
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True


def _mod(name, path):
    if name in sys.modules:
        return sys.modules[name]
    s = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    m = importlib.util.module_from_spec(s)
    sys.modules[name] = m
    s.loader.exec_module(m)
    return m


N = _mod("s_atlas_native", "research/foundry/s-atlas-native/native.py")
TICK, COMM, RISK, BEO, FLAT = 0.25, 1.90, 250.0, 1.25, 955
PER = [("2021-10..2025-12", "2021-10-01", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"),
       ("2026 Jul-Oct16", "2026-07-01", "2026-10-16"), ("fresh Oct17-Dec22", "2026-10-17", "2026-12-22")]
MEMBERS = ("EMA", "MD", "SR")

V = {
    "TODAY": {},
    "P1": {"part": 1 / 3}, "P2": {"part": 0.5}, "P3": {"part": 0.5, "p_be": 1, "p_notgt": 1}, "P4": {"part": 0.5, "p_trail": 12},
    "T1": {"swing": 6, "after": 1}, "T2": {"swing": 12, "after": 1}, "T3": {"swing": 24, "after": 1}, "T4": {"swing": 12, "after": 2},
    "V1": {"vol": 2.0}, "V2": {"vol": 3.0}, "V3": {"shock": 3.0}, "V4": {"expand": 1.5},
    "D1": {"decay": "line", "start": 0}, "D2": {"decay": "line", "start": 660}, "D3": {"decay": "line", "start": 840},
    "D4": {"decay": "half", "start": 720}, "D5": {"decay": "sqrt", "start": 0},
    "O1": {"opp": "exit"}, "O2": {"opp": "exit", "opp_after": 1}, "O3": {"opp": "half"}, "O4": {"opp": "be"},
    "N1": {"clock": 565}, "N2": {"clock": 565, "only": "losing"}, "N3": {"clock": 565, "only": "under1r"},
    "N4": {"clock": 720}, "N5": {"clock": 840}, "N6": {"clock": 565, "only": "be"},
}
NAMES = {
    "TODAY": "Today's exits", "P1": "1/3 off at +1R", "P2": "1/2 off at +1R", "P3": "1/2 off at +1R, rest breakeven, no goal",
    "P4": "1/2 off at +1R, rest behind the 60-min low", "T1": "Stop behind the 30-min low after +1R", "T2": "Stop behind the 60-min low after +1R",
    "T3": "Stop behind the 2-hour low after +1R", "T4": "Stop behind the 60-min low after +2R", "V1": "Trail by 2 hourly ranges",
    "V2": "Trail by 3 hourly ranges", "V3": "Out on a shock bar against", "V4": "Trail by 1R when the market gets wild",
    "D1": "Goal shrinks from the entry", "D2": "Goal shrinks from 11:00", "D3": "Goal shrinks from 14:00", "D4": "Half the goal from 12:00",
    "D5": "Goal shrinks with the root of time", "O1": "Out on an opposite sweep", "O2": "Out on an opposite sweep after +1R",
    "O3": "Half out on an opposite sweep", "O4": "Breakeven on an opposite sweep", "N1": "Overnight trades flat at 09:25",
    "N2": "Overnight losers flat at 09:25", "N3": "Overnight trades under +1R flat at 09:25", "N4": "All flat at 12:00", "N5": "All flat at 14:00",
    "N6": "Overnight winners to breakeven at 09:25", "WF1": "Re-pick every quarter, all history", "WF2": "Re-pick every quarter, last 12 months"}
IDS = [k for k in V if k != "TODAY"]


class Mkt:
    """Plain-list bars in both directions (index 1 = long, -1 = short: prices negated, high / low swapped)."""

    def __init__(self, sym):
        B = N.Bars(sym)
        self.B, self.pos = B, B.pos
        self.t, self.mod, self.day = B.t.tolist(), B.mod.tolist(), B.day.tolist()
        self.five = self._dirs(B.o, B.h, B.l, B.c)
        self.end = self._ends(self.mod, self.day)
        self.atr5 = B.atr14.tolist()
        self.atr1h = self._hour(B).tolist()
        self._boxes(B)
        self.one = None
        if B.one is not None:
            d = B.one
            self.t1 = d["t"].tolist()
            self.pos1 = {x: i for i, x in enumerate(self.t1)}
            self.one = self._dirs(d["open"], d["high"], d["low"], d["close"])
            self.end1 = self._ends(d["mod"].tolist(), d["day"].tolist())
            self.c51 = [self.pos.get(x - 240, -1) if (x + 60) % 300 == 0 else -1 for x in self.t1]
            self.one0 = self.t1[0] + 86400

    @staticmethod
    def _dirs(o, h, l, c):
        return {1: tuple(x.tolist() for x in (o, h, l, c)), -1: tuple((-x).tolist() for x in (o, l, h, c))}

    @staticmethod
    def _ends(mod, day):
        """end[k] = first index after k that is another trading day or not before 15:55"""
        n = len(mod)
        out = [0] * n
        for i in range(n - 1, -1, -1):
            if mod[i] >= FLAT:
                out[i] = i
            elif i + 1 < n and day[i + 1] == day[i] and mod[i + 1] < FLAT:
                out[i] = out[i + 1]
            else:
                out[i] = i + 1
        return out

    @staticmethod
    def _hour(B):
        """14-bar Wilder ATR of the CLOSED clock hours, as known at the open of each 5m bar"""
        q = B.t // 3600
        a = np.flatnonzero(np.r_[True, q[1:] != q[:-1]])
        h, l = np.maximum.reduceat(B.h, a), np.minimum.reduceat(B.l, a)
        c = B.c[np.r_[a[1:] - 1, len(q) - 1]]
        atr = N._atr(h, l, c, 14)
        hr = np.cumsum(np.r_[True, q[1:] != q[:-1]]) - 1            # hour number of each bar; the hour before it is closed
        return np.where(hr > 0, atr[np.maximum(hr - 1, 0)], np.nan)

    def _boxes(self, B):
        d = pd.DataFrame({"day": B.day, "mod": B.mod, "h": B.h, "l": B.l})

        def box(m):
            g = d[m].groupby("day")
            return dict(zip(g.h.max().index, zip(g.h.max(), g.l.min())))
        self.asia = box((d["mod"] >= 1080) | (d["mod"] < 120))
        self.london = box((d["mod"] >= 120) & (d["mod"] < 300))
        rth = box((d["mod"] >= 570) & (d["mod"] < 960))
        self.prior, last = {}, None
        for x in dict.fromkeys(self.day):
            self.prior[x] = last
            last = rth.get(x, last)
        self.shi, self.slo = B.shi.tolist(), B.slo.tolist()

    def pools(self, k, dr, E):
        """prices (direction space) on the goal side of the entry, all known at the open of bar k"""
        d, m = self.day[k], self.mod[k]
        c = [self.prior.get(d), (self.shi[k], self.slo[k])]
        if 120 <= m < 1080:
            c.append(self.asia.get(d))
        if 300 <= m < 1080:
            c.append(self.london.get(d))
        out = [(x[0] if dr > 0 else -x[1]) for x in c if x is not None]
        return sorted({p for p in out if p == p and p > E})


def sim(M, mem, v, k, dr, e, stop, tgt, q, pv, use1, xs=0.0):
    """One trade of q micros. -> (usd, exit_t, kind, worst usd) or None. xs = extra points of cost on every market fill."""
    if use1 and M.one is not None and M.t[k] >= M.one0 and M.t[k] in M.pos1:
        O, H, L, C = M.one[dr]
        a, z, tt, c5, step = M.pos1[M.t[k]], None, M.t1, M.c51, 60
        z = M.end1[a]
    else:
        O, H, L, C = M.five[dr]
        a, z, tt, c5, step = k, M.end[k], M.t, None, 300
    if z <= a:
        return None
    _, H5, L5, C5 = M.five[dr]
    E, cur, S = e * dr, stop * dr, stop * dr
    risk = E - S
    if risk <= 0:
        return None
    mkt = TICK + xs
    T2 = None if tgt is None else tgt * dr
    R0 = None if T2 is None else (T2 - E) / risk
    be1 = mem == "EMA"
    tc_done = mem == "EMA"
    n1 = int(math.floor(q * v["part"] + 1e-9)) if "part" in v else 0
    T1 = E + risk if n1 else None
    split = n1 > 0
    rem, cash = q, 0.0
    moved = parted = False
    swing, after, vol = v.get("swing"), v.get("after", 0), v.get("vol")
    shock, expand, decay, opp, clock = v.get("shock"), v.get("expand"), v.get("decay"), v.get("opp"), v.get("clock")
    em = M.mod[k]
    a1h = M.atr1h[k]
    a5 = M.atr5[k - 1]
    P = [[p, -1] for p in M.pools(k, dr, E)] if opp else None
    if clock and em >= clock:
        clock = None
    hh, mfe, low = E, 0.0, E
    pend = half = None
    shrunk = False
    ex = kind = None
    i = a
    for i in range(a, z):
        o, h, l = O[i], H[i], L[i]
        if pend:
            ex, kind = o - mkt, pend
            low = min(low, o)
            break
        if half:
            cash += half * (o - mkt - E)
            rem -= half
            half = None
        if l <= cur:
            px = min(o, cur) if i > a else cur
            low = min(low, px)
            ex, kind = px - mkt, "BE" if moved else ("TRAIL" if cur > S else "STOP")
            break
        low = min(low, l)
        if T1 is not None and not parted and h >= T1:
            cash += n1 * ((max(o, T1) if i > a else T1) - E)
            rem -= n1
            parted = True
            if v.get("p_notgt"):
                T2 = None
            if v.get("p_be"):
                cur, moved = max(cur, E + BEO), True
        if T2 is not None and h >= T2:
            if i > a and o > T2:
                ex = o - (mkt if shrunk else 0.0)
            else:
                ex = T2
            kind = "TARGET"
            break
        hh = max(hh, h)
        mfe = max(mfe, (h - E) / risk)
        if i == z - 1:
            ex, kind = C[i] - mkt, "FLAT"
            break
        if not tc_done and (i - a + 1) * step >= 900:
            tc_done = True
            if not moved and mfe < 0.5 and C[i] < E - 0.3 * risk:
                pend = "CUT"
                continue
        if be1 and not moved and h - E >= risk:
            cur, moved = max(cur, E + BEO), True
        kk = i if c5 is None else c5[i]
        if kk < 0:
            continue
        # ---------------------------------------------------- a 5m bar has closed: the one extra rule
        if (swing and mfe >= after) or (parted and split and v.get("p_trail")):
            w = swing or v["p_trail"]
            s = min(L5[max(0, kk - w + 1):kk + 1]) - TICK
            cur = max(cur, s)
        if vol and a1h == a1h:
            cur = max(cur, hh - vol * a1h)
        if expand and M.atr5[kk] >= expand * a5:
            cur = max(cur, hh - risk)
        if shock:
            rg = H5[kk] - L5[kk]
            if rg >= shock * M.atr5[kk - 1] and C5[kk] <= L5[kk] + rg / 3 and C5[kk] < M.five[dr][0][kk]:
                pend = "SHOCK"
        m = M.mod[kk] + 5
        if decay and T2 is not None and R0 > 1:
            st = max(em, v["start"])
            if m > st:
                if decay == "line":
                    r = 1 + (R0 - 1) * (FLAT - m) / (FLAT - st)
                elif decay == "half":
                    r = max(1.0, R0 / 2)
                else:
                    r = max(1.0, R0 * math.sqrt(max(0, FLAT - m) / (FLAT - em)))
                if E + r * risk < T2:
                    T2, shrunk = E + r * risk, True
        if opp:
            fire = False
            for p in P:
                if p[1] == -2:
                    continue
                if p[1] < 0 and H5[kk] > p[0]:
                    p[1] = kk
                if p[1] >= 0:
                    if C5[kk] < p[0]:
                        fire = True
                        p[1] = -2
                    elif kk >= p[1] + 2:
                        p[1] = -2                                    # held beyond it: a break, not a sweep
            if fire and mfe >= v.get("opp_after", 0):
                if opp == "exit":
                    pend = "SWEEP"
                elif opp == "half":
                    if not parted and rem >= 2:
                        half, parted = rem // 2, True
                elif C[i] > E + BEO:
                    cur, moved = max(cur, E + BEO), True
        if "pin" in v and M.pin[dr][kk] >= v["pin"]:             # s-highin: the extreme on the goal side is probably already in
            how = v["how"]
            if how == "goal":
                g = max(M.ext[dr][kk] - TICK, E + risk)
                if T2 is not None and g < T2 and g > C5[kk]:
                    T2, shrunk = g, True
            elif how == "out" or C[i] >= E + risk:
                pend = "HIGH IN"
        if clock and m >= clock:
            clock = None
            up = C[i] - E
            only = v.get("only")
            if only is None or (only == "losing" and up < 0) or (only == "under1r" and up < risk):
                pend = "CLOCK"
            elif only == "be" and up > BEO:
                cur, moved = max(cur, E + BEO), True
    usd = (cash + rem * (ex - E) - q * xs) * pv - COMM * q
    return usd, tt[i] + step, kind, min(0.0, (low - E) * q * pv)


def size(risk_pts, pv):
    return max(1, math.floor(RISK / (risk_pts * pv)))


def run_set(M, ent, vid, pv=2.0, one=("MD",), xs=0.0):
    v, out = V[vid], []
    for t in ent:
        k = M.pos.get(int(t["entry_t"]))
        if k is None:
            continue
        q = size(float(t["risk_pts"]), pv)
        r = sim(M, t["mem"], v, k, int(t["dir"]), float(t["entry"]), float(t["stop"]),
                None if t.get("target") is None else float(t["target"]), q, pv, t["mem"] in one, xs)
        if r is None:
            continue
        out.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": r[1], "mem": t["mem"], "usd250": r[0], "kind": r[2],
                    "worst": r[3], "q": q, "risk_pts": float(t["risk_pts"]), "pv": pv})
    return out


def book(rows):
    return N.one_position(rows)


def stats(rows, a, z, name=""):
    x = [r for r in rows if a <= r["day"] <= z]
    s = N.pstats(x, a, z, name)
    s["avg_win"] = round(float(np.mean([r["usd250"] for r in x if r["usd250"] > 0] or [0])), 0)
    return s


def net(rows, i):
    _, a, z = PER[i]
    return sum(r["usd250"] for r in rows if a <= r["day"] <= z)


def daily(rows, cal):
    s = pd.Series(0.0, index=cal)
    for r in rows:
        if r["day"] in s.index:
            s[r["day"]] += r["usd250"]
    return s.to_numpy()


# ------------------------------------------------------------------------------------------------ walk-forward pickers
def walk_forward(books, months):
    """every quarter from 2023 on, use the exit with the best net so far (all history, or the last `months`)"""
    ids = list(books)
    df = {k: pd.DataFrame(b) for k, b in books.items()}
    out, picks = [], {}
    for q in pd.period_range("2023Q1", "2026Q4", freq="Q"):
        a, z = str(q.start_time.date()), str(q.end_time.date())
        lo = "2021-10-01" if months is None else str((q.start_time - pd.DateOffset(months=months)).date())
        score = {k: float(d.usd250[(d.day >= lo) & (d.day < a)].sum()) for k, d in df.items()}
        p = max(ids, key=lambda k: score[k])
        picks[str(q)] = p
        out += [r for r in books[p] if a <= r["day"] <= z]
    out = [r for r in books["TODAY"] if r["day"] < "2023-01-01"] + out
    return book(out), picks


# ------------------------------------------------------------------------------------------------ luck
def reality_check(D, draws=5000, block=10, seed=7):
    """D: days x variants, daily $ minus TODAY. Family p of each (studentised maximum, stationary bootstrap) and its own 90% range."""
    n, m = D.shape
    mu = D.mean(0)
    rng = np.random.default_rng(seed)
    bm = np.empty((draws, m))
    for b in range(draws):
        new = rng.random(n) < 1 / block
        new[0] = True
        st = np.flatnonzero(new)
        run = np.diff(np.r_[st, n])
        ix = (np.repeat(rng.integers(n, size=len(st)), run) + np.arange(n) - np.repeat(st, run)) % n
        bm[b] = D[ix].mean(0)
    sd = bm.std(0)
    sd = np.where(sd > 0, sd, np.inf)
    mx = ((bm - mu) / sd).max(1)
    t = mu / sd
    fam = [(1 + int((mx >= x).sum())) / (draws + 1) for x in t]
    own = [(1 + int((((bm[:, j] - mu[j]) / sd[j]) >= t[j]).sum())) / (draws + 1) for j in range(m)]
    mo = 21.0
    return fam, own, np.percentile(bm, 5, axis=0) * mo, np.percentile(bm, 95, axis=0) * mo


_W = {}


def _w(sym="NQ"):
    if sym not in _W:
        _W[sym] = Mkt(sym)
    return _W[sym]


def placebo_job(a):
    """one move of every trade to a random other day (within 20 days, same clock time) -> {variant: gain over TODAY, no book}"""
    ent, seed = a
    M = _w()
    rng = np.random.default_rng(seed)
    tot = dict.fromkeys(V, 0.0)
    for t in ent:
        k0 = M.pos.get(int(t["entry_t"]))
        if k0 is None:
            continue
        k = None
        for _ in range(40):
            j = int(rng.integers(1, 21)) * (1 if rng.random() < 0.5 else -1)
            c = M.pos.get(int(t["entry_t"]) + j * 86400)
            if c is not None and M.mod[c] == M.mod[k0] and M.day[c] != M.day[k0] and c > 300:
                k = c
                break
        if k is None:
            continue
        dr, rp = int(t["dir"]), float(t["risk_pts"])
        e = float(M.B.o[k]) + dr * TICK
        tg = None if t.get("target") is None else e + (float(t["target"]) - float(t["entry"]))
        q = size(rp, 2.0)
        for vid, v in V.items():
            r = sim(M, t["mem"], v, k, dr, e, e - dr * rp, tg, q, 2.0, False)
            if r:
                tot[vid] += r[0]
    return {k: x - tot["TODAY"] for k, x in tot.items()}


def real_gain(M, ent):
    s = {vid: sum(r["usd250"] for r in run_set(M, ent, vid, one=())) for vid in V}
    return {k: x - s["TODAY"] for k, x in s.items()}


def mffu_job(a):
    return N.load_sprop().sim_cell(a)


def mffu_rows(rows, SP):
    out = []
    for t in rows:
        u = t["q"] * t["risk_pts"] * t["pv"]
        out.append({"day": t["day"], "entry_t": t["entry_t"], "r": t["usd250"] / u, "mae_r": t["worst"] / u, "pts": t["risk_pts"],
                    "exit_m": SP.et_min(t["exit_t"])})
    return out


def check():
    M = _w()
    ent = N.load_entries("NQ_1.0")
    src = {(t["mem"], int(t["entry_t"])): float(t["pts"]) for t in ent}
    rows = run_set(M, ent, "TODAY")
    off = [abs((r["usd250"] / r["q"] + COMM) / 2.0 - src[(r["mem"], r["entry_t"])]) for r in rows]
    b = book(rows)
    res = {"trades": len(rows), "off_by_half_point": int(sum(x > 0.5 for x in off)), "max_off_pts": round(max(off), 4),
           "book": [round(net(b, i)) for i in range(4)]}
    print(res)
    return res


def main():
    from tools.quant import harness as H
    SP = N.load_sprop()
    M, ME = _w(), Mkt("ES")
    E = {n: N.load_entries(n) for n in ("NQ_1.0", "NQ_0.8", "NQ_1.25", "ES_1.0")}
    cal = [d.strftime("%Y-%m-%d") for d in pd.to_datetime(H.day_table("NQ").index)]
    cal = [d for d in cal if "2021-10-18" <= d <= "2026-12-22"]
    raw = {v: run_set(M, E["NQ_1.0"], v) for v in V}
    bk = {v: book(r) for v, r in raw.items()}
    extra = {}
    picks = {}
    for nme, mo in (("WF1", None), ("WF2", 12)):
        extra[nme], picks[nme] = walk_forward(bk, mo)
    allb = {**bk, **extra}
    res = {"prereg": "4e876c7a", "tries": len(allb) - 1, "check": check(), "picks": picks, "variants": {}}
    ids = [v for v in allb if v != "TODAY"]
    base = daily(bk["TODAY"], cal)
    D = np.column_stack([daily(allb[v], cal) - base for v in ids])
    fam, own, lo, hi = reality_check(D)
    s26 = np.array([d >= "2026-01-01" for d in cal])
    fam26, own26, _, _ = reality_check(D[s26])
    es = {v: run_set(ME, E["ES_1.0"], v, 5.0, one=()) for v in V}
    nb = {k: {v: net(book(run_set(M, E[k], v)), 0) for v in V} for k in ("NQ_0.8", "NQ_1.25")}
    cost = {v: [net(book(run_set(M, E["NQ_1.0"], v, xs=0.75)), i) for i in range(4)] for v in V}
    fine = {v: [net(book(run_set(M, [t for t in E["NQ_1.0"] if t["day"] >= "2026-01-01"], v, one=MEMBERS)), i) for i in (1, 2, 3)] for v in V}
    nb_f = {}
    with ProcessPoolExecutor(4) as pool:
        pl = list(pool.map(placebo_job, [(E["NQ_1.0"], 7000 + i) for i in range(40)]))
        jobs = []
        for v, r in allb.items():
            mr = mffu_rows(r, SP)
            for p, st in (("all", None), ("2026", "2026-01-01")):
                jobs.append(((v, p), mr, SP.calendar(), st, 2000, SP.MAE_DEFAULT))
        for (v, p), out in pool.map(mffu_job, jobs):
            nb_f.setdefault(v, {})[p] = out
    rg = real_gain(M, E["NQ_1.0"])
    T = [net(bk["TODAY"], i) for i in range(4)]
    for v, r in allb.items():
        n = [net(r, i) for i in range(4)]
        x = {"name": NAMES[v], "periods": [stats(r, a, z, nme) for nme, a, z in PER], "gain": [round(n[i] - T[i]) for i in range(4)],
             "kinds": pd.Series([t["kind"] for t in r]).value_counts().to_dict(), "mffu": nb_f[v],
             "all": stats(r, "2021-10-18", "2026-12-22", "all")}
        if v in V:
            x["changed"] = int(sum(abs(p["usd250"] - q["usd250"]) > 0.01 for p, q in zip(raw[v], raw["TODAY"])))
            x["members"] = {m: [round(sum(t["usd250"] for t in raw[v] if t["mem"] == m and a <= t["day"] <= z)) for _, a, z in PER] for m in MEMBERS}
            x["es"] = round(sum(t["usd250"] for t in book(es[v])))
            x["stop_08_125"] = [round(nb[k][v]) for k in nb]
            x["cost_gain"] = [round(cost[v][i] - cost["TODAY"][i]) for i in range(4)]
            x["cost_net"] = [round(c) for c in cost[v]]
            x["one_minute_gain_2026"] = [round(fine[v][i] - fine["TODAY"][i]) for i in range(3)]
            g = [p[v] for p in pl]
            x["placebo"] = {"real": round(rg[v]), "moved_mean": round(float(np.mean(g))), "moved_p95": round(float(np.percentile(g, 95))),
                            "p": round((1 + sum(y >= rg[v] for y in g)) / 41, 3)}
        if v != "TODAY":
            j = ids.index(v)
            x["luck"] = {"family_p": round(fam[j], 3), "own_p": round(own[j], 3), "family_p_2026": round(fam26[j], 3), "own_p_2026": round(own26[j], 3),
                         "gain_month_90": [round(float(lo[j])), round(float(hi[j]))]}
            g = x["gain"]
            rule = {"1_periods": all(y > 0 for y in g[:3]) and g[3] >= -250, "2_luck": fam[j] < 0.05}
            if v in V:
                tx = res["variants"]["TODAY"]
                rule["3_placebo"] = x["placebo"]["p"] < 0.05
                rule["4_es_neighbours"] = x["es"] >= tx["es"] and all(a > b for a, b in zip(x["stop_08_125"], tx["stop_08_125"]))
                rule["5_costs"] = all(y > 0 for y in x["cost_gain"][:3])
            x["rules"], x["pass"] = rule, all(rule.values())
        res["variants"][v] = x
        print(v, x["gain"], x.get("luck"), x.get("rules"), flush=True)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main() if sys.argv[1:] == ["run"] else check()
