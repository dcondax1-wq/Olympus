"""WAVE 1211 lit-autopsy: the shared per-trade feature set (BRIEF.md) for LIT trades, no look-ahead.
Only bars CLOSED at or before the entry time are used (TradingView stamps = bar open, so close = t + period).
Paper research only. Definitions: DESIGN.md (pre-registered)."""
from __future__ import annotations

import datetime as dt
import math
import os
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, "data")
ET = ZoneInfo("America/New_York")


# ------------------------------------------------------------------------------------------------ indicators
def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return wilder(tr, n)


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up, dn = wilder(np.clip(d, 0, None), n), wilder(np.clip(-d, 0, None), n)
    return 100 - 100 / (1 + up / np.maximum(dn, 1e-9))


def adx(h, l, c, n=14):
    up, dn = np.diff(h, prepend=h[0]), -np.diff(l, prepend=l[0])
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(h, l, c, n)
    pdi, ndi = 100 * wilder(pdm, n) / np.maximum(a, 1e-9), 100 * wilder(ndm, n) / np.maximum(a, 1e-9)
    dx = 100 * abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-9)
    return wilder(dx, n)


def macd_hist(c):
    m = ema(c, 12) - ema(c, 26)
    return m - ema(m, 9)


class TF:
    """One timeframe's bars with indicators; .at(t) = index of the last bar closed at or before epoch t."""

    def __init__(self, df, secs):
        self.secs = secs
        self.t = df["time"].to_numpy(np.int64)
        self.ct = self.t + secs
        self.o, self.h, self.l, self.c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        self.v = df["volume"].to_numpy(float) if "volume" in df else np.ones(len(df))
        c = self.c
        self.ema = {n: ema(c, n) for n in (9, 20, 21, 50, 200)}
        self.atr = atr(self.h, self.l, c)
        self.rsi = rsi(c)
        self.adx = adx(self.h, self.l, c)
        self.mh = macd_hist(c)

    def at(self, t):
        return int(np.searchsorted(self.ct, t, side="right")) - 1


def resample(df, secs):
    g = (df["time"] // secs) * secs
    out = df.groupby(g).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                            volume=("volume", "sum")).reset_index().rename(columns={"index": "time"})
    out.columns = ["time", "open", "high", "low", "close", "volume"]
    return out


def sess_label(t):
    """Trading-session label (18:00 ET starts the next day's session)."""
    e = dt.datetime.fromtimestamp(int(t), ET) + dt.timedelta(hours=6)
    return e.date().isoformat()


