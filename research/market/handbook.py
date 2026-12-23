"""HOW NQ MOVES: measured handbook, 2021-10 .. 2026-12 (NQ futures 5m, back-adjusted; true prices for round numbers).

Every number is shown for two periods: A = 2021-10..2025-12, B = 2026 (Jan..Dec 22), with its sample size, and a fact is
marked HELD when it points the same way in both. Extends research/discretion/ATLAS.md (does not redo it).
RESEARCH ONLY: reads data/ and research/quant/events; writes research/market/handbook.json. No engine / live file touched.

    python -X utf8 research/market/handbook.py      (~1-2 min)
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from tools.quant import true_levels as TL  # noqa: E402

DATA = os.path.join(ROOT, "data")
OUT = os.path.join(HERE, "handbook.json")
TICK = 0.25
USD = 2.0                      # 1 MNQ = $2 / point
B0 = "2026-01-01"
SESS = [("asia", 18 * 60, 26 * 60), ("london", 26 * 60, 32 * 60), ("pre", 32 * 60, 33 * 60 + 30),
        ("ny_am", 33 * 60 + 30, 36 * 60), ("lunch", 36 * 60, 37 * 60 + 30), ("pm", 37 * 60 + 30, 40 * 60),
        ("post", 40 * 60, 41 * 60)]          # minutes from 00:00 of the PREVIOUS calendar day (18:00 = 1080)
RTH_BUCKETS = [f"{h:02d}:{m:02d}" for h in range(9, 16) for m in (0, 30)][1:]   # 09:30 .. 15:30


def per(day):
    return "B" if day >= B0 else "A"


# ------------------------------------------------------------------------------------------------------------ loading
def load():
    df = pd.read_csv(os.path.join(DATA, "NQ_5m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    df["mins"] = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    shifted = et + pd.Timedelta(hours=6)
    df["day"] = shifted.dt.strftime("%Y-%m-%d")
    df["dow"] = shifted.dt.dayofweek
    df = df[df["dow"] < 5].reset_index(drop=True)
    # globex minute: 18:00 prev day = 1080 .. 17:00 = 2460
    df["gm"] = np.where(df["mins"] >= 18 * 60, df["mins"], df["mins"] + 24 * 60)
    df["off"] = TL.offsets(df["time"].to_numpy(), "true")
    return df


def load_ctx():
    v = pd.read_csv(os.path.join(DATA, "VIX_1d.csv"))[["date", "close"]].rename(columns={"close": "vix"})
    g = pd.read_csv(os.path.join(DATA, "GEX_1d.csv"))[["date", "gex"]]
    e = pd.read_csv(os.path.join(ROOT, "research", "quant", "events", "calendar_verified.csv"))
    e = e[e["use"].astype(bool)]
    ev = defaultdict(set)
    for d, k in zip(e["date"], e["kind"]):
        if k in ("cpi", "nfp", "fomc", "ppi"):
            ev[d].add(k)
    return v.sort_values("date"), g.sort_values("date"), ev


def prior_pct(series_dates, series_vals, day, win=252):
    """Value of the last row strictly before `day` and its percentile in the trailing `win` rows."""
    i = np.searchsorted(series_dates, day) - 1
    if i < 20:
        return np.nan, np.nan, np.nan
    x = series_vals[max(0, i - win + 1): i + 1]
    prev = series_vals[i - 1] if i >= 1 else np.nan
    return series_vals[i], float((x < series_vals[i]).mean()), series_vals[i] - prev


def open_type(o, h, l, c, k3=3):
    hi, lo, op, cl = h.max(), l.min(), o[0], c[-1]
    R = hi - lo
    if R <= 0:
        return "OA", 0
    if op - lo <= 0.10 * R and cl >= lo + 0.75 * R:
        return "OD", 1
    if hi - op <= 0.10 * R and cl <= hi - 0.75 * R:
        return "OD", -1
    lo_e, hi_e = int(np.argmin(l)) < k3, int(np.argmax(h)) < k3
    if lo_e and op - lo > 0.10 * R and cl >= lo + 0.75 * R and cl > op:
        return "OTD", 1
    if hi_e and hi - op > 0.10 * R and cl <= hi - 0.75 * R and cl < op:
        return "OTD", -1
    if lo_e and op - l[:k3].min() >= 0.40 * R and cl > op:
        return "ORR", 1
    if hi_e and h[:k3].max() - op >= 0.40 * R and cl < op:
        return "ORR", -1
    return "OA", 0


def day_type(O, H, L, C, t_hi, t_lo, am_hi, am_lo, pm_hi, pm_lo):
    """trend / reversal / double / range / normal on the RTH session (times = minutes ET)."""
    R = H - L
    if R <= 0:
        return "normal"
    if C - O >= 0.6 * R and H - C <= 0.15 * R:
        return "trend"
    if O - C >= 0.6 * R and C - L <= 0.15 * R:
        return "trend"
    first_hi = t_hi < t_lo
    E1, t1 = (H, t_hi) if first_hi else (L, t_lo)
    if t1 < 12 * 60 and abs(E1 - O) >= 0.35 * R and abs(C - O) >= 0.25 * R and np.sign(C - O) == (-1 if first_hi else 1):
        return "reversal"
    ov = min(am_hi, pm_hi) - max(am_lo, pm_lo)
    if ov <= 0.10 * R:
        return "double"
    if abs(C - O) <= 0.25 * R and L + 0.25 * R <= C <= H - 0.25 * R:
        return "range"
    return "normal"


# ----------------------------------------------------------------------------------------------------------- per day
def build(df):
    vix, gex, ev = load_ctx()
    vd, vv = vix["date"].to_numpy(), vix["vix"].to_numpy(float)
    gd, gv = gex["date"].to_numpy(), gex["gex"].to_numpy(float)
    days, touches = [], []
    prev = None
    rth_rngs, full_rngs = [], []
    week_hist = {}
    for day, g in df.groupby("day", sort=True):
        gm = g["gm"].to_numpy()
        o, h, l, c = (g[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        vol = g["volume"].to_numpy(float)
        off = g["off"].to_numpy(float)
        rth = (gm >= 33 * 60 + 30) & (gm < 40 * 60)
        n_rth = int(rth.sum())
        full_ok = (gm.min() <= 18 * 60 + 15) and n_rth >= 76
        short = n_rth < 70 and n_rth > 0
        rec = dict(day=day, per=per(day), dow=int(g["dow"].iloc[0]), n_rth=n_rth, short=bool(short), full_ok=bool(full_ok))
        if n_rth == 0:
            continue
        ri = np.where(rth)[0]
        ro, rh, rl, rc, rv, rgm = o[ri], h[ri], l[ri], c[ri], vol[ri], gm[ri]
        O, H, L, C = ro[0], rh.max(), rl.min(), rc[-1]
        rec.update(O=O, H=H, L=L, C=C, R=H - L, true_open=O - off[ri[0]])
        rec["t_hi"] = int(rgm[int(np.argmax(rh))] - 1440)
        rec["t_lo"] = int(rgm[int(np.argmin(rl))] - 1440)
        rec["adr"] = float(np.mean(rth_rngs[-20:])) if len(rth_rngs) >= 20 else np.nan
        rec["fdr"] = float(np.mean(full_rngs[-20:])) if len(full_rngs) >= 20 else np.nan
        # full globex day
        FH, FL = h.max(), l.min()
        rec.update(FH=FH, FL=FL, FR=FH - FL)
        rec["ft_hi"] = int(gm[int(np.argmax(h))])
        rec["ft_lo"] = int(gm[int(np.argmin(l))])
        for name, a, b in SESS:
            m = (gm >= a) & (gm < b)
            if m.sum() >= 3:
                rec[f"s_{name}_r"] = h[m].max() - l[m].min()
                rec[f"s_{name}_h"] = h[m].max()
                rec[f"s_{name}_l"] = l[m].min()
            else:
                rec[f"s_{name}_r"] = np.nan
        # which session made the day's high / low
        for k, t in (("sess_hi", rec["ft_hi"]), ("sess_lo", rec["ft_lo"])):
            rec[k] = next((nm for nm, a, b in SESS if a <= t < b), "?")
        # first hour / 30 min
        k6, k12 = 6, 12
        rec["ib_h"], rec["ib_l"] = rh[:k12].max(), rl[:k12].min()
        rec["ib_r"] = rec["ib_h"] - rec["ib_l"]
        rec["r30"] = rh[:k6].max() - rl[:k6].min()
        rec["c1000"] = rc[k6 - 1]
        rec["c1030"] = rc[k12 - 1]
        ot, od = open_type(ro[:k6], rh[:k6], rl[:k6], rc[:k6])
        rec["ot"], rec["ot_dir"] = ot, od
        am = (rgm >= 1440 + 570) & (rgm < 1440 + 690)      # 09:30-11:30
        pm = (rgm >= 1440 + 780) & (rgm < 1440 + 960)      # 13:00-16:00
        am_hi, am_lo = (rh[am].max(), rl[am].min()) if am.any() else (H, L)
        pm_hi, pm_lo = (rh[pm].max(), rl[pm].min()) if pm.any() else (H, L)
        rec["type"] = day_type(O, H, L, C, rec["t_hi"], rec["t_lo"], am_hi, am_lo, pm_hi, pm_lo) if not short else "short"
        rec["dir"] = int(np.sign(C - O))
        # overnight (18:00 .. 09:30)
        on = gm < 33 * 60 + 30
        rec["onh"], rec["onl"] = (h[on].max(), l[on].min()) if on.sum() >= 10 else (np.nan, np.nan)
        rec["on_r"] = rec["onh"] - rec["onl"]
        rec["lonh"], rec["lonl"] = rec.get("s_london_h", np.nan), rec.get("s_london_l", np.nan)
        rec["asih"], rec["asil"] = rec.get("s_asia_h", np.nan), rec.get("s_asia_l", np.nan)
        # prior day
        if prev is not None:
            rec.update(pdh=prev["H"], pdl=prev["L"], pdc=prev["C"], ptype=prev["type"])
            rec["gap"] = (O - prev["C"]) / rec["adr"] if np.isfinite(rec["adr"]) else np.nan
        else:
            rec.update(pdh=np.nan, pdl=np.nan, pdc=np.nan, ptype="?", gap=np.nan)
        # prior week
        wk = pd.Timestamp(day).isocalendar()
        wkey = (wk[0], wk[1])
        pw = [v for k, v in week_hist.items() if k < wkey]
        if pw:
            last = pw[-1]
            rec["pwh"], rec["pwl"] = last
        else:
            rec["pwh"] = rec["pwl"] = np.nan
        # context D-1
        rec["vix"], rec["vix_pct"], rec["vix_chg"] = prior_pct(vd, vv, day)
        rec["gex"], rec["gex_pct"], _ = prior_pct(gd, gv, day)
        evs = ev.get(day, set())
        rec["event"] = ",".join(sorted(evs)) if evs else ""
        rec["ev_major"] = bool(evs & {"cpi", "nfp", "fomc"})
        # VWAP (RTH)
        tp = (rh + rl + rc) / 3
        cv = np.cumsum(rv)
        vw = np.where(cv > 0, np.cumsum(tp * rv) / np.maximum(cv, 1e-9), tp)
        # ---- level touches (RTH, first touch) ----
        if np.isfinite(rec["adr"]) and not short and full_ok:
            touches.extend(level_touches(rec, ro, rh, rl, rc, rgm - 1440, vw, off[ri]))
        days.append(rec)
        if n_rth >= 70:
            rth_rngs.append(H - L)
            full_rngs.append(FH - FL)
        prev = rec
        cur = week_hist.get(wkey)
        week_hist[wkey] = (H, L) if cur is None else (max(cur[0], H), min(cur[1], L))
    return pd.DataFrame(days), pd.DataFrame(touches)


LEVELS_HI = ["pdh", "onh", "lonh", "asih", "pwh", "r100_up", "ibh"]
LEVELS_LO = ["pdl", "onl", "lonl", "asil", "pwl", "r100_dn", "ibl"]


def level_touches(rec, o, h, l, c, mins, vw, off):
    adr = rec["adr"]
    X = 0.25 * adr
    out = []
    true_open = rec["true_open"]
    r_up = np.ceil((true_open + 1e-9) / 100) * 100 + off[0]     # adjusted price of the next round 100 above the open
    r_dn = np.floor((true_open - 1e-9) / 100) * 100 + off[0]
    lv = {"pdh": rec["pdh"], "onh": rec["onh"], "lonh": rec["lonh"], "asih": rec["asih"], "pwh": rec["pwh"],
          "r100_up": r_up, "pdl": rec["pdl"], "onl": rec["onl"], "lonl": rec["lonl"], "asil": rec["asil"],
          "pwl": rec["pwl"], "r100_dn": r_dn, "ibh": rec["ib_h"], "ibl": rec["ib_l"], "pdc": rec["pdc"]}
    O = o[0]
    n = len(h)
    run_hi = np.maximum.accumulate(h)
    run_lo = np.minimum.accumulate(l)
    for name, L in lv.items():
        if not np.isfinite(L):
            continue
        if name in ("ibh", "ibl"):
            s0 = 12
        else:
            s0 = 0
        if name == "pdc":
            side = 1 if O < L else -1
        else:
            side = 1 if name in LEVELS_HI else -1
        if s0 == 0 and side * (O - L) >= 0:        # opened at / beyond the level: no touch from inside
            continue
        if s0 > 0 and side * (c[s0 - 1] - L) >= 0:
            continue
        hit = np.where(h[s0:] >= L)[0] if side == 1 else np.where(l[s0:] <= L)[0]
        if not len(hit):
            out.append(dict(day=rec["day"], per=rec["per"], level=name, touched=0))
            continue
        i = s0 + int(hit[0])
        ext = h[i] if side == 1 else l[i]
        pen = side * (ext - L)
        sweep = side * (c[i] - L) < 0                  # wick beyond, close back inside
        # race from the level: X back inside vs X beyond (touch bar included; both in the touch bar -> ambiguous)
        rev_lvl, go_lvl = L - side * X, L + side * X
        res = "none"
        for j in range(i, n):
            go = (h[j] >= go_lvl) if side == 1 else (l[j] <= go_lvl)
            rv = (l[j] <= rev_lvl) if side == 1 else (h[j] >= rev_lvl)
            if go and rv:
                res = "amb"
                break
            if go:
                res = "go"
                break
            if rv:
                res = "rev"
                break
        # fair race from the touch-bar CLOSE: X toward the inside vs X beyond, next bars only
        e0 = c[i]
        res_c = "none"
        for j in range(i + 1, n):
            go = (h[j] >= e0 + side * X) if side == 1 else (l[j] <= e0 + side * X)
            rv = (l[j] <= e0 - side * X) if side == 1 else (h[j] >= e0 - side * X)
            if go and rv:
                res_c = "amb"
                break
            if go:
                res_c = "go"
                break
            if rv:
                res_c = "rev"
                break
        # reaction sizes in the next 60 min (12 bars) after the touch bar
        j1 = min(n, i + 13)
        back = side * (L - (l[i:j1].min() if side == 1 else h[i:j1].max()))
        fwd = side * ((h[i:j1].max() if side == 1 else l[i:j1].min()) - L)
        # LIT-style R test on sweep bars: entry close, stop 1 tick beyond the bar extreme
        lit = {}
        if sweep:
            entry = c[i]
            stop = ext + side * TICK
            Rp = abs(stop - entry)
            if Rp >= 2:
                for k in (1, 2, 3):
                    tgt = entry - side * k * Rp
                    win = 0
                    for j in range(i + 1, n):
                        hs = (h[j] >= stop) if side == 1 else (l[j] <= stop)
                        ht = (l[j] <= tgt) if side == 1 else (h[j] >= tgt)
                        if hs:
                            break
                        if ht:
                            win = 1
                            break
                    lit[f"w{k}"] = win
                lit["Rp"] = Rp
        # context at the touch
        rng_so_far = run_hi[i] - run_lo[i]
        px_vs_open = np.sign(c[i - 1] - O) if i > 0 else 0
        opp_taken = False
        opp = {"pdh": "pdl", "pdl": "pdh", "onh": "onl", "onl": "onh", "lonh": "lonl", "lonl": "lonh",
               "asih": "asil", "asil": "asih", "pwh": "pwl", "pwl": "pwh"}.get(name)
        if opp and np.isfinite(lv[opp]) and i > 0:
            opp_taken = bool(run_lo[i - 1] <= lv[opp]) if side == 1 else bool(run_hi[i - 1] >= lv[opp])
        out.append(dict(day=rec["day"], per=rec["per"], level=name, touched=1, side=side, t=int(mins[i]),
                        pen=pen, pen_adr=pen / adr, sweep=bool(sweep), res=res, res_c=res_c, back_adr=back / adr, fwd_adr=fwd / adr,
                        back_pts=back, fwd_pts=fwd, used=rng_so_far / adr, with_move=int(px_vs_open == side),
                        ot=rec["ot"], ot_dir=rec["ot_dir"], drive_with=int(rec["ot"] == "OD" and rec["ot_dir"] == side),
                        drive_against=int(rec["ot"] == "OD" and rec["ot_dir"] == -side), opp_taken=opp_taken,
                        vix_pct=rec["vix_pct"], gap=rec["gap"], adr=adr, ev=rec["ev_major"], **lit))
    return out


# ------------------------------------------------------------------------------------------------------------ helpers
def r(x, k=3):
    try:
        return None if x is None or not np.isfinite(x) else round(float(x), k)
    except TypeError:
        return x


def rate(s):
    s = pd.Series(s).dropna()
    return (r(s.mean()), int(len(s)))


def med(s):
    s = pd.Series(s).dropna()
    return (r(s.median()), int(len(s)))


def both(D, fn):
    A, B = D[D.per == "A"], D[D.per == "B"]
    a, b = fn(A), fn(B)
    return {"A": a[0], "nA": a[1], "B": b[0], "nB": b[1]}


def held_vs_base(f, base, minpp=0.05, nmin=15):
    """Same-direction deviation from the base rate in both periods, at least minpp each, n >= nmin."""
    try:
        dA, dB = f["A"] - base["A"], f["B"] - base["B"]
    except TypeError:
        return False
    if f["nA"] < nmin or f["nB"] < nmin:
        return False
    return bool(np.sign(dA) == np.sign(dB) and abs(dA) >= minpp and abs(dB) >= minpp)


def held_close(f, tol):
    try:
        return bool(abs(f["A"] - f["B"]) <= tol)
    except TypeError:
        return False


def hm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


# ----------------------------------------------------------------------------------------------------------- sections
def sec_sessions(D):
    F = D[(~D.short) & D.full_ok & (D.FR > 0)].copy()
    out = {"n_days": both(F, lambda x: (len(x), len(x)))}
    shares = {}
    for nm, a, b in SESS:
        F[f"sh_{nm}"] = F[f"s_{nm}_r"] / F["FR"]
        shares[nm] = both(F, lambda x, k=f"sh_{nm}": med(x[k]))
        shares[nm]["pts"] = both(F, lambda x, k=f"s_{nm}_r": med(x[k]))
    out["range_share_median"] = shares
    out["full_range_pts"] = both(F, lambda x: med(x["FR"]))
    out["rth_range_pts"] = both(F, lambda x: med(x["R"]))
    out["rth_share_of_full"] = both(F, lambda x: med(x["R"] / x["FR"]))
    hi = {}
    for nm, a, b in SESS:
        hi[nm] = {"high": both(F, lambda x, k=nm: rate(x["sess_hi"] == k)),
                  "low": both(F, lambda x, k=nm: rate(x["sess_lo"] == k))}
    out["session_holds_day_extreme"] = hi
    ps = F[(F.day >= B0) & (F.day <= "2026-10-16")]      # before the PC/MNQ data seam
    out["asia_2026_before_seam"] = {"n": int(len(ps)), "high": r((ps.sess_hi == "asia").mean()), "low": r((ps.sess_lo == "asia").mean()),
                                    "on_vs_rth": r((ps.on_r / ps.R).median())}
    # RTH high / low by 30-min bucket
    bk = {}
    for b in RTH_BUCKETS:
        m0 = int(b[:2]) * 60 + int(b[3:])
        bk[b] = {"high": both(F, lambda x, m=m0: rate((x.t_hi >= m) & (x.t_hi < m + 30))),
                 "low": both(F, lambda x, m=m0: rate((x.t_lo >= m) & (x.t_lo < m + 30)))}
    out["rth_extreme_by_30min"] = bk
    # full-day extreme by hour (ET)
    hr = {}
    for H0 in list(range(18, 24)) + list(range(0, 17)):
        g0 = H0 * 60 if H0 >= 18 else H0 * 60 + 1440
        hr[f"{H0:02d}"] = {"high": both(F, lambda x, g=g0: rate((x.ft_hi >= g) & (x.ft_hi < g + 60))),
                           "low": both(F, lambda x, g=g0: rate((x.ft_lo >= g) & (x.ft_lo < g + 60)))}
    out["full_extreme_by_hour"] = hr
    # first hour vs rest
    F["ib_share"] = F.ib_r / F.R
    F["ib_holds_one"] = ((F.t_hi < 630) | (F.t_lo < 630)).astype(float)
    F["ib_holds_both"] = ((F.t_hi < 630) & (F.t_lo < 630)).astype(float)
    F["rest_same"] = (np.sign(F.C - F.c1030) == np.sign(F.c1030 - F.O)).astype(float)
    F["fh_move_share"] = (F.c1030 - F.O).abs() / F.R
    
    out["first_hour"] = {"ib_share_of_rth_range": both(F, lambda x: med(x["ib_share"])),
                         "ib_holds_high_or_low": both(F, lambda x: rate(x["ib_holds_one"])),
                         "ib_holds_both": both(F, lambda x: rate(x["ib_holds_both"])),
                         "rest_of_day_same_direction_as_first_hour": both(F, lambda x: rate(x["rest_same"])),
                         "first30_holds_high_or_low": both(F, lambda x: rate(((x.t_hi < 600) | (x.t_lo < 600)).astype(float))),
                         "last_hour_holds_high_or_low": both(F, lambda x: rate(((x.t_hi >= 900) | (x.t_lo >= 900)).astype(float)))}
    # overnight range taken: RTH breaks ON high / low
    F["on_both"] = ((F.H > F.onh) & (F.L < F.onl)).astype(float)
    F["on_none"] = ((F.H <= F.onh) & (F.L >= F.onl)).astype(float)
    out["overnight_vs_rth"] = {"rth_takes_both_on_sides": both(F, lambda x: rate(x.on_both)),
                               "rth_stays_inside_on": both(F, lambda x: rate(x.on_none)),
                               "on_range_vs_rth_range": both(F, lambda x: med(x.on_r / x.R))}
    return out


def sec_daytypes(D):
    F = D[(~D.short) & D.full_ok & np.isfinite(D.adr)].copy()
    types = ["trend", "reversal", "double", "range", "normal"]
    base = {t: both(F, lambda x, t=t: rate(x.type == t)) for t in types}
    sizes = {t: both(F, lambda x, t=t: med(x[x.type == t].R / x[x.type == t].adr)) for t in types}
    # predictors known before 10:00
    F["on_t"] = pd.cut(F.on_r / F.adr, [-1, 0.45, 0.75, 99], labels=["small ON (<0.45 ADR)", "mid ON", "big ON (>0.75 ADR)"])
    F["gap_t"] = pd.cut(F.gap, [-99, -0.25, -0.08, 0.08, 0.25, 99],
                        labels=["gap down big (<-0.25 ADR)", "gap down", "flat open (+/-0.08 ADR)", "gap up", "gap up big (>0.25 ADR)"])
    F["vix_t"] = pd.cut(F.vix_pct, [-1, 1 / 3, 2 / 3, 2], labels=["VIX low (bottom third of 1y)", "VIX mid", "VIX high (top third)"])
    F["gex_t"] = pd.cut(F.gex_pct, [-1, 1 / 3, 2 / 3, 2], labels=["GEX low (bottom third of 1y)", "GEX mid", "GEX high (top third)"])
    F["ev_t"] = np.where(F.ev_major, "CPI/NFP/FOMC day", "no major event")
    F["pt_t"] = "prior day " + F.ptype.astype(str)
    F["ot_t"] = "open type " + F.ot.astype(str)
    F["r30_t"] = pd.cut(F.r30 / F.adr, [-1, 0.25, 0.4, 99], labels=["first 30 min small (<0.25 ADR)", "first 30 mid", "first 30 big (>0.40 ADR)"])
    F["loc_t"] = np.select([F.O > F.pdh, F.O < F.pdl], ["open above PDH", "open below PDL"], "open inside prior range")
    F["dow_t"] = F.dow.map({0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri"})
    preds = {}
    for col in ["on_t", "gap_t", "vix_t", "gex_t", "ev_t", "pt_t", "ot_t", "r30_t", "loc_t", "dow_t"]:
        for val in [v for v in pd.Series(F[col]).dropna().unique()]:
            sub = F[F[col] == val]
            row = {"n": both(sub, lambda x: (len(x), len(x)))}
            for t in types:
                f = both(sub, lambda x, t=t: rate(x.type == t))
                f["held"] = held_vs_base(f, base[t])
                row[t] = f
            sz = both(sub, lambda x: med(x.R / x.adr))
            szb = both(F, lambda x: med(x.R / x.adr))
            sz["held"] = held_vs_base(sz, szb, minpp=0.06)
            row["rth_range_adr"] = sz
            preds[f"{col}|{val}"] = row
    # combined: open-drive + big first 30 -> trend
    combo = {}
    m1 = (F.ot == "OD")
    m2 = (F.ot == "OD") & (F.on_r / F.adr < 0.75)
    m3 = (F.ot == "OA") & (F.r30 / F.adr < 0.25)
    m4 = (F.ot == "OA") & (F.vix_pct < 1 / 3) & (~F.ev_major)
    for k, m in (("open-drive", m1), ("open-drive + ON not big", m2), ("open-auction + small first 30", m3),
                 ("open-auction + low VIX + no event", m4)):
        sub = F[m]
        combo[k] = {t: both(sub, lambda x, t=t: rate(x.type == t)) for t in types}
        for t in types:
            combo[k][t]["held"] = held_vs_base(combo[k][t], base[t])
        combo[k]["n"] = both(sub, lambda x: (len(x), len(x)))
        combo[k]["rth_range_adr"] = both(sub, lambda x: med(x.R / x.adr))
    # transition matrix prior type -> today
    trans = {}
    for pt in types:
        sub = F[F.ptype == pt]
        trans[pt] = {t: both(sub, lambda x, t=t: rate(x.type == t)) for t in types}
    return {"definitions": {
        "trend": "|close-open| >= 60% of the RTH range and the close within 15% of the extreme in that direction",
        "reversal": "first extreme (high or low) made before 12:00, >= 35% of the range from the open, and the close >= 25% of the range on the OTHER side of the open",
        "double": "09:30-11:30 range and 13:00-16:00 range overlap by <= 10% of the day's range (two separate areas), not trend / reversal",
        "range": "|close-open| <= 25% of the range and the close in the middle half of the range",
        "normal": "everything else"},
        "base_rate": base, "rth_range_adr_by_type": sizes, "predictors_before_10": preds, "combos": combo,
        "transition_prior_to_today": trans}


COST_USD = 3.5     # 1 MNQ round trip: ~$1.50 fees + ~1 pt slippage


def lit_stats(sub):
    """2R win rate, gross and net expectancy in R for the sweep-close entry (stop 1 tick beyond the bar)."""
    q = sub[sub.w2.notna()] if "w2" in sub else sub.iloc[:0]
    out = {"lit_2R_win": both(q, lambda x: rate(x.w2))}
    out["ev2R_gross"] = both(q, lambda x: (r((3 * x.w2 - 1).mean()), len(x)) if len(x) else (None, 0))
    out["ev2R_net"] = both(q, lambda x: (r((3 * x.w2 - 1 - COST_USD / (x.Rp * USD)).mean()), len(x)) if len(x) else (None, 0))
    fq = sub[sub.res_c.isin(["rev", "go"])]
    out["fair_rev"] = both(fq, lambda x: rate(x.res_c == "rev"))
    return out


def sec_levels(T, D):
    out = {}
    T = T.copy()
    T["sweep"] = T["sweep"].fillna(False).astype(bool)
    levels = ["pdh", "pdl", "pdc", "onh", "onl", "lonh", "lonl", "asih", "asil", "pwh", "pwl", "r100_up", "r100_dn", "ibh", "ibl"]
    t1 = T[T.touched == 1]
    base_rev = both(t1[t1.res.isin(["rev", "go"])], lambda x: rate(x.res == "rev"))
    out["all_levels_reverse_rate"] = base_rev
    tab = {}
    for lv in levels:
        a = T[T.level == lv]
        b = a[a.touched == 1]
        rg = b[b.res.isin(["rev", "go"])]
        row = {"touched": both(a, lambda x: rate(x.touched)),
               "reverse_first_0.25adr": both(rg, lambda x: rate(x.res == "rev")),
               "sweep_bar_share": both(b, lambda x: rate(x.sweep.astype(float))),
               "back_60m_adr_med": both(b, lambda x: med(x.back_adr)),
               "fwd_60m_adr_med": both(b, lambda x: med(x.fwd_adr)),
               "back_60m_pts_med": both(b, lambda x: med(x.back_pts)),
               "fwd_60m_pts_med": both(b, lambda x: med(x.fwd_pts))}
        sw = rg[rg.sweep]
        br = rg[~rg.sweep]
        row["sweep_then_reverse"] = both(sw, lambda x: rate(x.res == "rev"))
        row["break_close_then_go"] = both(br, lambda x: rate(x.res == "go"))
        bf = b[b.res_c.isin(["rev", "go"])]
        row["fair_sweep_then_reverse"] = both(bf[bf.sweep], lambda x: rate(x.res_c == "rev"))
        row["fair_break_then_go"] = both(bf[~bf.sweep], lambda x: rate(x.res_c == "go"))
        row["lit_2R_win"] = both(b[b.sweep & b.w2.notna()] if "w2" in b else b.iloc[:0], lambda x: rate(x.w2))
        tab[lv] = row
    out["by_level"] = tab
    # sweep vs break, all levels
    rg = t1[t1.res.isin(["rev", "go"])].copy()
    out["sweep_bar_then_reverse"] = both(rg[rg.sweep], lambda x: rate(x.res == "rev"))
    out["close_beyond_then_go"] = both(rg[~rg.sweep], lambda x: rate(x.res == "go"))
    fr = t1[t1.res_c.isin(["rev", "go"])]
    out["fair_sweep_then_reverse"] = both(fr[fr.sweep], lambda x: rate(x.res_c == "rev"))
    out["fair_close_beyond_then_go"] = both(fr[~fr.sweep], lambda x: rate(x.res_c == "go"))
    out["fair_note"] = ("'reverse_first' races 0.25 ADR from the LEVEL, so a bar that already closed back inside starts with a head "
                        "start. 'fair_*' races 0.25 ADR each way from the bar's CLOSE (coin flip = 50%).")
    # LIT question: when does a sweep reverse? (sweep bars, external liquidity levels only)
    ext = ["pdh", "pdl", "onh", "onl", "lonh", "lonl", "asih", "asil", "pwh", "pwl"]
    S = rg[rg.sweep & rg.level.isin(ext)].copy()
    base = both(S, lambda x: rate(x.res == "rev"))
    SF = S[S.res_c.isin(["rev", "go"])]
    fair_base = both(SF, lambda x: rate(x.res_c == "rev"))
    S["tb"] = pd.cut(S.t, [0, 630, 720, 840, 999], labels=["09:30-10:30", "10:30-12:00", "12:00-14:00", "14:00-16:00"])
    S["used_t"] = pd.cut(S.used, [-1, 0.5, 0.8, 1.1, 99], labels=["<0.5 ADR used", "0.5-0.8 ADR used", "0.8-1.1 ADR used", ">1.1 ADR used"])
    S["pen_t"] = pd.cut(S.pen_adr, [-1, 0.02, 0.05, 0.1, 99], labels=["poke <0.02 ADR", "poke 0.02-0.05 ADR", "poke 0.05-0.10 ADR", "poke >0.10 ADR"])
    S["vix_t"] = pd.cut(S.vix_pct, [-1, 1 / 3, 2 / 3, 2], labels=["VIX low", "VIX mid", "VIX high"])
    S["ctx"] = np.select([S.drive_with == 1, S.drive_against == 1], ["open-drive TOWARD the level", "open-drive AWAY from the level"], "no open-drive")
    S["mv"] = np.where(S.with_move == 1, "level on the side price is moving (with the day)", "level against the day's move")
    S["opp"] = np.where(S.opp_taken, "other side already taken", "other side not taken")
    S["kind"] = S.level.map(lambda v: {"pdh": "prior day", "pdl": "prior day", "onh": "overnight", "onl": "overnight",
                                       "lonh": "London", "lonl": "London", "asih": "Asia", "asil": "Asia",
                                       "pwh": "prior week", "pwl": "prior week"}[v])
    S["ev_t"] = np.where(S.ev, "event day", "normal day")
    cond = {}
    for col in ["tb", "used_t", "pen_t", "vix_t", "ctx", "mv", "opp", "kind", "ev_t"]:
        for val in [v for v in pd.Series(S[col]).dropna().unique()]:
            sub = S[S[col] == val]
            f = both(sub, lambda x: rate(x.res == "rev"))
            f.update(lit_stats(sub))
            f["held"] = held_vs_base(f["fair_rev"], fair_base)
            cond[f"{col}|{val}"] = f
    # best combo search over 2 conditions, judged on A, shown on B
    combos = []
    cols = ["tb", "used_t", "ctx", "mv", "opp", "kind", "vix_t", "pen_t"]
    for i, c1 in enumerate(cols):
        for c2 in cols[i + 1:]:
            for (v1, v2), sub in S.groupby([c1, c2], observed=True):
                fq = sub[sub.res_c.isin(["rev", "go"])]
                f = both(fq, lambda x: rate(x.res_c == "rev"))
                if f["nA"] >= 40 and f["nB"] >= 12:
                    f["cond"] = f"{v1} & {v2}"
                    f["held"] = held_vs_base(f, fair_base, minpp=0.08, nmin=12)
                    f.update({k: v for k, v in lit_stats(sub).items() if k != "fair_rev"})
                    combos.append(f)
    combos.sort(key=lambda f: -(f["A"] or 0))
    lit = {}
    if "w2" in S:
        for k in (1, 2, 3):
            lit[f"win_{k}R"] = both(S[S[f"w{k}"].notna()], lambda x, k=k: rate(x[f"w{k}"]))
        lit["stop_pts_med"] = both(S[S.Rp.notna()], lambda x: med(x.Rp))
    lit["ev"] = lit_stats(S)
    out["lit_sweeps"] = {"definition": "5-min bar trades beyond an external level (prior day / overnight / London / Asia / prior week H-L) "
                                       "for the first time in RTH and CLOSES back inside. 'Reverse' = price then moves 0.25 ADR back "
                                       "inside before it moves 0.25 ADR beyond the level.",
                         "base": base, "fair_base": fair_base, "by_condition": cond, "top_two_condition_combos_by_A": combos[:12],
                         "bottom_two_condition_combos_by_A": combos[-6:],
                         "R_test_entry_at_sweep_close_stop_1tick_beyond": lit}
    # reaction table in $ at today's ADR
    return out


def sec_vol(D):
    F = D[np.isfinite(D.adr)].copy()
    F["rpct"] = F.R / F.O * 100
    F["fpct"] = F.FR / F.O * 100
    F["radr"] = F.R / F.adr
    out = {}
    Fn = F[~F.short]
    dows = {}
    for d, nm in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri"]):
        s = Fn[Fn.dow == d]
        dows[nm] = {"rth_range_adr": both(s, lambda x: med(x.radr)), "rth_range_pct": both(s, lambda x: med(x.rpct))}
    out["by_weekday"] = dows
    out["all_days_rth_adr"] = both(Fn, lambda x: med(x.radr))
    mons = {}
    for m in range(1, 13):
        s = Fn[pd.to_datetime(Fn.day).dt.month == m]
        mons[f"{m:02d}"] = {"rth_range_adr": both(s, lambda x: med(x.radr)), "rth_range_pct": both(s, lambda x: med(x.rpct))}
    out["by_month"] = mons
    evs = {}
    for k in ("cpi", "nfp", "fomc", "ppi"):
        s = Fn[Fn.event.str.contains(k)]
        evs[k] = {"rth_range_adr": both(s, lambda x: med(x.radr)), "full_range_adr": both(s, lambda x: med(x.FR / x.fdr))}
    s = Fn[Fn.event == ""]
    evs["none"] = {"rth_range_adr": both(s, lambda x: med(x.radr)), "full_range_adr": both(s, lambda x: med(x.FR / x.fdr))}
    out["by_event"] = evs
    # holidays: Dec 23-31 every year, thanksgiving week, July 4 week
    dts = pd.to_datetime(F.day)
    F["xmas"] = (dts.dt.month == 12) & (dts.dt.day >= 23)
    F["dec_1_22"] = (dts.dt.month == 12) & (dts.dt.day < 23)
    F["early_jan"] = (dts.dt.month == 1) & (dts.dt.day <= 5)
    out["dec23_31_vs_adr"] = both(F[F.xmas & ~F.short], lambda x: med(x.radr))
    out["dec1_22_vs_adr"] = both(F[F.dec_1_22], lambda x: med(x.radr))
    out["jan1_5_vs_adr"] = both(F[F.early_jan], lambda x: med(x.radr))
    rows = []
    for _, x in F[F.xmas].iterrows():
        rows.append(dict(day=x.day, dow=["Mon", "Tue", "Wed", "Thu", "Fri"][x.dow], short=bool(x.short), rth_pts=r(x.R, 2),
                         rth_vs_adr=r(x.radr, 2), full_pts=r(x.FR, 2), full_vs_avg=r(x.FR / x.fdr, 2), type=x.type,
                         dir=int(x.dir), adr=r(x.adr, 1), ret_pct=r((x.C - x.O) / x.O * 100, 2)))
    out["dec23_31_every_day"] = rows
    # holiday-week direction (santa): Dec 23 RTH open -> last RTH close of the year
    yr = {}
    for y in sorted(set(dts.dt.year)):
        s = F[(dts.dt.year == y) & F.xmas]
        if len(s) >= 3:
            yr[str(y)] = {"days": int(len(s)), "first": s.day.iloc[0], "last": s.day.iloc[-1],
                          "net_pct": r((s.C.iloc[-1] - s.O.iloc[0]) / s.O.iloc[0] * 100, 2),
                          "med_rth_vs_adr": r(s.radr.median(), 2), "up_days": int((s.dir > 0).sum())}
    out["dec23_31_by_year"] = yr
    # thanksgiving week & july 4 week
    def tg(d):
        nov = pd.Timestamp(year=d.year, month=11, day=1)
        thu = nov + pd.Timedelta(days=(3 - nov.dayofweek) % 7 + 21)
        return (d >= thu - pd.Timedelta(days=3)) & (d <= thu + pd.Timedelta(days=1))
    F["tgw"] = [tg(d) for d in dts]
    out["thanksgiving_week_vs_adr"] = both(F[F.tgw & ~F.short], lambda x: med(x.radr))
    F["jul4"] = (dts.dt.month == 7) & (dts.dt.day <= 7)
    out["july1_7_vs_adr"] = both(F[F.jul4 & ~F.short], lambda x: med(x.radr))
    # ADR level by year (pts and $)
    yrs = {}
    for y in sorted(set(dts.dt.year)):
        s = Fn[dts[~F.short].dt.year == y] if False else Fn[pd.to_datetime(Fn.day).dt.year == y]
        yrs[str(y)] = {"rth_range_pts_med": r(s.R.median(), 1), "rth_range_usd_1mnq": r(s.R.median() * USD, 0),
                       "full_range_pts_med": r(s.FR.median(), 1), "rth_range_pct_med": r(s.rpct.median(), 2), "n": int(len(s))}
    out["by_year"] = yrs
    # VIX level -> today's range
    vx = {}
    for lo, hi in ((0, 15), (15, 20), (20, 25), (25, 35), (35, 99)):
        s = Fn[(Fn.vix >= lo) & (Fn.vix < hi)]
        vx[f"VIX {lo}-{hi}"] = {"rth_range_pct": both(s, lambda x: med(x.rpct)), "rth_range_adr": both(s, lambda x: med(x.radr))}
    out["by_vix_prior_close"] = vx
    # day after a big day
    F["prev_radr"] = F.radr.shift(1)
    out["day_after_big_day(>1.5 ADR)"] = both(Fn[F.loc[Fn.index, "prev_radr"] > 1.5], lambda x: med(x.radr))
    out["day_after_small_day(<0.6 ADR)"] = both(Fn[F.loc[Fn.index, "prev_radr"] < 0.6], lambda x: med(x.radr))
    return out


def main():
    df = load()
    D, T = build(df)
    res = {"meta": {"built": pd.Timestamp.now(tz="America/New_York").strftime("%Y-%m-%d %H:%M ET"),
                    "data": "data/NQ_5m.csv (TradingView NQ1! to 2026-10-16, then the PC's MNQ chart; back-adjusted, true prices for round numbers via data/NQ_rolls.json)",
                    "A": f"{D.day.min()} .. 2025-12-31", "B": f"2026-01-01 .. {D.day.max()}",
                    "days": {"A": int((D.per == 'A').sum()), "B": int((D.per == 'B').sum())},
                    "usd_per_point_1mnq": USD,
                    "held_rule": "a condition HELD when it moves the rate the same way vs the base in both periods by >= 5 points (n >= 15 each)",
                    "adr_now_pts": r(D.adr.iloc[-1], 1)}}
    res["sessions"] = sec_sessions(D)
    res["day_types"] = sec_daytypes(D)
    res["levels"] = sec_levels(T, D)
    res["volatility"] = sec_vol(D)
    D.to_csv(os.path.join(HERE, "days.csv"), index=False)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print("wrote", OUT, "days", len(D), "touches", len(T))


if __name__ == "__main__":
    main()
