"""WAVE 1211 lane eval-speed: eval sizing plans x strategies x MFFU accounts (paper research only).
Pre-registered: DESIGN.md (commit 38a585d0). Same trades as the 12-07 kit MC (research/kit/golden), only sizes change.

    python -X utf8 research/wave1211/eval-speed/evalspeed.py [--n 2000]   -> results.json next to this file (~10 min, 4 cores)
Nothing here sizes, arms or edits a live account.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research"))
from kit import mc  # noqa: E402
from kit.stats import block_indices  # noqa: E402

PV, COMM = 2.0, 1.9
SEED, H_EVAL, H_PIPE, GAP = 11, 60, 126, 5
SPLITS = {"2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-04"), "2021-25": ("2021-10-01", "2025-12-31")}

ACCTS = {
    # eval: target, mll, daily soft, cap micros, first fee, rebuy fee | funded: f_room, f_max, buffer, first_extra, first_req,
    # max_req, min_since, split, rapid?
    "B50": dict(target=3000, mll=2000, daily=1000, cap=40, fee1=91.80, fee=91.80, f_room=0.6, f_max=1500, buffer=2100,
                first_extra=500, first_req=500, max_req=2000, min_since=500, split=0.8, rapid=False),
    "B25": dict(target=1500, mll=1000, daily=600, cap=20, fee1=63.0, fee=43.0, f_room=0.4, f_max=1e9, buffer=1100,
                first_extra=250, first_req=250, max_req=1000, min_since=250, split=0.8, rapid=False),
    "R25": dict(target=1500, mll=1000, daily=500, cap=20, fee1=97.20, fee=97.20, f_room=0.4, f_max=1e9, buffer=1100,
                cushion=500, req_min=500, min_since=250, split=0.9, rapid=True, day_cap=0.30 * 1500 * 0.95),
}
COMBOS = {"LIT-50K": (["lit"], "B50"), "LIT-25K": (["lit"], "B25"), "ATLAS-25K": (["atlas"], "B25"),
          "ATLAS-50K": (["atlas"], "B50"), "STACK-50K": (["lit", "atlas"], "B50"), "STACK-25K": (["lit", "atlas"], "B25"),
          "LIT-R25": (["lit"], "R25"), "ATLAS-R25": (["atlas"], "R25"), "STACK-R25": (["lit", "atlas"], "R25")}
REQ = {c: (["2026H1", "2026H2"] if c.startswith("LIT") else ["2026H1", "2026H2", "2021-25"]) for c in COMBOS}
FIXED = {"B50": (400, 800), "B25": (200, 400), "R25": (200, 400)}
PLANS = ["E0", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9", "E10"]
RF = {"E0": 0.4, "E1": 0.25, "E2": 0.55, "E3": 0.7, "E4": 0.9, "E9": 0.4, "E10": 0.7}


# ------------------------------------------------------------------ inputs
def load():
    t, s = mc.load_golden_inputs()
    t = t.copy()
    t["day"] = pd.to_datetime(t["day"])
    t["su"] = t.risk_pts * PV + COMM
    t["R"] = t.usd_1mnq / t.su
    h1 = t[(t.day >= "2026-01-01") & (t.day <= "2026-06-30")]
    medw = {b: float(h1[(h1.bot == b) & (h1.R > 0.3)].R.median()) for b in ("lit", "atlas")}   # PICK split only
    return t, s, medw


def day_lists(t, s, bots, a, z, medw, extra=None):
    sess = [d for d in s if pd.Timestamp(a) <= d <= pd.Timestamp(z)]
    pos = {d: i for i, d in enumerate(sess)}
    out = [[] for _ in sess]
    for b in bots:
        for r in t[t.bot == b].itertuples():
            i = pos.get(r.day)
            if i is not None:
                out[i].append((float(r.su), float(r.usd_1mnq), int(r.qty_base), medw[b]))
    return out


def stream(t, s, bots, a, z):
    x = t[(t.bot.isin(bots)) & (t.day >= a) & (t.day <= z)].sort_values("day", kind="stable")
    sess = [d for d in s if pd.Timestamp(a) <= d <= pd.Timestamp(z)]
    weeks = len(sess) / 5.0
    g = x.usd_1mnq
    eq = g.cumsum()
    dd = float((eq.cummax().clip(lower=0) - eq).max()) if len(eq) else 0.0
    return {"trades": int(len(x)), "trades_week": round(len(x) / weeks, 2), "win_pct": round(100 * float((x.R > 0.05).mean()), 1),
            "pf": round(float(g[g > 0].sum() / max(1e-9, -g[g < 0].sum())), 2), "net_1mnq": round(float(g.sum())),
            "usd_month_1mnq": round(float(g.sum()) / (len(sess) / 21.0)), "max_dd_1mnq": round(dd),
            "net_base": round(float((x.usd_1mnq * x.qty_base).sum())),
            "usd_month_base": round(float((x.usd_1mnq * x.qty_base).sum()) / (len(sess) / 21.0))}


# ------------------------------------------------------------------ eval
class Eval:
    def __init__(self, A, plan):
        self.A, self.p = A, plan
        self.bal = self.peak = self.best = 0.0
        self.k = self.days_traded = 0
        self.mult = 1.0                       # E7 anti-martingale state

    def rf(self):
        p = self.p
        if p == "E7":
            return min(0.8, 0.3 * self.mult)
        if p == "E8":
            return 0.7 if self.k < 10 else 0.4
        return RF.get(p)

    def step(self, trades):
        A, p = self.A, self.p
        floor = min(self.peak - A["mll"], 100.0)
        dp, traded = 0.0, False
        for su, u1, qb, mw in trades:
            room = self.bal + dp - floor
            if room < 100:
                break
            if A["rapid"]:
                need = A["day_cap"] - dp
                if dp >= A["day_cap"]:
                    break
            else:
                need = A["target"] - (self.bal + dp)
                if need <= 0:
                    break
            if p in ("E5", "E6"):
                risk = FIXED[self._acc][0 if p == "E5" else 1]
            else:
                risk = self.rf() * room
            q = min(A["cap"], int(risk / su), int((A["daily"] + dp) / su), int((room - 1) / su))
            if p == "E0":
                q = min(q, qb)
            tg = mw * su
            if tg > 0 and q * tg >= need:
                q = min(q, math.ceil(need / tg - 1e-9))
            if q < 1:
                continue
            dp += q * u1
            traded = True
            if p == "E7":
                self.mult = min(self.mult * 2, 0.8 / 0.3) if u1 > 0 else 1.0
            if dp <= -A["daily"]:
                break
        self.k += 1
        self.bal += dp
        self.days_traded += traded
        if traded:
            self.best = max(self.best, dp)
        if self.bal <= floor:
            return "fail"
        self.peak = max(self.peak, self.bal)
        floor = min(self.peak - A["mll"], 100.0)
        if self.bal >= A["target"]:
            if not A["rapid"] or (self.best <= 0.30 * self.bal and self.days_traded >= 4):
                return "pass"
        room = self.bal - floor
        if room < 100:
            return "stuck"
        if p in ("E9", "E10") and room < 0.4 * A["mll"]:
            return "reset"
        return None


# ------------------------------------------------------------------ funded
class Funded:
    def __init__(self, A):
        self.A = A
        self.bal = self.peak = 0.0
        self.k = self.npay = 0
        self.cyc_pnl = self.cyc_best = 0.0
        self.cyc_days = 0
        self.since = 0.0
        self.last_k = -9
        self.first_k = None

    def step(self, trades):
        A = self.A
        floor = min(self.peak - A["mll"], 100.0)
        dp, traded = 0.0, False
        for su, u1, qb, mw in trades:
            room = self.bal + dp - floor
            if room < 100:
                break
            q = min(A["cap"], qb, int(A["f_room"] * room / su), int(A["f_max"] / su), int((A["daily"] + dp) / su),
                    int((room - 1) / su))
            if q < 1:
                continue
            dp += q * u1
            traded = True
            if dp <= -A["daily"]:
                break
        self.k += 1
        if traded and self.first_k is None:
            self.first_k = self.k
        self.bal += dp
        self.since += dp
        self.cyc_pnl += dp
        if traded:
            self.cyc_days += 1
            self.cyc_best = max(self.cyc_best, dp)
        if self.bal <= floor:
            return "lost", 0.0
        self.peak = max(self.peak, self.bal)
        if self.first_k is None or self.k - self.first_k < 2:          # 48 h after the first funded trade / not day 1 (Rapid)
            return None, 0.0
        amt = 0.0
        if A["rapid"]:
            free = self.bal - A["buffer"] - A["cushion"]
            if free >= A["req_min"] and (self.npay == 0 or self.since >= A["min_since"]):
                amt = free
        else:
            over = self.bal - A["buffer"]
            ok = (self.cyc_days >= 2 and self.cyc_pnl > 0 and self.cyc_best <= 0.5 * self.cyc_pnl
                  and self.k - self.last_k >= 2 and (self.npay == 0 or self.since >= A["min_since"]))
            if ok and self.npay == 0 and over >= A["first_extra"]:
                amt = A["first_req"]                                  # owner: first payout at MFFU's minimum
            elif ok and self.npay > 0 and over >= A["max_req"]:
                amt = A["max_req"]                                    # then wait for the max request
        if amt > 0:
            self.bal -= amt
            self.npay += 1
            self.since = 0.0
            self.cyc_pnl = self.cyc_best = 0.0
            self.cyc_days = 0
            self.last_k = self.k
            if not A["rapid"] and self.npay >= 4:
                return "grad", amt * A["split"]                       # close after payout 4, never take #5
            return "paid", amt * A["split"]
        return None, 0.0


# ------------------------------------------------------------------ runs
def new_eval(A, plan, acc):
    e = Eval(A, plan)
    e._acc = acc
    return e


def fresh_eval(days, idx, A, plan, acc):
    e = new_eval(A, plan, acc)
    for k, i in enumerate(idx):
        r = e.step(days[i])
        if r:
            return ("pass" if r == "pass" else "fail"), k + 1
    return "open", len(idx)


def pipeline(days, idx, A, plan, acc):
    fees, paid, npass, nfail, npay = A["fee1"], 0.0, 0, 0, 0
    e, f, wait = new_eval(A, plan, acc), None, 0
    first_pay = None
    for k, i in enumerate(idx):
        if e is not None:
            r = e.step(days[i])
            if r == "pass":
                npass += 1
                e, wait = None, GAP
            elif r in ("fail", "stuck", "reset"):
                nfail += 1
                fees += A["fee"]
                e = new_eval(A, plan, acc)
            continue
        if f is None:
            wait -= 1
            if wait <= 0:
                f = Funded(A)
            continue
        ev, x = f.step(days[i])
        if x:
            paid += x
            npay += 1
            if first_pay is None:
                first_pay = k + 1
        if ev in ("lost", "grad"):
            f = None
            fees += A["fee"]
            e = new_eval(A, plan, acc)
    return paid, fees, npass, nfail, npay, first_pay


def run_combo(args):
    combo, n, extra_of = args
    bots, acc = COMBOS[combo]
    A = ACCTS[acc]
    t, s, medw = load()
    out = {"stream": {}, "cells": {}}
    for sp, (a, z) in SPLITS.items():
        days = day_lists(t, s, bots, a, z, medw)
        if extra_of:
            g = np.random.default_rng(99)
            p_win = 1.22 / 3.22
            for d in days:
                if g.random() < 96 / 265:
                    su = 20 * PV + COMM
                    d.append((su, (2 * 20 * PV - COMM) if g.random() < p_win else -su, 10 if acc == "B50" else 5, 2.0))
        out["stream"][sp] = stream(t, s, bots, a, z)
        ns = len(days)
        rng = np.random.default_rng(SEED)
        IE = [block_indices(H_EVAL, ns, rng, 5) for _ in range(n)]
        IP = [block_indices(H_PIPE, ns, rng, 5) for _ in range(n)]
        for plan in PLANS:
            ev = [fresh_eval(days, ix, A, plan, acc) for ix in IE]
            pp = [pipeline(days, ix, A, plan, acc) for ix in IP]
            pas = [k for o, k in ev if o == "pass"]
            fl = [k for o, k in ev if o == "fail"]
            net = np.array([x[0] - x[1] for x in pp])
            fees = np.array([x[1] for x in pp])
            cell = {
                "pass7": round(100 * sum(k <= 7 for k in pas) / n, 1), "pass10": round(100 * sum(k <= 10 for k in pas) / n, 1),
                "pass30": round(100 * sum(k <= 30 for k in pas) / n, 1), "pass60": round(100 * len(pas) / n, 1),
                "fail10": round(100 * sum(k <= 10 for k in fl) / n, 1), "fail30": round(100 * sum(k <= 30 for k in fl) / n, 1),
                "med_days": float(np.median(pas)) if pas else None,
                "net_month": round(float(net.mean()) / 6.0), "net_p10_6mo": round(float(np.percentile(net, 10))),
                "fees_6mo": round(float(fees.mean())), "usd_per_fee_usd": round(float(np.mean([x[0] for x in pp]) / fees.mean()), 2),
                "evals_bought": round(float(np.mean([1 + x[3] for x in pp])), 2),
                "no_pay_pct": round(100 * float(np.mean([x[4] == 0 for x in pp])), 1),
                "med_first_pay": float(np.median([x[5] for x in pp if x[5]])) if any(x[5] for x in pp) else None,
                "_net": net.tolist(),
            }
            out["cells"][f"{sp}|{plan}"] = cell
        print(f"{combo} {sp} done", flush=True)
    return combo, out


def pval(d):
    d = np.asarray(d)
    se = d.std(ddof=1) / math.sqrt(len(d))
    if se == 0:
        return 0.0 if d.mean() > 0 else 1.0
    z = d.mean() / se
    return float(0.5 * math.erfc(z / math.sqrt(2)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args(argv)
    t0 = time.time()
    jobs = [(c, a.n, False) for c in COMBOS] + [("STACK-50K", a.n, True), ("STACK-25K", a.n, True)]
    with Pool(4) as P:
        res = P.map(run_combo, jobs)
    R = {"n": a.n, "alpha": 0.05 / 90, "combos": {}, "of_sensitivity": {}}
    for (c, _, of), (_, o) in zip(jobs, res):
        (R["of_sensitivity"] if of else R["combos"])[c] = o
    # decision rule
    for c, o in R["combos"].items():
        C = o["cells"]
        cand = max(PLANS[1:], key=lambda p: C[f"2026H1|{p}"]["net_month"])
        checks = {}
        for p in PLANS[1:]:
            ok, row = True, {}
            for sp in REQ[c]:
                d = np.array(C[f"{sp}|{p}"]["_net"]) - np.array(C[f"{sp}|E0"]["_net"])
                pv_ = pval(d)
                better = C[f"{sp}|{p}"]["net_month"] > C[f"{sp}|E0"]["net_month"]
                row[sp] = {"diff_month": round(float(d.mean()) / 6.0), "p": round(pv_, 5)}
                ok &= better and pv_ < R["alpha"]
            ok &= C[f"2026H2|{p}"]["fail30"] - C["2026H2|E0"]["fail30"] <= 5
            checks[p] = {"passes_rule": bool(ok), **row}
        o["candidate"] = cand
        o["candidate_passes"] = checks[cand]["passes_rule"]
        o["checks"] = checks
        good = [p for p in PLANS[1:] if checks[p]["passes_rule"]]
        o["speed_pick"] = max(good + ["E0"], key=lambda p: C[f"2026H2|{p}"]["pass10"])
    for blk in (R["combos"], R["of_sensitivity"]):
        for o in blk.values():
            for cell in o["cells"].values():
                cell.pop("_net", None)
    json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
