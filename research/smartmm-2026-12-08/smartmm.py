"""Smart money management for LIT + ATLAS on MFFU accounts (paper research only; pre-registered in DESIGN.md, commit 410c04c).

Same trades, same fills as the 12-07 quant combine Monte Carlo (research/kit/mc.py); only the size of each trade changes.
With variant None the path functions are mc.eval_path / mc.funded_path line for line (checked against mc.combine_1207()).

    python -X utf8 research/smartmm-2026-12-08/smartmm.py            # ~3-6 min CPU, writes results.json next to this file
Needs research/runs/_cache/second_mix_units.pkl (local replay cache, not in git) for entry/exit times and target pts;
set SMARTMM_UNITS=<path> if it lives elsewhere. Nothing here sizes, arms or edits a live account.
"""
from __future__ import annotations

import json
import math
import os
import pickle
import sys
import time
from collections import deque

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "research"))
from kit import mc  # noqa: E402
from kit.stats import block_indices, holm, max_dd, pf  # noqa: E402

UNITS = os.environ.get("SMARTMM_UNITS", os.path.join(ROOT, "research", "runs", "_cache", "second_mix_units.pkl"))
PV, COMM = 2.0, 1.9
N, SEED, H_EVAL, H_FUND = 1000, 1, 120, 126
PERIODS = {"2021-24": ("2021-10-01", "2024-12-31"), "2025": ("2025-01-01", "2025-12-31"),
           "2026H1": ("2026-01-01", "2026-06-30"), "2026Jul-Oct16": ("2026-07-01", "2026-12-04"),
           "2021-25": ("2021-10-01", "2025-12-31")}
PORTS = {"A": (["lit"], "builder_50k"), "B": (["atlas"], "builder_25k"), "C": (["lit", "atlas"], "builder_50k")}
REQUIRED = {"A": ["2026H1", "2026Jul-Oct16"], "B": ["2026H1", "2026Jul-Oct16", "2021-25"],
            "C": ["2026H1", "2026Jul-Oct16", "2021-25"]}
VARIANTS = {"V1": "A B C", "V2": "A B C", "V3": "A B C", "V4": "A B C", "V5": "C", "V6": "A B C"}
LOCK = {"builder_50k": 400.0, "builder_25k": 240.0}          # V3: 40% of the soft daily limit
PRICE_RESET = {"builder_50k": (91.80, 91.80), "builder_25k": (63.0, 43.0)}


# ------------------------------------------------------------------ inputs
def load():
    t, s = mc.load_golden_inputs()
    t = t.copy()
    t["row"] = np.arange(len(t))
    o = pickle.load(open(UNITS, "rb"))
    src = {"lit": ["LIT"], "atlas": ["EMA", "MD", "SR"]}
    t["entry_t"] = np.nan
    t["exit_t"] = np.nan
    t["tgt"] = np.nan
    t["match"] = ""
    for bot, keys in src.items():
        U = pd.DataFrame([dict(day=u["day"], risk_pts=u["risk"], entry_t=u["entry_t"], exit_t=u["exit_t"], tgt=u["tgt"],
                               usd=u["pts"] * PV - COMM) for k in keys for u in o[k]])
        U["used"] = False
        byday = {d: g.index.tolist() for d, g in U.groupby("day")}
        for i in t.index[t.bot == bot]:
            d, r, usd = t.at[i, "day"], t.at[i, "risk_pts"], t.at[i, "usd_1mnq"]
            cand = [j for j in byday.get(d, []) if not U.at[j, "used"]]
            pick, how = None, ""
            for j in cand:
                if abs(U.at[j, "risk_pts"] - r) < 1e-6 and abs(U.at[j, "usd"] - usd) < 0.01:
                    pick, how = j, "exact"
                    break
            if pick is None:
                for j in cand:
                    if abs(U.at[j, "risk_pts"] - r) < 1e-6:
                        pick, how = j, "day+stop"
                        break
            if pick is None and cand:
                pick, how = min(cand, key=lambda j: abs(U.at[j, "risk_pts"] - r)), "nearest-stop"
            if pick is None:
                continue
            U.at[pick, "used"] = True
            t.loc[i, ["entry_t", "exit_t", "tgt", "match"]] = [U.at[pick, "entry_t"], U.at[pick, "exit_t"], U.at[pick, "tgt"], how]
    t["stop1"] = t["risk_pts"] * PV + COMM
    t["R"] = t["usd_1mnq"] / t["stop1"]
    t["tgt_usd"] = t["tgt"] * PV - COMM
    t["day"] = pd.to_datetime(t["day"])
    return t, s


