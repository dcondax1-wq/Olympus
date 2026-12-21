"""Foundry ORDER FLOW lane: data loaders, the 11 pre-registered strategies (PREREG.md, commit 336b1732b), a 1-minute simulator
with costs, placebos, eval odds and the gauntlet. Paper research only: imports nothing that can trade.

Data sources (all end up as the same Day objects):
  real   data/of_private/ofx/<ROOT>/<YYYY-MM>/<ROOT>_<day>_{m1,fp1,bk1}.csv.gz   (the PC's export; step = 1 minute)
  smoke  data/pc_days/<day>/of/NQ_bars5m.csv.gz + NQ_fp5m.csv.gz             (cloud's 5-minute summaries; step = 5, no book)
  synth  write_synthetic(dir) writes fake real-format files (code test only)
"""
from __future__ import annotations

import glob
import math
import os
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PRIV = os.path.join(ROOT, "data", "of_private")
PCDAYS = os.path.join(ROOT, "data", "pc_days")
TICK = 0.25
PV = {"NQ": 2.0, "ES": 5.0}          # $ per point per micro (MNQ / MES)
COMM = 1.90
RISK_USD = 250.0
MAX_QTY = 40
MIN_RISK = 1.0
ET = "America/New_York"


# ============================================================================================== day objects
@dataclass
class Day:
    date: str
    root: str
    step: int                          # minutes per row (1 real, 5 smoke)
    hm: np.ndarray                     # HHMM of the row open (ET)
    t: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    vol: np.ndarray
    d: np.ndarray
    vwap_px: np.ndarray                # per-row vwap (or typical price)
    net_big: np.ndarray                # v1b - v1s (smoke: signed b10)
    book: dict | None = None           # imb, imb1, ofi, pull_a, pull_b, stack_a, stack_b, amax, bmax
    fp: dict = field(default_factory=dict)   # row index -> (k, a, b) for that row (real: per minute)
    _fp5: list | None = None

    @property
    def n(self):
        return len(self.t)

    def cvd(self):
        return np.cumsum(self.d)

    def vwap(self):
        v = np.cumsum(self.vol)
        return np.where(v > 0, np.cumsum(self.vwap_px * self.vol) / np.maximum(v, 1), self.c)

    def w(self, minutes: int) -> int:
        return max(1, math.ceil(minutes / self.step))

    def fp5(self):
        """5-minute footprint bars: list of dict(i0, i1 (last row), o h l c vol, k, a, b)."""
        if self._fp5 is not None:
            return self._fp5
        out = []
        if self.step == 5:
            groups = [[i] for i in range(self.n)]
        else:
            key = (self.t // 300) * 300
            groups, cur = [], []
            for i in range(self.n):
                if cur and key[i] != key[cur[0]]:
                    groups.append(cur)
                    cur = []
                cur.append(i)
            if cur:
                groups.append(cur)
        for g in groups:
            ks, as_, bs = [], [], []
            for i in g:
                if i in self.fp:
                    k, a, b = self.fp[i]
                    ks.append(k); as_.append(a); bs.append(b)
            if ks:
                k = np.concatenate(ks); a = np.concatenate(as_); b = np.concatenate(bs)
                uk, inv = np.unique(k, return_inverse=True)
                a = np.bincount(inv, weights=a, minlength=len(uk)); b = np.bincount(inv, weights=b, minlength=len(uk))
                k = uk
            else:
                k = a = b = np.zeros(0)
            i0, i1 = g[0], g[-1]
            out.append(dict(i0=i0, i1=i1, o=self.o[i0], h=self.h[g].max(), l=self.l[g].min(), c=self.c[i1],
                            vol=float(self.vol[g].sum()), k=k, a=a, b=b, hm=int(self.hm[i0])))
        self._fp5 = out
        return out


def _hm(t):
    et = pd.to_datetime(t, unit="s", utc=True).tz_convert(ET)
    return (et.hour * 100 + et.minute).to_numpy(), et.strftime("%Y-%m-%d").to_numpy(), et.weekday.to_numpy()


def _rth(hm):
    return (hm >= 930) & (hm <= 1559)


def guard(days: list) -> list:
    """PREREG common rule: >= 300 RTH minutes (60 rows on 5m) and median row volume >= 25% of the median of the previous 10 used days."""
    out, meds = [], []
    for D in days:
        need = 300 // D.step
        if D.n < need:
            continue
        m = float(np.median(D.vol))
        if len(meds) >= 3 and m < 0.25 * float(np.median(meds[-10:])):
            continue
        out.append(D)
        meds.append(m)
    return out


def _via_harness(root, base):
    """Foundry harness H.load_of(kind, root, start, end) when present (branch day-1221-f-foundry); None -> own reader."""
    if os.path.abspath(base) != os.path.abspath(PRIV):
        return None
    try:
        import sys as _s
        _s.path.insert(0, os.path.join(ROOT, "tools", "quant"))
        import harness as H
        if not hasattr(H, "load_of"):
            return None
        m = H.load_of("m1", root, None, None)
        if m is None or len(m) == 0 or "t" not in m:
            return None
        return {k: H.load_of(k, root, None, None) for k in ("fp1", "bk1")} | {"m1": m}
    except Exception:  # noqa: BLE001
        return None


def _split_days(frames):
    out = {}
    for kind, f in frames.items():
        if f is None or len(f) == 0 or "t" not in f:
            continue
        _, dd, _ = _hm(f["t"].to_numpy(np.int64))
        for d, g in f.groupby(dd):
            out.setdefault(d, {})[kind] = g.reset_index(drop=True)
    return out


def load_real(root: str = "NQ", base: str = PRIV) -> list:
    fr = _via_harness(root, base)
    if fr is not None:
        return _build_days(root, _split_days(fr))
    files = sorted(glob.glob(os.path.join(base, "ofx", root, "*", f"{root}_*_m1.csv.gz")))
    per = {}
    for p in files:
        day = os.path.basename(p).split("_")[1]
        per[day] = {"m1": pd.read_csv(p)}
        for kind in ("fp1", "bk1"):
            q = p.replace("_m1.csv.gz", f"_{kind}.csv.gz")
            if os.path.exists(q):
                per[day][kind] = pd.read_csv(q)
    return _build_days(root, per)


def _build_days(root, per: dict) -> list:
    days = []
    for day in sorted(per):
        m = per[day].get("m1")
        if m is None or m.empty:
            continue
        hm, dd, wd = _hm(m["t"].to_numpy(np.int64))
        keep = _rth(hm) & (dd == day) & (wd < 5)
        if keep.sum() == 0:
            continue
        m = m[keep].reset_index(drop=True)
        hm = hm[keep]
        g = lambda c: m[c].to_numpy(float) if c in m else np.zeros(len(m))
        book = None
        b = per[day].get("bk1")
        if b is not None and not b.empty:
            b = b.drop_duplicates("t").set_index("t").reindex(m["t"].to_numpy())
            book = {c: b[c].to_numpy(float) for c in ("imb", "imb1", "ofi", "pull_a", "pull_b", "stack_a", "stack_b",
                                                      "amax", "bmax") if c in b}
        fp = {}
        f = per[day].get("fp1")
        if f is not None and not f.empty:
            idx = {int(t): i for i, t in enumerate(m["t"].to_numpy(np.int64))}
            for t, g2 in f.groupby("t", sort=True):
                i = idx.get(int(t))
                if i is not None:
                    fp[i] = (g2["k"].to_numpy(np.int64), g2["a"].to_numpy(float), g2["b"].to_numpy(float))
        days.append(Day(day, root, 1, hm, m["t"].to_numpy(np.int64), g("o"), g("h"), g("l"), g("c"), g("vol"), g("d"),
                        np.where(g("vwap") > 0, g("vwap"), g("c")), g("v1b") - g("v1s"), book, fp))
    return guard(days)


def load_smoke(base: str = PCDAYS) -> list:
    days = []
    for dd in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        p = os.path.join(base, dd, "of", "NQ_bars5m.csv.gz")
        if len(dd) != 10 or not os.path.exists(p):
            continue
        b = pd.read_csv(p)
        if b.empty:
            continue
        hm, ds, wd = _hm(b["t"].to_numpy(np.int64))
        keep = _rth(hm) & (ds == dd) & (wd < 5)
        rows = np.flatnonzero(keep)
        if len(rows) == 0:
            continue
        fp = {}
        pf = os.path.join(base, dd, "of", "NQ_fp5m.csv.gz")
        if os.path.exists(pf):
            f = pd.read_csv(pf)
            pos = {int(r): j for j, r in enumerate(rows)}
            lows = b["l"].to_numpy(float)
            for bar, g in f.groupby("bar", sort=True):
                j = pos.get(int(bar))
                if j is not None:
                    k = int(round(lows[int(bar)] / TICK)) + g["k"].to_numpy(np.int64)
                    fp[j] = (k, g["a"].to_numpy(float), g["b"].to_numpy(float))
        x = b.iloc[rows].reset_index(drop=True)
        f_ = lambda c: x[c].to_numpy(float) if c in x else np.zeros(len(x))
        days.append(Day(dd, "NQ", 5, hm[rows], x["t"].to_numpy(np.int64), f_("o"), f_("h"), f_("l"), f_("c"), f_("vol"),
                        f_("buy") - f_("sell"), (f_("h") + f_("l") + f_("c")) / 3, np.nan_to_num(f_("b10")), None, fp))
    return guard(days)


# ============================================================================================== synthetic data (code test)
def write_synthetic(base: str, root: str = "NQ", n_days: int = 60, seed: int = 3, start: str = "2026-06-01") -> int:
    """Fake m1 / fp1 / bk1 files in the real export layout. Random walk; numbers mean nothing."""
    rng = np.random.default_rng(seed + (0 if root == "NQ" else 99))
    px = 20000.0 if root == "NQ" else 6000.0
    days = pd.bdate_range(start, periods=n_days)
    big = 10 if root == "NQ" else 25
    for day in days:
        ds = day.strftime("%Y-%m-%d")
        t0 = int(pd.Timestamp(ds + " 09:30", tz=ET).timestamp())
        n = 390
        t = t0 + 60 * np.arange(n)
        ret = rng.standard_t(4, n) * (1.5 if root == "NQ" else 0.4)
        c = np.round((px + np.cumsum(ret)) / TICK) * TICK
        o = np.r_[px, c[:-1]]
        rng_hl = np.abs(rng.normal(0, 2.0 if root == "NQ" else 0.5, n))
        h = np.round((np.maximum(o, c) + rng_hl) / TICK) * TICK
        l = np.round((np.minimum(o, c) - rng_hl) / TICK) * TICK
        vol = rng.integers(200, 1500, n).astype(float)
        share = np.clip(0.5 + 0.08 * np.sign(c - o) + rng.normal(0, 0.08, n), 0.05, 0.95)
        buy = np.round(vol * share); sell = vol - buy
        v1b = np.round(buy * rng.uniform(0, 0.15, n)); v1s = np.round(sell * rng.uniform(0, 0.15, n))
        m1 = pd.DataFrame({"t": t, "o": o, "h": h, "l": l, "c": c, "d": buy - sell, "vol": vol, "buy": buy, "sell": sell, "unk": 0,
                           "n": (vol / 2).astype(int), "nb": (buy / 2).astype(int), "ns": (sell / 2).astype(int),
                           "vwap": (h + l + c) / 3, "mx": rng.integers(5, 80, n), "b1b": (v1b / big).astype(int),
                           "b1s": (v1s / big).astype(int), "v1b": v1b, "v1s": v1s, "b2b": 0, "b2s": 0, "v2b": 0, "v2s": 0})
        rows = []
        for i in range(n):
            ks = np.arange(int(round(l[i] / TICK)), int(round(h[i] / TICK)) + 1)
            w = rng.dirichlet(np.ones(len(ks)))
            a = np.round(buy[i] * w); b = np.round(sell[i] * rng.dirichlet(np.ones(len(ks))))
            for k, aa, bb in zip(ks, a, b):
                rows.append((t[i], int(k), aa, bb, 0, int(aa + bb > 0)))
        fp1 = pd.DataFrame(rows, columns=["t", "k", "a", "b", "u", "n"])
        imb = np.clip(rng.normal(0, 0.2, n) + 0.1 * np.sign(np.r_[c[1:] - c[:-1], 0]), -1, 1)
        bk1 = pd.DataFrame({"t": t, "n": 60, "bid5": rng.uniform(50, 200, n), "ask5": rng.uniform(50, 200, n), "imb": imb.round(4),
                            "bmax": rng.integers(10, 60, n), "amax": rng.integers(10, 60, n), "pull_b": rng.poisson(3, n),
                            "pull_a": rng.poisson(3, n), "stack_b": rng.poisson(3, n), "stack_a": rng.poisson(3, n),
                            "spread": 1.0, "imb1": np.clip(imb + rng.normal(0, 0.2, n), -1, 1).round(4),
                            "ofi": rng.normal(0, 40, n).round(1), "dep1": rng.uniform(5, 30, n)})
        d = os.path.join(base, "ofx", root, ds[:7])
        os.makedirs(d, exist_ok=True)
        m1.to_csv(os.path.join(d, f"{root}_{ds}_m1.csv.gz"), index=False)
        fp1.to_csv(os.path.join(d, f"{root}_{ds}_fp1.csv.gz"), index=False)
        bk1.to_csv(os.path.join(d, f"{root}_{ds}_bk1.csv.gz"), index=False)
        px = float(c[-1])
    return len(days)


# ============================================================================================== simulator
def sim(D: Day, i: int, side: int, stop: float, target=("R", 2.0), hold: int | None = None):
    """Signal at the close of row i; entry at the open of row i+1. Returns a trade dict or None (skipped)."""
    j = i + 1
    if j >= D.n or D.hm[j] >= 1555:
        return None
    pv = PV.get(D.root, 2.0)
    fill = D.o[j] + side * TICK
    risk = (fill - stop) * side
    if risk < MIN_RISK:
        return None
    if target is None:
        tgt = np.nan
    elif target[0] == "R":
        tgt = fill + side * target[1] * risk
    else:
        tgt = float(target[1])
        if (tgt - fill) * side <= 0:
            return None
    end = D.n
    eod = np.flatnonzero(D.hm[j:] >= 1555)
    last = j + int(eod[0]) if len(eod) else end              # row whose OPEN is the flat exit
    if hold is not None:
        last = min(last, i + 1 + hold)
    sl = slice(j, min(last, end))
    O, Hh, L = D.o[sl], D.h[sl], D.l[sl]
    if side > 0:
        hit_s = (L <= stop); gap = O <= stop
        hit_t = (Hh >= tgt) if np.isfinite(tgt) else np.zeros(len(O), bool)
    else:
        hit_s = (Hh >= stop); gap = O >= stop
        hit_t = (L <= tgt) if np.isfinite(tgt) else np.zeros(len(O), bool)
    gap[0] = False
    ks = int(np.argmax(hit_s)) if hit_s.any() else 10 ** 9
    kt = int(np.argmax(hit_t)) if hit_t.any() else 10 ** 9
    if ks <= kt and ks < 10 ** 9:
        px = O[ks] if gap[ks] else stop
        why, k = "STOP", ks
    elif kt < 10 ** 9:
        px, why, k = tgt, "TGT", kt
    elif last < end:
        px, why, k = D.o[last], ("TIME" if hold is not None and last == i + 1 + hold else "EOD"), last - j
    else:
        px, why, k = D.c[end - 1], "END", end - 1 - j
    px = px - side * TICK
    pts = (px - fill) * side
    qty = int(max(1, min(MAX_QTY, RISK_USD // (risk * pv + COMM))))
    per = pts * pv - COMM
    return {"day": D.date, "row": i, "hm": int(D.hm[i]), "side": side, "entry": fill, "stop": stop, "target": tgt, "exit": px,
            "why": why, "risk_pts": risk, "r": per / (risk * pv + COMM), "usd1": per, "qty": qty, "usd": per * qty,
            "stop_d": (D.o[j] - stop) * side, "tgt_d": (tgt - D.o[j]) * side if np.isfinite(tgt) else np.nan,
            "hold": hold, "tgt_kind": None if target is None else target[0]}


# ============================================================================================== the 11 strategies
def _win(D, i, a, b):
    return a <= D.hm[i] <= b


def _ext5(D, i, side):
    lo = max(0, i - D.w(5) + 1)
    return D.l[lo:i + 1].min() - TICK if side > 0 else D.h[lo:i + 1].max() + TICK


def s01_div(D, G=15):
    cvd = D.cvd()
    hi_i = lo_i = 0
    for i in range(1, D.n):
        nh, nl = D.h[i] > D.h[hi_i], D.l[i] < D.l[lo_i]
        if _win(D, i, 1000, 1500):
            if nh and (i - hi_i) * D.step >= G and cvd[i] < cvd[hi_i]:
                yield i, -1, _ext5(D, i, -1), ("R", 2.0), None
            if nl and (i - lo_i) * D.step >= G and cvd[i] > cvd[lo_i]:
                yield i, 1, _ext5(D, i, 1), ("R", 2.0), None
        if nh:
            hi_i = i
        if nl:
            lo_i = i


def s02_abs(D, mult=2.0):
    n20 = D.w(20)
    for i in range(1, D.n):
        if not _win(D, i, 1000, 1500) or i < n20:
            continue
        mv = D.vol[i - n20:i].mean()
        if D.vol[i] < mult * mv or D.vol[i] <= 0:
            continue
        rg = D.h[i] - D.l[i]
        f = D.d[i] / D.vol[i]
        if D.h[i] > D.h[:i].max() and f >= 0.20 and D.c[i] <= D.l[i] + 0.5 * rg and D.c[i] <= D.h[i] - 2 * TICK:
            yield i, -1, D.h[i] + TICK, ("R", 2.0), None
        if D.l[i] < D.l[:i].min() and f <= -0.20 and D.c[i] >= D.h[i] - 0.5 * rg and D.c[i] >= D.l[i] + 2 * TICK:
            yield i, 1, D.l[i] - TICK, ("R", 2.0), None


def _stack(k, a, b, R, kind):
    if len(k) == 0:
        return False
    amap = dict(zip(k.tolist(), a.tolist())); bmap = dict(zip(k.tolist(), b.tolist()))
    run = best = 0
    for kk in range(int(k.min()), int(k.max()) + 1):
        if kind > 0:
            av = amap.get(kk, 0.0); ok = av >= 10 and av >= R * max(bmap.get(kk - 1, 0.0), 1.0)
        else:
            bv = bmap.get(kk, 0.0); ok = bv >= 10 and bv >= R * max(amap.get(kk + 1, 0.0), 1.0)
        run = run + 1 if ok else 0
        best = max(best, run)
    return best >= 3


def s03_stk(D, R=3.0):
    for B in D.fp5():
        if not (935 <= B["hm"] <= 1530):
            continue
        up, dn = _stack(B["k"], B["a"], B["b"], R, 1), _stack(B["k"], B["a"], B["b"], R, -1)
        if up and not dn and B["c"] > B["o"]:
            yield B["i1"], 1, B["l"] - TICK, ("R", 2.0), None
        if dn and not up and B["c"] < B["o"]:
            yield B["i1"], -1, B["h"] + TICK, ("R", 2.0), None


def s04_exh(D, X=9):
    bars = D.fp5()
    for j, B in enumerate(bars):
        if not (1000 <= B["hm"] <= 1500) or j < 6 or len(B["k"]) == 0:
            continue
        prev_h = max(x["h"] for x in bars[:j]); prev_l = min(x["l"] for x in bars[:j])
        mv = np.mean([x["vol"] for x in bars[j - 6:j]])
        if B["vol"] < mv:
            continue
        kh, kl = int(round(B["h"] / TICK)), int(round(B["l"] / TICK))
        a_hi = float(B["a"][B["k"] == kh].sum()); b_lo = float(B["b"][B["k"] == kl].sum())
        if B["h"] > prev_h and a_hi <= X and B["c"] < B["h"]:
            yield B["i1"], -1, B["h"] + TICK, ("R", 2.0), None
        if B["l"] < prev_l and b_lo <= X and B["c"] > B["l"]:
            yield B["i1"], 1, B["l"] - TICK, ("R", 2.0), None


def s05_cvdc(D, frac=0.25):
    cvd = D.cvd()
    for i in range(1, D.n):
        if not _win(D, i, 1030, 1500):
            continue
        rg = D.h[i] - D.l[i]
        if D.h[i] > D.h[:i].max() and cvd[i] > cvd[:i].max() and D.c[i] >= D.h[i] - frac * rg:
            yield i, 1, _ext5(D, i, 1), ("R", 2.0), None
        if D.l[i] < D.l[:i].min() and cvd[i] < cvd[:i].min() and D.c[i] <= D.l[i] + frac * rg:
            yield i, -1, _ext5(D, i, -1), ("R", 2.0), None


def s06_ofi(D, z=2.0):
    if not D.book or "ofi" not in D.book:
        return
    ofi, imb1 = D.book["ofi"], D.book.get("imb1", np.zeros(D.n))
    w = D.w(60)
    for i in range(1, D.n):
        if not _win(D, i, 945, 1530):
            continue
        h = ofi[max(0, i - w):i]
        h = h[np.isfinite(h)]
        if len(h) < 30 // D.step or not np.isfinite(ofi[i]):
            continue
        sd = h.std(ddof=1)
        if sd <= 0:
            continue
        zz = ofi[i] / sd
        if zz >= z and imb1[i] >= 0 and D.d[i] > 0:
            yield i, 1, _ext5(D, i, 1), None, D.w(5)
        if zz <= -z and imb1[i] <= 0 and D.d[i] < 0:
            yield i, -1, _ext5(D, i, -1), None, D.w(5)


def s07_bki(D, th=0.30):
    if not D.book or "imb" not in D.book:
        return
    imb = D.book["imb"]
    for i in range(3, D.n):
        if not _win(D, i, 945, 1530):
            continue
        x = imb[i - 2:i + 1]
        if not np.all(np.isfinite(x)):
            continue
        if np.all(x >= th) and D.c[i] > D.c[i - 3]:
            yield i, 1, D.l[i - 2:i + 1].min() - TICK, ("R", 2.0), None
        if np.all(x <= -th) and D.c[i] < D.c[i - 3]:
            yield i, -1, D.h[i - 2:i + 1].max() + TICK, ("R", 2.0), None


def s08_pull(D, mult=2.0):
    if not D.book or "pull_a" not in D.book:
        return
    pa, pb, sa, sb = (D.book[k] for k in ("pull_a", "pull_b", "stack_a", "stack_b"))
    w30, w60 = D.w(30), D.w(60)
    for i in range(w30, D.n):
        if not _win(D, i, 1000, 1530):
            continue
        ma, mb = np.nanmean(pa[max(0, i - w60):i]), np.nanmean(pb[max(0, i - w60):i])
        if D.c[i] > D.h[i - w30:i].max() and pa[i] >= max(1.0, mult * ma) and pa[i] > pb[i] and sb[i] >= sa[i]:
            yield i, 1, _ext5(D, i, 1), ("R", 2.0), None
        if D.c[i] < D.l[i - w30:i].min() and pb[i] >= max(1.0, mult * mb) and pb[i] > pa[i] and sa[i] >= sb[i]:
            yield i, -1, _ext5(D, i, -1), ("R", 2.0), None


def s09_wall(D, mult=4.0):
    if not D.book or "amax" not in D.book:
        return
    am, bm = D.book["amax"], D.book["bmax"]
    w30, w60 = D.w(30), D.w(60)
    for i in range(w30, D.n):
        if not _win(D, i, 1000, 1530):
            continue
        ma, mb = np.nanmedian(am[max(0, i - w60):i]), np.nanmedian(bm[max(0, i - w60):i])
        if D.h[i] >= D.h[i - w30:i].max() - TICK and am[i] >= mult * ma and D.d[i] > 0 and D.c[i] < D.o[i]:
            yield i, -1, D.h[i] + TICK, ("R", 2.0), None
        if D.l[i] <= D.l[i - w30:i].min() + TICK and bm[i] >= mult * mb and D.d[i] < 0 and D.c[i] > D.o[i]:
            yield i, 1, D.l[i] - TICK, ("R", 2.0), None


def s10_blk(D, pct=99.0, hist=None):
    """hist = |net_big| of all RTH rows of the 5 previous used days (passed in by run_strategy)."""
    if hist is None or len(hist) == 0:
        return
    th = float(np.percentile(hist, pct))
    if th <= 0:
        return
    vw = D.vwap()
    for i in range(D.n):
        if not _win(D, i, 1000, 1530):
            continue
        if D.net_big[i] >= th and D.c[i] > D.o[i] and D.c[i] > vw[i]:
            yield i, 1, _ext5(D, i, 1), ("R", 2.0), None
        if D.net_big[i] <= -th and D.c[i] < D.o[i] and D.c[i] < vw[i]:
            yield i, -1, _ext5(D, i, -1), ("R", 2.0), None


def s11_ibof(D, N=5):
    ib = D.hm < 1030
    if ib.sum() < 30 // D.step:
        return
    ibh, ibl = D.h[ib].max(), D.l[ib].min()
    mid = round((ibh + ibl) / 2 / TICK) * TICK
    out = []
    for side in (-1, 1):                                  # -1: failed break above IBH (short); +1: below IBL (long)
        lvl = ibh if side < 0 else ibl
        rows = [i for i in range(D.n) if 1030 <= D.hm[i] <= 1400]
        start = next((i for i in rows if (D.h[i] > lvl if side < 0 else D.l[i] < lvl)), None)
        if start is None:
            continue
        dout = 0.0
        for i in range(start, D.n):
            if (i - start) * D.step > N or D.hm[i] > 1400:
                break
            outside = D.c[i] > lvl if side < 0 else D.c[i] < lvl
            if outside:
                dout += D.d[i]
                continue
            back = D.c[i] < lvl if side < 0 else D.c[i] > lvl
            if back:
                if (dout > 0 if side < 0 else dout < 0):
                    ext = D.h[start:i + 1].max() + TICK if side < 0 else D.l[start:i + 1].min() - TICK
                    out.append((i, side, ext, ("px", mid), None))
                break
    for x in sorted(out):
        yield x


STRATS = {
    "S01": ("DIV CVD divergence at a new session high/low", s01_div, "G", 15, (10, 20), "Valtos (Orderflows) delta divergence; Axia Futures footprint course", False),
    "S02": ("ABS absorption at the session extreme", s02_abs, "mult", 2.0, (1.5, 2.5), "Axia Futures absorption; Jigsaw Trading", False),
    "S03": ("STK stacked imbalances 3x300% continuation", s03_stk, "R", 3.0, (2.5, 3.5), "NinjaTrader 8 Volumetric diagonal imbalance; Jigsaw / Axia 3 stacked at 300%", False),
    "S04": ("EXH exhaustion print / finished auction", s04_exh, "X", 9, (6, 12), "Valtos exhaustion print; Dalton / Steidlmayer finished auction", False),
    "S05": ("CVDC CVD confirms the breakout", s05_cvdc, "frac", 0.25, (0.15, 0.35), "Axia Futures / Valtos CVD trend confirmation", False),
    "S06": ("OFI order-flow imbalance burst (book)", s06_ofi, "z", 2.0, (1.5, 2.5), "Cont, Kukanov & Stoikov (2014) J. Fin. Econometrics", True),
    "S07": ("BKI 5-level book imbalance before a move", s07_bki, "th", 0.30, (0.20, 0.40), "Gould & Bonart (2016); Cartea, Donnelly & Jaimungal (2018)", True),
    "S08": ("PULL offers pulled at a breakout (DOM)", s08_pull, "mult", 2.0, (1.5, 2.5), "Jigsaw Trading DOM pulling & stacking", True),
    "S09": ("WALL big resting order holds (iceberg/wall)", s09_wall, "mult", 4.0, (3.0, 5.0), "Christensen & Woodmansey (2013) J. of Trading; Jigsaw / Bookmap", True),
    "S10": ("BLK follow the big trades", s10_blk, "pct", 99.0, (98.0, 99.5), "Tape reading large-lot following (Jigsaw Large Trades, Bookmap)", False),
    "S11": ("IBOF failed IB break with trapped aggressors", s11_ibof, "N", 5, (3, 10), "Trader Dale, Order Flow: Trading Setups; Dalton, Mind Over Markets", False),
}


def run_strategy(days: list, sid: str, val=None) -> pd.DataFrame:
    name, fn, pname, main, nb, src, needs_book = STRATS[sid]
    val = main if val is None else val
    rows = []
    for di, D in enumerate(days):
        kw = {pname: val}
        if sid == "S10":
            prev = days[max(0, di - 5):di]
            if len(prev) < 3:
                continue
            kw["hist"] = np.abs(np.concatenate([p.net_big for p in prev]))
        for i, side, stop, tgt, hold in fn(D, **kw):
            tr = sim(D, i, side, stop, tgt, hold)
            if tr is not None:
                tr["di"] = di
                rows.append(tr)
                break                                    # 1 trade a day: the first valid signal
    return pd.DataFrame(rows)


# ============================================================================================== stats / gauntlet
H_PERIODS = [("2026H1", "2026-01-01", "2026-06-30"), ("2026Jul1-Oct16", "2026-07-01", "2026-10-16"),
             ("FRESH Oct17-Dec17", "2026-10-17", "2026-12-17")]


def _pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else 0.0)


def _dd(x):
    if len(x) == 0:
        return 0.0
    e = np.cumsum(x)
    return float((e - np.maximum.accumulate(np.r_[0.0, e])[1:]).min())


def pstats(tr: pd.DataFrame, name: str, ndays: int) -> dict:
    x = tr["usd"].to_numpy(float) if len(tr) else np.zeros(0)
    wk = max(ndays / 5.0, 1e-9)
    pf = _pf(x)
    return {"name": name, "days": ndays, "trades": int(len(x)), "per_week": round(len(x) / wk, 2),
            "pf": (round(pf, 2) if np.isfinite(pf) else 99.0), "net": round(float(x.sum()), 0),
            "usd_month": round(float(x.sum()) / max(ndays / 21.0, 1e-9), 0), "max_dd": round(_dd(x), 0),
            "win_pct": round(100.0 * float((x > 0).mean()), 1) if len(x) else 0.0,
            "mean_r": round(float(tr["r"].mean()), 3) if len(tr) else 0.0}


def periods(days: list, tr: pd.DataFrame) -> list:
    dates = [D.date for D in days]
    half = len(dates) // 2
    out = []
    spans = [("OF-A " + (f"{dates[0]}..{dates[half - 1]}" if half else ""), dates[:half]),
             ("OF-B " + (f"{dates[half]}..{dates[-1]}" if dates else ""), dates[half:])]
    for nm, a, z in H_PERIODS:
        spans.append((nm, [d for d in dates if a <= d <= z]))
    for nm, ds in spans:
        s = set(ds)
        sub = tr[tr["day"].isin(s)] if len(tr) else tr
        out.append(pstats(sub, nm, len(ds)))
    out.append({"name": "2021-10..2025-12", "note": "n/a: no order flow exists before the PC's tick year"})
    return out


def daily_series(days, tr):
    idx = pd.to_datetime([D.date for D in days])
    s = tr.groupby("day")["usd"].sum() if len(tr) else pd.Series(dtype=float)
    s.index = pd.to_datetime(s.index)
    return s.reindex(idx, fill_value=0.0)


def placebo(days: list, tr: pd.DataFrame, mode: str, n: int = 200, seed: int = 7) -> dict:
    if len(tr) == 0:
        return {"p": 1.0, "actual": 0.0}
    rng = np.random.default_rng(seed)
    act = float(tr["usd"].sum())
    dates = pd.to_datetime([D.date for D in days])
    by_hm = [{int(h): i for i, h in enumerate(D.hm)} for D in days]
    base = tr.reset_index(drop=True)
    null = []
    for _ in range(n):
        tot = 0.0
        for r in base.itertuples():
            di, row, side = int(r.di), int(r.row), int(r.side)
            if mode == "direction":
                side = int(rng.choice([-1, 1]))
            else:
                for _try in range(12):
                    k = int(rng.integers(1, 21)) * int(rng.choice([-1, 1]))
                    tgt_day = dates[di] + pd.Timedelta(days=k)
                    dj = int(np.searchsorted(dates, tgt_day))
                    if 0 <= dj < len(days) and dj != di and abs((dates[dj] - tgt_day).days) <= 3 and int(r.hm) in by_hm[dj]:
                        di, row = dj, by_hm[dj][int(r.hm)]
                        break
            D = days[di]
            if row + 1 >= D.n:
                continue
            ref = D.o[row + 1]
            stop = ref - side * r.stop_d
            if r.tgt_kind is None:
                tgt = None
            elif r.tgt_kind == "R":
                tgt = ("R", 2.0)
            else:
                tgt = ("px", ref + side * r.tgt_d)
            hold = None if (r.hold is None or (isinstance(r.hold, float) and np.isnan(r.hold))) else int(r.hold)
            t2 = sim(D, row, side, stop, tgt, hold)
            if t2 is not None:
                tot += t2["usd"]
        null.append(tot)
    null = np.array(null)
    return {"mode": mode, "actual": round(act, 0), "null_mean": round(float(null.mean()), 0),
            "null_p95": round(float(np.percentile(null, 95)), 0), "p": round(float((1 + (null >= act).sum()) / (n + 1)), 4)}


def eval_odds(days: list, tr: pd.DataFrame, target: float, max_loss: float, soft: float) -> dict:
    dates = [D.date for D in days]
    by = tr.groupby("day")["usd"].apply(list).to_dict() if len(tr) else {}
    res = []
    for s in range(len(dates)):
        bal, hi, floor, out, n = 0.0, 0.0, -max_loss, None, 0
        for d in dates[s:]:
            n += 1
            day_pl = 0.0
            for u in by.get(d, ()):
                if day_pl <= -soft:
                    break
                bal += u; day_pl += u
                if bal <= floor:
                    out = "fail"; break
            if out:
                break
            if bal >= target:
                out = "pass"; break
            hi = max(hi, bal)
            floor = min(max(floor, hi - max_loss), 100.0)
        if out:
            res.append((out, n))
    if not res:
        return {"pass_pct": None, "days_med": None, "n": 0}
    ps = [n for o, n in res if o == "pass"]
    return {"pass_pct": round(100.0 * len(ps) / len(res), 1), "days_med": (int(np.median(ps)) if ps else None), "n": len(res)}


def month_share(tr):
    if len(tr) == 0:
        return None
    tot = tr["usd"].sum()
    if tot <= 0:
        return None
    m = tr.groupby(tr["day"].str[:7])["usd"].sum()
    return round(float(m.max() / tot), 3)
