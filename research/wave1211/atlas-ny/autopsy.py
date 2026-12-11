"""WAVE 1211 lane atlas-ny: trade-by-trade autopsy of ATLAS's NY sweep-and-reclaim member + the 12 pre-registered skip
rules (DESIGN.md, committed first). PAPER RESEARCH ONLY.

    python -X utf8 research/wave1211/atlas-ny/autopsy.py      -> ledger.csv.gz, results.json, losers_top20.md, summary.json
"""
from __future__ import annotations

import bisect
import collections
import gzip
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools import second_sr as SR  # noqa: E402

KEY = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]["sr_nyreclaim"]["key"]
TICK, PV, COMM = 0.25, 2.0, 1.90
COSTS = {"sim": (0.0, 0.0), "live": (11.0, 9.0), "meas": (3.9, 9.0)}   # EXTRA ticks over the sim's 1 in / 1 out
SPANS = {"12m": ("2025-12-01", "2026-12-03"), "PICK_2021_25": ("2021-11-01", "2025-12-31"),
         "CHECK1_2026H1": ("2026-01-01", "2026-06-30"), "CHECK2_2026H2": ("2026-07-01", "2026-12-03"),
         "ALL": ("2021-11-01", "2026-12-03")}
RNG = np.random.default_rng(1211)


