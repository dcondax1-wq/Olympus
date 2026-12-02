"""Liquidity hub core: the market-maker's map for the NEXT session, with walk-forward calibrated probabilities.

Read-only research tool (not imported by the live loop). Futures data only: data/NQ_5m.csv (TradingView NQ1! then NinjaTrader MNQ
after the 2026-10-16 seam; volume after the seam is MNQ volume, ~5x, so every multi-day profile is built from per-day NORMALISED
volume and the anchored VWAPs divide post-seam volume by 5 -- data/SEAMS.md).

Timeline (no look-ahead): a forecast is made at the END of session D (17:00 ET, last 5m bar 16:55 closed) from bars of
sessions <= D only, for session D+1 (18:00 ET .. 17:00 ET next day). Labels (touched / rejected) come from session D+1 bars
only and are used only to train models for LATER forecasts: a forecast for session S is scored by a model fitted on labels from
sessions < the first session of S's month (monthly walk-forward refit, expanding window).

Levels per forecast (kind codes):
  volume profile  D_POC D_VAH D_VAL (session D RTH 09:30-16:00), W_POC W_VAH W_VAL (last completed week, ETH),
                  C_POC C_VAH C_VAL (20-session composite, ETH), HVN / LVN (composite nodes near price),
                  NPOC (naked RTH POC of the last 20 sessions, never traded through since)
  VWAP            VWAP, VWAP_P1 / VWAP_M1 / VWAP_P2 / VWAP_M2 (session D RTH VWAP and its 1 / 2 sigma bands, final values),
                  AVWAP_W (anchored at this week's open), AVWAP_S (anchored at the last 10-session swing extreme)
  auction         IBH IBL (session D initial balance 09:30-10:30), RTHH RTHL (clean RTH extremes), POORH POORL (RTH
                  extreme made by >= 2 half-hour brackets within 1 tick = unfinished auction), SP (single-print zone mid),
                  SETTLE (RTH close 16:00)
  stop pools      engine/dol_map.py DolMap.at() (reused, not forked): EQH EQL PDH PDL PWH PWL ASIAH ASIAL LONH LONL ORH ORL
                  FVG1H FVG4H SWH SWL RND (unswept only; NYH / NYL dropped = RTHH / RTHL / POOR*)
Labels: touched = session D+1 trades at the level (high >= level above / low <= level below).
        first-touch reaction: REJECT = price moves X = 0.1 x ADR20 back to the approach side before trading X through the
        level; ACCEPT = X through first; unresolved by 17:00 = no label. ADR20 = mean ETH range of the last 20 sessions.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from engine.dol_map import DolMap  # noqa: E402  (reuse the stop-pool map; do not fork it)

NY = "America/New_York"
TICK = 0.25
BIN = 5.0                     # profile bin (points)
SEAM_DAY = "2026-10-19"       # first NinjaTrader (MNQ volume) session (data/SEAMS.md)
SEAM_VOL = 5.0
MAX_ADR = 2.5                 # levels farther than this many ADR are not listed (touch ~0)
X_REACT = 0.1                 # reaction size, in ADR
SHRINK = 300.0               # prior weight for the per-kind reject rate
MIN_TRAIN_SESS = 250          # first walk-forward model needs a year of labelled sessions
DOL_KINDS = {"EQH", "EQL", "PDH", "PDL", "PWH", "PWL", "ASIAH", "ASIAL", "LONH", "LONL", "ORH", "ORL", "FVG1H", "FVG4H",
             "SWH", "SWL", "RND"}
KINDS = ["D_POC", "D_VAH", "D_VAL", "W_POC", "W_VAH", "W_VAL", "C_POC", "C_VAH", "C_VAL", "HVN", "LVN", "NPOC",
         "VWAP", "VWAP_P1", "VWAP_M1", "VWAP_P2", "VWAP_M2", "AVWAP_W", "AVWAP_S", "IBH", "IBL", "RTHH", "RTHL",
         "POORH", "POORL", "SP", "SETTLE", "EQH", "EQL", "PDH", "PDL", "PWH", "PWL", "ASIAH", "ASIAL", "LONH", "LONL",
         "ORH", "ORL", "FVG1H", "FVG4H", "SWH", "SWL", "RND"]
KIDX = {k: i for i, k in enumerate(KINDS)}
FAMILY = {**{k: "volume profile" for k in ("D_POC", "D_VAH", "D_VAL", "W_POC", "W_VAH", "W_VAL", "C_POC", "C_VAH", "C_VAL",
                                            "HVN", "LVN", "NPOC")},
          **{k: "vwap" for k in ("VWAP", "VWAP_P1", "VWAP_M1", "VWAP_P2", "VWAP_M2", "AVWAP_W", "AVWAP_S")},
          **{k: "auction" for k in ("IBH", "IBL", "RTHH", "RTHL", "POORH", "POORL", "SP", "SETTLE")},
          **{k: "stop pool" for k in DOL_KINDS}}
NAMES = {"D_POC": "prior-day POC", "D_VAH": "prior-day value high", "D_VAL": "prior-day value low",
         "W_POC": "prior-week POC", "W_VAH": "prior-week value high", "W_VAL": "prior-week value low",
         "C_POC": "20-day POC", "C_VAH": "20-day value high", "C_VAL": "20-day value low",
         "HVN": "high-volume node", "LVN": "low-volume node", "NPOC": "naked POC",
         "VWAP": "prior-day VWAP", "VWAP_P1": "VWAP +1 sigma", "VWAP_M1": "VWAP -1 sigma", "VWAP_P2": "VWAP +2 sigma",
         "VWAP_M2": "VWAP -2 sigma", "AVWAP_W": "week-open anchored VWAP", "AVWAP_S": "swing anchored VWAP",
         "IBH": "prior IB high", "IBL": "prior IB low", "RTHH": "prior RTH high", "RTHL": "prior RTH low",
         "POORH": "poor high (unfinished)", "POORL": "poor low (unfinished)", "SP": "single prints", "SETTLE": "prior settle",
         "EQH": "equal highs (stops)", "EQL": "equal lows (stops)", "PDH": "prior-day high", "PDL": "prior-day low",
         "PWH": "prior-week high", "PWL": "prior-week low", "ASIAH": "Asia high", "ASIAL": "Asia low",
         "LONH": "London high", "LONL": "London low", "ORH": "opening-range high", "ORL": "opening-range low",
         "FVG1H": "1h fair-value gap", "FVG4H": "4h fair-value gap", "SWH": "old 1h swing high", "SWL": "old 1h swing low",
         "RND": "round number"}


# ============================================================================================ data
def load_bars(asof=None, path=None):
    """5m bars whose close (open + 300 s) <= asof (epoch seconds; None = all). Returns a DataFrame."""
    path = path or os.path.join(ROOT, "data", "NQ_5m.csv")
    df = pd.read_csv(path).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    if asof is not None:
        df = df[df["time"] + 300 <= int(asof)].reset_index(drop=True)
    return df


def load_vxn():
    """VXN daily closes (CBOE, after the close): (dates[], close[]). A forecast at the end of session D reads closes dated <= D."""
    fp = os.path.join(ROOT, "data", "VXN_1d.csv")
    if not os.path.exists(fp):
        return np.zeros(0, "datetime64[D]"), np.zeros(0)
    d = pd.read_csv(fp).dropna(subset=["close"])
    return d["date"].to_numpy("datetime64[D]"), d["close"].to_numpy(float)


def load_rolls():
    rp = os.path.join(ROOT, "data", "NQ_rolls.json")
    if not os.path.exists(rp):
        return []
    rr = json.load(open(rp, encoding="utf-8")).get("rolls", [])
    return [(int(r["switch_t"]), float(r["gap"])) for r in rr]


class Bars:
    """Arrays + session index. Session = ET trading day (18:00 previous day .. 17:00)."""

    def __init__(self, df, rolls=None, asof=None):
        """asof (epoch) only decides whether the LAST session is over (a half day ends before 16:55); None = now."""
        self.t = df["time"].to_numpy(np.int64)
        self.o, self.h, self.l, self.c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        v = df["volume"].to_numpy(float)
        et = pd.to_datetime(self.t, unit="s", utc=True).tz_convert(NY)
        self.mod = (et.hour * 60 + et.minute).to_numpy()
        td = (et + pd.Timedelta(hours=6)).tz_localize(None).normalize()
        self.td = td.values.astype("datetime64[D]")
        seam = np.datetime64(SEAM_DAY)
        self.v = np.where(self.td >= seam, v / SEAM_VOL, v)   # comparable NQ-size volume across the seam
        self.rolls = rolls or []
        n = len(self.t)
        brk = np.flatnonzero(np.r_[True, self.td[1:] != self.td[:-1]]) if n else np.zeros(0, int)
        self.s0 = brk
        self.s1 = np.r_[brk[1:], n] if n else np.zeros(0, int)
        self.sday = self.td[brk] if n else np.zeros(0, "datetime64[D]")
        # a session is COMPLETE when its last bar is the 16:55 bar (or a later session exists)
        self.complete = np.ones(len(brk), bool)
        if len(brk):
            end17 = (pd.Timestamp(self.sday[-1]) + pd.Timedelta(hours=17)).tz_localize(NY).timestamp()
            now = float(asof) if asof is not None else pd.Timestamp.now(tz="UTC").timestamp()
            self.complete[-1] = bool(self.mod[n - 1] == 16 * 60 + 55 or now >= end17)
        self.hl_rng = np.array([self.h[a:b].max() - self.l[a:b].min() for a, b in zip(self.s0, self.s1)]) if n else np.zeros(0)
        self._dol = None
        self.vxn = load_vxn()

    def dol(self):
        if self._dol is None:
            self._dol = DolMap(self.t, self.o, self.h, self.l, self.c, self.rolls)
        return self._dol

    def rth(self, s):
        a, b = self.s0[s], self.s1[s]
        m = self.mod[a:b]
        idx = np.flatnonzero((m >= 570) & (m < 960)) + a
        return idx

    def adr(self, s):
        k = max(0, s - 19)
        return float(np.mean(self.hl_rng[k:s + 1]))


# ============================================================================================ profiles
def profile(h, l, v):
    """Volume at price on BIN-point bins: each bar's volume spread evenly over the bins its range covers. -> (bin0, vol[])"""
    if not len(h):
        return 0, np.zeros(0)
    lo_b = np.floor(l / BIN).astype(np.int64)
    hi_b = np.floor(h / BIN).astype(np.int64)
    b0 = int(lo_b.min())
    nb = int(hi_b.max()) - b0 + 1
    out = np.zeros(nb)
    cnt = hi_b - lo_b + 1
    per = v / cnt
    # difference-array trick
    d = np.zeros(nb + 1)
    np.add.at(d, lo_b - b0, per)
    np.add.at(d, hi_b - b0 + 1, -per)
    out = np.cumsum(d)[:nb]
    return b0, out


