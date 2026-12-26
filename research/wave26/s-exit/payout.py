"""s-exit A1 + A3 (ADDENDUM_A.md). python -X utf8 research/wave26/s-exit/payout.py draw | redraw | why -> payout_<part>.json"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exits as X  # noqa: E402

CAND = ("P1", "P2", "V1", "V2", "V4", "D1", "D3", "D5", "O2", "O3")
POOLS = {"2021-25": ("2021-10-18", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Dec": ("2026-07-01", "2026-12-22"),
         "2026": ("2026-01-01", "2026-12-22")}
REDRAW = ("P2", "V1", "V2", "D1")   # V2 is the only one that passed `draw`; the others are the nearest, for reading. The six left out already failed
_D = {}


def days(v, pool):
    """per session of the pool: list of (pnl, worst) at $250 a trade, funded 25K cap"""
    if (v, pool) not in _D:
        SP = X.N.load_sprop()
        a, z = POOLS[pool]
        M = X._w()
        if ("ent",) not in _D:
            _D[("ent",)] = X.N.load_entries("NQ_1.0")
        rows = [r for r in X.book(X.run_set(M, _D[("ent",)], v)) if a <= r["day"] <= z]
        cal = [d for d in SP.calendar() if a <= d <= z]
        by = {d: [] for d in cal}
        for r in X.mffu_rows(rows, SP):
            if r["day"] in by:
                u = 250.0 if not r["pts"] else X.size(r["pts"], 2.0) * r["pts"] * 2
                q = min(SP.M.B25_FUND.micros, X.size(r["pts"], 2.0))
                u = q * r["pts"] * 2
                by[r["day"]].append((r["r"] * u, min(r["mae_r"], 0.0) * u))
        _D[(v, pool)] = [by[d] for d in cal]
    return _D[(v, pool)]


def paths(v, pool, n, seed, remap=None):
    """funded 25K from $0: (first payout share, blown first share, owner $ a month); the same seed = the same days for every exit"""
    SP = X.N.load_sprop()
    D = days(v, pool)
    rng = np.random.default_rng(seed)
    pay = blown = own = 0.0
    for _ in range(n):
        ix = SP.boot_idx(len(D), SP.FUND_DAYS + 2, rng)
        it = (D[i if remap is None else remap[i]] for i in ix)
        o = SP.M.run_chain(it, None, SP.M.B25_FUND, SP.EVAL_DAYS, SP.FUND_DAYS)
        pay += o["first_pay_day"] is not None
        blown += bool(o["blown_first"])
        own += o["owner_usd"]
    return pay / n, blown / n, own / n / 6


def j_draw(a):
    v, pool, s = a
    return a, paths(v, pool, 2500, 100 + s)


def j_redraw(a):
    pool, seeds = a
    n = len(days("TODAY", pool))
    out = []
    for s in seeds:
        rng = np.random.default_rng(90000 + s)
        ix, i = np.empty(n, int), int(rng.integers(n))
        for j in range(n):
            ix[j] = i
            i = int(rng.integers(n)) if rng.random() < .1 else (i + 1) % n
        b = paths("TODAY", pool, 400, s, ix)
        out.append({v: [x - y for x, y in zip(paths(v, pool, 400, s, ix), b)] for v in REDRAW})
    return pool, out


def draw():
    jobs = [(v, p, s) for p in list(POOLS)[:3] for v in ("TODAY",) + CAND for s in range(4)]
    got = {}
    with ProcessPoolExecutor(4) as ex:
        for (v, p, _), r in ex.map(j_draw, jobs, chunksize=4):
            got.setdefault(p, {}).setdefault(v, []).append(r)
    return {p: {v: [round(float(x), 4) for x in np.mean(r, 0)] for v, r in g.items()} for p, g in got.items()}


def redraw(k=200):
    jobs = [(p, list(range(i, k, 10))) for p in ("2021-25", "2026") for i in range(10)]
    got = {}
    with ProcessPoolExecutor(4) as ex:
        for p, o in ex.map(j_redraw, jobs):
            got.setdefault(p, []).extend(o)
    return {p: {v: {"payout_up_share": round(float(np.mean([x[v][0] > 0 for x in o])), 3), "money_up_share": round(float(np.mean([x[v][2] > 0 for x in o])), 3),
                    "payout_gain_90": [round(float(np.percentile([x[v][0] for x in o], y)), 3) for y in (5, 50, 95)],
                    "money_gain_90": [round(float(np.percentile([x[v][2] for x in o], y))) for y in (5, 50, 95)]} for v in REDRAW} for p, o in got.items()}


def why():
    M = X._w()
    ent = X.N.load_entries("NQ_1.0")
    rows = X.run_set(M, ent, "TODAY")
    out = {"touched": {}}
    for lv in (1, 2):
        for (nme, a, z) in X.PER:
            rr = []
            for t, r in zip(ent, rows):
                if not a <= r["day"] <= z:
                    continue
                # touched: a limit at +lv R would have filled before today's exit (a 100% partial at that level)
                k, dr = M.pos[int(t["entry_t"])], int(t["dir"])
                E, R = t["entry"] * dr, float(t["risk_pts"])
                H, i = M.five[dr][1], k
                hit = False
                while M.t[i] < r["exit_t"] and i < M.end[k]:
                    last = M.t[i] + 300 >= r["exit_t"]
                    if H[i] >= E + lv * R and not (last and r["kind"] in ("STOP", "BE", "CUT", "TRAIL")):
                        hit = True
                        break
                    i += 1
                if hit:
                    rr.append(r["usd250"] / (r["q"] * R * 2))
            out["touched"][f"+{lv}R {nme}"] = {"n": len(rr), "left_alone_avg_R": round(float(np.mean(rr)), 2), "back_to_1.25pt_or_loss": round(float(np.mean([x < .15 for x in rr])), 2)}
    b = X.book(rows)
    s = np.sort([r["usd250"] for r in b])[::-1]
    n5 = len(s) // 20
    out["best5pct"] = {"trades": n5, "usd": round(float(s[:n5].sum())), "all_usd": round(float(s.sum())), "rest_usd": round(float(s[n5:].sum()))}
    return out


if __name__ == "__main__":
    what = sys.argv[1]
    r = {"draw": draw, "redraw": redraw, "why": why}[what]()
    json.dump(r, open(os.path.join(X.HERE, f"payout_{what}.json"), "w"), indent=1)
    print(json.dumps(r, indent=None if what != "why" else 1))
