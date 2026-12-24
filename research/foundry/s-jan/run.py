"""s-jan: January odds with an add-on strategy next to ATLAS (PREREG.md, committed before any run). Paper research only.

    python -X utf8 research/foundry/s-jan/run.py [--n 2000]
Reuses research/foundry/s-size/run.py as a module (load, day_table, Funded, Eval, Gate, NOW, JAN_POOLS, paths of run_jan).
Adds an event-ordered day (entries/exits by time, open risk reserved, joint open-loss check) so overlapping add-on trades are
sized and checked honestly. With ATLAS alone it must equal s-size run_jan's A20 funded cell (checked and stored as "repro").
Writes results.json. Changes nothing live.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDRY = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(FOUNDRY))
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("ssize_run", os.path.join(FOUNDRY, "s-size", "run.py"))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
ES, block_indices = S.ES, S.block_indices

SLIP_USD = 2.0          # 4 ticks a trade = 1 point = $2 a micro (s-fills: ~4 ticks per ATLAS signal)
MAX_DAY = 2             # max trades a day per strategy (live ATLAS rule)

SOURCES = {             # strategy -> (file, kind, member filter)
    "BOOK-B": ("s-freq/trades_BOOK-B_250.csv.gz", "freq", None),
    "O5": ("s-combo/book_trades.csv", "combo", "O5"),
    "S4-5m": ("s-combo/book_trades.csv", "combo", "S4-5m"),
    "ACDC": ("s-combo/book_trades.csv", "combo", "ACDC"),
    "R2-A": ("s-freq/trades_R2-A_250.csv.gz", "freq", None),
    "R5-B": ("s-freq/trades_R5-B_250.csv.gz", "freq", None),
    "OD-N": ("s-opendrive-fwd/trades_od.csv.gz", "mae", None),
    "ORB-C": ("../discretion/d-native/trades/ORB-C_native.csv.gz", "mae", None),
}
CANDS = {               # cell -> add-on strategies (decision set first, then sensitivity)
    "ATLAS alone": [],
    "+ BOOK-B": ["BOOK-B"],
    "+ A- (O5+S4+ACDC)": ["O5", "S4-5m", "ACDC"],
    "+ R2-A + R5-B": ["R2-A", "R5-B"],
    "+ Opening drive": ["OD-N"],
    "+ Crabel ORB": ["ORB-C"],
    "+ R2-A only (sens)": ["R2-A"],
    "+ R5-B only (sens)": ["R5-B"],
}
DECISION = ["+ BOOK-B", "+ A- (O5+S4+ACDC)", "+ R2-A + R5-B", "+ Opening drive", "+ Crabel ORB"]


# ------------------------------------------------------------------ inputs
def load_addon(name):
    path, kind, mem = SOURCES[name]
    t = pd.read_csv(os.path.join(FOUNDRY, path))
    if mem:
        t = t[t.member == mem].copy()
    t["su"] = t.risk_pts * S.PV + S.COMM
    if kind == "combo":                        # r = net $ / (stop pts x $2 x qty): per micro = r x stop x $2
        t["u1"] = t.r * t.risk_pts * S.PV
        t["qb"] = np.maximum(1, np.floor(250.0 / t.su)).astype(int)
    else:
        t["u1"] = t.usd / t.qty
        t["qb"] = np.maximum(1, t.qty.round()).astype(int)
    dflt = np.minimum(t.u1.values, -0.5 * t.su.values)
    if kind == "mae":                          # mae in points (negative), per micro incl. commission
        mu = t.mae.values * S.PV - S.COMM
        mu = np.where(np.isnan(mu), dflt, mu)
    else:
        mu = dflt
    t["mu"] = np.minimum(mu, np.minimum(t.u1.values, 0.0))
    t = t.sort_values(["day", "entry_t"]).reset_index(drop=True)
    keep, last_exit, cnt = [], {}, {}
    for r in t.itertuples():                   # 1 position at a time, max 2 a day per strategy
        if r.entry_t < last_exit.get(r.day, -1) or cnt.get(r.day, 0) >= MAX_DAY:
            keep.append(False)
            continue
        keep.append(True)
        last_exit[r.day] = r.exit_t
        cnt[r.day] = cnt.get(r.day, 0) + 1
    raw = len(t)
    t = t[keep].copy()
    h1 = t[(t.day >= "2026-01-01") & (t.day <= "2026-06-30")]
    R = (h1.u1 / h1.su)[lambda x: x > 0.3]
    if len(R) < 5:
        R = (t.u1 / t.su)[lambda x: x > 0.3]
    t["mw"] = float(R.median())
    return t, raw - len(t)


def build_days(pool, adds, slip, instant=False):
    """per session: list of (entry_t, exit_t, strategy, tr9) sorted by entry; tr9 = s-size's trade tuple.
    instant=True: exit := entry (each trade closes before the next opens) = s-size's sequential booking, for the code check."""
    t, sess, medw = S.load(True)
    a, z = S.JAN_POOLS[pool]
    _, ss = S.day_table(t.iloc[:0], sess, a, z, medw)
    pos = {d: i for i, d in enumerate(ss)}
    days = [[] for _ in ss]
    sl = SLIP_USD if slip else 0.0
    at = t[t.bot == "atlas"]
    for r in at.itertuples():
        i = pos.get(r.day)
        if i is None:
            continue
        u1, su = float(r.usd) - sl, float(r.su)
        tr = ("atlas", su, u1, int(r.qty_base), medw["atlas"], u1 / su, int(r.lit_stop), float(r.mu) - sl, int(r.Index))
        days[i].append((int(r.entry_t), int(r.entry_t) if instant else int(r.exit_t), "ATLAS", tr))
    info = {}
    for nm in adds:
        x, dropped = load_addon(nm)
        off = 0
        for j, r in enumerate(x.itertuples()):
            i = pos.get(r.day)
            if i is None:
                off += a <= r.day <= z
                continue
            u1, su = float(r.u1) - sl, float(r.su)
            tr = ("atlas", su, u1, int(r.qb), float(r.mw), u1 / su, 0, float(r.mu) - sl, 10_000_000 + j)
            days[i].append((int(r.entry_t), int(r.exit_t), nm, tr))
        w = x[(x.day >= a) & (x.day <= z)]
        info[nm] = {"trades_in_pool": int(len(w)), "per_week": round(len(w) / (len(ss) / 5.0), 2),
                    "net_per_micro": round(float(w.u1.sum()), 0), "net_at_250": round(float((w.u1 / w.su * 250).sum()), 0),
                    "dropped_2a_day_or_overlap": int(dropped), "off_session": int(off),
                    "median_stop_usd": round(float(w.su.median()), 0) if len(w) else None}
    for d in days:
        d.sort(key=lambda e: (e[0], e[1]))
    return days, ss, info


