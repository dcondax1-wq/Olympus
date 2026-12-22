"""Foundry wave 2 lane s-dailyrev runner (paper research). Rules: PREREG.md (commit 875084d4).

    python -X utf8 research/foundry/s-dailyrev/run.py [--placebo 200] [--jobs 3] [--only D1,D4]
Writes results.json, results.md and run.log next to this file. When data/ltf/<SYM>NT_1m.csv exists (the PC's history), the
5m bars of that market are rebuilt from it, so ES gets its 2021-25 check automatically.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

RISK_USD, QTY_MAX = 250.0, 40
N_VARIANTS = 20
SIM = {"one_at_a_time": True}
EVAL = {"50k": (3000.0, 2000.0, 40), "25k": (1500.0, 1000.0, 20)}
_ORIG = H.load_bars


# ------------------------------------------------------------------------------------------------ data
def use_full_history():
    """If the PC's full 1m history exists, serve 5m bars resampled from it (same columns)."""
    got = {}
    for sym in ("NQ", "ES"):
        if not H.full_1m_path(sym):
            continue
        m = _ORIG(sym, "1m")
        g = m.groupby((m["t"] // 300) * 300)
        b = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                          "close": g["close"].last(), "volume": g["volume"].sum()})
        b["t"] = b.index.astype(np.int64)
        idx = pd.to_datetime(b["t"], unit="s", utc=True).dt.tz_convert(H.ET)
        b = b.set_index(pd.DatetimeIndex(idx))
        b = H._frame(b, sym, H._rolls_full(sym)) if hasattr(H, "_frame") else b
        got[sym] = b
    if got:
        def lb(s, tf="5m"):
            if tf == "5m" and H.data_sym(s) in got:
                return got[H.data_sym(s)]
            return _ORIG(s, tf)
        H.load_bars = lb
        H._ARR.clear()
    return sorted(got)


