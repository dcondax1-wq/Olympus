"""Empire sizing levers (2026-11-30). Design (pre-registered, committed first): research/empire/sizing/DESIGN.md.
PAPER RESEARCH ONLY. All four MFFU accounts stepped together on the SAME market path; fleet-level size rules.

    python -X utf8 research/empire/sizing/fleet_sizing.py [--n 1000]  -> research/empire/sizing/results.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "onebook"))
sys.path.insert(0, os.path.join(ROOT, "research", "alloc"))
import logging  # noqa: E402
logging.disable(logging.WARNING)
import book as BK  # noqa: E402

R, U, SOA, RL, SZ = BK.R, BK.U, BK.SOA, BK.RL, BK.SZ
ET = ZoneInfo("America/New_York")
U.SPAN["Y25"] = ("2025-01-01", "2025-12-31")
SPANS = ("H1", "H2", "Y25", "REF")
LEN = 126
ACCTS = {
    "Z50": {"plan": "mffu_builder_50k", "stage": "eval", "bal": -523.0, "room": 1309.0, "s": 31, "dtr": 16,
            "book": "B08 ATLAS x0.5 in the eval, full funded"},
    "Z25": {"plan": "mffu_builder_25k", "stage": "eval", "bal": 19.0, "room": 996.0, "s": 6, "dtr": 1,
            "book": "B08 ATLAS x0.5 in the eval, full funded"},
    "R25": {"plan": "mffu_rapid_eod_25k", "stage": "eval", "bal": -5.0, "room": 995.0, "s": 6, "dtr": 1,
            "book": "B03 LIT + ATLAS first-come"},
    "A25": {"plan": "mffu_builder_25k", "stage": "funded", "bal": 401.0, "room": 1000.0, "s": 9, "dtr": 6,
            "book": "B02 ATLAS only"},
}
VARS = ("V0", "A1", "A2", "B1", "B2", "C1", "D1")

# ------------------------------------------------------------------ the size hook (DESIGN "Size hook")
CTX = {"m_acc": 1.0, "t": None, "soft": 500.0, "var": "V0", "astate": None}
PV, COMM, TICK = 2.0, 1.90, 0.25
_lq, _fq, _qa = SZ.lit_qty, SZ.funded_qty, RL.q_add
A2REF, D1PICK = {}, {}
SIG = {}          # A2: rolling net R per strategy on the current path


def _mins(t):
    e = dt.datetime.fromtimestamp(t["entry_t"], ET)
    return e.hour * 60 + e.minute


def win_of(t):
    return "LDN" if _mins(t) < 9 * 60 + 30 else "NY"


def m_trade(t):
    v = CTX["var"]
    if t is None:
        return 1.0
    if v == "A2":
        h = SIG.get(t["strat"], [])
        if len(h) >= 20 and A2REF.get(t["strat"]):
            sd = float(np.std(h[-20:]))
            return float(min(1.0, max(0.5, A2REF[t["strat"]] / sd))) if sd > 0 else 1.0
        return 1.0
    if v == "D1":
        return 1.25 if D1PICK.get(t["strat"]) == win_of(t) else 1.0
    return 1.0


def scale(q, room, cum, risk):
    t = CTX["t"]
    m = CTX["m_acc"] * m_trade(t)
    if q <= 0 or abs(m - 1.0) < 1e-9:
        return q
    if m < 1.0:
        return max(1, int(math.floor(q * m + 1e-9)))
    q2 = int(math.floor(q * m + 1e-9))
    loss1 = (risk + TICK) * PV + COMM
    lim_room = int(math.floor((room - 0.01) / loss1)) if room > 0 else 0
    lim_day = int(math.floor((CTX["soft"] + min(0.0, cum)) / loss1))
    return max(q, min(q2, lim_room, lim_day)) if min(lim_room, lim_day) >= q else q


def lit_qty(m0, sig, sub, room=None, state=None, **k):
    res = _lq(m0, sig, sub, room=room, state=state, **k)
    q = scale(res["qty"], room or 0.0, (state or {}).get("cum", 0.0), sig["risk_pts"])
    if q != res["qty"]:
        res = dict(res)
        res["qty"] = min(q, k.get("max_micros") or q)
    return res


def funded_qty(t, st, c, acct=None):
    q = _fq(t, st, c, acct=acct)
    q2 = scale(q, st.get("room", 0.0), st.get("cum", 0.0), t["risk"])
    return min(q2, (acct or {}).get("max_micros") or q2)


def q_add(t, z, room, cum, maxq, dll):
    q = _qa(t, z, room, cum, maxq, dll)
    return min(scale(q, room, cum, t["risk"]), maxq)


SZ.lit_qty, SZ.funded_qty, RL.q_add = lit_qty, funded_qty, q_add


class Track(list):
    def __iter__(self):
        for t in list.__iter__(self):
            CTX["t"] = t
            yield t
        CTX["t"] = None


def tr(ts):
    return Track(ts)


# ------------------------------------------------------------------ pre-run picks (A2 sd_ref from H1, D1 windows)
def net_r(t):
    return (t["pts"] * PV - COMM) / ((t["risk"] + TICK) * PV + COMM)


def picks(S):
    BY = RL.mix_by(("LIT", "ATLAS"))
    day = {d: i for i, d in enumerate(S)}
    allt = [t for ts in BY for t in ts]
    h1 = [t for t in allt if "2026-01-01" <= t["day"] <= "2026-06-30"]
    for s in ("LIT", "ATLAS"):
        rs = [net_r(t) for t in sorted(h1, key=lambda x: x["entry_t"]) if t["strat"] == s]
        sds = [float(np.std(rs[i - 20:i])) for i in range(20, len(rs) + 1)]
        A2REF[s] = float(np.median(sds)) if sds else None
    per = {}
    for s in ("LIT", "ATLAS"):
        per[s] = {}
        for nm, lo, hi in (("2021-24", "2021-11-01", "2024-12-31"), ("H1", "2026-01-01", "2026-06-30")):
            per[s][nm] = {}
            for w in ("LDN", "NY"):
                rs = [net_r(t) for t in allt if t["strat"] == s and lo <= t["day"] <= hi and win_of(t) == w]
                per[s][nm][w] = {"n": len(rs), "r": round(float(np.mean(rs)), 3) if rs else None}
        best = [max(("LDN", "NY"), key=lambda w: per[s][nm][w]["r"] if per[s][nm][w]["r"] is not None else -9) for nm in ("2021-24", "H1")]
        D1PICK[s] = best[0] if best[0] == best[1] else None
    return {"A2_sd_ref": A2REF, "D1_by_window": per, "D1_pick": D1PICK, "n_days": len(day)}


# ------------------------------------------------------------------ the fleet run
def set_eval(e, a):
    e.bal = a["bal"]
    e.floor = a["bal"] - a["room"]
    e.peak = e.floor + e.E["mll"]
    e.s, e.dtr = a["s"], a["dtr"]
    return e


def set_funded(f, a):
    f.bal = a["bal"]
    f.floor = a["bal"] - a["room"]
    f.peak = max(f.bal, f.floor + f.R["mll"])
    f.cyc_start = 0.0
    f.cyc = [round(a["bal"] / max(1, a["dtr"]), 2)] * a["dtr"] if a["bal"] > 0 else []
    return f


SP = {}


def specs():
    for aid, A in ACCTS.items():
        sp = BK.build(A["plan"], A["book"])
        sp["soft"] = 1000.0 if "50k" in A["plan"] else 500.0
        SP[aid] = sp


def acct_m(var, aid, st, fleet):
    """account-level multiplier for this session."""
    if var == "A1":
        return 0.5 if fleet["cut"] else 1.0
    if var == "C1":
        return 0.5 if fleet["cool"] else 1.0
    if var == "B1" and st["e"] is not None:
        e = st["e"]
        return 0.5 if e.need() <= 0.2 * e.E["tgt"] else 1.0
    if var == "B2" and st["f"] is not None:
        f = st["f"]
        line = f.cap() if f.ask == "cap" else min(f.cap(), float(f.ask))
        return 0.5 if f.bal >= f.R["buffer"] + f.R.get("keep", 0.0) + line - 300.0 else 1.0
    return 1.0


def run_path(seq, var, ALLBY):
    CTX["var"] = var
    SIG.clear()
    st = {}
    for aid, A in ACCTS.items():
        sp = SP[aid]
        if A["stage"] == "eval":
            st[aid] = {"e": set_eval(sp["ev"](), A), "f": None, "wait": 0}
        else:
            st[aid] = {"e": None, "f": set_funded(sp["fund"](), A), "wait": 0}
        st[aid].update(cost=0.0, owner=0.0, lost=0, first_pay=None, first_eval=None, pass_s=None, evals=0)
    fleet = {"eq": 0.0, "hwm": 0.0, "cut": False, "cool": False}
    events = []          # (session, aid, kind) fails / losses
    daily = {aid: [] for aid in ACCTS}
    for k, si in enumerate(seq[:LEN]):
        reds = 0
        sess = 0.0
        for aid, A in ACCTS.items():
            sp, s = SP[aid], st[aid]
            BK.CFG.clear()
            BK.CFG.update(sp["knobs"])
            CTX["soft"] = sp["soft"]
            CTX["m_acc"] = acct_m(var, aid, s, fleet)
            pnl = 0.0
            if s["e"] is not None:
                r, c = s["e"].step(tr(sp["BYe"][si]))
                pnl = c or 0.0
                if r == "pass":
                    if s["first_eval"] is None:
                        s["first_eval"], s["pass_s"] = "pass", k + 1
                    s["e"], s["wait"] = None, R.GAP
                elif r in ("fail", "stuck"):
                    if r == "fail":
                        pnl = -abs(c or 0.0)
                    if s["first_eval"] is None:
                        s["first_eval"] = "fail"
                    events.append((k, aid, r))
                    s["e"] = sp["ev"]()
                    s["cost"] += sp["price"]
            elif s["f"] is None:
                s["wait"] -= 1
                if s["wait"] <= 0:
                    s["f"] = sp["fund"]()
            else:
                ev, x, c = s["f"].step(tr(sp["BYf"][si]))
                pnl = c or 0.0
                if ev in ("paid", "grad"):
                    s["owner"] += x
                    s["first_pay"] = s["first_pay"] or k + 1
                if ev in ("lost", "grad"):
                    if ev == "lost":
                        s["lost"] += 1
                        pnl = -abs(c or 0.0)
                        events.append((k, aid, "lost"))
                    s["f"] = None
                    s["e"] = sp["ev"]()
                    s["cost"] += sp["price"]
            daily[aid].append(pnl)
            sess += pnl
            reds += pnl < -1e-9
        CTX["m_acc"] = 1.0
        # fleet state for the NEXT session
        fleet["eq"] += sess
        fleet["hwm"] = max(fleet["hwm"], fleet["eq"])
        dd = fleet["hwm"] - fleet["eq"]
        if not fleet["cut"] and dd >= 1500.0:
            fleet["cut"] = True
        elif fleet["cut"] and dd <= 500.0:
            fleet["cut"] = False
        fleet["cool"] = reds >= 2
        # A2 signal history (every signal of the day, taken or not)
        for t in ALLBY[si]:
            SIG.setdefault(t["strat"], []).append(net_r(t))
    return st, events, daily


def summarize(res):
    out = {"acct": {}, "fleet": {}}
    n = len(res)
    for aid, A in ACCTS.items():
        rows = [r[0][aid] for r in res]
        net = np.array([x["owner"] - x["cost"] for x in rows])
        d = {"net": round(float(net.mean())), "owner": round(float(np.mean([x["owner"] for x in rows]))),
             "fees": round(float(np.mean([x["cost"] for x in rows]))), "lost": round(100.0 * np.mean([x["lost"] > 0 for x in rows]), 1),
             "paid": round(100.0 * np.mean([x["first_pay"] is not None for x in rows]), 1),
             "first_pay_med": float(np.median([x["first_pay"] or LEN + 1 for x in rows]))}
        if A["stage"] == "eval":
            d["pass"] = round(100.0 * np.mean([x["first_eval"] == "pass" for x in rows]), 1)
            d["fail"] = round(100.0 * np.mean([x["first_eval"] == "fail" for x in rows]), 1)
            ps = [x["pass_s"] for x in rows if x["pass_s"]]
            d["pass_med"] = float(np.median(ps)) if ps else None
        out["acct"][aid] = d
    tot = np.array([sum(r[0][a]["owner"] - r[0][a]["cost"] for a in ACCTS) for r in res])
    fp = [min([r[0][a]["first_pay"] for a in ACCTS if r[0][a]["first_pay"]] or [LEN + 1]) for r in res]
    same, near = 0, 0
    for r in res:
        ks = sorted(e[0] for e in r[1])
        from collections import Counter
        c = Counter(ks)
        same += any(v >= 2 for v in c.values())
        near += any(ks[i + 1] - ks[i] < 5 for i in range(len(ks) - 1))
    ev = [a for a in ACCTS if ACCTS[a]["stage"] == "eval"]
    out["fleet"] = {"net": round(float(tot.mean())), "p10": round(float(np.percentile(tot, 10))),
                    "p_neg": round(100.0 * float((tot < 0).mean()), 1), "first_pay_any_med": float(np.median(fp)),
                    "paid_any": round(100.0 * np.mean([x <= LEN for x in fp]), 1),
                    "pass_mean": round(float(np.mean([out["acct"][a]["pass"] for a in ev])), 1),
                    "fail_mean": round(float(np.mean([out["acct"][a]["fail"] for a in ev])), 1),
                    "same_day_2plus": round(100.0 * same / n, 1), "within5_2plus": round(100.0 * near / n, 1)}
    return out


def corr(res):
    keys = list(ACCTS)
    M = np.zeros((4, 4))
    cnt = 0
    for r in res[:300]:
        X = np.array([r[2][a] for a in keys])
        if np.all(X.std(axis=1) > 0):
            M += np.corrcoef(X)
            cnt += 1
    M /= max(1, cnt)
    return {f"{keys[i]}-{keys[j]}": round(float(M[i, j]), 2) for i in range(4) for j in range(i + 1, 4)}


def verdict(R0):
    v0 = R0["V0"]
    out = {}
    for v in VARS[1:]:
        ok, why = True, []
        for s in ("H1", "H2", "Y25"):
            a, b = R0[v][s]["fleet"], v0[s]["fleet"]
            if not (a["pass_mean"] >= b["pass_mean"] + 1.0):
                ok = False; why.append(f"{s} pass {a['pass_mean']} vs {b['pass_mean']}")
            if not (a["fail_mean"] <= b["fail_mean"]):
                ok = False; why.append(f"{s} fail {a['fail_mean']} vs {b['fail_mean']}")
            if not (a["first_pay_any_med"] <= b["first_pay_any_med"]):
                ok = False; why.append(f"{s} 1st pay {a['first_pay_any_med']} vs {b['first_pay_any_med']}")
            if not (a["net"] >= b["net"] - 100):
                ok = False; why.append(f"{s} net {a['net']} vs {b['net']}")
        if R0[v]["REF"]["fleet"]["net"] < v0["REF"]["fleet"]["net"] - 100:
            ok = False; why.append("REF net")
        out[v] = {"pass": ok, "why": why}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--vars", default=",".join(VARS))
    a = ap.parse_args(argv)
    t0 = time.time()
    S = SOA.data()["S"]
    pk = picks(S)
    print("PICKS", json.dumps(pk), flush=True)
    specs()
    ALLBY = RL.mix_by(("LIT", "ATLAS"))
    PF = {s: U.mc_paths(S, s, a.n, length=LEN, seed=23) for s in SPANS}
    out = {"n": a.n, "picks": pk, "accounts": ACCTS, "res": {}}
    for v in a.vars.split(","):
        out["res"][v] = {}
        for s in SPANS:
            res = [run_path(seq, v, ALLBY) for seq in PF[s]]
            out["res"][v][s] = summarize(res)
            if v == "V0":
                out.setdefault("corr_V0", {})[s] = corr(res)
            f = out["res"][v][s]["fleet"]
            print(f"{v} {s:4s} net ${f['net']:>6} p10 {f['p10']:>6} pass {f['pass_mean']:>5} fail {f['fail_mean']:>5} "
                  f"1stpay {f['first_pay_any_med']:>5} same2 {f['same_day_2plus']:>5} w5 {f['within5_2plus']:>5} "
                  f"[{time.time() - t0:.0f}s]", flush=True)
    if "V0" in out["res"] and len(out["res"]) == len(VARS):
        out["verdict"] = verdict(out["res"])
        print("VERDICT", json.dumps(out["verdict"]))
    json.dump(out, open(os.path.join(HERE, "results.json" if a.n >= 1000 else "results_smoke.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
