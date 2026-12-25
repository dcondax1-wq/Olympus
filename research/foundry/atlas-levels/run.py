"""atlas-levels: the whole live ATLAS with one S/R level + side left out (PREREG.md). Research only, changes nothing live.

    ATL_TMP=<scratch> python3 -X utf8 research/foundry/atlas-levels/run.py book      # -> results.json (tables + noise checks)
Needs prep.py lit and prep.py sr. Every trade is flat by 15:55, so the account's day never depends on another day.
"""
import collections
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TMP = os.environ["ATL_TMP"]
TICK, PV, COMM = 0.25, 2.0, 1.90
RISK, CAP = 250.0, 20
SPL = {"2021-23": ("2021-10-18", "2023-12-31"), "2024-25": ("2024-01-01", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"),
       "2026H2": ("2026-07-01", "2026-12-22")}
PICK, CHECK = "2021-23", ("2024-25", "2026H1", "2026H2")
ORDER = {"EMA": 0, "MD": 1, "SR": 2}
CELLS = [n + s for n in ("pdh", "pdl", "onh", "onl", "ash", "asl", "loh", "lol", "orh", "orl", "pwh", "pwl") for s in "+-"]


def split_of(day):
    return next((k for k, (a, z) in SPL.items() if a <= day <= z), None)


class Bars:
    def __init__(self, p):
        d = pd.read_csv(os.path.join(ROOT, p))
        self.t = d.time.to_numpy(np.int64)
        self.o, self.h, self.l = (d[k].to_numpy(float) for k in ("open", "high", "low"))


def usd(u, heavy=False):
    """$ of one micro after costs: A = 1 tick a side (already in pts), B = engine/costs.py ATLAS (12 entry / 10 exit ticks, target 0)."""
    p = u["pts"]
    if heavy:
        p -= 11 * TICK + (0.0 if u["ex"] == "TARGET" else 9 * TICK)
    return p * PV - COMM


def micros(risk):
    return min(CAP, max(1, int(RISK // (risk * PV))))


class World:
    def __init__(self):
        L = json.load(open(os.path.join(TMP, "lit.json")))
        self.sessions = L["sessions"]
        self.lit, self.arm = collections.defaultdict(list), collections.defaultdict(list)
        for d, dr, a, z in L["trades"]:
            self.lit[d].append((dr, a, z))
        for d, dr, a, z in L["armed"]:
            self.arm[d].append((dr, a, z))
        self.B1, self.B5 = Bars("data/NQ_1m.csv"), Bars("data/NQ_5m.csv")
        R = json.load(open(os.path.join(ROOT, "research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json")))
        self.fixed = collections.defaultdict(list)
        self.blocked = collections.Counter()
        for m in ("EMA", "MD"):
            for t in R[m]:
                if SPL[PICK][0] <= t["day"] <= SPL["2026H2"][1]:
                    u = self.hedge({"src": m, "day": t["day"], "entry_t": t["entry_t"], "exit_t": t["exit_t"], "dir": t["dir"],
                                    "risk": t["risk_pts"], "pts": t["pts"], "w1": t["w1"], "ex": t["exit_kind"].upper(),
                                    "tgt": abs(t["target"] - t["entry"]) if t["target"] is not None else None, "cell": m})
                    if u:
                        self.fixed[t["day"]].append(u)
        S = json.load(open(os.path.join(TMP, "sr.json")))
        self.sr = collections.defaultdict(list)                   # day -> S/R setups in the bot's own order
        for i, x in enumerate(S):
            raw = {"src": "SR", "day": x["day"], "entry_t": x["entry_t"], "exit_t": x["exit_t"], "dir": x["dir"], "risk": x["risk_pts"],
                   "pts": x["pts"], "w1": x["w1"], "ex": x["exit_kind"].upper(), "tgt": x["tgt_pts"], "cell": x["cell"], "i": i}
            self.sr[x["day"]].append({"cell": x["cell"], "i": i, "raw": raw, "u": self.hedge(raw)})
        self.days = sorted(set(self.fixed) | set(self.sr))

    def hedge(self, u):
        """Never opposite LIT: no entry while a LIT trade is open / a LIT setup is armed the other way; LIT entering the other way closes it."""
        L = [x for x in self.lit.get(u["day"], ()) if x[0] != u["dir"]]
        if any(a <= u["entry_t"] < z for _, a, z in L) or any(d != u["dir"] and a <= u["entry_t"] < z for d, a, z in self.arm.get(u["day"], ())):
            self.blocked[u["src"]] += 1
            return None
        nxt = min((a for _, a, z in L if u["entry_t"] < a < u["exit_t"]), default=None)
        if nxt is None:
            return u
        B = self.B1 if u["entry_t"] >= int(self.B1.t[0]) + 86400 else self.B5
        k0, k1 = int(np.searchsorted(B.t, u["entry_t"])), int(np.searchsorted(B.t, nxt))
        e = B.o[k0] * u["dir"] + TICK
        lo = (B.l if u["dir"] > 0 else -B.h)[k0:k1] - e
        p = max(B.o[k1] * u["dir"] - e - TICK, -u["risk"] - TICK)
        self.blocked["cut"] += 1
        return {**u, "pts": round(float(p), 4), "w1": round(float(min(0.0, lo.min(), p)), 4), "exit_t": int(nxt), "ex": "HEDGE"}

    def book_day(self, day, sr_u):
        """One position at a time, at most 2 entries a day (engine/account_b)."""
        U = sorted(self.fixed.get(day, []) + ([sr_u] if sr_u else []), key=lambda u: (u["entry_t"], ORDER[u["src"]]))
        out, busy = [], 0
        for u in U:
            if u["entry_t"] < busy or len(out) >= 2:
                continue
            busy = u["exit_t"]
            out.append(u)
        return out

    def pick_sr(self, day, dropped=frozenset(), bad=None):
        """The S/R member's one trade of the day: the first setup it still watches (1 a day)."""
        for x in self.sr.get(day, ()):
            if x["cell"] in dropped or (bad is not None and x["i"] in bad):
                continue
            return x
        return None

    def book(self, dropped=frozenset()):
        out = []
        for d in self.days:
            x = self.pick_sr(d, dropped)
            out += self.book_day(d, x["u"] if x else None)
        return out


def stats(T, a, z, heavy):
    v = np.array([usd(u, heavy) * micros(u["risk"]) for u in T if a <= u["day"] <= z])
    days = (pd.Timestamp(z) - pd.Timestamp(a)).days + 1
    c = np.r_[0.0, np.cumsum(v)]
    los = -v[v < 0].sum()
    return {"n": int(len(v)), "wk": round(len(v) / (days / 7), 2), "pf": round(float(v[v > 0].sum() / los), 3) if los > 0 else None,
            "net": round(float(v.sum())), "mo": round(float(v.sum()) / (days / 30.44)), "dd": round(float((np.maximum.accumulate(c) - c).max())),
            "win": int((v > 0).sum())}


def table(T):
    return {c: {k: stats(T, *SPL[k], h) for k in SPL} | {"all": stats(T, SPL[PICK][0], SPL["2026H2"][1], h)} for c, h in (("A", False), ("B", True))}


def cell_rows(T):
    out = {}
    for c in CELLS:
        X = [u for u in T if u["cell"] == c]
        out[c] = table(X)
    return out


# ------------------------------------------------------------------------------------------------ noise checks (day-separable -> fast)
class Fast:
    def __init__(self, W):
        self.X, self.live, self.val = [], [], []                  # per S/R day: setups, value of each choice (None = no S/R trade)
        for d in W.days:
            S = W.sr.get(d)
            if not S:
                continue
            f = lambda u: sum(usd(t) * micros(t["risk"]) for t in W.book_day(d, u))
            self.X.append(([x["i"] for x in S], [f(x["u"]) for x in S] + [f(None)], split_of(d)))
        self.cell = {x["i"]: x["cell"] for d in W.sr for x in W.sr[d]}
        self.spl = {i: k for I, _, k in self.X for i in I}
        self.taken = {I[0] for I, _, _ in self.X}

    def gain(self, bad):
        g = dict.fromkeys(SPL, 0.0)
        for I, V, k in self.X:
            if I[0] in bad:
                j = next((j for j, i in enumerate(I) if i not in bad), len(I))
                g[k] += V[j] - V[0]
        return g


def noise(F, cell, n=1000, seed=25):
    rng = np.random.default_rng(seed)
    real = {i for i, c in F.cell.items() if c in cell}
    g0 = F.gain(real)
    pools = {(k, t): np.array(sorted(i for i in F.cell if F.spl[i] == k and (i in F.taken) == t)) for k in SPL for t in (True, False)}
    cnt = {q: sum(i in real for i in p) for q, p in pools.items()}
    G = []
    for _ in range(n):
        bad = set()
        for q, p in pools.items():
            if cnt[q]:
                bad.update(rng.choice(p, cnt[q], replace=False).tolist())
        G.append(F.gain(bad))
    s = lambda g, K: sum(g[k] for k in K)
    chk, al = np.array([s(g, CHECK) for g in G]), np.array([s(g, SPL) for g in G])
    return {"counts_taken": {k: cnt[(k, True)] for k in SPL}, "gain": {k: round(v) for k, v in g0.items()},
            "gain_check": round(s(g0, CHECK)), "gain_all": round(s(g0, SPL)),
            "random_ge_check_per100": round(100 * float((chk >= s(g0, CHECK) - 1e-9).mean()), 1),
            "random_ge_all_per100": round(100 * float((al >= s(g0, SPL) - 1e-9).mean()), 1),
            "random_better_all3_per100": round(100 * float(np.mean([all(g[k] > 0 for k in CHECK) for g in G])), 1),
            "random_check_p5_50_95": [round(float(x)) for x in np.percentile(chk, [5, 50, 95])],
            "random_all_p5_50_95": [round(float(x)) for x in np.percentile(al, [5, 50, 95])]}


def shuffle_best(F, target, n=1000, seed=26):
    """Shuffle the level names over the setups inside each split, take the best single drop each time (all years, costs A)."""
    rng = np.random.default_rng(seed)
    I = {k: np.array(sorted(i for i in F.cell if F.spl[i] == k)) for k in SPL}
    N = {k: np.array([F.cell[i] for i in I[k]]) for k in SPL}
    best = []
    for _ in range(n):
        lab = collections.defaultdict(set)
        for k in SPL:
            for i, c in zip(I[k], rng.permutation(N[k])):
                lab[c].add(int(i))
        best.append(max(sum(F.gain(b).values()) for b in lab.values()))
    b = np.array(best)
    return {"best_of_all_cells_ge_target_per100": round(100 * float((b >= target - 1e-9).mean()), 1),
            "best_p5_50_95": [round(float(x)) for x in np.percentile(b, [5, 50, 95])], "target": round(target)}


def main():
    W = World()
    live = W.book()
    res = {"prereg": "97ac76b3e", "blocked": dict(W.blocked), "exit_kinds": dict(collections.Counter(u["ex"] for u in live)),
           "live": table(live), "cells_in_book": cell_rows(live)}
    g = pd.read_csv(os.path.join(ROOT, "research/foundry/s-size/inputs/trades.csv.gz"))
    g = set(g[(g.bot == "atlas") & (g.day <= "2026-10-13")].entry_t)
    mine = {u["entry_t"] for u in live if u["day"] <= "2026-10-13"}
    res["parity_golden"] = {"golden": len(g), "mine": len(mine), "same_entry": len(g & mine)}
    picked = [c for c in CELLS if res["cells_in_book"][c]["A"][PICK]["n"] >= 20 and res["cells_in_book"][c]["A"][PICK]["net"] < 0]
    res["picked"] = picked
    res["single_drops"] = {c: table(W.book(frozenset([c]))) for c in CELLS}
    if len(picked) > 1:
        res["all_picked"] = table(W.book(frozenset(picked)))
    F = Fast(W)
    chk = F.gain({i for i, c in F.cell.items() if c == "orh-"})
    d = {k: res["single_drops"]["orh-"]["A"][k]["net"] - res["live"]["A"][k]["net"] for k in SPL}
    assert all(abs(chk[k] - d[k]) <= 2 for k in SPL), (chk, d)    # the fast path = the full book
    todo = [[c] for c in picked] + ([picked] if len(picked) > 1 else []) + ([["orh-"]] if "orh-" not in picked else [])
    res["noise"] = {"+".join(["ALL PICKED"] if len(c) > 1 else c): noise(F, c) for c in todo}
    res["shuffle_orh"] = shuffle_best(F, sum(chk.values()))
    res["setups"] = {c: sum(v == c for v in F.cell.values()) for c in CELLS}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    pd.to_pickle({"live": live, **{c: W.book(frozenset([c])) for c in set(picked) | {"orh-"}},
                  **({"ALL PICKED": W.book(frozenset(picked))} if len(picked) > 1 else {}), "sessions": W.sessions}, os.path.join(TMP, "books.pkl"))
    return res


if __name__ == "__main__":
    r = main()
    print(r["parity_golden"], r["blocked"], r["exit_kinds"])
    for c in "AB":
        print(c, {k: (v["n"], v["wk"], v["pf"], v["net"], v["mo"], v["dd"]) for k, v in r["live"][c].items()})
    print("cells in the live book, costs A: n / won / net per split; B net")
    for c, t in r["cells_in_book"].items():
        if t["A"]["all"]["n"]:
            print(c, [(t["A"][k]["n"], t["A"][k]["win"], t["A"][k]["net"], t["B"][k]["net"]) for k in (*SPL, "all")])
    print("picked", r["picked"])
    for c, t in r["single_drops"].items():
        print("drop", c, "gain A", [t["A"][k]["net"] - r["live"]["A"][k]["net"] for k in (*SPL, "all")], "B", [t["B"][k]["net"] - r["live"]["B"][k]["net"] for k in (*SPL, "all")])
    print(json.dumps(r["noise"], indent=0)); print(r["shuffle_orh"])