class Trade:
    __slots__ = ("bot", "risk", "u1", "qb", "R", "entry", "exit", "tgt_usd")

    def __init__(self, r):
        self.bot, self.risk, self.u1, self.qb, self.R = r.bot, float(r.risk_pts), float(r.usd_1mnq), int(r.qty_base), float(r.R)
        self.entry = float(r.entry_t) if r.entry_t == r.entry_t else 0.0
        self.exit = float(r.exit_t) if r.exit_t == r.exit_t else 0.0
        self.tgt_usd = float(r.tgt_usd) if r.tgt_usd == r.tgt_usd else 0.0


def build(t, s):
    """days[g] = {"golden": [...] LIT then ATLAS as mc.day_lists, "time": [...] by entry time}; hist[bot] = (R list, start idx per session)."""
    sess = [pd.Timestamp(d) for d in s]
    pos = {d: i for i, d in enumerate(sess)}
    days = [{"lit": [], "atlas": []} for _ in sess]
    for r in t.itertuples():
        i = pos.get(pd.Timestamp(r.day))
        if i is not None:
            days[i][r.bot].append(Trade(r))
    hist = {}
    for bot in ("lit", "atlas"):
        Rs, start = [], []
        for i in range(len(sess)):
            start.append(len(Rs))
            Rs += [x.R for x in days[i][bot]]
        hist[bot] = (Rs, start)
    return sess, days, hist


def day_seq(days, i, bots, order):
    tr = [x for b in bots for x in days[i][b]]
    if order == "time":
        tr = sorted(tr, key=lambda x: x.entry)          # stable: same-time trades keep LIT-first order
    return tr


# ------------------------------------------------------------------ bot state (V1 / V2)
class BotState:
    def __init__(self, Rs_before):
        self.last = deque(Rs_before[-20:], maxlen=20)
        self.cons, self.cut = 0, False
        for R in Rs_before:
            self._streak(R)

    def _streak(self, R):
        if R < -0.25:
            self.cons += 1
            if self.cons >= 3:
                self.cut = True
        elif R > 0.25:
            self.cons, self.cut = 0, False

    def update(self, R):
        self.last.append(R)
        self._streak(R)

    def gate_open(self):
        return sum(self.last) >= 0


