"""Shuffle control for the size tilts (added after the first run, before any decision; see RESULT.md). PAPER RESEARCH ONLY.
Any x1.25 on a profitable strategy adds $ by itself, so: shuffle each variant's multipliers among the trades of the same
span (same counts), N times, and count how often a RANDOM tilt does as well as the real one.
    python -X utf8 research/lit-improve-2026-12-03/placebo.py [N] -> placebo.json"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run as RN  # noqa: E402
import pandas as pd  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
TEST = ("V1_DRAW+", "V3_ATLAS", "V4_VWAP")


def score(U0, m, LR):
    U = [dict(u, m=x) for u, x in zip(U0, m) if x > 0]
    _, _, s = LR.summary(U)
    return (s["lit"]["H1"]["per_month"], s["lit"]["H2"]["per_month"], s["lit"]["2021-25"]["per_month"],
            s["eval"]["H1"]["p10"], s["eval"]["H2"]["p10"])


def main():
    t0 = time.time()
    LR = RN.LR
    RN._patch_eval()
    U0 = LR.units(None)
    ATL = json.load(open(os.path.join(HERE, "atlas_entries.json")))
    v = pd.read_csv(os.path.join(RN.REPO, "data", "VIX_1d.csv"))
    F = RN.feats(U0, RN._bars(), ATL["entries"], dict(zip(v["date"].astype(str), v["close"].astype(float))))
    M = RN.mults(F)
    base = score(U0, [1.0] * len(U0), LR)
    sp = np.array([RN.sp_of(u["day"]) for u in U0])
    rng = np.random.default_rng(11)
    out = {"N": N, "base": base, "variants": {}}
    for k in TEST:
        real = score(U0, M[k], LR)
        m = np.array(M[k], float)
        sims = []
        for _ in range(N):
            mm = m.copy()
            for s in ("H1", "H2", "2021-25"):
                ix = np.flatnonzero(sp == s)
                mm[ix] = rng.permutation(mm[ix])
            sims.append(score(U0, mm.tolist(), LR))
        S = np.array(sims)
        both_money = (S[:, 0] > base[0]) & (S[:, 1] > base[1])
        rule = both_money & (S[:, 3] >= base[3]) & (S[:, 4] >= base[4]) & (S[:, 2] >= base[2] - 100)
        out["variants"][k] = {
            "real": real,
            "random_passes_money_pct": round(100 * both_money.mean(), 1),
            "random_passes_rule_pct": round(100 * rule.mean(), 1),
            "p_h1": round(float((S[:, 0] >= real[0]).mean()), 3), "p_h2": round(float((S[:, 1] >= real[1]).mean()), 3),
            "p_both": round(float(((S[:, 0] >= real[0]) & (S[:, 1] >= real[1])).mean()), 3),
            "p_eval_h1": round(float((S[:, 3] >= real[3]).mean()), 3), "p_eval_h2": round(float((S[:, 4] >= real[4]).mean()), 3),
            "sim_median": [round(float(x), 1) for x in np.median(S, axis=0)]}
        print(k, out["variants"][k], round(time.time() - t0), "s", flush=True)
        json.dump(out, open(os.path.join(HERE, "placebo.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
