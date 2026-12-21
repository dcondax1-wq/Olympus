"""Foundry lane TREND (day-1221-f-trend): the 6 new rules of PREREG.md (committed f9bf2e17 before any run). Paper research only.

    python -X utf8 research/foundry/trend/run_trend.py               # everything -> results.json, results.md, trades_*.csv
    python -X utf8 research/foundry/trend/run_trend.py --data DIR    # same, harness reads DIR (new 1m-built history)
    python -X utf8 research/foundry/trend/run_trend.py --quick       # 30 placebo runs instead of 200 (smoke only)
"""
from __future__ import annotations

import json
import os
import sys

if "--data" in sys.argv:
    os.environ["QUANT_DATA"] = os.path.abspath(sys.argv[sys.argv.index("--data") + 1])

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

N_VARIANTS = 24
N_PLACEBO = 30 if "--quick" in sys.argv else 200
RISK = 250.0
ENTRY_FROM, ENTRY_TO, FLAT = 570, 900, 955          # 09:30, 15:00, 15:55 ET (minutes)


# ------------------------------------------------------------------------------------------------ bars + indicators
def rth5(sym):
    b = H.load_bars(sym, "5m")
    return b[b.rth].copy()


def rth_bars(sym, minutes):
    """RTH bars of `minutes` (15 / 60) anchored at 09:30, from the 5m RTH bars. Index = bar start (ET); t_end = epoch of the end."""
    r = rth5(sym)
    k = (r["mod"] - 570) // minutes
    g = r.groupby([r["day"], k])
    out = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                volume=("volume", "sum"), t0=("t", "first"), t_last=("t", "last"), mod0=("mod", "first"), seg=("seg", "last"))
    out["t_end"] = out["t_last"] + 300
    out = out.reset_index().rename(columns={"level_1": "k"})
    return out


def daily_rth(sym):
    r = rth5(sym)
    g = r.groupby("day").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
    return g


def wilder(x, n):
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    for i in range(n, len(x)):
        out[i] = out[i - 1] + (x[i] - out[i - 1]) / n
    return out


def adx(df, n):
    h, l, c = df["high"].to_numpy(float), df["low"].to_numpy(float), df["close"].to_numpy(float)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1)
    up, dn = h - np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]] - l
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr[0], pdm[0], mdm[0] = h[0] - l[0], 0, 0
    atr = wilder(tr, n)
    pdi = 100 * wilder(pdm, n) / atr
    mdi = 100 * wilder(mdm, n) / atr
    dx = 100 * np.abs(pdi - mdi) / (pdi + mdi)
    a = np.full(len(dx), np.nan)
    ok = np.flatnonzero(~np.isnan(dx))
    if len(ok) >= n:
        a[ok[0]:] = wilder(dx[ok[0]:], n)
    return a, pdi, mdi


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy() if n > 1 else np.asarray(x, float)


# ------------------------------------------------------------------------------------------------ stop-entry fill
class Feed:
    def __init__(self, sym):
        self.T, self.O, self.Hh, self.L, self.C, self.SEG, self.MOD, self.DAY = H.arrays(sym)
        self.tick = H.tick_of(sym)

    def stop_entry(self, side, price, t_from, t_to):
        """First 5m bar starting in [t_from, t_to) that trades through `price` -> (signal time = next bar start, index of
        crossing bar) or None. Next bar must start before 15:55 on the same day."""
        T = self.T
        i0, i1 = int(np.searchsorted(T, t_from, "left")), int(np.searchsorted(T, t_to, "left"))
        if i1 <= i0:
            return None
        hit = (self.Hh[i0:i1] >= price) if side == 1 else (self.L[i0:i1] <= price)
        if not hit.any():
            return None
        i = i0 + int(np.argmax(hit))
        if i + 1 >= len(T) or self.DAY[i + 1] != self.DAY[i] or self.MOD[i + 1] >= FLAT:
            return None
        return int(T[i + 1]), i