# ------------------------------------------------------------------------------------------------ indicators
def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def rsi(c, n=14):
    dlt = np.diff(c, prepend=c[0])
    up = pd.Series(np.maximum(dlt, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.maximum(-dlt, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    return 100 - 100 / (1 + up / np.where(dn == 0, 1e-9, dn))


def atr_of(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().values


def adx_of(h, l, c, n=14):
    up = np.diff(h, prepend=h[0]); dn = -np.diff(l, prepend=l[0])
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr_of(h, l, c, n)
    pdi = 100 * pd.Series(pdm).ewm(alpha=1 / n, adjust=False).mean().values / a
    mdi = 100 * pd.Series(mdm).ewm(alpha=1 / n, adjust=False).mean().values / a
    dx = 100 * abs(pdi - mdi) / np.where(pdi + mdi == 0, 1e-9, pdi + mdi)
    return pd.Series(dx).ewm(alpha=1 / n, adjust=False).mean().values


def macd(c):
    m = ema(c, 12) - ema(c, 26)
    return m, m - ema(m, 9)


class TF:
    """One timeframe: arrays + the END time of each bar; at(t) = index of the last bar CLOSED at or before t."""
    def __init__(self, t, o, h, l, c, sec):
        self.t, self.o, self.h, self.l, self.c = t, o, h, l, c
        self.end = t + sec
        self.e = {n: ema(c, n) for n in (9, 21, 50, 200)}
        self.atr = atr_of(h, l, c)
        self.mline, self.hist = macd(c)
        self.rsi = rsi(c)

    def at(self, t):
        return int(np.searchsorted(self.end, t, side="right")) - 1


def resample(t, o, h, l, c, sec):
    df = pd.DataFrame({"o": o, "h": h, "l": l, "c": c}, index=(t // sec) * sec)
    g = df.groupby(level=0).agg({"o": "first", "h": "max", "l": "min", "c": "last"})
    return TF(g.index.values.astype(np.int64), g["o"].values, g["h"].values, g["l"].values, g["c"].values, sec)


def side_of(px, e):
    return 1 if px > e else -1


def stack(tf, i):
    e9, e21, e50, e200 = (tf.e[n][i] for n in (9, 21, 50, 200))
    if e9 > e21 > e50 > e200:
        return 1
    if e9 < e21 < e50 < e200:
        return -1
    return 0


def trend(tf, i):
    c, e21, e50 = tf.c[i], tf.e[21][i], tf.e[50][i]
    if c > e50 and e21 > e50:
        return 1
    if c < e50 and e21 < e50:
        return -1
    return 0


# ------------------------------------------------------------------------------------------------ context
def build_ctx(d):
    t, o, h, l, c, v = d["t"], d["o"], d["h"], d["l"], d["c"], d["v"]
    C = {"m5": TF(t, o, h, l, c, 300), "m15": resample(t, o, h, l, c, 900), "h1": resample(t, o, h, l, c, 3600)}
    C["adx5"] = adx_of(h, l, c)
    d1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv"))
    dd = pd.to_datetime(d1["time"], unit="s", utc=True).dt.strftime("%Y-%m-%d").values
    C["d1"] = TF(d1["time"].values.astype(np.int64), d1["open"].values, d1["high"].values, d1["low"].values, d1["close"].values, 86400)
    C["d1_days"] = list(dd)
    m1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    C["m1"] = TF(m1["time"].values.astype(np.int64), m1["open"].values, m1["high"].values, m1["low"].values, m1["close"].values, 60)
    es = pd.read_csv(os.path.join(ROOT, "data", "ES_5m.csv")).drop_duplicates("time").sort_values("time")
    C["es"] = (es["time"].values.astype(np.int64), es["high"].values, es["low"].values)
    for nm in ("VIX", "VXN"):
        x = pd.read_csv(os.path.join(ROOT, "data", f"{nm}_1d.csv"))
        C[nm] = (list(x["date"].astype(str)), x["close"].values.astype(float))
    C["news"] = SR.news_times()
    # session RTH VWAP (cumulative from 09:30) per bar, valid only in RTH
    tp = (h + l + c) / 3
    vw = np.full(d["n"], np.nan)
    for s, a, b in d["sess"]:
        mm = d["mod"][a:b]
        r = np.nonzero((mm >= 570) & (mm < 960))[0]
        if len(r) == 0:
            continue
        idx = a + r
        pv = np.cumsum(tp[idx] * v[idx]); vv = np.cumsum(v[idx])
        vw[idx] = pv / np.where(vv == 0, 1, vv)
    C["vwap"] = vw
    # prior RTH close / range, RTH open
    rth = {}
    for s, a, b in d["sess"]:
        mm = d["mod"][a:b]
        r = np.nonzero((mm >= 570) & (mm < 960))[0]
        if len(r):
            idx = a + r
            rth[s] = (float(o[idx[0]]), float(h[idx].max()), float(l[idx].min()), float(c[idx[-1]]))
    C["rth"] = rth
    C["LV"] = SR.levels(d, SR.LV_SETS["all_or"])
    return C


def prev_close(C, nm, day):
    ds, cs = C[nm]
    j = bisect.bisect_left(ds, day) - 1
    return float(cs[j]) if j >= 0 else None


# ------------------------------------------------------------------------------------------------ features of one candidate
def features(d, C, x):
    k0, s, dr = x["k0"], x["s"], x["dir"]
    t0 = int(d["t"][k0])
    day = str(d["days"][s])
    e = dr * x["e"]
    risk = x["risk"]
    i5 = k0 - 1
    ref = float(d["c"][i5])                                     # last closed 5m close = the price known at entry
    F = {}
    for tfn, key in (("1m", "m1"), ("5m", "m5"), ("15m", "m15"), ("1h", "h1")):
        tf = C[key]
        i = tf.at(t0)
        ok = i >= 0 and (key != "m1" or (tf.end[i] > t0 - 600))  # 1m only where 1m bars exist
        for n in (9, 21, 50, 200):
            F[f"ema{n}_{tfn}_side"] = side_of(tf.c[i], tf.e[n][i]) if ok else None
    m5, h1, m15 = C["m5"], C["h1"], C["m15"]
    i1 = h1.at(t0); i15 = m15.at(t0)
    A5 = float(m5.atr[i5])
    F["ema21_5m_slope"] = round(float((m5.e[21][i5] - m5.e[21][i5 - 3]) / A5), 3)
    F["ema50_1h_slope"] = round(float((h1.e[50][i1] - h1.e[50][i1 - 3]) / h1.atr[i1]), 3)
    F["ema_stack_5m"] = stack(m5, i5); F["ema_stack_1h"] = stack(h1, i1)
    F["macd_hist_5m"] = round(float(m5.hist[i5] / A5), 3)
    F["macd_hist_15m"] = round(float(m15.hist[i15] / m15.atr[i15]), 3)
    F["macd_hist_1h"] = round(float(h1.hist[i1] / h1.atr[i1]), 3)
    # MACD-line divergence on 5m: last 6 closed bars made a new extreme vs bars 7..24 back, the MACD line did not
    a6, b6 = i5 - 5, i5 + 1; a24 = i5 - 23
    if dr > 0:
        p_new, p_old = d["l"][a6:b6].min(), d["l"][a24:a6].min()
        m_new = m5.mline[a6 + int(np.argmin(d["l"][a6:b6]))]; m_old = m5.mline[a24 + int(np.argmin(d["l"][a24:a6]))]
        F["macd_div_5m"] = bool(p_new < p_old and m_new > m_old)
    else:
        p_new, p_old = d["h"][a6:b6].max(), d["h"][a24:a6].max()
        m_new = m5.mline[a6 + int(np.argmax(d["h"][a6:b6]))]; m_old = m5.mline[a24 + int(np.argmax(d["h"][a24:a6]))]
        F["macd_div_5m"] = bool(p_new > p_old and m_new < m_old)
    F["rsi14_5m"] = round(float(m5.rsi[i5]), 1); F["rsi14_1h"] = round(float(h1.rsi[i1]), 1)
    F["atr14_5m_pts"] = round(A5, 2)
    d1 = C["d1"]; jd = bisect.bisect_left(C["d1_days"], day) - 1     # last daily bar BEFORE the trading day
    F["atr14_1d_pts"] = round(float(d1.atr[jd]), 1) if jd >= 0 else None
    F["vix"] = prev_close(C, "VIX", day); F["vxn"] = prev_close(C, "VXN", day)
    F["adx14_5m"] = round(float(C["adx5"][i5]), 1)
    # levels: distance ahead in R (positive = ahead in the trade's direction)
    L = C["LV"].get(s, [])
    rel0 = d["rel"][x["sig"]]
    known = {nm: p for p, nm, fr in L if rel0 >= fr}
    def dist(p):
        return None if p is None else round(float((p - e) * dr / risk), 3)
    unadj = e - d["adj"][k0]
    r100 = (math.ceil(unadj / 100) * 100 if dr > 0 else math.floor(unadj / 100) * 100) + d["adj"][k0]
    if abs(r100 - e) < 1e-9:
        r100 += dr * 100
    vw = C["vwap"][i5]
    lv_map = {"pdh": known.get("pdh"), "pdl": known.get("pdl"), "onh": known.get("onh"), "onl": known.get("onl"),
              "wkh": known.get("pwh"), "wkl": known.get("pwl"), "vwap": None if np.isnan(vw) else float(vw), "round100": r100}
    for k, p in lv_map.items():
        F[f"dist_{k}_R"] = dist(p)
    ahead = [((p - e) * dr) / risk for p in list(known.values()) + [lv_map["vwap"], r100] if p is not None and (p - e) * dr > 0]
    F["room_to_next_level_R"] = round(float(min(ahead)), 3) if ahead else None
    F["htf_trend_1h"] = trend(h1, i1)
    F["htf_trend_1d"] = trend(d1, jd) if jd >= 50 else 0
    prev = [z for z in C["rth"] if z < s]
    ps = max(prev) if prev else None
    rt = C["rth"].get(s)
    F["prior_day_range_pts"] = round(C["rth"][ps][1] - C["rth"][ps][2], 2) if ps is not None else None
    F["gap_pts"] = round(rt[0] - C["rth"][ps][3], 2) if (ps is not None and rt) else None
    F["overnight_range_pts"] = round(known["onh"] - known["onl"], 2) if ("onh" in known and "onl" in known) else None
    # ES / NQ SMT at the sweep: NQ broke its prior 24-bar extreme in the last 6 closed bars, ES did not
    et, eh, el = C["es"]
    ja = int(np.searchsorted(et, int(d["t"][a24]))); jb = int(np.searchsorted(et, int(d["t"][a6]))); jc = int(np.searchsorted(et, t0))
    smt = False
    if jc - ja >= 20:
        if dr > 0:
            smt = bool(d["l"][a6:b6].min() < d["l"][a24:a6].min() and el[jb:jc].min() >= el[ja:jb].min())
        else:
            smt = bool(d["h"][a6:b6].max() > d["h"][a24:a6].max() and eh[jb:jc].max() <= eh[ja:jb].max())
    F["es_nq_smt"] = smt
    nt = C["news"]; ii = bisect.bisect_left(nt, t0 - 1800)
    F["news_tier1_within_30m"] = bool(ii < len(nt) and nt[ii] <= t0 + 1800)
    mod = int(d["mod"][k0])
    F["dow"] = int(d["dow"][k0]); F["hour"] = mod // 60
    F["session"] = "asia" if (mod >= 1080 or mod < 120) else "london" if mod < 570 else "ny_am" if mod < 720 else "ny_pm"
    lvl = known.get(x["nm"])
    if lvl is None:
        lvl = next((p for p, nm, fr in L if nm == x["nm"]), None)
    F["level"] = x["nm"]
    F["sweep_depth_pts"] = round(float((lvl - (dr * x["stop"] + 0)) * dr) - TICK, 2) if lvl is not None else None
    F["entry_past_level_R"] = round(float((e - lvl) * dr / risk), 3) if lvl is not None else None
    F["stop_vs_atr"] = round(risk / A5, 3)
    F["with_trend"] = bool(dr == F["htf_trend_1h"])
    return F


# ------------------------------------------------------------------------------------------------ trades + costs
def usd_of(t, cost):
    ein, eout = COSTS[cost]
    x, r = t["_x"], t["_r"]
    kind = r[2]
    extra = ein + (eout if kind != "TARGET" else 0.0)
    return t["pnl_usd"] - t["qty"] * extra * TICK * PV


def low_of(t, cost):
    ein = COSTS[cost][0]
    return min(t["low"] - t["qty"] * ein * TICK * PV, usd_of(t, cost))


def hit1r_first(d, x, r):
    k0, off = x["k0"], r[1]
    e, risk, dr = x["e"], x["risk"], x["dir"]
    for k in range(k0, k0 + off + 1):
        hi = d["h"][k] if dr > 0 else -d["l"][k]
        lo = d["l"][k] if dr > 0 else -d["h"][k]
        if lo <= e - risk:
            return False
        if hi >= e + risk:
            return True
    return False


def run(skip=None, qty_usd=500):
    T = SR.run_key(KEY, skip=skip)
    return SR.set_targets(SR.trades_of(T, f"usd{qty_usd}", "nyreclaim"), KEY)


def stats(TT, lo, hi, cost="live"):
    T = [t for t in TT if lo <= t["day"] <= hi]
    n = len(T)
    wk = SR.rs.n_sessions(lo, hi) / 5.0
    if n == 0:
        return {"n": 0}
    u = np.array([usd_of(t, cost) for t in T])
    gw, gl = u[u > 0].sum(), -u[u < 0].sum()
    eq = np.cumsum(u); dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
    months = wk * 5 / 21.0
    return {"n": n, "tpw": round(n / wk, 2), "win": round(100 * float((u > 0).mean()), 1),
            "pf": round(float(gw / gl), 2) if gl > 0 else 99.0, "net": round(float(u.sum())),
            "per_month": round(float(u.sum() / months)), "maxdd": round(min(dd, 0.0))}


def eval_speed(TT, lo, hi, target, dd, cost="live", horizon=60):
    """A fresh Builder eval on every session of [lo, hi]; open losses count through each trade's worst point."""
    sess = [s for s in SR.rs.sessions() if lo <= s <= "2026-12-03"]
    starts = [s for s in sess if s <= hi]
    byday = collections.defaultdict(list)
    for t in TT:
        byday[t["day"]].append(t)
    res = []
    for i0, s0 in enumerate(starts):
        bal, peak, out = 0.0, 0.0, None
        for k in range(i0, min(i0 + horizon, len(sess))):
            floor = min(peak - dd, 100.0)
            for t in byday.get(sess[k], []):
                if bal + low_of(t, cost) <= floor:
                    out = ("fail", k - i0 + 1); break
                bal += usd_of(t, cost)
            if out:
                break
            peak = max(peak, bal)
            if bal >= target:
                out = ("pass", k - i0 + 1); break
        res.append((out, len(sess) - i0))
    def pct(kind, N):
        ok = [o for o, left in res if left >= N]
        return round(100.0 * sum(1 for o in ok if o and o[0] == kind and o[1] <= N) / len(ok), 1) if ok else None
    pd_ = [o[1] for o, _ in res if o and o[0] == "pass"]
    return {"starts": len(res), "median_days_to_pass": float(np.median(pd_)) if pd_ else None,
            "pass10": pct("pass", 10), "fail10": pct("fail", 10), "pass30": pct("pass", 30), "fail30": pct("fail", 30)}


def block(TT, TT25=None):
    out = {}
    for sp, (lo, hi) in SPANS.items():
        out[sp] = {c: stats(TT, lo, hi, c) for c in COSTS}
    return out


def evals(TT50, TT25, spans=("12m", "PICK_2021_25", "CHECK1_2026H1", "CHECK2_2026H2")):
    out = {}
    for sp in spans:
        lo, hi = SPANS[sp]
        out[sp] = {"50K_$500": {c: eval_speed(TT50, lo, hi, 3000, 2000, c) for c in ("live", "meas")},
                   "25K_$250": {c: eval_speed(TT25, lo, hi, 1500, 1000, c) for c in ("live", "meas")}}
    return out


# ------------------------------------------------------------------------------------------------ causes
CAUSES = ("news", "gave_back", "into_level", "counter_htf", "stop_noise", "late_entry", "chop", "t15_cut", "no_follow")


def cause_of(row):
    if row["news_tier1_within_30m"]:
        return "news"
    if row["hit_1R_first"]:
        return "gave_back"
    if row["room_to_next_level_R"] is not None and row["room_to_next_level_R"] < 1.0:
        return "into_level"
    if row["htf_trend_1h"] == -row["side_n"] and row["htf_trend_1d"] == -row["side_n"]:
        return "counter_htf"
    if row["stop_vs_atr"] < 1.0:
        return "stop_noise"
    if row["entry_past_level_R"] is not None and row["entry_past_level_R"] > 0.5:
        return "late_entry"
    if row["adx14_5m"] < 20:
        return "chop"
    if row["exit_raw"] == "T15":
        return "t15_cut"
    return "no_follow"


RULES = {
    "S1_news30": lambda f, dr: f["news_tier1_within_30m"],
    "S2_vs_1h_trend": lambda f, dr: f["htf_trend_1h"] == -dr,
    "S3_vs_1d_trend": lambda f, dr: f["htf_trend_1d"] == -dr,
    "S4_room_lt_1R": lambda f, dr: f["room_to_next_level_R"] is not None and f["room_to_next_level_R"] < 1.0,
    "S5_stop_lt_1atr": lambda f, dr: f["stop_vs_atr"] < 1.0,
    "S6_stop_gt_3atr": lambda f, dr: f["stop_vs_atr"] > 3.0,
    "S7_adx_lt_20": lambda f, dr: f["adx14_5m"] < 20,
    "S8_macd15_against": lambda f, dr: np.sign(f["macd_hist_15m"]) == -dr,
    "S9_stack1h_against": lambda f, dr: f["ema_stack_1h"] == -dr,
    "S10_vix_ge_25": lambda f, dr: f["vix"] is not None and f["vix"] >= 25,
    "S11_after_11": lambda f, dr: f["hour"] >= 11,
    "S12_against_vwap": lambda f, dr: f["dist_vwap_R"] is not None and f["dist_vwap_R"] > 0,
}
# S12: long below VWAP = VWAP is ABOVE the entry = ahead of a long = dist_vwap_R > 0 (same sign logic for shorts)


def placebo_p(base, TT_rule, lo, hi, n_iter=2000):
    """Random skips of the same NUMBER of trades as the rule removed (from the baseline, same span): share >= the rule's gain."""
    B = [t for t in base if lo <= t["day"] <= hi]
    Rr = [t for t in TT_rule if lo <= t["day"] <= hi]
    ub = np.array([usd_of(t, "live") for t in B])
    gain = float(sum(usd_of(t, "live") for t in Rr) - ub.sum())
    k = max(0, len(B) - len(Rr))
    if k == 0:
        return gain, 1.0
    cnt = 0
    for _ in range(n_iter):
        drop = RNG.choice(len(B), k, replace=False)
        if -ub[drop].sum() >= gain:
            cnt += 1
    return gain, (cnt + 1) / (n_iter + 1)


def bar_text(d, t, row):
    x = t["_x"]; dr = x["dir"]; risk = x["risk"]
    e = dr * x["e"]
    a = max(x["sig"] - 7, 0); b = x["k0"] + t["_r"][1]
    lines = [f"### {row['id']}  {row['entry_t']}  {row['side']}  level {row['level']}  stop {row['risk_pts']} pts  "
             f"{row['usd_live']:+.0f} $ (live cost)  cause: {row['cause']}",
             f"mfe {row['mfe_R']}R mae {row['mae_R']}R; "
             f"1h trend {row['htf_trend_1h']} 1d {row['htf_trend_1d']}, room {row['room_to_next_level_R']}R, ADX {row['adx14_5m']}, "
             f"stop/ATR {row['stop_vs_atr']}", "", "| ET | best in R | worst in R | close in R | note |", "|---|---|---|---|---|"]
    for k in range(a, b + 1):
        tt = pd.Timestamp(int(d["t"][k]), unit="s", tz="UTC").tz_convert("America/New_York").strftime("%H:%M")
        note = "reclaim close" if k == x["sig"] else "ENTRY bar" if k == x["k0"] else "EXIT bar" if k == b else ""
        cr = (d["c"][k] - e) * dr / risk
        hi = ((d["h"][k] if dr > 0 else d["l"][k]) - e) * dr / risk
        lo = ((d["l"][k] if dr > 0 else d["h"][k]) - e) * dr / risk
        lines.append(f"| {tt} | {hi:+.2f} | {lo:+.2f} | {cr:+.2f} | {note} |")
    return "\n".join(lines) + "\n"


def main():
    d = SR.data()
    C = build_ctx(d)
    oc = SR.oc_of(KEY)
    a_, z_ = SR.WINDOWS[KEY["win"]]
    FE = {}
    for x in oc:
        if a_ <= x["mod"] < z_ and x["risk"] <= KEY["max_stop"]:
            FE[x["k0"]] = features(d, C, x)
    base = run()
    base25 = run(qty_usd=250)
    rows = []
    for i, t in enumerate(base):
        x, r = t["_x"], t["_r"]
        f = FE[x["k0"]]
        ek = {"STOP": "stop", "TARGET": "target", "T15": "time", "FLAT": "time", "BE": "be"}[r[2]]
        row = {"id": f"NYR-{t['day']}", "strat": "ATLAS", "member": "NY_RECLAIM",
               "entry_t": pd.Timestamp(t["entry_t"], unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"),
               "side": "long" if x["dir"] > 0 else "short", "side_n": x["dir"], "entry": t["entry"], "stop": t["stop"],
               "target": t["target"], "risk_pts": t["risk_pts"], "qty": t["qty"],
               "R": round(usd_of(t, "live") / (t["qty"] * t["risk_pts"] * PV), 3), "usd": round(usd_of(t, "live"), 2),
               "usd_sim": t["pnl_usd"], "usd_live": round(usd_of(t, "live"), 2), "usd_meas": round(usd_of(t, "meas"), 2),
               "mfe_R": t["mfe"], "mae_R": t["mae"], "hit_1R_first": hit1r_first(d, x, r), "bars_held": t["bars_held"],
               "exit_kind": ek, "exit_raw": r[2], **f}
        row["cause"] = cause_of(row) if row["usd_live"] < 0 else ""
        row["cause_if_lost"] = cause_of(row)
        rows.append(row)
    L = pd.DataFrame(rows)
    with gzip.open(os.path.join(HERE, "ledger.csv.gz"), "wt") as fh:
        L.to_csv(fh, index=False)
    out = {"key": KEY, "costs_extra_ticks": COSTS, "n_candidates_in_window": len(FE), "baseline": block(base),
           "baseline_eval": evals(base, base25)}
    # causes: losers vs winners (tag shares), per span
    cz = {}
    for sp in ("12m", "ALL"):
        lo, hi = SPANS[sp]
        S = L[(L["entry_t"].str[:10] >= lo) & (L["entry_t"].str[:10] <= hi)]
        los, win = S[S["usd_live"] < 0], S[S["usd_live"] >= 0]
        cz[sp] = {"losers": len(los), "winners": len(win), "loss_usd": round(float(los["usd_live"].sum())),
                  "by_cause": {c: {"n": int((los["cause"] == c).sum()), "usd": round(float(los.loc[los["cause"] == c, "usd_live"].sum())),
                                   "loser_share": round(float((los["cause_if_lost"] == c).mean() * 100), 1),
                                   "winner_share": round(float((win["cause_if_lost"] == c).mean() * 100), 1)} for c in CAUSES}}
    out["causes"] = cz
    # each tag on its own (not first-match): share of losers vs share of winners carrying it, and $ per trade with / without
    TAGS = {"news": lambda r: r["news_tier1_within_30m"], "into_level": lambda r: r["room_to_next_level_R"] is not None and r["room_to_next_level_R"] < 1.0,
            "counter_htf": lambda r: r["htf_trend_1h"] == -r["side_n"] and r["htf_trend_1d"] == -r["side_n"],
            "stop_noise": lambda r: r["stop_vs_atr"] < 1.0, "late_entry": lambda r: r["entry_past_level_R"] is not None and r["entry_past_level_R"] > 0.5,
            "chop": lambda r: r["adx14_5m"] < 20, "against_1h": lambda r: r["htf_trend_1h"] == -r["side_n"],
            "against_vwap": lambda r: r["dist_vwap_R"] is not None and r["dist_vwap_R"] > 0, "after_11": lambda r: r["hour"] >= 11}
    it = {}
    for sp in ("12m", "PICK_2021_25", "CHECK1_2026H1", "CHECK2_2026H2", "ALL"):
        lo, hi = SPANS[sp]
        S = [r for r in rows if lo <= r["entry_t"][:10] <= hi]
        los = [r for r in S if r["usd_live"] < 0]; win = [r for r in S if r["usd_live"] >= 0]
        it[sp] = {}
        for nm, f in TAGS.items():
            w = [r for r in S if f(r)]; wo = [r for r in S if not f(r)]
            it[sp][nm] = {"loser_pct": round(100 * sum(map(f, los)) / max(1, len(los)), 1), "winner_pct": round(100 * sum(map(f, win)) / max(1, len(win)), 1),
                          "n_with": len(w), "usd_per_trade_with": round(sum(r["usd_live"] for r in w) / max(1, len(w))),
                          "usd_per_trade_without": round(sum(r["usd_live"] for r in wo) / max(1, len(wo)))}
    out["tags_independent"] = it
    # single-feature loser vs winner contrast (ALL) for the autopsy write-up
    num = ["stop_vs_atr", "room_to_next_level_R", "adx14_5m", "rsi14_5m", "rsi14_1h", "vix", "atr14_5m_pts", "sweep_depth_pts",
           "entry_past_level_R", "macd_hist_15m", "macd_hist_1h", "ema21_5m_slope", "ema50_1h_slope", "gap_pts", "overnight_range_pts",
           "prior_day_range_pts", "risk_pts", "mfe_R", "hour"]
    con = {}
    for sp in ("12m", "ALL"):
        lo, hi = SPANS[sp]
        S = L[(L["entry_t"].str[:10] >= lo) & (L["entry_t"].str[:10] <= hi)]
        los, win = S[S["usd_live"] < 0], S[S["usd_live"] >= 0]
        con[sp] = {c: [round(float(los[c].astype(float).median()), 3), round(float(win[c].astype(float).median()), 3)] for c in num}
        for c in ("with_trend", "macd_div_5m", "es_nq_smt", "news_tier1_within_30m", "hit_1R_first"):
            con[sp][c + "_pct"] = [round(float(los[c].astype(bool).mean() * 100), 1), round(float(win[c].astype(bool).mean() * 100), 1)]
        con[sp]["by_level"] = {lv: {"n": int((S["level"] == lv).sum()), "usd": round(float(S.loc[S["level"] == lv, "usd_live"].sum()))}
                               for lv in sorted(S["level"].unique())}
        con[sp]["by_side"] = {sd: {"n": int((S["side"] == sd).sum()), "usd": round(float(S.loc[S["side"] == sd, "usd_live"].sum()))}
                              for sd in ("long", "short")}
        con[sp]["by_hour"] = {int(h): {"n": int((S["hour"] == h).sum()), "usd": round(float(S.loc[S["hour"] == h, "usd_live"].sum()))}
                              for h in sorted(S["hour"].unique())}
        con[sp]["by_exit"] = {k: {"n": int((S["exit_raw"] == k).sum()), "usd": round(float(S.loc[S["exit_raw"] == k, "usd_live"].sum()))}
                              for k in sorted(S["exit_raw"].unique())}
    out["contrast_median_losers_vs_winners"] = con
    # 20 biggest losers (12 months), bar by bar
    yr = L[(L["entry_t"].str[:10] >= SPANS["12m"][0])]
    big = yr.sort_values("usd_live").head(20)
    bmap = {t["entry_t"]: t for t in base}
    txt = ["# 20 biggest losers, 12 months (2025-12-01 .. 2026-12-03), 5m bars from 7 bars before the reclaim close to the exit\n"]
    for _, row in big.iterrows():
        t = next(tt for tt in base if f"NYR-{tt['day']}" == row["id"])
        txt.append(bar_text(d, t, row))
    open(os.path.join(HERE, "losers_top20.md"), "w", encoding="utf-8").write("\n".join(txt))
    # pre-registered skip rules
    fx = lambda rule: (lambda x: x["k0"] in FE and bool(RULES[rule](FE[x["k0"]], x["dir"])))
    rr = {}
    for nm in RULES:
        TT = run(skip=fx(nm))
        TT25 = run(skip=fx(nm), qty_usd=250)
        blk = block(TT)
        lo, hi = SPANS["PICK_2021_25"]
        gain, p = placebo_p(base, TT, lo, hi)
        def better(sp, c):
            return blk[sp][c].get("net", 0) > out["baseline"][sp][c].get("net", 0)
        ok = (better("PICK_2021_25", "live") and blk["PICK_2021_25"]["live"].get("pf", 0) > out["baseline"]["PICK_2021_25"]["live"]["pf"]
              and p < 0.05 / 12 and better("CHECK1_2026H1", "live") and better("CHECK2_2026H2", "live")
              and better("PICK_2021_25", "meas") and better("CHECK1_2026H1", "meas") and better("CHECK2_2026H2", "meas"))
        rr[nm] = {"stats": blk, "pick_gain_usd_live": round(gain), "placebo_p": round(p, 4), "PASS": bool(ok),
                  "dir_ok": {sp: better(sp, "live") for sp in ("PICK_2021_25", "CHECK1_2026H1", "CHECK2_2026H2")}}
        if ok:
            rr[nm]["eval"] = evals(TT, TT25)
        print(nm, rr[nm]["dir_ok"], rr[nm]["pick_gain_usd_live"], rr[nm]["placebo_p"], "PASS" if ok else "")
    out["rules"] = rr
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print(json.dumps(out["baseline"]["12m"], indent=0))


if __name__ == "__main__":
    main()
