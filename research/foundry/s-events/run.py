"""Foundry wave 3 lane s-events: the 4 pre-registered event-timing rules of PREREG.md (commit b40c83f1), NQ + ES. Paper research only.
-> results.json (wave schema), results.md, trades_<id>_<sym>.csv.

    python -X utf8 research/foundry/s-events/run.py            # everything (placebos 200 x 2 per main rule)
    python -X utf8 research/foundry/s-events/run.py --quick    # no placebos (smoke)
"""
from __future__ import annotations

import json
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

N_VARIANTS = 12
FAMILY = "s-events"
QUICK = "--quick" in sys.argv
RISK = 250.0
EVENT_SLIP = 2          # ticks per fill on release days (E1, E2, E4); E3 = harness default 1
PROP_NOTE = ("fits every MFFU account (intraday, flat by 16:00 ET, no overnight / weekend; first entry is 15+ min after the "
             "release, outside the Rapid funded -2/+2 min news ban)")


# ------------------------------------------------------------------------------------------------ calendars
def cal():
    v = pd.read_csv(os.path.join(ROOT, "research", "quant", "events", "calendar_verified.csv"))
    v = v[(v["use"] == True) & v["kind"].isin(["cpi", "nfp", "ppi"])]  # noqa: E712
    tier1 = set(v["date"])
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    fomc = sorted(set(ev.loc[ev["event"].str.startswith("FOMC rate decision"), "date"]))
    rs = set(pd.read_csv(os.path.join(HERE, "retail_sales_dates.csv"))["date"])
    return tier1, set(fomc), rs


def ism_days(b, excl):
    days = sorted(set(b.loc[b["mod"] == 570, "day"].dt.strftime("%Y-%m-%d")))
    by = {}
    for d in days:
        by.setdefault(d[:7], []).append(d)
    keys = sorted(by)
    out = set()
    for k in keys[1:]:                                   # first month of the file may be partial
        ds = by[k]
        out.add(ds[0])
        if len(ds) >= 3:
            out.add(ds[2])
    return out - excl


def frame(sym):
    g = H.day_table(sym)
    tr = pd.concat([g["h"] - g["l"], (g["h"] - g["pc"]).abs(), (g["l"] - g["pc"]).abs()], axis=1).max(axis=1)
    g["atr"] = tr.rolling(14).mean().shift(1)
    g.index = pd.DatetimeIndex(g.index).strftime("%Y-%m-%d")
    return g


# ------------------------------------------------------------------------------------------------ rules
def range_break(b, days, sym, r0, rmin, cut, tgt_r=2.0):
    """Range r0 .. r0+rmin (minutes of day ET); first 5m close beyond it from r0+rmin to cut -> next bar open."""
    tick = H.tick_of(sym)
    rows = []
    bb = b[b["day"].dt.strftime("%Y-%m-%d").isin(days)]
    for day, x in bb.groupby(bb["day"].dt.strftime("%Y-%m-%d")):
        rg = x[(x["mod"] >= r0) & (x["mod"] < r0 + rmin)]
        if len(rg) != rmin // 5:
            continue
        hi, lo = rg["high"].max(), rg["low"].min()
        if not hi > lo:
            continue
        w = x[(x["mod"] >= r0 + rmin) & (x["mod"] < cut)]
        for t, mod, c in zip(w["t"], w["mod"], w["close"]):
            side = 1 if c > hi else (-1 if c < lo else 0)
            if side:
                stop = lo - tick if side == 1 else hi + tick
                exit_t = int(x.loc[x["mod"] == 960, "t"].min()) if (x["mod"] == 960).any() else np.nan
                rows.append({"time": int(t) + 300, "side": side, "stop": stop, "tgt_r": tgt_r, "exit_time": exit_t, "day": day})
                break
    s = pd.DataFrame(rows)
    if len(s) == 0:
        return s
    # target = 2R from the actual next-bar open fill (the harness fills at the open; R known at the fill)
    T, O, *_ = H.arrays(sym)
    i = np.clip(np.searchsorted(T, s["time"].to_numpy(np.int64)), 0, len(T) - 1)
    fill = O[i]
    risk = np.abs(fill - s["stop"].to_numpy(float))
    keep = (risk > 0) & (np.sign(fill - s["stop"].to_numpy(float)) == s["side"].to_numpy())
    s["target"] = fill + s["side"] * s["tgt_r"] * risk
    s = s[keep].drop(columns=["tgt_r", "day"])
    return s.dropna(subset=["exit_time"]).reset_index(drop=True)


