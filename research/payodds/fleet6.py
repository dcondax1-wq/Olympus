"""B. Fleet stagger: do copies that take the same trades die together, and does splitting strategies / staggering size help?
PAPER RESEARCH ONLY. Today's 5 accounts from tonight's balances, held 6 months (126 sessions), no re-buys (so the fleet
variants are compared on the same accounts), every account on the SAME market path (1,000 paths of 5-session blocks per span:
2026 H1, 2026 H2 = Jul-Oct, 2021-25). Payouts to the owner after the split. ATLAS funded = today's live sizing (payoutmax PM,
first payout at the minimum, then $1,000, stop after payout 4); evals -> funded via the fleet engine (fleetplan / onebook /
rank, real fills, costs in, Builder closed after payout 4, Rapid funded keeps $500, daily).

    python -X utf8 research/payodds/fleet6.py [--n 1000]   -> research/payodds/fleet6.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import payoutmax as PMX  # noqa: E402
import week as W  # noqa: E402

np, PL, B, R = C.np, C.PL, C.B, C.R
OUT = os.path.join(C.HERE, "fleet6.json")
LEN, GAP = 126, R.GAP
LA = ("LIT", "ATLAS")
# size-staggered books (same signals, smaller size): knobs scale LIT eval / funded micros and the ATLAS lane
B.BOOKS["X LIT x0.75"] = (("LIT",), ("LIT",), {"lit_e": 0.75, "lit_f": 0.75}, None, {})
B.BOOKS["X LIT x0.5"] = (("LIT",), ("LIT",), {"lit_e": 0.5, "lit_f": 0.5}, None, {})
B.BOOKS["X LIT+ATLAS x0.5"] = (LA, LA, {"lit_e": 0.5, "lit_f": 0.5, "add_e": 0.5, "add_f": 0.5}, None, {})
B.BOOKS["X LIT+ATLAS x0.75"] = (LA, LA, {"lit_e": 0.75, "lit_f": 0.75, "add_e": 0.75, "add_f": 0.75}, None, {})
B.BOOKS["X LIT eval x0.75, LIT+ATLAS funded x0.75"] = (("LIT",), LA, {"lit_e": 0.75, "lit_f": 0.75, "add_f": 0.75}, None, {})

# "min1" knob: a scaled size never rounds a live trade down to 0 micros (half of 1 micro = still 1 micro)
_orig_scaled, _RL, _SZ = B._scaled, B.RL, B.SZ


def _scaled_min1(res, m):
    r = _orig_scaled(res, m)
    if B.CFG.get("min1") and res["qty"] > 0 and r["qty"] < 1:
        r = dict(r)
        r["qty"] = 1
    return r


def _fq_min1(*a, **k):
    q = B.funded_qty(*a, **k)
    if q <= 0 and B.CFG.get("min1") and B._funded_qty(*a, **k) > 0:
        return 1
    return q


def _qa_min1(t, z, room, cum, maxq, dll):
    q = B.q_add(t, z, room, cum, maxq, dll)
    if q <= 0 and B.CFG.get("min1") and B._q_add(t, z, room, cum, maxq, dll) > 0:
        return 1
    return q


B._scaled, _SZ.funded_qty, _RL.q_add = _scaled_min1, _fq_min1, _qa_min1
for _nm, _bk in list(B.BOOKS.items()):
    if _nm.startswith("X "):
        B.BOOKS[_nm + " min1"] = (_bk[0], _bk[1], {**_bk[2], "min1": True}, _bk[3], _bk[4])

B09, B01, B02, B03 = "B09 LIT eval, LIT + ATLAS once funded", "B01 LIT only", "B02 ATLAS only", "B03 LIT + ATLAS first-come"
ORDER = ("Zlarior 50K eval", "Zlarior 25K #2 eval", "Rapid EOD 25K #1", "Rapid EOD 25K #2")
FLEETS = {   # books for the 4 evals (ATLAS funded is the same live account in every fleet)
    "V0 today (everyone the same signals: LIT, LIT, LIT+ATLAS, LIT+ATLAS)": (B09, B01, B03, B03),
    "V1 split: 50K LIT, 25K #2 ATLAS, Rapid #1 LIT, Rapid #2 ATLAS": (B09, B02, B01, B02),
    "V2 split: Builders LIT, both Rapids ATLAS only": (B09, B01, B02, B02),
    "V3 stagger size: 25K #2 + Rapid #2 at half size": (B09, "X LIT x0.5", B03, "X LIT+ATLAS x0.5"),
    "V4 stagger size: every eval x0.75": ("X LIT eval x0.75, LIT+ATLAS funded x0.75", "X LIT x0.75", "X LIT+ATLAS x0.75", "X LIT+ATLAS x0.75"),
    "V3b = V3, never below 1 micro": (B09, "X LIT x0.5 min1", B03, "X LIT+ATLAS x0.5 min1"),
    "V4b = V4, never below 1 micro": ("X LIT eval x0.75, LIT+ATLAS funded x0.75 min1", "X LIT x0.75 min1", "X LIT+ATLAS x0.75 min1", "X LIT+ATLAS x0.75 min1"),
}


class Acc:
    def __init__(self, nm, key, sp, e):
        self.nm, self.key, self.sp, self.e, self.f, self.wait, self.paid, self.npay = nm, key, sp, e, None, 0, 0.0, 0
        self.dead, self.closed, self.passed = None, False, None


def start(fleet):
    out = []
    for nm, book in zip(ORDER, FLEETS[fleet]):
        key, _, bal, peak, floor, s, dtr, best = W.EVALS[nm]
        sp, e = C.eval_now(key, book, bal, peak, floor, s, dtr, best)
        out.append(Acc(nm, key, sp, e))
    return out


def run_path(seq, fleet, BYA):
    accts = start(fleet)
    at = PMX.PM(W.ACCT, W.POL)
    at_dead, at_paid, at_n, at_closed = None, 0.0, 0, False
    for k, si in enumerate(seq):
        if at_dead is None and not at_closed:
            ev, x = at.step(BYA[si])
            if ev in ("paid", "grad"):
                at_paid += x
                at_n += 1
                if at_n >= 4:
                    at_closed = True
            elif ev == "lost":
                at_dead = k
        for a in accts:
            if a.dead is not None or a.closed:
                continue
            B.CFG.clear()
            B.CFG.update(a.sp["knobs"])
            if a.e is not None:
                r, _ = a.e.step(a.sp["BYe"][si])
                if r == "pass":
                    a.e, a.wait, a.passed = None, GAP, k
                elif r in ("fail", "stuck"):
                    a.dead = k
                continue
            if a.f is None:
                a.wait -= 1
                if a.wait <= 0:
                    a.f = a.sp["fund"]()
                continue
            ev, x, _ = a.f.step(a.sp["BYf"][si])
            if ev in ("paid", "grad"):
                a.paid += x
                a.npay += 1
            if ev == "lost":
                a.dead = k
            elif ev == "grad":
                a.closed = True
        B.CFG.clear()
    deaths = [a.dead for a in accts if a.dead is not None] + ([at_dead] if at_dead is not None else [])
    weeks = {}
    for d in deaths:
        weeks[d // 5] = weeks.get(d // 5, 0) + 1
    w2 = max([0] + [sum(1 for d in deaths if d0 <= d < d0 + 5) for d0 in deaths])
    return {"paid": at_paid + sum(a.paid for a in accts), "npay": at_n + sum(a.npay for a in accts), "deaths": len(deaths),
            "same_week2": max(weeks.values(), default=0) >= 2, "same_week3": max(weeks.values(), default=0) >= 3,
            "win5_2": w2 >= 2, "same_day2": max([deaths.count(d) for d in deaths], default=0) >= 2,
            "passes": sum(1 for a in accts if a.passed is not None),
            "per": {a.nm: a.paid for a in accts}, "atlas_paid": at_paid}


def summ(rows):
    p = np.array([r["paid"] for r in rows])
    n = len(rows)
    return {"paid_mean": round(float(p.mean())), "paid_se": round(float(p.std(ddof=1) / np.sqrt(n)), 1),
            "paid_p10": round(float(np.percentile(p, 10))), "paid_p50": round(float(np.percentile(p, 50))),
            "payouts": round(float(np.mean([r["npay"] for r in rows])), 2),
            "deaths": round(float(np.mean([r["deaths"] for r in rows])), 2),
            "p_2dead_same_week": round(100.0 * np.mean([r["same_week2"] for r in rows]), 1),
            "p_2dead_within_5_sessions": round(100.0 * np.mean([r["win5_2"] for r in rows]), 1),
            "p_3dead_same_week": round(100.0 * np.mean([r["same_week3"] for r in rows]), 1),
            "p_2dead_same_day": round(100.0 * np.mean([r["same_day2"] for r in rows]), 1),
            "passes": round(float(np.mean([r["passes"] for r in rows])), 2),
            "per_account": {nm: round(float(np.mean([r["per"][nm] for r in rows]))) for nm in ORDER},
            "atlas_funded": round(float(np.mean([r["atlas_paid"] for r in rows])))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    a = ap.parse_args(argv)
    t0 = time.time()
    S = C.sessions()
    BYA = PMX.BL.by_mix(("ATLAS",))
    res = {"n": a.n, "sessions": LEN, "fleets": {f: list(b) for f, b in FLEETS.items()}, "rows": {}}
    for i, span in enumerate(("2026H1", "2026H2", "2021-25")):
        P = C.block_paths(S, span, a.n, LEN, seed=20261207 + i)
        base = None
        for fl in FLEETS:
            rows = [run_path(seq, fl, BYA) for seq in P]
            s = summ(rows)
            pv = np.array([r["paid"] for r in rows])
            if base is None:
                base = pv
            else:
                d = pv - base
                s["diff_vs_V0"] = round(float(d.mean()))
                s["diff_se"] = round(float(d.std(ddof=1) / np.sqrt(len(d))), 1)
            res["rows"].setdefault(fl, {})[span] = s
            print(f"{span:8s} {fl[:40]:40s} paid ${s['paid_mean']} p10 ${s['paid_p10']} pays {s['payouts']} dead {s['deaths']} "
                  f"2wk {s['p_2dead_same_week']}% 2in5 {s['p_2dead_within_5_sessions']}% [{time.time() - t0:.0f}s]", flush=True)
            json.dump(res, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