def add_profiles(profs):
    """Sum (bin0, vol) profiles (each normalised to 1 first)."""
    profs = [(b, p / p.sum()) for b, p in profs if len(p) and p.sum() > 0]
    if not profs:
        return 0, np.zeros(0)
    b0 = min(b for b, _ in profs)
    b1 = max(b + len(p) for b, p in profs)
    out = np.zeros(b1 - b0)
    for b, p in profs:
        out[b - b0:b - b0 + len(p)] += p
    return b0, out


def value_area(b0, p, frac=0.70):
    """POC, VAH, VAL (prices = bin mids) by the standard expansion from the POC."""
    if not len(p) or p.sum() <= 0:
        return None
    poc = int(np.argmax(p))
    tot, acc = p.sum(), p[poc]
    lo = hi = poc
    while acc < frac * tot and (lo > 0 or hi < len(p) - 1):
        up = p[hi + 1] if hi < len(p) - 1 else -1
        dn = p[lo - 1] if lo > 0 else -1
        if up >= dn:
            hi += 1
            acc += up
        else:
            lo -= 1
            acc += dn
    mid = lambda i: (b0 + i + 0.5) * BIN  # noqa: E731
    return mid(poc), (b0 + hi + 1) * BIN, (b0 + lo) * BIN


def nodes(b0, p, price, adr, k=2):
    """HVN / LVN of a smoothed profile: local peaks / troughs (window 3 bins each side) near price."""
    if len(p) < 9:
        return [], []
    s = np.convolve(p, np.ones(5) / 5, mode="same")
    mean = s.mean()
    hv, lv = [], []
    for i in range(3, len(s) - 3):
        w = s[i - 3:i + 4]
        x = (b0 + i + 0.5) * BIN
        if abs(x - price) > MAX_ADR * adr:
            continue
        if s[i] == w.max() and s[i] >= 1.15 * mean:
            hv.append(x)
        elif s[i] == w.min() and s[i] <= 0.6 * mean and s[:i].max() > 1.15 * mean and s[i + 1:].max() > 1.15 * mean:
            lv.append(x)

    def near(xs):
        up = sorted((x for x in xs if x > price), key=lambda x: x - price)[:k]
        dn = sorted((x for x in xs if x < price), key=lambda x: price - x)[:k]
        return up + dn
    return near(hv), near(lv)


