"""LIT improvement candidates V1-V5 (DESIGN.md next to this file, pre-registered 7874c5317). PAPER RESEARCH ONLY:
reads the repo, writes only results.json here. Never touches live config.
    python -X utf8 research/lit-improve-2026-12-03/atlas_dump.py   (once) -> atlas_entries.json
    python -X utf8 research/lit-improve-2026-12-03/run.py          -> results.json
Base = research/dol-targets-2026-12-01/lit_run.py (live LIT replay, identity-checked, costs in)."""
from __future__ import annotations

import bisect
import collections
import datetime as dt
import inspect
import json
import math
import os
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import lit_run as LR  # noqa: E402  (chdir REPO, loads the live LIT market)

sys.path.insert(0, os.path.join(REPO, "research", "dol-engine-2026-12-01"))
import hyb as HY  # noqa: E402

from tools import lit_adv_manage as A  # noqa: E402

ET = ZoneInfo("America/New_York")
VARS = ("V1_DRAW+", "V2_DRAW0", "V3_ATLAS", "V4_VWAP", "V5_SPENT")
DESC = {"V1_DRAW+": "x1.25 when a clear target-side pool (1.5R..target) has learned hit prob >= 0.35",
        "V2_DRAW0": "skip when no target-side pool (1R..target) has learned hit prob >= 0.15",
        "V3_ATLAS": "ATLAS entered same side in prior 120 min x1.25 / only opposite x0.75",
        "V4_VWAP": "long below / short above session VWAP x1.25, other side x0.75",
        "V5_SPENT": "session range >= VIX-implied daily move -> x0.5"}


# ---------------------------------------------------------------- eval path honours the size multiplier m
def _patch_eval():
    src = inspect.getsource(A.run_eval)
    old = '["qty"] if m0 else 0\n'
    assert old in src
    new = old + '            q = (max(1, int(q * float(t.get("m", 1.0)) + 1e-9)) if q > 0 and float(t.get("m", 1.0)) > 0 else 0) ' \
                'if abs(float(t.get("m", 1.0)) - 1.0) > 1e-9 else q\n'
    src = src.replace(old, new)
    ns = A.__dict__
    exec(compile(src, A.__file__, "exec"), ns)   # rebinds A.run_eval in its own module namespace