# ------------------------------------------------------------------ event-ordered day for one account
def run_day(acc, recs, count=None):
    open_ = []                                 # (exit_t, q, tr, strategy)

    def close(o):
        _, q, tr, _s = o
        acc.dp += q * tr[2]
        if acc.dp <= -acc.A["daily"]:
            acc.stop = True

    for ent, ext, nm, tr in recs:
        open_.sort(key=lambda o: o[0])
        while open_ and open_[0][0] <= ent:
            close(open_.pop(0))
        if acc.stop or acc.dead:
            continue
        reserve = sum(q * o_tr[1] for _, q, o_tr, _s in open_)
        prev = acc.stop
        acc.dp -= reserve
        q = acc.want(tr)
        acc.dp += reserve
        if reserve > 0:
            acc.stop = prev
        if q < 1:
            continue
        worst = acc.bal + acc.dp + sum(oq * o_tr[7] for _, oq, o_tr, _s in open_) + q * tr[7]
        if worst <= acc.floor + 1e-9:          # joint open loss reaches the floor: account gone (s-funded fix)
            acc.dp = acc.floor - acc.bal
            acc.dead = acc.stop = True
            acc.traded = True
            return
        acc.traded = True
        open_.append((ext, q, tr, nm))
        if count is not None:
            count[nm != "ATLAS"] += 1
    for o in sorted(open_, key=lambda o: o[0]):
        close(o)