def day_after_fomc(b, g, fomc, sym, stop_atr=1.0):
    rows = []
    days = list(g.index)
    pos = {d: i for i, d in enumerate(days)}
    bd = b["day"].dt.strftime("%Y-%m-%d")
    for d in sorted(fomc):
        if d not in pos or pos[d] + 1 >= len(days):
            continue
        x = b[bd == d]
        o14 = x.loc[x["mod"] == 840, "open"]
        c1555 = x.loc[x["mod"] == 955, "close"]
        if len(o14) == 0 or len(c1555) == 0:
            continue
        mv = float(c1555.iloc[0] - o14.iloc[0])
        if mv == 0:
            continue
        n = days[pos[d] + 1]
        y = b[bd == n]
        t930 = y.loc[y["mod"] == 570, "t"]
        t16 = y.loc[y["mod"] == 960, "t"]
        a = g.loc[n, "atr"]
        if len(t930) == 0 or len(t16) == 0 or not np.isfinite(a):
            continue
        rows.append({"time": int(t930.iloc[0]), "side": 1 if mv > 0 else -1, "stop_pts": stop_atr * a, "exit_time": int(t16.iloc[0])})
    return pd.DataFrame(rows)


def build(sym, C):
    b = H.load_bars(sym, "5m")
    g = frame(sym)
    tier1, fomc, rs = C
    excl = tier1 | fomc
    rs_only = sorted(rs - excl)
    ism = sorted(ism_days(b, excl))
    e4 = sorted(tier1 | rs)
    return b, g, {"rs_only": rs_only, "ism": ism, "e4": e4, "fomc": fomc}


RULES = [
    ("E1", "Retail-sales 08:30 15-min range break (RS-only days)", "Andersen, Bollerslev, Diebold & Vega 2003; Crabel opening range",
     "e1", {"rmin": 15}, [{"rmin": 10}, {"rmin": 20}], EVENT_SLIP),
    ("E2", "ISM 10:00 15-min range break", "Andersen et al. 2003 (ISM / NAPM)", "e2", {"rmin": 15}, [{"rmin": 10}, {"rmin": 20}], EVENT_SLIP),
    ("E3", "Day-after-FOMC drift (direction of the 14:00-15:55 Fed-day move, next RTH session)", "Neuhierl & Weber 2018/2021 'Monetary momentum'",
     "e3", {"stop_atr": 1.0}, [{"stop_atr": 0.75}, {"stop_atr": 1.25}], 1),
    ("E4", "Release-hour range (08:30-09:30) break at the open, CPI/NFP/PPI/RS days", "Andersen & Bollerslev 1998; Crabel opening range",
     "e4", {"tgt_r": 2.0}, [{"tgt_r": 1.5}, {"tgt_r": 2.5}], EVENT_SLIP),
]


def signals(kind, kw, sym, b, g, S):
    if kind == "e1":
        return range_break(b, S["rs_only"], sym, 510, kw["rmin"], 660)
    if kind == "e2":
        return range_break(b, S["ism"], sym, 600, kw["rmin"], 720)
    if kind == "e3":
        return day_after_fomc(b, g, S["fomc"], sym, kw["stop_atr"])
    if kind == "e4":
        return range_break(b, S["e4"], sym, 510, 60, 660, kw["tgt_r"])
    raise KeyError(kind)


# ------------------------------------------------------------------------------------------------ measures
def months_in(name):
    _, a, z = next(p for p in H.PERIODS if p[0] == name)
    return (pd.Timestamp(z) - pd.Timestamp(a)).days / 30.437


def dd(x):
    c = np.cumsum(x)
    return float((np.maximum.accumulate(np.maximum(c, 0)) - c).max()) if len(c) else 0.0