def daily_bars(sym):
    """RTH daily OHLC + the epoch of the last RTH 5m bar's close (signal time) per trading day."""
    b = H.load_bars(sym, "5m")
    r = b[b.rth]
    d = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"),
                             tlast=("t", "last"), n=("t", "size"))
    d = d[d["n"] >= 12].copy()                       # at least an hour of RTH bars
    d["tclose"] = d["tlast"] + 300
    # next session's 18:00 reopen = first bar after tclose with mod >= 18:00 (or the next day's first bar)
    T = b["t"].to_numpy(np.int64)
    MOD = b["mod"].to_numpy()
    nxt = []
    for t in d["tclose"].to_numpy():
        i = int(np.searchsorted(T, t + 3600, side="left"))       # skip the 16:00-17:00 hour
        while i < len(T) and not (MOD[i] >= 18 * 60 or MOD[i] < 9 * 60):
            i += 1
        nxt.append(T[i] if i < len(T) else -1)
    d["treopen"] = nxt
    c = d["c"]
    d["sma200"] = c.rolling(200).mean()
    d["sma5"] = c.rolling(5).mean()
    tr = pd.concat([d["h"] - d["l"], (d["h"] - c.shift()).abs(), (d["l"] - c.shift()).abs()], axis=1).max(axis=1)
    d["atr10"] = tr.rolling(10).mean()
    ch = c.diff()
    up = ch.clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
    dn = (-ch.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    d["rsi2"] = np.where(dn > 0, 100 - 100 / (1 + up / dn.replace(0, np.nan)), 100.0)
    d["ibs"] = (c - d["l"]) / (d["h"] - d["l"]).replace(0, np.nan)
    return d


def qty(sym, dist):
    if not dist > 0:
        return 0
    return int(min(QTY_MAX, max(1, math.floor(RISK_USD / (dist * H.pv_of(sym))))))


# ------------------------------------------------------------------------------------------------ rules
def entries(d, sid, p):
    """[(entry index, side, exit index, setup extreme)] walking forward, one position at a time (the source exit)."""
    c, h, l = d["c"].to_numpy(), d["h"].to_numpy(), d["l"].to_numpy()
    s200, s5, rsi, ibs = d["sma200"].to_numpy(), d["sma5"].to_numpy(), d["rsi2"].to_numpy(), d["ibs"].to_numpy()
    n = len(d)
    out, i = [], 0
    while i < n - 1:
        side, ext = 0, np.nan
        if sid == "D1" and not np.isnan(s200[i]):
            if c[i] > s200[i] and rsi[i] < p:
                side, ext = 1, l[i]
            elif c[i] < s200[i] and rsi[i] > 100 - p:
                side, ext = -1, h[i]
        elif sid == "D2" and not np.isnan(s200[i]) and i >= p - 1:
            if c[i] > s200[i] and c[i] <= c[i - p + 1:i + 1].min():
                side, ext = 1, l[i]
        elif sid == "D3" and not np.isnan(s200[i]) and i >= p:
            hh = all(h[k] < h[k - 1] and l[k] < l[k - 1] for k in range(i - p + 1, i + 1))
            ll = all(h[k] > h[k - 1] and l[k] > l[k - 1] for k in range(i - p + 1, i + 1))
            if c[i] > s200[i] and c[i] < s5[i] and hh:
                side, ext = 1, l[i - p + 1:i + 1].min()
            elif c[i] < s200[i] and c[i] > s5[i] and ll:
                side, ext = -1, h[i - p + 1:i + 1].max()
        elif sid == "D4" and not np.isnan(ibs[i]):
            if ibs[i] < p:
                side, ext = 1, l[i]
            elif ibs[i] > 1 - p:
                side, ext = -1, h[i]
        if side == 0:
            i += 1
            continue
        # exit day
        j = i + 1
        if sid == "D4":
            pass
        else:
            while j < n:
                if sid in ("D1", "D3") and ((side == 1 and c[j] > s5[j]) or (side == -1 and c[j] < s5[j])):
                    break
                if sid == "D2" and j >= p - 1 and c[j] >= c[j - p + 1:j + 1].max():
                    break
                j += 1
        if j >= n:
            break
        out.append((i, side, j, ext))
        i = j                                        # a new signal may come on the exit day's close
    return out


def signals(sym, sid, p, form="main"):
    d = daily_bars(sym)
    tick = H.tick_of(sym)
    tc, tro, atr, c = d["tclose"].to_numpy(), d["treopen"].to_numpy(), d["atr10"].to_numpy(), d["c"].to_numpy()
    rows = []
    for i, side, j, ext in entries(d, sid, p):
        if np.isnan(atr[i]):
            continue
        if form == "S":
            stop = ext - side * tick
            q = qty(sym, abs(c[i] - stop))
            if (c[i] - stop) * side <= 0:
                continue
            rows.append((tc[i], side, stop, tc[j], q))
        elif form == "L":
            q = qty(sym, atr[i])
            for k in range(i, j):                   # one 18:00 -> 15:55 leg per day held
                if tro[k] < 0:
                    continue
                ex = int(pd.Timestamp(d.index[k + 1]).tz_localize(H.ET).replace(hour=15, minute=55).timestamp())
                if ex <= tro[k]:
                    continue
                rows.append((tro[k], side, np.nan, ex, q))
        else:
            rows.append((tc[i], side, np.nan, tc[j], qty(sym, atr[i])))
    return pd.DataFrame(rows, columns=["time", "side", "stop", "exit_time", "qty"])


# ------------------------------------------------------------------------------------------------ metrics
def per_period(tr, sym):
    st = H.stats(tr, sym=sym)
    out = []
    f = lambda v: None if (v is None or (isinstance(v, float) and (np.isnan(v) or np.isinf(v)))) else float(v)
    for name, _, _ in H.PERIODS:
        if st.empty or name not in st.index or st.loc[name, "trades"] == 0:
            out.append({"name": name, "trades": 0, "per_week": 0, "pf": None, "net": 0, "usd_month": 0, "max_dd": 0, "win_pct": None})
            continue
        r = st.loc[name]
        out.append({"name": name, "trades": int(r["trades"]), "per_week": f(r["tr_wk"]), "pf": f(r["PF"]), "net": f(r["net$"]),
                    "usd_month": f(r["$/mo"]), "max_dd": f(r["maxDD$"]), "win_pct": f(r["win%"])})
    return out, st


def eval_odds(tr, sym, n=2000, horizon=120, seed=11):
    res = {}
    rng = np.random.default_rng(seed)
    for key, (target, dd, cap) in EVAL.items():
        t = tr.copy()
        if len(t):
            q = np.minimum(t["qty"].to_numpy(float), cap)
            t["usd"] = t["usd"] / t["qty"] * q
        d = H.daily(t, sym=sym).to_numpy()
        passes, days = 0, []
        for _ in range(n):
            x = d[rng.integers(0, len(d), horizon)]
            bal = peak = 0.0
            for k, v in enumerate(x):
                bal += v
                peak = max(peak, bal)
                if bal >= target:
                    passes += 1; days.append(k + 1); break
                if bal <= min(peak - dd, 100.0):
                    break
        res[key] = (round(passes / n, 3), float(np.median(days)) if days else None)
    return {"p50k": res["50k"][0], "days50k": res["50k"][1], "p25k": res["25k"][0], "days25k": res["25k"][1]}


def month_share(tr):
    if not len(tr) or tr["usd"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tr["usd"].sum()), 3)


