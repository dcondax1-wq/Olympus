"""s-entry, AFTER THE FACT: how much of the backtest hangs on the exact fill? Every signal gets its own small random fill error and
the whole trade is replayed from that fill (stop price fixed, breakeven / target / size follow the fill). -> jitter.json

    python -X utf8 research/wave26/s-entry/jitter.py     # under a minute
Also: is the split entry E1 better for evals, or is it only a smaller trade? (today's entry at E1's average size)
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import entry as E  # noqa: E402

OFF = list(range(-8, 9))                                  # ticks around today's modelled fill (open + 1 tick); + = worse


class Shift(E.Lab):
    """entry at (open + 1 tick + off) with every rule measured from that fill, stop order still at the sweep"""
    off = 0

    def position(self, s, i, px, lim, slip):
        P, S, dr = self.P, self.S, s["dir"]
        e = P.o[i] * dr + (1 + self.off) * E.TICK
        stop = s["stop"] * dr
        risk = e - stop
        if risk < 6 * S["k"] or risk > 80 * S["k"]:
            return None
        if s["mem"] == "SR":
            tgt = e + 2 * risk
        else:
            dist = s["vix"] * dr - e
            if dist < 1.5 * risk:
                return None
            tgt = e + min(dist, 8 * risk)
        pts, xt, kind = E.manage(P, i, dr, e, e, stop, tgt, s["mem"], S["beo"], False)
        return {"t": int(P.t[i]), "xt": xt, "pts": pts, "risk": risk, "kind": kind}


def shifted(a):
    tf, off = a
    lab = Shift("NQ", tf)
    lab.off = off
    return tf, off, lab.trades("TODAY")


def main():
    T = {}
    with ProcessPoolExecutor(3) as ex:
        for tf, off, rows in ex.map(shifted, [(tf, o) for tf in ("5m", "1m") for o in OFF]):
            T[(tf, off)] = {t["n"]: t for t in rows}
    rng, out = np.random.default_rng(26), {}
    for tf in ("5m", "1m"):
        n = 1 + max(max(T[(tf, o)]) for o in OFF)
        base = E.table(E.book(list(T[(tf, 0)].values())), "2026-01-01" if tf == "1m" else None)
        for name, w in (("within 2 ticks", 2), ("within 4 ticks", 4), ("within 8 ticks", 8)):
            res = {}
            for _ in range(400):
                o = rng.integers(-w, w + 1, n)
                bk = E.book([T[(tf, int(o[i]))][i] for i in range(n) if i in T[(tf, int(o[i]))]])
                for p, a, z in E.PER:
                    if p in base:
                        res.setdefault(p, []).append(sum(t["usd"] for t in bk if a <= t["day"] <= z))
            out[f"{tf}, {name}"] = {p: {"backtest": base[p]["net"], "p5": round(np.percentile(v, 5)), "mid": round(np.median(v)), "p95": round(np.percentile(v, 95)),
                                        "share_of_draws_below_backtest": round(float(np.mean(np.array(v) < base[p]["net"])), 3)} for p, v in res.items()}
    for k, v in out.items():
        print(k, v)
    # E1 against today's entry at the same average size
    import evals as V
    SP, lab = V.sprop(), E.Lab("NQ", "5m")
    e1, td = E.book(lab.trades("E1")), E.book(lab.trades("TODAY"))
    share = sum(t["used"] * t["risk"] for t in e1) / sum(t["q"] * t["risk"] for t in e1)
    jobs = []
    for nm, rows, k in (("E1", e1, 1.0), ("TODAY", td, 1.0), ("TODAY at E1's average size", td, share)):
        r = [{"day": t["day"], "entry_t": t["entry_t"], "r": k * t["usd"] / (t["q"] * t["risk"] * 2.0), "mae_r": None if k == 1 else -0.5 * k,
              "pts": t["risk"], "exit_m": SP.et_min(t["exit_t"])} for t in rows]
        for pool, st in (("all", None), ("2026", "2026-01-01")):
            jobs.append(((nm, pool), r, SP.calendar(), st, 1500, SP.MAE_DEFAULT))
    ev = {}
    with ProcessPoolExecutor(3) as ex:
        for (nm, pool), r in ex.map(V.job, jobs):
            ev[f"{nm} | {pool}"] = {"b25_pass": r["B25"]["p_pass"], "b50_pass": r["B50"]["p_pass"], "first_payout": r["F25"]["p_first_payout"],
                                    "blown": r["F25"]["p_blown_first"], "usd_month": r["F25"]["owner_usd_month"]}
            print(nm, pool, ev[f"{nm} | {pool}"])
    json.dump({"fills": out, "e1_average_size": round(share, 3), "e1_evals": ev}, open(os.path.join(HERE, "jitter.json"), "w"), indent=1,
              default=lambda x: x.item())
    print("E1 average size", round(share, 3))


if __name__ == "__main__":
    main()
