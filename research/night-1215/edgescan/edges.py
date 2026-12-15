"""Edge scan 2026-12-15: the 15 pre-registered variants of DESIGN.md (paper research only).
Run:  python -X utf8 research/night-1215/edgescan/edges.py   -> results.json, trades/<variant>.csv, printed tables."""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H  # noqa: E402

ET = H.ET
TICK = 0.25
RISK_USD, MAX_QTY = 250.0, 40
N_PLACEBO = int(os.environ.get("N_PLACEBO", 200))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


# ------------------------------------------------------------------------------------------ day facts
def day_facts():
    b = H.load_bars("NQ", "5m").copy()
    b["dayd"] = b["day"]
    rth = b[b.rth]
    g = rth.groupby("dayd").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"),
                                first_mod=("mod", "first"), last_mod=("mod", "last"))
    eth = b[(b["mod"] >= 18 * 60) | (b["mod"] < 570)]
    e = eth.groupby("dayd").agg(eo=("open", "first"), eh=("high", "max"), el=("low", "min"), ec=("close", "last"),
                                e_first_t=("t", "first"))
    g = g.join(e)
    w = b[(b["mod"] >= 30) & (b["mod"] < 90)].groupby("dayd").agg(asia_low=("low", "min"))
    g = g.join(w)
    o30 = b[(b["mod"] >= 570) & (b["mod"] < 600)].groupby("dayd").agg(oh=("high", "max"), ol=("low", "min"),
                                                                       c955=("close", "last"), n30=("close", "size"))
    g = g.join(o30)
    p1425 = b[b["mod"] == 14 * 60 + 25].groupby("dayd")["close"].last().rename("c1425")
    p0125 = b[b["mod"] == 85].groupby("dayd")["close"].last().rename("c0125")
    g = g.join(p1425).join(p0125)
    g = g[(g.first_mod == 570) & (g.last_mod >= 955)]          # full RTH days only
    g["atr"] = (g.h - g.l).rolling(14).mean().shift(1)
    g["rth_ret"] = g.c - g.o
    g["prev_rth_ret"] = g.rth_ret.shift(1)
    g["m"] = g.c955 - g.o
    g["s20"] = g.m.abs().rolling(20).mean().shift(1)
    g["on_move"] = g.ec - g.eo
    g["ret5"] = g.c - g.c.shift(5)
    g["prev_ret5"] = g.ret5.shift(1)
    g = g.dropna(subset=["atr"])
    return g


def ts(day, hhmm):
    """ET timestamp of hh:mm belonging to trading day `day` (18:00+ belongs to the calendar day before)."""
    h, m = hhmm
    d = pd.Timestamp(day)
    if h >= 18:
        d = d - pd.Timedelta(days=1)
    return pd.Timestamp(d.year, d.month, d.day, h, m).tz_localize(ET)


def qty_for(stop_pts):
    return int(min(MAX_QTY, max(1, np.floor(RISK_USD / (max(stop_pts, TICK) * H.PV["NQ"])))))


def sig_df(rows):
    df = pd.DataFrame(rows, columns=["time", "side", "stop", "target", "exit_time", "qty", "ref"])
    return df.drop(columns=["ref"])


# ------------------------------------------------------------------------------------------ variants
def E1(g, mode):
    rows = []
    for d, r in g.iterrows():
        if np.isnan(r.asia_low) or np.isnan(r.c0125) or np.isnan(r.prev_rth_ret):
            continue
        if mode == "b" and not r.prev_rth_ret < 0:
            continue
        if mode == "c" and not r.prev_rth_ret <= -0.5 * r.atr:
            continue
        ref = r.c0125
        stop = min(r.asia_low - TICK, ref - 0.10 * r.atr)
        rows.append((ts(d, (1, 30)), 1, stop, np.nan, ts(d, (3, 30)), qty_for(ref - stop), ref))
    return sig_df(rows)


def E2(g, mode):
    rows = []
    for d, r in g.iterrows():
        if np.isnan(r.s20) or np.isnan(r.m) or r.n30 < 6:
            continue
        k = 1.5 if mode == "b" else 1.0
        if abs(r.m) < k * r.s20 or r.m == 0:
            continue
        if mode == "c" and not (np.sign(r.on_move) == np.sign(r.m)):
            continue
        side = -int(np.sign(r.m))
        stop = (r.oh + TICK) if side == -1 else (r.ol - TICK)
        ref = r.c955
        rows.append((ts(d, (10, 0)), side, stop, r.o, ts(d, (15, 55)), qty_for(abs(ref - stop)), ref))
    return sig_df(rows)


