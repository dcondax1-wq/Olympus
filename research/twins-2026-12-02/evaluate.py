"""Twins study, step 2: the honest walk-forward test of PLAN.md.   python -X utf8 research/twins-2026-12-02/evaluate.py
-> result.json. Every call uses only trades that exited before the signal (tools/hubs/twins.walk_forward)."""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from tools.hubs import twins as TW  # noqa: E402

SPANS = {"2021-25": ("2021-01-01", "2025-12-31"), "Jan-Jun 2026": ("2026-01-01", "2026-06-30"),
         "Jul-Nov 2026": ("2026-07-01", "2026-12-31")}
USD = 500.0


def rank(a):
    o = np.argsort(a, kind="stable"); r = np.empty(len(a)); r[o] = np.arange(len(a))
    # average ties
    _, inv, cnt = np.unique(a, return_inverse=True, return_counts=True)
    s = np.zeros(len(cnt)); np.add.at(s, inv, r); return (s / cnt)[inv]


def spearman(x, y):
    return float(np.corrcoef(rank(np.asarray(x)), rank(np.asarray(y)))[0, 1])


def perm_p(x, y, n=5000, seed=7):
    rng = np.random.default_rng(seed)
    obs = spearman(x, y); rx, ry = rank(np.asarray(x)), rank(np.asarray(y))
    c = sum(np.corrcoef(rx, rng.permutation(ry))[0, 1] >= obs for _ in range(n))
    return (c + 1) / (n + 1)


def months(rows):
    d0, d1 = rows[0]["day"], rows[-1]["day"]
    return max(1.0, (int(d1[:4]) - int(d0[:4])) * 12 + int(d1[5:7]) - int(d0[5:7]) + 1)


def span_stats(rows, allrows):
    x = np.array([r["er"] for r in rows]); y = np.array([r["R"] for r in rows])
    # tercile cuts from PAST predictions only (all earlier calls of this bot)
    tops, bots, mids = [], [], []
    for r in rows:
        past = [q["er"] for q in allrows if q["entry_t"] < r["entry_t"]]
        if len(past) < 30:
            mids.append(r); continue
        lo, hi = np.percentile(past, [100 / 3, 200 / 3])
        (tops if r["er"] >= hi else bots if r["er"] <= lo else mids).append(r)
    mo = months(rows)
    f = lambda L: {"n": len(L), "mean_r": round(float(np.mean([q["R"] for q in L])), 3) if L else None,  # noqa: E731
                   "usd_month": round(USD * sum(q["R"] for q in L) / mo, 0),
                   "win": round(float(np.mean([q["R"] > 0 for q in L])), 3) if L else None}
    pw = np.array([r["pwin"] for r in rows]); bw = np.array([r["base_win"] for r in rows]); won = (y > 0).astype(float)
    return {"n": len(rows), "months": mo, "spearman": round(spearman(x, y), 3), "p": round(perm_p(x, y), 4),
            "top": f(tops), "mid": f(mids), "bottom": f(bots), "all": f(rows),
            "brier_analog": round(float(np.mean((pw - won) ** 2)), 4), "brier_base": round(float(np.mean((bw - won) ** 2)), 4),
            "pwin_mean": round(float(pw.mean()), 3), "win_real": round(float(won.mean()), 3),
            "ptgt_spearman": round(spearman([r["ptgt"] for r in rows], y), 3)}


def holm(ps):
    keys = sorted(ps, key=ps.get); m = len(keys); out, run = {}, 0.0
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (m - i) * ps[k])); out[k] = round(run, 4)
    return out


def main():
    t0 = time.time()
    mem = TW.memory()
    res = {"made": "2026-12-02", "k": TW.K, "trades_with_features": len(mem), "bots": {}, "sensitivity": {}}
    ps = {}
    for bot in ("LIT", "ATLAS"):
        rows = TW.walk_forward(bot, mem=mem)
        res["bots"][bot] = {"calls": len(rows), "first": rows[0]["day"], "spans": {}}
        for sp, (a, b) in SPANS.items():
            R_ = [r for r in rows if a <= r["day"] <= b]
            st = span_stats(R_, rows); res["bots"][bot]["spans"][sp] = st; ps[f"{bot} {sp}"] = st["p"]
            print(f"[{time.time()-t0:4.0f}s] {bot} {sp}: n {st['n']} rho {st['spearman']} p {st['p']} top {st['top']} "
                  f"bot {st['bottom']} brier {st['brier_analog']} vs {st['brier_base']}", flush=True)
        if bot == "ATLAS":
            for m in TW.MEMBERS:
                R_ = [r for r in rows if r["member"] == m]
                res["bots"][bot][f"member_{m}"] = {"n": len(R_), "spearman": round(spearman([r["er"] for r in R_], [r["R"] for r in R_]), 3)}
        for k in (15, 50):
            rk = TW.walk_forward(bot, k=k, mem=mem)
            res["sensitivity"][f"{bot} k{k}"] = {sp: round(spearman([r["er"] for r in rk if a <= r["day"] <= b],
                                                                   [r["R"] for r in rk if a <= r["day"] <= b]), 3)
                                                 for sp, (a, b) in SPANS.items()}
        res["bots"][bot]["calls_tail"] = [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in rows[-40:]]
    res["holm"] = holm(ps)
    verdict = {}
    for bot in ("LIT", "ATLAS"):
        S = res["bots"][bot]["spans"]
        allpos = all(S[s]["spearman"] > 0 for s in SPANS)
        sig = sum(res["holm"][f"{bot} {s}"] < 0.05 for s in SPANS)
        verdict[bot] = "RANKS" if allpos and sig >= 2 else "DOES NOT RANK"
    res["verdict"] = verdict
    print(res["holm"], verdict, res["sensitivity"])
    json.dump(res, open(os.path.join(HERE, "result.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
