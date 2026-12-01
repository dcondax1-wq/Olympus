"""Draw-on-liquidity map + learned draw probabilities (research/dol-engine-2026-12-01/DESIGN.md). Pure, look-ahead free.

    from engine.dol_map import DolMap, draw_probs, DrawModel, walk_forward
    M = DolMap.from_csv()                      # data/NQ_5m.csv (+ data/NQ_rolls.json for real-price round numbers)
    m = M.at(n, price)                         # the map from 5m bars [0, n) only (all closed); price defaults to close[n-1]
    draw_probs(m, risk, model)                 # sets pool["prob"] = P(level touched before an adverse `risk` move and
                                               #   before 16:00 ET), or None without a model; returns the list of probs
    best_draw(m, risk)                         # "where the market wants to go": the pool with the highest prob x R

Every query at n reads only bars < n (tests/test_dol_map.py changes every bar >= n and checks the map is identical).
Precomputed helpers (session aggregates, FVG tap index, swing lists) are only consulted through "complete by T" /
"tap >= n" tests, so later bars can never leak into a map. Stdlib + numpy + pandas only. Not imported by the live loop.
"""
from __future__ import annotations

import json
import math
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICK = 0.25
DAY = 86400
NY_TZ = "America/New_York"
KINDS = ("EQH", "EQL", "PDH", "PDL", "PWH", "PWL", "ASIAH", "ASIAL", "LONH", "LONL", "NYH", "NYL", "ORH", "ORL",
         "FVG1H", "FVG4H", "SWH", "SWL", "RND")
GROUP = {"EQH": "EQ", "EQL": "EQ", "PDH": "PD", "PDL": "PD", "PWH": "PW", "PWL": "PW", "ASIAH": "SESS", "ASIAL": "SESS",
         "LONH": "SESS", "LONL": "SESS", "NYH": "SESS", "NYL": "SESS", "ORH": "OR", "ORL": "OR", "FVG1H": "FVG1H",
         "FVG4H": "FVG4H", "SWH": "SW", "SWL": "SW", "RND": "RND"}
GROUPS = ("EQ", "PD", "PW", "SESS", "OR", "FVG1H", "FVG4H", "SW")      # RND = base level
RECENT = 12            # bars: a pool swept within the last hour is listed with swept = True
EQ_LOOK = 5 * DAY
SW_LOOK = 10 * DAY
FVG1_LOOK = 5 * DAY
FVG4_LOOK = 10 * DAY
TOUCH_LOOK = 1440      # bars scanned for touches (5 days)


class RMQ:
    """Sparse-table range max over [a, b)."""

    def __init__(self, x):
        x = np.asarray(x, float)
        self.t = [x]
        k = 1
        while 2 * k <= len(x):
            p = self.t[-1]
            self.t.append(np.maximum(p[:-k], p[k:]))
            k *= 2

    def q(self, a, b):
        if b <= a:
            return -np.inf
        a, b = int(a), int(b)
        j = (b - a).bit_length() - 1
        return float(max(self.t[j][a], self.t[j][b - (1 << j)]))


def _wall(day_naive, minutes):
    """ET wall clock: naive date + minutes -> epoch seconds (DST-correct)."""
    return (pd.Timestamp(day_naive).normalize() + pd.Timedelta(minutes=minutes)).tz_localize(NY_TZ).timestamp()


def _agg(keys, h, l, c):
    """Group consecutive-key bars: (first_idx, last_idx, hi, lo, close) per key, in key order."""
    keys = np.asarray(keys)
    if not len(keys):
        z = np.zeros(0)
        return z.astype(int), z.astype(int), z, z, z, keys
    brk = np.flatnonzero(np.r_[True, keys[1:] != keys[:-1]])
    last = np.r_[brk[1:] - 1, len(keys) - 1]
    hi = np.maximum.reduceat(h, brk)
    lo = np.minimum.reduceat(l, brk)
    return brk, last, hi, lo, c[last], keys[brk]


