"""s-exit addendum B: a calmer exit only until the first payout. python -X utf8 research/wave26/s-exit/stage.py -> stage.json"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exits as X  # noqa: E402
import payout as Y  # noqa: E402

NOW = eval(next(x for x in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'foundry', 's-funded', 'funded.py')) if x.startswith('NOW = ')).split('=', 1)[1])      # the state that study used
ARMS = ("TODAY", "S-P1", "S-P2", "S-D1", "S-V2", "C-half")


def half_size(pool):
    """today's exits at $125 a trade (whole micros, at least 1)"""
    key = ("half", pool)
    if key not in Y._D:
        out, a, z = [], *Y.POOLS[pool]
        SP = X.N.load_sprop()
        by = {d: [] for d in SP.calendar() if a <= d <= z}
        for r in X.book(X.run_set(X._w(), X.N.load_entries("NQ_1.0"), "TODAY")):
            if r["day"] in by:
                q = max(1, int(125 // (r["risk_pts"] * 2)))
                by[r["day"]].append((r["usd250"] * q / r["q"], min(0.0, r["worst"]) * q / r["q"]))
        Y._D[key] = [by[d] for d in by]
    return Y._D[key]


def paths(arm, pool, start, n, seed, remap=None):
    SP = X.N.load_sprop()
    M = SP.M
    late = Y.days("TODAY", pool)
    early = late if arm == "TODAY" else half_size(pool) if arm == "C-half" else Y.days(arm[2:], pool)
    rng = np.random.default_rng(seed)
    pay = blown = own = 0.0
    for _ in range(n):
        f = M.Acct(M.B25_FUND)
        if start == "now":
            f = M.Acct(M.B25_FUND, bal=NOW["bal"])
            f.peak, f.floor, f.best_day = NOW["peak"], NOW["floor"], NOW["best"]
            f.started, f.days, f.traded_days, f.cycle_traded = True, 30, 20, 20
        for i in SP.boot_idx(len(late), SP.FUND_DAYS, rng):
            i = i if remap is None else remap[i]
            f.day((late if f.payouts else early)[i])
            if f.blown:
                break
            own += f.payout() * M.B25_FUND.split
            if f.done:
                break
        pay += bool(f.payouts)
        blown += f.blown and not f.payouts
    return pay / n, blown / n, own / n / 6


def j_draw(a):
    arm, pool, start, s = a
    return a, paths(arm, pool, start, 2500, 300 + s)


def j_redraw(a):
    pool, seeds = a
    n = len(Y.days("TODAY", pool))
    out = []
    for s in seeds:
        rng = np.random.default_rng(50000 + s)
        ix, i = np.empty(n, int), int(rng.integers(n))
        for j in range(n):
            ix[j] = i
            i = int(rng.integers(n)) if rng.random() < .1 else (i + 1) % n
        b = paths("TODAY", pool, "zero", 300, s, ix)
        out.append({v: [x - y for x, y in zip(paths(v, pool, "zero", 300, s, ix), b)] for v in ARMS[1:]})
    return pool, out


def main():
    jobs = [(v, p, st, s) for p in list(Y.POOLS)[:3] for v in ARMS for st in ("zero", "now") for s in range(4)]
    d, r = {}, {}
    with ProcessPoolExecutor(4) as ex:
        fut = ex.map(j_redraw, [(p, list(range(i, 200, 10))) for p in ("2021-25", "2026") for i in range(10)])
        for (v, p, st, _), x in ex.map(j_draw, jobs, chunksize=4):
            d.setdefault(st, {}).setdefault(p, {}).setdefault(v, []).append(x)
        for p, o in fut:
            r.setdefault(p, []).extend(o)
    res = {"draw": {st: {p: {v: [round(float(x), 4) for x in np.mean(y, 0)] for v, y in b.items()} for p, b in a.items()} for st, a in d.items()},
           "redraw": {p: {v: {"payout_up_share": round(float(np.mean([x[v][0] > 0 for x in o])), 3), "money_up_share": round(float(np.mean([x[v][2] > 0 for x in o])), 3)}
                          for v in ARMS[1:]} for p, o in r.items()}}
    res["finding"] = {}
    for v in ARMS[1:5]:
        ok = all(b[v][j] > max(b["TODAY"][j], b["C-half"][j]) for a in res["draw"].values() for b in a.values() for j in (0, 2))
        ok2 = all(x[v][k] >= .95 for x in res["redraw"].values() for k in ("payout_up_share", "money_up_share"))
        res["finding"][v] = {"better_everywhere": ok, "holds_on_redraw": ok2}
    json.dump(res, open(os.path.join(X.HERE, "stage.json"), "w"), indent=1)
    for st, a in res["draw"].items():
        for p, b in a.items():
            print(st, p, {v: x for v, x in b.items()})
    print(json.dumps(res["redraw"]), res["finding"])


if __name__ == "__main__":
    main()
