"""WAVE 1211 ml-meta: the shared per-trade feature set at the entry bar for every LIT + ATLAS trade (closed bars only).

    python -X utf8 research/wave1211/ml-meta/features.py      -> research/runs/_cache/w1211_feats.pkl + ledger_features.csv.gz
Inputs: research/runs/_cache/w1211_lit_trades.pkl (gen_lit.py), research/runs/atlas_fresh_fixed.json, data/NQ_5m/15m/1h.csv,
VIX/VXN_1d.csv, data/news/events.csv. A cut-data check recomputes 20 random trades on bars truncated at the entry.
"""
from __future__ import annotations

import json
import os
import pickle
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CACHE = os.path.join(ROOT, "research", "runs", "_cache")
ET = ZoneInfo("America/New_York")
TF = {"5m": 300, "15m": 900, "1h": 3600}


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()


def indicators(df):
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = {"close": c, "atr": wilder(tr, 14)}
    for n in (9, 21, 50, 200):
        out[f"ema{n}"] = ema(c, n)
    m = ema(c, 12) - ema(c, 26)
    out["macd"] = m
    out["macd_hist"] = m - ema(m, 9)
    d = np.diff(c, prepend=c[0])
    up, dn = wilder(np.clip(d, 0, None), 14), wilder(np.clip(-d, 0, None), 14)
    out["rsi"] = 100 - 100 / (1 + up / np.where(dn == 0, 1e-9, dn))
    ph, pl = np.r_[h[0], h[:-1]], np.r_[l[0], l[:-1]]
    pdm = np.where((h - ph > pl - l) & (h - ph > 0), h - ph, 0.0)
    mdm = np.where((pl - l > h - ph) & (pl - l > 0), pl - l, 0.0)
    atr = out["atr"]
    pdi, mdi = 100 * wilder(pdm, 14) / atr, 100 * wilder(mdm, 14) / atr
    dx = 100 * abs(pdi - mdi) / np.where(pdi + mdi == 0, 1e-9, pdi + mdi)
    out["adx"] = wilder(dx, 14)
    out["low"], out["high"] = l, h
    return out