def half(q):
    return max(1, q // 2)


def init_states(hist, bots, g0, v):
    if v not in ("V1", "V2"):
        return None
    return {b: BotState(hist[b][0][:hist[b][1][g0]]) for b in bots}


def apply_rules(v, q, x, st, open_tr, day_pnl, r, acct, bal=None, need_line=None):
    """Variant size change for one trade after the baseline caps. Returns micros (0 = skip)."""
    if v == "V1" and not st[x.bot].gate_open():
        return 0
    if v == "V2" and st[x.bot].cut:
        return half(q)
    if v == "V3" and day_pnl >= LOCK[acct]:
        return 0
    if v in ("V4", "V4a", "V4b") and bal is not None:
        need = r.target - (bal + day_pnl)
        if need <= 0:
            return 0 if v != "V4b" else q
        if v != "V4a" and x.tgt_usd > 0 and q * x.tgt_usd >= need:
            return min(q, math.ceil(need / x.tgt_usd - 1e-9))
    if v == "V5" and any(b != x.bot and e0 <= x.entry < e1 for b, e0, e1 in open_tr):
        return half(q)
    if v == "V6" and need_line is not None:
        return half(q)
    return q


# ------------------------------------------------------------------ paths (mc.eval_path / mc.funded_path + variant hooks)
def eval_path(days, gidx, r, bots, order, v, hist, acct):
    st = init_states(hist, bots, gidx[0], v)
    bal = peak = 0.0
    dd = 0.0
    for k, g in enumerate(gidx):
        floor = min(peak - r.mll, r.floor_lock)
        day_pnl = 0.0
        seq = day_seq(days, g, bots, order)
        open_tr = []
        n_done = 0
        for x in seq:
            room = bal + day_pnl - floor
            if room < 100:
                break
            n_done += 1
            q = mc._qty(r, x.risk, x.qb, room, day_pnl, r.room_f)
            if q >= 1 and v:
                q = apply_rules(v, q, x, st, open_tr, day_pnl, r, acct, bal=bal if v in ("V4", "V4a", "V4b") else None)
            if st:
                st[x.bot].update(x.R)
            if q < 1:
                continue
            open_tr.append((x.bot, x.entry, x.exit))
            day_pnl += q * x.u1
            if day_pnl <= -r.daily:
                break
        if st:
            for x in seq[n_done:]:
                st[x.bot].update(x.R)
        bal += day_pnl
        dd = max(dd, max(peak, 0.0) - bal)
        if bal <= floor:
            return "fail", k + 1, dd
        if bal >= r.target:
            return "pass", k + 1, dd
        peak = max(peak, bal)
    floor = min(peak - r.mll, r.floor_lock)
    return ("stuck" if bal - floor < r.stuck_usd else "open"), len(gidx), dd


def funded_path(days, gidx, r, bots, order, v, hist, acct):
    vv = None if v in ("V4", "V4a", "V4b") else v   # V4 is eval-only
    st = init_states(hist, bots, gidx[0], vv)
    bal = peak = paid = since = 0.0
    npay, last_k = 0, -9
    for k, g in enumerate(gidx):
        floor = min(peak - r.mll, r.floor_lock)
        day_pnl = 0.0
        seq = day_seq(days, g, bots, order)
        open_tr = []
        n_done = 0
        for x in seq:
            room = bal + day_pnl - floor
            n_done += 1
            q = mc._qty(r, x.risk, x.qb, room, day_pnl, r.f_room, r.f_max_trade)
            if q >= 1 and vv:
                nl = None
                if vv == "V6":
                    need = r.buffer + (r.first_extra if npay == 0 else 0)
                    b = bal + day_pnl
                    nl = True if (b >= need and b - r.buffer >= r.req_min and npay < r.max_payouts) else None
                q = apply_rules(vv, q, x, st, open_tr, day_pnl, r, acct, need_line=nl)
            if st:
                st[x.bot].update(x.R)
            if q < 1:
                continue
            open_tr.append((x.bot, x.entry, x.exit))
            day_pnl += q * x.u1
            if day_pnl <= -r.daily:
                break
        if st:
            for x in seq[n_done:]:
                st[x.bot].update(x.R)
        bal += day_pnl
        since += day_pnl
        if bal <= floor:
            return paid, True
        peak = max(peak, bal)
        need = r.buffer + (r.first_extra if npay == 0 else 0)
        if bal - r.buffer >= r.req_min and bal >= need and since >= r.min_since and k - last_k >= r.gap_days and npay < r.max_payouts:
            amt = min(r.req_max, bal - r.buffer)
            bal -= amt
            paid += amt * r.split
            npay += 1
            since = 0.0
            last_k = k
            peak = bal
    floor = min(peak - r.mll, r.floor_lock)
    return paid, (bal - floor < r.stuck_usd)


# ------------------------------------------------------------------ real-order stream at base size
def stream(days, gsess, bots, order, v, hist, acct):
    st = init_states(hist, bots, gsess[0], v) if gsess else None
    pnl = []
    for g in gsess:
        day_pnl = 0.0
        open_tr = []
        for x in day_seq(days, g, bots, order):
            q = x.qb
            if v in ("V1", "V2", "V3", "V5"):
                q = apply_rules(v, q, x, st, open_tr, day_pnl, None, acct)
            if st:
                st[x.bot].update(x.R)
            if q < 1:
                continue
            open_tr.append((x.bot, x.entry, x.exit))
            day_pnl += q * x.u1
            pnl.append(q * x.u1)
    n = len(gsess)
    net = float(np.sum(pnl)) if pnl else 0.0
    return {"trades": len(pnl), "tr_wk": round(len(pnl) / (n / 5), 2), "PF": round(pf(pnl), 2), "net_usd": round(net),
            "usd_mo": round(net / (n / 21)), "max_dd_usd": round(max_dd(pnl))}


# ------------------------------------------------------------------ one cell
def run_cell(days, idx, gmap, r, bots, order, v, hist, acct):
    ev, fu = idx
    E = [eval_path(days, [gmap[i] for i in ix], r, bots, order, v, hist, acct) for ix in ev]
    F = [funded_path(days, [gmap[i] for i in ix], r, bots, order, v, hist, acct) for ix in fu]
    return E, F


def summarise(E, F, r, acct):
    n = len(E)
    pas = [k for s, k, _ in E if s == "pass"]
    pp = len(pas) / n
    p1, p2 = PRICE_RESET[acct]
    return {"pass_pct": round(100 * pp, 1), "fail_pct": round(100 * sum(s in ("fail", "stuck") for s, _, _ in E) / n, 1),
            "med_days": int(np.median(pas)) if pas else None,
            "usd_per_pass": round(p1 + p2 * (1 / pp - 1), 0) if pp else None,
            "mc_eval_dd_med": round(float(np.median([d for _, _, d in E]))),
            "funded_usd_mo": round(np.mean([x for x, _ in F]) / (H_FUND / 21), 0),
            "blown_6mo_pct": round(100 * np.mean([b for _, b in F]), 1)}


def mcnemar_p(Eb, Ev):
    b = sum(1 for x, y in zip(Ev, Eb) if x[0] == "pass" and y[0] != "pass")
    c = sum(1 for x, y in zip(Ev, Eb) if x[0] != "pass" and y[0] == "pass")
    n = b + c
    if n == 0:
        return 1.0
    return float(sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n)


def mw_less_p(a, b):
    """One-sided Mann-Whitney (normal approx): P that a's days are not shorter than b's."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) == 0 or len(b) == 0:
        return 1.0
    allv = np.r_[a, b]
    ranks = pd.Series(allv).rank().to_numpy()
    U = ranks[:len(a)].sum() - len(a) * (len(a) + 1) / 2
    mu, sd = len(a) * len(b) / 2, math.sqrt(len(a) * len(b) * (len(a) + len(b) + 1) / 12)
    z = (U - mu) / sd
    return float(0.5 * (1 + math.erf(z / math.sqrt(2))))


def sign_p(Fb, Fv):
    d = [fv[0] - fb[0] for fb, fv in zip(Fb, Fv)]
    up, dn = sum(x > 1e-9 for x in d), sum(x < -1e-9 for x in d)
    n = up + dn
    if n == 0:
        return 1.0
    return float(sum(math.comb(n, k) for k in range(up, n + 1)) / 2 ** n)


# ------------------------------------------------------------------ main
def main(n=N):
    t0 = time.time()
    t, s = load()
    match = {b: t[t.bot == b]["match"].value_counts().to_dict() for b in ("lit", "atlas")}
    sess, days, hist = build(t, s)
    sidx = {p: [i for i, d in enumerate(sess) if pd.Timestamp(a) <= d <= pd.Timestamp(z)] for p, (a, z) in PERIODS.items()}
    # same rng draw order as mc.run_periods (eval paths then funded paths, period by period) -> reproduces combine_1207
    idx = {}
    for port in PORTS:
        rng = np.random.default_rng(SEED)
        for p in PERIODS:
            ns = len(sidx[p])
            ev = [block_indices(H_EVAL, ns, rng, 5) for _ in range(n)]
            fu = [block_indices(H_FUND, ns, rng, 5) for _ in range(n)]
            idx[(port, p)] = (ev, fu)
    out = {"design": "research/smartmm-2026-12-08/DESIGN.md (commit 410c04c)", "n_paths": n, "match": match,
           "baseline_check": {}, "cells": {}, "stream": {}, "mc": {}}
    raw = {}
    for port, (bots, acct) in PORTS.items():
        r = mc.RULES[acct]
        orders = ["golden", "time"] if port == "C" else ["golden"]
        for order in orders:
            key = f"{port}" + ("-time" if order == "time" else "")
            for v in [None] + [v for v, ps in VARIANTS.items() if port in ps.split()]:
                if port == "C" and order == "golden" and v is not None:
                    continue                              # C variants run in entry-time order against C-time
                name = f"{key}:{v or 'base'}"
                out["mc"][name], out["stream"][name] = {}, {}
                for p in PERIODS:
                    E, F = run_cell(days, idx[(port, p)], sidx[p], r, bots, order, v, hist, acct)
                    raw[(name, p)] = (E, F)
                    out["mc"][name][p] = summarise(E, F, r, acct)
                    out["stream"][name][p] = stream(days, sidx[p], bots, order, v, hist, acct)
                print(f"{name} {time.time() - t0:.0f}s", file=sys.stderr)
    # reproduction of FINAL_REPORT section 3 (golden order)
    ref = json.load(open(os.path.join(mc.GOLDEN, "mc_combine_1207.json")))
    names = {"A:base": "LIT on Builder 50K", "B:base": "ATLAS on Builder 25K", "C:base": "LIT+ATLAS one Builder 50K"}
    for nm, rn in names.items():
        for p in ("2021-24", "2025", "2026H1", "2026Jul-Oct16"):
            a, b = out["mc"][nm][p], ref.get(rn, {}).get(p, {})
            out["baseline_check"][f"{nm} {p}"] = {k: (a.get(k2), b.get(k)) for k, k2 in
                                                  (("pass_pct", "pass_pct"), ("fail_pct", "fail_pct"), ("med_days", "med_days"),
                                                   ("funded_usd_mo", "funded_usd_mo"), ("blown_6mo_pct", "blown_6mo_pct"))}
    # verdicts
    cells = []
    for v, ps in VARIANTS.items():
        for port in ps.split():
            bkey = "C-time:base" if port == "C" else f"{port}:base"
            vkey = f"C-time:{v}" if port == "C" else f"{port}:{v}"
            ok, ps_ = True, []
            detail = {}
            for p in REQUIRED[port]:
                Eb, Fb = raw[(bkey, p)]
                Ev, Fv = raw[(vkey, p)]
                mb, mv = out["mc"][bkey][p], out["mc"][vkey][p]
                sb, sv = out["stream"][bkey][p], out["stream"][vkey][p]
                if v == "V6":
                    good = mv["funded_usd_mo"] > mb["funded_usd_mo"] and mv["blown_6mo_pct"] <= mb["blown_6mo_pct"] + 1.0
                    pv = sign_p(Fb, Fv)
                    how = "funded $"
                else:
                    dpass = mv["pass_pct"] - mb["pass_pct"]
                    if dpass >= 2.0:
                        how, pv, good = "pass", mcnemar_p(Eb, Ev), True
                    elif abs(dpass) < 1.0 and mv["med_days"] is not None and mb["med_days"] is not None \
                            and mv["med_days"] <= mb["med_days"] - 2:
                        how, good = "speed", True
                        pv = mw_less_p([k for s_, k, _ in Ev if s_ == "pass"], [k for s_, k, _ in Eb if s_ == "pass"])
                    else:
                        how, pv, good = "none", mcnemar_p(Eb, Ev), False
                    good = good and sv["max_dd_usd"] <= 1.02 * sb["max_dd_usd"] + 1 and mv["mc_eval_dd_med"] <= 1.02 * mb["mc_eval_dd_med"] + 1
                ok = ok and good
                ps_.append(pv)
                detail[p] = {"rule_met": bool(good), "how": how, "p": round(pv, 4)}
            cells.append({"cell": f"{v} {port}", "variant": v, "port": port, "base": bkey, "key": vkey, "rules_met": ok,
                          "p": max(ps_), "splits": detail})
    h = holm([c["p"] for c in cells])
    for c, pa, rj in zip(cells, h["p_adj"], h["reject"]):
        c["holm_p"] = round(pa, 4)
        c["WIN"] = bool(c["rules_met"] and rj)
        c["p"] = round(c["p"], 4)
        out["cells"][c["cell"]] = c
    # POST-HOC diagnostics (not pre-registered, not in Holm): which half of V4 does the work?
    # V4a = only "no new entry once today's closed P&L already reaches the eval target"; V4b = only the size-down near the target
    out["diagnostics_posthoc"] = {}
    for port in ("A", "B"):
        bots, acct = PORTS[port]
        for v in ("V4a", "V4b"):
            for p in ("2026H1", "2026Jul-Oct16", "2021-25"):
                E, F = run_cell(days, idx[(port, p)], sidx[p], mc.RULES[acct], bots, "golden", v, hist, acct)
                out["diagnostics_posthoc"][f"{port}:{v} {p}"] = summarise(E, F, mc.RULES[acct], acct)
    out["n_cells"] = len(cells)
    out["wins"] = [c["cell"] for c in cells if c["WIN"]]
    out["cpu_s"] = round(time.time() - t0)
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print(json.dumps({"wins": out["wins"], "match": match, "cpu_s": out["cpu_s"]}))
    return out


if __name__ == "__main__":
    main(int(os.environ.get("SMARTMM_N", N)))
