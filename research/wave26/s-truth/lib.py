"""s-truth shared code (PREREG.md): ATLAS's three members through their own live code on any 5m tape, the live book, costs. Research only.

gen(df, ...) -> {"EMA": [...], "MD": [...], "SR": [...]}; every trade = {src, day, entry_t, exit_t, dir, risk, pts, ex, tgt}; pts carry the
backtest's 1 tick on market fills, not the commission. Nothing in engine/ or tools/ is edited (module state is set per process).
"""
import collections
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "atlas-levels"))
sys.dont_write_bytecode = True
TICK, PV, COMM, RISK, CAP = 0.25, 2.0, 1.90, 250.0, 20
SINCE, END = "2021-10-18", "2026-12-22"
PER = {"2021-25": ("2021-10-18", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Oct16": ("2026-07-01", "2026-10-16"),
       "UNSEEN": ("2026-10-17", "2026-12-22")}
COSTS = {"C1": (1, 1), "C2": (2, 2), "C3": (3, 3), "CM": (8, 1), "CH": (12, 10)}
MEM = ("EMA", "MD", "SR")
CFG = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]


def live_params():
    e, m, s = CFG["ema_lon_vix"], CFG["macd_sweep"], CFG["sr_nyreclaim"]
    return {"EMA": {"E": dict(e["entry"]), "X": dict(e["exit"])},
            "MD": {"gen": dict(m["gen"]), "sim": dict(m["sim"]), "flt": dict(m["flt"])}, "SR": {"key": dict(s["key"])}}


def tape():
    df = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))[["time", "open", "high", "low", "close", "volume"]]
    return df[~((df.high == df.low) & (df.volume <= 0))].drop_duplicates("time").sort_values("time").reset_index(drop=True)


def flip(df, rng, tries=2000):
    """The same tape with every bar's move (gap from the last close + its own shape) turned up / down by a fair coin. Additive, on the tick grid."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[o[0], c[:-1]]
    day = np.unique(df.time.to_numpy() // 86400, return_index=True)[1]
    for k in range(tries):
        s = rng.integers(0, 2, len(df)) * 2 - 1
        base = o[0] + np.r_[0.0, np.cumsum(s * (c - pc))]
        r = base[1:][day] / c[day]
        if r.min() >= 0.6 and r.max() <= 1.6:
            break
    else:
        raise RuntimeError("no tape inside the band")
    b = base[:-1]
    x, y = b + s * (h - pc), b + s * (l - pc)
    return df.assign(open=b + s * (o - pc), high=np.maximum(x, y), low=np.minimum(x, y), close=base[1:]), k + 1


class Gen:
    """One tape loaded into the members' modules. ema() / sr() / md() take changed parameters for the wobble test."""

    def __init__(self, df, true_price=False, one_min=False):
        from engine import lit
        from engine.data import from_frame
        from tools import retail_standalone as RS, second_ema as SE, second_md as SM, second_sr as SR
        self.SE, self.SM, self.SR, self.RS = SE, SM, SR, RS
        RS.load_frame(df)
        SR.D.clear(); SR._OC.clear()
        self.d = SE.load()
        self.sd = SR.data()
        self.M = lit.Market(bars=from_frame("NQ", "5m", df))
        if true_price:
            adj = self.d["adj"][self.d["sfirst"]]
            self.d["vmove"] = self.d["vix"] / 100 / math.sqrt(252) * (self.d["open18"] - adj)
            by = dict(zip(self.d["days"], adj))
            for x in self.M.ctx:
                if x.get("vix_move"):
                    x["vix_move"] *= (x["open18"] - by.get(x["date"], 0.0)) / x["open18"]
        self.X = SM.Ctx(self.M, None if one_min else "none")
        self._mdc = {}

    def ema(self, P):
        out = []
        for u in self.SE.trades_of(P["E"], P["X"], span=(SINCE, END)):
            out.append(rec("EMA", u["day"], u["entry_t"], u["exit_t"], u["dir"], u["risk_pts"], (u["exit"] - u["entry"]) * u["dir"], u["exit_kind"],
                           abs(u["target"] - u["entry"]) if u["target"] is not None else None, u["ei"]))
        return out

    def md_c(self, gen):
        k = json.dumps(gen, sort_keys=True)
        if k not in self._mdc:
            self._mdc[k] = self.SM.md_cands(self.X, **gen)
        return self._mdc[k]

    def md(self, P):
        SM, X = self.SM, self.X
        C = self.md_c(P["gen"])
        T = SM.greedy(X, C, [SM.sim_x(X, z, P["sim"]) for z in C], P["flt"]["kz"], P["flt"]["maxpd"], SM.md_filter(P["flt"]))
        out = []
        for z, r in T:
            day = X.dates[int(X.Xday[r["x0"]])]
            if SINCE <= day <= END:
                out.append(rec("MD", day, int(X.Xt[r["x0"]]), int(X.Xt[r["x1"]]) if r["kind"] == "cut" else int(X.Xe[r["x1"]]), z["dir"], r["risk"], r["pts"],
                               r["kind"], abs(r["tp"] - r["e"]), z["j"] + 1))
        return out

    def sr(self, P):
        SR, d, key = self.SR, self.sd, P["key"]
        out = []
        for x, r in SR.run_key(key):
            day = d["days"][x["s"]]
            if SINCE <= day <= END:
                pts, off, kind, _, _ = r
                k = x["k0"] + off
                base = x["tl"][key["tg"]]
                T = min(base, x["e"] + key["bk"] * x["risk"]) if key["bk"] else base
                out.append(rec("SR", day, int(d["t"][x["k0"]]), int(d["t"][k]) + (0 if kind == "T15" else 300), x["dir"], x["risk"], pts, kind, T - x["e"], x["k0"]))
        return out

    def all(self, P=None):
        P = P or live_params()
        return {"EMA": self.ema(P["EMA"]), "MD": self.md(P["MD"]), "SR": self.sr(P["SR"])}