class Mkt:
    def __init__(self, upto=None):
        self.df = {}
        self.ind = {}
        for k in TF:
            df = pd.read_csv(os.path.join(ROOT, "data", f"NQ_{k}.csv"))
            if upto is not None:
                df = df[df.time + TF[k] <= upto].reset_index(drop=True)
            self.df[k] = df
            self.ind[k] = indicators(df)
            self.ind[k]["t"] = df.time.to_numpy()
        d5 = self.df["5m"]
        et = pd.to_datetime(d5.time, unit="s", utc=True).dt.tz_convert(ET)
        sess = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")      # 18:00 ET opens the next day's session
        self.t5 = d5.time.to_numpy()
        self.sess5 = sess.to_numpy()
        self.mins5 = (et.dt.hour * 60 + et.dt.minute).to_numpy()
        self.h5, self.l5, self.c5, self.o5 = (d5[k].to_numpy(float) for k in ("high", "low", "close", "open"))
        tp = (self.h5 + self.l5 + self.c5) / 3
        v = d5.volume.to_numpy(float)
        g = pd.Series(sess.to_numpy())
        self.vwap = (pd.Series(tp * v).groupby(g).cumsum() / pd.Series(v).groupby(g).cumsum().replace(0, np.nan)).to_numpy()
        # session aggregates (complete sessions)
        S = pd.DataFrame({"s": sess, "h": self.h5, "l": self.l5, "c": self.c5, "o": self.o5, "m": self.mins5})
        agg = S.groupby("s").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), o=("o", "first"))
        rth = S[(S.m >= 570) & (S.m < 960)].groupby("s").agg(rh=("h", "max"), rl=("l", "min"), rc=("c", "last"), ro=("o", "first"))
        agg = agg.join(rth)
        pc = agg.c.shift(1)
        tr = np.maximum(agg.h - agg.l, np.maximum(abs(agg.h - pc), abs(agg.l - pc)))
        agg["atr_d"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
        agg["e20"], agg["e50"] = agg.c.ewm(span=20, adjust=False).mean(), agg.c.ewm(span=50, adjust=False).mean()
        dts = pd.to_datetime(agg.index)
        agg["wk"] = (dts - pd.to_timedelta(dts.weekday, unit="D")).strftime("%Y-%m-%d")
        wk = agg.groupby("wk").agg(wh=("h", "max"), wl=("l", "min"))
        self.agg, self.wk = agg, wk
        self.sess_list = list(agg.index)
        self.sess_pos = {s: i for i, s in enumerate(self.sess_list)}
        vix = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv"))
        vxn = pd.read_csv(os.path.join(ROOT, "data", "VXN_1d.csv"))
        self.vix = dict(zip(vix.date.astype(str), vix.close))
        self.vxn = dict(zip(vxn.date.astype(str), vxn.close))
        self.vdates = sorted(self.vix)
        self.xdates = sorted(self.vxn)
        ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
        ev = ev[ev.impact.astype(str).str.lower() == "high"]
        ts = [int(pd.Timestamp(f"{d} {t}", tz=ET).timestamp()) for d, t in zip(ev.date, ev.time_et) if isinstance(t, str) and ":" in t]
        self.news = np.array(sorted(ts))

    def last(self, k, t):
        """index of the last bar of timeframe k that CLOSED at or before t (open + tf <= t)."""
        return int(np.searchsorted(self.ind[k]["t"], t - TF[k], side="right")) - 1

    def prior(self, table, dates, day):
        i = int(np.searchsorted(dates, day)) - 1          # the last close strictly before the session's date
        return table[dates[i]] if i >= 0 else np.nan

    def feats(self, t, side, risk, px_hint=None):
        f = {}
        i5 = self.last("5m", t)
        if i5 < 300:
            return None
        I5 = self.ind["5m"]
        px = float(px_hint) if px_hint is not None else float(I5["close"][i5])
        atr5 = float(I5["atr"][i5])
        for k in TF:
            I = self.ind[k]; i = self.last(k, t)
            c = I["close"][i]
            for n in (9, 21, 50, 200):
                f[f"ema{n}_{k}_side"] = side * np.sign(c - I[f"ema{n}"][i])
            f[f"macd_hist_{k}"] = side * I["macd_hist"][i] / I["atr"][i]
            if k in ("5m", "1h"):
                e9, e21, e50 = I["ema9"][i], I["ema21"][i], I["ema50"][i]
                st = 1 if e9 > e21 > e50 else (-1 if e9 < e21 < e50 else 0)
                f[f"ema_stack_{k}"] = side * st
                f[f"rsi14_{k}"] = side * (I["rsi"][i] - 50)
        I1 = self.ind["1h"]; i1 = self.last("1h", t)
        f["ema21_5m_slope"] = side * (I5["ema21"][i5] - I5["ema21"][i5 - 6]) / atr5
        f["ema50_1h_slope"] = side * (I1["ema50"][i1] - I1["ema50"][i1 - 6]) / I1["atr"][i1]
        c1, e21, e50 = I1["close"][i1], I1["ema21"][i1], I1["ema50"][i1]
        tr1 = 1 if (c1 > e50 and e21 > e50) else (-1 if (c1 < e50 and e21 < e50) else 0)
        f["htf_trend_1h"] = side * tr1
        f["with_trend"] = float(side * tr1 > 0)
        f["adx14_5m"] = I5["adx"][i5]
        f["atr14_5m_pts"] = atr5
        # MACD divergence 5m: a fresh 24-bar extreme against the trade in the last 3 bars, MACD line better than at the prior one
        lo = I5["low"] if side > 0 else -I5["high"]
        m = I5["macd"] * side
        w = slice(i5 - 23, i5 + 1)
        ext_now = lo[i5 - 2: i5 + 1].min()
        ext_prev_i = i5 - 23 + int(np.argmin(lo[i5 - 23: i5 - 5]))
        f["macd_div_5m"] = float(ext_now <= lo[w].min() and m[i5] > m[ext_prev_i])
        # session context
        s = self.sess5[i5]
        p = self.sess_pos[s]
        A = self.agg
        if p < 60:
            return None
        prev = A.iloc[p - 1]
        atr_d = float(prev.atr_d)
        f["atr14_1d_pts"] = atr_d
        e20, e50d = float(prev.e20), float(prev.e50)
        cd = float(prev.c)
        trd = 1 if (cd > e50d and e20 > e50d) else (-1 if (cd < e50d and e20 < e50d) else 0)
        f["htf_trend_1d"] = side * trd
        f["vix"] = self.prior(self.vix, self.vdates, s)
        f["vxn"] = self.prior(self.vxn, self.xdates, s)
        j0 = int(np.searchsorted(self.sess5, s, side="left")) if False else None
        # bars of this session closed before entry
        k0 = i5
        while k0 > 0 and self.sess5[k0 - 1] == s:
            k0 -= 1
        sh, sl = self.h5[k0: i5 + 1], self.l5[k0: i5 + 1]
        mins = self.mins5[k0: i5 + 1]
        on = mins < 570
        on = on | (mins >= 1080)
        onh = sh[on].max() if on.any() else np.nan
        onl = sl[on].min() if on.any() else np.nan
        pdh, pdl = float(prev.rh) if not np.isnan(prev.rh) else float(prev.h), float(prev.rl) if not np.isnan(prev.rl) else float(prev.l)
        wk_s = A.iloc[p].wk
        wprev = self.wk.loc[: wk_s].iloc[:-1]
        wkh, wkl = (float(wprev.wh.iloc[-1]), float(wprev.wl.iloc[-1])) if len(wprev) else (np.nan, np.nan)
        vw = float(self.vwap[i5])
        r100 = round(px / 100) * 100
        r100 = r100 + 100 * side if side * (r100 - px) <= 0 else r100   # the next round 100 in the trade's direction
        lv = {"pdh": pdh, "pdl": pdl, "onh": onh, "onl": onl, "wkh": wkh, "wkl": wkl, "vwap": vw, "round100": r100}
        ahead = []
        for k, v in lv.items():
            d = side * (v - px) / risk if v == v else np.nan
            f[f"dist_{k}_R"] = d
            if d == d and d > 0.05:
                ahead.append(d)
        f["room_to_next_level_R"] = min(min(ahead), 20.0) if ahead else 20.0
        f["prior_day_range_pts"] = (float(prev.h) - float(prev.l)) / atr_d
        m_now = int(self.mins5[i5])
        rth_open_i = None
        if 570 <= m_now < 1080 or m_now < 570:
            pass
        ro = [j for j in range(k0, i5 + 1) if self.mins5[j] == 570]
        f["gap_pts"] = side * (self.o5[ro[0]] - float(prev.rc)) / atr_d if ro and prev.rc == prev.rc else 0.0
        f["overnight_range_pts"] = (onh - onl) / atr_d if onh == onh else np.nan
        f["news_tier1_within_30m"] = float(len(self.news) and np.any(abs(self.news[max(0, np.searchsorted(self.news, t) - 2): np.searchsorted(self.news, t) + 2] - t) <= 1800))
        et = pd.Timestamp(t, unit="s", tz="UTC").tz_convert(ET)
        mm = et.hour * 60 + et.minute
        f["dow"] = et.weekday()
        f["hour"] = et.hour
        ses = "asia" if (mm >= 1080 or mm < 120) else ("london" if mm < 570 else ("ny_am" if mm < 720 else "ny_pm"))
        for z in ("asia", "london", "ny_am", "ny_pm"):
            f[f"session={z}"] = float(ses == z)
        f["risk_pts"] = risk
        f["stop_vs_atr"] = risk / atr5
        return f


def load_trades():
    L = pickle.load(open(os.path.join(CACHE, "w1211_lit_trades.pkl"), "rb"))
    out = []
    for k, t in enumerate(L):
        q = float(t["qty"]) or 1.0
        out.append({"id": f"LIT-{k}", "strat": "LIT", "member": "LIT", "day": t["day"], "entry_t": int(t["entry_t"]),
                    "exit_t": int(t["exit_t"]), "side": int(t["dir"]), "entry": float(t["entry_px"]), "stop": float(t["stop_px"]),
                    "target": float(t["target_px"]) if t.get("target_px") is not None else np.nan, "risk_pts": float(t["risk_pts"]),
                    "R": float(t["r"]), "exit_kind": str(t["exit"]).lower(), "mfe_R": t.get("mfe"), "mae_R": t.get("mae"),
                    "bars_held": t.get("bars_held"), "fill_1m": float(t.get("tf") == 1)})
    d = json.load(open(os.path.join(ROOT, "research", "runs", "atlas_fresh_fixed.json"), encoding="utf-8"))
    c = d["trade_cols"]
    for k, a in enumerate(d["trades"]):
        t = dict(zip(c, a))
        out.append({"id": f"ATLAS-{k}", "strat": "ATLAS", "member": t["trigger"], "day": t["day"], "entry_t": int(t["entry_t"]),
                    "exit_t": int(t["exit_t"]), "side": int(t["dir"]), "entry": np.nan, "stop": np.nan, "target": np.nan,
                    "risk_pts": float(t["risk_pts"]), "R": float(t["r"]), "exit_kind": str(t["exit"]).lower(),
                    "mfe_R": t.get("mfe"), "mae_R": t.get("mae"), "bars_held": t.get("bars_held"), "fill_1m": 0.0})
    out.sort(key=lambda x: x["entry_t"])
    return out


def build():
    T = load_trades()
    M = Mkt()
    rows = []
    for t in T:
        f = M.feats(t["entry_t"], t["side"], t["risk_pts"], t["entry"] if t["entry"] == t["entry"] else None)
        if f is None:
            continue
        rows.append({**t, **f})
    X = pd.DataFrame(rows)
    # cut-data check: 20 random trades recomputed on bars truncated at the entry
    rng = np.random.default_rng(1211)
    bad = 0
    for j in rng.choice(len(X), 20, replace=False):
        r = X.iloc[j]
        Mc = Mkt(upto=int(r.entry_t))
        g = Mc.feats(int(r.entry_t), int(r.side), float(r.risk_pts), r.entry if r.entry == r.entry else None)
        for k, v in g.items():
            a = r[k]
            if not ((pd.isna(a) and pd.isna(v)) or abs(float(a) - float(v)) < 1e-6 * max(1.0, abs(float(v)))):
                bad += 1
                print("CUT MISMATCH", r.id, k, a, v)
    print("cut-data check:", "OK" if bad == 0 else f"{bad} mismatches", flush=True)
    X.to_pickle(os.path.join(CACHE, "w1211_feats.pkl"))
    X.round(4).to_csv(os.path.join(HERE, "ledger_features.csv.gz"), index=False, compression="gzip")
    print(len(X), "trades", X.strat.value_counts().to_dict(), X.day.min(), X.day.max())
    return X


if __name__ == "__main__":
    build()
