"""ATLAS part of the context-edge test (DESIGN.md). PAPER RESEARCH ONLY; writes only next to this file.
    python -X utf8 research/edge-context-2026-12-02/run_atlas.py  -> atlas_results.json
Trades = the identity-checked live member replays of research/dol-targets-2026-12-01/atlas_run.py (EMA, MACD, S/R, 'live')."""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import pickle
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import atlas_run as AR  # noqa: E402  (chdir REPO)
import ctx as CX  # noqa: E402
import rules as RU  # noqa: E402

MEMBERS = AR.MEMBERS
SPN = {"H1": "Jan-Jun 2026", "H2": "Jul-Nov 2026", "2021-25": "2021-25"}


def usd_m(t, stress=False):
    m = float(t.get("m", 1.0))
    q = int(AR.USD * m / (t["risk"] * AR.PV))
    q = max(1, min(40, q)) if t["src"] == "EMA" else max(0, min(40, q))
    if q <= 0:
        return None
    cost = q * AR.ENTRY_X + q * t["mkt_share"] * AR.EXIT_X + (q * AR.STRESS if stress else 0.0)
    return AR.PV * (q * t["run_pts"] - cost) - q * AR.COMM


AR.usd500 = usd_m   # money() / daily500() look the name up at call time


def patch_q():
    from tools import atlas as A
    orig = A.q_variant

    def qv(t, st, V):
        q = orig(t, st, V)
        m = float(t.get("m", 1.0))
        if q > 0 and abs(m - 1.0) > 1e-9:
            q = min(40, max(1, int(q * m + 1e-9)))
            q = int(A.EAB.dll_guard({"qty": q, "reasons": []}, float(t["risk"]), A.spec()["rules"], st)["qty"])
        return q
    A.q_variant = qv


def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    from engine import lit
    d = AR.SE.load()
    E20e = AR.SM.ema(np.asarray(d["c"], float), 20)
    rows_e = AR.ema_rows()
    dS = AR.SR.data()
    E20s = AR.SM.ema(np.asarray(dS["c"], float), 20)
    T_live = AR.SR.run_key(AR.SR_KEY)
    M = lit.Market()
    X = AR.SM.Ctx(M, lit.bars_1m(M))
    C = AR.SM.md_cands(X, **AR.MD_CFG["gen"])
    E20m = AR.SM.ema(X.c, 20)
    TV = {"EMA": AR.ema_trades(rows_e, E20e, "live", []), "MD": AR.md_trades(X, C, "live", E20m, []),
          "SR": AR.sr_trades(T_live, E20s, "live", [])}
    lv_e = [AR.SE.simulate(row, AR.EMA_X, d) for row in rows_e]
    bad = sum(1 for t, b in zip(TV["EMA"], lv_e) if abs(t["run_pts"] - (b[0] * t["risk"] + AR.SE.CPTS)) > 1e-6)
    bad += sum(1 for t, (x, r) in zip(TV["SR"], T_live) if abs(t["run_pts"] - r[0]) > 1e-6)
    say(f"members {[len(v) for v in TV.values()]}, EMA/SR identity mismatches {bad}")
    from tools import runlib as rl
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = base_s + [x for x in d["days"] if x > base_s[-1] and dt.date.fromisoformat(str(x)).weekday() < 5]
    sess = [str(x) for x in sess]
    chk = [x for x in sess if x >= "2026-07-01" or x <= "2025-12-31"]
    ALL = sorted(sum((TV[m] for m in MEMBERS), []), key=lambda t: t["entry_t"])
    rows = []
    for t in ALL:
        f = CX.feats(t["entry_t"], int(t["dir"]), float(t["e"] if "e" in t else t["entry"]),
                     float(t["target"] if t.get("target") is not None else t["e"] + 3 * t["risk"] * t["dir"]), str(t["day"]))
        u = usd_m(t)
        rows.append({"day": str(t["day"]), "exit_day": dt.datetime.fromtimestamp(int(t["exit_t"]), CX.ET).strftime("%Y-%m-%d"),
                     "f": f, "x": CX.X(f) if f else None, "y": int(t["run_pts"] / t["risk"] > 0.25), "R": t["run_pts"] / t["risk"],
                     "src": t["src"], "usd": u})
    say(f"features for {len(rows)} trades")
    RU.dump_train("ATLAS", rows, {})
    P = RU.probs(rows)
    A = RU.actions(rows, P)
    res = {"meta": {"trades": len(ALL), "identity_mismatches": bad, "last": sess[-1]}, "calib": RU.calibration(rows, P),
           "money": {}, "stress": {}, "p": {}, "fired": {}, "acct25k": {}}
    res["money"]["live"] = AR.money(ALL, sess)
    res["stress"]["live"] = AR.money(ALL, sess, stress=True)
    d0 = AR.daily500(ALL, chk)
    books = {"live": {m: TV[m] for m in MEMBERS}}
    for k in RU.RULES:
        T2 = []
        fired = collections.Counter()
        for t, r, m in zip(ALL, rows, A[k]):
            if m != 1.0:
                sp = "H1" if "2026-01-01" <= r["day"] <= "2026-06-30" else "H2" if r["day"] >= "2026-07-01" else "2021-25"
                fired[f"{sp} x{m}"] += 1
            if m > 0:
                T2.append({**t, "m": m})
        res["fired"][k] = dict(fired)
        res["money"][k] = AR.money(T2, sess)
        res["stress"][k] = AR.money(T2, sess, stress=True)
        res["p"][k] = round(AR.perm_p(AR.daily500(T2, chk) - d0), 4)
        books[k] = {m: [t for t in T2 if t["src"] == m] for m in MEMBERS}
        v = res["money"][k]
        say(f"{k}: " + " | ".join(f"{s} {v[s]['trades']} tr {v[s]['tpw']}/wk PF {v[s]['pf']} ${v[s]['per_month']:,}/mo DD {v[s]['max_dd']:,}"
                                  for s in AR.SPANS) + f" p {res['p'][k]} {dict(fired)}")
    v = res["money"]["live"]
    say("live: " + " | ".join(f"{s} {v[s]['trades']} tr {v[s]['tpw']}/wk PF {v[s]['pf']} ${v[s]['per_month']:,}/mo DD {v[s]['max_dd']:,}"
                              for s in AR.SPANS))
    say(f"calib {res['calib']}")
    json.dump(res, open(os.path.join(HERE, "atlas_results.json"), "w"), indent=1, default=float)
    # ---- 25K combined path (2-week pass / fail)
    patch_q()
    LU = pickle.load(open(os.path.join(REPO, "research", "night-2026-11-30", "exits-atlas", "cache", "lit_units.pkl"), "rb"))["LIT"]
    UB = {}
    for k, bk in books.items():
        UB[k] = {}
        for m in MEMBERS:
            us = AR.units(bk[m], m)
            mm = {t["entry_t"]: float(t.get("m", 1.0)) for t in bk[m]}
            for u in us:
                u["m"] = mm.get(u["entry_t"], 1.0)
            UB[k][m] = us
    res["acct25k"] = AR.atlas25(UB, sess, LU)
    res["trades"] = [{"day": r["day"], "src": r["src"], "p": w["p"], "y": r["y"], "R": round(r["R"], 3),
                      **{k: A[k][i] for k in RU.RULES}} for i, (r, w) in enumerate(zip(rows, P))]
    res["meta"]["secs"] = round(time.time() - t0)
    json.dump(res, open(os.path.join(HERE, "atlas_results.json"), "w"), indent=1, default=float)
    say("-> atlas_results.json")


if __name__ == "__main__":
    main()
