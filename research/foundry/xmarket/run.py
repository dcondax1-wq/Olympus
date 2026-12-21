"""Foundry lane day-1221-f-xmarket: cross-market / relative value, the 7 strategies of PREREG.md (paper research only).

    python -X utf8 research/foundry/xmarket/run.py all            # every variant + gauntlet -> results.json
    python -X utf8 research/foundry/xmarket/run.py all --n 100    # fewer placebo draws (quick look)

Re-run on the PC's 5-year history: merge it into data/ES_5m.csv + data/ES_1d.csv (+ NQ) or point QUANT_DATA at a folder with
the merged NQ/ES/VIX/VXN files, then the same command. Rules and parameters are frozen by PREREG.md (commit c55c4b94).
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools.quant import harness as H  # noqa: E402

TICK = 0.25
N_VARIANTS = 22
OTHER = {"NQ": "ES", "ES": "NQ"}
FEAR = {"NQ": "VXN", "ES": "VIX"}


# ------------------------------------------------------------------ data helpers
def rth(sym):
    b = H.load_bars(sym, "5m")
    return b[b.rth & (b["mod"] < 955)][["open", "high", "low", "close", "t", "day", "mod"]].copy()


def pair_frame(a, b):
    """Aligned RTH 5m bars of a (traded) and b (other), bars starting 09:30..15:50."""
    A, B = rth(a), rth(b)
    j = A.join(B[["open", "high", "low", "close"]], rsuffix="_o", how="inner")
    return j


def et(day, mod):
    return pd.Timestamp(day) + pd.Timedelta(minutes=int(mod))


def daily_close(sym):
    return H.day_table(sym)


def fear(name):
    f = H.context_1d(name)["close"].astype(float)
    f.index = pd.to_datetime(f.index).normalize()
    return f


def next_day_map(days):
    days = list(days)
    return {d: days[i + 1] for i, d in enumerate(days[:-1])}


# ------------------------------------------------------------------ S1 GGR intraday
def s1(sym, k=2.0):
    j = pair_frame(sym, OTHER[sym])
    out, hist = [], []
    for day, g in j.groupby("day"):
        if g["mod"].iloc[0] != 570 or len(g) < 60:
            continue
        nA = g["close"] / g["open"].iloc[0] - 1
        nB = g["close_o"] / g["open_o"].iloc[0] - 1
        s = (nA - nB).to_numpy()
        mods = g["mod"].to_numpy()
        if len(hist) >= 20:
            sig_ = np.std(np.concatenate(hist[-20:]), ddof=1)
            low_sofar = g["low"].cummin().to_numpy()
            high_sofar = g["high"].cummax().to_numpy()
            for i in range(len(g)):
                cm = mods[i] + 5                                   # bar close minute
                if cm < 600 or cm > 900:
                    continue
                if abs(s[i]) >= k * sig_ and sig_ > 0:
                    side = 1 if s[i] < 0 else -1
                    stop = low_sofar[i] - TICK if side == 1 else high_sofar[i] + TICK
                    ex = 955
                    for q in range(i + 1, len(g)):
                        if np.sign(s[q]) != np.sign(s[i]):
                            ex = min(mods[q] + 5, 955)
                            break
                    out.append({"time": et(day, cm), "side": side, "stop": stop, "exit_time": et(day, ex)})
                    break
        hist.append(s[1:])                                         # closes 09:35..15:55
    return pd.DataFrame(out)


# ------------------------------------------------------------------ S2 ORB + confirmation
def s2(sym, orm=30, confirm=True):
    j = pair_frame(sym, OTHER[sym])
    out = []
    for day, g in j.groupby("day"):
        if g["mod"].iloc[0] != 570:
            continue
        o = g[g["mod"] < 570 + orm]
        if len(o) < orm // 5:
            continue
        hA, lA, hB, lB = o["high"].max(), o["low"].min(), o["high_o"].max(), o["low_o"].min()
        w = hA - lA
        dead = set()
        for _, r in g[(g["mod"] >= 570 + orm) & (g["mod"] + 5 <= 720)].iterrows():
            for side, brk in ((1, r["close"] > hA), (-1, r["close"] < lA)):
                if not brk or side in dead:
                    continue
                ok = (r["close_o"] > hB) if side == 1 else (r["close_o"] < lB)
                if confirm and not ok:
                    dead.add(side)
                    continue
                lvl = hA if side == 1 else lA
                out.append({"time": et(day, r["mod"] + 5), "side": side,
                            "stop": (lA - TICK) if side == 1 else (hA + TICK), "target": lvl + side * w,
                            "exit_time": et(day, 955)})
                break
            else:
                continue
            break
    return pd.DataFrame(out)


# ------------------------------------------------------------------ S3 Dow non-confirmation
def s3(sym, end_mod=720):
    j = pair_frame(sym, OTHER[sym])
    dA, dB = daily_close(sym), daily_close(OTHER[sym])
    out = []
    for day, g in j.groupby("day"):
        if g["mod"].iloc[0] != 570 or day not in dA.index or day not in dB.index:
            continue
        phA, plA, phB, plB = dA.at[day, "ph"], dA.at[day, "pl"], dB.at[day, "ph"], dB.at[day, "pl"]
        if any(pd.isna(x) for x in (phA, plA, phB, plB)):
            continue
        hB = g["high_o"].cummax().to_numpy()
        lB = g["low_o"].cummin().to_numpy()
        for i, (_, r) in enumerate(g.iterrows()):
            if r["mod"] + 5 > end_mod:
                break
            if r["high"] > phA and hB[i] < phB:
                st = r["high"] + TICK
                out.append({"time": et(day, r["mod"] + 5), "side": -1, "stop": st, "target_R": 2.0,
                            "exit_time": et(day, 955)})
                break
            if r["low"] < plA and lB[i] > plB:
                st = r["low"] - TICK
                out.append({"time": et(day, r["mod"] + 5), "side": 1, "stop": st, "target_R": 2.0,
                            "exit_time": et(day, 955)})
                break
    return pd.DataFrame(out)


# ------------------------------------------------------------------ S4 dual momentum (both legs)
def s4(_sym="NQ", months=12):
    n = int(round(months * 21))
    cA, cB = daily_close("NQ")["c"], daily_close("ES")["c"]
    days = cA.index.intersection(cB.index)
    cA, cB = cA.reindex(days), cB.reindex(days)
    dA, dB = daily_close("NQ"), daily_close("ES")
    ser = pd.Series(days, index=days)
    last = ser.groupby([days.year, days.month]).max().tolist()
    first = ser.groupby([days.year, days.month]).min().tolist()
    out = []
    for m in range(len(last) - 1):
        d = last[m]
        i = days.get_loc(d)
        if i < n:
            continue
        rA, rB = cA.iloc[i] / cA.iloc[i - n] - 1, cB.iloc[i] / cB.iloc[i - n] - 1
        pick, r = ("NQ", rA) if rA >= rB else ("ES", rB)
        if r <= 0:
            continue
        dt = dA if pick == "NQ" else dB
        mdays = days[(days > first[m] - pd.Timedelta(days=1)) & (days <= d)]
        stop = dt.loc[mdays, "l"].min() - TICK
        out.append({"time": et(first[m + 1], 570), "side": 1, "stop": stop, "exit_time": et(last[m + 1], 955), "sym": pick})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ S5 VXN/VIX ratio stretch (long only)
def s5(sym, z_k=2.0):
    R = (fear("VXN") / fear("VIX")).dropna()
    z = (R - R.rolling(20).mean()) / R.rolling(20).std(ddof=1)
    dt = daily_close(sym)
    nxt = next_day_map(dt.index)
    out = []
    for d, zz in z.items():
        if not (zz >= z_k) or d not in dt.index or d not in nxt:
            continue
        r = dt.loc[d]
        e = nxt[d]
        out.append({"time": et(e, 570), "side": 1, "stop": r["l"] - TICK, "target": r["h"], "exit_time": et(e, 955)})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ S6 GGR daily ratio
def s6(sym, k=2.0, win=60, max_hold=20):
    a, b = daily_close(sym), daily_close(OTHER[sym])
    days = a.index.intersection(b.index)
    x = np.log(a.loc[days, "c"] / b.loc[days, "c"])
    z = ((x - x.rolling(win).mean()) / x.rolling(win).std(ddof=1)).to_numpy()
    out, i = [], win
    while i < len(days) - 1:
        if np.isnan(z[i]) or abs(z[i]) < k:
            i += 1
            continue
        side = -1 if z[i] > 0 else 1
        lo, hi = a.loc[days[max(0, i - 4):i + 1], "l"].min(), a.loc[days[max(0, i - 4):i + 1], "h"].max()
        stop = lo - TICK if side == 1 else hi + TICK
        jx = min(i + max_hold, len(days) - 1)
        for q in range(i + 1, min(i + max_hold, len(days) - 1) + 1):
            if np.sign(z[q]) != np.sign(z[i]):
                jx = q
                break
        exit_day = days[min(jx + 1, len(days) - 1)]
        out.append({"time": et(days[i + 1], 570), "side": side, "stop": stop, "exit_time": et(exit_day, 570)})
        i = jx + 1
    return pd.DataFrame(out)


# ------------------------------------------------------------------ S7 market + fear gauge same direction
def s7(sym, thr=0.025):
    f = fear(FEAR[sym])
    fch = f / f.shift(1) - 1
    dt = daily_close(sym)
    nxt = next_day_map(dt.index)
    out = []
    for d, r in dt.iterrows():
        if d not in fch.index or d not in nxt or pd.isna(r["pc"]) or pd.isna(fch.get(d)):
            continue
        c = fch[d]
        e = nxt[d]
        if r["c"] > r["pc"] and c >= thr:
            out.append({"time": et(e, 570), "side": -1, "stop": r["h"] + TICK, "target": r["l"], "exit_time": et(e, 955)})
        elif r["c"] < r["pc"] and c <= -thr:
            out.append({"time": et(e, 570), "side": 1, "stop": r["l"] - TICK, "target": r["h"], "exit_time": et(e, 955)})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ simulation with R targets + roll continuation
def _resolve_R(sig, sym):
    """target_R -> target price from the entry bar open (known at entry)."""
    if "target_R" not in sig:
        return sig
    T, O, *_ = H.arrays(sym)
    s = sig.copy()
    ts = np.array([H._ts(x) for x in s["time"]], np.int64)
    ii = np.clip(np.searchsorted(T, ts), 0, len(T) - 1)
    ref = O[ii]
    s["target"] = ref + s["side"] * s["target_R"] * np.abs(ref - s["stop"])
    return s.drop(columns=["target_R"])


def sim(sig, sym, multi_day=False):
    if len(sig) == 0:
        return pd.DataFrame()
    s = _resolve_R(sig, sym)
    if "sym" in s:
        s = s.drop(columns=["sym"])
    tr = H.simulate(s, sym, one_at_a_time=multi_day)
    if not multi_day or len(tr) == 0:
        return tr
    parts, cur = [tr], tr
    for _ in range(12):                                            # re-enter after a roll seam (PREREG S4 / S6)
        rl = cur[cur["reason"] == "ROLL"]
        if not len(rl):
            break
        nxt = []
        st_ = np.array([H._ts(t) for t in s["time"]], np.int64)
        for _, r in rl.iterrows():
            ok = np.flatnonzero(st_ <= r["entry_t"])
            if not len(ok):
                continue
            src = s.iloc[ok[np.argmax(st_[ok])]]                   # the signal this position came from
            if H._ts(src["exit_time"]) <= r["exit_t"]:
                continue
            nxt.append({"time": int(r["exit_t"]), "side": int(r["side"]), "stop": float(r["stop"]),
                        "exit_time": src["exit_time"]})
        if not nxt:
            break
        cur = H.simulate(pd.DataFrame(nxt), sym)
        parts.append(cur)
    return pd.concat(parts).sort_values("entry_t").reset_index(drop=True)


# ------------------------------------------------------------------ scoring
def periods(tr, sym):
    if len(tr) == 0:
        return [{"name": n, "trades": 0} for n, _, _ in H.PERIODS]
    st = H.stats(tr, sym=sym)
    out = []
    for n, _, _ in H.PERIODS:
        r = st.loc[n]
        out.append({"name": n, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]), "pf": float(r["PF"]) if pd.notna(r["PF"]) else None,
                    "net": float(r["net$"]), "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]),
                    "win_pct": float(r["win%"]) if pd.notna(r["win%"]) else None})
    return out


def month_share(tr):
    if len(tr) == 0 or tr["usd"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tr["usd"].sum()), 3)


def eval_mc(tr, sym, start, n=2000, seed=11):
    if len(tr) == 0:
        return {"p50k": None, "days50k": None, "p25k": None, "days25k": None}
    pv = H.pv_of(sym)
    out = {}
    for name, tgt, dd, dll, cap in (("50k", 3000, 2000, 1000, 40), ("25k", 1500, 1000, 600, 20)):
        q = np.clip(np.floor(250 / (tr["risk_pts"] * pv)), 1, cap)
        t2 = tr.assign(usd=tr["usd"] * q)
        dly = H.daily(t2, sym=sym, start=start).clip(lower=-dll).to_numpy()
        rng = np.random.default_rng(seed)
        passed, days = 0, []
        nb = len(dly) - 5
        for _ in range(n):
            bal, peak, floor_, sess, done = 0.0, 0.0, -dd, 0, False
            while sess < 60 and not done:
                b0 = rng.integers(0, nb)
                for x in dly[b0:b0 + 5]:
                    bal += x
                    sess += 1
                    if bal <= floor_:
                        done = True
                        break
                    if bal >= tgt:
                        passed += 1
                        days.append(sess)
                        done = True
                        break
                    peak = max(peak, bal)
                    floor_ = max(floor_, min(peak - dd, 100))
                    if sess >= 60:
                        break
        out["p" + name] = round(100 * passed / n, 1)
        out["days" + name] = float(np.median(days)) if days else None
    return out


STRATS = {
    "S1": ("GGR-INTRA pairs (open 2 sigma, close at crossing)", "Gatev, Goetzmann & Rouwenhorst 2006, RFS", s1,
           {"k": 2.0}, [{"k": 1.5}, {"k": 2.5}], True, False),
    "S2": ("ES-confirms-NQ 30-min ORB", "Crabel 1990 ORB + Murphy 1991 intermarket confirmation", s2,
           {"orm": 30}, [{"orm": 15}, {"orm": 60}], True, False),
    "S3": ("Dow Theory non-confirmation at PDH/PDL", "Hamilton 1922; Rhea 1932", s3,
           {"end_mod": 720}, [{"end_mod": 660}, {"end_mod": 780}], True, False),
    "S4": ("Dual momentum NQ vs ES (monthly)", "Antonacci 2014 Dual Momentum Investing", s4,
           {"months": 12}, [{"months": 9}, {"months": 15}], True, True),
    "S5": ("VXN/VIX ratio stretch -> long NQ next day", "Whaley 2000; Connors & Alvarez 2009 VIX stretch", s5,
           {"z_k": 2.0}, [{"z_k": 1.5}, {"z_k": 2.5}], False, False),
    "S6": ("GGR daily NQ/ES ratio (60-day z)", "Gatev, Goetzmann & Rouwenhorst 2006; Vidyamurthy 2004", s6,
           {"k": 2.0}, [{"k": 1.5}, {"k": 2.5}], True, True),
    "S7": ("Market and VXN same direction -> fade next day", "Connors & Hayward 2004; McMillan VIX divergence", s7,
           {"thr": 0.025}, [{"thr": 0.0}, {"thr": 0.05}], False, False),
}


def run_one(sid, n_pl, log=print):
    name, src, fn, main, nbs, needs_es, multi = STRATS[sid]
    span_sym = "ES" if needs_es else "NQ"
    start = str(H.load_bars(span_sym, "5m")["day"].min().date()) if needs_es else "2021-10-18"

    def nq_trades(p):
        sg = fn("NQ", **p)
        if sid == "S4":
            parts = [sim(sg[sg["sym"] == m], m, True).assign(mkt=m) for m in ("NQ", "ES") if (sg["sym"] == m).any()]
            return sg, (pd.concat(parts).sort_values("entry_t").reset_index(drop=True) if parts else pd.DataFrame())
        return sg, sim(sg, "NQ", multi)

    sig, tr = nq_trades(main)
    nb_res = []
    for p in nbs:
        _, t2 = nq_trades(p)
        nb_res.append({"params": p, "periods": periods(t2, span_sym)})
    # ES check (roles swapped)
    if sid == "S4":
        tes = tr[tr["mkt"] == "ES"] if len(tr) else tr
        tr_nq_only = tr[tr["mkt"] == "NQ"] if len(tr) else tr
    else:
        tes = sim(fn("ES", **main), "ES", multi)
        tr_nq_only = tr
    es_p = periods(tes, "ES")
    # placebo on the NQ main (single-market rows)
    sig_pl = sig[sig["sym"] == "NQ"].drop(columns=["sym"]) if sid == "S4" else sig
    sig_pl = _resolve_R(sig_pl, "NQ")
    if len(sig_pl) >= 5:
        pdir = H.placebo(sig_pl, "NQ", n_pl, "direction")
        ptim = H.placebo(sig_pl, "NQ", n_pl, "time")
    else:
        pdir = ptim = {"p": None}
    dly = H.daily(tr, sym=span_sym, start=start) if len(tr) else pd.Series(dtype=float)
    ds = H.deflated_sharpe(dly, N_VARIANTS) if len(dly) else {"dsr": None}
    ev = eval_mc(tr_nq_only, "NQ", start)
    corr = H.corr_with_current(dly) if len(dly) else {}
    per = periods(tr, span_sym)
    ms = month_share(tr)
    why = []
    for p in per:
        if not p.get("trades") or p["net"] <= 0 or (p["pf"] or 0) < 1.15:
            why.append(f"{p['name']}: {p.get('trades', 0)} trades, PF {p.get('pf')}, net ${p.get('net', 0):,.0f}")
    if needs_es:
        why.append("PARTIAL: ES starts 2025-04-14, 2021-24 not in the data")
    if pdir["p"] is None or pdir["p"] >= 0.05:
        why.append(f"placebo side p {pdir['p']}")
    if ptim["p"] is None or ptim["p"] >= 0.05:
        why.append(f"placebo time p {ptim['p']}")
    if ds.get("dsr") is None or not (ds["dsr"] >= 0.95):
        why.append(f"DSR {ds.get('dsr')}")
    es_net = es_p[0].get("net", 0) if es_p else 0
    if not es_net or es_net <= 0:
        why.append(f"ES 2025 net ${es_net:,.0f}")
    for nb in nb_res:
        if nb["periods"][0].get("net", 0) <= 0:
            why.append(f"neighbour {nb['params']} 2021-25 net ${nb['periods'][0].get('net', 0):,.0f}")
    if ms is None or ms > 0.40:
        why.append(f"best month share {ms}")
    allw = H.stats(tr, sym=span_sym).loc["ALL", "tr_wk"] if len(tr) else 0
    if not (2 <= allw <= 4):
        why.append(f"{allw} trades/week")
    res = {"id": f"XM-{sid}", "name": name, "source": src, "family": "cross-market / relative value",
           "data": "NQ 5m 2021-10+, ES 5m 2025-04-14+, VIX/VXN daily" if needs_es else "NQ 5m 2021-10+, VIX/VXN daily",
           "params": main, "neighbours": nb_res, "variants": 3 + (1 if sid == "S2" else 0),
           "periods": per, "es": {"periods": es_p}, "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"],
           "dsr": ds.get("dsr"), "dsr_detail": ds, "month_share_max": ms, "eval": ev, "corr_live": corr,
           "trades_per_week_all": float(allw), "verdict": "SURVIVOR" if not why else "FAIL", "why": "; ".join(why)}
    if sid == "S2":
        _, tc = nq_trades({"orm": 30, "confirm": False})
        res["control_no_es_filter"] = periods(tc, span_sym)
    log(f"{sid} {name}: {res['verdict']} | " + " | ".join(
        f"{p['name']} {p.get('trades', 0)}tr PF {p.get('pf')} ${p.get('net', 0):,.0f}" for p in per) + f" | {res['why']}")
    return res


def main(argv):
    n_pl = 200
    if "--n" in argv:
        n_pl = int(argv[argv.index("--n") + 1])
    ids = [a for a in argv if a in STRATS] or list(STRATS)
    out = [run_one(s, n_pl) for s in ids]
    p = os.path.join(HERE, "results.json")
    if set(ids) != set(STRATS) and os.path.exists(p):
        old = {r["id"]: r for r in json.load(open(p))}
        for r in out:
            old[r["id"]] = r
        out = list(old.values())
    json.dump(out, open(p, "w"), indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    print("wrote", p, "| survivors:", [r["id"] for r in out if r["verdict"] == "SURVIVOR"] or 0)


if __name__ == "__main__":
    main(sys.argv[1:])