def period_rows(tr, st):
    out = []
    day = pd.to_datetime(tr["day"]) if len(tr) else pd.Series([], dtype="datetime64[ns]")
    for name, a, z in H.PERIODS:
        if name not in st.index:
            out.append({"name": name, "trades": 0, "per_week": 0.0, "pf": None, "net": 0.0, "usd_month": 0.0, "max_dd": 0.0,
                        "win_pct": None, "net_1micro": 0.0})
            continue
        x = st.loc[name]
        m = (day >= a) & (day <= z)
        r250 = (tr.loc[m, "r"] * RISK).to_numpy()
        out.append({"name": name, "trades": int(x["trades"]), "per_week": float(x["tr_wk"]),
                    "pf": None if pd.isna(x["PF"]) else float(x["PF"]),
                    "net": round(float(r250.sum()), 0), "usd_month": round(float(r250.sum() / months_in(name)), 0),
                    "max_dd": round(dd(r250), 0), "win_pct": None if pd.isna(x["win%"]) else float(x["win%"]),
                    "net_1micro": float(x["net$"])})
    return out


def month_share(tr):
    if len(tr) == 0 or tr["r"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["r"].sum()
    return round(float(m.max() / tr["r"].sum()), 3)


def evals(tr):
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"]).dt.strftime("%Y-%m-%d")
    out = {}
    for (name, _, _), (ename, _, _) in zip(H.PERIODS, EVS.PERIODS):
        e50 = EVS.eval_sim(t[["day", "entry_t", "r"]], ename, target=3000, max_loss=2000, soft=1000, room_f=1.0, cap=RISK)
        e25 = EVS.eval_sim(t[["day", "entry_t", "r"]], ename, target=1500, max_loss=1000, soft=600, room_f=1.0, cap=RISK)
        out[name] = {"p50k": e50.get("pass"), "days50k": e50.get("med_days"), "p25k": e25.get("pass"), "days25k": e25.get("med_days")}
    return out


def pf_of(r):
    w, l = r[r > 0].sum(), -r[r < 0].sum()
    return round(float(w / l), 3) if l > 0 else None


def run_one(kind, kw, sym, b, g, S, slip):
    sig = signals(kind, kw, sym, b, g, S)
    tr = H.simulate(sig, sym, slip_ticks=slip)
    return sig, tr, H.stats(tr, sym=sym)


def main():
    C = cal()
    B = {s: build(s, C) for s in ("NQ", "ES")}
    nq_b, nq_g, nq_S = B["NQ"]
    counts = {k: len(v) for k, v in nq_S.items()}
    print("event days:", counts, flush=True)
    results = []
    for rid, name, src, kind, kw, nbs, slip in RULES:
        sig, tr, st = run_one(kind, kw, "NQ", nq_b, nq_g, nq_S, slip)
        tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
        skw = {"slip_ticks": slip}
        pdir = H.placebo(sig, "NQ", 200, "direction", sim_kw=skw) if not QUICK else {"p": None}
        ptim = H.placebo(sig, "NQ", 200, "time", sim_kw=skw) if not QUICK else {"p": None}
        dsr = H.deflated_sharpe(H.daily(tr), N_VARIANTS).get("dsr")
        neigh = []
        for k in nbs:
            _, trn, stn = run_one(kind, k, "NQ", nq_b, nq_g, nq_S, slip)
            neigh.append({"params": k, "variants": 1, "periods": period_rows(trn, stn)})
        es_b, es_g, es_S = B["ES"]
        _, tr_es, st_es = run_one(kind, kw, "ES", es_b, es_g, es_S, slip)
        tr_es.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
        es_rows = period_rows(tr_es, st_es)
        ev = evals(tr)
        corr = H.corr_with_current(H.daily(tr))
        ms = month_share(tr)
        prs = period_rows(tr, st)
        d = pd.to_datetime(tr["day"])
        pf21 = pf_of(tr.loc[d < "2026-01-01", "r"])
        pf26 = pf_of(tr.loc[d >= "2026-01-01", "r"])
        why = []
        bad = [p["name"] for p in prs if not (p["trades"] > 0 and p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF)]
        if bad:
            why.append("net<=0 or PF<1.15 in " + ", ".join(bad))
        if not QUICK and not (pdir["p"] < 0.05 and ptim["p"] < 0.05):
            why.append(f"placebo p side {pdir['p']} / time {ptim['p']}")
        if dsr is None or not dsr >= 0.95:
            why.append(f"DSR {dsr}")
        es1 = es_rows[0]
        if not es1["net"] > 0:
            why.append(f"ES 2025 Apr-Dec net {es1['net']:+.0f}")
        nb_ok = all(n_["periods"][0]["net"] > 0 for n_ in neigh)
        if not nb_ok:
            why.append("neighbour 2021-25 net " + " / ".join(f"{n_['periods'][0]['net']:+.0f}" for n_ in neigh))
        if ms is None or ms > 0.40:
            why.append(f"top month share {ms}")
        watch = (all(p["trades"] > 0 and p["net"] > 0 for p in prs) and (pf21 or 0) >= 1.10 and (pf26 or 0) >= 1.10 and nb_ok
                 and not QUICK and min(pdir["p"], ptim["p"]) < 0.10)
        verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")
        allr = tr["r"].to_numpy() * RISK
        r = {"id": rid, "name": name, "source": src, "family": FAMILY,
             "data": "NQ 5m 2021-10..2026-12-17 (ES 5m from 2025-04-14); calendars: quant/events calendar_verified, events.csv FOMC, Census retail sales, ISM by rule",
             "params": kw, "slip_ticks_per_fill": slip, "neighbours": neigh, "variants": 3, "periods": prs,
             "es": {"periods": es_rows, "trades": int(len(tr_es))},
             "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
             "pf_2021_25": pf21, "pf_2026": pf26,
             "eval": ev.get("2026H1", {}), "eval_by_period": ev, "corr_live": corr,
             "all": {"trades": int(len(tr)), "net": round(float(allr.sum()), 0), "max_dd": round(dd(allr), 0),
                     "usd_month": round(float(allr.sum()) / ((pd.Timestamp(H.END) - pd.Timestamp("2021-10-01")).days / 30.437), 0)},
             "prop_note": PROP_NOTE, "prices": {"builder50k": 91.80, "builder25k": [63, 43], "rapid25k": 97.20},
             "verdict": verdict, "why": "; ".join(why) or "passes every STRONG check"}
        results.append(r)
        print(rid, verdict, r["why"], flush=True)
    results.append({"id": "E0", "name": "ATLAS only on event days (derived from quant/events V1, 12-20; no run)", "source": "Savor & Wilson 2013 as a filter",
                    "family": FAMILY, "variants": 0, "periods": [{"name": n, "usd_month": u} for n, u in
                                                                 zip([p[0] for p in H.PERIODS], [104, 251, 588, -512])],
                    "verdict": "FAIL", "why": "loses -$512/month in the fresh window (live minus V1)"})
    json.dump({"event_days": counts, "results": results}, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    md = ["| id | rule | PF P1 / P2 / P3 / fresh | net $ at $250 risk P1 / P2 / P3 / fresh | $/mo P1 / P2 / P3 / fresh | tr/wk | maxDD ALL | p side / time | DSR | ES 2025 net | neighbours 2021-25 net | top month | 50K pass / days (H1) | 25K pass / days (H1) | corr LIT / ATLAS | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        if r["id"] == "E0":
            continue
        P, e = r["periods"], r["eval"]
        md.append(f"| {r['id']} | {r['name']} | " + " / ".join(str(p['pf']) for p in P) + " | " + " / ".join(f"{p['net']:+,.0f}" for p in P)
                  + " | " + " / ".join(f"{p['usd_month']:+,.0f}" for p in P) + " | " + " / ".join(f"{p['per_week']:.2f}" for p in P)
                  + f" | {r['all']['max_dd']:,.0f} | {r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {r['es']['periods'][0]['net']:+,.0f} | "
                  + " / ".join(f"{n['periods'][0]['net']:+,.0f}" for n in r["neighbours"]) + f" | {r['month_share_max']} | "
                  f"{e.get('p50k')}% / {e.get('days50k')} | {e.get('p25k')}% / {e.get('days25k')} | {r['corr_live'].get('lit_usd')} / {r['corr_live'].get('atlas_usd')} | {r['verdict']} |")
    open(os.path.join(HERE, "results.md"), "w").write(f"Event days (NQ): {counts}\n\n" + "\n".join(md) + "\n\nWhy:\n" + "\n".join(f"- {r['id']}: {r['why']}" for r in results) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