def et_epoch(day, mod):
    return int(pd.Timestamp(day).tz_localize(H.ET).value // 10**9 + 60 * mod) if not isinstance(day, pd.Timestamp) or day.tzinfo is None \
        else int(day.value // 10**9 + 60 * mod)


def sig_frame(rows):
    return pd.DataFrame(rows, columns=["time", "side", "stop", "target"]) if rows else pd.DataFrame(columns=["time", "side", "stop", "target"])


# ------------------------------------------------------------------------------------------------ strategies
def n1_holy_grail_15m(sym, thr=30.0):
    b = rth_bars(sym, 15)
    a, pdi, mdi = adx(b, 14)
    e = ema(b["close"].to_numpy(float), 20)
    hi, lo = b["high"].to_numpy(float), b["low"].to_numpy(float)
    f, tk = Feed(sym), H.tick_of(sym)
    rows = []
    for t in range(22, len(b) - 1):
        if not (a[t - 1] > thr and a[t - 1] > a[t - 2]):
            continue
        nxt = b.iloc[t + 1]
        if nxt["day"] != b.iloc[t]["day"] or nxt["mod0"] >= ENTRY_TO:
            continue
        if pdi[t - 1] > mdi[t - 1] and lo[t] <= e[t]:
            side, trig, stop, tgt = 1, hi[t] + tk, lo[t] - tk, hi[t - 20:t].max()
            if tgt <= trig:
                continue
        elif mdi[t - 1] > pdi[t - 1] and hi[t] >= e[t]:
            side, trig, stop, tgt = -1, lo[t] - tk, hi[t] + tk, lo[t - 20:t].min()
            if tgt >= trig:
                continue
        else:
            continue
        x = f.stop_entry(side, trig, int(nxt["t0"]), int(nxt["t_end"]))
        if x:
            rows.append((x[0], side, stop, tgt))
    return sig_frame(rows)


def n1d_holy_grail_daily(sym, thr=30.0):
    d = daily_rth(sym)
    a, pdi, mdi = adx(d, 14)
    e = ema(d["close"].to_numpy(float), 20)
    hi, lo = d["high"].to_numpy(float), d["low"].to_numpy(float)
    f, tk = Feed(sym), H.tick_of(sym)
    rows = []
    days = d.index
    for D in range(23, len(d)):
        s = D - 1
        if not (a[s - 1] > thr and a[s - 1] > a[s - 2]):
            continue
        if pdi[s - 1] > mdi[s - 1] and lo[s] <= e[s]:
            side, trig, stop, tgt = 1, hi[s] + tk, lo[s] - tk, hi[s - 20:s].max()
            if tgt <= trig:
                continue
        elif mdi[s - 1] > pdi[s - 1] and hi[s] >= e[s]:
            side, trig, stop, tgt = -1, lo[s] - tk, hi[s] + tk, lo[s - 20:s].min()
            if tgt >= trig:
                continue
        else:
            continue
        x = f.stop_entry(side, trig, et_epoch(days[D], ENTRY_FROM), et_epoch(days[D], ENTRY_TO))
        if x:
            rows.append((x[0], side, stop, tgt))
    return sig_frame(rows)


def n2_adx_gapper(sym, thr=30.0):
    d = daily_rth(sym)
    a, pdi, mdi = adx(d, 12)
    o, hi, lo = d["open"].to_numpy(float), d["high"].to_numpy(float), d["low"].to_numpy(float)
    f, tk = Feed(sym), H.tick_of(sym)
    rows = []
    for D in range(30, len(d)):
        if not a[D - 1] > thr:
            continue
        day = d.index[D]
        t0, t1 = et_epoch(day, ENTRY_FROM), et_epoch(day, ENTRY_TO)
        if pdi[D - 1] > mdi[D - 1] and o[D] < lo[D - 1]:
            side, trig = 1, lo[D - 1]
        elif mdi[D - 1] > pdi[D - 1] and o[D] > hi[D - 1]:
            side, trig = -1, hi[D - 1]
        else:
            continue
        x = f.stop_entry(side, trig, t0, t1)
        if not x:
            continue
        i = x[1]
        i0 = int(np.searchsorted(f.T, t0, "left"))
        stop = (f.L[i0:i + 1].min() - tk) if side == 1 else (f.Hh[i0:i + 1].max() + tk)
        rows.append((x[0], side, stop, np.nan))
    return sig_frame(rows)


def rsi_wilder(x, n):
    x = np.asarray(x, float)
    dlt = np.diff(x, prepend=np.nan)
    g, l = np.where(dlt > 0, dlt, 0.0), np.where(dlt < 0, -dlt, 0.0)
    g[0] = l[0] = 0.0
    ag, al = wilder(g[1:], n), wilder(l[1:], n)
    rs = ag / np.where(al == 0, np.nan, al)
    r = 100 - 100 / (1 + rs)
    r = np.where(al == 0, 100.0, r)
    return np.r_[np.nan, r]


def first_hour(sym):
    r = rth5(sym)
    fh = r[r["mod"] < 630].groupby("day").agg(fh=("high", "max"), fl=("low", "min"), o=("open", "first"), c=("close", "last"),
                                              n=("t", "size"))
    return fh[fh["n"] == 12]


def n3_momentum_pinball(sym, lo_thr=30.0, hi_thr=70.0):
    d = daily_rth(sym)
    roc = d["close"].diff().to_numpy(float)
    lbr = rsi_of_series(roc, 3)
    fh = first_hour(sym)
    f, tk = Feed(sym), H.tick_of(sym)
    rows = []
    for D in range(5, len(d)):
        day = d.index[D]
        v = lbr[D - 1]
        if np.isnan(v) or day not in fh.index:
            continue
        h1, l1 = fh.loc[day, "fh"], fh.loc[day, "fl"]
        if v < lo_thr:
            side, trig, stop = 1, h1 + tk, l1 - tk
        elif v > hi_thr:
            side, trig, stop = -1, l1 - tk, h1 + tk
        else:
            continue
        x = f.stop_entry(side, trig, et_epoch(day, 630), et_epoch(day, ENTRY_TO))
        if x:
            rows.append((x[0], side, stop, np.nan))
    return sig_frame(rows)


def rsi_of_series(v, n):
    """Wilder RSI(n) applied to the values v themselves (LBR/RSI = RSI(3) of the 1-day ROC): gains = rises of v."""
    v = np.asarray(v, float)
    out = np.full(len(v), np.nan)
    ok = np.flatnonzero(~np.isnan(v))
    if len(ok) < n + 2:
        return out
    s = v[ok[0]:]
    out[ok[0]:] = rsi_wilder(s, n)
    return out


def n4_trend_day(sym, k=0.15):
    fh = first_hour(sym)
    tk = H.tick_of(sym)
    rows = []
    for day, x in fh.iterrows():
        R = x["fh"] - x["fl"]
        if R <= 0:
            continue
        if (x["o"] - x["fl"]) <= k * R and (x["fh"] - x["c"]) <= k * R:
            rows.append((et_epoch(day, 630), 1, x["fl"] - tk, np.nan))
        elif (x["fh"] - x["o"]) <= k * R and (x["c"] - x["fl"]) <= k * R:
            rows.append((et_epoch(day, 630), -1, x["fh"] + tk, np.nan))
    return sig_frame(rows)


def n5_triple_screen(sym, fi_span=2):
    h1 = rth_bars(sym, 60)
    m = ema(h1["close"].to_numpy(float), 12) - ema(h1["close"].to_numpy(float), 26)
    hist = m - ema(m, 9)
    h1 = h1.assign(hist=hist, slope=np.sign(hist - np.r_[np.nan, hist[:-1]]))
    b = rth_bars(sym, 15)
    c, v = b["close"].to_numpy(float), b["volume"].to_numpy(float)
    fi = np.r_[np.nan, (c[1:] - c[:-1]) * v[1:]]
    fi[0] = 0.0
    fie = ema(fi, fi_span)
    # tide known at the 15m bar's close: the last 1h bar that ENDED at or before t_end
    he = h1["t_end"].to_numpy(np.int64)
    sl = h1["slope"].to_numpy(float)
    j = np.searchsorted(he, b["t_end"].to_numpy(np.int64), "right") - 1
    tide = np.where(j >= 1, sl[np.clip(j, 0, None)], np.nan)
    hi, lo = b["high"].to_numpy(float), b["low"].to_numpy(float)
    f, tk = Feed(sym), H.tick_of(sym)
    rows = []
    for t in range(40, len(b) - 1):
        nxt = b.iloc[t + 1]
        if nxt["day"] != b.iloc[t]["day"] or nxt["mod0"] >= ENTRY_TO:
            continue
        if tide[t] > 0 and fie[t] < 0:
            side, trig, stop = 1, hi[t] + tk, min(lo[t], lo[t - 1]) - tk
        elif tide[t] < 0 and fie[t] > 0:
            side, trig, stop = -1, lo[t] - tk, max(hi[t], hi[t - 1]) + tk
        else:
            continue
        x = f.stop_entry(side, trig, int(nxt["t0"]), int(nxt["t_end"]))
        if x:
            rows.append((x[0], side, stop, np.nan))
    return sig_frame(rows)


STRATS = [  # id, name, source, builder, main kwargs, neighbours, params text
    ("N1", "Holy Grail 15m", "Connors & Raschke, Street Smarts (1995)", n1_holy_grail_15m, {"thr": 30.0},
     [{"thr": 25.0}, {"thr": 35.0}]),
    ("N1d", "Holy Grail daily signal, day-flat", "Connors & Raschke, Street Smarts (1995)", n1d_holy_grail_daily, {"thr": 30.0},
     [{"thr": 25.0}, {"thr": 35.0}]),
    ("N2", "ADX Gapper", "Connors & Raschke, Street Smarts (1995)", n2_adx_gapper, {"thr": 30.0}, [{"thr": 25.0}, {"thr": 35.0}]),
    ("N3", "Momentum Pinball (LBR/RSI first-hour break)", "Connors & Raschke, Street Smarts (1995)", n3_momentum_pinball,
     {"lo_thr": 30.0, "hi_thr": 70.0}, [{"lo_thr": 25.0, "hi_thr": 75.0}, {"lo_thr": 35.0, "hi_thr": 65.0}]),
    ("N4", "Trend day after the first hour (open at one end, holding the other)", "Linda Raschke trend-day rules (LBR Group)",
     n4_trend_day, {"k": 0.15}, [{"k": 0.10}, {"k": 0.20}]),
    ("N5", "Elder Triple Screen intraday (1h MACD-hist tide, 15m Force Index wave)", "A. Elder, Trading for a Living (1993)",
     n5_triple_screen, {"fi_span": 2}, [{"fi_span": 1}, {"fi_span": 3}]),
]


# ------------------------------------------------------------------------------------------------ prop eval
def eval_odds(tr, target, max_loss, soft, horizon=None):
    """Rolling start every trading day; each trade risks $RISK (R incl. costs x $RISK). EOD trailing floor locks at +$100,
    open losses ignored (closed-trade sim), soft daily stop pauses the day. Open at data end = not counted."""
    if len(tr) == 0:
        return None, None
    days = [str(d.date()) for d in sorted(set(H.load_bars("NQ", "5m")["day"])) if pd.Timestamp("2021-10-18") <= d <= pd.Timestamp(H.END)]
    t = tr.assign(d=pd.to_datetime(tr["day"]).dt.strftime("%Y-%m-%d"))
    by = {k: g.sort_values("entry_t")["r"].to_numpy(float) for k, g in t.groupby("d")}
    pos = {d: i for i, d in enumerate(days)}
    res = []
    for s in range(len(days)):
        bal, hi, floor, out, n = 0.0, 0.0, -max_loss, None, 0
        for d in days[s:]:
            n += 1
            if horizon and n > horizon:
                out = "timeout"
                break
            dp = 0.0
            for r in by.get(d, ()):
                if np.isnan(r) or dp <= -soft:
                    continue
                bal += r * RISK
                dp += r * RISK
                if bal <= floor:
                    out = "fail"
                    break
            if out:
                break
            if bal >= target:
                out = "pass"
                break
            hi = max(hi, bal)
            floor = min(max(floor, hi - max_loss), 100.0)
        if out:
            res.append((out, n))
    if not res:
        return None, None
    p = [n for o, n in res if o == "pass"]
    return round(100 * len(p) / len(res), 1), (int(np.median(p)) if p else None)


def evals(tr):
    """Pass odds with no time limit (paths that never end before the data end are not counted) and within 40 trading days
    (the bots' usual yardstick; a path still open at day 40 counts as not passed)."""
    p50, d50 = eval_odds(tr, 3000.0, 2000.0, 1000.0)
    p25, d25 = eval_odds(tr, 1500.0, 1000.0, 600.0)
    p50_40, _ = eval_odds(tr, 3000.0, 2000.0, 1000.0, horizon=40)
    p25_40, _ = eval_odds(tr, 1500.0, 1000.0, 600.0, horizon=40)
    return {"p50k": p50, "days50k": d50, "p25k": p25, "days25k": d25, "p50k_40d": p50_40, "p25k_40d": p25_40}


# ------------------------------------------------------------------------------------------------ scoring
def periods(tr, sym):
    st = H.stats(tr, sym=sym)
    out = []
    for name, _, _ in H.PERIODS:
        r = st.loc[name]
        out.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]), "pf": float(r["PF"]) if pd.notna(r["PF"]) else None,
                    "net": float(r["net$"]), "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]),
                    "win_pct": float(r["win%"]) if pd.notna(r["win%"]) else None})
    return out, st