class DolMap:
    def __init__(self, t, o, h, l, c, rolls=None):
        self.t = np.asarray(t, np.int64)
        self.o, self.h, self.l, self.c = (np.asarray(x, float) for x in (o, h, l, c))
        self.tc = self.t + 300
        self.rolls = list(rolls or [])
        n = len(self.t)
        et = pd.to_datetime(self.t, unit="s", utc=True).tz_convert(NY_TZ)
        self.mod = (et.hour * 60 + et.minute).to_numpy()
        self.etday = et.tz_localize(None).normalize()
        self.RH, self.RL = RMQ(self.h), RMQ(-self.l)
        pc = np.r_[self.c[0], self.c[:-1]]
        tr = np.maximum(self.h - self.l, np.maximum(np.abs(self.h - pc), np.abs(self.l - pc)))
        self.trc = np.r_[0.0, np.cumsum(tr)]
        h, l, c = self.h, self.l, self.c
        # periods -> (end_epoch, hi, lo, first_idx, last_idx, close) sorted by end
        self.P = {}
        tday = (et + pd.Timedelta(hours=6)).tz_localize(None).normalize()
        dk = tday.values.astype("datetime64[D]").astype(np.int64)
        f, la, hi, lo, cl, k = _agg(dk, h, l, c)
        ends = np.array([_wall(pd.Timestamp(int(x), unit="D"), 17 * 60) for x in k])
        self.P["PD"] = (ends, hi, lo, f, la, cl)
        wk = tday.to_period("W-SUN").start_time.values.astype("datetime64[D]").astype(np.int64)
        f, la, hi, lo, cl, k = _agg(wk, h, l, c)
        ends = np.array([_wall(pd.Timestamp(int(x), unit="D"), 4 * 1440 + 17 * 60) for x in k])
        self.P["PW"] = (ends, hi, lo, f, la, cl)
        mod = self.mod
        day = self.etday.values.astype("datetime64[D]").astype(np.int64)
        for nm, mask, end_min in (("ASIA", mod >= 20 * 60, 24 * 60), ("LON", (mod >= 120) & (mod < 300), 300),
                                  ("NY", (mod >= 570) & (mod < 960), 960), ("OR", (mod >= 570) & (mod < 600), 600)):
            idx = np.flatnonzero(mask)
            key = day[idx] * 4 + 0  # same ET date
            # consecutive runs of the same date inside the mask
            brk = np.flatnonzero(np.r_[True, (key[1:] != key[:-1]) | (idx[1:] != idx[:-1] + 1)]) if len(idx) else np.zeros(0, int)
            last = np.r_[brk[1:] - 1, len(idx) - 1] if len(idx) else np.zeros(0, int)
            if len(idx):
                his = np.maximum.reduceat(h[idx], brk)
                los = np.minimum.reduceat(l[idx], brk)
                ends = np.array([_wall(pd.Timestamp(int(day[idx[b]]), unit="D"), end_min) for b in brk])
                self.P[nm] = (ends, his, los, idx[brk], idx[last], c[idx[last]])
            else:
                z = np.zeros(0)
                self.P[nm] = (z, z, z, z.astype(int), z.astype(int), z)
        # 5m fractal-2 swings (bar i known once i+2 closed)
        i = np.arange(2, max(2, n - 2))
        if len(i):
            sh = (h[i] > h[i - 1]) & (h[i] > h[i - 2]) & (h[i] >= h[i + 1]) & (h[i] >= h[i + 2])
            sl = (l[i] < l[i - 1]) & (l[i] < l[i - 2]) & (l[i] <= l[i + 1]) & (l[i] <= l[i + 2])
            self.SH5, self.SL5 = i[sh], i[sl]
        else:
            self.SH5 = self.SL5 = np.zeros(0, int)
        # clock 1h / 4h bars
        self.H = {}
        for nm, sec in (("1h", 3600), ("4h", 14400)):
            f, la, hi, lo, cl, k = _agg(self.t // sec, h, l, c)
            self.H[nm] = {"end": (k + 1) * sec, "hi": hi, "lo": lo, "first": f, "last": la, "sec": sec}
        self.FV = {nm: self._fvgs(nm) for nm in ("1h", "4h")}
        # 1h fractal-2 swings: (known_end_epoch, level, first 5m idx after the swing hour)
        H1 = self.H["1h"]
        hh, hl, he, hla = H1["hi"], H1["lo"], H1["end"], H1["last"]
        k = np.arange(2, max(2, len(hh) - 2))
        if len(k):
            s_h = (hh[k] > hh[k - 1]) & (hh[k] > hh[k - 2]) & (hh[k] >= hh[k + 1]) & (hh[k] >= hh[k + 2])
            s_l = (hl[k] < hl[k - 1]) & (hl[k] < hl[k - 2]) & (hl[k] <= hl[k + 1]) & (hl[k] <= hl[k + 2])
            kh, kl = k[s_h], k[s_l]
            self.SW1 = {"H": (he[kh + 2], hh[kh], hla[kh] + 1, he[kh]), "L": (he[kl + 2], hl[kl], hla[kl] + 1, he[kl])}
        else:
            z = np.zeros(0)
            self.SW1 = {"H": (z, z, z.astype(int), z), "L": (z, z, z.astype(int), z)}
        # 4h fractal-1 swings for HTF structure: (known_end_epoch, level)
        H4 = self.H["4h"]
        a, b, e4 = H4["hi"], H4["lo"], H4["end"]
        k = np.arange(1, max(1, len(a) - 1))
        if len(k):
            s_h = (a[k] > a[k - 1]) & (a[k] >= a[k + 1])
            s_l = (b[k] < b[k - 1]) & (b[k] <= b[k + 1])
            self.SW4 = {"H": (e4[k[s_h] + 1], a[k[s_h]]), "L": (e4[k[s_l] + 1], b[k[s_l]])}
        else:
            z = np.zeros(0)
            self.SW4 = {"H": (z, z), "L": (z, z)}

    # ------------------------------------------------------------------------------------------------ construction
    @classmethod
    def from_csv(cls, path=None, rolls_path=None):
        path = path or os.path.join(ROOT, "data", "NQ_5m.csv")
        df = pd.read_csv(path).drop_duplicates("time").sort_values("time").reset_index(drop=True)
        rp = rolls_path or os.path.join(ROOT, "data", "NQ_rolls.json")
        rolls = []
        if os.path.exists(rp):
            rr = json.load(open(rp, encoding="utf-8")).get("rolls", [])
            rolls = [(int(r["switch_t"]), float(r["gap"])) for r in rr]
        return cls(df["time"], df["open"], df["high"], df["low"], df["close"], rolls)

    def _fvgs(self, nm):
        """FVGs on clock bars: rows (formed_epoch, zone_lo, zone_hi, tap_idx); tap = first 5m bar after formation in the zone."""
        H = self.H[nm]
        hh, hl, he = H["hi"], H["lo"], H["end"]
        rows = []
        for k in range(2, len(hh)):
            if hl[k] > hh[k - 2]:
                rows.append((he[k], hh[k - 2], hl[k]))
            elif hh[k] < hl[k - 2]:
                rows.append((he[k], hh[k], hl[k - 2]))
        if not rows:
            return np.zeros((0, 3)), np.zeros(0, int)
        fv = np.array(rows, float)
        n = len(self.t)
        tap = np.full(len(fv), n, int)
        for q, (ft, a, b) in enumerate(fv):
            s = int(np.searchsorted(self.t, ft))
            while s < n:
                e = min(n, s + 576)
                hit = np.flatnonzero((self.l[s:e] <= b) & (self.h[s:e] >= a))
                if len(hit):
                    tap[q] = s + hit[0]
                    break
                s = e
        return fv, tap

    def n_at(self, T):
        """Number of 5m bars whose close (open + 300 s) <= T."""
        return int(np.searchsorted(self.tc, int(T), side="right"))

    def roll_off(self, T):
        return sum(g for st, g in self.rolls if st > T)

    def atr(self, n):
        k = max(0, n - 14)
        return float((self.trc[n] - self.trc[k]) / max(1, n - k))

    # ------------------------------------------------------------------------------------------------ HTF
    def htf(self, n):
        T = int(self.tc[n - 1])
        h4 = 0
        kh = int(np.searchsorted(self.SW4["H"][0], T, side="right"))
        kl = int(np.searchsorted(self.SW4["L"][0], T, side="right"))
        if kh >= 2 and kl >= 2:
            H, L = self.SW4["H"][1], self.SW4["L"][1]
            if H[kh - 1] > H[kh - 2] and L[kl - 1] > L[kl - 2]:
                h4 = 1
            elif H[kh - 1] < H[kh - 2] and L[kl - 1] < L[kl - 2]:
                h4 = -1
        dd = 0
        ends, hi, lo, f, la, cl = self.P["PD"]
        j = int(np.searchsorted(ends, T, side="right")) - 1
        while j >= 1 and la[j] >= n:
            j -= 1
        if j >= 1:
            if cl[j] > hi[j - 1]:
                dd = 1
            elif cl[j] < lo[j - 1]:
                dd = -1
        s = h4 + dd
        return {"h4": h4, "daily": dd, "htf": int(np.sign(s))}

    # ------------------------------------------------------------------------------------------------ the map
    def at(self, n, price=None, max_pts=400.0):
        """Liquidity map from bars [0, n). Returns {n, asof, price, atr, htf, pools:[...]} (unswept + recently swept)."""
        n = int(n)
        if n < 50:
            return {"n": n, "asof": None, "price": price, "atr": None, "htf": None, "pools": []}
        T = int(self.tc[n - 1])
        p = float(self.c[n - 1] if price is None else price)
        atr = max(self.atr(n), TICK)
        h, l = self.h, self.l
        RH, RL = self.RH, self.RL
        raw = []   # (level, hl, tier, kind, sweep_from_idx, formed_epoch); hl = +1 high-type (sweep up), -1 low-type

        def add(level, hl, tier, kind, a, ft):
            raw.append((float(level), hl, tier, kind, int(a), float(ft)))

        for nm, tier, kH, kL, look in (("PD", 1, "PDH", "PDL", 8 * DAY), ("PW", 1, "PWH", "PWL", 15 * DAY),
                                       ("ASIA", 2, "ASIAH", "ASIAL", 4 * DAY), ("LON", 2, "LONH", "LONL", 4 * DAY),
                                       ("NY", 2, "NYH", "NYL", 4 * DAY), ("OR", 2, "ORH", "ORL", None)):
            ends, his, los, first, last, _ = self.P[nm]
            j = int(np.searchsorted(ends, T, side="right")) - 1
            if j < 0 or last[j] >= n:
                continue
            if nm == "OR":
                if self.etday[n - 1] != self.etday[last[j]] or self.mod[n - 1] < 595:
                    continue
            elif T - ends[j] > look:
                continue
            add(his[j], 1, tier, kH, last[j] + 1, ends[j])
            add(los[j], -1, tier, kL, last[j] + 1, ends[j])
        # equal highs / lows (5m swings of the last 5 days, within 0.1 ATR)
        tol = 0.1 * atr
        i0 = int(np.searchsorted(self.t, T - EQ_LOOK))
        for S, hl in ((self.SH5, 1), (self.SL5, -1)):
            a0 = int(np.searchsorted(S, i0))
            a1 = int(np.searchsorted(S, n - 2))
            cand = []
            for i in S[a0:a1]:
                lv = h[i] if hl > 0 else l[i]
                if hl > 0 and RH.q(i + 1, n) <= lv + tol:
                    cand.append((int(i), float(lv)))
                if hl < 0 and -RL.q(i + 1, n) >= lv - tol:
                    cand.append((int(i), float(lv)))
            seen = set()
            for x in range(len(cand)):
                for y in range(x + 1, len(cand)):
                    (i, a), (j, b) = cand[x], cand[y]
                    if abs(a - b) > tol:
                        continue
                    lv = max(a, b) if hl > 0 else min(a, b)
                    if round(lv, 2) in seen:
                        continue
                    seen.add(round(lv, 2))
                    add(lv, hl, 1, "EQH" if hl > 0 else "EQL", i + 1, self.tc[j + 2])
        # old 1h swing highs / lows (known 2 hours after the swing hour)
        for side_key, hl, kind in (("H", 1, "SWH"), ("L", -1, "SWL")):
            known, lvl, first, fend = self.SW1[side_key]
            m1 = int(np.searchsorted(known, T, side="right"))
            m0 = int(np.searchsorted(known, T - SW_LOOK))
            for q in range(m0, m1):
                add(lvl[q], hl, 2, kind, first[q], fend[q])
        # FVGs: untapped zones (near edge = the level); "swept" = tapped
        fv_pools = []
        for nm, look, kind in (("1h", FVG1_LOOK, "FVG1H"), ("4h", FVG4_LOOK, "FVG4H")):
            fv, tap = self.FV[nm]
            if not len(fv):
                continue
            m1 = int(np.searchsorted(fv[:, 0], T, side="right"))
            m0 = int(np.searchsorted(fv[:, 0], T - look))
            for q in range(m0, m1):
                ft, a, b = fv[q]
                if tap[q] < n - RECENT:
                    continue
                swept = tap[q] < n
                if a > p:
                    fv_pools.append((a, 1, kind, ft, swept))
                elif b < p:
                    fv_pools.append((b, -1, kind, ft, swept))
        pools = []
        hd = self.htf(n)
        disp_up = float(np.clip((self.c[n - 1] - self.c[max(0, n - 7)]) / atr, -3, 3))
        for lv, hl, tier, kind, a, ft in raw:
            if hl > 0:
                mx = RH.q(a, n)
                if mx > lv:
                    if RH.q(a, n - RECENT) > lv:
                        continue
                    swept = True
                else:
                    swept = False
            else:
                mn = -RL.q(a, n)
                if mn < lv:
                    if -RL.q(a, n - RECENT) < lv:
                        continue
                    swept = True
                else:
                    swept = False
            side = 1 if lv > p else -1 if lv < p else 0
            if side == 0 or (not swept and side != hl):
                continue
            pools.append(self._pool(lv, side, tier, kind, a, ft, swept, n, T, p, atr, hd, disp_up, hl))
        for lv, side, kind, ft, swept in fv_pools:
            pools.append(self._pool(lv, side, 2, kind, None, ft, swept, n, T, p, atr, hd, disp_up, 0))
        off = self.roll_off(T)
        u = p - off
        k = math.floor(u / 50.0) + 1
        while k * 50.0 + off - p <= max_pts:
            pools.append(self._pool(k * 50.0 + off, 1, 3, "RND", None, T, False, n, T, p, atr, hd, disp_up, 0)); k += 1
        k = math.ceil(u / 50.0) - 1
        while p - (k * 50.0 + off) <= max_pts:
            pools.append(self._pool(k * 50.0 + off, -1, 3, "RND", None, T, False, n, T, p, atr, hd, disp_up, 0)); k -= 1
        # merge within 1 tick (unswept only), obstacles / clear
        out = []
        for side in (1, -1):
            un = sorted((x for x in pools if x["side"] == side and not x["swept"]), key=lambda x: (x["dist_pts"], x["tier"]))
            merged = []
            for x in un:
                if merged and x["dist_pts"] - merged[-1]["dist_pts"] <= TICK + 1e-9:
                    if x["tier"] < merged[-1]["tier"]:
                        x["merged"] = merged[-1]["merged"] + 1
                        merged[-1] = x
                    else:
                        merged[-1]["merged"] += 1
                    continue
                merged.append(x)
            obst = 0
            last_d = -1.0
            strong = []
            for x in merged:
                x["obstacles"] = sum(1 for d in strong if d < x["dist_pts"] - TICK)
                x["clear"] = x["obstacles"] == 0
                if x["tier"] <= 2:
                    strong.append(x["dist_pts"])
            out.extend(merged)
        out.extend(x for x in pools if x["swept"])
        return {"n": n, "asof": T, "price": p, "atr": atr, "htf": hd, "mod": int((self.mod[n - 1] + 5) % 1440), "pools": out}

    def _pool(self, lv, side, tier, kind, a, ft, swept, n, T, p, atr, hd, disp_up, hl):
        dist = abs(lv - p)
        touches = 0
        if a is not None and not swept and a < n:
            s = max(a, n - TOUCH_LOOK)
            tol = 0.1 * atr
            if hl > 0:
                touches = int(np.count_nonzero(self.h[s:n] >= lv - tol))
            else:
                touches = int(np.count_nonzero(self.l[s:n] <= lv + tol))
        return {"kind": kind, "group": GROUP[kind], "tier": tier, "side": side, "level": float(lv), "dist_pts": float(dist),
                "dist_atr": float(dist / atr), "age_h": float(max(0.0, (T - ft) / 3600.0)), "touches": touches,
                "swept": bool(swept), "obstacles": 0, "clear": False, "merged": 0, "htf_align": int(side * hd["htf"]),
                "disp": float(side * disp_up)}

    # ------------------------------------------------------------------------------------------------ labels
    def session_end_idx(self, n):
        """Index of the first bar at/after 16:00 ET of the sample's day (the session end) and that epoch."""
        T = int(self.tc[n - 1])
        d = pd.Timestamp(T, unit="s", tz="UTC").tz_convert(NY_TZ).tz_localize(None).normalize()
        end = _wall(d, 960)
        if end <= T:
            end = _wall(d + pd.Timedelta(days=1), 960)
        return int(np.searchsorted(self.t, end)), end

    def labels(self, n, price, risk, pools):
        """y per pool: touched after bar n-1 before an adverse `risk` move from price and before 16:00 ET. Uses the future
        (training labels only; never inside at())."""
        e_idx, end = self.session_end_idx(n)
        hs, ls = self.h[n:e_idx], self.l[n:e_idx]
        big = len(hs) + 1
        up_stop = np.flatnonzero(hs >= price + risk)
        dn_stop = np.flatnonzero(ls <= price - risk)
        up_stop = up_stop[0] if len(up_stop) else big
        dn_stop = dn_stop[0] if len(dn_stop) else big
        y = []
        for x in pools:
            if x["side"] > 0:
                hit = np.flatnonzero(hs >= x["level"])
                hit = hit[0] if len(hit) else big
                y.append(1 if hit < dn_stop and hit < big else 0)
            else:
                hit = np.flatnonzero(ls <= x["level"])
                hit = hit[0] if len(hit) else big
                y.append(1 if hit < up_stop and hit < big else 0)
        return y, end


# ==================================================================================================== model
FEATURES = ("log_dist_r", "log_dist_r2", "log_dist_atr", "tier1", "tier2", *("g_" + g for g in GROUPS), "log1p_age_h",
            "log1p_touches", "clear", "log1p_obstacles", "htf_align", "disp", "tod_lon", "tod_am", "tod_pm", "log_min_left")


def features(pool, risk_pts, atr, mod):
    """One row for a pool (risk_pts = the stop distance the probability is conditioned on)."""
    dr = max(pool["dist_pts"] / max(risk_pts, TICK), 0.02)
    ldr = math.log(dr)
    mleft = (960 - mod) if mod < 960 else (960 + 1440 - mod)
    row = [ldr, ldr * ldr, math.log(max(pool["dist_atr"], 0.02)), float(pool["tier"] == 1), float(pool["tier"] == 2)]
    row += [float(pool["group"] == g) for g in GROUPS]
    row += [math.log1p(pool["age_h"]), math.log1p(pool["touches"]), float(pool["clear"]), math.log1p(pool["obstacles"]),
            float(pool["htf_align"]), float(pool["disp"]), float(120 <= mod < 570), float(570 <= mod < 720),
            float(720 <= mod < 960), math.log(max(mleft, 5))]
    return row


class DrawModel:
    """L2 logistic regression on standardised features (numpy Newton). Coefs are plain lists (JSON-able)."""

    def __init__(self, mu=None, sd=None, w=None, b=0.0, n=0, trained_until=None):
        self.mu, self.sd, self.w, self.b, self.n, self.trained_until = mu, sd, w, b, n, trained_until

    @classmethod
    def fit(cls, X, y, lam=1.0, iters=25, trained_until=None):
        X = np.asarray(X, float)
        y = np.asarray(y, float)
        mu = X.mean(axis=0)
        sd = X.std(axis=0)
        sd[sd < 1e-9] = 1.0
        Z = np.c_[np.ones(len(X)), (X - mu) / sd]
        w = np.zeros(Z.shape[1])
        p0 = min(max(y.mean(), 1e-4), 1 - 1e-4)
        w[0] = math.log(p0 / (1 - p0))
        reg = np.full(Z.shape[1], lam)
        reg[0] = 0.0
        for _ in range(iters):
            p = 1.0 / (1.0 + np.exp(-np.clip(Z @ w, -30, 30)))
            g = Z.T @ (p - y) + reg * w
            Hs = (Z * (p * (1 - p))[:, None]).T @ Z + np.diag(reg + 1e-9)
            step = np.linalg.solve(Hs, g)
            w -= step
            if np.abs(step).max() < 1e-7:
                break
        return cls(mu.tolist(), sd.tolist(), w[1:].tolist(), float(w[0]), int(len(y)), trained_until)

    def predict(self, X):
        X = np.atleast_2d(np.asarray(X, float))
        z = self.b + ((X - np.asarray(self.mu)) / np.asarray(self.sd)) @ np.asarray(self.w)
        return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))

    def to_json(self):
        return {"features": list(FEATURES), "mu": self.mu, "sd": self.sd, "w": self.w, "b": self.b, "n": self.n,
                "trained_until": self.trained_until}

    @classmethod
    def from_json(cls, d):
        return cls(d["mu"], d["sd"], d["w"], d["b"], d.get("n", 0), d.get("trained_until"))


