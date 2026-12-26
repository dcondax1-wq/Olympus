"""Tests 1 + 2: random side and random day, through each member's live simulator (5m path). -> side.json"""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np
import lib as L

N = 1000
PERS = {**L.PER, "2026 Jul-Dec": ("2026-07-01", L.END), "all": (L.SINCE, L.END)}


class Sim:
    """R after C1 costs of a trade entered at 5m bar k (market) with a stop / target distance in points."""

    def __init__(self, G):
        self.G, self.d, self.sd = G, G.d, G.sd
        self.X = {"EMA": {**L.live_params()["EMA"]["X"]}}
        self.sid = G.d["sid"]

    def run(self, m, k, dr, risk, tgt):
        d = self.d
        if k >= d["n"]:
            return None
        e = d["o"][k] * dr + L.TICK
        if m == "EMA":
            r = self.G.SE.simulate({"dir": dr, "ei": k, "e": e, "stop": e - risk, "risk": risk}, {**self.X["EMA"], "tgt": tgt / risk}, d)
            return None if r is None else r[0]
        if m == "SR":
            kf = self.sd["flat"][self.sid[k]]
            if kf < k:
                return None
            s = slice(k, kf + 1)
            O, H, Lo, C = (d["o"][s], d["h"][s], d["l"][s], d["c"][s]) if dr > 0 else (-d["o"][s], -d["l"][s], -d["h"][s], -d["c"][s])
            p = self.G.SR._walk(O, H, Lo, C, e, e - risk, risk, e + tgt, None, True, False)[0]
            return (p * L.PV - L.COMM) / (risk * L.PV)
        X = self.G.X
        z = {"j": k - 1, "dir": dr, "stops": {"ext": (e - risk) * dr}}
        r = self.G.SM.sim_one(X, z, "mkt", tgt / risk, None, True, "ext")
        return None if r is None else self.G.SM.r_of(r)


def prep():
    G = L.Gen(L.tape())
    T = G.all()
    return G, Sim(G), T, L.book(T)


def pval(real, draws):
    draws = np.asarray(draws)
    return round((1 + int((draws >= real - 1e-9).sum())) / (len(draws) + 1), 4)


def main():
    G, S, T, B = prep()
    d = G.d
    assert np.array_equal(G.X.t, d["t"])
    rng = np.random.default_rng(1226)
    sid, mod, atr = d["sid"], d["mod"], d["atr"]
    day_of = d["days"]
    bym = {}
    for i in range(d["n"]):
        bym.setdefault(int(mod[i]), {})[int(sid[i])] = i
    dow = {int(s): int(d["dow"][i]) for s, i in zip(sid[::1], range(d["n"])) if mod[i] < 960}
    res, chk = {}, []
    sets = {m: T[m] for m in L.MEM}
    M, keep = {}, {}
    for m in L.MEM:
        rows = []
        for u in T[m]:
            k = u["k5"]
            real = S.run(m, k, u["dir"], u["risk"], u["tgt"])
            opp = S.run(m, k, -u["dir"], u["risk"], u["tgt"])
            chk.append(abs((real if real is not None else 9) - L.rr(u)))
            s0, rd = int(sid[k]), []
            for s1 in range(s0 - 30, s0 + 31):
                j = bym[int(mod[k])].get(s1)
                if s1 == s0 or j is None or (m == "EMA" and dow.get(s1) == 0):
                    continue
                f = atr[j - 1] / atr[k - 1]
                x = S.run(m, j, u["dir"], u["risk"] * f if m != "MD" else min(80.0, max(6.0, u["risk"] * f)), u["tgt"] * f)
                if x is not None:
                    rd.append(x)
            rows.append((u["day"], real, opp if opp is not None else real, rd))
        M[m] = rows
        keep.update({(m, u["entry_t"]): i for i, u in enumerate(T[m])})
    print("largest gap real re-sim vs trade R", max(chk), flush=True)
    M["BOOK"] = [M[u["src"]][keep[(u["src"], u["entry_t"])]] for u in B]
    for k, rows in M.items():
        res[k] = {}
        for p, (a, z) in PERS.items():
            Q = [r for r in rows if a <= r[0] <= z]
            real, opp = np.array([r[1] for r in Q]), np.array([r[2] for r in Q])
            side = [float(np.where(rng.integers(0, 2, len(Q)) == 1, real, opp).sum()) for _ in range(N)]
            rday = np.array([np.array(r[3])[rng.integers(0, len(r[3]), N)] for r in Q]).sum(0)
            res[k][p] = {"n": len(Q), "real_R": round(float(real.sum()), 1), "opposite_side_R": round(float(opp.sum()), 1),
                         "coin_side_mean_R": round(float(np.mean(side)), 1), "p_side": pval(real.sum(), side),
                         "coin_day_mean_R": round(float(rday.mean()), 1), "p_day": pval(real.sum(), rday)}
    json.dump({"max_resim_gap_R": max(chk), "draws": N, "tests": res}, open(os.path.join(L.HERE, "side.json"), "w"), indent=1)
    for k in res:
        for p in res[k]:
            print(k, p, res[k][p])


if __name__ == "__main__":
    main()
