"""WAVE 1211 lane atlas-macd: every ATLAS MACD-at-a-sweep trade, its features, a cause for every loser, a pre-registered
fix screen and the "is MACD the edge?" ablation (DESIGN.md, committed 8b96dbf0 before this ran).
PAPER RESEARCH ONLY: reads data/, writes ledger.csv + results.json next to this file, changes nothing live.

    python -X utf8 research/wave1211/atlas-macd/run_autopsy.py
"""
from __future__ import annotations

import bisect
import collections
import csv
import datetime as dt
import json
import math
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "research", "aegis", "autopsy"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import run_macd_filters as MF  # noqa: E402  (loads lit_run / atlas_run, the identity-checked live member)

AR, LR, SM, rl = MF.AR, MF.LR, MF.SM, MF.rl
NY = ZoneInfo("America/New_York")
OUT_J = os.path.join(HERE, "results.json")
OUT_C = os.path.join(HERE, "ledger.csv")
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-11-01", "2025-12-31"),
         "12mo": ("2025-12-01", "2026-12-31")}
AR.SPANS.clear()
AR.SPANS.update({k: SPANS[k] for k in ("H1", "H2", "2021-25")})
SPN = ("H1", "H2", "2021-25")
TICK = 0.25
MEAS_X = 4.9 * TICK          # measured extra entry cost (AEGIS_SUMMARY item 4) instead of the model's 11 ticks
PLAN25 = {"start": 25000, "target": 1500, "mll": 1000, "lock_above": 100, "min_days_eval": 1, "eval_consistency": None}
FEATS = ("div_str", "stop_vs_atr", "sweep_to_signal_bars", "ema21_5m_slope_x", "ema50_1h_dist_x", "rsi14_5m_x", "vwap_room_R",
         "atr_ratio", "vix", "prior_day_range_atr", "adx14_5m", "room_R", "target_R", "overshoot_atr")


def say(*a):
    print(*a, flush=True)


# ================================================================================================ indicators
def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().values


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    return wilder(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))), n)


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up, dn = wilder(np.maximum(d, 0), n), wilder(np.maximum(-d, 0), n)
    return 100 - 100 / (1 + up / np.maximum(dn, 1e-9))


def adx(h, l, c, n=14):
    up, dn = np.diff(h, prepend=h[0]), -np.diff(l, prepend=l[0])
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(h, l, c, n)
    pdi, mdi = 100 * wilder(pdm, n) / np.maximum(a, 1e-9), 100 * wilder(mdm, n) / np.maximum(a, 1e-9)
    dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9)
    return wilder(dx, n)


def macd_hist(c):
    ln = ema(c, 12) - ema(c, 26)
    return ln - ema(ln, 9)


def trend(c, e50, q):
    """+1/-1 when the close is on that side of EMA50 AND the EMA50 slope over the last 5 bars agrees, else 0."""
    if q < 6:
        return 0
    s = np.sign(c[q] - e50[q])
    return int(s) if np.sign(e50[q] - e50[q - 5]) == s else 0


