"""Foundry wave 2 lane S-VOLUME: VSA / Wyckoff / volume breakout, exactly as PREREG.md (commit 0b2ec2e1). Paper research only.

    python research/foundry/s-volume/run.py           # NQ + ES, full gauntlet, 200 placebo draws, + the 1m VAP second look
    python research/foundry/s-volume/run.py --quick   # 50 placebo draws (plumbing check)
The 1m second look uses H.load_bars(sym, "1m"): 2026 only today; the full 2021-25 NinjaTrader 1m when it is built (same command).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

TICK = 0.25
PV = {"NQ": 2.0, "ES": 5.0}
RISK_USD, QMAX, COMM = 250.0, 40, 1.90
N_VARIANTS = 24
SIM = {"one_at_a_time": True}
HOLD_DAYS = 10

RULES = {  # id: (name, tf, main, (down, up), source)
    "W1": ("No demand / no supply, 5m", "5m", 2, (1, 3), "Tom Williams, Master the Markets (VSA): no demand / no supply bar, confirmed by the next bar"),
    "W2": ("No demand / no supply, daily", "1d", 2, (1, 3), "Tom Williams, Master the Markets (VSA), daily chart"),
    "W3": ("Climax / stopping volume, 5m", "5m", 2.0, (1.5, 2.5), "Tom Williams, Master the Markets: selling climax / stopping volume, buying climax"),
    "W3D": ("Climax / stopping volume, daily", "1d", 2.0, (1.5, 2.5), "Tom Williams, Master the Markets, daily chart"),
    "W4": ("Wyckoff spring / upthrust, daily range", "1d", 20, (10, 30), "Wyckoff course; Pruden, The Three Skills of Top Trading; Weis, Trades About to Happen"),
    "W5": ("Volume breakout, 5m", "5m", 2.0, (1.5, 2.5), "O'Neil (breakout on volume above average); Wyckoff sign of strength"),
    "W5D": ("Volume breakout, daily", "1d", 1.5, (1.25, 2.0), "O'Neil, How to Make Money in Stocks: breakout on volume 40-50% above average"),
}


# ================================================================================ frames
def rth_frame(sym):
    b = H.load_bars(sym, "5m")
    r = b[(b["mod"] >= 570) & (b["mod"] <= 955)].copy()
    return r


def daily_frame(sym):
    d = H.load_bars(sym, "1d").copy()
    d = d[d["volume"] > 0]
    return d


def feats(df):
    o, h, l, c, v = (df[k].astype(float) for k in ("open", "high", "low", "close", "volume"))
    rng = h - l
    f = pd.DataFrame(index=df.index)
    f["o"], f["h"], f["l"], f["c"], f["v"], f["rng"] = o, h, l, c, v, rng
    f["pc"] = c.shift(1)
    f["avgV"] = v.shift(1).rolling(20).mean()
    f["avgR"] = rng.shift(1).rolling(20).mean()
    f["sma"] = c.rolling(20).mean()
    f["cl"] = np.where(rng > 0, (c - l) / rng.replace(0, np.nan), 0.5)
    return f


def qty_for(risk_pts, sym):
    if risk_pts <= 0:
        return 0
    q = int(250.0 // (risk_pts * PV[sym] + COMM))
    return max(1, min(QMAX, q))


# ================================================================================ signals
def _intraday_rows(sym, f, cond_long, cond_short, stop_long, stop_short, sig_idx_shift=0, tgt_r=2.0):
    """cond arrays on the RTH frame; signal known at bar (i + sig_idx_shift) close. One trade per day per side."""
    idx = f.index
    mod = idx.hour * 60 + idx.minute
    day = (idx + pd.Timedelta(hours=6)).normalize()
    out, seen = [], set()
    n = len(f)
    C = f["c"].to_numpy()
    for side, cond, stp in ((1, cond_long, stop_long), (-1, cond_short, stop_short)):
        for i in np.flatnonzero(cond):
            if not (585 <= mod[i] <= 895):
                continue
            j = i + sig_idx_shift
            if j >= n or day[j] != day[i]:
                continue
            key = (day[i], side)
            if key in seen:
                continue
            sp = stp[i]
            ref = C[j]
            risk = (ref - sp) * side
            if not np.isfinite(sp) or risk < 4 * TICK:
                continue
            seen.add(key)
            t_known = idx[j] + pd.Timedelta(minutes=5)
            ex = day[i].tz_localize(None) if day[i].tzinfo else day[i]
            ex_t = pd.Timestamp(day[i].date()).tz_localize(H.ET) + pd.Timedelta(hours=15, minutes=55)
            out.append({"time": t_known, "side": side, "stop": sp, "target_pts": tgt_r * risk, "exit_time": ex_t,
                        "qty": qty_for(risk, sym), "bar": idx[i]})
    s = pd.DataFrame(out)
    return s.sort_values("time").reset_index(drop=True) if len(s) else s


def _daily_rows(sym, f, cond_long, cond_short, stop_long, stop_short, sig_idx_shift=0, target_long=None, target_short=None):
    idx = f.index
    dates = list(idx)
    n = len(f)
    C = f["c"].to_numpy()
    out = []
    for side, cond, stp, tg in ((1, cond_long, stop_long, target_long), (-1, cond_short, stop_short, target_short)):
        for i in np.flatnonzero(cond):
            j = i + sig_idx_shift
            if j + 1 >= n:
                continue
            sp = stp[i]
            ref = C[j]
            risk = (ref - sp) * side
            if not np.isfinite(sp) or risk < 4 * TICK:
                continue
            ent = pd.Timestamp(dates[j + 1].date()).tz_localize(H.ET) + pd.Timedelta(hours=9, minutes=30)
            k = min(j + 1 + HOLD_DAYS, n - 1)
            ex = pd.Timestamp(dates[k].date()).tz_localize(H.ET) + pd.Timedelta(hours=9, minutes=30)
            if k == j + 1:
                ex = ent + pd.Timedelta(days=HOLD_DAYS * 7 / 5)
            row = {"time": ent, "side": side, "stop": sp, "exit_time": ex, "qty": qty_for(risk, sym), "bar": dates[i]}
            if tg is None:
                row["target_pts"] = 2.0 * risk
            else:
                t = tg[i]
                if not np.isfinite(t) or (t - ref) * side <= 0:
                    continue
                row["target"] = t
            out.append(row)
    s = pd.DataFrame(out)
    return s.sort_values("time").reset_index(drop=True) if len(s) else s


def build(sym, rule, p, frames):
    tf = RULES[rule][1]
    f = frames[(sym, tf)]
    rows = _intraday_rows if tf == "5m" else _daily_rows
    o, h, l, c, v = (f[k].to_numpy() for k in ("o", "h", "l", "c", "v"))
    pc, avgV, avgR, sma, cl = (f[k].to_numpy() for k in ("pc", "avgV", "avgR", "sma", "cl"))
    rng = h - l
    nh, nl = np.roll(h, -1), np.roll(l, -1)
    nc = np.roll(c, -1)
    nc[-1] = np.nan
    if rule in ("W1", "W2"):
        K = int(p)
        vmin = pd.concat([f["v"].shift(k) for k in range(1, K + 1)], axis=1).min(axis=1).to_numpy()
        narrow = rng < avgR
        low_v = v < vmin
        nd = (c > pc) & narrow & (cl <= 0.5) & low_v & (c < sma) & (nc < l)          # confirmed by next bar close < ND low
        ns = (c < pc) & narrow & (cl >= 0.5) & low_v & (c > sma) & (nc > h)
        stop_s = np.maximum(h, nh) + TICK
        stop_l = np.minimum(l, nl) - TICK
        return rows(sym, f, ns, nd, stop_l, stop_s, sig_idx_shift=1)
    if rule in ("W3", "W3D"):
        M = float(p)
        ll20 = f["l"].rolling(20).min().to_numpy()
        hh20 = f["h"].rolling(20).max().to_numpy()
        big = (v >= M * avgV) & (rng >= 1.5 * avgR)
        sc = big & (l <= ll20) & (cl >= 0.5)
        bc = big & (h >= hh20) & (cl <= 0.5)
        return rows(sym, f, sc, bc, l - TICK, h + TICK)
    if rule == "W4":
        N = int(p)
        rl = f["l"].shift(1).rolling(N).min().to_numpy()
        rh = f["h"].shift(1).rolling(N).max().to_numpy()
        lowv = v < avgV
        spring = (l < rl) & (c > rl) & lowv
        upthr = (h > rh) & (c < rh) & lowv
        return rows(sym, f, spring, upthr, l - TICK, h + TICK, target_long=rh, target_short=rl)
    if rule in ("W5", "W5D"):
        M = float(p)
        hh = f["h"].shift(1).rolling(20).max().to_numpy()
        ll = f["l"].shift(1).rolling(20).min().to_numpy()
        vol = v >= M * avgV
        lo = (c > hh) & vol & (cl >= 0.5)
        sh = (c < ll) & vol & (cl <= 0.5)
        return rows(sym, f, lo, sh, l - TICK, h + TICK)
    raise KeyError(rule)


# ================================================================================ gauntlet pieces
def sim(sig, sym):
    if not len(sig):
        return pd.DataFrame(columns=["day", "usd", "r", "entry_t"])
    return H.simulate(sig.drop(columns=["bar"]), sym, **SIM)


def eval_odds(tr, sym, target, maxloss, horizon=60):
    """Builder eval started on every trading day: pass = +target before the EOD-trailing floor (stops at start+100)."""
    days = pd.Index(sorted(set(H.load_bars(sym, "5m")["day"])))
    days = days[(days >= pd.Timestamp("2021-10-18")) & (days <= pd.Timestamp(H.END))]
    dly = tr.groupby("day")["usd"].sum().reindex(days, fill_value=0.0).to_numpy() if len(tr) else np.zeros(len(days))
    res = []
    for s in range(0, len(days) - horizon):
        bal, peak, ok = 0.0, 0.0, None
        for i in range(horizon):
            bal += dly[s + i]
            if bal >= target:
                ok = i + 1; break
            peak = max(peak, bal)
            if bal <= min(peak - maxloss, 100.0):
                ok = -1; break
        res.append(ok)
    p = np.mean([x is not None and x > 0 for x in res])
    d = [x for x in res if x is not None and x > 0]
    return round(float(p), 3), (float(np.median(d)) if d else None)


def period_rows(st):
    out = []
    if st is None or st.empty:
        return out
    for name in [p[0] for p in H.PERIODS]:
        x = st.loc[name]
        out.append({"name": name, "trades": int(x["trades"]), "per_week": float(x["tr_wk"]),
                    "pf": float(x["PF"]) if pd.notna(x["PF"]) else None, "net": float(x["net$"]),
                    "usd_month": float(x["$/mo"]), "max_dd": float(x["maxDD$"]),
                    "win_pct": float(x["win%"]) if pd.notna(x["win%"]) else None})
    return out


def month_share(tr):
    if not len(tr) or tr["usd"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tr["usd"].sum()), 3)


def pf_of(x):
    x = np.asarray(x, float)
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l), 2) if l > 0 else None


def run_rule(rule, frames, npl):
    name, tf, main, nb, src = RULES[rule]
    sym = "NQ"
    sig = build(sym, rule, main, frames)
    tr = sim(sig, sym)
    st = H.stats(tr, sym=sym) if len(tr) else None
    nbs = []
    for p in nb:
        t2 = sim(build(sym, rule, p, frames), sym)
        nbs.append({"param": p, "periods": period_rows(H.stats(t2, sym=sym) if len(t2) else None)})
    out = {"id": f"s-volume-{rule}", "name": name, "source": src, "family": "volume", "tf": tf,
           "data": f"NQ {tf} (TradingView NQ1!), sim on 5m bars", "params": {"main": main}, "neighbours": nbs, "variants": 3,
           "holds": "intraday, flat 15:55" if tf == "5m" else f"multi-day, up to {HOLD_DAYS} trading days (overnight + weekends)",
           "prop_note": "fits every MFFU account" if tf == "5m" else
           "needs overnight holds: no MFFU account allows it (intraday only, platform closes 16:10 ET)"}
    if st is None or len(tr) < 10:
        out.update({"periods": period_rows(st), "verdict": "FAIL", "tier": "FAIL", "why": f"{len(tr)} trades (< 10)"})
        return out, tr, sig
    out["periods"] = period_rows(st)
    s2 = sig.drop(columns=["bar"])
    pdir = H.placebo(s2, sym, npl, "direction", sim_kw=SIM)
    ptim = H.placebo(s2, sym, npl, "time", sim_kw=SIM)
    dly = H.daily(tr, sym=sym)
    ds = H.deflated_sharpe(dly, N_VARIANTS)
    # ES (second market, same rules, untouched)
    se = build("ES", rule, main, frames)
    te = sim(se, "ES")
    es_st = H.stats(te, sym="ES") if len(te) else None
    out["es"] = {"periods": period_rows(es_st), "trades": int(len(te)),
                 "net_2021_25": float(es_st.loc[H.PERIODS[0][0], "net$"]) if es_st is not None else 0.0,
                 "pf_2021_25": float(es_st.loc[H.PERIODS[0][0], "PF"]) if es_st is not None and pd.notna(es_st.loc[H.PERIODS[0][0], "PF"]) else None,
                 "net_all": float(te["usd"].sum()) if len(te) else 0.0, "note": "ES 5m/1d data start 2025-04-14: '2021-25' = Apr-Dec 2025"}
    p50, d50 = eval_odds(tr, sym, 3000, 2000)
    p25, d25 = eval_odds(tr, sym, 1500, 1000)
    d = pd.to_datetime(tr["day"])
    pf26 = pf_of(tr.loc[d >= "2026-01-01", "usd"])
    out.update({"placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": ds.get("dsr"),
                "month_share_max": month_share(tr), "pf_2026": pf26,
                "eval": {"p50k": p50, "days50k": d50, "p25k": p25, "days25k": d25},
                "corr_live": H.corr_with_current(dly)})
    # ---- tiers
    P = out["periods"]
    every_pos = all(p["trades"] > 0 and p["net"] > 0 for p in P)
    nb_ok = all(n["periods"] and n["periods"][0]["net"] > 0 for n in nbs)
    why = []
    for p in P:
        if p["trades"] == 0 or p["net"] <= 0 or (p["pf"] or 0) < H.SURVIVE_PF:
            why.append(f"{p['name']} PF {p['pf']} ${p['net']:,.0f}")
    if pdir["p"] >= 0.05 or ptim["p"] >= 0.05:
        why.append(f"placebo p {pdir['p']}/{ptim['p']}")
    if not (ds.get("dsr") or 0) >= 0.95:
        why.append(f"DSR {ds.get('dsr')}")
    if out["es"]["net_2021_25"] <= 0:
        why.append(f"ES 2025 ${out['es']['net_2021_25']:,.0f}")
    if not nb_ok:
        why.append("a neighbour loses 2021-25")
    ms = out["month_share_max"]
    if ms is None or ms > 0.40:
        why.append(f"month share {ms}")
    strong = not why
    watch = (every_pos and (P[0]["pf"] or 0) >= 1.10 and (pf26 or 0) >= 1.10
             and min(pdir["p"], ptim["p"]) < 0.10 and nb_ok)
    out["tier"] = "STRONG" if strong else ("WATCH" if watch else "FAIL")
    out["verdict"] = "SURVIVOR" if strong else "FAIL"
    out["why"] = "passes every gauntlet line" if strong else "; ".join(why)
    return out, tr, sig


# ================================================================================ 1m volume-at-price second look
def vap_look(rule, sig, tr_all, sym="NQ"):
    b1 = H.load_bars(sym, "1m")
    span = b1.attrs.get("span", "full")
    if not len(sig):
        return {"rule": rule, "note": "no signals"}
    m1 = b1[["high", "low", "close", "volume"]]
    keep = []
    for k, r in sig.iterrows():
        t0 = r["bar"]
        w = m1.loc[t0: t0 + pd.Timedelta(minutes=4)]
        if len(w) < 3 or w["volume"].sum() <= 0:
            keep.append(np.nan); continue
        hi, lo = w["high"].max(), w["low"].min()
        if hi <= lo:
            keep.append(np.nan); continue
        vw = float((w["close"] * w["volume"]).sum() / w["volume"].sum())
        pos = (vw - lo) / (hi - lo)
        if rule == "W5":
            ok = pos >= 0.5 if r["side"] == 1 else pos <= 0.5
        else:
            ok = pos < 0.5 if r["side"] == 1 else pos > 0.5
        keep.append(1.0 if ok else 0.0)
    s = sig.copy()
    s["vap"] = keep
    covered = s[s["vap"].notna()]
    base = sim(covered, sym)
    conf = sim(covered[covered["vap"] == 1.0], sym)
    def row(t):
        if not len(t):
            return {"trades": 0}
        x = t["usd"].to_numpy(float)
        return {"trades": int(len(t)), "pf": pf_of(x), "net": round(float(x.sum()), 0), "win_pct": round(100 * float((x > 0).mean()), 1)}
    return {"rule": f"{rule}-VAP", "span": span, "covered_signals": int(len(covered)),
            "without_confirm": row(base), "with_vap_confirm": row(conf),
            "note": "descriptive only (1m covers 2026 only) unless the full 1m history is present"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--rules", default=",".join(RULES))
    a = ap.parse_args(argv)
    npl = 50 if a.quick else 200
    frames = {}
    for sym in ("NQ", "ES"):
        frames[(sym, "5m")] = feats(rth_frame(sym))
        frames[(sym, "1d")] = feats(daily_frame(sym))
    res, vaps = [], []
    for rule in a.rules.split(","):
        o, tr, sig = run_rule(rule, frames, npl)
        res.append(o)
        P = o["periods"]
        print(f"{rule:4s} " + " | ".join(f"{x['name'][:8]} {x['trades']} PF {x['pf']} ${x['net']:,.0f}" for x in P)
              + f" | ES25 ${o.get('es', {}).get('net_2021_25', 0):,.0f} | p {o.get('placebo_p_side')}/{o.get('placebo_p_time')}"
              + f" dsr {o.get('dsr')} nb {[n['periods'][0]['net'] if n['periods'] else None for n in o['neighbours']]} -> {o['tier']}",
              flush=True)
        if rule in ("W1", "W3", "W5"):
            v = vap_look(rule, sig, tr)
            vaps.append(v)
            print("   ", v, flush=True)
            tr.to_csv(os.path.join(HERE, f"trades_{rule}_NQ.csv"), index=False)
        elif len(tr):
            tr.to_csv(os.path.join(HERE, f"trades_{rule}_NQ.csv"), index=False)
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(res, f, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    with open(os.path.join(HERE, "vap_2026.json"), "w") as f:
        json.dump(vaps, f, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    print("wrote results.json, vap_2026.json")


if __name__ == "__main__":
    main()