def run_one(sid, name, src, fn, kw, nbrs):
    print(f"== {sid} {name}", flush=True)
    sig = fn("NQ", **kw)
    v = H.verdict(sig, "NQ", n_variants=N_VARIANTS, n_placebo=N_PLACEBO, sim_kw={"one_at_a_time": True, "eod_mod": FLAT},
                  title=f"{sid} {name} NQ")
    tr = v["trades"]
    tr.to_csv(os.path.join(HERE, f"trades_{sid}_NQ.csv"), index=False)
    per, st = periods(tr, "NQ")
    # neighbours
    nb = []
    for k in nbrs:
        t2 = H.simulate(fn("NQ", **k), "NQ", one_at_a_time=True, eod_mod=FLAT)
        p2, _ = periods(t2, "NQ")
        nb.append({"params": k, "net_2021_25": p2[0]["net"], "pf_2021_25": p2[0]["pf"], "periods": p2})
    # ES
    tes = H.simulate(fn("ES", **kw), "ES", one_at_a_time=True, eod_mod=FLAT)
    tes.to_csv(os.path.join(HERE, f"trades_{sid}_ES.csv"), index=False)
    pes, _ = periods(tes, "ES") if len(tes) else ([], None)
    # month share
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum() if len(tr) else pd.Series(dtype=float)
    tot = float(m.sum())
    msh = round(float(m.max() / tot), 3) if tot > 0 else None
    ev = evals(tr)
    corr = H.corr_with_current(H.daily(tr, sym="NQ")) if len(tr) else {}
    per_ok = bool(st.attrs.get("survivor_periods")) and not st.attrs.get("empty_periods")
    es_ok = bool(pes) and pes[0]["net"] > 0
    nb_ok = all(x["net_2021_25"] > 0 for x in nb)
    wk = [p["per_week"] for p in per]
    freq_ok = all(2 <= w <= 4 for w in wk)
    fails = []
    if not per_ok:
        bad = [p["name"] for p in per if not (p["net"] > 0 and (p["pf"] or 0) >= 1.15)]
        fails.append("periods " + ", ".join(bad))
    if v["placebo_dir"]["p"] >= 0.05:
        fails.append(f"placebo side p {v['placebo_dir']['p']}")
    if v["placebo_time"]["p"] >= 0.05:
        fails.append(f"placebo time p {v['placebo_time']['p']}")
    if not (v["dsr"].get("dsr", 0) >= 0.95):
        fails.append(f"DSR {v['dsr'].get('dsr')}")
    if not es_ok:
        fails.append("ES 2025 net <= 0")
    if not nb_ok:
        fails.append("a neighbour loses 2021-25")
    if msh is None or msh > 0.4:
        fails.append(f"month share {msh}")
    surv = not fails
    if surv and not freq_ok:
        fails.append("frequency outside 2-4/wk (add-on only)")
    return {"id": sid, "name": name, "source": src, "family": "trend", "data": "NQ/ES 5m TradingView exports, harness",
            "params": kw, "neighbours": nb, "variants": 4, "periods": per,
            "es": {"net_2021_25": pes[0]["net"] if pes else 0.0, "periods": pes}, "placebo_p_side": v["placebo_dir"]["p"], "placebo_p_time": v["placebo_time"]["p"],
            "dsr": v["dsr"].get("dsr"), "dsr_detail": v["dsr"], "month_share_max": msh, "role": "strategy",
            "eval": ev, "corr_live": corr,
            "by_year": st.attrs.get("by_year"), "all": st.loc["ALL"].to_dict(),
            "verdict": "SURVIVOR" if surv else "FAIL", "why": "; ".join(fails) if fails else "passes every gauntlet line"}


