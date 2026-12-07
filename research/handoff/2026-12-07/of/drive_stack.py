"""POSEIDON drive-stack research run (night-of 2026-12-07). The rule, costs and verdict live in engine/of_drivestack.py (one source:
the PC's nightly run, the cloud's tools/of_oos_night.py and this report use the same code). This adds the comparison books,
fixed-target rows, a random-gate permutation test and the LIT / ATLAS overlap. Paper research only.

    python -X utf8 research/handoff/2026-12-07/of/drive_stack.py --days data/pc_days \
        --lit-atlas research/handoff/2026-12-07/of/lit_atlas_sep_nov.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
from engine import of_drivestack as D  # noqa: E402


def perm_p(S, k, n=5000, seed=7) -> float:
    """One-sided: a random gate with the same pass count among the Drive-T sessions earns >= the real gate's net $."""
    rng = np.random.default_rng(seed)
    base = [s for s in S if D.is_drive(s)]
    usd = np.array([(D.trade(s, k) or {}).get("usd", 0.0) for s in base])
    flag = np.array([D.gated(s) for s in base])
    if flag.sum() == 0 or (~flag).sum() == 0:
        return 1.0
    real = usd[flag].sum()
    null = np.array([usd[rng.permutation(flag)].sum() for _ in range(n)])
    return float((np.sum(null >= real) + 1) / (n + 1))


def overlap(trades: list, lit_atlas: list) -> dict:
    if not lit_atlas:
        return {}
    la = {}
    for z in lit_atlas:
        la.setdefault(z["day"], []).append(z)
    mine = {t["date"]: t for t in trades}
    both = sorted(set(mine) & set(la))
    days = sorted(set(mine) | set(la))
    a = pd.Series([mine[d]["R"] if d in mine else 0.0 for d in days]).rank().values
    b = pd.Series([sum(z["r"] for z in la.get(d, [])) for d in days]).rank().values
    rho = float(np.corrcoef(a, b)[0, 1]) if len(days) > 3 else None
    return dict(lane_days=len(mine), lit_atlas_days=len(la), both_days=len(both),
                same_dir=sum(1 for d in both for z in la[d] if z["dir"] == mine[d]["dir"]),
                opposite_dir=sum(1 for d in both for z in la[d] if z["dir"] != mine[d]["dir"]),
                rho_daily_R=round(rho, 2) if rho is not None and rho == rho else None,
                lane_R_on_shared_days=round(sum(mine[d]["R"] for d in both), 2),
                lit_atlas_R_on_shared_days=round(sum(sum(z["r"] for z in la[d]) for d in both), 2))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default=os.path.join(ROOT, "data", "pc_days"))
    ap.add_argument("--daily", default=os.path.join(ROOT, "data", "NQ_1d.csv"))
    ap.add_argument("--lit-atlas", default=None)
    ap.add_argument("--out", default=os.path.join(HERE, "drive_stack_result.json"))
    a = ap.parse_args(argv)
    r = D.run(a.days, a.daily)
    if r.get("error"):
        print(r["error"])
        return 1
    S = r.pop("_S")
    n = len(S)
    books = {"POSEIDON drive-stack (walk-forward target)": r["all"], "Drive-T, no flow gate (wf)": r["ungated"],
             "Drive-T, flow AGAINST the drive (wf)": r["against"],
             "flow gate, no 0.15 ATR drive filter (wf)": D.stats(D.book(S, lambda s: s["dir"] != 0 and s["nstack"] > 0), n)}
    for k in D.TARGETS:
        books[f"drive-stack, fixed {('%gR' % k) if k else 'no target (15:55 out)'}"] = D.stats(D.book(S, D.gated, k), n)
    books["drive-stack, 0.6 ATR stop, no target"] = D.stats(D.book(S, D.gated, 0, "atr"), n)
    books["Drive-T as tested 12-04 (0.6 ATR stop, no target, no gate)"] = D.stats(D.book(S, D.is_drive, 0, "atr"), n)
    wf = D.book(S)
    u = sorted(t["usd"] for t in wf)
    h = sorted(s["date"] for s in S)[n // 2]
    out = {k: v for k, v in r.items() if k != "trades"}
    out.update(books=books,
               without_best_1=round(sum(u[:-1])), without_best_2=round(sum(u[:-2])),
               perm_p_vs_random_gate={("%gR" % k) if k else "none": round(perm_p(S, k), 4) for k in D.TARGETS},
               halves={"split": h, "first": D.stats([t for t in wf if t["date"] < h], n // 2),
                       "second": D.stats([t for t in wf if t["date"] >= h], n - n // 2)},
               with_lit_atlas=overlap(wf, json.load(open(a.lit_atlas, encoding="utf-8"))["trades"] if a.lit_atlas else []),
               trades=r["trades"],
               sessions_table=[{k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items() if k not in ("o", "h", "l", "c")}
                               for s in S])
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=str)
    print(json.dumps({k: v for k, v in out.items() if k not in ("trades", "sessions_table")}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
