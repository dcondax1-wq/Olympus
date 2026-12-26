"""s-days: ATLAS with sit-out days (PREREG.md). Research only, nothing live is changed.

    export ATL_TMP=<scratch>
    python3 -X utf8 research/foundry/atlas-levels/prep.py lit; python3 -X utf8 research/foundry/atlas-levels/prep.py sr
    python3 -X utf8 research/wave26/s-days/run.py            # -> results.json + $ATL_TMP/books.pkl for account.py
"""
import importlib.util
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import cells as C  # noqa: E402

PER = {"2021-25": ("2021-10-18", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-22")}
SHOW = {**PER, "2021-23": ("2021-10-18", "2023-12-31"), "2024-25": ("2024-01-01", "2025-12-31"), "all": (C.SINCE, C.END)}
WF0 = "2022-11-01"
MEM = ("EMA", "MD", "SR")


def load_book():
    s = importlib.util.spec_from_file_location("lv_run", os.path.join(ROOT, "research/foundry/atlas-levels/run.py"))
    L = importlib.util.module_from_spec(s)
    s.loader.exec_module(L)
    W = L.World()
    live = W.book()
    t = pd.DataFrame([{"day": u["day"], "src": u["src"], "entry_t": u["entry_t"], "exit_t": u["exit_t"], "dir": u["dir"], "risk": u["risk"],
                       "A": L.usd(u) * L.micros(u["risk"]), "B": L.usd(u, True) * L.micros(u["risk"])} for u in live])
    et = pd.to_datetime(t.entry_t, unit="s", utc=True).dt.tz_convert("America/New_York")
    t["mod"] = et.dt.hour * 60 + et.dt.minute
    t["late"] = (t["mod"] >= 570) & (t["mod"] < 1080)
    t["early_night"] = (t["mod"] < 120) | (t["mod"] >= 1080)
    return t, live, W


def with_holidays(X, t):
    """Three mornings with futures open but no stock session (2 Good Fridays, 2025-01-09): no facts = always trade."""
    add = pd.DatetimeIndex(sorted(set(pd.to_datetime(t.day)) - set(X.index)))
    return pd.concat([X, pd.DataFrame(False, index=add, columns=X.columns)]).sort_index().astype(bool)


def st(v, a, z):
    v = np.asarray(v, float)
    d = (pd.Timestamp(z) - pd.Timestamp(a)).days + 1
    c = np.r_[0.0, np.cumsum(v)]
    los = -v[v < 0].sum()
    return {"n": len(v), "wk": round(len(v) / (d / 7), 2), "pf": round(float(v[v > 0].sum() / los), 2) if los else None, "net": round(float(v.sum())),
            "mo": round(float(v.sum()) / (d / 30.44)), "dd": round(float((np.maximum.accumulate(c) - c).max()))}


class Grid:
    """Day sums before / from 09:30, so any set of facts can be scored with matrix products."""

    def __init__(self, t, X, clock):
        self.days = X.index
        ix = {d.strftime("%Y-%m-%d"): i for i, d in enumerate(X.index)}
        i = t.day.map(ix)
        n = len(X)
        self.i = i.to_numpy()

        def s(v, m):
            return np.bincount(self.i[m], weights=np.asarray(v, float)[m], minlength=n)
        late = t.late.to_numpy()
        self.D = {}
        for k in ("A", "B"):
            for nm, m in (("all", np.ones(len(t), bool)), ("late", late)):
                self.D[k, nm] = s(t[k], m)
        self.N = {nm: s(np.ones(len(t)), m) for nm, m in (("all", np.ones(len(t), bool)), ("late", late))}
        self.Q = {nm: s(t.A ** 2, m) for nm, m in (("all", np.ones(len(t), bool)), ("late", late))}
        self.X = X.to_numpy(float)
        self.names = list(X.columns)
        self.lateC = np.array([clock[c] == "O" for c in X.columns])
        self.per = [np.flatnonzero((X.index >= a) & (X.index <= z)) for a, z in PER.values()]
        self.month = X.index.to_period("M").astype(str).to_numpy()

    def slide(self, rng):
        p = np.arange(len(self.days))
        for ix in self.per:
            p[ix] = np.roll(ix, int(rng.integers(5, len(ix) - 5)))
        return p

    def score(self, p=None, k="A"):
        """gain per period (cells x 3) and the z of each cell's total gain. p = order in which the days' results are laid on the facts."""
        p = slice(None) if p is None else p
        a, la = self.D[k, "all"][p], self.D[k, "late"][p]
        na, nl = self.N["all"][p], self.N["late"][p]
        g = np.empty((len(self.names), 3))
        for j, ix in enumerate(self.per):
            X = self.X[ix]
            g[:, j] = -np.where(self.lateC, la[ix] @ X, a[ix] @ X)
        ka, kl = (na > 0) @ self.X, (nl > 0) @ self.X
        sa, sl = a[na > 0].std(), la[nl > 0].std()
        k_, s_ = np.where(self.lateC, kl, ka), np.where(self.lateC, sl, sa)
        z = np.where(k_ >= 10, g.sum(1) / (s_ * np.sqrt(np.maximum(k_, 1))), -9)
        return g, z

    def selector(self, tcut, nmin=30, p=None):
        """Monthly, past only: gain (skipped $ x -1) per day at costs A, plus the skip masks (all, late) and the picks."""
        p = np.arange(len(self.days)) if p is None else p
        lab = {}
        for nm in ("all", "late"):
            lab[nm] = [np.cumsum(self.X * v[p][:, None], axis=0) for v in (self.N[nm], self.D["A", nm], self.Q[nm])]
        ms = [m for m in dict.fromkeys(self.month) if m >= WF0[:7]]
        sa, sl, picks = np.zeros(len(p), bool), np.zeros(len(p), bool), {}
        for m in ms:
            ix = np.flatnonzero(self.month == m)
            e = ix[0] - 1
            n, s, q = (np.where(self.lateC, lab["late"][j][e], lab["all"][j][e]) for j in range(3))
            nn = np.maximum(n, 2)
            mu = s / nn
            sd = np.sqrt(np.maximum((q - nn * mu ** 2) / (nn - 1), 1e-9))
            t = mu / (sd / np.sqrt(nn))
            on = (n >= nmin) & (mu < 0) & (t <= tcut)
            picks[m] = [self.names[i] for i in np.flatnonzero(on)]
            sa[ix] = self.X[np.ix_(ix, on & ~self.lateC)].any(1)
            sl[ix] = sa[ix] | self.X[np.ix_(ix, on & self.lateC)].any(1)
        a, l = self.D["A", "all"][p], self.D["A", "late"][p]
        return np.where(sa, -a, np.where(sl, -l, 0.0)), sa, sl, picks


def skipmask(t, G, sa, sl):
    return sa[G.i] | (sl[G.i] & t.late.to_numpy())


def full(t, skip):
    return {k: {c: st(t[c][~skip & (t.day >= a) & (t.day <= z)], a, z) for c in "AB"} for k, (a, z) in SHOW.items()}


def luck(G, n, seed=26):
    rng = np.random.default_rng(seed)
    g, z = G.score()
    mz, nb = [], []
    for _ in range(n):
        gg, zz = G.score(G.slide(rng))
        mz.append(zz.max())
        nb.append(int((gg > 0).all(1).sum()))
    mz, nb = np.array(mz), np.array(nb)
    real_nb = int((g > 0).all(1).sum())
    return {"best": G.names[int(z.argmax())], "best_z": round(float(z.max()), 2), "p_best": round(float((mz >= z.max()).mean()), 3),
            "z95": round(float(np.quantile(mz, .95)), 2), "better_in_all_3": real_nb, "luck_better_in_all_3": round(float(nb.mean()), 1),
            "p_better_in_all_3": round(float((nb >= real_nb).mean()), 3)}, mz


def main():
    t, live, W = load_book()
    X, clock = C.cells()
    X = with_holidays(X, t)
    G = Grid(t, X, clock)
    print("trades", len(t), "| before 09:30:", int((~t.late).sum()), "| before 02:00:", int(t.early_night.sum()))
    res = {"prereg": "d4de1c35", "cells": len(G.names), "trades": len(t), "before_0930": int((~t.late).sum()), "before_0200": int(t.early_night.sum()),
           "net_before_0930": round(float(t.A[~t.late].sum())), "net_after_0930": round(float(t.A[t.late].sum()))}
    none = np.zeros(len(t), bool)
    res["live"] = full(t, none)
    g, z = G.score()
    gB, _ = G.score(k="B")
    rows = {}
    for i, c in enumerate(G.names):
        x = X[c].to_numpy()
        sk = skipmask(t, G, x & (not G.lateC[i]), x)
        f = full(t, sk)
        assert all(abs((f[k]["A"]["net"] - res["live"][k]["A"]["net"]) - g[i, j]) < 3 for j, k in enumerate(PER)), c
        rows[c] = {"clock": clock[c], "days_pct": round(100 * float(x.mean()), 1), "skipped": int(sk.sum()), "skipped_avg": round(float(t.A[sk].mean()), 1) if sk.any() else None,
                   "z": round(float(z[i]), 2), "gainA": [round(v) for v in g[i]], "gainB": [round(v) for v in gB[i]], "book": f}
    res["rows"] = rows
    res["pass_all_periods"] = [c for i, c in enumerate(G.names) if (g[i] > 0).all() and (gB[i] > 0).all()]
    res["better_costs_A"] = [c for i, c in enumerate(G.names) if (g[i] > 0).all()]
    res["luck"], mz = luck(G, 2000)
    # monthly selector
    res["selector"] = {}
    books = {"live": live}
    for tc in (-1.0, -0.5, -1.5):
        d, sa, sl, pk = G.selector(tc)
        sk = skipmask(t, G, sa, sl)
        rng = np.random.default_rng(27)
        null = []
        for _ in range(500):
            null.append(G.selector(tc, p=G.slide(rng))[0].sum())
        res["selector"][str(tc)] = {"gainA": [round(float(d[ix].sum())) for ix in G.per], "gain": round(float(d.sum())), "skipped": int(sk.sum()),
                                    "gainB": [round(float(-t.B[sk & np.isin(G.i, ix)].sum())) for ix in G.per],
                                    "p": round(float((np.array(null) >= d.sum()).mean()), 3), "luck_mid": round(float(np.median(null))), "book": full(t, sk),
                                    "picks": {m: v for m, v in pk.items() if m[-2:] in ("01", "07")}}
        if tc == -1.0:
            books["selector"] = [u for u, s in zip(live, sk) if not s]
    # members alone (secondary)
    res["members"] = {}
    zs, nulls, best = {}, [], []
    Gm = {m: Grid(t[t.src == m].reset_index(drop=True), X, clock) for m in MEM}
    for m, H_ in Gm.items():
        gm, zm = H_.score()
        zs[m] = zm
        best += [(round(float(zm[i]), 2), m, H_.names[i], [round(v) for v in gm[i]]) for i in range(len(zm)) if zm[i] > 1 or (gm[i] > 0).all()]
    rng = np.random.default_rng(28)
    for _ in range(2000):
        p = G.slide(rng)
        nulls.append(max(H_.score(p)[1].max() for H_ in Gm.values()))
    mx = max(v.max() for v in zs.values())
    res["members"] = {"top": sorted(best, reverse=True)[:15], "best_z": round(float(mx), 2), "p_best": round(float((np.array(nulls) >= mx).mean()), 3)}
    # what could be seen: loss per skipped trade day caught 80% of the time by the list-wide test
    z95 = np.quantile(mz, .95)
    dv = G.D["A", "all"][G.N["all"] > 0]
    n_td, sd = len(dv), dv.std()
    tpd = len(t) / n_td
    res["power"] = {f"{int(q * 100)}%": {"trade_days": round(q * n_td), "needed_loss_per_trade": round(float((z95 + 0.84) * sd / np.sqrt(q * n_td) / tpd))} for q in (.1, .2, .33)}
    res["avg_trade"] = round(float(t.A.mean()), 1)
    # neighbours of the nearest continuous cells + gamma a day later
    res["neighbours"] = {}
    alt = {"quarters": with_holidays(C.cells(q=.25)[0], t), "40%": with_holidays(C.cells(q=.4)[0], t)}
    near = sorted(G.names, key=lambda c: -rows[c]["z"])[:8]
    for c in sorted(set(near) | set(res["better_costs_A"])):
        if c.rsplit("_", 1)[0] in C.CONT_P + C.CONT_A + C.CONT_O:
            res["neighbours"][c] = {}
            for nm, X2 in alt.items():
                gg, zz = Grid(t, X2, clock).score()
                i = G.names.index(c)
                res["neighbours"][c][nm] = {"gainA": [round(v) for v in gg[i]], "z": round(float(zz[i]), 2)}
    gl, zl = Grid(t, with_holidays(C.cells(gex_lag=1)[0], t), clock).score()
    res["gamma_one_day_later"] = {c: {"gainA": [round(v) for v in gl[G.names.index(c)]], "z": round(float(zl[G.names.index(c)]), 2)} for c in ("gamma_neg", "gamma_flip", "gex_low", "gex_high")}
    res["nearest"] = near
    for c in list(dict.fromkeys(res["pass_all_periods"] + near))[:3]:
        x = X[c].to_numpy()
        sk = skipmask(t, G, x & (clock[c] != "O"), x)
        books[c] = [u for u, s in zip(live, sk) if not s]
    pd.to_pickle({**books, "sessions": W.sessions}, os.path.join(os.environ["ATL_TMP"], "books.pkl"))
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=lambda o: o.item())
    return res


if __name__ == "__main__":
    r = main()
    print("live", {k: v["A"] for k, v in r["live"].items()}); print("live heavy", {k: v["B"]["net"] for k, v in r["live"].items()})
    for c, v in sorted(r["rows"].items(), key=lambda kv: -kv[1]["z"]):
        print(f"{c:16s} {v['clock']} skip {v['skipped']:4d} avg {v['skipped_avg']} z {v['z']:5.2f} A {v['gainA']} B {v['gainB']} dd {v['book']['all']['A']['dd']}")
    print("better in all 3 at A", r["better_costs_A"], "| and B", r["pass_all_periods"]); print(r["luck"])
    for k, v in r["selector"].items():
        print("selector", k, {a: v[a] for a in ("gainA", "gainB", "gain", "skipped", "p", "luck_mid")})
    print(json.dumps(r["members"])); print(r["power"], r["avg_trade"]); print(json.dumps(r["neighbours"])); print(r["gamma_one_day_later"])