def vwap_bands(h, l, c, v):
    tp = (h + l + c) / 3.0
    w = v.sum()
    if w <= 0:
        return None
    vw = float((tp * v).sum() / w)
    sd = float(math.sqrt(max(0.0, (v * (tp - vw) ** 2).sum() / w)))
    return vw, sd


# ============================================================================================ levels at a forecast
def tpo_info(B, idx):
    """RTH half-hour brackets -> poor high / low flags and single-print zones (lists of (lo, hi))."""
    if len(idx) < 12:
        return False, False, []
    mod = B.mod[idx]
    br = (mod - 570) // 30
    hs, ls = [], []
    for k in np.unique(br):
        m = idx[br == k]
        hs.append(B.h[m].max())
        ls.append(B.l[m].min())
    hs, ls = np.array(hs), np.array(ls)
    H, L = hs.max(), ls.min()
    poor_h = int(np.sum(hs >= H - TICK)) >= 2
    poor_l = int(np.sum(ls <= L + TICK)) >= 2
    b0 = int(math.floor(L / BIN))
    nb = int(math.floor(H / BIN)) - b0 + 1
    cnt = np.zeros(nb, int)
    for a, b in zip(ls, hs):
        cnt[int(math.floor(a / BIN)) - b0:int(math.floor(b / BIN)) - b0 + 1] += 1
    zones = []
    i = 0
    while i < nb:
        if cnt[i] == 1:
            j = i
            while j + 1 < nb and cnt[j + 1] == 1:
                j += 1
            if j - i + 1 >= 3 and i > 0 and j < nb - 1:          # >= 15 pts, not a tail at the extreme
                zones.append(((b0 + i) * BIN, (b0 + j + 1) * BIN))
            i = j + 1
        else:
            i += 1
    return poor_h, poor_l, zones