# ------------------------------------------------------------------ January cells
def cell(args):
    pool, cand, slip, n = args[:4]
    instant = len(args) > 4 and args[4]
    days, ss, info = build_days(pool, CANDS[cand], slip, instant)
    rng = np.random.default_rng(S.SEED + 1)                    # = s-size run_jan paths
    IJ = [block_indices(S.JAN_N, len(ss), rng, 5) for _ in range(n)]
    out = {"addon": info}
    # funded A20, from today's state exactly as s-size run_jan
    V = S.vparams("A20")
    r1 = bl = 0
    own, cnt_at, cnt_add, dpay = [], [], [], []
    for idx in IJ:
        g = S.Gate()
        f = S.Funded(ES.ACCTS["B25"], V, g, "B25")
        f.bal, f.peak, f.k, f.first_k = 429.18, 882.96, 30, 1
        f.cyc_pnl, f.cyc_best, f.cyc_days, f.since = 429.18, 676.1, 20, 429.18
        got, c, first = 0.0, [0, 0], None
        for k, i in enumerate(idx):
            f.begin(k // 5)
            run_day(f, days[i], c)
            ev, x = f.end()
            got += x
            if x and first is None:
                first = k + 1
            if ev is None and f.bal - min(f.peak - 1000, 100.0) < 100:
                ev = "lost"
            if ev == "lost":
                bl += 1
                break
        r1 += f.npay >= 1
        own.append(got)
        cnt_at.append(c[0])
        cnt_add.append(c[1])
        if first:
            dpay.append(first)
    out["funded"] = {"p_first_payout": round(r1 / n, 4), "p_blown": round(bl / n, 4), "blown_paths": bl,
                     "owner_usd": round(float(np.mean(own)), 1), "atlas_trades": round(float(np.mean(cnt_at)), 2),
                     "addon_trades": round(float(np.mean(cnt_add)), 2),
                     "median_session_first_payout": int(np.median(dpay)) if dpay else None}
    # evals: LIVE eval sizing, ATLAS (+ add-on) only, LIT paused
    V = S.vparams("LIVE")
    out["evals"] = {}
    for name, (acc, st) in S.NOW.items():
        pas = blw = 0
        for idx in IJ:
            g = S.Gate()
            e = S.Eval(acc, V, g, bal=st["bal"], peak=st["peak"], best=st["best"], days=5)
            for k, i in enumerate(idx):
                e.begin(k // 5)
                run_day(e, days[i])
                r = e.end()
                if r == "pass":
                    pas += 1
                    break
                if r in ("fail", "stuck"):
                    blw += 1
                    break
        out["evals"][name] = {"p_pass": round(pas / n, 4), "p_blown": round(blw / n, 4)}
    return pool, cand, slip, out


def repro(args):
    pool, n = args
    return pool, S.run_jan((pool, n))[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args()
    t0 = time.time()
    jobs = [(p, c, s, a.n) for p in S.JAN_POOLS for s in (False, True) for c in CANDS]
    with Pool(4) as pl:
        rp = pl.map_async(repro, [(p, a.n) for p in S.JAN_POOLS])
        ck = pl.map_async(cell, [(p, "ATLAS alone", False, a.n, True) for p in S.JAN_POOLS])
        res = pl.map(cell, jobs)
        REP = dict(rp.get())
        CK = {x[0]: x[3]["funded"] for x in ck.get()}
    R = {}
    for pool, cand, slip, out in res:
        R.setdefault("slip4" if slip else "base", {}).setdefault(pool, {})[cand] = out
    repro_cells = {p: {k: v for k, v in REP[p].items() if k.endswith("ATLAS funded")} for p in REP}
    # code check: event engine, ATLAS alone, exit := entry (no overlap) == unchanged s-size run_jan A20 funded cell
    eq = {p: (round(CK[p]["p_first_payout"], 3) == REP[p]["A20|ATLAS funded"]["p_first_payout"] and
              round(CK[p]["p_blown"], 3) == REP[p]["A20|ATLAS funded"]["p_blown"] and
              round(CK[p]["owner_usd"]) == REP[p]["A20|ATLAS funded"]["owner_usd"]) for p in REP}
    verdict = {}
    for c in DECISION:
        d = {}
        for p in S.JAN_POOLS:
            b, x = R["base"][p]["ATLAS alone"]["funded"], R["base"][p][c]["funded"]
            d[p] = {"d_first_payout_pts": round(100 * (x["p_first_payout"] - b["p_first_payout"]), 1),
                    "d_blown_paths": x["blown_paths"] - b["blown_paths"], "d_owner_usd": round(x["owner_usd"] - b["owner_usd"], 1)}
        ok = all(d[p]["d_first_payout_pts"] >= 5 and d[p]["d_blown_paths"] <= 0 and d[p]["d_owner_usd"] > 0 for p in d)
        s4 = {p: round(100 * (R["slip4"][p][c]["funded"]["p_first_payout"] - R["slip4"][p]["ATLAS alone"]["funded"]["p_first_payout"]), 1)
              for p in S.JAN_POOLS}
        verdict[c] = {"diff": d, "card": ok, "slip4_d_first_payout_pts": s4}
    out = {"made": "2026-12-24", "prereg": "13759a93", "n": a.n, "seed": S.SEED + 1, "sessions": S.JAN_N, "pools": S.JAN_POOLS,
           "repro_s_size_run_jan": repro_cells, "check_instant_exit_atlas_alone": CK,
           "event_code_equals_s_size_when_no_overlap": eq, "results": R,
           "verdict": verdict, "secs": round(time.time() - t0)}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    print("done", round(time.time() - t0), "s; repro equal:", eq, "; cards:", [c for c, v in verdict.items() if v["card"]])


if __name__ == "__main__":
    main()