def month_start(key):
    """'YYYY-MM' -> epoch of 00:00 ET on the 1st."""
    return _wall(pd.Timestamp(key + "-01"), 0)


def month_key(T):
    return pd.Timestamp(int(T), unit="s", tz="UTC").tz_convert(NY_TZ).strftime("%Y-%m")


def walk_forward(X, y, resolve_t, months, min_rows=5000, min_span_days=85, lam=1.0):
    """{month: DrawModel | None}: each month's model is fit ONLY on rows whose label resolved before that month began."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    rt = np.asarray(resolve_t, float)
    out = {}
    first = rt.min() if len(rt) else 0
    for m in sorted(set(months)):
        cut = month_start(m)
        sel = rt < cut
        if sel.sum() < min_rows or (cut - first) < min_span_days * DAY:
            out[m] = None
            continue
        out[m] = DrawModel.fit(X[sel], y[sel], lam=lam, trained_until=float(rt[sel].max()))
    return out


def draw_probs(m, risk_pts, model):
    """Learned probability for every unswept pool in map m (pool["prob"]); None without a model / map."""
    un = [x for x in m["pools"] if not x["swept"]]
    if model is None or not un or not m.get("atr"):
        for x in un:
            x["prob"] = None
        return [None] * len(un)
    X = [features(x, risk_pts, m["atr"], m["mod"]) for x in un]
    pr = model.predict(X)
    for x, q in zip(un, pr):
        x["prob"] = float(q)
    return [float(q) for q in pr]


def best_draw(m, risk_pts, side=None, min_r=1.5, max_r=8.0):
    """Where the market wants to go: the unswept pool (optionally on one side) with the highest prob x R."""
    best, bv = None, -1.0
    for x in m["pools"]:
        if x["swept"] or x.get("prob") is None or (side and x["side"] != side):
            continue
        r = x["dist_pts"] / max(risk_pts, TICK)
        if min_r <= r <= max_r and x["prob"] * r > bv:
            best, bv = x, x["prob"] * r
    return best
