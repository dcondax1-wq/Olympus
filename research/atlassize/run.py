"""ATLAS eval size factor 0.5 vs 0.75 vs 1.0 on the combo accounts (PRE-REGISTERED: research/atlassize/PREREG.md, 0e00da76).
Paper research only; reads stored trades, writes results.json next to this file, changes nothing live.

    python -X utf8 research/atlassize/run.py [--n 2000]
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
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "research", "night-1215", "atlasmore"))
sys.dont_write_bytecode = True
import fleet as FL  # noqa: E402  (atlasmore: load / priced, and it puts kit + evalspeed on the path)
import evalspeed as ES  # noqa: E402
from kit.stats import block_indices  # noqa: E402

SEED, H_EVAL, H_SLOT, GAP = 22, 60, 126, 5
FACTORS = (0.5, 0.75, 1.0)
ACCS = {"B50": {"label": "Builder 50K combo", "ref": 0.5}, "B25": {"label": "Builder 25K #2 combo", "ref": 0.5},
        "R25": {"label": "Rapid EOD 25K", "ref": 1.0}}
SPLITS = {"2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-10-31"),
          "2021-25": ("2021-10-01", "2025-12-31"), "RECENT": ("2026-11-01", "2026-12-11")}
JUDGE = ("2026H1", "2026H2", "2021-25")
RAPID_LANE, RAPID_F = 250.0, 0.3


def day_table(t, sess, a, z, medw):
    """per session: [(bot, su, u1, qb, mw)], LIT first then ATLAS (atlasmore / eval-speed day order)."""
    ss = [d for d in sess if pd.Timestamp(a) <= d <= pd.Timestamp(z)]
    pos = {d: i for i, d in enumerate(ss)}
    out = [{"lit": [], "atlas": []} for _ in ss]
    for r in t.itertuples():
        i = pos.get(r.day)
        if i is not None:
            out[i][r.bot].append((r.bot, float(r.su), float(r.usd_1mnq), int(r.qty_base), medw[r.bot]))
    return [d["lit"] + d["atlas"] for d in out], ss


class Eval:
    """evalspeed.Eval E0 with ATLAS x f (Builders: risk and base-qty cap x f, min 1; Rapid: ATLAS lane min($250 f, 30% room,
    day left)). Returns the per-trade $ list too."""

    def __init__(self, acc, f):
        self.A, self.acc, self.f = ES.ACCTS[acc], acc, f
        self.bal = self.peak = self.best = 0.0
        self.k = self.days_traded = 0

    def step(self, trades, log=None):
        A = self.A
        floor = min(self.peak - A["mll"], 100.0)
        dp, traded = 0.0, False
        for bot, su, u1, qb, mw in trades:
            room = self.bal + dp - floor
            if room < 100:
                break
            if A["rapid"]:
                if dp >= A["day_cap"]:
                    break
                need = A["day_cap"] - dp
            else:
                need = A["target"] - (self.bal + dp)
                if need <= 0:
                    break
            if A["rapid"] and bot == "atlas":
                risk = min(RAPID_LANE * self.f, RAPID_F * room, A["daily"] + dp)
                q = min(A["cap"], int(risk / su), int((room - 1) / su))
            else:
                m = self.f if (bot == "atlas" and not A["rapid"]) else 1.0
                q = min(A["cap"], int(0.4 * room * m / su), int((A["daily"] + dp) / su), int((room - 1) / su))
                q = min(q, max(1, int(qb * m)))
            tg = mw * su
            if tg > 0 and q * tg >= need:
                q = min(q, math.ceil(need / tg - 1e-9))
            if q < 1:
                continue
            dp += q * u1
            traded = True
            if log is not None:
                log.append(q * u1)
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
        if self.bal - floor < 100:
            return "stuck"
        return None


class Funded(ES.Funded):
    """evalspeed Funded (today's funded rules, factor 1.0) with the per-trade $ log."""

    def step(self, trades, log=None):
        if log is None:
            return super().step([x[1:] for x in trades])
        b0 = self.bal
        A = self.A
        floor = min(self.peak - A["mll"], 100.0)
        dp = 0.0
        for _, su, u1, qb, mw in trades:          # mirror of the parent's sizing, only to log the trade $
            room = self.bal + dp - floor
            if room < 100:
                break
            q = min(A["cap"], qb, int(A["f_room"] * room / su), int(A["f_max"] / su), int((A["daily"] + dp) / su),
                    int((room - 1) / su))
            if q < 1:
                continue
            dp += q * u1
            log.append(q * u1)
            if dp <= -A["daily"]:
                break
        self.bal = b0
        return super().step([x[1:] for x in trades])


class Slot:
    """one account slot: eval -> wait -> funded -> payouts / lost / grad -> rebuy at the owner's price."""

    def __init__(self, acc, f):
        self.acc, self.f, self.A = acc, f, ES.ACCTS[acc]
        self.fees, self.paid, self.bought, self.deaths, self.npay = self.A["fee1"], 0.0, 1, 0, 0
        self.e, self.fu, self.wait = Eval(acc, f), None, 0
        self.first = None

    def rebuy(self):
        self.fees += self.A["fee"]
        self.bought += 1
        self.e = Eval(self.acc, self.f)

    def step(self, k, trades, log=None):
        if self.e is not None:
            r = self.e.step(trades, log)
            if r == "pass":
                self.first = self.first or ("pass", k)
                self.e, self.wait = None, GAP
            elif r in ("fail", "stuck"):
                self.first = self.first or ("fail", k)
                self.deaths += 1
                self.rebuy()
            return
        if self.fu is None:
            self.wait -= 1
            if self.wait <= 0:
                self.fu = Funded(self.A)
            return
        ev, x = self.fu.step(trades, log)
        if x:
            self.paid += x
            self.npay += 1
        if ev is None and self.fu.bal - min(self.fu.peak - self.A["mll"], 100.0) < 100:
            ev = "lost"                                   # the live $100 stuck stop (atlasmore deviation, kept)
        if ev in ("lost", "grad"):
            self.fu = None
            self.rebuy()


def walk(days, ss, acc, f):
    """historical walk, sessions in order (no bootstrap)."""
    s, log = Slot(acc, f), []
    for k, d in enumerate(days):
        s.step(k + 1, d, log)
    g = np.array(log) if log else np.zeros(1)
    e = np.concatenate([[0.0], np.cumsum(g)])              # traded $ curve (every sized trade, eval + funded)
    months = len(ss) / 21.0
    return {"trades_week": round(len(log) / (len(ss) / 5.0), 2),
            "pf": round(float(g[g > 0].sum() / max(1e-9, -g[g < 0].sum())), 2),
            "net_traded": round(float(g.sum())), "net_cash": round(s.paid - s.fees), "usd_month": round((s.paid - s.fees) / months),
            "max_dd": round(float((np.maximum.accumulate(e) - e).max())), "evals_bought": s.bought, "eval_deaths": s.deaths,
            "payouts": s.npay}


def run_cell(args):
    split, cost, n = args
    t, sess, medw = FL.load()
    t = FL.priced(t, cost)
    a, z = SPLITS[split]
    days, ss = day_table(t, sess, a, z, medw)
    rng = np.random.default_rng(SEED)
    IE = [block_indices(H_EVAL, len(ss), rng, 5) for _ in range(n)]
    IS = [block_indices(H_SLOT, len(ss), rng, 5) for _ in range(n)]
    res = {"sessions": len(ss), "stream": {b: FL.stream(t, ss, b) for b in ("lit", "atlas")}, "cells": {}, "_net": {}}
    for acc in ACCS:
        for f in FACTORS:
            ev = []
            for ix in IE:
                s = Slot(acc, f)
                for k, i in enumerate(ix):
                    s.step(k + 1, days[i])
                    if s.first:
                        break
                ev.append(s.first or ("open", H_EVAL))
            sl = []
            for ix in IS:
                s = Slot(acc, f)
                for k, i in enumerate(ix):
                    s.step(k + 1, days[i])
                sl.append(s)
            pas = [k for o, k in ev if o == "pass"]
            fl = [k for o, k in ev if o == "fail"]
            net = np.array([s.paid - s.fees for s in sl])
            fees = np.array([s.fees for s in sl])
            bought = np.array([s.bought for s in sl])
            res["cells"][f"{acc}|{f}"] = {
                "pass60": round(100 * len(pas) / n, 1), "pass20": round(100 * sum(k <= 20 for k in pas) / n, 1),
                "med_days": float(np.median(pas)) if pas else None,
                "fail60": round(100 * len(fl) / n, 1), "deaths_6mo": round(float(np.mean([s.deaths for s in sl])), 2),
                "net_month": round(float(net.mean()) / 6.0), "net_p10_month": round(float(np.percentile(net, 10)) / 6.0),
                "fees_6mo": round(float(fees.mean())), "evals_bought": round(float(bought.mean()), 2),
                "usd_per_eval": round(float(net.sum() / bought.sum())),
                "walk": walk(days, ss, acc, f)}
            res["_net"][f"{acc}|{f}"] = net
    print(f"{split} {cost} done", flush=True)
    return split, cost, res


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args(argv)
    t0 = time.time()
    jobs = [(sp, c, a.n) for sp in SPLITS for c in ("kit", "measured")]
    with Pool(a.workers) as pool:
        got = pool.map(run_cell, jobs)
    R = {"prereg": "PREREG.md (0e00da76)", "n": a.n, "seed": SEED, "factors": FACTORS, "cells": {}}
    comps = [(acc, f) for acc in ACCS for f in FACTORS if f != ACCS[acc]["ref"]]
    for sp, c, res in got:
        nets = res.pop("_net")
        ps = []
        cmp = {}
        for acc, f in comps:
            d = nets[f"{acc}|{f}"] - nets[f"{acc}|{ACCS[acc]['ref']}"]
            cmp[f"{acc}|{f}"] = {"gain_month": round(float(d.mean()) / 6.0), "p": round(ES.pval(d), 5)}
            ps.append(cmp[f"{acc}|{f}"]["p"])
        for k, ph in zip(cmp, holm(ps)):
            cmp[k]["p_holm"] = round(ph, 5)
        res["vs_ref"] = cmp
        R["cells"][f"{sp}|{c}"] = res
    dec = {}
    for acc, f in comps:
        k = f"{acc}|{f}"
        ref = f"{acc}|{ACCS[acc]['ref']}"
        g = lambda sp, c="kit": R["cells"][f"{sp}|{c}"]["vs_ref"][k]
        cl = lambda sp, key: R["cells"][f"{sp}|kit"]["cells"][key]
        checks = {f"{sp}_better": g(sp)["gain_month"] > 0 and g(sp)["p_holm"] < 0.05 for sp in JUDGE}
        checks["deaths_ok"] = all(cl(sp, k)["fail60"] - cl(sp, ref)["fail60"] <= 5.0 for sp in JUDGE)
        checks["measured_sign"] = all((g(sp, "measured")["gain_month"] > 0) == (g(sp)["gain_month"] > 0) for sp in ("2026H1", "2026H2"))
        dec[k] = {"checks": checks, "pass": all(checks.values())}
    # reference confirmed: beats both others (any margin) in all three judged splits
    for acc in ACCS:
        ref = ACCS[acc]["ref"]
        dec[f"{acc}|ref_confirmed"] = all(R["cells"][f"{sp}|kit"]["vs_ref"][f"{acc}|{f}"]["gain_month"] < 0
                                          for sp in JUDGE for f in FACTORS if f != ref)
    R["decision"] = dec
    R["secs"] = round(time.time() - t0)
    json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(json.dumps(dec, indent=1))
    print("secs", R["secs"])


if __name__ == "__main__":
    main()