def fomc_k(days):
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    f = sorted(pd.to_datetime(ev.loc[ev.event.str.startswith("FOMC rate decision"), "date"]).unique())
    days = pd.DatetimeIndex(days)
    pos = {d: i for i, d in enumerate(days)}
    fidx = [days.searchsorted(x) for x in f]          # index of the decision day (or the next trading day)
    k = {}
    for i, d in enumerate(days):
        prev = [j for j in fidx if j <= i]
        nxt = [j for j in fidx if j == i + 1]
        if nxt:
            k[d] = -1
        elif prev:
            k[d] = i - prev[-1]
    return k


EVEN = set([-1, 0, 1, 2, 3]) | set(range(9, 14)) | set(range(19, 24)) | set(range(29, 34))


def E3(g, mode):
    k = fomc_k(g.index)
    rows = []
    for d, r in g.iterrows():
        if k.get(d) not in EVEN:
            continue
        if mode == "c" and not (r.prev_ret5 < 0):
            continue
        if mode == "b":
            if np.isnan(r.eo):
                continue
            stop = r.eo - r.atr
            rows.append((pd.Timestamp(r.e_first_t, unit="s", tz="UTC").tz_convert(ET), 1, stop, np.nan, ts(d, (15, 55)),
                         qty_for(r.atr), r.eo))
        else:
            ref = r.ec
            stop = min(r.el - TICK, ref - 0.25 * r.atr)
            rows.append((ts(d, (9, 30)), 1, stop, np.nan, ts(d, (15, 55)), qty_for(ref - stop), ref))
    return sig_df(rows)


def E4(g, mode):
    gex = H.context_1d("GEX")["gex"]
    med = gex.rolling(250).median()
    hi = (gex >= med).shift(1)                  # yesterday's published value
    rows = []
    for d, r in g.iterrows():
        if np.isnan(r.c1425):
            continue
        dd = pd.Timestamp(d)
        if mode == "a" and not (dd.weekday() == 4 and 15 <= dd.day <= 21):
            continue
        if mode == "b" and dd.weekday() != 4:
            continue
        if mode == "c":
            v = hi.get(dd)
            if v is None or not bool(v) or pd.isna(v):
                continue
        px = r.c1425
        L = round(px / 100.0) * 100.0
        dist = L - px
        if not (8 <= abs(dist) <= min(60, 0.35 * r.atr)):
            continue
        side = int(np.sign(dist))
        stop = px - side * abs(dist)
        rows.append((ts(d, (14, 30)), side, stop, L, ts(d, (15, 55)), qty_for(abs(dist)), px))
    return sig_df(rows)


def E5(g, mode):
    rows = []
    for d, r in g.iterrows():
        if np.isnan(r.prev_rth_ret) or r.prev_rth_ret == 0 or np.isnan(r.el):
            continue
        side = int(np.sign(r.prev_rth_ret))
        if mode == "b" and abs(r.prev_rth_ret) < 0.5 * r.atr:
            continue
        if mode == "c" and not (np.sign(r.on_move) == -side):
            continue
        ref = r.ec
        if side == 1:
            stop = min(r.el - TICK, ref - 0.25 * r.atr)
        else:
            stop = max(r.eh + TICK, ref + 0.25 * r.atr)
        rows.append((ts(d, (9, 30)), side, stop, np.nan, ts(d, (15, 55)), qty_for(abs(ref - stop)), ref))
    return sig_df(rows)


VARIANTS = {f"{e.__name__}{m}": (e, m) for e in (E1, E2, E3, E4, E5) for m in "abc"}
LONG_ONLY = {"E1", "E3"}