# ---------------------------------------------------------------- data
def _bars():
    b = pd.read_csv(os.path.join(REPO, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time")
    return {k: b[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume")} | {"t": b["time"].to_numpy(np.int64)}


def sess_open(day):
    d = dt.date.fromisoformat(day) - dt.timedelta(days=1)
    if dt.date.fromisoformat(day).weekday() == 0:
        d = dt.date.fromisoformat(day) - dt.timedelta(days=1)   # Sunday 18:00
    return int(dt.datetime(d.year, d.month, d.day, 18, 0, tzinfo=ET).timestamp())


def feats(U, B, ATL, VIX):
    tc = B["t"] + 300
    tp = (B["high"] + B["low"] + B["close"]) / 3.0
    at_t = np.array([a["entry_t"] for a in ATL])
    vd = sorted(VIX)
    out = []
    for u in U:
        T, d, px, risk = int(u["entry_t"]), int(u["dir"]), float(u["entry_px"]), float(u["risk"])
        tR = float(u["tR"])
        f = {}
        # V1 / V2 learned draws (map from 5m bars closed <= T, walk-forward monthly model)
        pools = HY.entry_pools(T, px, d, risk)
        if not pools or all(q is None for _, q, _ in pools):
            f["draw_plus"] = f["draw_none"] = None
        else:
            f["draw_plus"] = any(1.5 <= r <= tR and q is not None and q >= 0.35 and p.get("clear") for r, q, p in pools)
            f["draw_none"] = not any(1.0 <= r <= tR and q is not None and q >= 0.15 for r, q, p in pools)
            f["best_q"] = max((q for r, q, p in pools if q is not None and 1.0 <= r <= tR), default=0.0)
        # V3 ATLAS entries in [T-120min, T), same session
        so = sess_open(u["day"])
        lo = max(T - 7200, so)
        i0, i1 = np.searchsorted(at_t, lo, "left"), np.searchsorted(at_t, T, "left")
        ds = {ATL[i]["dir"] for i in range(i0, i1)}
        f["atlas"] = 1 if ds == {d} else -1 if ds == {-d} else 0
        # V4 / V5 session bars closed before the fill
        a, z = np.searchsorted(tc, so + 300, "left"), np.searchsorted(tc, T, "right")
        if z - a >= 3:
            v = B["volume"][a:z]
            vw = float((tp[a:z] * v).sum() / v.sum()) if v.sum() > 0 else None
            f["vwap_side"] = None if vw is None else (1 if d * (vw - px) > 0 else -1)   # +1 = buying below / selling above
            rng = float(B["high"][a:z].max() - B["low"][a:z].min())
            pc = float(B["close"][a - 1]) if a > 0 else px
            k = bisect.bisect_left(vd, u["day"]) - 1
            vx = VIX[vd[k]] if k >= 0 else None
            mv = pc * vx / 100.0 / math.sqrt(252.0) if vx else None
            f["spent"] = None if not mv else rng / mv
        else:
            f["vwap_side"] = f["spent"] = None
        out.append(f)
    return out


def mults(F):
    M = {k: [] for k in VARS}
    for f in F:
        M["V1_DRAW+"].append(1.25 if f.get("draw_plus") else 1.0)
        M["V2_DRAW0"].append(0.0 if f.get("draw_none") else 1.0)
        M["V3_ATLAS"].append(1.25 if f["atlas"] == 1 else 0.75 if f["atlas"] == -1 else 1.0)
        M["V4_VWAP"].append(1.0 if f["vwap_side"] is None else 1.25 if f["vwap_side"] == 1 else 0.75)
        M["V5_SPENT"].append(0.5 if (f["spent"] is not None and f["spent"] >= 1.0) else 1.0)
    return M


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


def sp_of(day):
    return "H1" if "2026-01-01" <= day <= "2026-06-30" else "H2" if day >= "2026-07-01" else "2021-25"


def verdict(s, b):
    L, Lb, E, Eb, S, Sb = s["lit"], b["lit"], s["eval"], b["eval"], s["stress"], b["stress"]
    why = []
    for sp in ("H1", "H2"):
        if L[sp]["per_month"] <= Lb[sp]["per_month"]:
            why.append(f"$/mo {sp} not better")
        if E[sp]["p10"] < Eb[sp]["p10"]:
            why.append(f"2-wk pass {sp} lower")
        if E[sp]["f10"] > Eb[sp]["f10"]:
            why.append(f"2-wk fail {sp} higher")
        if not 2.0 <= L[sp]["tpw"] <= 4.0:
            why.append(f"trades/wk {sp} {L[sp]['tpw']}")
        if S[sp]["per_month"] <= Sb[sp]["per_month"]:
            why.append(f"stress {sp} not better")
    if L["2021-25"]["per_month"] < Lb["2021-25"]["per_month"] - 100:
        why.append("2021-25 worse by > $100/mo")
    return ("PASS" if not why else "FAIL"), why


def main():
    t0 = time.time()
    _patch_eval()
    U0 = LR.units(None)
    T = LR.E.ctx()["T"]
    bad = sum(1 for t, u in zip(T, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    print(f"identity: {len(U0)} trades, {bad} differ", flush=True)
    ATL = json.load(open(os.path.join(HERE, "atlas_entries.json")))
    B = _bars()
    v = pd.read_csv(os.path.join(REPO, "data", "VIX_1d.csv"))
    VIX = dict(zip(v["date"].astype(str), v["close"].astype(float)))
    F = feats(U0, B, ATL["entries"], VIX)
    print("features", round(time.time() - t0), "s", flush=True)
    M = mults(F)
    L0, _, base = LR.summary(U0)
    chk = [d for d in LR._ALL if d >= "2026-07-01" or d <= "2025-12-31"]
    d0 = LR.daily(L0, chk)
    res = {"meta": {"run": dt.datetime.now().isoformat(timespec="seconds"), "trades": len(U0), "identity_mismatches": bad,
                    "atlas_identity_mismatches": ATL["identity_mismatches"], "first": U0[0]["day"], "last": U0[-1]["day"],
                    "eval_cfg": A.CFG, "design": "DESIGN.md (commit 7874c5317)"},
           "baseline": base, "variants": {}, "desc": DESC}
    ps = {}
    for k in VARS:
        U = [dict(u, m=m) for u, m in zip(U0, M[k]) if m > 0]
        L, _, s = LR.summary(U)
        s["p"] = ps[k] = round(perm_p(LR.daily(L, chk) - d0), 4)
        fired = collections.Counter(f"{sp_of(u['day'])} x{m}" for u, m in zip(U0, M[k]) if m != 1.0)
        s["fired"] = dict(fired)
        # what the fired trades made at x1 (live), per span
        fx = collections.defaultdict(float)
        for l, m in zip(L0, M[k]):
            if m != 1.0:
                fx[sp_of(l["day"])] += l["pnl"]
        s["fired_live_usd"] = {sp: round(x) for sp, x in fx.items()}
        res["variants"][k] = s
        print(k, {sp: (s["lit"][sp]["per_month"], s["lit"][sp]["pf"], s["lit"][sp]["tpw"], s["lit"][sp]["dd"]) for sp in s["lit"]},
              {sp: (s["eval"][sp]["p10"], s["eval"][sp]["f10"], s["eval"][sp]["pass_med"]) for sp in s["eval"]}, "p", s["p"],
              dict(fired), flush=True)
    H = holm(ps)
    for k in VARS:
        s = res["variants"][k]
        s["holm"] = H[k]
        s["verdict"], s["why"] = verdict(s, base)
    res["baseline_print"] = {sp: (base["lit"][sp]["per_month"], base["lit"][sp]["pf"], base["lit"][sp]["tpw"]) for sp in base["lit"]}
    res["feature_counts"] = {
        "draw_model_missing": sum(1 for f in F if f.get("draw_plus") is None),
        "atlas": dict(collections.Counter(f"{sp_of(u['day'])} {f['atlas']}" for u, f in zip(U0, F))),
        "vwap": dict(collections.Counter(f"{sp_of(u['day'])} {f['vwap_side']}" for u, f in zip(U0, F))),
        "spent_ge1": dict(collections.Counter(sp_of(u['day']) for u, f in zip(U0, F) if (f['spent'] or 0) >= 1.0))}
    # R by bucket (costed) per span - learning, not a test
    UC = LR.costed(U0)
    def bucket(name, key):
        o = collections.defaultdict(list)
        for u, f in zip(UC, F):
            o[f"{sp_of(u['day'])} {key(f)}"].append(u["pts"] / u["risk"])
        return {b: {"n": len(x), "avgR": round(float(np.mean(x)), 3)} for b, x in sorted(o.items())}
    res["buckets"] = {"draw_plus": bucket("draw_plus", lambda f: f.get("draw_plus")),
                      "draw_none": bucket("draw_none", lambda f: f.get("draw_none")),
                      "atlas": bucket("atlas", lambda f: f["atlas"]),
                      "vwap_side": bucket("vwap", lambda f: f["vwap_side"]),
                      "spent>=1": bucket("spent", lambda f: None if f["spent"] is None else f["spent"] >= 1.0)}
    res["meta"]["secs"] = round(time.time() - t0)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    print("baseline", res["baseline_print"], {sp: (base["eval"][sp]["p10"], base["eval"][sp]["f10"]) for sp in base["eval"]})
    print("holm", H, {k: res["variants"][k]["verdict"] for k in VARS})
    print("-> results.json", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