def combined(tr, a, z):
    d = pd.to_datetime(tr["day"])
    x = tr.loc[(d >= a) & (d <= z), "usd"].to_numpy(float)
    return H._pf(x) if len(x) else None, float(x.sum())


STRATS = [  # id, name, source, main, (down, up)
    ("D1", "Connors RSI(2) (long > SMA200 / short < SMA200, exit SMA5)",
     "Connors & Alvarez, Short Term Trading Strategies That Work (2008)", 5, (2, 10)),
    ("D2", "Double 7s (long > SMA200, 7-day low close in, 7-day high close out)",
     "Connors & Alvarez, Short Term Trading Strategies That Work (2008)", 7, (6, 8)),
    ("D3", "3-Day High/Low method (exit SMA5)", "Connors & Alvarez, High Probability ETF Trading (2009)", 3, (2, 4)),
    ("D4", "IBS < 0.2 long / > 0.8 short, close to next close", "Pagonidis, The IBS Effect (NAAIM 2014)", 0.2, (0.15, 0.25)),
]


def run_one(spec):
    sid, name, src, main, neigh = spec
    t0 = time.time()
    use_full_history()
    sig = {"main": signals("NQ", sid, main), "down": signals("NQ", sid, neigh[0]), "up": signals("NQ", sid, neigh[1]),
           "S": signals("NQ", sid, main, "S"), "L": signals("NQ", sid, main, "L"), "es": signals("ES", sid, main),
           "es_L": signals("ES", sid, main, "L")}
    tr = {k: H.simulate(v, "ES" if k.startswith("es") else "NQ", **SIM) for k, v in sig.items()}
    for k, t in tr.items():
        t.to_csv(os.path.join(HERE, f"trades_{sid}_{k}.csv"), index=False)
    periods, st = per_period(tr["main"], "NQ")
    extra = {k: per_period(tr[k], "ES" if k.startswith("es") else "NQ")[0] for k in ("down", "up", "S", "L", "es", "es_L")}
    m = sig["main"]
    pside = H.placebo(m, "NQ", ARGS.placebo, "direction", sim_kw=SIM) if len(m) else {"p": 1.0}
    ptime = H.placebo(m, "NQ", ARGS.placebo, "time", sim_kw=SIM) if len(m) else {"p": 1.0}
    dly = H.daily(tr["main"], sym="NQ")
    ds = H.deflated_sharpe(dly, N_VARIANTS)
    corr = H.corr_with_current(dly)
    ms = month_share(tr["main"])
    ev = eval_odds(tr["main"], "NQ")
    evL = eval_odds(tr["L"], "NQ")
    allp = st.loc["ALL"] if not st.empty else None
    wk = float(allp["tr_wk"]) if allp is not None else 0.0
    es21 = extra["es"][0]
    # ---- STRONG
    why = []
    for p in periods:
        if not (p["net"] > 0 and p["pf"] is not None and p["pf"] >= H.SURVIVE_PF):
            why.append(f"{p['name']} PF {p['pf']} net {p['net']:+.0f}")
    if pside["p"] >= 0.05: why.append(f"placebo side p {pside['p']}")
    if ptime["p"] >= 0.05: why.append(f"placebo time p {ptime['p']}")
    if not (ds.get("dsr", 0) >= 0.95): why.append(f"DSR {ds.get('dsr')}")
    if es21["trades"] == 0: why.append("ES 2021-25: no ES trades (ES history starts 2025-04, SMA200 not ready)")
    elif not es21["net"] > 0: why.append(f"ES 2025 net {es21['net']:+.0f}")
    for k in ("down", "up"):
        if not extra[k][0]["net"] > 0: why.append(f"neighbour {neigh[0] if k == 'down' else neigh[1]} 2021-25 net {extra[k][0]['net']:+.0f}")
    if ms is None or ms > 0.40: why.append(f"top month share {ms}")
    # ---- WATCH
    pf21 = periods[0]["pf"]
    pf26, _ = combined(tr["main"], "2026-01-01", H.END)
    watch = (all(p["net"] > 0 for p in periods) and pf21 is not None and pf21 >= 1.10 and pf26 is not None and pf26 >= 1.10
             and min(pside["p"], ptime["p"]) < 0.10 and extra["down"][0]["net"] > 0 and extra["up"][0]["net"] > 0)
    verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")
    res = {"id": sid, "name": name, "source": src, "family": "s-dailyrev", "data": "NQ / ES RTH daily from 5m, 5m fills",
           "params": {"main": main}, "neighbours": {"down": {"param": neigh[0], "periods": extra["down"]},
                                                    "up": {"param": neigh[1], "periods": extra["up"]}},
           "variants": 5, "periods": periods,
           "all": {"trades": int(allp["trades"]) if allp is not None else 0, "per_week": wk,
                   "pf": float(allp["PF"]) if allp is not None else None, "net": float(allp["net$"]) if allp is not None else 0},
           "pf_2026": pf26, "by_year": st.attrs.get("by_year", {}) if not st.empty else {},
           "es": {"periods": extra["es"]}, "stop_variant_S": extra["S"], "mffu_legal_L": {"periods": extra["L"], "eval": evL},
           "es_L": extra["es_L"],
           "placebo_p_side": pside["p"], "placebo_p_time": ptime["p"], "dsr": ds.get("dsr"), "dsr_detail": ds,
           "month_share_max": ms, "eval": ev, "corr_live": corr,
           "prop_note": "needs overnight / multi-day holds: no MFFU account allows them (all auto-close 16:10 ET); "
                        "the MFFU-legal 18:00->15:55 form is mffu_legal_L",
           "verdict": verdict, "why": "; ".join(why) if why else "passes every gauntlet line", "secs": round(time.time() - t0)}
    log = [f"== {sid} {name}", H.report(tr["main"], title=f"{sid} NQ main {main}", sym="NQ"),
           H.report(tr["L"], title=f"{sid} NQ MFFU-legal L", sym="NQ"), H.report(tr["S"], title=f"{sid} NQ stop S", sym="NQ"),
           H.report(tr["es"], title=f"{sid} ES main", sym="ES"),
           f"neighbours {extra['down'][0]} / {extra['up'][0]}\nplacebo side {pside}\nplacebo time {ptime}\nDSR {ds}\n"
           f"corr {corr}\nmonth share {ms}\neval {ev}\neval L {evL}\nVERDICT {verdict}: {res['why']}"]
    return res, "\n".join(log)