class Ctx:
    def __init__(self):
        n5 = pd.read_csv(os.path.join(DATA, "NQ_5m.csv"))
        n1 = pd.read_csv(os.path.join(DATA, "NQ_1m.csv"))
        self.m5 = TF(n5, 300)
        self.m1 = TF(n1, 60)
        self.m15 = TF(resample(n5, 900), 900)
        # 1h aligned to ET clock hours (epoch hours = ET hours for whole-hour offsets)
        self.h1 = TF(resample(n5, 3600), 3600)
        es = os.path.join(DATA, "ES_5m.csv")
        self.es = TF(pd.read_csv(es), 300) if os.path.exists(es) else None
        # sessions from 5m bars
        lab = np.array([sess_label(t) for t in self.m5.t])
        self.lab5 = lab
        df = pd.DataFrame({"lab": lab, "h": self.m5.h, "l": self.m5.l, "c": self.m5.c, "t": self.m5.t})
        g = df.groupby("lab", sort=True)
        S = pd.DataFrame({"h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last(), "i0": g["t"].idxmin()})
        S["ema20"] = ema(S["c"].to_numpy(), 20)
        self.S = S
        self.sess_list = list(S.index)
        self.sess_pos = {d: k for k, d in enumerate(self.sess_list)}
        wk = pd.to_datetime(S.index).isocalendar()
        S["wk"] = (wk["year"].astype(int) * 100 + wk["week"].astype(int)).to_numpy()
        W = S.groupby("wk").agg(h=("h", "max"), l=("l", "min"))
        self.W = W
        # VIX / VXN prior close
        self.vix = pd.read_csv(os.path.join(DATA, "VIX_1d.csv")).set_index("date")["close"]
        self.vxn = pd.read_csv(os.path.join(DATA, "VXN_1d.csv")).set_index("date")["close"]
        ev = pd.read_csv(os.path.join(DATA, "news", "events.csv"))
        ev = ev[ev["impact"].astype(str).str.lower() == "high"]
        self.news_t = np.sort(np.array([int(dt.datetime.fromisoformat(f"{d}T{tm}").replace(tzinfo=ET).timestamp())
                                        for d, tm in zip(ev["date"], ev["time_et"])], dtype=np.int64))
        self.news_first = str(ev["date"].min())
        # ATR by hour for the chop percentile: per 5m bar, its ET hour
        self.hour5 = np.array([dt.datetime.fromtimestamp(int(t), ET).hour for t in self.m5.t])

    # --------------------------------------------------------------------------------------------
    def prior_close(self, ser, day):
        s = ser[ser.index < day]
        return float(s.iloc[-1]) if len(s) else float("nan")

    def feats(self, t):
        """t: a trade dict from engine/lit (entry_t, dir, entry_px, stop_px, target_px, risk_pts, ...)."""
        te, d, ep, rp = int(t["entry_t"]), int(t["dir"]), float(t["entry_px"]), float(t["risk_pts"])
        e_dt = dt.datetime.fromtimestamp(te, ET)
        day = t["day"]
        f = {}
        for nm, X, ok in (("1m", self.m1, te >= int(self.m1.t[0]) + 3600 * 24), ("5m", self.m5, True),
                          ("15m", self.m15, True), ("1h", self.h1, True)):
            k = X.at(te)
            for n in (9, 21, 50, 200):
                f[f"ema{n}_{nm}_side"] = int(np.sign(X.c[k] - X.ema[n][k])) if ok and k >= 0 else None
        k5, k15, kh = self.m5.at(te), self.m15.at(te), self.h1.at(te)
        a5 = float(self.m5.atr[k5])
        f["ema21_5m_slope"] = round(float((self.m5.ema[21][k5] - self.m5.ema[21][k5 - 5]) / max(a5, 1e-9)), 3)
        f["ema50_1h_slope"] = round(float((self.h1.ema[50][kh] - self.h1.ema[50][kh - 5]) / max(self.h1.atr[kh], 1e-9)), 3)
        for nm, X, k in (("5m", self.m5, k5), ("1h", self.h1, kh)):
            e9, e21, e50 = X.ema[9][k], X.ema[21][k], X.ema[50][k]
            f[f"ema_stack_{nm}"] = 1 if e9 > e21 > e50 else (-1 if e9 < e21 < e50 else 0)
        for nm, X, k in (("5m", self.m5, k5), ("15m", self.m15, k15), ("1h", self.h1, kh)):
            f[f"macd_hist_{nm}"] = round(float(X.mh[k] / max(X.atr[k], 1e-9)), 3)
        f["macd_div_5m"] = self._div(k5, d)
        f["rsi14_5m"] = round(float(self.m5.rsi[k5]), 1)
        f["rsi14_1h"] = round(float(self.h1.rsi[kh]), 1)
        f["atr14_5m_pts"] = round(a5, 2)
        f["adx14_5m"] = round(float(self.m5.adx[k5]), 1)
        sp = self.sess_pos.get(day)
        prev = self.sess_list[sp - 1] if sp else None
        # daily ATR from session bars (prior 14 sessions)
        if sp and sp > 15:
            Sx = self.S.iloc[sp - 15:sp]
            pc = Sx["c"].shift(1)
            tr = np.maximum(Sx["h"] - Sx["l"], np.maximum(abs(Sx["h"] - pc), abs(Sx["l"] - pc))).iloc[1:]
            f["atr14_1d_pts"] = round(float(tr.mean()), 1)
        else:
            f["atr14_1d_pts"] = None
        f["vix"] = self.prior_close(self.vix, day)
        f["vxn"] = self.prior_close(self.vxn, day)
        # levels
        lv = {}
        if prev:
            P = self.S.loc[prev]
            lv["pdh"], lv["pdl"] = float(P["h"]), float(P["l"])
            f["prior_day_range_pts"] = round(float(P["h"] - P["l"]), 2)
        i0 = int(self.S.loc[day, "i0"]) if day in self.S.index else None
        if i0 is not None and k5 >= i0:
            mod = e_dt.hour * 60 + e_dt.minute
            t930 = int(e_dt.replace(hour=9, minute=30, second=0).timestamp())
            k_on = self.m5.at(min(te, t930)) if mod < 1080 else k5
            if k_on >= i0:
                lv["onh"], lv["onl"] = float(self.m5.h[i0:k_on + 1].max()), float(self.m5.l[i0:k_on + 1].min())
                f["overnight_range_pts"] = round(lv["onh"] - lv["onl"], 2)
            tp = (self.m5.h[i0:k5 + 1] + self.m5.l[i0:k5 + 1] + self.m5.c[i0:k5 + 1]) / 3
            vv = self.m5.v[i0:k5 + 1]
            lv["vwap"] = float((tp * vv).sum() / max(vv.sum(), 1e-9))
            if mod >= 570 and mod < 1080 and prev:
                k_o = self.m5.at(t930)   # last bar closed by 09:30 -> the next bar's open is the 09:30 open
                k16 = int(np.searchsorted(self.m5.t, int((e_dt - dt.timedelta(days=1)).replace(hour=16, minute=0, second=0).timestamp())))
                f["gap_pts"] = round(float(self.m5.o[k_o + 1] - self.m5.c[max(k16 - 1, 0)]), 2) if k_o + 1 < len(self.m5.o) else 0.0
            else:
                f["gap_pts"] = 0.0
        wk_now = int(self.S.loc[day, "wk"]) if day in self.S.index else None
        if wk_now is not None:
            pw = self.W[self.W.index < wk_now]
            if len(pw):
                lv["wkh"], lv["wkl"] = float(pw["h"].iloc[-1]), float(pw["l"].iloc[-1])
        r100 = (math.floor(ep / 100) + 1) * 100 if d > 0 else (math.ceil(ep / 100) - 1) * 100
        lv["round100"] = float(r100)
        for nm in ("pdh", "pdl", "onh", "onl", "wkh", "wkl", "vwap", "round100"):
            f[f"dist_{nm}_R"] = round((lv[nm] - ep) * d / rp, 2) if nm in lv else None
        ahead = [(lv[nm] - ep) * d / rp for nm in lv if (lv[nm] - ep) * d > 0]
        f["room_to_next_level_R"] = round(min(ahead), 2) if ahead else 99.0
        # HTF trend
        e50, sl = self.h1.ema[50][kh], f["ema50_1h_slope"]
        f["htf_trend_1h"] = 1 if (self.h1.c[kh] > e50 and sl > 0) else (-1 if (self.h1.c[kh] < e50 and sl < 0) else 0)
        if sp and sp > 4:
            Sx = self.S.iloc[:sp]
            c_, e_ = float(Sx["c"].iloc[-1]), Sx["ema20"].to_numpy()
            s3 = e_[-1] - e_[-4]
            f["htf_trend_1d"] = 1 if (c_ > e_[-1] and s3 > 0) else (-1 if (c_ < e_[-1] and s3 < 0) else 0)
        else:
            f["htf_trend_1d"] = 0
        f["with_trend"] = bool(d == f["htf_trend_1h"])
        f["es_nq_smt"] = self._smt(te, d)
        j = int(np.searchsorted(self.news_t, te - 1800))
        f["news_tier1_within_30m"] = bool(j < len(self.news_t) and self.news_t[j] <= te + 1800) if day >= self.news_first else False
        f["dow"] = e_dt.weekday()
        f["hour"] = e_dt.hour
        h = e_dt.hour
        f["session"] = "asia" if (h >= 18 or h < 2) else ("london" if h < 8 else ("ny_am" if h < 12 else "ny_pm"))
        f["stop_vs_atr"] = round(rp / max(a5, 1e-9), 2)
        # chop percentile: this ATR vs the same-hour 5m ATRs of the prior 60 sessions
        if sp and sp > 60:
            a0 = int(self.S["i0"].iloc[sp - 60])
            m = self.hour5[a0:i0] == h
            ref = self.m5.atr[a0:i0][m]
            f["atr_pct_60"] = round(float((ref < a5).mean()), 3) if len(ref) else None
        else:
            f["atr_pct_60"] = None
        return f

    def _div(self, k, d):
        """Divergence at the sweep: the last two 3-bar fractal extremes in the last 60 bars, the second beyond the first in
        the sweep direction (lower low for a long, higher high for a short) with a weaker MACD histogram."""
        X = self.m5
        a = max(k - 60, 2)
        idx = []
        for j in range(a, k - 1):
            if d > 0 and X.l[j] < X.l[j - 1] and X.l[j] < X.l[j - 2] and X.l[j] <= X.l[j + 1] and (j + 2 > k or X.l[j] <= X.l[j + 2]):
                idx.append(j)
            if d < 0 and X.h[j] > X.h[j - 1] and X.h[j] > X.h[j - 2] and X.h[j] >= X.h[j + 1] and (j + 2 > k or X.h[j] >= X.h[j + 2]):
                idx.append(j)
        if len(idx) < 2:
            return False
        j1, j2 = idx[-2], idx[-1]
        if d > 0:
            return bool(X.l[j2] < X.l[j1] and X.mh[j2] > X.mh[j1])
        return bool(X.h[j2] > X.h[j1] and X.mh[j2] < X.mh[j1])

    def _smt(self, te, d):
        if self.es is None or te < int(self.es.t[0]) + 86400:
            return False
        k, ke = self.m5.at(te), self.es.at(te)
        if ke < 30 or abs(int(self.es.ct[ke]) - int(self.m5.ct[k])) > 300:
            return False
        if d > 0:
            nq = self.m5.l[k - 5:k + 1].min() < self.m5.l[k - 29:k - 5].min()
            es = self.es.l[ke - 5:ke + 1].min() < self.es.l[ke - 29:ke - 5].min()
        else:
            nq = self.m5.h[k - 5:k + 1].max() > self.m5.h[k - 29:k - 5].max()
            es = self.es.h[ke - 5:ke + 1].max() > self.es.h[ke - 29:ke - 5].max()
        return bool(nq and not es)