# ------------------------------------------------------------------------------------------ eval sim
def eval_sim(tr, start, end, target=3000.0, dd=2000.0, lock=100.0, step=5, cap=60):
    days = pd.DatetimeIndex(sorted(H.load_bars("NQ", "5m")["day"].unique()))
    days = days[(days >= start) & (days <= end)]
    pnl = tr.groupby("day")["usd"].apply(list) if len(tr) else pd.Series(dtype=object)
    res = {"pass": 0, "fail": 0, "open": 0, "days_to_pass": []}
    for s in range(0, len(days), step):
        eq, peak, floor, out = 0.0, 0.0, -dd, None
        for n, d in enumerate(days[s:s + cap], 1):
            for x in pnl.get(d, []):
                eq += x
                if eq <= floor:
                    out = "fail"
                    break
                if eq >= target:
                    out = "pass"
                    break
            if out:
                break
            peak = max(peak, eq)
            floor = min(peak - dd, lock)
        if out == "pass":
            res["pass"] += 1
            res["days_to_pass"].append(n)
        elif out == "fail":
            res["fail"] += 1
        else:
            res["open"] += 1
    t = res["pass"] + res["fail"] + res["open"]
    res["pass_pct"] = round(100 * res["pass"] / t, 1) if t else None
    res["median_days"] = float(np.median(res["days_to_pass"])) if res["days_to_pass"] else None
    del res["days_to_pass"]
    return res


SPANS = [("2021-25", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("2026H2", "2026-07-01", "2026-12-11")]


def span_stats(tr, a, z):
    x = tr[(tr.day >= a) & (tr.day <= z)]
    weeks = (pd.Timestamp(z) - pd.Timestamp(a)).days / 7.0
    if a < "2021-10-18":
        weeks = (pd.Timestamp(z) - pd.Timestamp("2021-10-18")).days / 7.0
    u = x["usd"].to_numpy(float)
    return {"trades": int(len(x)), "per_wk": round(len(x) / weeks, 2), "pf": round(H._pf(u), 2) if len(u) else None,
            "net": round(float(u.sum()), 0), "per_mo": round(float(u.sum()) / (weeks / 4.345), 0),
            "max_dd": round(H._dd(u), 0),
            "net_1micro": round(float((x["pts"] * H.PV["NQ"] - H.COMM).sum()), 0),
            "pf_1micro": round(H._pf((x["pts"] * H.PV["NQ"] - H.COMM).to_numpy(float)), 2) if len(u) else None,
            "top2_share": round(float(np.sort(u)[-2:].sum() / u.sum()), 2) if len(u) > 2 and u.sum() > 0 else None, "win": round(100 * float((u > 0).mean()), 1) if len(u) else None,
            "eval": eval_sim(x, pd.Timestamp(a), pd.Timestamp(z))}


def holm(ps):
    order = np.argsort(ps)
    m, out, run = len(ps), [None] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i]))
        out[i] = round(run, 4)
    return out


def main():
    g = day_facts()
    os.makedirs(os.path.join(HERE, "trades"), exist_ok=True)
    res = {}
    for name, (fn, mode) in VARIANTS.items():
        sig = fn(g, mode)
        tr = H.simulate(sig, "NQ")
        tr.to_csv(os.path.join(HERE, "trades", f"{name}.csv"), index=False)
        st = {s: span_stats(tr, a, z) for s, a, z in SPANS}
        weeks26 = (pd.Timestamp("2026-12-11") - pd.Timestamp("2026-01-01")).days / 7.0
        n26 = int(((tr.day >= "2026-01-01") & (tr.day <= "2026-12-11")).sum()) if len(tr) else 0
        mode_p = "time" if name[:2] in LONG_ONLY else "direction"
        pl = H.placebo(sig, "NQ", N_PLACEBO, mode_p) if len(tr) >= 10 else {"p": 1.0, "mode": mode_p}
        res[name] = {"signals": int(len(sig)), "spans": st, "per_wk_2026": round(n26 / weeks26, 2), "placebo": pl}
        print(name, json.dumps({k: (v["trades"], v["pf"], v["net"], v["per_mo"]) for k, v in st.items()}), "p", pl["p"],
              flush=True)
    names = list(res)
    adj = holm([res[n]["placebo"]["p"] for n in names])
    for n, a in zip(names, adj):
        r = res[n]
        r["placebo"]["p_holm"] = a
        sp = r["spans"]
        per = all(sp[s]["net"] > 0 and (sp[s]["pf"] or 0) >= 1.15 for s in sp)
        freq = 2.0 <= r["per_wk_2026"] <= 4.0
        r["pass_periods"], r["pass_freq"], r["pass_placebo"] = per, freq, a < 0.05
        r["PASS"] = bool(per and freq and a < 0.05)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print("\nPASS:", [n for n in names if res[n]["PASS"]], "| periods-only:", [n for n in names if res[n]["pass_periods"]])


if __name__ == "__main__":
    main()
