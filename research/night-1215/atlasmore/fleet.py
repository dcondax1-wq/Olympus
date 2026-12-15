"""night-1215 atlasmore: ATLAS on more accounts, from TODAY's real accounts, the whole fleet on the same paths.
Pre-registered: DESIGN.md (commit 5a440938). Paper research only; nothing here sizes, arms or edits a live account.

    python -X utf8 research/night-1215/atlasmore/fleet.py [--n 2000]   -> results.json next to this file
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
sys.path.insert(0, os.path.join(ROOT, "research", "wave1211", "eval-speed"))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
from kit import mc  # noqa: E402
from kit.stats import block_indices  # noqa: E402
import evalspeed as ES  # noqa: E402

PV, COMM = 2.0, 1.9
SEED, H, GAP, H_RISK = 15, 126, 5, 40
MEAS_X = 4.9 * 0.5                     # measured ATLAS entry cost: +4.9 ticks a micro a trade (golden rows only)
BOOK_END = "2026-10-16"
ATLAS_GAP = ("2026-10-19", "2026-10-25")
SPLITS = {"2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-11"),
          "2021-25": ("2021-10-01", "2025-12-31"), "RECENT": ("2026-10-15", "2026-12-11")}
HALF = 0.5
# slot: (account, bots, atlas size multiplier while in the eval)
CONFIGS = {
    "F0": {"50K": ("B50", ["lit"], 1.0), "25K2": ("B25", ["lit"], 1.0)},
    "F1": {"50K": ("B50", ["lit", "atlas"], HALF), "25K2": ("B25", ["lit"], 1.0)},
    "F2": {"50K": ("B50", ["lit"], 1.0), "25K2": ("B25", ["atlas"], 1.0)},
    "F3": {"50K": ("B50", ["lit", "atlas"], HALF), "25K2": ("B25", ["atlas"], 1.0)},
    "F4": {"50K": ("B50", ["lit", "atlas"], HALF), "25K2": ("B25", ["lit", "atlas"], HALF)},
    "F5": {"50K": ("B50", ["atlas"], 1.0), "25K2": ("B25", ["atlas"], 1.0)},
}
# today's real accounts (board.py 2026-12-14 22:28 ET), $ from the account start
START = {"50K": dict(bal=1565.0, peak=2079.0), "25K2": dict(bal=0.0, peak=0.0), "ATF": dict(bal=635.0, peak=883.0)}


# ------------------------------------------------------------------ trades
def load():
    t, s = mc.load_golden_inputs()
    t = t[["bot", "day", "risk_pts", "usd_1mnq", "qty_base"]].copy()
    t["src"] = "golden"
    from engine.lit import qty_for
    d = json.load(open(os.path.join(HERE, "twins_1215.json"), encoding="utf-8"))
    rows = []
    for x in d["lit"]:
        if x["day"] > "2026-10-14":
            rows.append({"bot": "lit", "day": x["day"], "risk_pts": float(x["risk"]), "usd_1mnq": float(x["pts"]) * PV - COMM,
                         "qty_base": min(40, qty_for(float(x["risk"]))), "src": "twin"})
    for x in d["atlas"]:
        rows.append({"bot": "atlas", "day": x["day"], "risk_pts": float(x["risk"]), "usd_1mnq": float(x["r"]) * float(x["risk"]) * PV,
                     "qty_base": min(20, qty_for(float(x["risk"]))), "src": "twin"})
    t = pd.concat([t, pd.DataFrame(rows)], ignore_index=True)
    t["day"] = pd.to_datetime(t["day"])
    sess = list(pd.to_datetime(s)) + [pd.Timestamp(x) for x in d["sessions"] if x > BOOK_END]
    sess = sorted(set(x for x in sess if not (pd.Timestamp(ATLAS_GAP[0]) <= x <= pd.Timestamp(ATLAS_GAP[1]))))
    t = t[~((t.day >= ATLAS_GAP[0]) & (t.day <= ATLAS_GAP[1]))]
    t["su"] = t.risk_pts * PV + COMM
    t["R"] = t.usd_1mnq / t.su
    h1 = t[(t.day >= "2026-01-01") & (t.day <= "2026-06-30")]
    medw = {b: float(h1[(h1.bot == b) & (h1.R > 0.3)].R.median()) for b in ("lit", "atlas")}
    return t, sess, medw


def priced(t, cost):
    t = t.copy()
    if cost == "measured":
        m = (t.bot == "atlas") & (t.src == "golden")
        t.loc[m, "usd_1mnq"] = t.loc[m, "usd_1mnq"] - MEAS_X
        t["R"] = t.usd_1mnq / t.su
    return t


def day_table(t, sess, a, z, medw):
    """per session: {'lit': [(su,u1,qb,mw)], 'atlas': [...]}"""
    ss = [d for d in sess if pd.Timestamp(a) <= d <= pd.Timestamp(z)]
    pos = {d: i for i, d in enumerate(ss)}
    out = [{"lit": [], "atlas": []} for _ in ss]
    for r in t.itertuples():
        i = pos.get(r.day)
        if i is not None:
            out[i][r.bot].append((float(r.su), float(r.usd_1mnq), int(r.qty_base), medw[r.bot]))
    return out, ss


def stream(t, ss, bot):
    x = t[(t.bot == bot) & (t.day >= ss[0]) & (t.day <= ss[-1])]
    g = x.usd_1mnq
    eq = g.cumsum()
    dd = float((eq.cummax().clip(lower=0) - eq).max()) if len(eq) else 0.0
    wk = len(ss) / 5.0
    return {"trades": int(len(x)), "trades_week": round(len(x) / wk, 2),
            "pf": round(float(g[g > 0].sum() / max(1e-9, -g[g < 0].sum())), 2), "net_1mnq": round(float(g.sum())),
            "usd_month_1mnq": round(float(g.sum()) / (len(ss) / 21.0)), "max_dd_1mnq": round(dd),
            "net_base": round(float((x.usd_1mnq * x.qty_base).sum())),
            "usd_month_base": round(float((x.usd_1mnq * x.qty_base).sum()) / (len(ss) / 21.0))}


# ------------------------------------------------------------------ accounts
class Eval2(ES.Eval):
    """evalspeed Eval with a per-trade size multiplier (ATLAS at half size while in the eval)."""

    def step(self, trades):
        A, p = self.A, self.p
        floor = min(self.peak - A["mll"], 100.0)
        dp, traded = 0.0, False
        for su, u1, qb, mw, m in trades:
            room = self.bal + dp - floor
            if room < 100:
                break
            need = A["target"] - (self.bal + dp)
            if need <= 0:
                break
            risk = self.rf() * room * m
            q = min(A["cap"], int(risk / su), int((A["daily"] + dp) / su), int((room - 1) / su))
            if p == "E0":
                q = min(q, max(1, int(qb * m)))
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
            return "pass"
        if self.bal - floor < 100:
            return "stuck"
        return None


class Slot:
    """one account through eval -> funded -> payouts -> rebuy, on one path."""

    def __init__(self, acc, bots, m_eval, start=None, funded=False, plan="E0"):
        self.A, self.bots, self.m, self.acc, self.plan = ES.ACCTS[acc], bots, m_eval, acc, plan
        self.paid = self.fees = 0.0
        self.npay = 0
        self.first = None                    # (event, session) of the FIRST eval / funded outcome
        self.bad = []                        # sessions of fails / losses
        self.e = self.f = None
        self.wait = 0
        if funded:
            f = ES.Funded(self.A)
            f.bal, f.peak = start["bal"], start["peak"]
            f.first_k, f.k = -10, 0
            f.cyc_pnl, f.cyc_best, f.cyc_days, f.since, f.last_k = start["bal"], 300.0, 10, start["bal"], -10
            self.f = f
        else:
            e = Eval2(self.A, plan)
            e._acc = acc
            if start:
                e.bal, e.peak = start["bal"], start["peak"]
            self.e = e

    def _new_eval(self):
        e = Eval2(self.A, self.plan)
        e._acc = self.acc
        self.fees += self.A["fee"]
        self.e = e

    def step(self, k, day):
        if self.e is not None:
            tr = [x + ((self.m if b == "atlas" else 1.0),) for b in self.bots for x in day[b]]
            r = self.e.step(tr)
            if r == "pass":
                self.first = self.first or ("pass", k)
                self.e, self.wait = None, GAP
            elif r in ("fail", "stuck"):
                self.first = self.first or ("fail", k)
                self.bad.append(k)
                self._new_eval()
            return
        if self.f is None:
            self.wait -= 1
            if self.wait <= 0:
                self.f = ES.Funded(self.A)
            return
        tr = [x for b in self.bots for x in day[b]]
        ev, x = self.f.step(tr)
        if x:
            self.paid += x
            self.npay += 1
        if ev is None and self.f.bal - min(self.f.peak - self.A["mll"], 100.0) < 100:
            ev = "lost"            # DEVIATION (see RESULT.md): the live $100 stuck stop; evalspeed's Funded never dies otherwise
        if ev == "lost":
            self.first = self.first or ("lost", k)
            self.bad.append(k)
        if ev in ("lost", "grad"):
            self.f = None
            self._new_eval()


def fleet_path(days, idx, cfg, plans=None):
    slots = {"ATF": Slot("B25", ["atlas"], 1.0, START["ATF"], funded=True)}
    for name, (acc, bots, m) in CONFIGS[cfg].items():
        slots[name] = Slot(acc, bots, m, START[name], plan=(plans or {}).get(name, "E0"))
    for k, i in enumerate(idx):
        for s in slots.values():
            s.step(k + 1, days[i])
    return slots


def summarize(paths):
    n = len(paths)
    net = np.array([sum(s.paid - s.fees for s in p.values()) for p in paths])
    out = {"net_month": round(float(net.mean()) / 6.0), "net_month_p10": round(float(np.percentile(net, 10)) / 6.0),
           "pay_6mo": round(float(np.mean([sum(s.paid for s in p.values()) for p in paths]))),
           "fees_6mo": round(float(np.mean([sum(s.fees for s in p.values()) for p in paths])))}
    nbad = np.array([sum(1 for s in p.values() if any(b <= H_RISK for b in s.bad)) for p in paths])
    out["risk2_40"] = round(100 * float((nbad >= 2).mean()), 1)
    out["risk3_40"] = round(100 * float((nbad >= 3).mean()), 1)
    out["any_bad_40"] = round(100 * float((nbad >= 1).mean()), 1)
    for name in ("50K", "25K2"):
        fs = [p[name].first for p in paths]
        ps = [k for f in fs if f and f[0] == "pass" for k in [f[1]]]
        fl = [k for f in fs if f and f[0] == "fail" for k in [f[1]]]
        out[name] = {"pass10": round(100 * sum(k <= 10 for k in ps) / n, 1), "pass20": round(100 * sum(k <= 20 for k in ps) / n, 1),
                     "pass40": round(100 * sum(k <= 40 for k in ps) / n, 1), "fail20": round(100 * sum(k <= 20 for k in fl) / n, 1),
                     "fail40": round(100 * sum(k <= 40 for k in fl) / n, 1), "med_pass": float(np.median(ps)) if ps else None,
                     "pay_6mo": round(float(np.mean([p[name].paid for p in paths])))}
    out["ATF"] = {"lost40": round(100 * float(np.mean([any(b <= H_RISK for b in p["ATF"].bad) for p in paths])), 1),
                  "pay_6mo": round(float(np.mean([p["ATF"].paid for p in paths])))}
    return out, net


def run_cell(args):
    split, cost, n = args
    t, sess, medw = load()
    t = priced(t, cost)
    a, z = SPLITS[split]
    days, ss = day_table(t, sess, a, z, medw)
    rng = np.random.default_rng(SEED)
    IX = [block_indices(H, len(ss), rng, 5) for _ in range(n)]
    res = {"sessions": len(ss), "stream": {b: stream(t, ss, b) for b in ("lit", "atlas")}, "fleet": {}, "_net": {}}
    for cfg in CONFIGS:
        paths = [fleet_path(days, ix, cfg) for ix in IX]
        res["fleet"][cfg], res["_net"][cfg] = summarize(paths)
    # Part C what-ifs (report only): eval sizing on the ATLAS-only 25K #2 (F2) and the 50K combo (F1); ATLAS size on the 50K
    pc = {}
    for plan in ("E0", "E1", "E2", "E7"):
        p2 = [fleet_path(days, ix, "F2", {"25K2": plan}) for ix in IX]
        p1 = [fleet_path(days, ix, "F1", {"50K": plan}) for ix in IX]
        pc[f"25K2_atlas|{plan}"] = summarize(p2)[0]
        pc[f"50K_combo|{plan}"] = summarize(p1)[0]
    for m in (1.0, 0.25):
        CONFIGS["_tmp"] = {"50K": ("B50", ["lit", "atlas"], m), "25K2": ("B25", ["lit"], 1.0)}
        pc[f"50K_combo_atlas_x{m}"] = summarize([fleet_path(days, ix, "_tmp") for ix in IX])[0]
        del CONFIGS["_tmp"]
    res["partC"] = pc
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
    a = ap.parse_args(argv)
    t0 = time.time()
    jobs = [(sp, c, a.n) for sp in SPLITS for c in ("kit", "measured")]
    with Pool(4) as pool:
        got = pool.map(run_cell, jobs)
    R = {"design": "DESIGN.md (5a440938)", "n": a.n, "seed": SEED, "horizon": H, "start": START, "cells": {}}
    for sp, c, res in got:
        nets = res.pop("_net")
        cmp = {}
        cfgs = [k for k in CONFIGS if k != "F0"]
        ps = [ES.pval(nets[k] - nets["F0"]) for k in cfgs]
        for k, p, ph in zip(cfgs, ps, holm(ps)):
            cmp[k] = {"gain_month": round(float((nets[k] - nets["F0"]).mean()) / 6.0), "p": round(p, 5), "p_holm": round(ph, 5)}
        res["vs_F0"] = cmp
        R["cells"][f"{sp}|{c}"] = res
    # decision rule (DESIGN.md)
    dec = {}
    for k in [k for k in CONFIGS if k != "F0"]:
        g = lambda sp, c="kit": R["cells"][f"{sp}|{c}"]["vs_F0"][k]
        f = lambda sp, c="kit": R["cells"][f"{sp}|{c}"]["fleet"]
        checks = {
            "H1_better": g("2026H1")["gain_month"] > 0 and g("2026H1")["p_holm"] < 0.05,
            "H2_better": g("2026H2")["gain_month"] > 0 and g("2026H2")["p_holm"] < 0.05,
            "2021-25_ok": g("2021-25")["gain_month"] >= -50,
            "fleet_risk_ok": f("2026H2")[k]["risk2_40"] - f("2026H2")["F0"]["risk2_40"] <= 5.0,
            "measured_sign": all((g(sp, "measured")["gain_month"] > 0) == (g(sp)["gain_month"] > 0) for sp in ("2026H1", "2026H2")),
        }
        dec[k] = {"checks": checks, "pass": all(checks.values()), "h2_gain_month": g("2026H2")["gain_month"]}
    R["decision"] = dec
    R["secs"] = round(time.time() - t0)
    json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(json.dumps(dec, indent=1))
    print("secs", R["secs"])


if __name__ == "__main__":
    main()