def rec(src, day, a, z, dr, risk, pts, ex, tgt, k5):
    return {"src": src, "day": str(day), "entry_t": int(a), "exit_t": int(z), "dir": int(dr), "risk": float(risk), "pts": float(pts), "ex": str(ex).upper(),
            "tgt": None if tgt is None else float(tgt), "w1": 0.0, "cell": src, "k5": int(k5)}


ORDER = {"EMA": 0, "MD": 1, "SR": 2}


def book(T, world=None, mem=MEM):
    """The live account: LIT's no-opposite rule (world = atlas-levels World; None = no LIT), one position at a time, at most 2 entries a day."""
    by = collections.defaultdict(list)
    for m in mem:
        for u in T[m]:
            u = world.hedge(u) if world else u
            if u:
                by[u["day"]].append(u)
    out = []
    for d in sorted(by):
        busy, n = 0, 0
        for u in sorted(by[d], key=lambda u: (u["entry_t"], ORDER[u["src"]])):
            if u["entry_t"] < busy or n >= 2:
                continue
            busy, n = u["exit_t"], n + 1
            out.append(u)
    return out


def micros(risk):
    return min(CAP, max(1, int(RISK // (risk * PV))))


def one(u, cost="C1"):
    """$ of one micro at a cost level (pts already carry 1 tick in, 1 tick out on market exits)."""
    a, z = COSTS[cost]
    return (u["pts"] - (a - 1) * TICK - (0.0 if u["ex"] == "TARGET" else (z - 1) * TICK)) * PV - COMM


def usd(u, cost="C1"):
    return one(u, cost) * micros(u["risk"])


def rr(u, cost="C1"):
    return one(u, cost) / (u["risk"] * PV)


def sel(T, a, z):
    return [u for u in T if a <= u["day"] <= z]


def months(a, z):
    return ((pd.Timestamp(z) - pd.Timestamp(a)).days + 1) / 30.44


def st(T, a, z, cost="C1"):
    U = sel(T, a, z)
    v = np.array([usd(u, cost) for u in U])
    r = np.array([rr(u, cost) for u in U])
    if not len(v):
        return {"n": 0}
    c = np.r_[0.0, np.cumsum(v)]
    los = -v[v < 0].sum()
    return {"n": len(v), "wk": round(len(v) / months(a, z) * 7 / 30.44, 2), "win": round(100 * float((v > 0).mean()), 1),
            "pf": round(float(v[v > 0].sum() / los), 3) if los > 0 else None, "net": round(float(v.sum())), "mo": round(float(v.sum()) / months(a, z)),
            "dd": round(float((np.maximum.accumulate(c) - c).max())), "avg_r": round(float(r.mean()), 4),
            "t": round(float(r.mean() / r.std(ddof=1) * math.sqrt(len(r))), 2) if len(r) > 2 else None}


def world():
    import run as AL  # noqa: E402  (atlas-levels/run.py; needs ATL_TMP with prep.py's lit.json and sr.json)
    return AL.World()
