"""ATLAS improve 2026-12-03 (DESIGN.md next to this file). PAPER RESEARCH ONLY; writes only results.json here.
    python -X utf8 research/atlas-improve-2026-12-03/run.py
Engine = research/edge-context-2026-12-02/run_atlas.py (identity-checked live member replays, $500, real ATLAS costs)."""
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
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "research", "edge-context-2026-12-02"))
import run_atlas as RA  # noqa: E402  (patches AR.usd500 to honour t["m"])

AR, CX = RA.AR, RA.CX
MEMBERS = AR.MEMBERS
RULES = ("D1", "D2", "W1", "R1", "X1", "X1b")
PRE = ("D1", "D2", "W1", "R1", "X1")  # Holm family; X1b = POST-HOC (X1 at 1.0 ATR never fires: max move 0.97 ATR)


def er_table():
    """10-day efficiency ratio per date (uses closes strictly before that date) + tertile cuts on 2021-2025."""
    D = CX._load()
    c = D["day"]["close"].to_numpy(float)
    dates = D["dates"]
    er = {}
    for i in range(11, len(c)):
        w = c[i - 11:i]  # 11 closes before day i
        den = np.abs(np.diff(w)).sum()
        er[str(dates[i])] = float(abs(w[-1] - w[0]) / den) if den > 0 else 0.0
    hist = [v for k, v in er.items() if "2021-01-01" <= k <= "2025-12-31"]
    return er, float(np.quantile(hist, 1 / 3)), float(np.quantile(hist, 2 / 3))


def session_hilo(entry_t, day, entry_px):
    D = CX._load()
    t = D["t"]
    a = int(np.searchsorted(t, CX.sess_open(day)))
    k = int(np.searchsorted(t, int(entry_t) - 300, side="right"))
    if k <= a:
        return float(entry_px), float(entry_px), float(entry_px)
    return float(D["h"][a:k].max()), float(D["l"][a:k].min()), float(D["o"][a])


def multipliers(ALL):
    er, lo3, hi3 = er_table()
    out = {k: [] for k in RULES}
    week_closed = []  # (exit_t, iso week, usd)
    for t in ALL:
        week_closed.append((int(t["exit_t"]), dt.date.fromisoformat(t["day"]).isocalendar()[:2], RA.usd_m({**t, "m": 1.0}) or 0.0))
    info = collections.Counter()
    for t in ALL:
        day, dr = str(t["day"]), int(t["dir"])
        e = float(t["e"] if "e" in t else t["entry"])
        r = CX.daily_prior(day)
        hi, lo, op = session_hilo(t["entry_t"], day, e)
        if r is None:
            for k in RULES:
                out[k].append(1.0)
            continue
        pdh, pdl, atr = float(r["high"]), float(r["low"]), float(r["atr14"])
        taken = (hi > pdh) if dr > 0 else (lo < pdl)
        opp = (lo < pdl) if dr > 0 else (hi > pdh)
        out["D1"].append(0.0 if taken else 1.0)
        out["D2"].append(1.25 if opp else 1.0)
        wk = dt.date.fromisoformat(day).isocalendar()[:2]
        closed = sum(u for x, w, u in week_closed if w == wk and x <= int(t["entry_t"]))
        out["W1"].append(0.5 if closed <= -1000.0 else 1.0)
        v = er.get(day)
        m = 1.0
        if v is not None and t["src"] != "MD":
            if v >= hi3:
                m = 1.25 if t["src"] == "EMA" else 0.75
            elif v <= lo3:
                m = 0.75 if t["src"] == "EMA" else 1.25
        out["R1"].append(m)
        out["X1"].append(0.0 if (e - op) * dr > 1.0 * atr else 1.0)
        out["X1b"].append(0.0 if (e - op) * dr > 0.5 * atr else 1.0)
        info["taken"] += taken
        info["opp"] += opp
    return out, {"er_cuts": [round(lo3, 3), round(hi3, 3)], **dict(info)}


def holm(ps):
    order = sorted(ps, key=ps.get)
    out, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, ps[k] * (len(order) - i)))
        out[k] = round(run, 4)
    return out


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
    say(f"members {[len(v) for v in TV.values()]}, identity mismatches {bad}")
    from tools import runlib as rl
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = base_s + [x for x in d["days"] if x > base_s[-1] and dt.date.fromisoformat(str(x)).weekday() < 5]
    sess = [str(x) for x in sess]
    chk = [x for x in sess if x >= "2026-07-01" or x <= "2025-12-31"]
    ALL = sorted(sum((TV[m] for m in MEMBERS), []), key=lambda t: t["entry_t"])
    MULT, info = multipliers(ALL)
    say(f"multipliers ready {info}")
    res = {"meta": {"trades": len(ALL), "identity_mismatches": bad, "last": sess[-1], **info},
           "money": {"live": AR.money(ALL, sess)}, "stress": {"live": AR.money(ALL, sess, stress=True)},
           "p": {}, "fired": {}, "acct25k": {}}
    d0 = AR.daily500(ALL, chk)
    books = {"live": {m: TV[m] for m in MEMBERS}}
    for k in RULES:
        T2, fired = [], collections.Counter()
        for t, m in zip(ALL, MULT[k]):
            if m != 1.0:
                sp = "H1" if "2026-01-01" <= t["day"] <= "2026-06-30" else "H2" if t["day"] >= "2026-07-01" else "2021-25"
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
    res["holm"] = holm({k: res["p"][k] for k in PRE})
    res["holm"]["X1b"] = min(1.0, res["p"]["X1b"] * 6)  # post-hoc: Bonferroni over 6, and never a PASS on its own
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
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
    # verdict
    L, LA = res["money"]["live"], res["acct25k"]["live"]
    res["verdict"] = {}
    for k in RULES:
        V, VA = res["money"][k], res["acct25k"][k]
        why = []
        for s in AR.SPANS:
            if V[s]["per_month"] <= L[s]["per_month"]:
                why.append(f"$/mo {s} {V[s]['per_month']:,} <= {L[s]['per_month']:,}")
            if V[s]["max_dd"] < 1.1 * L[s]["max_dd"]:
                why.append(f"DD {s} {V[s]['max_dd']:,} vs {L[s]['max_dd']:,}")
        for s in ("Jan-Jun 2026", "Jul-Nov 2026"):
            if V[s]["tpw"] > L[s]["tpw"] + 0.01 and V[s]["tpw"] > 4.0:
                why.append(f"tpw {s} {V[s]['tpw']}")
            if V[s]["tpw"] < 2.0:
                why.append(f"tpw {s} {V[s]['tpw']} < 2")
            if (VA[s]["p10"] or 0) < (LA[s]["p10"] or 0):
                why.append(f"25K 2-wk pass {s} {VA[s]['p10']} < {LA[s]['p10']}")
            if (VA[s]["fund_paid_share_3m"] or 0) < (LA[s]["fund_paid_share_3m"] or 0):
                why.append(f"funded paid {s} {VA[s]['fund_paid_share_3m']} < {LA[s]['fund_paid_share_3m']}")
        if k not in PRE:
            why.append("post-hoc (needs a fresh pre-registered re-test)")
        if res["holm"][k] >= 0.05:
            why.append(f"Holm p {res['holm'][k]}")
        res["verdict"][k] = {"pass": not why, "why": why}
        say(f"{k}: {'PASS' if not why else 'FAIL'} {why}")
    res["meta"]["secs"] = round(time.time() - t0)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    say("-> results.json")


if __name__ == "__main__":
    main()