# ================================================================================================ context (built once)
class Feat:
    def __init__(self, X):
        self.X = X
        M = X.M
        o, h, l, c = X.o, X.h, X.l, X.c
        self.a5 = atr(h, l, c)
        self.E5 = {n: ema(c, n) for n in (9, 21, 50, 200)}
        self.h5 = macd_hist(c)
        self.r5 = rsi(c)
        self.adx5 = adx(h, l, c)
        self.H = {}
        for tf in (15, 60):
            H = X.htf(tf)
            hc = H["c"]
            self.H[tf] = {"H": H, "E": {n: ema(hc, n) for n in (9, 21, 50, 200)}, "hist": macd_hist(hc), "atr": H["atr"],
                          "rsi": rsi(hc), "c": hc}
        # 1m exec stream EMAs (only meaningful where the 5m bar has full 1m data)
        self.E1 = {n: ema(X.Xc, n) for n in (9, 21, 50, 200)}
        # trading-day OHLC from 5m, daily ATR14, EMA50 trend
        D = M.days
        self.d_o = np.array([o[s] for _, s, e in D]); self.d_c = np.array([c[e - 1] for _, s, e in D])
        self.d_h = np.array([h[s:e].max() for _, s, e in D]); self.d_l = np.array([l[s:e].min() for _, s, e in D])
        self.d_atr = atr(self.d_h, self.d_l, self.d_c)
        self.d_e50 = ema(self.d_c, 50)
        # session VWAP (from the 18:00 open)
        tp = (h + l + c) / 3
        v = np.asarray(M.v, float)
        self.vwap = np.full(X.n, np.nan)
        for _, s, e in D:
            cv, cw = np.cumsum(tp[s:e] * v[s:e]), np.cumsum(v[s:e])
            self.vwap[s:e] = np.where(cw > 0, cv / np.maximum(cw, 1e-9), np.nan)
        # news (high impact), ET minutes since epoch-day
        self.news = collections.defaultdict(list)
        with open(os.path.join(REPO, "data", "news", "events.csv"), encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("impact", "").strip().lower() == "high" and r.get("time_et"):
                    hh, mm = r["time_et"].split(":")[:2]
                    self.news[r["date"]].append(int(hh) * 60 + int(mm))
        # ES 5m aligned by timestamp (SMT)
        self.es = None
        p = os.path.join(REPO, "data", "ES_5m.csv")
        if os.path.exists(p):
            es = pd.read_csv(p)
            tcol = "time" if "time" in es.columns else es.columns[0]
            es = es.set_index(es[tcol].astype(np.int64))
            al = es.reindex(np.asarray(X.t, np.int64))
            self.es = (al["high"].values, al["low"].values)

    def htfv(self, tf, arr, j):
        q = int(self.H[tf]["H"]["closed"][j])
        return (arr[q] if q >= 0 else np.nan), q

    def levels_ahead(self, k, j, dr, e):
        """Untaken opposing LIT levels (known before j, not breached between their known bar and j) ahead of entry."""
        X = self.X
        out = []
        for side, px, ki, nm, cls in X.M.levels(k):
            if (side == "high") != (dr > 0):
                continue
            if (px - e) * dr <= 0:
                continue
            a = max(int(ki) + 1, X.M.days[k][1])
            if a <= j and ((X.h[a:j + 1] >= px).any() if dr > 0 else (X.l[a:j + 1] <= px).any()):
                continue
            out.append(((px - e) * dr, nm))
        return sorted(out)

    def row(self, z, r, t):
        """The shared WAVE 1211 feature set at the candidate (signal bar j closed; entry at the next bar's open)."""
        X, M = self.X, self.X.M
        j, dr = int(z["j"]), int(z["dir"])
        k = int(X.day[j])
        s = int(M.days[k][1])
        e, risk = float(r["e"]), float(r["risk"])
        a5 = float(self.a5[j])
        f = {"id": f"MD-{t['day']}-{dt.datetime.fromtimestamp(t['entry_t'], NY).strftime('%H%M')}", "strat": "ATLAS",
             "member": "macd_sweep", "entry_t": dt.datetime.fromtimestamp(t["entry_t"], NY).strftime("%Y-%m-%d %H:%M"),
             "side": dr, "entry": round(e, 2), "stop": round(float(r["stop"]), 2), "target": round(float(r["tp"]), 2),
             "risk_pts": round(risk, 2), "usd": t["usd500"], "q": t["q"]}
        f["R"] = round(t["usd500"] / (t["q"] * risk * 2.0), 3)
        f["mfe_R"] = round(float(r["mfe"]), 2)
        f["mae_R"] = round(-float(r["worst"]) / risk, 2)
        f["hit_1R_first"] = bool(r["mfe"] >= 1.0)
        f["bars_held"] = int(r["x1"] - r["x0"] + 1)
        f["minutes_held"] = int((X.Xt[r["x1"]] - X.Xt[r["x0"]]) // 60) + 1
        kind = str(r["kind"]).lower()
        f["exit_kind"] = {"stop": "stop", "target": "target", "flat": "time", "cut": "time"}.get(kind, kind)
        f["exit_raw"] = kind
        c5 = float(X.c[j])
        for n in (9, 21, 50, 200):
            f[f"ema{n}_5m_side"] = int(np.sign(c5 - self.E5[n][j]))
            for tf, nm in ((15, "15m"), (60, "1h")):
                v, q = self.htfv(tf, self.H[tf]["E"][n], j)
                f[f"ema{n}_{nm}_side"] = int(np.sign(c5 - v)) if q >= 0 else None
            x = int(X.x_of5[j + 1]) - 1
            f[f"ema{n}_1m_side"] = int(np.sign(X.Xc[x] - self.E1[n][x])) if X.full5[j] else None
        f["ema21_5m_slope"] = round(float((self.E5[21][j] - self.E5[21][j - 6]) / a5), 3)
        e50h, q1 = self.htfv(60, self.H[60]["E"][50], j)
        a1h = float(self.H[60]["atr"][q1]) if q1 >= 0 else np.nan
        f["ema50_1h_slope"] = round(float((e50h - self.H[60]["E"][50][q1 - 5]) / a1h), 3) if q1 >= 5 else None
        st5 = [self.E5[n][j] for n in (9, 21, 50, 200)]
        f["ema_stack_5m"] = 1 if all(st5[i] > st5[i + 1] for i in range(3)) else (-1 if all(st5[i] < st5[i + 1] for i in range(3)) else 0)
        st1 = [self.htfv(60, self.H[60]["E"][n], j)[0] for n in (9, 21, 50, 200)]
        f["ema_stack_1h"] = 1 if all(st1[i] > st1[i + 1] for i in range(3)) else (-1 if all(st1[i] < st1[i + 1] for i in range(3)) else 0)
        f["macd_hist_5m"] = round(float(self.h5[j] / a5), 3)
        for tf, nm in ((15, "15m"), (60, "1h")):
            v, q = self.htfv(tf, self.H[tf]["hist"], j)
            f[f"macd_hist_{nm}"] = round(float(v / self.H[tf]["atr"][q]), 3) if q >= 0 else None
        f["macd_div_5m"] = True
        f["rsi14_5m"] = round(float(self.r5[j]), 1)
        f["rsi14_1h"] = round(float(self.htfv(60, self.H[60]["rsi"], j)[0]), 1)
        f["atr14_5m_pts"] = round(a5, 2)
        f["atr14_1d_pts"] = round(float(self.d_atr[k - 1]), 1) if k > 0 else None
        cx = M.ctx[k]
        f["vix"], f["vxn"] = cx.get("vix"), cx.get("vxn")
        f["adx14_5m"] = round(float(self.adx5[j]), 1)
        # distances (signed, in R of this trade): + = the level is ahead of entry in the trade's direction
        def dR(px):
            return round(float((px - e) * dr / risk), 2) if px is not None and np.isfinite(px) else None
        on = [i for i in range(s, j + 1) if M.mod[i] >= 1080 or M.mod[i] < 570]
        onh, onl = (float(X.h[on].max()), float(X.l[on].min())) if on else (None, None)
        f.update({"dist_pdh_R": dR(cx.get("pdh")), "dist_pdl_R": dR(cx.get("pdl")), "dist_onh_R": dR(onh),
                  "dist_onl_R": dR(onl), "dist_wkh_R": dR(cx.get("pwh")), "dist_wkl_R": dR(cx.get("pwl")),
                  "dist_vwap_R": dR(self.vwap[j])})
        r100 = (math.floor(e / 100) + 1) * 100 if dr > 0 else (math.ceil(e / 100) - 1) * 100
        f["dist_round100_R"] = dR(r100)
        la = self.levels_ahead(k, j, dr, e)
        f["room_to_next_level_R"] = round(min(la[0][0] / risk, 10.0), 2) if la else 10.0
        f["next_level"] = la[0][1] if la else None
        f["htf_trend_1h"] = trend(self.H[60]["c"], self.H[60]["E"][50], q1) if q1 >= 0 else 0
        f["htf_trend_1d"] = trend(self.d_c, self.d_e50, k - 1) if k > 0 else 0
        f["prior_day_range_pts"] = round(float(self.d_h[k - 1] - self.d_l[k - 1]), 2) if k > 0 else None
        f["gap_pts"] = round(float(X.o[s] - self.d_c[k - 1]), 2) if k > 0 else None
        f["overnight_range_pts"] = round(onh - onl, 2) if on else None
        # ES/NQ SMT at the sweep: NQ's extreme beyond its prior 48-bar extreme, ES not beyond its own
        smt = None
        if self.es is not None:
            eh, el = self.es
            x, sb = int(z["x"]), int(z["sweep_i"])
            a = max(s, sb - 48)
            if sb > a and np.isfinite(eh[a:x + 1]).all():
                if dr > 0:
                    smt = bool(X.l[sb:x + 1].min() < X.l[a:sb].min() and el[sb:x + 1].min() >= el[a:sb].min())
                else:
                    smt = bool(X.h[sb:x + 1].max() > X.h[a:sb].max() and eh[sb:x + 1].max() <= eh[a:sb].max())
        f["es_nq_smt"] = smt
        em = int(X.Xm[r["x0"]])
        f["news_tier1_within_30m"] = any(abs(em - m) <= 30 for m in self.news.get(t["day"], []))
        f["dow"] = int(cx["dow"])
        f["hour"] = em // 60
        f["session"] = "asia" if (em >= 1080 or em < 120) else "london" if em < 570 else "ny_am" if em < 720 else "ny_pm"
        f["sweep_depth_pts"] = round(float(z["f"]["depth"]) * float(M.atr[int(z["sweep_i"])]), 2)
        f["stop_vs_atr"] = round(risk / a5, 2)
        f["with_trend"] = f["htf_trend_1h"] == dr
        # MACD-specific + the screen features (signed so + favours the trade)
        dv = z["div"]
        f["div_str"] = round(float((dv["osc_ext"] - dv["osc_prior"]) * dr / a5), 3)
        f["sweep_to_signal_bars"] = int(j - int(z["sweep_i"]))
        f["overshoot_atr"] = round(float((dv["px_prior"] - z["ext"]) * dr / a5), 3)
        f["target_R"] = round(abs(float(r["tp"]) - e) / risk, 2)
        f["ema21_5m_slope_x"] = round(f["ema21_5m_slope"] * dr, 3)
        f["ema50_1h_dist_x"] = round(float((c5 - e50h) * dr / a1h), 3) if q1 >= 0 else None
        f["rsi14_5m_x"] = round((f["rsi14_5m"] - 50) * dr, 1)
        f["vwap_room_R"] = f["dist_vwap_R"]
        f["atr_ratio"] = round(a5 / f["atr14_1d_pts"], 4) if f["atr14_1d_pts"] else None
        f["prior_day_range_atr"] = round(f["prior_day_range_pts"] / float(self.d_atr[k - 2]), 3) if k > 1 else None
        f["room_R"] = f["room_to_next_level_R"]
        f["sweep_level"] = float(z["level"])
        return f


# ================================================================================================ causes
def flags(f, div_cut):
    return {"C1_news": bool(f["news_tier1_within_30m"]),
            "C2_against_htf": f["htf_trend_1h"] == -f["side"] and f["htf_trend_1d"] == -f["side"],
            "C3_stop_in_noise": f["stop_vs_atr"] < 1.0,
            "C4_late_entry": f["sweep_to_signal_bars"] >= 12,
            "C5_into_level": f["room_to_next_level_R"] < 1.0,
            "C6_chop": f["adx14_5m"] < 18,
            "C7_weak_div": f["div_str"] < div_cut}


CAUSE_TXT = {"C1_news": "high-impact news within 30 min", "C2_against_htf": "against the 1h AND daily trend",
             "C3_stop_in_noise": "stop inside 5m noise (< 1 ATR)", "C4_late_entry": "late: signal 60+ min after the sweep",
             "C5_into_level": "into an untaken level < 1R ahead", "C6_chop": "chop (ADX < 18)",
             "C7_weak_div": "weak MACD divergence (bottom third)", "C8_none": "no context cause: the setup just failed"}


def cause(fl):
    for k in ("C1_news", "C2_against_htf", "C3_stop_in_noise", "C4_late_entry", "C5_into_level", "C6_chop", "C7_weak_div"):
        if fl[k]:
            return k
    return "C8_none"


def path_tag(f):
    if f["exit_raw"] == "cut":
        return "cut_15m"
    if f["exit_raw"] == "flat":
        return "flat_eod"
    if f["hit_1R_first"]:
        return "hit_1R_then_lost"
    if f["mfe_R"] < 0.5:
        return "never_worked"
    return "half_R_then_lost"


# ================================================================================================ money / eval
def eval_block(T, S, plan, horizon=60):
    from engine.analytics import simulate_eval
    tr = [{"day": t["day"], "pnl": t["usd500"], "low": MF.low500(t, t["usd500"])} for t in T]
    D = rl.days_of(tr, S)
    pn, lo = [d["pnl"] for d in D], [d["low"] for d in D]
    res = [simulate_eval(pn[i:i + horizon], plan, lo[i:i + horizon]) for i in range(len(D))]
    n = len(res) or 1
    out = {}
    for H in (10, 30):
        out[f"p{H}"] = round(100 * sum(r["result"] == "PASS" and r["days"] <= H for r in res) / n, 1)
        out[f"f{H}"] = round(100 * sum(r["result"] == "FAIL" and r["days"] <= H for r in res) / n, 1)
    ps = [r["days"] for r in res if r["result"] == "PASS"]
    out["pass_med"] = float(np.median(ps)) if ps else None
    return out


def money(T, S):
    p = np.array([t["usd500"] for t in T]) if T else np.zeros(0)
    ps = np.array([t["usd500_stress"] for t in T]) if T else np.zeros(0)
    pm = np.array([t["usd500"] + t["q"] * 2.0 * (AR.ENTRY_X - MEAS_X) for t in T]) if T else np.zeros(0)
    byd = collections.defaultdict(float)
    for t in T:
        byd[t["day"]] += t["usd500"]
    eq = np.cumsum([byd.get(x, 0.0) for x in S])
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
    gl = -p[p < 0].sum()
    return {"n": len(T), "tpw": round(len(T) / (len(S) / 5), 2), "win": round(100 * float((p > 0).mean()), 1) if len(p) else None,
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
            "per_month": round(float(p.sum()) / (len(S) / 21)), "dd": round(dd), "stress_net": round(float(ps.sum())),
            "meas49_net": round(float(pm.sum())), "meas49_pf": round(float(pm[pm > 0].sum() / -pm[pm < 0].sum()), 2) if (pm < 0).any() else None}


def stats(T, sess, spans=SPN):
    from engine.analytics import PLANS
    out = {}
    for sp in spans:
        a, b = SPANS[sp]
        S = [x for x in sess if a <= x <= b]
        TT = [t for t in T if a <= t["day"] <= b]
        out[sp] = money(TT, S) | {"e25": eval_block(TT, S, PLAN25), "e50": eval_block(TT, S, PLANS["builder_50k"])}
    return out


def gates(s, s0, ph):
    return {"1_net_up_H1_H2": all(s[sp]["net"] > s0[sp]["net"] and s[sp]["stress_net"] > s0[sp]["stress_net"]
                                  and s[sp]["meas49_net"] > s0[sp]["meas49_net"] for sp in ("H1", "H2")),
            "2_pf_not_lower": all((s[sp]["pf"] or 0) >= (s0[sp]["pf"] or 0) for sp in ("H1", "H2")),
            "3_2021_25_not_hurt": s["2021-25"]["net"] >= s0["2021-25"]["net"] and s["2021-25"]["dd"] >= 1.10 * s0["2021-25"]["dd"],
            "4_eval": all(s[sp][e]["p10"] >= s0[sp][e]["p10"] - 2.0 and s[sp][e]["f10"] <= s0[sp][e]["f10"] + 2.0
                          for sp in ("H1", "H2") for e in ("e25", "e50")),
            "5_holm_p": ph < 0.05}


# ================================================================================================ D: divergence ablation
def md_cands_div(X, divmode, tf=5, osc="line", lv="all", W=24):
    """tools/second_md.md_cands with the divergence comparison replaced: 'none' = removed, 'inv' = inverted.
    Everything else (sweep, CISD close, a prior swing the extreme goes beyond) is the live code, copied."""
    H = X.htf(tf)
    LB = 48
    e12, e26, line, sg, hist = SM.macd_state(H["c"])
    a12, a26, a9 = 2 / 13, 2 / 27, 2 / 10
    ph, pl = SM.pivots(H["h"], H["l"])
    o, h, l, c, A = X.o, X.h, X.l, X.c, X.atr
    of5, closed = H["of5"], H["closed"]
    out = []
    for (i, dr, px) in SM.sweep_events(X, SM.LV[lv]):
        dday = X.day[i]
        ext, x = (l[i], i) if dr > 0 else (h[i], i)
        for j in range(i, min(i + W, X.n)):
            if X.day[j] != dday or X.mod[j] >= 930 and X.mod[j] < 1080:
                break
            if (dr > 0 and l[j] < ext) or (dr < 0 and h[j] > ext):
                ext, x = (l[j], j) if dr > 0 else (h[j], j)
            if j == x:
                continue
            lev = SM.cisd_level(c, o, x, dr)
            if lev is None or not ((c[j] - lev) * dr > 0):
                continue
            qx = of5[x]
            if closed[j] >= qx:
                ox = line[qx]
            else:
                cl = c[j]
                n12 = e12[qx - 1] + a12 * (cl - e12[qx - 1]); n26 = e26[qx - 1] + a26 * (cl - e26[qx - 1])
                ox = n12 - n26
            a_, b_ = max(0, qx - LB), qx - 3
            if b_ <= a_:
                break
            cand = np.flatnonzero((pl if dr > 0 else ph)[a_:b_ + 1]) + a_
            cand = cand[cand + 2 <= max(closed[j], 0)]
            if not len(cand):
                break
            P = cand[np.argmin(H["l"][cand])] if dr > 0 else cand[np.argmax(H["h"][cand])]
            pP = H["l"][P] if dr > 0 else H["h"][P]
            oP = line[P]
            if (ext - pP) * dr > 0:
                break
            div = (ox - oP) * dr > 0
            if divmode == "inv" and div:
                break
            if divmode == "live" and not div:
                break
            out.append({"j": int(j), "dir": int(dr), "ext": float(ext), "stops": {"ext": float(ext - dr * TICK)}, "cisd": lev,
                        "sweep_i": int(i), "level": float(px), "x": int(x),
                        "div": {"osc_ext": float(ox), "osc_prior": float(oP), "px_prior": float(pP)},
                        "f": {"depth": float((px - ext) * dr / A[i]) if A[i] > 0 else 0.0}})
            break
    out.sort(key=lambda z: z["j"])
    ded, seen = [], set()
    for z in out:
        if (z["j"], z["dir"]) not in seen:
            seen.add((z["j"], z["dir"])); ded.append(z)
    return ded


# ================================================================================================ main
def main():
    t0 = time.time()
    from engine import lit
    M = LR.E.ctx()["M"]
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **AR.MD_CFG["gen"])
    E20m = SM.ema(X.c, 20)
    bad = 0
    for z in C:
        a, b = AR.md_sim(X, z, None, E20m), SM.sim_x(X, z, AR.MD_CFG["sim"])
        bad += (a is None) != (b is None) or bool(a and (any(abs(a[k] - b[k]) > 1e-9 for k in ("x0", "x1", "e", "ex", "pts"))
                                                    or a["kind"] != b["kind"]))
    say(f"MACD candidates {len(C)}, identity mismatches vs second_md.sim_x: {bad}  ({time.time() - t0:.0f}s)")
    assert bad == 0
    outs = [AR.md_one(X, z, "live", E20m, []) for z in C]
    FLT = AR.MD_CFG["flt"]
    filt = SM.md_filter(FLT)
    base = MF.post(X, MF.greedy_skip(X, C, outs, FLT["kz"], FLT["maxpd"], filt, None))
    ref = AR.md_trades(X, C, "live", E20m, [])
    same = len(ref) == len(base) and all(MF.key(a) == MF.key(b) and abs(a["usd500"] - b["usd500"]) < 1e-6 for a, b in zip(ref, base))
    say(f"base trades {len(base)} == atlas_run.md_trades {len(ref)}: {same}")
    assert same
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = [str(x) for x in base_s + [x for x in X.dates if x > base_s[-1] and dt.date.fromisoformat(x).weekday() < 5]]
    chk = [x for x in sess if x >= "2026-07-01" or "2021-11-01" <= x <= "2025-12-31"]
    FE = Feat(X)
    say(f"features ready ({time.time() - t0:.0f}s)")
    # ---- A. ledger
    feat_c = {}                       # id(z) -> features (computed lazily for any candidate the screen needs)

    def fz(z, r):
        if id(z) not in feat_c:
            t = {"day": X.dates[X.Xday[r["x0"]]], "entry_t": int(X.Xt[r["x0"]]), "usd500": 0.0, "q": 1}
            feat_c[id(z)] = FE.row(z, r, t)
        return feat_c[id(z)]

    L = []
    for t in base:
        f = FE.row(t["_z"], t["_r"], t)
        feat_c[id(t["_z"])] = f
        f["day"] = t["day"]
        f["usd_meas49"] = round(t["usd500"] + t["q"] * 2.0 * (AR.ENTRY_X - MEAS_X), 2)
        L.append(f)
    div_cut = float(np.quantile([f["div_str"] for f in L], 1 / 3))
    for f in L:
        fl = flags(f, div_cut)
        f.update(fl)
        f["cause"] = cause(fl) if f["usd"] <= 0 else None
        f["cause_txt"] = CAUSE_TXT[f["cause"]] if f["cause"] else None
        f["path"] = path_tag(f) if f["usd"] <= 0 else ("target" if f["exit_raw"] == "target" else "won_" + f["exit_raw"])
    say(f"ledger {len(L)} trades ({time.time() - t0:.0f}s)")
    cols = list(L[0].keys())
    with open(OUT_C, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for f in L:
            w.writerow(f)
    res = {"meta": {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "data_end": X.dates[-1],
                    "candidates": len(C), "identity_mismatches": bad, "base_equals_md_trades": same, "trades": len(base),
                    "div_cut_C7": round(div_cut, 4), "entry_x_ticks": AR.ENTRY_X / TICK, "meas_x_ticks": 4.9,
                    "prereg": "DESIGN.md 8b96dbf0"}}
    s0 = stats(base, sess, SPN + ("12mo",))
    res["base"] = s0
    # per year
    yr = {}
    for y in range(2021, 2027):
        TT = [t for t in base if t["day"][:4] == str(y)]
        S = [x for x in sess if x[:4] == str(y) and x >= "2021-11-01"]
        yr[y] = money(TT, S)
    res["base_by_year"] = yr
    # ---- B. causes: loser vs winner rates per split
    spl = {sp: [f for f in L if SPANS[sp][0] <= f["day"] <= SPANS[sp][1]] for sp in ("H1", "H2", "2021-25", "12mo")}
    cz = {}
    for sp, F in spl.items():
        Lo, Wi = [f for f in F if f["usd"] <= 0], [f for f in F if f["usd"] > 0]
        cz[sp] = {"losers": len(Lo), "winners": len(Wi), "loser_usd": round(sum(f["usd"] for f in Lo)),
                  "first_cause": dict(collections.Counter(f["cause"] for f in Lo)),
                  "first_cause_usd": {k: round(sum(f["usd"] for f in Lo if f["cause"] == k)) for k in CAUSE_TXT},
                  "path": dict(collections.Counter(f["path"] for f in Lo)),
                  "flag_rate": {k: {"losers": round(100 * np.mean([f[k] for f in Lo]), 1) if Lo else None,
                                    "winners": round(100 * np.mean([f[k] for f in Wi]), 1) if Wi else None,
                                    "pf_with": _pf([f["usd"] for f in F if f[k]]), "pf_without": _pf([f["usd"] for f in F if not f[k]]),
                                    "n_with": sum(1 for f in F if f[k])} for k in CAUSE_TXT if k != "C8_none"}}
    res["causes"] = cz
    # feature medians: winners vs losers per split, and drift 2021-25 vs 2026
    num = [c for c in cols if isinstance(L[0][c], (int, float)) and not isinstance(L[0][c], bool) and c not in
           ("side", "entry", "stop", "target", "usd", "q", "R", "usd_meas49", "sweep_level")]
    fm = {}
    for c in num:
        row = {}
        for sp, F in spl.items():
            wv = [f[c] for f in F if f["usd"] > 0 and f[c] is not None]
            lv = [f[c] for f in F if f["usd"] <= 0 and f[c] is not None]
            row[sp] = [round(float(np.median(wv)), 3) if wv else None, round(float(np.median(lv)), 3) if lv else None]
        fm[c] = row
    res["feature_medians_win_lose"] = fm
    # ---- C. fix screen
    H1 = [f for f in L if SPANS["H1"][0] <= f["day"] <= SPANS["H1"][1]]
    rules = {}
    for c in FEATS:
        v = np.array([f[c] for f in H1 if f[c] is not None], float)
        lo_c, hi_c = float(np.quantile(v, 1 / 3)), float(np.quantile(v, 2 / 3))
        rules[c + "_lo"] = (c, "lo", lo_c)
        rules[c + "_hi"] = (c, "hi", hi_c)
    for k in ("C1_news", "C2_against_htf", "C3_stop_in_noise", "C4_late_entry", "C5_into_level", "C6_chop", "C7_weak_div"):
        rules["skip_" + k] = (k, "flag", None)
    rules["skip_C2_or_C5"] = (("C2_against_htf", "C5_into_level"), "flag2", None)

    def make(rule):
        c, kind, cut = rule

        def fn(z, r):
            f = fz(z, r)
            if kind == "lo":
                return f[c] is not None and f[c] < cut
            if kind == "hi":
                return f[c] is not None and f[c] > cut
            fl = flags(f, div_cut)
            if kind == "flag":
                return fl[c]
            return fl[c[0]] or fl[c[1]]
        return fn
    D0 = AR.daily500(base, chk)
    V, ps = {}, {}
    for nm, rule in rules.items():
        T = MF.post(X, MF.greedy_skip(X, C, outs, FLT["kz"], FLT["maxpd"], filt, make(rule)))
        s = stats(T, sess)
        by_year, by_span, rem, add = MF.diff_by_year(base, T)
        ps[nm] = AR.perm_p(AR.daily500(T, chk) - D0)
        V[nm] = {"rule": [rule[0] if isinstance(rule[0], str) else "+".join(rule[0]), rule[1], None if rule[2] is None else round(rule[2], 4)],
                 "stats": s, "by_span": by_span, "by_year": by_year, "p": round(ps[nm], 4),
                 "fires_2026": all(by_span[sp]["removed"] + by_span[sp]["added"] > 0 for sp in ("H1", "H2"))}
        say(f"{nm:28s} " + "  ".join(f"{sp} {s[sp]['n']:3d} {s[sp]['net']:+7d} ({s[sp]['net'] - s0[sp]['net']:+6d})" for sp in SPN)
            + f"  p {ps[nm]:.3f}  ({time.time() - t0:.0f}s)")
    ph = MF.holm(ps)
    for nm, v in V.items():
        v["p_holm"] = ph[nm]
        g = gates(v["stats"], s0, ph[nm])
        v["gates"] = g
        if not v["fires_2026"]:
            vd = "REJECT (does not fire in a 2026 half)"
        elif all(g.values()):
            vd = "CANDIDATE"
        elif all(g[k] for k in list(g)[:4]):
            vd = "KEEP TESTING"
        else:
            vd = "REJECT"
        v["verdict"] = vd
    res["variants"] = V
    # ---- D. is MACD the edge?
    Dres = {}
    for mode in ("live", "none", "inv"):
        CC = md_cands_div(X, mode)
        oo = [AR.md_one(X, z, "live", E20m, []) for z in CC]
        TT = MF.post(X, MF.greedy_skip(X, CC, oo, FLT["kz"], FLT["maxpd"], filt, None))
        Dres[mode] = {"candidates": len(CC), "stats": stats(TT, sess)}
        say(f"D {mode}: " + "  ".join(f"{sp} n {Dres[mode]['stats'][sp]['n']} pf {Dres[mode]['stats'][sp]['pf']} net {Dres[mode]['stats'][sp]['net']:+}" for sp in SPN))
    same_live = Dres["live"]["stats"]["H1"]["net"] == s0["H1"]["net"] and Dres["live"]["stats"]["2021-25"]["net"] == s0["2021-25"]["net"]
    pf = lambda m, sp: Dres[m]["stats"][sp]["pf"] or 0
    if all(pf("none", sp) >= pf("live", sp) for sp in SPN):
        rd = "the MACD divergence adds nothing"
    elif all(pf("live", sp) > pf("none", sp) for sp in SPN):
        rd = "the divergence is the edge"
    else:
        rd = "mixed"
    res["D"] = {"copy_equals_live": same_live, "reading": rd, **Dres}
    say("D reading:", rd, "copy==live:", same_live)
    tmp = OUT_J + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    os.replace(tmp, OUT_J)
    say(f"wrote {OUT_J} ({time.time() - t0:.0f}s)")


def _pf(u):
    u = np.asarray(u, float)
    g = -u[u < 0].sum()
    return round(float(u[u > 0].sum() / g), 2) if g > 0 else None


if __name__ == "__main__":
    try:
        main()
    finally:
        if MF._TMP:
            import shutil
            shutil.rmtree(MF._TMP, ignore_errors=True)
