"""ATLAS part of the filters-levels lane (DESIGN.md, committed before this ran). PAPER RESEARCH ONLY; writes next to this file.
    python -X utf8 research/wave1211/filters-levels/atlas_levels.py  -> atlas_raw.json, atlas_features.csv.gz
Trades = identity-checked live member replays (research/dol-targets-2026-12-01/atlas_run.py), $500 a trade.
Costs: bt = engine/costs.py backtest (+11 ticks entry, +9 on market/stop exits); meas = +4.9 ticks entry (AEGIS item 4)."""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import pickle
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "research", "edge-context-2026-12-02"))
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import atlas_run as AR  # noqa: E402  (chdir REPO)
import run_atlas as RA  # noqa: E402  (edge-context: m-aware usd + q patch for the 25K path)

import evalsim as EV  # noqa: E402
import levels as L  # noqa: E402

MEMBERS = AR.MEMBERS
SKIPS = ("V01", "V02", "V03", "V04", "V05", "V06", "V07", "V09", "V12")
SPN = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-01-01", "2025-12-31")}
MEAS_X = 4.9 * AR.TICK


def usd(t, cost="bt"):
    m = float(t.get("m", 1.0))
    q = t.get("q")
    if q is None:
        q = int(AR.USD / (t["risk"] * AR.PV))
        q = max(1, min(40, q)) if t["src"] == "EMA" else max(0, min(40, q))
    if q <= 0:
        return None
    if abs(m - 1.0) > 1e-9:
        q = max(1, int(q * m + 1e-9))
    ex = MEAS_X if cost == "meas" else AR.ENTRY_X
    st = AR.STRESS if cost == "stress" else 0.0
    return AR.PV * (q * t["run_pts"] - q * (ex + st) - q * t["mkt_share"] * AR.EXIT_X) - q * AR.COMM


def money(T, sess, cost="bt"):
    out = {}
    for nm, (a, b) in SPN.items():
        S = [x for x in sess if a <= x <= b]
        tt = [(t, usd(t, cost)) for t in T if a <= t["day"] <= b]
        tt = [(t, u) for t, u in tt if u is not None]
        p = np.array([u for _, u in tt]) if tt else np.zeros(0)
        byd = collections.defaultdict(float)
        for t, u in tt:
            byd[t["day"]] += u
        eq = np.cumsum([byd.get(x, 0.0) for x in S])
        dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
        gl = -p[p < 0].sum()
        out[nm] = {"n": len(tt), "tpw": round(len(tt) / (len(S) / 5), 2), "win": round(100.0 * float((p > 0).mean()), 1) if len(p) else None,
                   "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
                   "per_month": round(float(p.sum()) / (len(S) / 21)), "dd": round(dd)}
    return out


def daily(T, days, cost="bt"):
    b = collections.defaultdict(float)
    for t in T:
        u = usd(t, cost)
        if u is not None:
            b[t["day"]] += u
    return np.array([b.get(x, 0.0) for x in days])


def evals(T, sess, cost):
    tr = [(t["day"], u / AR.USD) for t in T for u in [usd(t, cost)] if u is not None]
    return {sp: {ac: EV.run(tr, sess, SPN[sp], ac) for ac in EV.ACCTS} for sp in SPN}


