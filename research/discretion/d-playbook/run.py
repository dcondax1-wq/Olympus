"""d-playbook: NQ setup x context map, exactly as PREREG.md (commit 4287fdea). Paper research only.

    python -X utf8 research/discretion/d-playbook/run.py
Writes trades.csv.gz, cells.csv, playbook.json next to this file.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

TICK, PV, COMM = 0.25, 2.0, 1.90
A0, A1, B0, B1 = "2021-10-18", "2025-12-31", "2026-01-01", "2026-12-22"
MIN_A, MIN_B = 30, 20
Q_BH, A_HOLM = 0.10, 0.05
PREREG_COMMIT = "4287fdea"


# ------------------------------------------------------------------------------------------- stats helpers
def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-30 else 1e-30)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-30 else 1e-30
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-30 else 1e-30
        de = d * c
        h *= de
        if abs(de - 1) < 1e-12:
            break
    return h


def _ibeta(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def t_sf(t, df):
    """P(T > t) for Student t."""
    x = df / (df + t * t)
    p = 0.5 * _ibeta(df / 2, 0.5, x)
    return p if t > 0 else 1 - p


def p_mean(x, side):
    """one-sided p of mean(x) > 0 (side=+1) or < 0 (side=-1)."""
    n = len(x)
    if n < 3:
        return 1.0
    s = x.std(ddof=1)
    if s == 0:
        return 0.0 if np.sign(x.mean()) == side else 1.0
    return t_sf(side * x.mean() / (s / math.sqrt(n)), n - 1)


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (99.0 if g > 0 else 0.0)


def bh(p, q):
    p = np.asarray(p, float)
    m = len(p)
    if m == 0:
        return np.zeros(0, bool)
    o = np.argsort(p)
    ok = p[o] <= q * np.arange(1, m + 1) / m
    k = np.max(np.flatnonzero(ok)) + 1 if ok.any() else 0
    out = np.zeros(m, bool)
    out[o[:k]] = True
    return out


def holm(p, a):
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p)
    out = np.zeros(m, bool)
    for r, i in enumerate(o):
        if p[i] <= a / (m - r):
            out[i] = True
        else:
            break
    return out


# ------------------------------------------------------------------------------------------- data
def build():
    b = H.load_bars("NQ", "5m").copy()
    b["ema9"] = b["close"].ewm(span=9, adjust=False).mean()
    b["ema20"] = b["close"].ewm(span=20, adjust=False).mean()
    r = b[b.rth]
    on = b[(~b.rth) & ((b["mod"] >= 18 * 60) | (b["mod"] < 570))]
    d = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    d = d.join(on.groupby("day").agg(onh=("high", "max"), onl=("low", "min")))
    d["rng"] = d.h - d.l
    d["onr"] = d.onh - d.onl
    d["pdh"], d["pdl"], d["pdc"], d["pdo"] = d.h.shift(1), d.l.shift(1), d.c.shift(1), d.o.shift(1)
    d["adr20"] = d.rng.rolling(20).mean().shift(1)
    d["onr20"] = d.onr.rolling(20).mean().shift(1)
    # prior-day type
    inside = (d.h.shift(1) < d.h.shift(2)) & (d.l.shift(1) > d.l.shift(2))
    trend = (d.c.shift(1) - d.o.shift(1)).abs() >= 0.6 * d.rng.shift(1)
    d["pdtype"] = np.where(inside, "inside", np.where(trend, "trend", "normal"))
    # VIX / GEX prior-day
    vix = H.context_1d("VIX")["close"]
    vix.index = vix.index.normalize()
    gex = H.context_1d("GEX")["gex"]
    gex.index = gex.index.normalize()
    days = d.index
    vix_prev = vix.reindex(vix.index.union(days)).sort_index()
    vchg = vix.pct_change()
    d["vix"] = [vix[vix.index < x].iloc[-1] if (vix.index < x).any() else np.nan for x in days]
    d["vixchg"] = [vchg[vchg.index < x].iloc[-1] if (vchg.index < x).any() else np.nan for x in days]
    d["gex"] = [gex[gex.index < x].iloc[-1] if (gex.index < x).any() else np.nan for x in days]
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    news_days = set(pd.to_datetime(ev.loc[ev.impact == "high", "date"]).dt.normalize())
    d["news"] = ["news" if x in news_days else "quiet" for x in days]
    del vix_prev
    return b, d


def es_map():
    e = H.load_bars("ES", "5m")
    e = e[e.rth]
    op = e.groupby("day")["open"].transform("first")
    return dict(zip(e["t"].to_numpy(), (e["close"] - op).to_numpy()))


# ------------------------------------------------------------------------------------------- setups
def signals(b, d):
    out = []

    def add(setup, t_bar, side, stop, entry_ref, limit=None):
        risk = abs(entry_ref - stop)
        if risk < TICK:
            return
        s = {"setup": setup, "time": int(t_bar) + 300, "side": side, "stop": stop,
             "target": entry_ref + side * 2 * risk, "sig_t": int(t_bar)}
        if limit is not None:
            s["limit"] = limit
            s["limit_until"] = int(t_bar) + 300 + 12 * 300
        out.append(s)

    rth = b[b.rth]
    for day, g in rth.groupby("day"):
        if day not in d.index:
            continue
        D = d.loc[day]
        if not np.isfinite(D.adr20) or not np.isfinite(D.pdh) or not np.isfinite(D.onh):
            continue
        adr = D.adr20
        t = g["t"].to_numpy(); o = g["open"].to_numpy(); h = g["high"].to_numpy(); l = g["low"].to_numpy()
        c = g["close"].to_numpy(); v = g["volume"].to_numpy(float); mod = g["mod"].to_numpy()
        e9 = g["ema9"].to_numpy(); e20 = g["ema20"].to_numpy()
        tp = (h + l + c) / 3
        vw = np.cumsum(tp * v) / np.maximum(np.cumsum(v), 1)
        n = len(g)
        if n < 20 or mod[0] != 570:
            continue
        ropen = o[0]
        hh = np.maximum.accumulate(h); ll = np.minimum.accumulate(l)
        ib = (mod < 630)
        if ib.sum() < 12:
            continue
        ibh, ibl = h[ib].max(), l[ib].min()
        ibm = (ibh + ibl) / 2
        lv_hi = [("PDH", D.pdh), ("ONH", D.onh)]
        lv_lo = [("PDL", D.pdl), ("ONL", D.onl)]

        # 1 SWEEP (wick only)
        done = {1: False, -1: False}
        for i in range(1, n):
            if mod[i] > 900:
                break
            for side, levels in ((-1, lv_hi), (1, lv_lo)):
                if done[side]:
                    continue
                for _, L in levels:
                    if side == -1:
                        if ropen >= L or hh[i - 1] >= L:
                            continue
                        if h[i] >= L + TICK and c[i] < L:
                            add("SWEEP", t[i], -1, h[i] + TICK, c[i]); done[-1] = True; break
                    else:
                        if ropen <= L or ll[i - 1] <= L:
                            continue
                        if l[i] <= L - TICK and c[i] > L:
                            add("SWEEP", t[i], 1, l[i] - TICK, c[i]); done[1] = True; break

        # 2 RETEST
        done = {1: False, -1: False}
        for i in range(1, n):
            if mod[i] > 900:
                break
            for side, levels in ((1, lv_hi), (-1, lv_lo)):
                if done[side]:
                    continue
                for _, L in levels:
                    prev_inside = (c[i - 1] <= L) if side == 1 else (c[i - 1] >= L)
                    brk = (c[i] > L) if side == 1 else (c[i] < L)
                    if prev_inside and brk and ((ropen < L) if side == 1 else (ropen > L)):
                        if side == 1:
                            stop = L - max(L - l[i], 0.05 * adr) - TICK
                        else:
                            stop = L + max(h[i] - L, 0.05 * adr) + TICK
                        add("RETEST", t[i], side, stop, L, limit=L); done[side] = True; break

        # 3/4 VWAP reclaim / reject
        below = c < vw
        above = c > vw
        done_rc = {1: False, -1: False}; done_rj = {1: False, -1: False}
        for i in range(6, n):
            if mod[i] < 600:
                continue
            if mod[i] > 900:
                break
            run_b = below[i - 6:i].all()
            run_a = above[i - 6:i].all()
            if run_b:
                j = i - 1
                while j > 0 and below[j - 1]:
                    j -= 1
                if not done_rc[1] and c[i] > vw[i]:
                    add("VWAP_RECLAIM", t[i], 1, l[j:i + 1].min() - TICK, c[i]); done_rc[1] = True
                elif not done_rj[-1] and h[i] >= vw[i] and c[i] < vw[i]:
                    add("VWAP_REJECT", t[i], -1, max(h[i], c[i] + 0.05 * adr) + TICK, c[i]); done_rj[-1] = True
            if run_a:
                j = i - 1
                while j > 0 and above[j - 1]:
                    j -= 1
                if not done_rc[-1] and c[i] < vw[i]:
                    add("VWAP_RECLAIM", t[i], -1, h[j:i + 1].max() + TICK, c[i]); done_rc[-1] = True
                elif not done_rj[1] and l[i] <= vw[i] and c[i] > vw[i]:
                    add("VWAP_REJECT", t[i], 1, min(l[i], c[i] - 0.05 * adr) - TICK, c[i]); done_rj[1] = True

        # 5 IB extension
        done = {1: False, -1: False}
        for i in range(12, n):
            if mod[i] > 900:
                break
            if not done[1] and c[i] > ibh:
                add("IB_EXT", t[i], 1, ibm, c[i]); done[1] = True
            if not done[-1] and c[i] < ibl:
                add("IB_EXT", t[i], -1, ibm, c[i]); done[-1] = True

        # 6 OPEN_DRIVE (bars 0..2 = 09:30-09:45)
        mv = c[2] - ropen
        if abs(mv) >= 0.15 * adr:
            if mv > 0 and l[:3].min() >= ropen - TICK:
                add("OPEN_DRIVE", t[2], 1, l[:3].min() - TICK, c[2])
            if mv < 0 and h[:3].max() <= ropen + TICK:
                add("OPEN_DRIVE", t[2], -1, h[:3].max() + TICK, c[2])

        # 6A OPEN_DRIVE_A (PREREG addendum A)
        if abs(mv) >= 0.10 * adr:
            if mv > 0 and l[:3].min() >= ropen - 0.05 * adr:
                add("OPEN_DRIVE_A", t[2], 1, l[:3].min() - TICK, c[2])
            if mv < 0 and h[:3].max() <= ropen + 0.05 * adr:
                add("OPEN_DRIVE_A", t[2], -1, h[:3].max() + TICK, c[2])

        # 7 OPEN_FADE
        gp = ropen - D.pdc
        if abs(gp) >= 0.10 * adr:
            if gp > 0 and c[0] < o[0]:
                add("OPEN_FADE", t[0], -1, h[0] + TICK, c[0])
            if gp < 0 and c[0] > o[0]:
                add("OPEN_FADE", t[0], 1, l[0] - TICK, c[0])

        # 8 FAILED_AUCTION at ONH / ONL
        for side, L in ((-1, D.onh), (1, D.onl)):
            for i in range(1, n):
                if mod[i] > 720:
                    break
                beyond = (c[i] > L) if side == -1 else (c[i] < L)
                if beyond:
                    for k in range(i + 1, min(i + 7, n)):
                        back = (c[k] < L) if side == -1 else (c[k] > L)
                        if back:
                            ext = h[i:k + 1].max() + TICK if side == -1 else l[i:k + 1].min() - TICK
                            add("FAILED_AUCTION", t[k], side, ext, c[k])
                            break
                    break

        # 9 EMA_PULLBACK
        done = {1: False, -1: False}
        for i in range(12, n):
            if mod[i] < 630:
                continue
            if mod[i] > 870:
                break
            if not done[1] and e9[i] > e20[i] and c[i] > vw[i] and hh[i - 1] > ibh and l[i] <= e20[i] and c[i] > e20[i]:
                add("EMA_PULLBACK", t[i], 1, min(l[i], c[i] - 0.05 * adr) - TICK, c[i]); done[1] = True
            if not done[-1] and e9[i] < e20[i] and c[i] < vw[i] and ll[i - 1] < ibl and h[i] >= e20[i] and c[i] < e20[i]:
                add("EMA_PULLBACK", t[i], -1, max(h[i], c[i] + 0.05 * adr) + TICK, c[i]); done[-1] = True
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------- contexts
def tag(tr, d, esm):
    D = d.reindex(tr["day"].values)
    side = tr["side"].to_numpy()
    o = D["o"].to_numpy(); adr = D["adr20"].to_numpy()
    tr["daytype"] = np.where((o > D["pdh"].to_numpy()) | (o < D["pdl"].to_numpy()), "imbalance", "balance")
    x = D["onr"].to_numpy() / D["onr20"].to_numpy()
    tr["onr"] = np.where(x < 0.75, "low", np.where(x > 1.25, "high", "mid"))
    gp = (o - D["pdc"].to_numpy()) / adr
    ag = np.abs(gp)
    tr["gap"] = np.where(ag < 0.10, "small", np.where(ag > 0.30, "large", "med"))
    tr["gapdir"] = np.where(ag < 0.10, "none", np.where(np.sign(gp) == side, "with", "against"))
    vx = D["vix"].to_numpy()
    tr["vix"] = np.select([vx < 15, vx < 20, vx < 25, vx >= 25], ["<15", "15-20", "20-25", ">25"], "na")
    vc = D["vixchg"].to_numpy()
    tr["vixchg"] = np.where(vc < -0.05, "down", np.where(vc > 0.05, "up", "flat"))
    gx = D["gex"].to_numpy()
    tr["gex"] = np.where(np.isnan(gx), "na", np.where(gx >= 0, "pos", "neg"))
    tr["news"] = D["news"].to_numpy()
    m = tr["et"].dt.hour * 60 + tr["et"].dt.minute
    tr["tod"] = np.select([m < 630, m < 720, m < 840], ["0930-1030", "1030-1200", "1200-1400"], "1400-1500")
    tr["pdtype"] = D["pdtype"].to_numpy()
    es = np.array([esm.get(int(s), np.nan) for s in tr["sig_t"]])
    tr["es"] = np.where(np.isnan(es), "na", np.where(np.sign(es) == side, "with", "against"))
    tr["all"] = "all"
    return tr


CTX = ["all", "daytype", "onr", "gap", "gapdir", "vix", "vixchg", "gex", "news", "tod", "pdtype", "es"]


def cell_stats(x_r, x_usd, x_250, weeks):
    return {"n": int(len(x_r)), "win": round(100 * float((x_usd > 0).mean()), 1) if len(x_r) else None,
            "avgR": round(float(x_r.mean()), 3) if len(x_r) else None, "PF": round(pf(x_usd), 2) if len(x_r) else None,
            "usd_1mnq": round(float(x_usd.sum()), 0), "usd_250": round(float(x_250.sum()), 0),
            "tr_wk": round(len(x_r) / weeks, 2)}


def main():
    b, d = build()
    sig = signals(b, d)
    print("signals", sig.groupby("setup").size().to_dict())
    rows = []
    for k, s in sig.iterrows():
        one = pd.DataFrame([s.drop(["setup", "sig_t"]).dropna().to_dict()])
        tr = H.simulate(one, "NQ", eod_mod=955)
        if len(tr):
            r = tr.iloc[0].to_dict()
            r["setup"], r["sig_t"] = s["setup"], s["sig_t"]
            rows.append(r)
    tr = pd.DataFrame(rows)
    tr["et"] = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    q = np.clip(np.floor(250.0 / (tr["risk_pts"] * PV)), 1, 40)
    tr["qty250"] = q
    tr["usd250"] = (tr["pts"] * PV - COMM) * q
    tr = tag(tr, d, es_map())
    tr["period"] = np.where(tr["day"] <= pd.Timestamp(A1), "A", "B")
    tr = tr[tr["day"] >= pd.Timestamp(A0)]
    tr.drop(columns=["et"]).to_csv(os.path.join(HERE, "trades.csv.gz"), index=False)

    wk = {"A": (pd.Timestamp(A1) - pd.Timestamp(A0)).days / 7, "B": (pd.Timestamp(B1) - pd.Timestamp(B0)).days / 7}
    wk_es_A = (pd.Timestamp(A1) - pd.Timestamp("2025-04-14")).days / 7
    cells = []
    for setup, g in tr.groupby("setup"):
        for ctx in CTX:
            for val, gg in g.groupby(ctx):
                if val == "na":
                    continue
                rec = {"setup": setup, "context": ctx, "bin": val}
                for per in ("A", "B"):
                    x = gg[gg.period == per]
                    w = wk_es_A if (ctx == "es" and per == "A") else wk[per]
                    st = cell_stats(x["r"].to_numpy(float), x["usd"].to_numpy(float), x["usd250"].to_numpy(float), w)
                    st["p_pos"] = p_mean(x["r"].to_numpy(float), 1)
                    st["p_neg"] = p_mean(x["r"].to_numpy(float), -1)
                    rec.update({f"{k}_{per}": v for k, v in st.items()})
                cells.append(rec)
    c = pd.DataFrame(cells)
    c["eligible"] = (c.n_A >= MIN_A) & (c.n_B >= MIN_B)
    c["good_both"] = c.eligible & (c.avgR_A > 0) & (c.avgR_B > 0) & (c.PF_A >= 1.15) & (c.PF_B >= 1.15)
    c["bad_both"] = c.eligible & (c.avgR_A < 0) & (c.avgR_B < 0) & (c.PF_A < 0.87) & (c.PF_B < 0.87)
    c["p_good"] = np.maximum(c.p_pos_A, c.p_pos_B)
    c["p_bad"] = np.maximum(c.p_neg_A, c.p_neg_B)
    e = c.eligible.to_numpy()
    for col, pcol in (("bh_good", "p_good"), ("bh_bad", "p_bad")):
        c[col] = False
        c.loc[e, col] = bh(c.loc[e, pcol].to_numpy(), Q_BH)
    for col, pcol in (("holm_good", "p_good"), ("holm_bad", "p_bad")):
        c[col] = False
        c.loc[e, col] = holm(c.loc[e, pcol].to_numpy(), A_HOLM)
    c["minR"] = np.minimum(c.avgR_A, c.avgR_B)
    c["maxR"] = np.maximum(c.avgR_A, c.avgR_B)
    c.to_csv(os.path.join(HERE, "cells.csv"), index=False)

    el = c[c.eligible]
    best = el[el.good_both].sort_values("minR", ascending=False).head(10)
    worst = el[el.bad_both].sort_values("maxR").head(10)
    if len(worst) < 10:   # fill with the worst eligible cells even if not "bad in both"
        worst = pd.concat([worst, el[~el.index.isin(worst.index)].sort_values("maxR").head(10 - len(worst))])
    keep = ["setup", "context", "bin", "n_A", "win_A", "avgR_A", "PF_A", "usd_1mnq_A", "usd_250_A", "tr_wk_A",
            "n_B", "win_B", "avgR_B", "PF_B", "usd_1mnq_B", "usd_250_B", "tr_wk_B", "p_good", "p_bad",
            "good_both", "bad_both", "bh_good", "bh_bad", "holm_good", "holm_bad"]
    base = c[c.context == "all"][keep]
    out = {
        "lane": "d-playbook", "prereg": "research/discretion/d-playbook/PREREG.md", "prereg_commit": PREREG_COMMIT,
        "periods": {"A": [A0, A1], "B": [B0, B1]}, "min_trades": {"A": MIN_A, "B": MIN_B},
        "correction": f"Benjamini-Hochberg FDR q={Q_BH} over {int(e.sum())} eligible cells (p = max of the two periods' one-sided "
                      f"t-test p, intersection-union); Holm {A_HOLM} as the strict line",
        "cells_total": int(len(c)), "cells_eligible": int(e.sum()),
        "good_both": int(c.good_both.sum()), "bad_both": int(c.bad_both.sum()),
        "bh_good": int(c.bh_good.sum()), "bh_bad": int(c.bh_bad.sum()),
        "holm_good": int(c.holm_good.sum()), "holm_bad": int(c.holm_bad.sum()),
        "baseline": json.loads(base.to_json(orient="records")),
        "best10": json.loads(best[keep].to_json(orient="records")),
        "worst10": json.loads(worst[keep].to_json(orient="records")),
        "good_cells": json.loads(c[c.good_both][keep].sort_values("p_good").to_json(orient="records")),
        "never_trade": json.loads(c[c.bad_both][keep].sort_values("p_bad").to_json(orient="records")),
    }
    with open(os.path.join(HERE, "playbook.json"), "w") as f:
        json.dump(out, f, indent=1)
    pd.set_option("display.width", 250)
    cols = ["setup", "context", "bin", "n_A", "avgR_A", "PF_A", "usd_1mnq_A", "n_B", "avgR_B", "PF_B", "usd_1mnq_B", "p_good", "p_bad", "bh_good", "bh_bad"]
    print(base[cols[:3] + cols[3:]].to_string())
    print("\nBEST\n", best[cols].to_string())
    print("\nWORST\n", worst[cols].to_string())
    print({k: out[k] for k in ("cells_total", "cells_eligible", "good_both", "bad_both", "bh_good", "bh_bad", "holm_good", "holm_bad")})


if __name__ == "__main__":
    main()
