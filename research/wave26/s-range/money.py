"""s-range: is the range forecast worth money to ATLAS (PREREG.md)? Goal, size, stop room. -> money.json. Research only, engine untouched.
    ATL_TMP=<scratch with atlas-levels prep.py lit + sr> python -X utf8 research/wave26/s-range/money.py"""
import importlib.util
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [ROOT, HERE]
sys.dont_write_bytecode = True
os.chdir(ROOT)
from tools import range_forecast as RF  # noqa: E402

PER = {"2021-25": ("2021-10-18", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-22")}
END = "2026-12-22"
G = {}


def _mod(name, path):
    s = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


class Atlas:
    """EMA + MACD rebuilt for any goal move per day; S/R (2R goal) and LIT stay as they are."""

    def __init__(self):
        from engine import lit
        from engine.data import load
        from tools import atlas_es as AE
        from tools import retail_standalone as RS
        from tools import second_ema as SE
        from tools import second_md as SM
        self.AE, self.SE, self.SM = AE, SE, SM
        lit.BU_TOL_MIN = 1.5
        cfg = json.load(open("second_model.json", encoding="utf-8"))["strategies"]
        RS.load_frame(pd.read_csv("data/NQ_5m.csv"))
        SE.MIN_STOP, SE.MAX_STOP, SE.CPTS = 6.0, 80.0, AE.COMM / 2.0
        c = cfg["ema_lon_vix"]
        self.E, self.X = dict(c["entry"]), dict(c["exit"])
        self.d = SE.load()
        df = SE.candidates()
        m = SE.entry_mask(df, self.E) & (df["day"].values >= "2021-10-01") & (df["day"].values <= END)
        self.rows = [(r["day"], r) for _, r in df[m].iterrows()]
        self.vm0 = self.d["vmove"].copy()
        self.edays = [str(x) for x in self.d["days"]]
        c = cfg["macd_sweep"]
        self.sim, self.flt = dict(c["sim"]), dict(c["flt"])
        SM.MIN_STOP, SM.MAX_STOP = 6.0, 80.0
        self.M = lit.Market(bars=load("NQ", "5m"))
        self.Xc = SM.Ctx(self.M, None)
        self.C = SM.md_cands(self.Xc, **dict(c["gen"]))
        self.filt = SM.md_filter(self.flt)
        keep = [z for z in self.C if self.filt(z["f"])]            # greedy skips the others before they can matter
        self.C = keep
        self.mdays = [str(d) for d, s, e in self.M.days]
        self.mv0 = [x.get("vix_move") for x in self.M.ctx]
        self.LV = _mod("lv_run", "research/foundry/atlas-levels/run.py")
        self.W = self.LV.World()

    def raw(self, fac):
        """fac: day -> multiple of the live VIX move (missing = 1)."""
        AE, SE, SM = self.AE, self.SE, self.SM
        self.d["vmove"] = self.vm0 * np.array([fac.get(x, 1.0) for x in self.edays])
        for x, v, day in zip(self.M.ctx, self.mv0, self.mdays):
            if v is not None:
                x["vix_move"] = v * fac.get(day, 1.0)
        ema, seen = [], set()
        for day, row in self.rows:
            if day in seen:
                continue
            r = SE.simulate(row, self.X, self.d)
            if r is None:
                continue
            seen.add(day)
            rr, xi, kind, ex, worst, tgt = r
            dr = int(row["dir"])
            ema.append(AE._rec({"day": day, "entry_t": int(self.d["t"][int(row["ei"])]), "exit_t": int(self.d["t"][xi]) + 300, "dir": dr, "entry": round(dr * float(row["e"]), 2),
                                "stop": round(dr * float(row["stop"]), 2), "target": round(dr * float(tgt), 2) if tgt is not None else None, "exit": round(dr * float(ex), 2), "exit_kind": kind}, float(worst)))
        outs = [SM.sim_x(self.Xc, z, self.sim) for z in self.C]
        md = [AE._rec(t, t["_worst"]) for t in (SM.tr_rec(self.Xc, z, r, 1, "MD") for z, r in SM.greedy(self.Xc, self.C, outs, self.flt["kz"], self.flt["maxpd"], self.filt))]
        return {"EMA": ema, "MD": md}

    def book(self, fac):
        W = self.W
        R = self.raw(fac)
        W.fixed.clear()
        for m in ("EMA", "MD"):
            for t in R[m]:
                if "2021-10-18" <= t["day"] <= END:
                    u = W.hedge({"src": m, "day": t["day"], "entry_t": t["entry_t"], "exit_t": t["exit_t"], "dir": t["dir"], "risk": t["risk_pts"], "pts": t["pts"], "w1": t["w1"],
                                 "ex": t["exit_kind"].upper(), "tgt": abs(t["target"] - t["entry"]) if t["target"] is not None else None, "cell": m})
                    if u:
                        W.fixed[t["day"]].append(u)
        W.days = sorted(set(W.fixed) | set(W.sr))
        return W.book()


def usd(L, u, heavy=False, w=1.0):
    return L.usd(u, heavy) * min(20, max(1, int(250 * w // (u["risk"] * 2))))


def stat(L, T, w=None, skip=None):
    out = {}
    for k, (a, z) in {**PER, "all": ("2021-10-18", END)}.items():
        ix = [i for i, u in enumerate(T) if a <= u["day"] <= z and not (skip is not None and skip[i])]
        v = {h: np.array([usd(L, T[i], h == "B", 1.0 if w is None else w[i]) for i in ix]) for h in "AB"}
        A = v["A"]
        c = np.r_[0, np.cumsum(A)]
        mo = ((pd.Timestamp(z) - pd.Timestamp(a)).days + 1) / 30.44
        out[k] = {"n": len(ix), "net": round(float(A.sum())), "netB": round(float(v["B"].sum())), "mo": round(float(A.sum() / mo)), "pf": round(float(A[A > 0].sum() / -A[A < 0].sum()), 2),
                  "dd": round(float((np.maximum.accumulate(c) - c).max())), "goals": sum(T[i]["ex"] == "TARGET" for i in ix)}
    return out


def factors():
    f = RF.frame(False)
    F = RF.walk(f, "full", "M4").pred
    vm = pd.Series(ATL.vm0, index=pd.to_datetime(ATL.edays)).reindex(f.index)        # the live VIX move (adjusted open, as the bot's backtest)
    ok = F.notna() & vm.notna()
    out = {}
    for nm, P in (("G1", F), ("G0", f.full_a20)):
        P = P.where(ok)
        c = (vm.where(ok).shift(1).expanding(20).mean() / P.shift(1).expanding(20).mean())
        out[nm] = (c * P / vm).dropna()
    out["G1x0.8"], out["G1x1.25"], out["G2"] = out["G1"] * .8, out["G1"] * 1.25, out["G1"].clip(upper=1.0)
    ratio = (F / f.full_a20).dropna()
    return out, ratio, F.dropna()


def key(s):
    return dict(zip(s.index.strftime("%Y-%m-%d"), s.to_numpy(float)))


def slid(s, rng):
    """Slide a day series inside each period."""
    v = s.copy()
    for a, z in PER.values():
        m = np.flatnonzero((s.index >= a) & (s.index <= z))
        v.iloc[m] = np.roll(s.to_numpy()[m], int(rng.integers(5, len(m) - 5)))
    return v


def init():
    global ATL
    ATL = Atlas()


def one_null(seed):
    fac, _, _ = G.setdefault("f", factors())
    T = ATL.book(key(slid(fac["G1"], np.random.default_rng(seed))))
    return [sum(usd(ATL.LV, u) for u in T if a <= u["day"] <= z) for a, z in PER.values()]


def main():
    init()
    L = ATL.LV
    fac, ratio, F = factors()
    live = ATL.book({})
    st = json.load(open("research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json"))
    R0 = ATL.raw({})
    par = {m: [len(st[m]), len(R0[m]), len({(t["entry_t"], t["exit"]) for t in st[m]} & {(t["entry_t"], t["exit"]) for t in R0[m]})] for m in ("EMA", "MD")}
    res = {"prereg": "28e16e8f", "parity_stored_mine_same": par, "live": stat(L, live), "goal": {}, "factor_mean_sd": {k: [round(float(v.mean()), 2), round(float(v.std()), 2)] for k, v in fac.items()}}
    print(par, res["live"], flush=True)
    for k, s in fac.items():
        res["goal"][k] = stat(L, ATL.book(key(s)))
        print(k, {p: (v["n"], v["net"], v["netB"], v["dd"], v["goals"]) for p, v in res["goal"][k].items()}, flush=True)
    # size
    base = {k: v["net"] for k, v in res["live"].items()}
    res["size"], days = {}, [u["day"] for u in live]
    rng = np.random.default_rng(6)
    for nm, fn in (("S1", lambda r: np.clip(r, .5, 1.5)), ("S2", lambda r: np.clip(1 / r, .5, 1.5))):
        q = key(ratio)
        w = [float(fn(q.get(d, 1.0))) for d in days]
        s = stat(L, live, w)
        u0, rk = np.array([L.usd(u) for u in live]), np.array([u["risk"] * 2 for u in live])
        null = []
        for _ in range(2000):
            qq = key(slid(ratio, rng))
            ww = np.array([float(fn(qq.get(d, 1.0))) for d in days])
            null.append(float((u0 * np.clip(250 * ww // rk, 1, 20)).sum()))
        res["size"][nm] = {**s, "p": round(float((np.array(null) >= s["all"]["net"]).mean()), 4), "luck_mid": round(float(np.median(null)))}
        print(nm, res["size"][nm], flush=True)
    # stop room
    q = key(F)
    rel = np.array([u["risk"] / q[u["day"]] if u["day"] in q else np.nan for u in live])
    v = np.array([usd(L, u) for u in live])
    pid = np.array([next(i for i, (a, z) in enumerate(PER.values()) if a <= d <= z) for d in days])
    res["stop"] = {}
    for nm, lo, cut in (("T1", True, .2), ("T1 10%", True, .1), ("T1 30%", True, .3), ("T2", False, .8)):
        sk = np.zeros(len(live), bool)
        for i in range(len(live)):
            past = rel[:i][np.array(days[:i]) < days[i]] if np.isfinite(rel[i]) else []
            past = past[np.isfinite(past)] if len(past) else past
            if len(past) >= 100:
                sk[i] = rel[i] < np.quantile(past, cut) if lo else rel[i] > np.quantile(past, cut)
        s = stat(L, live, skip=sk)
        null = np.zeros(2000)
        for j in range(3):
            pool, k = np.flatnonzero((pid == j) & np.isfinite(rel)), int((sk & (pid == j)).sum())
            null -= np.array([v[rng.choice(pool, k, replace=False)].sum() for _ in range(2000)])
        res["stop"][nm] = {**s, "skipped": int(sk.sum()), "p": round(float((null >= s["all"]["net"] - base["all"]).mean()), 4)}
        print(nm, res["stop"][nm], flush=True)
    g = pd.DataFrame({"rel": rel, "v": v})[np.isfinite(rel)]
    res["stop_fifths"] = [{"stop_pct_of_day": round(100 * float(x.rel.mean()), 1), "avg_usd": round(float(x.v.mean()), 1), "n": len(x)} for _, x in g.groupby(pd.qcut(g.rel, 5))]
    print(res["stop_fifths"])
    json.dump(res, open(os.path.join(HERE, "money.json"), "w"), indent=1)


def luck(n=300):
    p = os.path.join(HERE, "money.json")
    res = json.load(open(p))
    with Pool(3, init) as P:
        N = np.array(P.map(one_null, range(n), chunksize=10))
    g = res["goal"]["G1"]["all"]["net"]
    d = N - np.array([res["live"][k]["net"] for k in PER])
    res["goal_luck"] = {"n": n, "p": round(float((N.sum(1) >= g).mean()), 4), "luck_mid": round(float(np.median(N.sum(1)))), "luck_90": [round(float(x)) for x in np.quantile(N.sum(1), (.05, .95))],
                        "luck_better_in_all_3_pct": round(100 * float((d > 0).all(1).mean()), 1)}
    print(res["goal_luck"])
    json.dump(res, open(p, "w"), indent=1)


if __name__ == "__main__":
    luck(int(sys.argv[2]) if len(sys.argv) > 2 else 300) if sys.argv[1:2] == ["luck"] else main()