def pack(T, sess):
    return {"bt": money(T, sess, "bt"), "meas": money(T, sess, "meas"), "stress": money(T, sess, "stress"),
            "by_member": {m: money([t for t in T if t["src"] == m], sess, "bt") for m in MEMBERS},
            "eval_bt": evals(T, sess, "bt"), "eval_meas": evals(T, sess, "meas")}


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
    Cd = AR.SM.md_cands(X, **AR.MD_CFG["gen"])
    E20m = AR.SM.ema(X.c, 20)

    def build(rn):
        return {"EMA": AR.ema_trades(rows_e, E20e, rn, []), "MD": AR.md_trades(X, Cd, rn, E20m, []),
                "SR": AR.sr_trades(T_live, E20s, rn, [])}
    TV = build("live")
    lv_e = [AR.SE.simulate(row, AR.EMA_X, d) for row in rows_e]
    bad = sum(1 for t, b in zip(TV["EMA"], lv_e) if abs(t["run_pts"] - (b[0] * t["risk"] + AR.SE.CPTS)) > 1e-6)
    bad += sum(1 for t, (x, r) in zip(TV["SR"], T_live) if abs(t["run_pts"] - r[0]) > 1e-6)
    assert bad == 0, bad
    from tools import runlib as rl
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = base_s + [x for x in d["days"] if x > base_s[-1] and dt.date.fromisoformat(str(x)).weekday() < 5]
    sess = [str(x) for x in sess]
    chk = [x for x in sess if x >= "2026-07-01" or x <= "2025-12-31"]
    ALL = sorted(sum((TV[m] for m in MEMBERS), []), key=lambda t: t["entry_t"])
    say(f"members {[len(v) for v in TV.values()]}, identity mismatches {bad}, last session {sess[-1]}")
    CX = [L.ctx(int(t["entry_t"]), float(t["entry"]), int(t["dir"]), float(t["risk"]), stop=float(t["stop"])) for t in ALL]
    say("level contexts")
    feats = []
    for t, cx in zip(ALL, CX):
        u = usd(t)
        row = {"id": f"ATLAS-{t['src']}-{t['entry_t']}", "strat": "ATLAS", "member": t["src"],
               "entry_t": pd.Timestamp(int(t["entry_t"]), unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"),
               "side": int(t["dir"]), "R": round(t["run_pts"] / t["risk"], 3), "usd": round(u, 2) if u is not None else None,
               "exit_kind": t["exit_kind"]}
        row.update(cx["feat"] if cx else {})
        if cx:
            row.update({f"lvl_{v}": L.decide(cx, v) for v in SKIPS + ("V08",)})
        feats.append(row)
    pd.DataFrame(feats).to_csv(os.path.join(HERE, "atlas_features.csv.gz"), index=False, compression="gzip")
    res = {"meta": {"trades": len(ALL), "identity_mismatches": bad, "last": sess[-1],
                    "run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")},
           "base": pack(ALL, sess), "var": {}}
    d0 = {c: daily(ALL, chk, c) for c in ("bt", "meas")}
    books = {"live": {m: TV[m] for m in MEMBERS}}
    ps = {}
    for v in SKIPS + ("V08",):
        T2, fired = [], collections.Counter()
        for t, cx in zip(ALL, CX):
            m = L.decide(cx, v)
            if m != 1.0:
                sp = next((k for k, (a, b) in SPN.items() if a <= t["day"] <= b), "?")
                fired[f"{sp} {t['src']}"] += 1
            if m > 0:
                T2.append({**t, "m": m})
        r = pack(T2, sess)
        r["fired"] = dict(fired)
        r["p_bt"] = round(AR.perm_p(daily(T2, chk, "bt") - d0["bt"]), 4)
        r["p_meas"] = round(AR.perm_p(daily(T2, chk, "meas") - d0["meas"]), 4)
        ps[v] = max(r["p_bt"], r["p_meas"])
        res["var"][v] = r
        books[v] = {m: [t for t in T2 if t["src"] == m] for m in MEMBERS}
        say(f"{v} bt " + json.dumps({k: (x['n'], x['pf'], x['net']) for k, x in r['bt'].items()}) +
            f" meas H2 {r['meas']['H2']['net']} p {r['p_bt']}/{r['p_meas']}")
    for v in ("V10", "V11"):
        ncut = [0]

        def dp(T, price, dr, risk, tl_r, rn, _v=v, _n=ncut):
            cx = L.ctx(int(T), float(price), int(dr), float(risk))
            new = L.target_cut(cx, _v, risk, tl_r * risk)
            if new is None:
                return tl_r, None, {"fb": True, "kind": None}
            _n[0] += 1
            return new / risk, None, {"fb": False, "kind": "cut"}
        AR.dol_pick = dp
        TVv = build(v)
        T2 = sorted(sum((TVv[m] for m in MEMBERS), []), key=lambda t: t["entry_t"])
        r = pack(T2, sess)
        r["cut_trades"] = ncut[0]
        r["p_bt"] = round(AR.perm_p(daily(T2, chk, "bt") - d0["bt"]), 4)
        r["p_meas"] = round(AR.perm_p(daily(T2, chk, "meas") - d0["meas"]), 4)
        ps[v] = max(r["p_bt"], r["p_meas"])
        res["var"][v] = r
        books[v] = {m: TVv[m] for m in MEMBERS}
        say(f"{v} bt " + json.dumps({k: (x['n'], x['pf'], x['net']) for k, x in r['bt'].items()}) +
            f" meas H2 {r['meas']['H2']['net']} p {r['p_bt']}/{r['p_meas']} cut {ncut[0]}")
    res["raw_p"] = ps
    json.dump(res, open(os.path.join(HERE, "atlas_raw.json"), "w"), indent=1, default=float)
    # 25K combined ATLAS eval path (harness, backtest cost) for base + every variant
    RA.patch_q()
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
    json.dump(res, open(os.path.join(HERE, "atlas_raw.json"), "w"), indent=1, default=float)
    say("-> atlas_raw.json")


if __name__ == "__main__":
    main()
