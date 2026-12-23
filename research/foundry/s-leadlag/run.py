"""Foundry wave 3 lane s-leadlag: the 4 pre-registered ES / NQ intermarket rules of PREREG.md (commit 465b6c2d). Paper research only.
-> results.json (wave schema), results.md, diag.json (lead-lag regression), trades_<id>_<sym>.csv.

    python -X utf8 research/foundry/s-leadlag/run.py            # everything (placebos 200 x 2 per main rule)
    python -X utf8 research/foundry/s-leadlag/run.py --quick    # no placebos (smoke)

ES 5m starts 2025-04-14: every rule is PARTIAL (the 2021-25 slot = 2025-04-14..12-31). Re-run unchanged when the PC's ES history
is merged into data/ES_5m.csv (or QUANT_DATA points at the merged files).
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (ROOT, os.path.join(ROOT, "tools", "quant")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402
from tools.quant import events_study as EVS  # noqa: E402

N_VARIANTS = 14
FAMILY = "s-leadlag"
QUICK = "--quick" in sys.argv
RISK = 250.0
MAXQ = 20
PREREG = "465b6c2d"
NPLAC = 200
PROP = "fits every MFFU account (intraday, flat 15:55 ET, before MFFU's 16:10 auto-close)"


def prev_value(series, days):
    s = series.dropna().sort_index()
    idx = np.searchsorted(s.index.values, pd.DatetimeIndex(days).values, side="left") - 1
    out = np.where(idx >= 0, s.values[np.clip(idx, 0, None)], np.nan)
    return pd.Series(out, index=days)


class Grid:
    """day x minute-of-day matrices of one market (all 24h bars; ETH from 18:00 belongs to the next trading day)."""

    def __init__(self, sym):
        self.sym = sym
        b = H.load_bars(sym, "5m")
        self.tick, self.pv = H.tick_of(sym), H.pv_of(sym)
        k = pd.MultiIndex.from_arrays([b["day"].values, b["mod"].values])
        f = pd.DataFrame({c: b[c].values for c in ("open", "high", "low", "close", "seg", "t")}, index=k)
        f = f[~f.index.duplicated()]
        self.P = {c: f[c].unstack() for c in f.columns}
        self.days = self.P["close"].index
        d1 = H.load_bars(sym, "1d")
        tr = pd.concat([d1["high"] - d1["low"], (d1["high"] - d1["close"].shift()).abs(),
                        (d1["low"] - d1["close"].shift()).abs()], axis=1).max(axis=1)
        atr = tr.rolling(14).mean()
        atr.index = pd.DatetimeIndex(d1["day"].values)
        self.atr = prev_value(atr, self.days)
        dt = H.day_table(sym)
        dt.index = pd.DatetimeIndex(dt.index)
        self.ph = dt["ph"].reindex(self.days)
        self.pl = dt["pl"].reindex(self.days)

    def row(self, c, d, mods):
        r = self.P[c].loc[d]
        return np.array([r.get(m, np.nan) for m in mods], float)


def qty_for(dist, pv):
    return max(1, min(MAXQ, int(math.floor(RISK / (dist * pv))))) if dist > 0 else 0


def sig_frame(rows):
    return pd.DataFrame(rows, columns=["time", "side", "stop", "target", "exit_time", "qty"])


ON_MODS = list(range(1080, 1440, 5)) + list(range(0, 570, 5))


# ------------------------------------------------------------------------------------------------ L1 SMT at the overnight extreme
def l1(A, B, win=30):
    rows = []
    wmods = list(range(570, 690, 5))                    # signal bars 09:30..11:25
    cmods = list(range(570, 690 + win + 5, 5))
    days = A.days.intersection(B.days)
    for d in days:
        oa_h, oa_l = A.row("high", d, ON_MODS), A.row("low", d, ON_MODS)
        ob_h, ob_l = B.row("high", d, ON_MODS), B.row("low", d, ON_MODS)
        if np.isnan(oa_h).all() or np.isnan(ob_h).all() or np.isnan(A.atr.get(d, np.nan)):
            continue
        onh_a, onl_a, onh_b, onl_b = np.nanmax(oa_h), np.nanmin(oa_l), np.nanmax(ob_h), np.nanmin(ob_l)
        ah, al, ac = A.row("high", d, cmods), A.row("low", d, cmods), A.row("close", d, cmods)
        bh, bl = B.row("high", d, cmods), B.row("low", d, cmods)
        at = A.row("t", d, cmods)
        if np.isnan(ah[:len(wmods)]).any() or np.isnan(bh[:len(wmods)]).any():
            continue
        bmax = np.fmax.accumulate(np.nan_to_num(bh, nan=-np.inf))
        bmin = np.fmin.accumulate(np.nan_to_num(bl, nan=np.inf))
        atr = float(A.atr[d])
        nb = win // 5
        cands = []
        for side in (-1, 1):
            for i in range(len(wmods)):
                swept = ah[i] > onh_a if side == -1 else al[i] < onl_a
                held = bmax[i] <= onh_b if side == -1 else bmin[i] >= onl_b
                if swept and not held:
                    break                                  # B also through: no SMT this side today
                if swept and held:
                    for j in range(i + 1, min(i + 1 + nb, len(cmods))):
                        if np.isnan(ac[j]):
                            break
                        still = bmax[j] <= onh_b if side == -1 else bmin[j] >= onl_b
                        if not still:
                            break
                        back = ac[j] < onh_a if side == -1 else ac[j] > onl_a
                        if back:
                            ref = ac[j]
                            ext = np.nanmax(ah[i:j + 1]) + A.tick if side == -1 else np.nanmin(al[i:j + 1]) - A.tick
                            if side == -1:
                                stop = max(ext, ref + 0.10 * atr)
                            else:
                                stop = min(ext, ref - 0.10 * atr)
                            dist = abs(ref - stop)
                            tgt = ref + side * 2 * dist
                            cands.append((int(at[j]) + 300, side, stop, tgt, np.nan, qty_for(dist, A.pv)))
                            break
                    break
        if cands:
            rows.append(min(cands, key=lambda x: x[0]))
    return sig_frame(rows)


# ------------------------------------------------------------------------------------------------ L2 lead-lag residual catch-up
RMODS = list(range(575, 960, 5))            # bar starts whose close-to-close return is inside RTH (09:35..15:55 bars)


def rth_returns(A, B):
    days = A.days.intersection(B.days)
    out = {}
    for d in days:
        ca = A.row("close", d, [570] + RMODS)
        cb = B.row("close", d, [570] + RMODS)
        sa, sb = A.row("seg", d, [570, 955]), B.row("seg", d, [570, 955])
        if np.isnan(ca).any() or np.isnan(cb).any() or sa[0] != sa[1] or sb[0] != sb[1]:
            continue
        out[d] = (np.diff(np.log(ca)), np.diff(np.log(cb)))
    return out


def l2(A, B, z=2.0, R=None, form=20):
    R = R if R is not None else rth_returns(A, B)
    keys = sorted(R)
    rows = []
    for n, d in enumerate(keys):
        if n < form or np.isnan(A.atr.get(d, np.nan)):
            continue
        fa = np.concatenate([R[k][0] for k in keys[n - form:n]])
        fb = np.concatenate([R[k][1] for k in keys[n - form:n]])
        vb = fb.var()
        if vb <= 0:
            continue
        beta = np.cov(fa, fb, bias=True)[0, 1] / vb
        c3s = []
        for k in keys[n - form:n]:
            e = R[k][0] - beta * R[k][1]
            c3s.append(np.convolve(e, np.ones(3), "valid"))
        sd3 = np.concatenate(c3s).std()
        if sd3 <= 0:
            continue
        e = R[d][0] - beta * R[d][1]
        c3 = np.convolve(e, np.ones(3), "valid")          # c3[k] = e[k]+e[k+1]+e[k+2], ends at RMODS[k+2]
        hi, lo, cl, tt = (A.row(c, d, RMODS) for c in ("high", "low", "close", "t"))
        atr = float(A.atr[d])
        for k in range(len(c3)):
            m_i = k + 2
            m = RMODS[m_i]
            if not (595 <= m <= 925):
                continue
            zz = c3[k] / sd3
            if abs(zz) < z:
                continue
            side = 1 if zz <= -z else -1
            ref = cl[m_i]
            if side == 1:
                stop = min(np.min(lo[m_i - 2:m_i + 1]) - A.tick, ref - 0.10 * atr)
            else:
                stop = max(np.max(hi[m_i - 2:m_i + 1]) + A.tick, ref + 0.10 * atr)
            dist = abs(ref - stop)
            t0 = int(tt[m_i]) + 300
            rows.append((t0, side, stop, np.nan, t0 + 900, qty_for(dist, A.pv)))
    return sig_frame(rows)


def diag(A, B, R, lag=6):
    """OLS rA(t) ~ 1 + rB(t-1) + rA(t-1) (within day), Newey-West t, per period."""
    out = {}
    for name, a, zt in H.PERIODS:
        Y, X1, X2 = [], [], []
        for d, (ra, rb) in R.items():
            if not (pd.Timestamp(a) <= d <= pd.Timestamp(zt)):
                continue
            Y.append(ra[1:]); X1.append(rb[:-1]); X2.append(ra[:-1])
        if not Y:
            continue
        y = np.concatenate(Y)
        X = np.column_stack([np.ones(len(y)), np.concatenate(X1), np.concatenate(X2)])
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        u = y - X @ b
        XtXi = np.linalg.inv(X.T @ X)
        Xu = X * u[:, None]
        S = Xu.T @ Xu
        for L in range(1, lag + 1):
            w = 1 - L / (lag + 1)
            G = Xu[L:].T @ Xu[:-L]
            S += w * (G + G.T)
        se = np.sqrt(np.diag(XtXi @ S @ XtXi))
        out[name] = {"n": int(len(y)), "b_other_lag1": float(b[1]), "t_other_lag1": round(float(b[1] / se[1]), 2),
                     "b_own_lag1": float(b[2]), "t_own_lag1": round(float(b[2] / se[2]), 2),
                     "corr_same_bar": round(float(np.corrcoef(y, np.concatenate([r[1][1:] for d, r in R.items()
                                                                                    if pd.Timestamp(a) <= d <= pd.Timestamp(zt)]))[0, 1]), 3)}
    return out


# ------------------------------------------------------------------------------------------------ L3 overnight ratio, two-leg spread
SMODS = list(range(575, 960, 5))


def l3_table(N, E):
    days = N.days.intersection(E.days)
    rows = []
    prev = None
    for d in days:
        no, eo = N.row("open", d, [570, 575]), E.row("open", d, [570, 575])
        nc, ec = N.row("close", d, SMODS), E.row("close", d, SMODS)
        ns, es = N.row("seg", d, [570, 955]), E.row("seg", d, [570, 955])
        ok = not (np.isnan(no).any() or np.isnan(eo).any() or np.isnan(nc).any() or np.isnan(ec).any()
                  or ns[0] != ns[1] or es[0] != es[1])
        rec = {"day": d, "ok": ok}
        if ok:
            rec.update(t=int(N.row("t", d, [575])[0]), n_e=no[1], e_e=eo[1], nc=nc, ec=ec,
                       sret=math.log(nc[-1] / no[1]) - math.log(ec[-1] / eo[1]))
            if prev is not None and prev["ok"] and prev["nseg"] == ns[0] and prev["eseg"] == es[0]:
                rec["g"] = (math.log(no[0] / eo[0])) - (math.log(prev["n955"] / prev["e955"]))
            rec.update(nseg=ns[1], eseg=es[1], n955=nc[-1], e955=ec[-1])
        rows.append(rec)
        prev = rec
    return rows


def l3(tab, z=2.0, mirror=False, form=20, side_override=None, day_override=None):
    """Two-leg simulation. side_override / day_override are for the placebos."""
    gs, ss = [], []
    cand = []
    for rec in tab:
        if not rec["ok"]:
            continue
        g_hist = [x for x in gs if not np.isnan(x)][-form:]   # last 20 sessions WITH a value (a holiday gap must not blank 20 days)
        s_hist = ss[-form:]
        if len(g_hist) >= form and len(s_hist) >= form and "g" in rec:
            sdg, sgd = float(np.std(g_hist)), float(np.std(s_hist))
            if sdg > 0 and sgd > 0:
                cand.append((rec, rec["g"] / sdg, sgd))
        gs.append(rec.get("g", np.nan))
        ss.append(rec["sret"])
    trades = []
    sigs = [(rec, zz, sgd) for rec, zz, sgd in cand if abs(zz) >= z]
    if day_override is not None:
        pool = {c[0]["day"]: c for c in cand}
        sigs = [(pool[dd][0], (z if s > 0 else -z), pool[dd][2]) for dd, s in day_override]
    for k, (rec, zz, sgd) in enumerate(sigs):
        side = -1 if zz >= z else 1                       # fade: z >= +2 -> short the spread
        if mirror:
            side = -side
        if side_override is not None:
            side = side_override[k]
        stop_r = 1.5 * sgd
        notional = RISK / stop_r
        qn = max(1, min(MAXQ, round(notional / (rec["n_e"] * 2.0))))
        qe = max(1, min(MAXQ, round(notional / (rec["e_e"] * 5.0))))
        sr = side * (np.log(rec["nc"] / rec["n_e"]) - np.log(rec["ec"] / rec["e_e"]))
        hit = np.flatnonzero(sr[:-1] <= -stop_r)
        j = int(hit[0]) if len(hit) else len(sr) - 1
        why = "STOP" if len(hit) else "EOD"
        nx, ex = rec["nc"][j], rec["ec"][j]
        un = qn * 2.0 * (nx - rec["n_e"]) * side - qn * (1.90 + 2 * 0.25 * 2.0)
        ue = qe * 5.0 * (ex - rec["e_e"]) * (-side) - qe * (1.90 + 2 * 0.25 * 5.0)
        plan = stop_r * (qn * rec["n_e"] * 2.0 + qe * rec["e_e"] * 5.0) / 2
        trades.append({"day": rec["day"], "entry_t": rec["t"], "side": side, "z": round(zz, 2), "qn": qn, "qe": qe, "reason": why,
                       "usd_nq": un, "usd_es": ue, "usd": un + ue, "r": (un + ue) / plan if plan > 0 else np.nan,
                       "risk_pts": np.nan, "qty": qn + qe})
    tr = pd.DataFrame(trades)
    return tr, cand


def l3_placebo(tab, tr, cand, mode, n=NPLAC, seed=7):
    rng = np.random.default_rng(seed)
    act = float(tr["usd"].sum()) if len(tr) else 0.0
    null = []
    days_all = [c[0]["day"] for c in cand]
    for _ in range(n):
        if mode == "direction":
            t2, _c = l3(tab, side_override=list(rng.choice([-1, 1], len(tr))))
        else:
            pick = rng.choice(len(days_all), len(tr), replace=False)
            sides = list(-tr["side"].to_numpy()) if len(tr) else []      # sign of z (fade side = -sign)
            t2, _c = l3(tab, day_override=[(days_all[p], s) for p, s in zip(pick, sides)])
        null.append(float(t2["usd"].sum()) if len(t2) else 0.0)
    null = np.array(null)
    return {"mode": mode, "actual": round(act, 2), "null_mean": round(float(null.mean()), 2),
            "p": round(float((1 + (null >= act).sum()) / (n + 1)), 4), "n": n}


# ------------------------------------------------------------------------------------------------ L4 both break together at PDH / PDL
def l4(A, B, end=720, control=False):
    rows = []
    mods = list(range(570, end, 5))
    days = A.days.intersection(B.days)
    for d in days:
        pha, pla, phb, plb = A.ph.get(d), A.pl.get(d), B.ph.get(d), B.pl.get(d)
        atr = A.atr.get(d, np.nan)
        if any(pd.isna(x) for x in (pha, pla, phb, plb, atr)):
            continue
        ac, ah, al, at = (A.row(c, d, mods) for c in ("close", "high", "low", "t"))
        bc = B.row("close", d, mods)
        b_up = np.fmax.accumulate(np.nan_to_num(bc, nan=-np.inf)) > phb
        b_dn = np.fmin.accumulate(np.nan_to_num(bc, nan=np.inf)) < plb
        dead_up = dead_dn = False
        for i in range(len(mods)):
            if np.isnan(ac[i]):
                continue
            sig = None
            if not dead_up and ac[i] > pha:
                if control or b_up[i]:
                    sig = 1
                else:
                    dead_up = True
            if sig is None and not dead_dn and ac[i] < pla:
                if control or b_dn[i]:
                    sig = -1
                else:
                    dead_dn = True
            if sig is not None:
                ref = ac[i]
                stop = min(al[i] - A.tick, ref - 0.10 * atr) if sig == 1 else max(ah[i] + A.tick, ref + 0.10 * atr)
                dist = abs(ref - stop)
                rows.append((int(at[i]) + 300, sig, stop, ref + sig * 2 * dist, np.nan, qty_for(dist, A.pv)))
                break
            if dead_up and dead_dn:
                break
    return sig_frame(rows)


# ------------------------------------------------------------------------------------------------ measures
def sim(sig, sym):
    if len(sig) == 0:
        return pd.DataFrame(columns=["day", "usd", "r", "entry_t"])
    sig = sig.copy()
    if sig["exit_time"].isna().all():
        sig = sig.drop(columns=["exit_time"])
    if sig["target"].isna().all():
        sig = sig.drop(columns=["target"])
    tr = H.simulate(sig, sym, eod_mod=15 * 60 + 55, one_at_a_time=True)
    if len(tr):
        tr["r"] = tr["usd"] / (tr["qty"] * tr["risk_pts"] * H.pv_of(sym))
    return tr


def period_rows(tr, sym="ES"):
    if len(tr) == 0:
        return []
    st = H.stats(tr, sym=sym)
    out = []
    for name, *_ in H.PERIODS:
        x = st.loc[name]
        out.append({"name": name, "trades": int(x["trades"]), "per_week": float(x["tr_wk"]),
                    "pf": None if pd.isna(x["PF"]) else float(x["PF"]), "net": float(x["net$"]), "usd_month": float(x["$/mo"]),
                    "max_dd": float(x["maxDD$"]), "win_pct": None if pd.isna(x["win%"]) else float(x["win%"])})
    return out


def all_row(tr):
    if len(tr) == 0:
        return {}
    st = H.stats(tr, sym="ES")
    return {k: (None if pd.isna(v) else float(v)) for k, v in st.loc["ALL"].items()}


def month_share(tr):
    if len(tr) == 0 or tr["usd"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tr["usd"].sum()), 3)


def evals(tr):
    if len(tr) == 0:
        return {}
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"]).dt.strftime("%Y-%m-%d")
    out = {}
    for (name, _, _), (ename, _, _) in zip(H.PERIODS, EVS.PERIODS):
        if name.startswith("2021"):
            continue                                       # ES rules: no trades before 2025-04, rolling starts would be void
        x = t[["day", "entry_t", "r"]].dropna()
        e50 = EVS.eval_sim(x, ename, target=3000, max_loss=2000, soft=1000, room_f=1.0, cap=RISK)
        e25 = EVS.eval_sim(x, ename, target=1500, max_loss=1000, soft=600, room_f=1.0, cap=RISK)
        er = EVS.eval_sim(x, ename, target=1500, max_loss=1000, soft=500, room_f=1.0, cap=RISK)
        out[name] = {"p50k": e50.get("pass"), "days50k": e50.get("med_days"), "p25k": e25.get("pass"),
                     "days25k": e25.get("med_days"), "p_rapid25k": er.get("pass"), "days_rapid25k": er.get("med_days")}
    return out


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else float("nan"))


def dly(tr):
    return H.daily(tr, sym="ES", start="2025-04-14") if len(tr) else None


def judge(r, prs, pdir, ptim, dsr, es1, neigh, ms, tr):
    why = []
    y26 = tr[pd.to_datetime(tr["day"]) >= "2026-01-01"]["usd"].to_numpy(float) if len(tr) else np.array([])
    strong_p = len(prs) == 4 and all(p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF for p in prs)
    if not strong_p:
        bad = [f"{p['name']} net {p['net']:+,.0f} PF {p['pf']}" for p in prs if not (p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF)]
        why.append("net<=0 or PF<1.15 in " + ("; ".join(bad) or "no trades"))
    if not QUICK and not (pdir["p"] < 0.05 and ptim["p"] < 0.05):
        why.append(f"placebo p side {pdir['p']} / time {ptim['p']}")
    if dsr is None or not dsr >= 0.95:
        why.append(f"DSR {dsr}")
    if es1 is not None and not es1 > 0:
        why.append(f"ES check 2025-04..12 net {es1:+,.0f}")
    for n_ in neigh:
        v = n_["periods"][0]["net"] if n_["periods"] else None
        if not (v is not None and v > 0):
            why.append(f"neighbour {n_['params']} 2025-04..12 net {v}")
    if ms is None or ms > 0.40:
        why.append(f"top month share {ms}")
    why.append("PARTIAL: 2021-10..2025-03 not testable (no ES data)")
    all_pos = len(prs) == 4 and all(p["net"] > 0 and p["trades"] > 0 for p in prs)
    nb_ok = all(n_["periods"] and n_["periods"][0]["net"] > 0 for n_ in neigh)
    watch = (all_pos and (prs[0]["pf"] or 0) >= 1.10 and len(y26) and pf(y26) >= 1.10 and nb_ok and not QUICK
             and min(pdir["p"], ptim["p"]) < 0.10)
    real = [w for w in why if not w.startswith("PARTIAL")]
    verdict = "STRONG" if not real else ("WATCH" if watch else "FAIL")
    if verdict == "STRONG":
        verdict = "STRONG (PARTIAL: needs the 2021-25 ES re-run)"
    r["pf_2026"] = round(pf(y26), 3) if len(y26) else None
    return verdict, "; ".join(why)


RULES = [
    ("L1", "SMT divergence at the overnight (Globex) high / low, NY AM, reclaim confirm",
     "ICT 'Smart Money Technique' divergence; Dow/Hamilton non-confirmation (Rhea 1932), level = overnight extreme",
     l1, {"win": 30}, [{"win": 15}, {"win": 60}]),
    ("L2", "ES leads NQ: 15-minute residual catch-up (NQ fades its residual vs ES)",
     "Hasbrouck 1995 JF price discovery (ES as leader); Avellaneda & Lee 2010 residual reversion",
     l2, {"z": 2.0}, [{"z": 1.5}, {"z": 2.5}]),
    ("L4", "Both break together: prior-day high / low breakout only when ES also broke",
     "Murphy 1991 'Intermarket Technical Analysis' confirmation; Dow confirmation",
     l4, {"end": 720}, [{"end": 660}, {"end": 780}]),
]


def run_harness_rule(G, rid, name, src, fn, kw, nbs, extra=None, R=None):
    N_, E_ = G["NQ"], G["ES"]
    k2 = dict(kw)
    if R is not None:
        k2["R"] = R["NQ"]
    sig = fn(N_, E_, **k2)
    tr = sim(sig, "NQ")
    tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
    prs = period_rows(tr)
    pdir = H.placebo(sig.drop(columns=[c for c in ("target", "exit_time") if sig[c].isna().all()]), "NQ", NPLAC, "direction",
                     sim_kw={"eod_mod": 955, "one_at_a_time": True}) if not QUICK else {"p": None}
    ptim = H.placebo(sig.drop(columns=[c for c in ("target", "exit_time") if sig[c].isna().all()]), "NQ", NPLAC, "time",
                     sim_kw={"eod_mod": 955, "one_at_a_time": True}) if not QUICK else {"p": None}
    dsr = H.deflated_sharpe(dly(tr), N_VARIANTS).get("dsr") if len(tr) else None
    neigh = []
    for k in nbs:
        k3 = dict(k)
        if R is not None:
            k3["R"] = R["NQ"]
        tn = sim(fn(N_, E_, **k3), "NQ")
        neigh.append({"params": k, "variants": 1, "periods": period_rows(tn)})
    k4 = dict(kw)
    if R is not None:
        k4["R"] = R["ES"]
    tr_es = sim(fn(E_, N_, **k4), "ES")
    tr_es.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
    pes = period_rows(tr_es)
    es1 = pes[0]["net"] if pes else 0.0
    ms = month_share(tr)
    r = {"id": rid, "name": name, "source": src, "family": FAMILY, "prereg": PREREG,
         "data": "NQ + ES 5m 2025-04-14..2026-12-17 (ES starts 2025-04-14); $250 risk a trade, size follows the stop (max 20 micros)",
         "params": kw, "neighbours": neigh, "variants": 3 + (1 if extra else 0), "periods": prs,
         "es": {"periods": pes, "trades": int(len(tr_es))},
         "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
         "eval": evals(tr).get("2026H1", {}), "eval_by_period": evals(tr),
         "corr_live": H.corr_with_current(dly(tr)) if len(tr) else {}, "all": all_row(tr), "prop_note": PROP,
         "partial": "2021-25 slot = 2025-04-14..2025-12-31 only"}
    r["verdict"], r["why"] = judge(r, prs, pdir, ptim, dsr, es1, neigh, ms, tr)
    if extra:
        ctrl = sim(fn(N_, E_, **extra), "NQ")
        r["control"] = {"params": extra, "periods": period_rows(ctrl)}
    print(rid, r["verdict"], r["why"], flush=True)
    if len(tr):
        print(H.report(tr, title=f"{rid} NQ ($250 risk)", sym="ES"), flush=True)
    return r


def run_l3(G):
    tab = l3_table(G["NQ"], G["ES"])
    tr, cand = l3(tab, z=2.0)
    tr.to_csv(os.path.join(HERE, "trades_L3_spread.csv"), index=False)
    prs = period_rows(tr)
    pdir = l3_placebo(tab, tr, cand, "direction") if not QUICK else {"p": None}
    ptim = l3_placebo(tab, tr, cand, "time") if not QUICK else {"p": None}
    dsr = H.deflated_sharpe(dly(tr), N_VARIANTS).get("dsr") if len(tr) else None
    neigh = [{"params": {"z": z}, "variants": 1, "periods": period_rows(l3(tab, z=z)[0])} for z in (1.5, 2.5)]
    mir = l3(tab, z=2.0, mirror=True)[0]
    legs = {}
    for leg in ("usd_nq", "usd_es"):
        t2 = tr.copy()
        if len(t2):
            t2["usd"] = t2[leg]
        legs[leg] = period_rows(t2)
    ms = month_share(tr)
    r = {"id": "L3", "name": "Overnight NQ/ES relative move z at the RTH open, fade, two-leg dollar-neutral spread",
         "source": "Gatev, Goetzmann & Rouwenhorst 2006 RFS (open at 2 sigma); relative-value fade of the overnight NQ/ES move",
         "family": FAMILY, "prereg": PREREG,
         "data": "NQ + ES 5m 2025-04-14..2026-12-17; legs MNQ + MES, $250 at the 1.5 sigma spread stop",
         "params": {"z": 2.0}, "neighbours": neigh, "variants": 4, "periods": prs,
         "continuation_mirror": {"params": {"z": 2.0, "mirror": True}, "periods": period_rows(mir)},
         "es": {"note": "two-leg trade: ES check n/a; legs shown", "nq_leg": legs["usd_nq"], "es_leg": legs["usd_es"]},
         "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
         "eval": evals(tr).get("2026H1", {}), "eval_by_period": evals(tr),
         "corr_live": H.corr_with_current(dly(tr)) if len(tr) else {}, "all": all_row(tr),
         "prop_note": PROP + "; holds MNQ and MES at once in opposite directions = a cross-market spread, check MFFU's hedging rule "
                             "(docs/ACCOUNT_RULES.md) before any use",
         "partial": "2021-25 slot = 2025-04-14..2025-12-31 only"}
    r["verdict"], r["why"] = judge(r, prs, pdir, ptim, dsr, None, neigh, ms, tr)
    print("L3", r["verdict"], r["why"], flush=True)
    if len(tr):
        print(H.report(tr, title="L3 spread ($250 risk)", sym="ES"), flush=True)
    return r


def main():
    G = {s: Grid(s) for s in ("NQ", "ES")}
    R = {"NQ": rth_returns(G["NQ"], G["ES"]), "ES": rth_returns(G["ES"], G["NQ"])}
    dg = {"NQ_on_ES_lag": diag(G["NQ"], G["ES"], R["NQ"]), "ES_on_NQ_lag": diag(G["ES"], G["NQ"], R["ES"])}
    json.dump(dg, open(os.path.join(HERE, "diag.json"), "w"), indent=1)
    print("diagnostic", json.dumps(dg, indent=1), flush=True)
    results = []
    for rid, name, src, fn, kw, nbs in RULES:
        extra = {"end": 720, "control": True} if rid == "L4" else None
        results.append(run_harness_rule(G, rid, name, src, fn, kw, nbs, extra=extra, R=R if rid == "L2" else None))
    results.insert(2, run_l3(G))
    json.dump(results, open(os.path.join(HERE, "results.json" if not QUICK else "results_quick.json"), "w"), indent=1, default=str)
    md = ["| id | rule | PF P1* / P2 / P3 / fresh | net $ P1* / P2 / P3 / fresh | tr/wk | $/mo ALL | maxDD ALL | p side / time | DSR | ES check P1* | neighbours P1* | top month | 50K / 25K / Rapid pass % (H1) | corr LIT / ATLAS | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        P = r["periods"]
        e = r["eval"]
        esp = r["es"].get("periods") or []
        es_txt = f"{esp[0]['net']:+,.0f} ({esp[0]['pf']})" if esp else "n/a (spread)"
        md.append(f"| {r['id']} | {r['name']} | " + " / ".join(f"{p['pf']}" for p in P) + " | " + " / ".join(f"{p['net']:+,.0f}" for p in P)
                  + " | " + " / ".join(f"{p['per_week']:.1f}" for p in P) + f" | {r['all'].get('$/mo', 0):+,.0f} | {r['all'].get('maxDD$', 0):,.0f} | "
                  f"{r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {es_txt} | "
                  + " / ".join(f"{n['periods'][0]['net']:+,.0f}" if n["periods"] else "n/a" for n in r["neighbours"]) + f" | {r['month_share_max']} | "
                  f"{e.get('p50k')} / {e.get('p25k')} / {e.get('p_rapid25k')} | {r['corr_live'].get('lit_usd')} / {r['corr_live'].get('atlas_usd')} | "
                  f"{r['verdict']} |")
    extra = []
    for r in results:
        if "control" in r:
            extra.append(f"- L4 control (no ES condition) net P1*/P2/P3/fresh: " + " / ".join(f"{p['net']:+,.0f} (PF {p['pf']})" for p in r["control"]["periods"]))
        if "continuation_mirror" in r:
            extra.append(f"- L3 continuation mirror net: " + " / ".join(f"{p['net']:+,.0f} (PF {p['pf']})" for p in r["continuation_mirror"]["periods"]))
    open(os.path.join(HERE, "results.md" if not QUICK else "results_quick.md"), "w").write(
        "P1* = 2025-04-14..2025-12-31 (ES data starts there; 2021-25 not testable)\n\n" + "\n".join(md) + "\n\n" + "\n".join(extra)
        + "\n\nWhy:\n" + "\n".join(f"- {r['id']}: {r['why']}" for r in results) + "\n")
    print("\n".join(md + extra))


if __name__ == "__main__":
    main()