def main():
    only = [a for a in sys.argv[1:] if a in {s[0] for s in STRATS}]
    res = [run_one(*s) for s in STRATS if not only or s[0] in only]
    json.dump(res, open(os.path.join(HERE, "results.json" if not only else f"results_{'_'.join(only)}.json"), "w"), indent=1, default=str)
    write_md(res, "results.md" if not only else f"results_{'_'.join(only)}.md")


def _ev(e):
    f = lambda p, d: "n/a" if p is None else f"{p:.0f}%" + (f" {d}d" if d else "")
    return f"{f(e['p50k'], e['days50k'])} / {f(e['p25k'], e['days25k'])} (in 40d: {f(e.get('p50k_40d'), None)} / {f(e.get('p25k_40d'), None)})"


def write_md(res, fname="results.md"):
    md = ["| id | rule | tr/wk P1/P2/P3/P4 | PF P1/P2/P3/P4 | net $ P1/P2/P3/P4 (1 micro) | maxDD P1 | p side/time | DSR | ES 2025 net | nbrs 2021-25 net | month max | 50K / 25K eval pass, median days | corr LIT/ATLAS | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        P = r["periods"]
        j = lambda k, f: " / ".join(f(p[k]) for p in P)
        es = f'{r["es"]["periods"][0]["net"]:+,.0f} ({r["es"]["periods"][0]["trades"]} tr)' if r["es"]["periods"] else "0 trades"
        md.append(f"| {r['id']} | {r['name']} | {j('per_week', lambda x: f'{x:.1f}')} | {j('pf', lambda x: f'{x:.2f}' if x is not None else '-')} | "
                  f"{j('net', lambda x: f'{x:+,.0f}')} | {P[0]['max_dd']:,.0f} | {r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | "
                  f"{es} | " + " / ".join(f"{x['net_2021_25']:+,.0f}" for x in r["neighbours"]) +
                  f" | {r['month_share_max']} | {_ev(r['eval'])} | "
                  f"{r['corr_live'].get('lit_usd')} / {r['corr_live'].get('atlas_usd')} | {r['verdict']}: {r['why']} |")
    open(os.path.join(HERE, fname), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    if "--md" in sys.argv:
        res = json.load(open(os.path.join(HERE, "results.json")))
        if "--evals" in sys.argv:      # recompute the prop-fit numbers from the saved trades (no strategy re-run)
            for r in res:
                tr = pd.read_csv(os.path.join(HERE, f"trades_{r['id']}_NQ.csv"))
                tr["day"] = pd.to_datetime(tr["day"])
                r["eval"] = evals(tr)
                r["dsr_detail"] = H.deflated_sharpe(H.daily(tr, sym="NQ"), N_VARIANTS)
                r["es"]["net_2021_25"] = r["es"]["periods"][0]["net"] if r["es"]["periods"] else 0.0
                r.setdefault("role", "strategy")
            json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
        write_md(res)
    else:
        main()
