"""hcmaster 2026-12-09 steps 3-4: the pre-registered changes (DESIGN.md, commit 4bef93a09) on the check periods + money. Paper only.

    python -X utf8 research/hcmaster-2026-12-09/run_test.py        -> results.json (+ printed tables)
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as M  # noqa: E402
from common import C  # noqa: E402
from kit import mc as MC  # noqa: E402
from kit import stats as KS  # noqa: E402

VARIANTS = {"base": (0, 0, 0), "C1 BE1": (1, 0, 0), "C2 QON": (0, 1, 0), "C3 SCL": (0, 0, 1), "HC2": (1, 1, 1)}
CHECKS = ("2025", "2026H1", "2026H2")
N_DSR = 25
ON_ATR, SCL, BE_R = 0.50, 2 / 3, 1.0


def flags_ok(s, d, atr, c2, c3):
    o, h, l, c = s["o"], s["h"], s["l"], s["c"]
    if c2:
        on = s["lv"].get("onh"), s["lv"].get("onl")
        if atr is None or on[0] is None or on[1] is None or (on[0] - on[1]) < ON_ATR * atr:
            return False
    if c3:
        fh, fl = float(h[:12].max()), float(l[:12].min())
        if fh <= fl:
            return False
        loc = (c[11] - fl) / (fh - fl) if d > 0 else (fh - c[11]) / (fh - fl)
        if loc < SCL:
            return False
    return True


def trade_v(s, v, base="HP", atr=None):
    c1, c2, c3 = VARIANTS[v]
    a = C.signal(base, s)
    if not a or not flags_ok(s, a["dir"], atr, c2, c3):
        return None
    return M.sim(s, 12, a["dir"], a["stop"], C.CAPS[base], be_r=BE_R if c1 else None, name=v)


def sim_from(s, d, risk, c1):
    """Placebo helper: enter at s's 10:30 open, side d, stop risk points away, the variant's exits."""
    if len(s["o"]) <= 12 or s["hm"][11] != 1025:
        return None
    e = float(s["o"][12])
    return M.sim(s, 12, d, e - d * risk, 1e9, be_r=BE_R if c1 else None)


def placebos(S, tr, v, n_dir=2000, n_day=500, seed=7):
    rng = np.random.default_rng(seed)
    by = {s["date"]: s for s in S}
    c1 = VARIANTS[v][0]
    act = sum(t["usd"] for t in tr)
    # direction: precompute both sides per trade
    both = []
    for t in tr:
        s = by[t["date"]]
        both.append((sim_from(s, 1, t["risk_pts"], c1)["usd"], sim_from(s, -1, t["risk_pts"], c1)["usd"]))
    both = np.array(both)
    pick = rng.integers(0, 2, (n_dir, len(tr)))
    null_dir = np.where(pick == 0, both[:, 0], both[:, 1]).sum(1)
    dates = np.array([np.datetime64(s["date"]) for s in S])
    null_day = []
    for _ in range(n_day):
        tot = 0.0
        for t in tr:
            d0 = np.datetime64(t["date"])
            cand = np.flatnonzero((np.abs((dates - d0).astype(int)) <= 20) & (dates != d0))
            s = S[int(rng.choice(cand))]
            x = sim_from(s, t["dir"], t["risk_pts"], c1)
            tot += x["usd"] if x else 0.0
        null_day.append(tot)
    null_day = np.array(null_day)
    return {"actual": round(act), "dir": {"p": round(float((1 + (null_dir >= act).sum()) / (n_dir + 1)), 4),
                                          "null_mean": round(float(null_dir.mean())), "n": n_dir},
            "day": {"p": round(float((1 + (null_day >= act).sum()) / (n_day + 1)), 4), "null_mean": round(float(null_day.mean())),
                    "n": n_day}}


def dsr(S, tr, lo, hi):
    u = {}
    for t in tr:
        u[t["date"]] = u.get(t["date"], 0.0) + t["usd"]
    x = [u.get(s["date"], 0.0) for s in S if lo <= s["date"] <= hi]
    return KS.deflated_sharpe(x, N_DSR)


def mc_runs(S, tr, qb):
    days = {}
    for nm, lo, hi in M.PERIODS:
        ss = [s["date"] for s in S if lo <= s["date"] <= hi]
        by = {}
        for t in tr:
            by.setdefault(t["date"], []).append((t["risk_pts"], t["usd"], qb))
        days[nm] = [by.get(d, []) for d in ss]
    return MC.run_periods(days, MC.RULES["builder_50k"], n=1000, seed=1, funded=False)


def main():
    S = M.bar_sessions()
    out = {"design": "DESIGN.md (commit 4bef93a09)", "sessions": len(S), "first": S[0]["date"], "last": S[-1]["date"], "bars": {}}
    trs = {}
    for v in VARIANTS:
        tr = [t for t in (trade_v(s, v, "HP", s["x"]["atr"]) for s in S) if t]
        trs[v] = tr
        out["bars"][v] = {"stats": M.period_stats(tr, S)}
    base = out["bars"]["base"]["stats"]
    for v in VARIANTS:
        if v == "base":
            continue
        st = out["bars"][v]["stats"]
        chk = {}
        for p in CHECKS:
            a, b = st[p], base[p]
            chk[p] = bool(a["n"] and (a["pf"] or 0) > (b["pf"] or 0) and (a["mean_R"] or -9) > (b["mean_R"] or -9) and a["net"] > 0)
        out["bars"][v]["beats_base"] = chk
        out["bars"][v]["survives"] = all(chk.values())
    for v in VARIANTS:
        out["bars"][v]["mc_live_size"] = mc_runs(S, trs[v], 40)
        out["bars"][v]["mc_1mnq"] = mc_runs(S, trs[v], 1)
        chk_tr = [t for t in trs[v] if t["date"] >= "2025-01-01"]
        out["bars"][v]["dsr_checks"] = dsr(S, trs[v], "2025-01-01", "2026-12-31")
        out["bars"][v]["dsr_all"] = dsr(S, trs[v], "2021-10-18", "2026-12-31")
        if v in ("base", "HC2"):
            out["bars"][v]["placebo_checks"] = placebos(S, chk_tr, v)
    out["bars"]["HC2"]["kit_survivor"] = bool(
        all(out["bars"]["HC2"]["stats"][p]["net"] > 0 and (out["bars"]["HC2"]["stats"][p]["pf"] or 0) >= KS.SURVIVE_PF for p, *_ in M.PERIODS)
        and out["bars"]["HC2"]["placebo_checks"]["dir"]["p"] < 0.05 and out["bars"]["HC2"]["placebo_checks"]["day"]["p"] < 0.05
        and (out["bars"]["HC2"]["dsr_checks"].get("dsr") or 0) >= 0.95)
    # the 44 real order-flow sessions: HC2 vs HC (direction only)
    atr = {s["date"]: s["x"]["atr"] for s in S}
    Sof = M.of_sessions()
    of = {}
    for nm, base_nm, v in (("HC", "HC", "base"), ("HC2", "HC", "HC2"), ("HP", "HP", "base"), ("HP2", "HP", "HC2")):
        tr = [t for t in (trade_v(s, v, base_nm, atr.get(s["date"])) for s in Sof) if t]
        of[nm] = M.stats(tr, len(Sof))
        of[nm]["trades"] = [{k: (round(t[k], 2) if isinstance(t[k], float) else t[k]) for k in ("date", "dir", "exit", "usd", "R")} for t in tr]
    out["of44"] = {"sessions": len(Sof), **of}
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=float)
    return out


def show(r):
    for v, x in r["bars"].items():
        print(f"== {v}  survives={x.get('survives')}  beats={x.get('beats_base')}")
        for p, st in x["stats"].items():
            m = x["mc_live_size"].get(p, {})
            print(f"  {p:7s} n{st['n']:4d} {st['tpw']}/wk PF {st['pf']} ${st['net']} ${st['per_month']}/mo DD {st['max_dd']} "
                  f"win {st['win']} R {st['mean_R']} | eval pass {m.get('pass_pct')}% fail {m.get('fail_pct')}% days {m.get('med_days')} "
                  f"| 1mnq pass {x['mc_1mnq'].get(p, {}).get('pass_pct')}%")
        print("  dsr checks", x["dsr_checks"].get("dsr"), "all", x["dsr_all"].get("dsr"), "placebo", x.get("placebo_checks"))
    print("kit survivor HC2:", r["bars"]["HC2"]["kit_survivor"])
    for k, st in r["of44"].items():
        if isinstance(st, dict):
            print("OF44", k, {a: b for a, b in st.items() if a != "trades"})


if __name__ == "__main__":
    show(main())