class Levels:
    """Per-session cached pieces + levels(s) -> list of dicts for the forecast made at the end of session s."""

    def __init__(self, B):
        self.B = B
        self._rth_prof = {}
        self._eth_prof = {}

    def rth_prof(self, s):
        if s not in self._rth_prof:
            i = self.B.rth(s)
            self._rth_prof[s] = profile(self.B.h[i], self.B.l[i], self.B.v[i]) if len(i) else (0, np.zeros(0))
        return self._rth_prof[s]

    def eth_prof(self, s):
        if s not in self._eth_prof:
            a, b = self.B.s0[s], self.B.s1[s]
            self._eth_prof[s] = profile(self.B.h[a:b], self.B.l[a:b], self.B.v[a:b])
        return self._eth_prof[s]

    def levels(self, s):
        B = self.B
        end = int(B.s1[s])
        p = float(B.c[end - 1])
        adr = B.adr(s)
        out = []

        def add(kind, price):
            if price is None or not np.isfinite(price):
                return
            d = float(price) - p
            if abs(d) < TICK or abs(d) > MAX_ADR * adr:
                return
            out.append({"kind": kind, "price": round(float(price) * 4) / 4})

        rth = B.rth(s)
        if len(rth) >= 40:
            va = value_area(*self.rth_prof(s))
            if va:
                add("D_POC", va[0]); add("D_VAH", va[1]); add("D_VAL", va[2])
            vb = vwap_bands(B.h[rth], B.l[rth], B.c[rth], B.v[rth])
            if vb:
                vw, sd = vb
                add("VWAP", vw); add("VWAP_P1", vw + sd); add("VWAP_M1", vw - sd)
                add("VWAP_P2", vw + 2 * sd); add("VWAP_M2", vw - 2 * sd)
            ib = rth[B.mod[rth] < 630]
            if len(ib):
                add("IBH", B.h[ib].max()); add("IBL", B.l[ib].min())
            ph, pl, zones = tpo_info(B, rth)
            add("POORH" if ph else "RTHH", B.h[rth].max())
            add("POORL" if pl else "RTHL", B.l[rth].min())
            up = [z for z in zones if (z[0] + z[1]) / 2 > p]
            dn = [z for z in zones if (z[0] + z[1]) / 2 < p]
            if up:
                z = min(up, key=lambda z: z[0]); add("SP", (z[0] + z[1]) / 2)
            if dn:
                z = max(dn, key=lambda z: z[1]); add("SP", (z[0] + z[1]) / 2)
            add("SETTLE", B.c[rth[-1]])
        # week profile: the last COMPLETED week (sessions of an earlier ISO week than session s+1's... use s's week if s is
        # the week's last session, i.e. the next session starts a new week)
        wk = pd.Timestamp(B.sday[s]).to_period("W-SUN")
        nxt_new_week = pd.Timestamp(B.sday[s]).dayofweek == 4
        sess_w = [k for k in range(max(0, s - 12), s + 1)
                  if pd.Timestamp(B.sday[k]).to_period("W-SUN") == (wk if nxt_new_week else wk - 1)]
        if sess_w:
            va = value_area(*add_profiles([self.eth_prof(k) for k in sess_w]))
            if va:
                add("W_POC", va[0]); add("W_VAH", va[1]); add("W_VAL", va[2])
        comp = add_profiles([self.eth_prof(k) for k in range(max(0, s - 19), s + 1)])
        va = value_area(*comp)
        if va:
            add("C_POC", va[0]); add("C_VAH", va[1]); add("C_VAL", va[2])
        hv, lv = nodes(comp[0], comp[1], p, adr)
        for x in hv:
            add("HVN", x)
        for x in lv:
            add("LVN", x)
        # naked POCs: RTH POCs of sessions s-20 .. s-1 never traded through since their session ended
        for k in range(max(0, s - 20), s):
            if len(B.rth(k)) < 40:
                continue
            va = value_area(*self.rth_prof(k))
            if not va:
                continue
            a = int(B.s1[k])
            if a < end and not (B.l[a:end].min() <= va[0] <= B.h[a:end].max()):
                add("NPOC", va[0])
        # anchored VWAPs
        wstart = s
        while wstart > 0 and pd.Timestamp(B.sday[wstart - 1]).to_period("W-SUN") == wk:
            wstart -= 1
        a = int(B.s0[wstart])
        vb = vwap_bands(B.h[a:end], B.l[a:end], B.c[a:end], B.v[a:end])
        if vb:
            add("AVWAP_W", vb[0])
        a10 = int(B.s0[max(0, s - 9)])
        ih = a10 + int(np.argmax(B.h[a10:end]))
        il = a10 + int(np.argmin(B.l[a10:end]))
        anc = max(ih, il)
        if anc < end - 1:
            vb = vwap_bands(B.h[anc:end], B.l[anc:end], B.c[anc:end], B.v[anc:end])
            if vb:
                add("AVWAP_S", vb[0])
        # stop pools (engine/dol_map.py)
        m = B.dol().at(end, p)
        for x in m["pools"]:
            if x["swept"] or x["kind"] not in DOL_KINDS:
                continue
            add(x["kind"], x["level"])
        # keep the 2 nearest round numbers per side
        rnd = [x for x in out if x["kind"] == "RND"]
        keep = set(id(x) for x in sorted((x for x in rnd if x["price"] > p), key=lambda x: x["price"])[:2])
        keep |= set(id(x) for x in sorted((x for x in rnd if x["price"] < p), key=lambda x: -x["price"])[:2])
        out = [x for x in out if x["kind"] != "RND" or id(x) in keep]
        # features
        mom = float((p - B.c[int(B.s1[max(0, s - 5)]) - 1]) / adr) if s >= 5 else 0.0
        day_dir = float((p - B.o[int(B.s0[s])]) / adr)
        r1 = math.log(max(B.hl_rng[s], TICK) / adr)
        r5 = math.log(max(float(np.mean(B.hl_rng[max(0, s - 4):s + 1])), TICK) / adr)
        vd, vc = B.vxn
        j = int(np.searchsorted(vd, B.sday[s], side="right")) - 1
        vx = 0.0
        if j >= 0 and (B.sday[s] - vd[j]).astype(int) <= 5:
            vx = math.log(max(vc[j] / 100.0 / math.sqrt(252.0) * p * 1.6, TICK) / adr)   # implied day range ~1.6 x sigma
        wkend = float(pd.Timestamp(B.sday[s]).dayofweek == 4)
        prices = np.array([x["price"] for x in out]) if out else np.zeros(0)
        for x in out:
            side = 1 if x["price"] > p else -1
            x["side"] = side
            x["dist"] = abs(x["price"] - p)
            x["dist_adr"] = x["dist"] / adr
            x["conf"] = int(np.sum(np.abs(prices - x["price"]) <= 0.05 * adr)) - 1
            x["mom"] = side * mom
            x["daydir"] = side * day_dir
            x["r1"], x["r5"], x["vx"], x["wkend"] = r1, r5, vx, wkend
        return {"s": s, "price": p, "adr": adr, "levels": out, "vol": {"r1": r1, "r5": r5, "vx": vx, "wkend": wkend}}


