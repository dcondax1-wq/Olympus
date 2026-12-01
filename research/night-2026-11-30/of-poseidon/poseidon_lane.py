"""Lane of-poseidon: 6 pre-registered POSEIDON lane A variants (DESIGN.md). Paper research only; writes only into this folder.
    python -X utf8 run.py            # tick days + bar twin -> results.json
"""
from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import io
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RN = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
SRC = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/ofv5/data/pc_days"
sys.path.insert(0, RN)
sys.path.insert(0, os.path.join(RN, "research", "orderflow", "monfix"))
import run as MF  # noqa: E402  (monfix runner: load / rows_for / SKIP)
from engine import of_paper as OP  # noqa: E402


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


ST = _load("v5t_study", os.path.join(RN, "research", "orderflow", "v5", "targets", "study.py"))
TICK, PV, COMM = 0.25, 2.0, 1.90
RISK_USD = 250.0
SPLIT_B = "2026-10-27"
VIDS = ["V1", "V2", "V3", "V4", "V5", "V6"]
NAMES = {"B0": "B0 lane A today (2R)", "V1": "V1 DFLIP absorption + delta flip", "V2": "V2 HTF level confluence",
         "V3": "V3 ABSX exit on absorption at profit side", "V4": "V4 VWAP target", "V5": "V5 SCALE 1R half + 3R BE",
         "V6": "V6 NY1H first hour only"}
N_PERM = 10_000


# ------------------------------------------------------------------------------------------------ generic walker
def walk_x(sig, fill, P, tgt, stop_events=(), exit_events=(), last_mod=None):
    """Like v5 study.walk but with stop moves [(t_eff, stop)] and market exits [t_eff] (exit at that 1m bar's open - 2 ticks).
    Returns dict(pts, why, exit_t, risk) or None."""
    d, stop0 = sig["d"], sig["stop"]
    px, j0, how, _ = fill
    risk = (px - stop0) * d
    if risk <= 0:
        return None
    last_mod = last_mod if last_mod is not None else 960 - P.sec // 60
    ev = sorted(stop_events); xe = sorted(exit_events)
    stop, ei, last = stop0, 0, None
    for j in range(j0, len(P.t)):
        if P.t[j] - P.t[j0] > 8 * 3600 or P.mod[j] > last_mod:
            break
        if xe and j > j0 and P.t[j] >= xe[0]:
            return _res(sig, px, P.o[j] - d * ST.MKT_SLIP * TICK, "signal_exit", P.t[j], risk)
        last = j
        while ei < len(ev) and ev[ei][0] <= P.t[j]:
            if (ev[ei][1] - stop) * d > 0:
                stop = ev[ei][1]
            ei += 1
        hit_stop = (P.l[j] <= stop) if d == 1 else (P.h[j] >= stop)
        if hit_stop:
            gap = j > j0 and (P.o[j] - stop) * d < 0
            base = P.o[j] if gap else stop
            return _res(sig, px, base - d * ST.STOP_SLIP * TICK, "stop" if stop == stop0 else "be", P.t[j], risk)
        if j == j0 and how == "intra":
            continue
        if tgt is not None:
            hit_t = (P.h[j] >= tgt + ST.TGT_THR * TICK) if d == 1 else (P.l[j] <= tgt - ST.TGT_THR * TICK)
            if hit_t:
                return _res(sig, px, tgt, "target", P.t[j], risk)
    if last is None:
        return None
    return _res(sig, px, P.c[last] - d * ST.MKT_SLIP * TICK, "flat", P.t[last], risk)


def _res(sig, px, ex, why, t, risk):
    return {"pts": float((ex - px) * sig["d"]), "why": why, "exit_t": int(t), "risk": float(risk), "fill": float(px)}


