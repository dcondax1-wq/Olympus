"""NQ MARKET ATLAS: descriptive facts a discretionary NQ trader reads, kept only if stable in LEARN and CHECK.
Rules: research/discretion/PREREG.md (committed before any number). PAPER RESEARCH ONLY: no bot, engine or live file is touched.

    python -X utf8 research/discretion/atlas.py          -> research/discretion/facts.json + size_model.json (a few minutes)
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (ROOT, os.path.join(ROOT, "research", "structure")):
    if p not in sys.path:
        sys.path.insert(0, p)
import bars as BR  # noqa: E402
from tools.quant import true_levels as TL  # noqa: E402

DATA = os.path.join(ROOT, "data")
OUT = os.path.join(HERE, "facts.json")
MODEL_OUT = os.path.join(HERE, "size_model.json")
LEARN = ("2021-10-18", "2024-12-31")
CHECK = ("2025-01-01", "2099-12-31")
E_LEARN = ("2025-04-14", "2025-12-31")
E_CHECK = ("2026-01-01", "2099-12-31")
RTH0, RTH1 = 570, 960              # 09:30 .. 15:55 bar opens
BUCKETS = ["09:30", "10:00", "10:30", "11:00", "11:30", "12:00", "12:30", "13:00", "13:30", "14:00", "14:30", "15:00", "15:30"]
LEVELS = ["pdh", "pdl", "pdc", "onh", "onl", "rth_open", "vwap", "ibh", "ibl", "week_open", "pwh", "pwl", "r100_up", "r100_dn"]


# --------------------------------------------------------------------------------------------------------------- inputs
def period(day: str, split=(LEARN, CHECK)) -> str | None:
    if split[0][0] <= day <= split[0][1]:
        return "L"
    if split[1][0] <= day <= split[1][1]:
        return "C"
    return None


def load_vol() -> pd.DataFrame:
    v = pd.read_csv(os.path.join(DATA, "VIX_1d.csv"))[["date", "close"]].rename(columns={"close": "vix"})
    n = pd.read_csv(os.path.join(DATA, "VXN_1d.csv"))[["date", "close"]].rename(columns={"close": "vxn"})
    c = pd.read_csv(os.path.join(DATA, "CBOE_vol_1d.csv"))[["date", "vix9d", "vix3m", "vix1d"]]
    d = v.merge(n, on="date", how="left").merge(c, on="date", how="left").sort_values("date").reset_index(drop=True)
    x = d["vix"].to_numpy(float)
    reg_lo, reg_hi = np.full(len(d), np.nan), np.full(len(d), np.nan)
    for i in range(len(d)):                      # terciles of the 252 closes BEFORE close i (needs >= 120)
        w = x[max(0, i - 252):i]
        if len(w) >= 120:
            reg_lo[i], reg_hi[i] = np.quantile(w, [1 / 3, 2 / 3])
    d["t_lo"], d["t_hi"] = reg_lo, reg_hi
    return d


def load_events() -> dict:
    e = pd.read_csv(os.path.join(ROOT, "research", "quant", "events", "calendar_verified.csv"))
    e = e[e["use"].astype(bool)]
    out: dict = {}
    for k in ("cpi", "nfp", "fomc", "ppi"):
        out[k] = set(e.loc[e["kind"] == k, "date"])
    return out


# ------------------------------------------------------------------------------------------------------ level behaviour
def interact(o, h, l, c, s, L, adr):
    """First touch of level L from bar s; hold / reject at 15 and 30 min; 60-min follow-through (ADR units)."""
    r = dict(touch=0.0, hold15=np.nan, rej15=np.nan, hold30=np.nan, rej30=np.nan, ft_hold=np.nan, ft_rej=np.nan,
             ft_hold_pts=np.nan, ft_rej_pts=np.nan)
    if L is None or not np.isfinite(L) or s >= len(h):
        return None
    hit = np.nonzero((l[s:] <= L) & (h[s:] >= L))[0]
    if not len(hit):
        return r
    i = s + int(hit[0])
    r["touch"] = 1.0
    d = np.sign(L - o[i])
    if d == 0:
        return r
    for H, k in ((3, "15"), (6, "30")):
        seg = c[i:i + H]
        if len(seg) < H:
            continue
        r["hold" + k] = float(np.all(d * (seg - L) > 0))
        r["rej" + k] = float(d * (seg[-1] - L) < 0)
    w = slice(i + 6, i + 18)
    if len(h[w]) >= 6:
        if r["hold30"] == 1.0:
            m = (h[w].max() - L) if d > 0 else (L - l[w].min())
            r["ft_hold_pts"], r["ft_hold"] = m, m / adr
        if r["rej30"] == 1.0:
            m = (L - l[w].min()) if d > 0 else (h[w].max() - L)
            r["ft_rej_pts"], r["ft_rej"] = m, m / adr
    return r


def open_type(o30, h30, l30, c30, k3=3):
    """Mechanical Dalton open type from the first 6 bars (PREREG). Returns (type, dir)."""
    hi, lo, op, cl = h30.max(), l30.min(), o30[0], c30[-1]
    R = hi - lo
    if R <= 0:
        return "OA", 0
    if op - lo <= 0.10 * R and cl >= lo + 0.75 * R:
        return "OD", 1
    if hi - op <= 0.10 * R and cl <= hi - 0.75 * R:
        return "OD", -1
    lo_early, hi_early = int(np.argmin(l30)) < k3, int(np.argmax(h30)) < k3
    if lo_early and op - lo > 0.10 * R and cl >= lo + 0.75 * R and cl > op:
        return "OTD", 1
    if hi_early and hi - op > 0.10 * R and cl <= hi - 0.75 * R and cl < op:
        return "OTD", -1
    e_dn, e_up = l30[:k3].min(), h30[:k3].max()
    if lo_early and op - e_dn >= 0.40 * R and cl > op:
        return "ORR", 1
    if hi_early and e_up - op >= 0.40 * R and cl < op:
        return "ORR", -1
    return "OA", 0


# ------------------------------------------------------------------------------------------------------- day table
def build_days(df: pd.DataFrame, vol: pd.DataFrame, ev: dict) -> tuple[pd.DataFrame, dict]:
    off = TL.offsets(df["time"].to_numpy(np.int64), "true")
    df = df.assign(off=off)
    O, Hh, Ll, C, V = (df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    M = df["mins"].to_numpy()
    groups = df.groupby("day", sort=True).indices
    dates = vol["date"].to_numpy()
    week_of = {}
    rows, prev, rngs = [], None, []
    ac_rows = []
    weeks: dict = {}
    for day in sorted(groups):
        idx = groups[day]
        dt = pd.Timestamp(day)
        wk = (dt - pd.Timedelta(days=dt.dayofweek)).strftime("%Y-%m-%d")
        wrec = weeks.setdefault(wk, {"open": O[idx[0]], "hi": -np.inf, "lo": np.inf})
        m = M[idx]
        rth = idx[(m >= RTH0) & (m < RTH1)]
        valid = len(rth) >= 75 and len(idx) >= 150
        rec = None
        if valid and prev is not None and len(rngs) >= 20:
            rec = day_row(day, idx, rth, O, Hh, Ll, C, V, M, off, prev, rngs, vol, dates, ev, weeks, wk)
            if rec is not None:
                rows.append(rec)
                ac_rows.append(ac_pairs(day, idx, O, C, M, off, rec))
        # roll the week + prior-day state AFTER the row (all levels known before the day)
        wrec["hi"] = max(wrec["hi"], Hh[idx].max())
        wrec["lo"] = min(wrec["lo"], Ll[idx].min())
        if valid:
            prev = {"h": Hh[rth].max(), "l": Ll[rth].min(), "c": C[rth[-1]], "off": off[rth[-1]], "full": Hh[idx].max() - Ll[idx].min()}
            rngs.append((Hh[rth].max() - Ll[rth].min(), (Hh[rth].max() - Ll[rth].min()) / (O[rth[0]] - off[rth[0]])))
    D = pd.DataFrame(rows).set_index("day")
    return D, ac_rows


def prior_vol_row(vol, dates, day):
    i = int(np.searchsorted(dates, day)) - 1
    if i < 1:
        return None
    return vol.iloc[i], vol.iloc[i - 1]


def day_row(day, idx, rth, O, H, L, C, V, M, off, prev, rngs, vol, dates, ev, weeks, wk):
    o, h, l, c, v = O[rth], H[rth], L[rth], C[rth], V[rth]
    rm = M[rth]
    if rm[0] != RTH0:
        return None
    k3, k6, k12 = int((rm < 585).sum()), int((rm < 600).sum()), int((rm < 630).sum())
    if k6 < 5 or k12 < 10 or len(o) - k12 < 20:
        return None
    adr = float(np.mean([x[0] for x in rngs[-20:]]))
    adr_pct = float(np.mean([x[1] for x in rngs[-20:]]))
    m = M[idx]
    onb = idx[(m >= 1080) | (m < RTH0)]
    lon = idx[(m >= 120) & (m < 480)]
    if len(onb) < 100 or len(lon) < 40:
        return None
    toff = off[rth[0]]
    t_open = o[0] - toff
    rh, rl = h.max(), l.min()
    R = rh - rl
    if R <= 0:
        return None
    r = {"day": day, "adr": adr, "adr_pct": adr_pct, "true_open": t_open}
    r["rth_rng"], r["rth_rng_adr"] = R, R / adr
    r["pdh_lv"], r["pdl_lv"] = prev["h"], prev["l"]
    r["rth_rng_pct"] = R / t_open
    full = H[idx].max() - L[idx].min()
    r["full_rng"], r["full_rng_adr"], r["full_rng_pct"] = full, full / adr, full / t_open
    onh, onl = H[onb].max(), L[onb].min()
    r["on_rng_pct"], r["on_rng_adr"] = (onh - onl) / t_open, (onh - onl) / adr
    gap = o[0] - prev["c"]
    r["gap_adr"] = gap / adr
    r["gap"] = "up" if gap > 0.10 * adr else "down" if gap < -0.10 * adr else "flat"
    r["open_out"] = "out_up" if o[0] > prev["h"] else "out_dn" if o[0] < prev["l"] else "inside"
    r["prior1_pct"] = rngs[-1][1]
    r["prior5_pct"] = float(np.mean([x[1] for x in rngs[-5:]]))
    r["prior20_pct"] = adr_pct
    pv = prior_vol_row(vol, dates, day)
    r["vix"] = r["vix_chg"] = r["vix9d_vix"] = r["vxn_vix"] = r["vix1d_vix"] = np.nan
    r["vix_reg"] = None
    if pv is not None:
        a, b = pv
        r["vix"] = a["vix"]
        r["vix_chg"] = (a["vix"] / b["vix"] - 1) * 100
        r["vix9d_vix"] = a["vix9d"] / a["vix"] if pd.notna(a["vix9d"]) else np.nan
        r["vxn_vix"] = a["vxn"] / a["vix"] if pd.notna(a["vxn"]) else np.nan
        r["vix1d_vix"] = a["vix1d"] / a["vix"] if pd.notna(a["vix1d"]) and a["vix1d"] > 0 else np.nan
        if np.isfinite(a["t_lo"]):
            r["vix_reg"] = "low" if a["vix"] <= a["t_lo"] else "high" if a["vix"] > a["t_hi"] else "mid"
    ek = [k for k in ("cpi", "nfp", "fomc") if day in ev[k]]
    r["event"] = ek[0] if len(ek) == 1 else ("multi" if ek else ("ppi" if day in ev["ppi"] else "normal"))
    r["ev_any"] = bool(ek)
    for k in ("cpi", "nfp", "fomc"):
        r["ev_" + k] = day in ev[k]
    # ---- timing
    ih, il = int(np.argmax(h)), int(np.argmin(l))
    mh, ml = rm[ih], rm[il]
    r["hi_bkt"], r["lo_bkt"] = min((mh - RTH0) // 30, 12), min((ml - RTH0) // 30, 12)
    r["hi_fh"], r["lo_fh"] = float(mh < 630), float(ml < 630)
    r["fh_ext_either"], r["fh_ext_both"] = float(mh < 630 or ml < 630), float(mh < 630 and ml < 630)
    r["f30_ext_either"] = float(mh < 600 or ml < 600)
    r["hi_last"], r["lo_last"] = float(mh >= 900), float(ml >= 900)
    r["ext_last_hour"] = float(mh >= 900 or ml >= 900)
    r["ext_1400_1500"] = float(840 <= mh < 900 or 840 <= ml < 900)
    r["hi_first"] = float(ih < il)
    lh, ll = H[lon].max(), L[lon].min()
    r["lon_hi_taken"], r["lon_lo_taken"] = float(rh > lh), float(rl < ll)
    r["lon_either"], r["lon_both"] = float(rh > lh or rl < ll), float(rh > lh and rl < ll)
    # ---- open type + rest of day
    ot, odir = open_type(o[:k6], h[:k6], l[:k6], c[:k6], k3)
    r["ot"], r["ot_dir"] = ot, odir
    c30, h30, l30 = c[k6 - 1], h[:k6].max(), l[:k6].min()
    if odir:
        r["ot_cont"] = float(odir * (c[-1] - c30) > 0)
        r["ot_trend_close"] = float(((c[-1] - rl) / R >= 0.8) if odir > 0 else ((rh - c[-1]) / R >= 0.8))
        r["ot_rest_adr"] = odir * (c[-1] - c30) / adr
        r["ot_broke_with"] = float((h[k6:].max() > h30) if odir > 0 else (l[k6:].min() < l30))
        r["ot_broke_against"] = float((l[k6:].min() < l30) if odir > 0 else (h[k6:].max() > h30))
    else:
        for k in ("ot_cont", "ot_trend_close", "ot_rest_adr", "ot_broke_with", "ot_broke_against"):
            r[k] = np.nan
    r["broke30_both"] = float(h[k6:].max() > h30 and l[k6:].min() < l30)
    r["trend_close"] = float((c[-1] - rl) / R >= 0.8 or (rh - c[-1]) / R >= 0.8)
    # ---- first hour / IB
    ibh, ibl = h[:k12].max(), l[:k12].min()
    r["ib_share"] = (ibh - ibl) / R
    up, dn = h[k12:].max() > ibh, l[k12:].min() < ibl
    r["ib_one"], r["ib_both"], r["ib_none"] = float(up != dn), float(up and dn), float(not up and not dn)
    fh = (c[k12 - 1] - o[0]) / adr
    r["fh_move_adr"] = fh
    r["rest_cont"] = float(np.sign(fh) * (c[-1] - o[k12]) > 0) if fh != 0 else np.nan
    r["rest_move_adr"] = np.sign(fh) * (c[-1] - o[k12]) / adr
    r["rest_rng_adr"] = (h[k12:].max() - l[k12:].min()) / adr
    # ---- levels
    w = weeks[wk]
    pw_keys = sorted(k for k in weeks if k < wk)
    pw = weeks[pw_keys[-1]] if pw_keys else None
    tp = (h + l + c) / 3.0
    cv = np.cumsum(v)
    vw = np.where(cv > 0, np.cumsum(tp * v) / np.maximum(cv, 1e-9), np.nan)
    up100 = math.floor(t_open / 100.0) * 100.0 + 100.0 + toff
    dn100 = math.ceil(t_open / 100.0) * 100.0 - 100.0 + toff
    lv = {"pdh": prev["h"], "pdl": prev["l"], "pdc": prev["c"], "onh": onh, "onl": onl, "rth_open": o[0], "ibh": ibh, "ibl": ibl,
          "week_open": w["open"], "pwh": pw["hi"] if pw else None,
          "pwl": pw["lo"] if pw else None, "r100_up": up100, "r100_dn": dn100}
    for name in LEVELS:
        s = {"rth_open": 1, "vwap": k6, "ibh": k12, "ibl": k12}.get(name, 0)
        if name == "vwap":
            res = interact_vwap(o, h, l, c, vw, s, adr)
        else:
            res = interact(o, h, l, c, s, lv[name], adr)
        if res is None:
            continue
        for k, x in res.items():
            r[f"{name}_{k}"] = x
    return r


def interact_vwap(o, h, l, c, vw, s, adr):
    """VWAP: the level of bar i = VWAP through bar i-1; once touched the value at the touch is the fixed level."""
    for i in range(max(s, 1), len(h)):
        L = vw[i - 1]
        if np.isfinite(L) and l[i] <= L <= h[i]:
            res = interact(o, h, l, c, i, L, adr)
            return res
    return interact(o, h, l, c, len(h), np.nan, adr) or dict(touch=0.0)


# ------------------------------------------------------------------------------------------------- autocorrelation
BLOCKS = {"asia": lambda m: (m >= 1080) | (m < 120), "london": lambda m: (m >= 120) & (m < 480),
          "ny_am": lambda m: (m >= 570) & (m < 720), "ny_pm": lambda m: (m >= 720) & (m < 960)}


def ac_pairs(day, idx, O, C, M, off, rec):
    out = {"day": day, "vix_reg": rec.get("vix_reg")}
    m = M[idx]
    for bname, f in BLOCKS.items():
        b = idx[f(m)]
        for k in (1, 3, 6, 12):
            n = len(b) // k
            if n < 2:
                continue
            p = np.concatenate([[O[b[0]] - off[b[0]]], C[b[np.arange(1, n + 1) * k - 1]] - off[b[0]]])
            rr = np.diff(np.log(p))
            out[f"{bname}_{k}"] = (rr[:-1], rr[1:])
    return out


# ------------------------------------------------------------------------------------------------- fact machinery
def rate_stats(x):
    x = x[np.isfinite(x)]
    return (float(x.mean()) if len(x) else np.nan), int(len(x))


def med_stats(x):
    x = x[np.isfinite(x)]
    return (float(np.median(x)) if len(x) else np.nan), int(len(x))


def judge_base(kind, L, nL, C, nC, nmin):
    if nL < nmin or nC < nmin or not (np.isfinite(L) and np.isfinite(C)):
        return False, f"n < {nmin}"
    if kind == "rate":
        ok = abs(L - C) <= max(0.07, 0.20 * abs(L))
        return ok, "" if ok else f"rate moved {L*100:.0f}% -> {C*100:.0f}%"
    ok = L != 0 and abs(C - L) / abs(L) <= 0.25
    return ok, "" if ok else "size moved > 25%"


def judge_edge(kind, cL, nL, bL, cC, nC, bC, nmin, zL):
    if nL < nmin or nC < nmin or not all(np.isfinite([cL, bL, cC, bC])):
        return False, f"n < {nmin}"
    if kind == "rate":
        lL, lC = cL - bL, cC - bC
        if abs(lL) < 0.03:
            return False, "lift < 3 pts in LEARN"
    else:
        if bL == 0 or bC == 0:
            return False, "zero base"
        lL, lC = cL / bL - 1, cC / bC - 1
        if abs(lL) < 0.10:
            return False, "lift < 10% in LEARN"
    if zL < 2:
        return False, f"not significant in LEARN (z {zL:.1f})"
    if np.sign(lL) != np.sign(lC):
        return False, "sign flips in CHECK"
    ratio = lC / lL
    if not 0.5 <= ratio <= 2.0:
        return False, f"size changes in CHECK (x{ratio:.2f})"
    return True, ""


class Facts:
    def __init__(self):
        self.items = []

    def add(self, **kw):
        self.items.append(kw)


def _r(x, k=4):
    return None if x is None or not np.isfinite(x) else round(float(x), k)


def day_facts(D: pd.DataFrame, specs, per_col="per", nmin=30, shuffle_rng=None, ids=None):
    """specs: list of (id, area, outcome, kind, cond_col, cond_val, base_mask_col, nmin, note). Returns fact dicts."""
    out = []
    perv = D[per_col].to_numpy()
    cond_cache = {}
    Dc = D
    if shuffle_rng is not None:      # placebo: permute the condition block across days within each period
        Dc = D.copy()
        for p in ("L", "C"):
            ix = np.nonzero(perv == p)[0]
            perm = shuffle_rng.permutation(ix)
            for col in COND_COLS:
                if col in Dc:
                    Dc.iloc[ix, Dc.columns.get_loc(col)] = D.iloc[perm][col].to_numpy()
    for fid, area, outc, kind, ccol, cval, bcol, nm, note in specs:
        if outc not in D:
            continue
        y = D[outc].to_numpy(float)
        res = {}
        for p in ("L", "C"):
            pm = perv == p
            bm = pm & (Dc[bcol].to_numpy(bool) if bcol else True)
            if ccol is None:
                cm = None
            else:
                key = (ccol, cval, p)
                if key not in cond_cache:
                    cond_cache[key] = pm & (Dc[ccol].to_numpy() == cval)
                cm = cond_cache[key]
            f = rate_stats if kind == "rate" else med_stats
            b, nb = f(y[bm])
            if cm is not None:
                cv, nc = f(y[cm])
                if kind == "rate":
                    z = (cv - b) / math.sqrt(max(b * (1 - b), 1e-9) / max(nc, 1)) if nc else 0.0
                else:
                    yy = y[cm]
                    yy = yy[np.isfinite(yy)]
                    q = float((yy > b).mean()) if len(yy) else 0.5
                    z = (q - 0.5) / math.sqrt(0.25 / max(len(yy), 1))
                res[p] = (cv, nc, b, nb, z)
            else:
                res[p] = (b, nb, None, None, None)
        nmin_ = nm or nmin
        if ccol is None:
            st, why = judge_base(kind, res["L"][0], res["L"][1], res["C"][0], res["C"][1], nmin_)
            out.append(dict(id=fid, area=area, condition="all days" if not bcol else bcol, outcome=outc, kind=kind,
                            learn={"rate_or_median": _r(res["L"][0]), "n": res["L"][1]},
                            check={"rate_or_median": _r(res["C"][0]), "n": res["C"][1]},
                            base=None, stable=bool(st), note=(note + ("; " if note and why else "") + why).strip("; ")))
        else:
            cL, nL, bL, _, zL = res["L"]
            cC, nC, bC, _, _ = res["C"]
            st, why = judge_edge(kind, cL, nL, bL, cC, nC, bC, nmin_, abs(zL) if np.isfinite(zL) else 0)
            out.append(dict(id=fid, area=area, condition=f"{ccol}={cval}", outcome=outc, kind=kind,
                            learn={"rate_or_median": _r(cL), "n": nL}, check={"rate_or_median": _r(cC), "n": nC},
                            base={"learn": _r(bL), "check": _r(bC)}, stable=bool(st), note=(note + ("; " if note and why else "") + why).strip("; ")))
    return out


COND_COLS = ["gap", "open_out", "ot", "vix_reg", "event", "on_terc", "bigfh", "bigfh_vix", "ev_cpi", "ev_nfp", "ev_fomc", "ev_any"]
GAP = [("gap", v) for v in ("up", "flat", "down")]
OUT_ = [("open_out", v) for v in ("out_up", "inside", "out_dn")]
OT = [("ot", v) for v in ("OD", "OTD", "ORR", "OA")]
VIXR = [("vix_reg", v) for v in ("low", "mid", "high")]
EVS = [("ev_cpi", True), ("ev_nfp", True), ("ev_fomc", True), ("ev_any", True)]


def specs_for(D):
    S = []
    # 1. size lookups
    for outc in ("rth_rng_adr", "full_rng_adr", "rth_rng_pct"):
        S.append((f"size.{outc}", "size", outc, "median", None, None, None, None, ""))
    for c, v in VIXR + [("on_terc", t) for t in ("low", "mid", "high")] + GAP + OUT_ + EVS:
        nm = 20 if c.startswith("ev_") else None
        S.append((f"size.rth_rng_adr|{c}={v}", "size", "rth_rng_adr", "median", c, v, None, nm, ""))
    for outc in ("ib_share",):
        S.append((f"size.{outc}", "first_hour", outc, "median", None, None, None, None, "IB range / final RTH range"))
    for outc in ("ib_one", "ib_both", "ib_none"):
        S.append((f"ib.{outc}", "first_hour", outc, "rate", None, None, None, None, ""))
        for c, v in GAP + OT + VIXR:
            S.append((f"ib.{outc}|{c}={v}", "first_hour", outc, "rate", c, v, None, None, ""))
    S.append(("size.rest_rng_adr|bigfh", "first_hour", "rest_rng_adr", "median", "bigfh", True, None, None, "rest-of-day range after a big first hour"))
    # 2. timing
    for b in range(13):
        S.append((f"timing.hi_bkt{b}", "timing", f"hi_b{b}", "rate", None, None, None, None, f"RTH high in {BUCKETS[b]} bucket"))
        S.append((f"timing.lo_bkt{b}", "timing", f"lo_b{b}", "rate", None, None, None, None, f"RTH low in {BUCKETS[b]} bucket"))
    for outc in ("fh_ext_either", "fh_ext_both", "f30_ext_either", "hi_fh", "lo_fh", "hi_last", "lo_last", "ext_last_hour",
                 "hi_first", "lon_hi_taken", "lon_lo_taken", "lon_either", "lon_both", "trend_close", "broke30_both"):
        S.append((f"timing.{outc}", "timing", outc, "rate", None, None, None, None, ""))
        for c, v in GAP + OUT_ + VIXR + OT:
            S.append((f"timing.{outc}|{c}={v}", "timing", outc, "rate", c, v, None, None, ""))
    # 3. levels
    for name in LEVELS:
        for k, kind in (("touch", "rate"), ("hold15", "rate"), ("rej15", "rate"), ("hold30", "rate"), ("rej30", "rate"),
                        ("ft_hold", "median"), ("ft_rej", "median")):
            outc = f"{name}_{k}"
            S.append((f"level.{outc}", "levels", outc, kind, None, None, None, None, ""))
            for c, v in GAP + OUT_ + OT + VIXR:
                S.append((f"level.{outc}|{c}={v}", "levels", outc, kind, c, v, None, None, ""))
    # 4. open types
    for t in ("OD", "OTD", "ORR", "OA"):
        S.append((f"open.freq_{t}", "open_type", f"is_{t}", "rate", None, None, None, None, f"share of days with open type {t}"))
    for outc, kind in (("ot_cont", "rate"), ("ot_trend_close", "rate"), ("ot_broke_with", "rate"), ("ot_broke_against", "rate"),
                       ("ot_rest_adr", "median")):
        S.append((f"open.{outc}", "open_type", outc, kind, None, None, None, None, "all directional opens (OD/OTD/ORR)"))
        for t in ("OD", "OTD", "ORR"):
            S.append((f"open.{outc}|ot={t}", "open_type", outc, kind, "ot", t, None, None, ""))
    for outc, kind in (("rth_rng_adr", "median"), ("trend_close", "rate"), ("broke30_both", "rate")):
        for t in ("OD", "OTD", "ORR", "OA"):
            S.append((f"open.{outc}|ot={t}", "open_type", outc, kind, "ot", t, None, None, ""))
    # 5. events vs normal days
    for c, v in EVS:
        for outc, kind in (("rth_rng_adr", "median"), ("full_rng_adr", "median"), ("fh_ext_either", "rate"), ("hi_fh", "rate"),
                           ("lo_fh", "rate"), ("ext_1400_1500", "rate"), ("ext_last_hour", "rate"), ("trend_close", "rate"),
                           ("pdh_touch", "rate"), ("pdl_touch", "rate"), ("onh_touch", "rate"), ("onl_touch", "rate"),
                           ("pdh_hold30", "rate"), ("pdl_hold30", "rate"), ("onh_hold30", "rate"), ("onl_hold30", "rate"),
                           ("lon_both", "rate")):
            S.append((f"event.{outc}|{c}", "events", outc, kind, c, v, "is_normal", 20, "base = normal days (no cpi/nfp/fomc/ppi)"))
    # 6. big first hour
    S.append(("trend.rest_cont", "trend", "rest_cont", "rate", None, None, None, None, "rest of day continues the first hour"))
    S.append(("trend.rest_cont|bigfh", "trend", "rest_cont", "rate", "bigfh", True, None, None, ""))
    S.append(("trend.rest_move_adr|bigfh", "trend", "rest_move_adr", "median", "bigfh", True, None, None, "signed in the first hour's direction"))
    for c, v in VIXR:
        S.append((f"trend.rest_cont|bigfh&{c}={v}", "trend", "rest_cont", "rate", "bigfh_vix", v, None, None, ""))
    return S


# ------------------------------------------------------------------------------------------------- size model
FEATS = ["l_on", "gap_abs", "l_vix", "vix_chg", "vix9d_vix", "vxn_vix", "l_p1", "l_p5", "l_p20", "ev"]


def size_model(D):
    X = pd.DataFrame(index=D.index)
    X["l_on"] = np.log(D["on_rng_pct"])
    X["gap_abs"] = D["gap_adr"].abs()
    X["l_vix"] = np.log(D["vix"])
    X["vix_chg"] = D["vix_chg"]
    X["vix9d_vix"] = D["vix9d_vix"]
    X["vxn_vix"] = D["vxn_vix"]
    X["l_p1"], X["l_p5"], X["l_p20"] = np.log(D["prior1_pct"]), np.log(D["prior5_pct"]), np.log(D["prior20_pct"])
    X["ev"] = D["ev_any"].astype(float)
    X["l_v1d"] = np.log(D["vix1d_vix"])
    res = {}
    for target in ("rth_rng_pct", "full_rng_pct"):
        y = np.log(D[target])
        for mname, feats in (("A", FEATS), ("B", FEATS + ["l_v1d"]), ("naive", ["l_p20"])):
            if mname == "B" and target != "rth_rng_pct":
                continue
            ok = X[feats].notna().all(axis=1) & np.isfinite(y)
            L = ok & (D["per"] == "L")
            Cc = ok & (D["per"] == "C")
            A = np.column_stack([np.ones(L.sum())] + [X.loc[L, f] for f in feats])
            beta, *_ = np.linalg.lstsq(A, y[L].to_numpy(), rcond=None)

            def pred(mask):
                return np.column_stack([np.ones(mask.sum())] + [X.loc[mask, f] for f in feats]) @ beta

            eL = y[L].to_numpy() - pred(L)
            eC = y[Cc].to_numpy() - pred(Cc)
            r2 = lambda e, yy: 1 - np.var(e) / np.var(yy)  # noqa: E731
            qs = [0.10, 0.25, 0.50, 0.75, 0.90]
            qv = np.quantile(eL, qs)
            cover = {f"q{int(q*100)}": round(float((eC <= v).mean()), 4) for q, v in zip(qs, qv)}
            holds = all(abs(cover[f"q{int(q*100)}"] - q) <= 0.05 for q in qs)
            res[f"{target}.{mname}"] = {"features": feats, "beta": [round(float(b), 6) for b in beta],
                                        "resid_q": {f"q{int(q*100)}": round(float(v), 5) for q, v in zip(qs, qv)},
                                        "r2_learn": round(float(r2(eL, y[L].to_numpy())), 4),
                                        "r2_check": round(float(r2(eC, y[Cc].to_numpy())), 4),
                                        "n_learn": int(L.sum()), "n_check": int(Cc.sum()),
                                        "check_share_below": cover, "bands_hold": bool(holds),
                                        "bias_check": round(float(np.median(eC)), 4)}
    return res


# ------------------------------------------------------------------------------------------------- autocorrelation
def ac_facts(AC):
    out = []
    for bname in BLOCKS:
        for k in (1, 3, 6, 12):
            key = f"{bname}_{k}"
            for reg in (None, "low", "mid", "high"):
                st = {}
                for p in ("L", "C"):
                    xs, ys = [], []
                    for a in AC:
                        if a["per"] != p or key not in a or (reg and a["vix_reg"] != reg):
                            continue
                        xs.append(a[key][0]); ys.append(a[key][1])
                    if not xs:
                        st[p] = (np.nan, 0, np.nan)
                        continue
                    x, y = np.concatenate(xs), np.concatenate(ys)
                    ac = float(np.corrcoef(x, y)[0, 1]) if len(x) > 2 else np.nan
                    same = float((np.sign(x) * np.sign(y) > 0).sum() / max(((x != 0) & (y != 0)).sum(), 1))
                    st[p] = (ac, len(x), same)
                aL, nL, sL = st["L"]
                aC, nC, sC = st["C"]
                ok, why = True, ""
                if nL < 30 or nC < 30:
                    ok, why = False, "n < 30"
                elif abs(aL) < 0.02 or abs(aC) < 0.02:
                    ok, why = False, "|AC| < 0.02"
                elif np.sign(aL) != np.sign(aC):
                    ok, why = False, "sign flips in CHECK"
                elif abs(aL) * math.sqrt(nL) < 2:
                    ok, why = False, "not significant in LEARN"
                elif not 0.5 <= aC / aL <= 2.0:
                    ok, why = False, f"size changes in CHECK (x{aC/aL:.2f})"
                mins = {1: 5, 3: 15, 6: 30, 12: 60}[k]
                out.append(dict(id=f"trend.ac.{bname}.{mins}m" + (f"|vix_reg={reg}" if reg else ""), area="trend",
                                condition=(f"vix_reg={reg}" if reg else "all days"), outcome=f"lag-1 autocorr {mins}m returns {bname}",
                                kind="autocorr", learn={"rate_or_median": _r(aL), "n": nL}, check={"rate_or_median": _r(aC), "n": nC},
                                base={"learn": 0.0, "check": 0.0}, stable=ok,
                                note=f"same-sign share {sL*100:.1f}% / {sC*100:.1f}%" + (f"; {why}" if why else "")))
    return out


# ------------------------------------------------------------------------------------------------- NQ vs ES
def es_facts(nq: pd.DataFrame, D: pd.DataFrame):
    es = BR.load("ES", "5m")
    e_by = es.set_index("time")[["high", "low"]]
    rows = []
    gN = nq.groupby("day").indices
    gE = es.groupby("day").indices
    eh, el = es["high"].to_numpy(float), es["low"].to_numpy(float)
    eprev = {}
    days = sorted(set(gN) & set(gE))
    NH, NL, NC, NM, NT = (nq[k].to_numpy() for k in ("high", "low", "close", "mins", "time"))
    EM, ET = es["mins"].to_numpy(), es["time"].to_numpy()
    last_es = None
    for day in days:
        ni, ei = gN[day], gE[day]
        nr = ni[(NM[ni] >= RTH0) & (NM[ni] < RTH1)]
        er = ei[(EM[ei] >= RTH0) & (EM[ei] < RTH1)]
        cur_es = (eh[er].max(), el[er].min()) if len(er) >= 75 else None
        if day not in D.index or len(nr) < 75 or cur_es is None or last_es is None:
            last_es = cur_es if cur_es else last_es
            continue
        t_e = dict(zip(ET[er], range(len(er))))
        ix = [(k, t_e.get(NT[j])) for k, j in enumerate(nr)]
        if sum(1 for _, x in ix if x is not None) < 70:
            last_es = cur_es
            continue
        adr = D.at[day, "adr"]
        h, l, c = NH[nr], NL[nr], NC[nr]
        ehh, ell = eh[er], el[er]
        pdh, pdl = D.at[day, "pdh_lv"], D.at[day, "pdl_lv"]
        epdh, epdl = last_es
        done = set()
        for k, j in ix:
            if k < 6 or j is None or k + 12 >= len(h):
                continue
            n_hi, n_lo = h[k] > h[:k].max(), l[k] < l[:k].min()
            e_hi, e_lo = ehh[j] > ehh[:j].max(), ell[j] < ell[:j].min()
            fut = slice(k + 1, None)
            ev = []
            if n_hi:
                ev.append(("hod", "nq_only" if not e_hi else "both", 1))
            if n_lo:
                ev.append(("lod", "nq_only" if not e_lo else "both", -1))
            if e_hi and not n_hi:
                ev.append(("hod", "es_only", 1))
            if e_lo and not n_lo:
                ev.append(("lod", "es_only", -1))
            if h[k] > pdh and h[:k].max() <= pdh:
                ev.append(("pdh", "nq_only" if ehh[:j + 1].max() <= epdh else "both", 1))
            if l[k] < pdl and l[:k].min() >= pdl:
                ev.append(("pdl", "nq_only" if ell[:j + 1].min() >= epdl else "both", -1))
            for typ, who, d in ev:
                key = (typ, who)
                if key in done:
                    continue
                done.add(key)
                stays = float(h[k] >= h[fut].max()) if d > 0 else float(l[k] <= l[fut].min())
                rev = -d * (c[k + 12] - c[k]) / adr
                rows.append({"day": day, "per": period(day, (E_LEARN, E_CHECK)), "typ": typ, "who": who,
                             "stays": stays if who != "es_only" else np.nan, "rev60": rev})
        last_es = cur_es
    E = pd.DataFrame(rows)
    out = []
    for typ in ("hod", "lod", "pdh", "pdl", "ext"):
        for who in ("nq_only", "es_only"):
            for outc, kind in (("stays", "rate"), ("rev60", "median")):
                if outc == "stays" and who == "es_only":
                    continue
                res = {}
                for p in ("L", "C"):
                    sub = E[(E["per"] == p) & ((E["typ"] == typ) if typ != "ext" else E["typ"].isin(["hod", "lod"]))]
                    base = sub[sub["who"] == "both"][outc].to_numpy(float)
                    cond = sub[sub["who"] == who][outc].to_numpy(float)
                    f = rate_stats if kind == "rate" else med_stats
                    b, nb = f(base)
                    cv, nc = f(cond)
                    if kind == "rate":
                        z = (cv - b) / math.sqrt(max(b * (1 - b), 1e-9) / max(nc, 1)) if nc else 0
                    else:
                        # median of a signed move: compare directly (differences, not ratios)
                        cc = cond[np.isfinite(cond)]
                        q = float((cc > b).mean()) if len(cc) else 0.5
                        z = (q - 0.5) / math.sqrt(0.25 / max(len(cc), 1))
                    res[p] = (cv, nc, b, nb, z)
                cL, nL, bL, _, zL = res["L"]
                cC, nC, bC, _, _ = res["C"]
                if kind == "rate":
                    st, why = judge_edge("rate", cL, nL, bL, cC, nC, bC, 20, abs(zL))
                else:   # signed medians: lift = difference in ADR units, needs >= 0.03 ADR
                    st, why = False, ""
                    lL, lC = cL - bL, cC - bC
                    if min(nL, nC) < 20:
                        why = "n < 20"
                    elif abs(lL) < 0.03:
                        why = "lift < 0.03 ADR in LEARN"
                    elif abs(zL) < 2:
                        why = f"not significant in LEARN (z {abs(zL):.1f})"
                    elif np.sign(lL) != np.sign(lC):
                        why = "sign flips in CHECK"
                    elif not 0.5 <= lC / lL <= 2:
                        why = f"size changes in CHECK (x{lC/lL:.2f})"
                    else:
                        st = True
                out.append(dict(id=f"es.{typ}.{who}.{outc}", area="nq_vs_es",
                                condition=f"{typ}: {who} (vs both together)", outcome=outc, kind=kind,
                                learn={"rate_or_median": _r(cL), "n": nL}, check={"rate_or_median": _r(cC), "n": nC},
                                base={"learn": _r(bL), "check": _r(bC)}, stable=bool(st),
                                note="E split 2025-04-14..2025-12 / 2026 (thin, n>=20)" + (f"; {why}" if why else "")))
    return out


# ------------------------------------------------------------------------------------------------- main
def prepare(D: pd.DataFrame) -> pd.DataFrame:
    D = D.copy()
    D["per"] = [period(d) for d in D.index]
    D = D[D["per"].notna()]
    D["is_normal"] = D["event"] == "normal"
    for t in ("OD", "OTD", "ORR", "OA"):
        D[f"is_{t}"] = (D["ot"] == t).astype(float)
    for b in range(13):
        D[f"hi_b{b}"] = (D["hi_bkt"] == b).astype(float)
        D[f"lo_b{b}"] = (D["lo_bkt"] == b).astype(float)
    L = D["per"] == "L"
    q1, q2 = np.quantile(D.loc[L, "on_rng_adr"], [1 / 3, 2 / 3])
    D["on_terc"] = np.where(D["on_rng_adr"] <= q1, "low", np.where(D["on_rng_adr"] > q2, "high", "mid"))
    thr = float(np.quantile(D.loc[L, "fh_move_adr"].abs(), 0.75))
    D["bigfh"] = D["fh_move_adr"].abs() >= thr
    D["bigfh_vix"] = np.where(D["bigfh"], D["vix_reg"].astype(object), None)
    D.attrs["bigfh_thr"] = thr
    D.attrs["on_terc"] = (float(q1), float(q2))
    return D


def run(nq=None, write=True, placebo=5, es=True):
    nq = BR.load("NQ", "5m") if nq is None else nq
    vol = load_vol()
    ev = load_events()
    D0, AC = build_days(nq, vol, ev)
    D = prepare(D0)
    # level values for the ES section
    S = specs_for(D)
    facts = day_facts(D, S)
    for a in AC:
        a["per"] = period(a["day"])
    facts += ac_facts([a for a in AC if a["per"]])
    model = size_model(D)
    for key, m in model.items():
        facts.append(dict(id=f"size.model.{key}", area="size", condition="known at 09:30", outcome=f"log {key}", kind="band",
                          learn={"rate_or_median": m["r2_learn"], "n": m["n_learn"]},
                          check={"rate_or_median": m["r2_check"], "n": m["n_check"]},
                          base=None, stable=bool(m["bands_hold"] and m["r2_check"] >= 0.5 * m["r2_learn"]),
                          note=f"R2 LEARN/CHECK; CHECK share under bands {m['check_share_below']} (nominal 10/25/50/75/90)"))
    if es:
        try:
            facts += es_facts(nq, D)
        except Exception as exc:  # pragma: no cover - reported, never silently dropped
            facts.append(dict(id="es.error", area="nq_vs_es", condition="", outcome="", kind="error", learn={}, check={},
                              base=None, stable=False, note=f"ES section failed: {exc}"))
    # placebo: how many edge facts pass with shuffled conditions
    rng = np.random.default_rng(1222)
    edge_specs = [s for s in S if s[4] is not None]
    plac = []
    edge_ids = {s[0] for s in edge_specs}
    for _ in range(placebo):
        pf = day_facts(D, edge_specs, shuffle_rng=rng)
        plac.append(sum(f["stable"] for f in pf))
    summary = {
        "n_days": {"learn": int((D["per"] == "L").sum()), "check": int((D["per"] == "C").sum())},
        "span": [D.index.min(), D.index.max()],
        "n_facts": len(facts), "n_stable": int(sum(f["stable"] for f in facts)),
        "edge_facts": len(edge_specs), "edge_stable": int(sum(f["stable"] for f in facts if f["id"] in edge_ids)),
        "placebo_edge_stable": plac,
        "bigfh_thr_adr": round(D.attrs["bigfh_thr"], 4), "on_terc_adr": [round(x, 4) for x in D.attrs["on_terc"]],
        "events_used": "research/quant/events/calendar_verified.csv (use==True): cpi/nfp/fomc; ppi excluded from normal",
    }
    if write:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump({"summary": summary, "facts": facts}, fh, indent=1, default=str)
        write_unstable(facts)
        with open(MODEL_OUT, "w", encoding="utf-8") as fh:
            json.dump({"note": "log(range / true RTH open) = beta . [1, features]; band = exp(pred + resid_q) x open",
                       "bigfh_thr_adr": summary["bigfh_thr_adr"], "models": model}, fh, indent=1)
    return D, facts, summary


def write_unstable(facts, path=os.path.join(HERE, "UNSTABLE.md")):
    """One line per fact that failed the stability rule (the full 'do not use' list)."""
    def v(x, kind):
        if x is None:
            return "-"
        return f"{x*100:.0f}%" if kind == "rate" else f"{x:.3f}"
    lines = ["# NQ Market Atlas: UNSTABLE facts - do not use", "",
             "Generated by `research/discretion/atlas.py`. Format: id | condition | LEARN value (n) | CHECK value (n) | base L / C | why.",
             "Rates in %, sizes in ADR20 units (x the 20-day average RTH range), autocorrelations as numbers.", ""]
    area = None
    for f in sorted((f for f in facts if not f["stable"]), key=lambda f: (f["area"], f["id"])):
        if f["area"] != area:
            area = f["area"]
            lines += ["", f"## {area}", ""]
        k = f["kind"]
        b = f["base"] or {}
        lines.append(f"- {f['id']} | {f['condition']} | {v(f['learn'].get('rate_or_median'), k)} ({f['learn'].get('n')}) | "
                     f"{v(f['check'].get('rate_or_median'), k)} ({f['check'].get('n')}) | "
                     f"{v(b.get('learn'), k)} / {v(b.get('check'), k)} | {f['note']}")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    import time
    t0 = time.time()
    _, F, Sm = run()
    print(json.dumps(Sm, indent=1, default=str))
    print(f"done in {time.time()-t0:.0f}s")