# ============================================================================================ labels
def label(B, s_next, lv, p, adr):
    """touched (0/1), reaction (1 reject / 0 accept / None) for one level in session s_next; also the first-touch index."""
    a, b = int(B.s0[s_next]), int(B.s1[s_next])
    h, l, c = B.h[a:b], B.l[a:b], B.c[a:b]
    X = X_REACT * adr
    L = lv["price"]
    if lv["side"] > 0:
        hit = np.flatnonzero(h >= L)
    else:
        hit = np.flatnonzero(l <= L)
    if not len(hit):
        return 0, None, None
    k = int(hit[0])
    s = lv["side"]
    # penetration on the touch bar
    pen = (h[k] - L) if s > 0 else (L - l[k])
    if pen >= X:
        return 1, 0, a + k
    for j in range(k + 1, len(h)):
        thru = (h[j] >= L + X) if s > 0 else (l[j] <= L - X)
        back = (l[j] <= L - X) if s > 0 else (h[j] >= L + X)
        if thru and back:
            return 1, (0 if (c[j] > L) == (s > 0) else 1), a + k
        if thru:
            return 1, 0, a + k
        if back:
            return 1, 1, a + k
    return 1, None, a + k


# ============================================================================================ dataset
def dataset(B, upto=None, start=20):
    """Rows for every forecast at the end of session s (start <= s), labels from s+1 when it exists and is complete.
    Returns (rows, forecasts) where forecasts[s] = levels dict."""
    Lv = Levels(B)
    rows, fc = [], {}
    S = len(B.s0) if upto is None else upto + 1
    for s in range(start, S):
        if not B.complete[s] or len(B.rth(s)) < 40:
            continue
        f = Lv.levels(s)
        fc[s] = f
        nxt = s + 1 if (s + 1 < len(B.s0) and B.complete[s + 1]) else None
        for lv in f["levels"]:
            r = dict(lv)
            r["s"] = s
            if nxt is not None:
                t, rj, _ = label(B, nxt, lv, f["price"], f["adr"])
                r["touch"], r["reject"] = t, rj
                r["label_day"] = str(B.sday[nxt])
            else:
                r["touch"] = r["reject"] = None
                r["label_day"] = None
            r["fday"] = str(B.sday[s + 1]) if s + 1 < len(B.sday) else None
            rows.append(r)
    return rows, fc


