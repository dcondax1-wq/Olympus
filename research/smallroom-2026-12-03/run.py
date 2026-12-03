"""Small-room Builder 25K eval (pre-registered: DESIGN.md in this folder). RESEARCH ONLY: reads stored trades, writes
results.json here, changes nothing live. Uses tools/money/combo_account's parity-proven Eval / Funded (engine sizing called).
    python -X utf8 research/smallroom-2026-12-03/run.py [--n 2000]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "money")]
import combo_account as CA  # noqa: E402

ET = ZoneInfo("America/New_York")
SMALL = 500.0
SB_HOURS = (3, 10, 14)
VARS = ("V0", "V1", "V2", "V3", "V4")
WORD = {"V0": "today", "V1": "skip while small", "V2": "1 micro while small", "V3": "LIT only while small",
        "V4": "ATLAS half outside SB hours while small"}
CELL = {"acct": "b25", "sizing": "own", "rule": "first", "ticks": 0, "conflict": "first", "a_f": {"eval": 0.5, "funded": 1.0}}
PRICE = 63.0
_H = {}


def et_hour(t):
    k = t["et"]
    if k not in _H:
        _H[k] = dt.datetime.fromtimestamp(int(k), ET).hour
    return _H[k]


class SmallEval(CA.Eval):
    def __init__(self, var, bal, room, session=20, dtr=3):
        super().__init__(dict(CELL), "Z+A")
        self.var = var
        self.bal, self.peak = float(bal), float(bal)
        self.floor = float(bal) - float(room)
        self.lock = max(self.lock, self.floor)            # held: the floor never moves below / above until the pass
        self.s, self.dtr = int(session), int(dtr)
        self.small_trades = 0

    def size(self, t, room, cum, st):
        q = super().size(t, room, cum, st)
        if room >= SMALL or q <= 0 or self.var == "V0":
            if room < SMALL and q > 0:
                self.small_trades += 1
            return q
        v, s = self.var, t["s"]
        if v == "V1":
            return 0
        if v == "V2":
            q = 1
        elif v == "V3" and s == "A":
            return 0
        elif v == "V4" and s == "A" and et_hour(t) not in SB_HOURS:
            q = max(1, q // 2)
        self.small_trades += 1
        return q


def run_eval(var, paths, D, bal, room, h=60):
    out = []
    for seq in paths:
        e = SmallEval(var, bal, room)
        res, k_end = "open", h
        for k, si in enumerate(seq[:h]):
            ev, _ = e.step(D[si])
            if ev in ("pass", "fail", "stuck"):
                res, k_end = ev, k + 1
                break
        out.append((res, k_end, e.small_trades))
    return out


def funded_value(span, n):
    paths = CA.day_paths(span, n, length=CA.LEN, seed=CA.SEED_FUND)
    r = {**CELL, "funded": "Z+A"}
    R = CA.run_funded(r, paths)
    return float(np.mean([x[0] for x in R]))


def sign_p(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, m, run = [0.0] * len(ps), len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i]))
        adj[i] = run
    return adj


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args(argv)
    CA._patch_account_b()
    D = CA.combo_days("Z+A")
    starts = {"main": (882.0, 375.0), "room250": (882.0, 250.0), "room782": (882.0, 782.0)}
    out = {"design": "research/smallroom-2026-12-03/DESIGN.md", "n": a.n, "spans": {}}
    tests = []
    for span in CA.SPANS:
        V = funded_value(span, max(500, a.n // 2))
        paths = CA.day_paths(span, a.n, length=60, seed=CA.SEED_SLOT)
        sp = {"V_funded": round(V), "starts": {}}
        for sname, (bal, room) in starts.items():
            rows, raw = {}, {}
            for var in VARS:
                R = run_eval(var, paths, D, bal, room)
                raw[var] = R
                n = len(R)
                pas = [k for r, k, _ in R if r == "pass"]
                pp = sum(1 for r, _, _ in R if r == "pass") / n
                pf = sum(1 for r, _, _ in R if r == "fail") / n
                rows[var] = {"what": WORD[var], "p_pass": round(100 * pp, 1), "p_fail": round(100 * pf, 1),
                             "p_stuck": round(100 * sum(1 for r, _, _ in R if r == "stuck") / n, 1),
                             "p_open60": round(100 * sum(1 for r, _, _ in R if r == "open") / n, 1),
                             "p_pass10": round(100 * sum(1 for r, k, _ in R if r == "pass" and k <= 10) / n, 1),
                             "days_to_pass_med": float(np.median(pas)) if pas else None,
                             "ev_usd": round(pp * V - pf * PRICE),
                             "small_trades_per_path": round(float(np.mean([x[2] for x in R])), 2)}
            for var in ("V2", "V3", "V4"):
                b = sum(1 for x, y in zip(raw[var], raw["V0"]) if x[0] == "pass" and y[0] != "pass")
                c = sum(1 for x, y in zip(raw[var], raw["V0"]) if x[0] != "pass" and y[0] == "pass")
                rows[var]["vs_today"] = {"better": b, "worse": c, "p": sign_p(b, c)}
                if sname == "main":
                    tests.append((span, var))
            sp["starts"][sname] = rows
            print(span, sname, {k: (v["p_pass"], v["p_fail"], v["ev_usd"]) for k, v in rows.items()}, flush=True)
        out["spans"][span] = sp
    ps = [out["spans"][s]["starts"]["main"][v]["vs_today"]["p"] for s, v in tests]
    for (s, v), q in zip(tests, holm(ps)):
        out["spans"][s]["starts"]["main"][v]["vs_today"]["p_holm"] = round(q, 4)
    verdict = {}
    for v in ("V2", "V3", "V4"):
        m = [out["spans"][s]["starts"]["main"] for s in CA.SPANS]
        better = all(x[v]["p_pass"] > x["V0"]["p_pass"] and x[v]["p_fail"] <= x["V0"]["p_fail"] + 2.0 for x in m)
        sig = all(out["spans"][s]["starts"]["main"][v]["vs_today"]["p_holm"] < 0.05 and
                  out["spans"][s]["starts"]["main"][v]["p_pass"] > out["spans"][s]["starts"]["main"]["V0"]["p_pass"] for s in ("H1", "H2"))
        verdict[v] = "YES card" if better and sig else "NO"
    out["verdict"] = verdict
    print("verdict", verdict)
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
