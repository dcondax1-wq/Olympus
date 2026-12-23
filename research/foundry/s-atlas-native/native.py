"""s-atlas-native: re-manage ATLAS's fixed entries (template vs practitioner-native exits). PREREG.md (d3853299). Research only.

    python -X utf8 research/foundry/s-atlas-native/native.py check     # template replication vs s-live-cg1 route check
    python -X utf8 research/foundry/s-atlas-native/native.py run       # every arm, book, CG-1, MFFU -> results.json
"""
from __future__ import annotations

import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CG = os.path.join(ROOT, "research", "foundry", "s-live-cg1")
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True

ET = ZoneInfo("America/New_York")
TICK, COMM, RISK = 0.25, 1.90, 250.0
BEO = 1.25
PER = [("2021-10..2025-12", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"),
       ("2026Jul1-Oct16", "2026-07-01", "2026-10-16"), ("FRESH Oct17-Dec17", "2026-10-17", "2026-12-22")]
START, END = "2021-10-18", "2026-12-22"
WIN = {"EMA": [(180, 565)], "MD": [(120, 295), (570, 655)], "SR": [(570, 715)]}   # entry-bar ET minutes (PREREG placebo)
MEMBERS = ("EMA", "MD", "SR")
ARMS = {"EMA": ("T", "A", "B"), "MD": ("T", "A", "B"), "SR": ("T", "A", "B")}


# ------------------------------------------------------------------------------------------------ bars + indicators
def _ema(x, n):
    a = 2.0 / (n + 1)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def _atr(h, l, c, n):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = np.empty_like(tr)
    out[0] = tr[0]
    for i in range(1, len(tr)):
        out[i] = out[i - 1] + (tr[i] - out[i - 1]) / n
    return out


class Bars:
    def __init__(self, sym):
        df = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_5m.csv"))
        self.t = df.time.to_numpy(np.int64)
        self.o, self.h, self.l, self.c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        et = pd.to_datetime(self.t, unit="s", utc=True).tz_convert(ET)
        self.mod = (et.hour * 60 + et.minute).to_numpy()
        self.day = (et + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
        h, l, c = self.h, self.l, self.c
        self.atr14, self.atr22 = _atr(h, l, c, 14), _atr(h, l, c, 22)
        self.e21, self.e22, self.e26 = _ema(c, 21), _ema(c, 22), _ema(c, 26)
        macd = _ema(c, 12) - _ema(c, 26)
        self.hist = macd - _ema(macd, 9)
        # 15m clock bars: value known at the 5m bar that ends a 15m period
        q = (self.t // 900)
        last = np.r_[q[1:] != q[:-1], True]
        idx = np.flatnonzero(last)
        c15 = c[idx]
        e21_15, e50_15 = _ema(c15, 21), _ema(c15, 50)
        self.end15 = last & ((self.t + 300) % 900 == 0)
        self.tr15 = np.full(len(c), np.nan)                     # ema21 - ema50 on 15m, at 15m-closing 5m bars
        self.tr15[idx] = e21_15 - e50_15
        # session (trading day from 18:00) running high / low BEFORE each bar
        n = len(c)
        self.shi, self.slo = np.full(n, np.nan), np.full(n, np.nan)
        hi = lo = np.nan
        for i in range(n):
            if i == 0 or self.day[i] != self.day[i - 1]:
                hi = lo = np.nan
            self.shi[i], self.slo[i] = hi, lo
            hi = h[i] if not np.isfinite(hi) else max(hi, h[i])
            lo = l[i] if not np.isfinite(lo) else min(lo, l[i])
        self.pos = {int(x): i for i, x in enumerate(self.t)}
        self.one = None
        if sym == "NQ":
            d1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
            self.one = {k: d1[k].to_numpy(float) for k in ("open", "high", "low", "close")}
            self.one["t"] = d1.time.to_numpy(np.int64)
            e1 = pd.to_datetime(self.one["t"], unit="s", utc=True).tz_convert(ET)
            self.one["mod"] = (e1.hour * 60 + e1.minute).to_numpy()
            self.one["day"] = (e1 + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()


# ------------------------------------------------------------------------------------------------ one trade
def _path(B, k, use1):
    """exec bars from 5m index k (entry bar) to the last bar before 15:55 of that day.
    returns (o, h, l, c, close5) where close5[i] = 5m index that closes at the end of exec bar i (-1 = none)."""
    day = B.day[k]
    if use1 and B.one is not None and B.t[k] >= B.one["t"][0] + 86400:
        O = B.one
        j = int(np.searchsorted(O["t"], B.t[k]))
        if j < len(O["t"]) and O["t"][j] == B.t[k]:
            z = j
            while z < len(O["t"]) and O["day"][z] == day and O["mod"][z] < 955 and O["mod"][z] >= 0:
                if O["mod"][z] >= 955:
                    break
                z += 1
            sl = slice(j, z)
            tt = O["t"][sl]
            c5 = np.full(len(tt), -1, np.int64)
            for i, x in enumerate(tt):
                if (x + 60) % 300 == 0:
                    kk = B.pos.get(int(x + 60 - 300))
                    if kk is not None:
                        c5[i] = kk
            return O["open"][sl], O["high"][sl], O["low"][sl], O["close"][sl], c5, tt, 60
    z = k
    while z < len(B.t) and B.day[z] == day and B.mod[z] < 955:
        z += 1
    sl = slice(k, z)
    return B.o[sl], B.h[sl], B.l[sl], B.c[sl], np.arange(k, z, dtype=np.int64), B.t[sl], 300


def sim(B, mem, arm, k, dr, e, stop, tgt, use1, pv):
    """one trade, one arm. -> (usd per micro, exit_t index offset kind, legs pts) ; None if no bars."""
    o, h, l, c, c5, tt, step = _path(B, k, use1)
    n = len(o)
    if n == 0:
        return None
    risk = (e - stop) * dr
    if risk <= 0:
        return None
    # direction space
    if dr > 0:
        H, L, O, C = h, l, o, c
    else:
        H, L, O, C = -l, -h, -o, -c
    E, SP = e * dr, stop * dr
    T1 = T2 = None
    tc = mem in ("MD", "SR")
    be_trig = None
    chand = trend15 = ema_close = hist_exit = chan = False
    if arm == "T":
        T2 = tgt * dr if tgt is not None and np.isfinite(tgt) else None
        if mem == "EMA":
            be_trig = 1.0
    elif mem == "EMA" and arm == "A":
        pre = float(np.max(B.h[max(0, k - 24):k])) if dr > 0 else -float(np.min(B.l[max(0, k - 24):k]))
        T1 = max(pre, E + risk)
        chand = trend15 = True
    elif mem == "EMA" and arm == "B":
        ema_close = True
    elif mem == "MD" and arm == "A":
        T1 = max(B.e26[k - 1] * dr, E + risk)
        chan = True
        T2 = max(T1, (B.e22[k - 1] + dr * 2.5 * B.atr22[k - 1]) * dr)
    elif mem == "MD" and arm == "B":
        hist_exit = True
    elif mem == "SR":
        hi, lo = B.shi[k], B.slo[k]
        if not (np.isfinite(hi) and np.isfinite(lo)):
            hi, lo = B.h[k - 1], B.l[k - 1]
        opp = hi * dr if dr > 0 else -lo
        mid = (hi + lo) / 2 * dr
        if arm == "A":
            T1 = max(mid, E + risk)
            T2 = opp if opp > T1 else None
        else:
            T2 = max(opp, E + 1.5 * risk)
    if T1 is not None and T2 is None and arm == "A" and mem == "SR":
        T2, T1 = T1, None                                     # all at the half's level
    rem, legs = 1.0, 0.0
    cur = SP
    hh = E
    mfe = 0.0
    tc_done = not tc
    moved = False
    cut = False
    pend = None                                               # exit at next open (signal / cut)
    fill_t = 0
    hist_seen = False
    if hist_exit:
        hist_seen = (B.hist[k - 1] * dr) > 0
    kind = None
    ex = None
    i = 0
    for i in range(n):
        if pend:
            ex, kind = O[i] - TICK, pend
            break
        if L[i] <= cur:
            ex = min(O[i], cur) - TICK if i > 0 else cur - TICK
            kind = "BE" if moved else ("TRAIL" if cur > SP else "STOP")
            break
        if T1 is not None and rem == 1.0 and H[i] >= T1:
            legs += 0.5 * ((max(O[i], T1) if i > 0 else T1) - E)
            rem = 0.5
            if E + BEO > cur:
                cur = E + BEO
            moved = True
        if T2 is not None and H[i] >= T2:
            ex, kind = (max(O[i], T2) if i > 0 else T2), "TARGET"
            break
        mfe = max(mfe, (H[i] - E) / risk)
        hh = max(hh, H[i])
        if i == n - 1:
            ex, kind = C[i] - TICK, "FLAT"
            break
        # 15-minute check (exec bar ends >= fill + 15 min)
        if not tc_done and (i + 1) * step >= 900:
            tc_done = True
            if not moved and mfe < 0.5 and C[i] < E - 0.3 * risk:
                pend = "CUT"
                continue
        if be_trig is not None and not moved and H[i] - E >= be_trig * risk:
            cur, moved = max(cur, E + BEO), True
        kk = c5[i]
        if kk >= 0:                                           # a 5m bar closed: indicator rules
            if chand:
                cs = hh - 3.0 * B.atr14[kk]
                if cs > cur:
                    cur = cs
            if trend15 and B.end15[kk] and np.isfinite(B.tr15[kk]) and B.tr15[kk] * dr < 0:
                pend = "TREND"
            if ema_close and (B.c[kk] - B.e21[kk]) * dr < 0:
                pend = "EMA21"
            if hist_exit:
                hv = B.hist[kk] * dr
                if hv > 0:
                    hist_seen = True
                elif hist_seen and hv < 0:
                    pend = "HIST"
            if chan:
                T2 = max(T1 if rem == 1.0 else E + risk, (B.e22[kk] + dr * 2.5 * B.atr22[kk]) * dr)
    if ex is None:
        ex, kind = C[-1] - TICK, "FLAT"
    pts = legs + rem * (ex - E)
    return pts * pv - COMM, int(tt[i]) + step, kind


# ------------------------------------------------------------------------------------------------ trade sets
def load_entries(name):
    d = json.load(open(os.path.join(CG, "runs", f"atlas_{name}.json")))
    out = []
    for m in MEMBERS:
        for t in d[m]:
            if t.get("risk_pts") and t["risk_pts"] > 0:
                out.append({**t, "mem": m})
    return sorted(out, key=lambda x: x["entry_t"])


def run_set(B, rows, mem, arm, pv, use1=True):
    res = []
    for t in rows:
        if t["mem"] != mem:
            continue
        k = B.pos.get(int(t["entry_t"]))
        if k is None:
            continue
        r = sim(B, mem, arm, k, int(t["dir"]), float(t["entry"]), float(t["stop"]),
                None if t.get("target") is None else float(t["target"]), use1 and mem == "MD", pv)
        if r is None:
            continue
        usd, xt, kind = r
        res.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": xt,
                    "mem": mem, "dir": int(t["dir"]), "risk_pts": float(t["risk_pts"]), "usd": usd, "kind": kind,
                    "q": max(1, math.floor(RISK / (float(t["risk_pts"]) * pv)))})
    for x in res:
        x["usd250"] = x["usd"] * x["q"]
    return res


def one_position(rows):
    rows = sorted(rows, key=lambda t: t["entry_t"])
    busy, out = 0, []
    for t in rows:
        if t["entry_t"] < busy:
            continue
        out.append(t)
        busy = t["exit_t"]
    return out


def pstats(rows, a, z, name):
    x = [r for r in rows if a <= r["day"] <= z]
    v = np.array([r["usd250"] for r in sorted(x, key=lambda r: r["entry_t"])], float)
    days = (pd.Timestamp(z) - pd.Timestamp(max(a, START))).days + 1
    cum = np.cumsum(v)
    dd = float(np.max(np.maximum.accumulate(np.r_[0, cum]) - np.r_[0, cum])) if len(v) else 0.0
    w, lo = v[v > 0].sum(), -v[v < 0].sum()
    return {"name": name, "trades": int(len(v)), "per_week": round(len(v) / (days / 7), 2),
            "pf": round(float(w / lo), 2) if lo > 0 else None, "net": round(float(v.sum()), 0),
            "usd_month": round(float(v.sum()) / (days / 30.44), 0), "max_dd": round(dd, 0),
            "win_pct": round(100 * float((v > 0).mean()), 1) if len(v) else None}


def periods(rows):
    return [pstats(rows, a, z, n) for n, a, z in PER]



# ------------------------------------------------------------------------------------------------ placebo (own simulator)
_PB = {}


def _pb_init():
    if "B" not in _PB:
        _PB["B"] = Bars("NQ")
    return _PB["B"]


def pl_sim(B, rows, mem, arm, mode, rng):
    """rows of one member; mode None (actual, entry at the bar open + 1 tick), 'side' or 'time'. -> list of trade dicts"""
    out = []
    for t in rows:
        k = B.pos.get(int(t["entry_t"]))
        if k is None:
            continue
        dr = int(t["dir"])
        if mode == "side":
            dr = 1 if rng.random() < 0.5 else -1
        elif mode == "time":
            d = B.day[k]
            a = k
            while a > 0 and B.day[a - 1] == d:
                a -= 1
            z = k
            while z + 1 < len(B.t) and B.day[z + 1] == d:
                z += 1
            cand = [i for i in range(a + 1, z + 1) if any(lo <= B.mod[i] <= hi for lo, hi in WIN[mem])]
            if cand:
                k = cand[int(rng.integers(len(cand)))]
        rp = float(t["risk_pts"])
        tp = None if t.get("target") is None else abs(float(t["target"]) - float(t["entry"]))
        e = B.o[k] + dr * TICK
        r = sim(B, mem, arm, k, dr, e, e - dr * rp, None if tp is None else e + dr * tp, mem == "MD", 2.0)
        if r is None:
            continue
        q = max(1, math.floor(RISK / (rp * 2.0)))
        out.append({"day": B.day[k], "entry_t": int(B.t[k]), "exit_t": r[1], "usd250": r[0] * q})
    return out


def pl_job(args):
    """(arms {mem: arm}, rows by mem, mode, seed, nshuf) -> (actual net, [shuffled nets]) for the book of those members"""
    arms, rows, mode, seed, nshuf = args
    B = _pb_init()
    rng = np.random.default_rng(seed)

    def book(md):
        allr = []
        for m, a in arms.items():
            allr += pl_sim(B, rows[m], m, a, md, rng)
        bk = one_position(allr) if len(arms) > 1 else allr
        return float(sum(x["usd250"] for x in bk if START <= x["day"] <= END))
    act = book(None)
    return act, [book(mode) for _ in range(nshuf)]


def placebo(pool, arms, rows, nshuf=200, seed=7):
    res = {}
    for mode in ("side", "time"):
        chunks = [(arms, rows, mode, seed * 1000 + i + (0 if mode == "side" else 500), nshuf // 4) for i in range(4)]
        outs = list(pool.map(pl_job, chunks))
        act = outs[0][0]
        sh = [x for o in outs for x in o[1]]
        res[mode] = {"actual": round(act, 0), "p": round((1 + sum(x >= act for x in sh)) / (len(sh) + 1), 4),
                     "shuffle_median": round(float(np.median(sh)), 0)}
    return res


# ------------------------------------------------------------------------------------------------ main run
def load_sprop():
    import importlib.util
    if "SP" not in _PB:
        spec = importlib.util.spec_from_file_location("sprop_run", os.path.join(ROOT, "research", "foundry", "s-prop", "run.py"))
        SP = importlib.util.module_from_spec(spec)
        sys.modules["sprop_run"] = SP
        spec.loader.exec_module(SP)
        _PB["SP"] = SP
    return _PB["SP"]


def mffu_job(job):
    return load_sprop().sim_cell(job)


def main():
    from tools.quant import harness as H
    sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "s-gatecheck"))
    import rescore as G
    SP = load_sprop()
    npl = int(os.environ.get("NPL", "200"))
    paths = int(os.environ.get("PATHS", "2000"))
    B = Bars("NQ")
    BE = Bars("ES")
    sets = {"NQ_1.0": load_entries("NQ_1.0"), "NQ_0.8": load_entries("NQ_0.8"), "NQ_1.25": load_entries("NQ_1.25")}
    es_ent = load_entries("ES_1.0")
    cal = [d.strftime("%Y-%m-%d") for d in pd.to_datetime(H.day_table("NQ").index)]
    cal = [d for d in cal if START <= d <= END]
    T = {}                                                    # (set, mem, arm) -> rows
    for sn, ent in sets.items():
        for m in MEMBERS:
            for a in ARMS[m]:
                T[(sn, m, a)] = run_set(B, ent, m, a, 2.0)
    for m in MEMBERS:
        for a in ARMS[m]:
            T[("ES", m, a)] = run_set(BE, es_ent, m, a, 5.0, use1=False)
    # ES replication of the template
    esrep = {}
    for m in MEMBERS:
        src = {int(t["entry_t"]): t for t in es_ent if t["mem"] == m}
        dif = [abs((x["usd"] + COMM) / 5.0 - src[x["entry_t"]]["pts"]) for x in T[("ES", m, "T")]]
        esrep[m] = round(float(np.mean(np.array(dif) > 0.5)), 3)
    # books
    h1 = {m: max(("A", "B"), key=lambda a: pstats(T[("NQ_1.0", m, a)], "2026-01-01", "2026-06-30", "")["net"]) for m in MEMBERS}
    BOOKS = {"TEMPLATE": {m: "T" for m in MEMBERS}, "NATIVE-A": {m: "A" for m in MEMBERS},
             "NATIVE-B": {m: "B" for m in MEMBERS}, "BEST-MIX": h1}
    strat = {}
    for m in MEMBERS:
        for a in ARMS[m]:
            strat[f"{m}-{a}"] = ({m: a}, False)
    for b, arms in BOOKS.items():
        strat[b] = (arms, True)
    res = {"made": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "prereg": "d3853299", "best_mix_pick_h1": h1,
           "es_template_replication_share_off": esrep, "strategies": {}}
    pool = ProcessPoolExecutor(4)
    rows_by_mem = {m: [t for t in sets["NQ_1.0"] if t["mem"] == m] for m in MEMBERS}

    def assemble(sn, arms, book):
        allr = []
        for m, a in arms.items():
            allr += T[(sn, m, a)]
        return one_position(allr) if book else sorted(allr, key=lambda r: r["entry_t"])
    mffu_jobs = []
    for name, (arms, book) in strat.items():
        tr = assemble("NQ_1.0", arms, book)
        s = {"id": name, "name": name, "arms": arms, "periods": periods(tr)}
        dly = pd.Series({d: 0.0 for d in cal})
        for x in tr:
            if x["day"] in dly.index:
                dly[x["day"]] += x["usd250"]
        s["dsr_detail"] = H.deflated_sharpe(dly.to_numpy(), 1)
        es = assemble("ES", arms, book)
        s["es"] = {"net_all": round(float(sum(x["usd250"] for x in es)), 0), "trades": len(es)}
        s["neighbours"] = [{"name": f"stop x{k}", "net_2021_25": pstats(assemble(f"NQ_{k}", arms, book), *PER[0][1:], "")["net"]}
                           for k in ("0.8", "1.25")]
        x = [r for r in tr if START <= r["day"] <= END]
        tot = sum(r["usd250"] for r in x)
        mon = {}
        for r in x:
            mon[r["day"][:7]] = mon.get(r["day"][:7], 0.0) + r["usd250"]
        s["month_share_max"] = round(max(mon.values()) / tot, 4) if tot > 0 else None
        pl = placebo(pool, arms, rows_by_mem, npl)
        s["placebo"] = pl
        s["placebo_p_side"], s["placebo_p_time"] = pl["side"]["p"], pl["time"]["p"]
        r = G.cg1(s)
        s["cg1"] = {k: {"ok": ok, "why": w} for k, (ok, w) in r.items()}
        s["cg1_failed"] = [k for k, (ok, _) in r.items() if not ok]
        s["exit_kinds"] = pd.Series([t["kind"] for t in tr]).value_counts().to_dict()
        res["strategies"][name] = s
        print(name, s["cg1_failed"], [p["net"] for p in s["periods"]], pl, flush=True)
        mrows = [{"day": t["day"], "entry_t": t["entry_t"], "r": t["usd"] / (t["risk_pts"] * 2.0), "mae_r": None,
                  "pts": t["risk_pts"], "exit_m": SP.et_min(t["exit_t"])} for t in tr]
        mffu_jobs.append(((name, "ALL"), mrows, SP.calendar(), None, paths, SP.MAE_DEFAULT))
        mffu_jobs.append(((name, "2026"), mrows, SP.calendar(), "2026-01-01", paths, SP.MAE_DEFAULT))
    # live rule: better than the template arm (same entries) in 2021-25, H1, Jul-Oct
    for name, s in res["strategies"].items():
        arms, book = strat[name]
        ref = res["strategies"]["TEMPLATE" if book else f"{list(arms)[0]}-T"]
        better = [s["periods"][i]["net"] > ref["periods"][i]["net"] for i in range(3)]
        s["live_rule"] = {"better_2125_H1_JulOct": better, "pass": all(better) and name not in ("TEMPLATE",) and not name.endswith("-T")}
    for (name, pool_), out in pool.map(mffu_job, mffu_jobs):
        res["strategies"][name].setdefault("mffu", {})[pool_] = out
    pool.shutdown()
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print("done")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "check"
    if what == "run":
        main()
        sys.exit(0)
    B = Bars("NQ")
    ent = load_entries("NQ_1.0")
    if what == "check":
        allr = []
        for m in MEMBERS:
            r = run_set(B, ent, m, "T", 2.0)
            allr += r
            # replication vs the member file's own pts
            src = {int(t["entry_t"]): t for t in ent if t["mem"] == m}
            dif = [abs((x["usd"] + COMM) / 2.0 - src[x["entry_t"]]["pts"]) for x in r]
            print(m, len(r), "mean |pts diff|", round(float(np.mean(dif)), 3), "share > 0.5pt", round(float(np.mean(np.array(dif) > 0.5)), 3))
            for p in periods(r):
                print("  ", p)
        bk = one_position(allr)
        print("BOOK template")
        for p in periods(bk):
            print("  ", p)