# ============================================================================================ models
def logit_fit(X, y, lam=1.0, iters=25):
    n, k = X.shape
    w = np.zeros(k)
    R = lam * np.eye(k)
    R[0, 0] = 1e-6
    for _ in range(iters):
        z = np.clip(X @ w, -30, 30)
        pr = 1 / (1 + np.exp(-z))
        W = pr * (1 - pr) + 1e-9
        g = X.T @ (pr - y) + R @ w
        Hm = (X * W[:, None]).T @ X + R
        step = np.linalg.solve(Hm, g)
        w -= step
        if np.max(np.abs(step)) < 1e-7:
            break
    return w


def logit_pred(w, X):
    return 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))


NK = len(KINDS)


def feats(rows, which):
    """which: touch | touch_base | reject | reject_base"""
    m = len(rows)
    ld = np.log(np.maximum([r["dist_adr"] for r in rows], 0.01)) if m else np.zeros(0)
    one = np.ones(m)
    above = np.array([1.0 if r["side"] > 0 else 0.0 for r in rows])
    if which == "touch_base":
        return np.c_[one, ld, ld ** 2, ld ** 3, above]
    if which == "reject_base":
        return np.c_[one, ld]
    K = np.zeros((m, NK))
    for i, r in enumerate(rows):
        K[i, KIDX[r["kind"]]] = 1.0
    K = K[:, 1:]
    conf = np.log1p([r["conf"] for r in rows])
    mom = np.clip([r["mom"] for r in rows], -3, 3)
    dd = np.clip([r["daydir"] for r in rows], -3, 3)
    if which == "touch":
        V = np.array([[r["r1"], r["r5"], r["vx"], r["wkend"]] for r in rows]).reshape(m, 4)
        return np.c_[one, ld, ld ** 2, ld ** 3, above, K, conf, mom, dd, V, V * ld[:, None]]
    return np.c_[one, ld, above, K, conf, mom, dd]