def finish(o, legs=None):
    """net R, $ at 1 micro, $ at $250 risk, +1 tick each side stress R."""
    if o is None:
        return None
    risk = o["risk"]
    pts = o["pts"] if legs is None else sum(legs) / len(legs)
    usd1 = pts * PV - COMM
    Rn = usd1 / (risk * PV)
    return {**o, "pts": pts, "R": Rn, "usd_1": usd1, "usd_250": Rn * RISK_USD, "R_stress": Rn - 0.5 / risk,
            "risk1_usd": risk * PV, "q250": int(RISK_USD // (risk * PV))}


# ------------------------------------------------------------------------------------------------ tick days
def tick_days():
    R = MF.load(SRC)
    B, _, _ = OP._mods()
    days = [d for d in sorted(R) if dt.date.fromisoformat(d).weekday() < 5 and d not in MF.SKIP and B.has_rth(B.Day(d, R[d]))]
    with contextlib.redirect_stdout(io.StringIO()):
        rows, lv = MF.rows_for(R, days, "after")
    M1 = ST.X.load_1m(os.path.join(RN, "data", "NQ_1m.csv"))
    Dy, Pth = {}, {}
    for d in days:
        Dy[d] = B.Day(d, R[d])
        b = R[d]["bars"]
        off, _ = ST.X.day_offset(M1, b)
        Pth[d] = ST.path_1m(M1, off or 0.0, int(b.t.min()), int(b.t.max()) + 300) if off is not None else ST.path_5m(b)
    sigs = []
    for r in rows:
        if r.get("lane") != "A":
            continue
        sigs.append({"id": r["id"], "day": r["day"], "d": int(r["d"]), "t_sig": int(r["t_sig"]), "t_dec": int(r["t_sig"]) + 300,
                     "stop": float(r["stop"]), "level_px": float(r["level_px"]), "level": r["level"],
                     "absorbed": bool(r["absorbed"]), "taken": bool(r["taken"]), "mod": ST.et_mod(int(r["t_sig"]))})
    return days, sigs, Dy, Pth, B


def vwap_at(bars, t_sig):
    w = bars[(bars["mod"] >= 570) & (bars.t <= t_sig)]
    v = w.volume.to_numpy(float)
    if v.sum() <= 0:
        return None
    tp = (w.high.to_numpy(float) + w.low.to_numpy(float) + w.close.to_numpy(float)) / 3
    return float((tp * v).sum() / v.sum())


class HTF:
    """1h fractal swings (k=2) + prior ISO week high/low, from data/NQ_1h.csv (TradingView NQ1!, offset 0 vs the tick days)."""
    def __init__(self):
        h = pd.read_csv(os.path.join(RN, "data", "NQ_1h.csv")).sort_values("time").drop_duplicates("time")
        self.t = h.time.to_numpy(np.int64); self.h = h.high.to_numpy(float); self.l = h.low.to_numpy(float)
        c = h.close.to_numpy(float)
        pc = np.concatenate([[c[0]], c[:-1]])
        self.tr = np.maximum(self.h - self.l, np.maximum(abs(self.h - pc), abs(self.l - pc)))
        et = pd.to_datetime(self.t + 6 * 3600, unit="s", utc=True).tz_convert("America/New_York")   # Sunday 18:00 -> Monday
        iso = et.isocalendar()
        self.wk = (iso.year.to_numpy() * 100 + iso.week.to_numpy()).astype(int)
        n = len(self.t)
        self.sh = np.zeros(n, bool); self.sl = np.zeros(n, bool)
        for j in range(2, n - 2):
            if self.h[j] > self.h[j - 1] and self.h[j] > self.h[j - 2] and self.h[j] >= self.h[j + 1] and self.h[j] >= self.h[j + 2]:
                self.sh[j] = True
            if self.l[j] < self.l[j - 1] and self.l[j] < self.l[j - 2] and self.l[j] <= self.l[j + 1] and self.l[j] <= self.l[j + 2]:
                self.sl[j] = True
        self.wk_hi = pd.Series(self.h).groupby(self.wk).max().to_dict()
        self.wk_lo = pd.Series(self.l).groupby(self.wk).min().to_dict()
        self.wk_order = sorted(self.wk_hi)

    def near(self, t_sig, level_px, side):
        """side 1 = high-type level (short fade), -1 = low-type. True when an HTF level of that side is within tol."""
        k = int(np.searchsorted(self.t, t_sig))           # bars with t < t_sig are 0..k-1 (an open 1h bar is excluded below)
        k_closed = int(np.searchsorted(self.t, t_sig - 3600, side="right"))  # bars closed by t_sig
        if k_closed < 20:
            return False
        atr = float(self.tr[k_closed - 14:k_closed].mean())
        tol = max(4.0, 0.10 * atr)
        cands = []
        lo = max(2, k_closed - 72)
        for j in range(lo, k_closed - 2):                  # j+2 must be closed: j + 2 <= k_closed - 1
            if side == 1 and self.sh[j]:
                cands.append(self.h[j])
            if side == -1 and self.sl[j]:
                cands.append(self.l[j])
        wk_now = self.wk[min(k, len(self.wk) - 1)] if k < len(self.wk) else self.wk[-1]
        i = self.wk_order.index(wk_now) if wk_now in self.wk_hi else None
        if i:
            pw = self.wk_order[i - 1]
            cands.append(self.wk_hi[pw] if side == 1 else self.wk_lo[pw])
        return any(abs(c - level_px) <= tol for c in cands)


def first_per_day(sigs, pred):
    out, seen = [], set()
    for s in sorted(sigs, key=lambda s: (s["day"], s["t_sig"])):
        if s["day"] in seen or not pred(s):
            continue
        out.append(s); seen.add(s["day"])
    return out


def absorbed_against(Dy, t_bar, d):
    """The lane's OF1 absorption test at the bar's extreme on the side a d-direction FADE would use."""
    z = Dy.zone(t_bar, d)
    return bool(z is not None and z[0] > 0 and z[1] * d < 0 and abs(z[1]) >= 0.20 * z[0])


def run_ticks(htf):
    days, sigs, Dy, Pth, B = tick_days()
    out = {"days": days, "n_signals": len(sigs), "n_absorbed": sum(s["absorbed"] for s in sigs)}
    absd = [s for s in sigs if s["absorbed"]]
    b0 = [s for s in sigs if s["taken"]]                                      # engine book: first absorbed per day
    trades = {}

    def e5(s):
        return ST.entry_e5(s, Pth[s["day"]])

    # B0
    T = []
    for s in b0:
        f = e5(s)
        if f is None:
            continue
        P = Pth[s["day"]]
        o = walk_x(s, f, P, f[0] + s["d"] * 2.0 * (f[0] - s["stop"]) * s["d"])
        r = finish(o)
        if r:
            T.append({**r, "day": s["day"], "id": s["id"], "how": f[3], "level": s["level"]})
    trades["B0"] = T
    b0fill = {t["id"]: t for t in T}

    # V1 DFLIP
    T = []
    for d in days:
        for s in [x for x in absd if x["day"] == d]:
            bars = Dy[d].bars
            i = Dy[d].row_of_t.get(s["t_sig"])
            if i is None:
                continue
            conf = None
            for k in (i + 1, i + 2):
                if k >= len(bars) or bars["mod"].iat[k] > 950:
                    break
                hi, lo = float(bars.high.iat[k]), float(bars.low.iat[k])
                if (hi >= s["stop"]) if s["d"] == -1 else (lo <= s["stop"]):
                    break
                dl, v = float(bars.delta.iat[k]), float(bars.volume.iat[k])
                if dl * s["d"] > 0 and abs(dl) >= 0.10 * v:
                    conf = int(bars.t.iat[k]) + 300
                    break
            if conf is None:
                continue
            P = Pth[d]
            j = P.at(conf)
            if j is None:
                continue
            px = round(P.o[j] + s["d"] * TICK, 2)
            if (px - s["stop"]) * s["d"] <= 0:
                continue
            f = (px, j, "open", "confirm")
            o = walk_x(s, f, P, px + s["d"] * 2.0 * (px - s["stop"]) * s["d"])
            r = finish(o)
            if r:
                T.append({**r, "day": d, "id": s["id"], "how": "confirm", "level": s["level"]})
                break                                                            # first confirmed fill per day
    trades["V1"] = T

    # V2 HTF
    T = []
    for s in first_per_day(absd, lambda s: htf.near(s["t_sig"], s["level_px"], -s["d"])):
        f = e5(s)
        if f is None:
            continue
        o = walk_x(s, f, Pth[s["day"]], f[0] + s["d"] * 2.0 * (f[0] - s["stop"]) * s["d"])
        r = finish(o)
        if r:
            T.append({**r, "day": s["day"], "id": s["id"], "how": f[3], "level": s["level"]})
    trades["V2"] = T

    # V3 ABSX, V4 VWAP, V5 SCALE on B0 entries
    T3, T4, T5 = [], [], []
    for s in b0:
        f = e5(s)
        if f is None:
            continue
        P, d = Pth[s["day"]], s["d"]
        px = f[0]; risk = (px - s["stop"]) * d
        if risk <= 0:
            continue
        # V3
        bars = Dy[s["day"]].bars
        t_fill = int(P.t[f[1]]); t5 = t_fill // 300 * 300
        xs = []
        for k in range(len(bars)):
            t = int(bars.t.iat[k])
            if t <= t5 or bars["mod"].iat[k] > 950:
                continue
            c = float(bars.close.iat[k])
            if (c - px) * d >= 0.5 * risk and absorbed_against(Dy[s["day"]], t, -d):
                xs.append(t + 300)
        o = walk_x(s, f, P, px + d * 4.0 * risk, exit_events=xs[:1])
        r = finish(o)
        if r:
            T3.append({**r, "day": s["day"], "id": s["id"], "how": f[3], "level": s["level"]})
        # V4
        vw = vwap_at(bars, s["t_sig"])
        tg = None if vw is None else vw - d * 2 * TICK
        if tg is None or (tg - px) * d < 1.0 * risk:
            tg = px + d * 2.0 * risk
        o = walk_x(s, f, P, tg)
        r = finish(o)
        if r:
            T4.append({**r, "day": s["day"], "id": s["id"], "how": f[3], "level": s["level"],
                       "vwap_used": bool(vw is not None and (vw - d * 2 * TICK - px) * d >= risk)})
        # V5
        o1 = walk_x(s, f, P, px + d * 1.0 * risk)
        if o1 is None:
            continue
        ev = [(o1["exit_t"] + 60, px)] if o1["why"] == "target" else []
        o2 = walk_x(s, f, P, px + d * 3.0 * risk, stop_events=ev)
        if o2 is None:
            continue
        r = finish({**o2, "why": f"{o1['why']}+{o2['why']}", "exit_t": max(o1["exit_t"], o2["exit_t"])}, legs=[o1["pts"], o2["pts"]])
        T5.append({**r, "day": s["day"], "id": s["id"], "how": f[3], "level": s["level"]})
    trades["V3"], trades["V4"], trades["V5"] = T3, T4, T5

    # V6 NY1H
    T = []
    for s in first_per_day(absd, lambda s: 585 <= s["mod"] <= 625):
        f = e5(s)
        if f is None:
            continue
        o = walk_x(s, f, Pth[s["day"]], f[0] + s["d"] * 2.0 * (f[0] - s["stop"]) * s["d"])
        r = finish(o)
        if r:
            T.append({**r, "day": s["day"], "id": s["id"], "how": f[3], "level": s["level"]})
    trades["V6"] = T
    out["trades"] = trades
    return out


# ------------------------------------------------------------------------------------------------ stats
def dd(xs):
    eq = np.concatenate([[0.0], np.cumsum(xs)])
    return float((np.maximum.accumulate(eq) - eq).max())


def stats(T, days, key="R"):
    T = sorted(T, key=lambda r: r["exit_t"])
    n = len(T); wk = len(days) / 5.0; mo = len(days) / 21.0
    if not n:
        return {"n": 0, "tpw": 0.0, "days": len(days)}
    R = np.array([r["R"] for r in T]); U = np.array([r["usd_250"] for r in T]); U1 = np.array([r["usd_1"] for r in T])
    RS = np.array([r["R_stress"] for r in T])
    gw, gl = U[U > 0].sum(), -U[U < 0].sum()
    gws, gls = RS[RS > 0].sum(), -RS[RS < 0].sum()
    return {"n": n, "tpw": round(n / wk, 2), "win_pct": round(100 * float((R > 0).mean()), 1), "mean_R": round(float(R.mean()), 3),
            "pf": round(float(gw / gl), 2) if gl > 0 else None, "net_250": round(float(U.sum()), 0),
            "mo_250": round(float(U.sum()) / mo, 0), "dd_250": round(dd(U), 0), "net_1": round(float(U1.sum()), 0),
            "mo_1": round(float(U1.sum()) / mo, 0), "dd_1": round(dd(U1), 0),
            "stress_mean_R": round(float(RS.mean()), 3), "stress_pf": round(float(gws / gls), 2) if gls > 0 else None,
            "stress_mo_250": round(float(RS.sum()) * RISK_USD / mo, 0), "days": len(days)}


def placebo_filter(base, var, seed=7):
    if not var or not base or len(var) >= len(base):
        return None
    Rb = np.array([r["R"] for r in base]); k = len(var); obs = np.mean([r["R"] for r in var])
    rng = np.random.default_rng(seed)
    idx = np.argsort(rng.random((N_PERM, len(Rb))), axis=1)[:, :k]
    return round(float(((Rb[idx].mean(1) >= obs - 1e-12).sum() + 1) / (N_PERM + 1)), 4)


def signflip(base, var, days, seed=7):
    bd = {d: 0.0 for d in days}; vd = {d: 0.0 for d in days}
    for r in base:
        bd[r["day"]] += r["R"]
    for r in var:
        vd[r["day"]] += r["R"]
    diff = np.array([vd[d] - bd[d] for d in days if vd[d] != 0 or bd[d] != 0])
    if not len(diff) or not diff.any():
        return None
    obs = diff.sum()
    rng = np.random.default_rng(seed)
    sg = rng.choice([-1.0, 1.0], (N_PERM, len(diff)))
    return round(float((((sg * diff).sum(1) >= obs - 1e-12).sum() + 1) / (N_PERM + 1)), 4)


def holm(ps):
    items = sorted((p, k) for k, p in ps.items() if p is not None)
    m, out, run = len(items), {}, 0.0
    for r, (p, k) in enumerate(items):
        run = max(run, min(1.0, (m - r) * p))
        out[k] = round(run, 4)
    return out


def boot_p(T, days, seed=11, n=10_000):
    by = {d: [] for d in days}
    for r in T:
        by[r["day"]].append(r["R"])
    S = np.array([sum(by[d]) for d in days]); C = np.array([len(by[d]) for d in days])
    pick = np.random.default_rng(seed).integers(0, len(days), (n, len(days)))
    s, c = S[pick].sum(1), C[pick].sum(1)
    return round(float((np.where(c > 0, s / np.maximum(c, 1), 0) <= 0).mean()), 4)


def eval_sim(T, days, target, mll):
    by = {}
    skipped = 0
    for r in T:
        q = r["q250"]
        if q < 1:
            skipped += 1
            continue
        by.setdefault(r["day"], 0.0)
        by[r["day"]] += q * r["risk1_usd"] * r["R"]
    Pn, Fn, On, dp = 0, 0, 0, []
    for i in range(len(days)):
        bal = peak = 0.0; done = False
        for k, d in enumerate(days[i:]):
            bal += by.get(d, 0.0)
            if bal >= target:
                Pn += 1; dp.append(k + 1); done = True; break
            peak = max(peak, bal)
            if bal <= peak - mll:
                Fn += 1; done = True; break
        if not done:
            On += 1
    tot = Pn + Fn + On
    dp.sort()
    return {"pass_pct": round(100 * Pn / tot, 1), "blow_pct": round(100 * Fn / tot, 1), "open_pct": round(100 * On / tot, 1),
            "median_days_to_pass": dp[len(dp) // 2] if dp else None, "skipped_risk_gt_250": skipped}


# ------------------------------------------------------------------------------------------------ bar twin on history
def twin(htf, extra=()):
    """extra = post-hoc descriptive fixed-R targets, e.g. (3.0, 4.0); never part of the pre-registered table."""
    df = pd.read_csv(os.path.join(RN, "data", "NQ_5m.csv")).sort_values("time").drop_duplicates("time")
    et = pd.to_datetime(df.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    df["mod"] = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    df["date"] = et.dt.date.astype(str).to_numpy()
    df = df.rename(columns={"time": "t"}).reset_index(drop=True)
    t = df.t.to_numpy(np.int64); o = df.open.to_numpy(float); h = df.high.to_numpy(float); l = df.low.to_numpy(float)
    c = df.close.to_numpy(float); v = df.volume.to_numpy(float); mod = df["mod"].to_numpy(); date = df["date"].to_numpy()
    rth = (mod >= 570) & (mod < 960)
    rdays = sorted(set(date[rth]))
    first_idx = {}
    for i, dd_ in enumerate(date):
        first_idx.setdefault(dd_, i)
    bydate = pd.Series(np.arange(len(df))).groupby(date).agg(["min", "max"])
    P_all = ST.Path(t, o, h, l, c, 300)
    out = {k: [] for k in ("B0", "V2", "V4", "V5", "V6")}
    for x in extra:
        out[f"T{x:g}R"] = []
    days_ok = []
    prev = None
    for d in rdays:
        a, b = int(bydate.loc[d, "min"]), int(bydate.loc[d, "max"])
        idx = np.arange(a, b + 1)
        ri = idx[rth[idx]]
        if len(ri) < 60:                       # half days / thin: skip (as the lane skips Thanksgiving)
            prev = d if len(ri) else prev
            continue
        L = []
        if prev is not None and (dt.date.fromisoformat(d) - dt.date.fromisoformat(prev)).days <= 4:
            pa, pb = int(bydate.loc[prev, "min"]), int(bydate.loc[prev, "max"])
            pidx = np.arange(pa, pb + 1); pr = pidx[rth[pidx]]
            L += [("pdh", float(h[pr].max()), 1), ("pdl", float(l[pr].min()), -1)]
            on = np.arange(pr[-1] + 1, ri[0])                                  # prior RTH close .. today's 09:30
            on = on[~((date[on] == prev) & (mod[on] < 1080))]                   # the lane: prior day from 18:00 only
        else:
            on = idx[mod[idx] < 570]
        if len(on):
            L += [("onh", float(h[on].max()), 1), ("onl", float(l[on].min()), -1)]
        orb = ri[mod[ri] < 600]
        days_ok.append(d)
        prev = d
        used, sig = set(), None
        cands = []
        for i in ri:
            m = int(mod[i])
            if not (585 <= m <= 900):
                continue
            LL = list(L)
            if m >= 600 and len(orb) == 6:
                LL += [("orh", float(h[orb].max()), 1), ("orl", float(l[orb].min()), -1)]
            for nm, lv, side in LL:
                if nm in used or (nm.startswith("or") and m < 600):
                    continue
                if side == 1 and h[i] >= lv + TICK and c[i] < lv:
                    dr = -1
                elif side == -1 and l[i] <= lv - TICK and c[i] > lv:
                    dr = 1
                else:
                    continue
                used.add(nm)
                cands.append({"day": d, "id": f"T|{d}|{nm}", "d": dr, "t_sig": int(t[i]), "t_dec": int(t[i]) + 300, "i": int(i),
                              "stop": round(l[i] - TICK if dr == 1 else h[i] + TICK, 2), "level_px": lv, "level": nm, "mod": m})
        if not cands:
            continue

        def sim(s, mode="2R"):
            f = ST.entry_e5(s, P_all)
            if f is None:
                return None
            px = f[0]; dr = s["d"]; risk = (px - s["stop"]) * dr
            if risk <= 0:
                return None
            if mode == "2R":
                return finish(walk_x(s, f, P_all, px + dr * 2 * risk))
            if isinstance(mode, float):
                return finish(walk_x(s, f, P_all, px + dr * mode * risk))
            if mode == "VWAP":
                w = ri[ri <= s["i"]]
                vw = float(((h[w] + l[w] + c[w]) / 3 * v[w]).sum() / v[w].sum()) if v[w].sum() > 0 else None
                tg = None if vw is None else vw - dr * 2 * TICK
                if tg is None or (tg - px) * dr < risk:
                    tg = px + dr * 2 * risk
                return finish(walk_x(s, f, P_all, tg))
            if mode == "SCALE":
                o1 = walk_x(s, f, P_all, px + dr * risk)
                if o1 is None:
                    return None
                ev = [(o1["exit_t"] + 300, px)] if o1["why"] == "target" else []
                o2 = walk_x(s, f, P_all, px + dr * 3 * risk, stop_events=ev)
                if o2 is None:
                    return None
                return finish({**o2, "exit_t": max(o1["exit_t"], o2["exit_t"])}, legs=[o1["pts"], o2["pts"]])

        s0 = cands[0]
        for key, s, mode in (("B0", s0, "2R"), ("V4", s0, "VWAP"), ("V5", s0, "SCALE")):
            r = sim(s, mode)
            if r:
                out[key].append({**r, "day": d, "id": s["id"]})
        for x in extra:
            r = sim(s0, float(x))
            if r:
                out[f"T{x:g}R"].append({**r, "day": d, "id": s0["id"]})
        s2 = next((s for s in cands if htf.near(s["t_sig"], s["level_px"], -s["d"])), None)
        if s2:
            r = sim(s2)
            if r:
                out["V2"].append({**r, "day": d, "id": s2["id"]})
        s6 = next((s for s in cands if 585 <= s["mod"] <= 625), None)
        if s6:
            r = sim(s6)
            if r:
                out["V6"].append({**r, "day": d, "id": s6["id"]})
    return days_ok, out


SPANS = {"2021-25": ("2021-01-01", "2025-12-31"), "2026_H1": ("2026-01-01", "2026-06-30"), "2026_JulNov": ("2026-07-01", "2026-11-25")}


def main():
    htf = HTF()
    res = {"made": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "design": "DESIGN.md (pre-registered)"}
    tk = run_ticks(htf)
    days = tk["days"]; A = [d for d in days if d < SPLIT_B]; Bd = [d for d in days if d >= SPLIT_B]
    T = tk["trades"]
    tab = {}
    ps = {}
    for k in ["B0"] + VIDS:
        x = T[k]
        row = {"all": stats(x, days), "A": stats([r for r in x if r["day"] < SPLIT_B], A),
               "B": stats([r for r in x if r["day"] >= SPLIT_B], Bd), "boot_p_le0": boot_p(x, days) if x else None,
               "eval_25k": eval_sim(x, days, 1500, 1000), "eval_50k": eval_sim(x, days, 3000, 2000),
               "exits": {w: sum(1 for r in x if r["why"].split("+")[-1] == w) for w in ("stop", "be", "target", "flat", "signal_exit")}}
        if k != "B0":
            if k in ("V2", "V6"):
                ps[k] = placebo_filter(T["B0"], x)
            else:
                ps[k] = signflip(T["B0"], x, days)
            row["p"] = ps[k]
            for h in ("A", "B", "all"):
                row[h]["d_net_250_vs_B0"] = round(row[h].get("net_250", 0) - tab["B0"][h].get("net_250", 0), 0)
        tab[k] = row
    H = holm(ps)
    for k in VIDS:
        tab[k]["holm"] = H.get(k)
    res["ticks"] = {"days": len(days), "first": days[0], "last": days[-1], "A_days": len(A), "B_days": len(Bd),
                    "n_signals": tk["n_signals"], "n_absorbed": tk["n_absorbed"], "table": tab,
                    "trades": {k: [{x: (round(v, 3) if isinstance(v, float) else v) for x, v in r.items()} for r in T[k]] for k in T}}
    # bar twin
    tdays, TT = twin(htf)
    tw = {}
    for sp, (a, b) in SPANS.items():
        sd = [d for d in tdays if a <= d <= b]
        tw[sp] = {"days": len(sd)}
        for k, x in TT.items():
            xs = [r for r in x if a <= r["day"] <= b]
            st = stats(xs, sd)
            if k != "B0":
                st["d_mo_250_vs_B0"] = round(st.get("mo_250", 0) - tw[sp]["B0"].get("mo_250", 0), 0)
                if k in ("V2", "V6"):
                    st["p"] = placebo_filter([r for r in TT["B0"] if a <= r["day"] <= b], xs)
                else:
                    st["p"] = signflip([r for r in TT["B0"] if a <= r["day"] <= b], xs, sd)
            tw[sp][k] = st
    res["twin"] = tw
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    # print
    print(f"tick days {len(days)} {days[0]}..{days[-1]} (A {len(A)} / B {len(Bd)}), signals {tk['n_signals']}, absorbed {tk['n_absorbed']}")
    for k in ["B0"] + VIDS:
        r = tab[k]; a = r["all"]
        print(f"{NAMES[k]:42s} n={a['n']:3d} /wk={a['tpw']:4.2f} win={a.get('win_pct')} R={a.get('mean_R')} PF={a.get('pf')} "
              f"$250: net {a.get('net_250')} mo {a.get('mo_250')} DD {a.get('dd_250')} | 1mic net {a.get('net_1')} | "
              f"A {r['A'].get('net_250')} ({r['A'].get('mean_R')}) B {r['B'].get('net_250')} ({r['B'].get('mean_R')}) | "
              f"stress R {a.get('stress_mean_R')} | p {r.get('p')} holm {r.get('holm')} | 25K {r['eval_25k']} 50K {r['eval_50k']['pass_pct']}/{r['eval_50k']['blow_pct']}")
    for sp in SPANS:
        print(sp, tw[sp]["days"], "days")
        for k in ("B0", "V2", "V4", "V5", "V6"):
            a = tw[sp][k]
            print(f"   {k} n={a['n']} /wk={a['tpw']} R={a.get('mean_R')} PF={a.get('pf')} mo250={a.get('mo_250')} DD={a.get('dd_250')} "
                  f"d={a.get('d_mo_250_vs_B0')} p={a.get('p')} stressR={a.get('stress_mean_R')}")


if __name__ == "__main__":
    main()
