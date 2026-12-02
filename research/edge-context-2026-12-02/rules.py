"""The 6 pre-registered rules per bot (DESIGN.md) + walk-forward probabilities, calibration and the permutation p.
PAPER RESEARCH ONLY."""
from __future__ import annotations

import collections
import time

import numpy as np

import ctx as CX

RULES = ("Q1", "Q2", "B1", "B2", "R1", "R2")
DESC = {"Q1": "skip P(win) bottom 25%", "Q2": "x0.5 bottom 25% / x1.25 top 25%", "B1": "skip bias -2 (both against)",
        "B2": "x0.5 bias <= -1 / x1.25 bias +2", "R1": "skip room < target", "R2": "x0.5 room < target"}
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-01-01", "2025-12-31")}


def probs(rows):
    idx = [i for i, r in enumerate(rows) if r["x"] is not None]
    sub = [rows[i] for i in idx]
    wf = CX.walk_forward(sub)
    out = [{"p": None, "lo": None, "hi": None}] * len(rows)
    out = list(out)
    for i, w in zip(idx, wf):
        out[i] = w
    return out


def actions(rows, P):
    """-> {rule: [m per trade]} with m = 0 (skip), 0.5, 1, 1.25."""
    A = {k: [] for k in RULES}
    for r, w in zip(rows, P):
        f = r["f"]
        p = w["p"]
        A["Q1"].append(0.0 if p is not None and p < w["lo"] else 1.0)
        A["Q2"].append(1.0 if p is None else 0.5 if p < w["lo"] else 1.25 if p > w["hi"] else 1.0)
        if f is None:
            for k in ("B1", "B2", "R1", "R2"):
                A[k].append(1.0)
            continue
        A["B1"].append(0.0 if f["bias"] <= -2 else 1.0)
        A["B2"].append(0.5 if f["bias"] <= -1 else 1.25 if f["bias"] >= 2 else 1.0)
        tight = f["room_pts"] < f["tdist"]
        A["R1"].append(0.0 if tight else 1.0)
        A["R2"].append(0.5 if tight else 1.0)
    return A


def calibration(rows, P):
    """OOS: AUC, Brier vs base-rate Brier (base = training win rate proxy = running mean), tercile hit rates."""
    out = {}
    for sp, (a, b) in {"2022-25": ("2022-01-01", "2025-12-31"), "2026": ("2026-01-01", "2026-12-31"),
                       "all": ("2021-01-01", "2026-12-31")}.items():
        pr = [(w["p"], r["y"]) for r, w in zip(rows, P) if w["p"] is not None and a <= r["day"] <= b]
        if len(pr) < 20:
            continue
        p = np.array([x[0] for x in pr])
        y = np.array([x[1] for x in pr])
        # naive baseline: the win rate of all earlier trades (walk-forward)
        ys = [r["y"] for r in rows if r["x"] is not None]
        base = []
        cum, n = 0, 0
        days = [r["day"] for r in rows if r["x"] is not None]
        bmap = {}
        for d_, y_ in zip(days, ys):
            bmap.setdefault(d_, cum / n if n else 0.25)
            cum += y_
            n += 1
        base = np.array([bmap[r["day"]] for r, w in zip(rows, P) if w["p"] is not None and a <= r["day"] <= b])
        q = np.quantile(p, [1 / 3, 2 / 3])
        terc = []
        for lo, hi, nm in ((-1, q[0], "low"), (q[0], q[1], "mid"), (q[1], 2, "high")):
            mk = (p > lo) & (p <= hi)
            terc.append({"t": nm, "n": int(mk.sum()), "pred": round(float(p[mk].mean()), 3) if mk.any() else None,
                         "hit": round(float(y[mk].mean()), 3) if mk.any() else None})
        out[sp] = {"n": len(y), "auc": round(CX.auc(p, y) or 0, 3), "brier": round(float(((p - y) ** 2).mean()), 4),
                   "brier_base": round(float(((base - y) ** 2).mean()), 4), "win": round(float(y.mean()), 3), "terciles": terc}
    return out


def perm_p(diff, n=10000, seed=7):
    diff = np.asarray(diff, float)
    diff = diff[np.abs(diff) > 0.5]
    if not len(diff):
        return 1.0
    rng = np.random.default_rng(seed)
    sg = rng.choice([-1.0, 1.0], size=(n, len(diff)))
    return float(((sg * diff).mean(axis=1) >= diff.mean()).sum() + 1) / (n + 1)


def holm(ps):
    ks = sorted(ps, key=lambda k: ps[k])
    m, run, out = len(ks), 0.0, {}
    for i, k in enumerate(ks):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = round(run, 4)
    return out


def apply_m(U, ms):
    out = []
    for u, m in zip(U, ms):
        if m <= 0:
            continue
        x = dict(u)
        x["m"] = m
        out.append(x)
    return out


def score_bot(bot, U0, rows, LR, t0):
    """LIT: lit_size money, stress, 50K eval path, p over Jul-Nov + 2021-25 daily $."""
    P = probs(rows)
    A = actions(rows, P)
    L0, _, base = LR.summary(U0)
    chk = [d for d in LR._ALL if d >= "2026-07-01" or d <= "2025-12-31"]
    d0 = LR.daily(L0, chk)
    res = {"baseline": base, "calib": calibration(rows, P), "variants": {}, "fired": {}}
    for k in RULES:
        U = apply_m(U0, A[k])
        L, _, s = LR.summary(U)
        s["p"] = round(perm_p(LR.daily(L, chk) - d0), 4)
        fired = collections.Counter()
        for r, m in zip(rows, A[k]):
            sp = "H1" if "2026-01-01" <= r["day"] <= "2026-06-30" else "H2" if r["day"] >= "2026-07-01" else "2021-25"
            if m != 1.0:
                fired[f"{sp} x{m}"] += 1
        s["fired"] = dict(fired)
        res["variants"][k] = s
        print(bot, k, {sp: (s["lit"][sp]["per_month"], s["lit"][sp]["pf"], s["lit"][sp]["tpw"]) for sp in s["lit"]},
              {sp: (s["eval"][sp]["net"], s["eval"][sp]["p10"], s["eval"][sp]["f10"]) for sp in s["eval"]}, "p", s["p"],
              dict(fired), f"{time.time() - t0:.0f}s" if False else "", flush=True)
    print("baseline", {sp: (base["lit"][sp]["per_month"], base["lit"][sp]["pf"], base["lit"][sp]["tpw"]) for sp in base["lit"]},
          {sp: (base["eval"][sp]["net"], base["eval"][sp]["p10"], base["eval"][sp]["f10"]) for sp in base["eval"]})
    print("calib", res["calib"])
    res["trades"] = [{"day": r["day"], "p": w["p"], "y": r["y"], "R": round(r["R"], 3), **{k: A[k][i] for k in RULES},
                      "bias": r["f"]["bias"] if r["f"] else None, "room": round(r["f"]["room"], 3) if r["f"] else None}
                     for i, (r, w) in enumerate(zip(rows, P))]
    return res


def dump_train(bot, rows, extra):
    """Compact training set for tools/hubs/build_edge.py (no ids: day, facts, outcome)."""
    import json as _j
    import os as _o
    keep = [{"d": r["day"], "xd": r["exit_day"], "x": [round(float(v), 4) for v in r["x"]], "y": r["y"],
             "mod": r["f"]["mod"], "td": round(r["f"]["tdist"], 2)} for r in rows if r["x"] is not None]
    _j.dump({"bot": bot, "names": CX.NAMES, "rows": keep, **extra},
            open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), f"train_{bot.lower()}.json"), "w"), separators=(",", ":"))