def month_start(day):
    return day[:7] + "-01"


def walk_forward(rows):
    """Monthly expanding-window refit. Adds p_touch, p_touch_base, p_reject, p_reject_base to every row it can score
    (out of sample). Training rows for month M = rows whose label_day < M-01."""
    lab = [r for r in rows if r["touch"] is not None]
    if not lab:
        return
    days = sorted(set(r["label_day"] for r in lab))
    if len(days) <= MIN_TRAIN_SESS:
        return
    first = month_start(days[MIN_TRAIN_SESS])
    months = sorted(set(month_start(r["fday"]) for r in rows if r["fday"] and month_start(r["fday"]) >= first))
    ld_arr = np.array([r["label_day"] or "9999" for r in rows])
    fm_arr = np.array([month_start(r["fday"]) if r["fday"] else "9999" for r in rows])
    for M in months:
        tr = [rows[i] for i in np.flatnonzero(ld_arr < M)]
        te = [rows[i] for i in np.flatnonzero(fm_arr == M)]
        if not te:
            continue
        score_rows(fit_models(tr), te)
        last = max(r["label_day"] for r in tr if r["label_day"])
        for r in te:
            r["train_max_day"] = last


def fit_models(tr):
    """touch = logistic (distance + kind + confluence + momentum + volatility regime); touch_base = distance-only logistic.
    reject = per-kind first-touch reject rate shrunk to the overall rate (prior weight SHRINK); reject_base = distance-only
    logistic. (A logistic reject model with every feature scored no better than the base out of sample: AUC 0.515.)"""
    tr = [r for r in tr if r["touch"] is not None]
    yt = np.array([r["touch"] for r in tr], float)
    m = {"touch": logit_fit(feats(tr, "touch"), yt, lam=3.0), "touch_base": logit_fit(feats(tr, "touch_base"), yt)}
    rj = [r for r in tr if r["reject"] is not None]
    yr = np.array([r["reject"] for r in rj], float)
    m["reject_base"] = logit_fit(feats(rj, "reject_base"), yr)
    base = float(yr.mean()) if len(yr) else 0.45
    cnt = {}
    for r, y in zip(rj, yr):
        a = cnt.setdefault(r["kind"], [0.0, 0])
        a[0] += y
        a[1] += 1
    m["reject_rate"] = {k: (a[0] + SHRINK * base) / (a[1] + SHRINK) for k, a in cnt.items()}
    m["reject_all"] = base
    m["n_touch"], m["n_reject"] = len(tr), len(rj)
    return m


def score_rows(m, te):
    if not te:
        return
    for key in ("touch", "touch_base", "reject_base"):
        pr = logit_pred(m[key], feats(te, key))
        for r, q in zip(te, pr):
            r["p_" + key] = float(q)
    for r in te:
        r["p_reject"] = float(m["reject_rate"].get(r["kind"], m["reject_all"]))


# ============================================================================================ metrics
def auc(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    pos, neg = y.sum(), len(y) - y.sum()
    if pos == 0 or neg == 0:
        return None
    r = pd.Series(p).rank().to_numpy()
    return float((r[y == 1].sum() - pos * (pos + 1) / 2) / (pos * neg))


def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2)) if len(p) else None


def reliability(p, y, edges=(0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001)):
    p, y = np.asarray(p, float), np.asarray(y, float)
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (p >= a) & (p < b)
        if m.sum():
            out.append({"bucket": f"{int(a * 100)}-{int(min(b, 1) * 100)}%", "said": round(float(p[m].mean()), 3),
                        "hit": round(float(y[m].mean()), 3), "n": int(m.sum())})
    return out