def fmt(p):
    return f"{p['pf'] if p['pf'] is not None else '-'} / {p['net']:+,.0f} / {p['usd_month']:+,.0f}"


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--placebo", type=int, default=200)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only", default="")
    ARGS = ap.parse_args()
    specs = [s for s in STRATS if not ARGS.only or s[0] in ARGS.only.split(",")]
    with Pool(ARGS.jobs, initializer=_init, initargs=(ARGS,)) as pool:
        out = pool.map(run_one, specs, chunksize=1)
    res = [r for r, _ in out]
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    open(os.path.join(HERE, "run.log"), "w").write("\n\n".join(l for _, l in out))
    lines = ["| id | form | tr/wk | 2021-25 | 2026H1 | Jul-Oct16 | FRESH | ES | placebo side/time | DSR | verdict |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        es = r["es"]["periods"]
        es_s = " ; ".join(f"{p['name'][:6]} {p['net']:+,.0f}" for p in es if p["trades"])
        lines.append(f"| {r['id']} | main | {r['all']['per_week']:.2f} | " + " | ".join(fmt(p) for p in r["periods"]) +
                     f" | {es_s or 'none'} | {r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {r['verdict']} |")
        for k, lab in (("down", "nb " + str(r["neighbours"]["down"]["param"])), ("up", "nb " + str(r["neighbours"]["up"]["param"]))):
            lines.append(f"| {r['id']} | {lab} | | " + " | ".join(fmt(p) for p in r["neighbours"][k]["periods"]) + " | | | | |")
        lines.append(f"| {r['id']} | S stop | | " + " | ".join(fmt(p) for p in r["stop_variant_S"]) + " | | | | |")
        lines.append(f"| {r['id']} | L legal | | " + " | ".join(fmt(p) for p in r["mffu_legal_L"]["periods"]) + " | | | | |")
    md = "cells = PF / net $ / $ a month\n\n" + "\n".join(lines) + "\n"
    open(os.path.join(HERE, "results.md"), "w").write(md)
    print(md)
    for r in res:
        print(r["id"], r["verdict"], r["why"], r["eval"], r["corr_live"], r["month_share_max"])


def _init(a):
    global ARGS
    ARGS = a


ARGS = None
if __name__ == "__main__":
    main()
