"""Foundry wave 2 lane s-calendar2: the 3 pre-registered rules of PREREG.md (commit 9cb57279) + addendum A T1-T2 (commit bb21371d), NQ + ES. Paper research only.
-> results.json (wave schema), results.md, trades_<id>_<sym>.csv.

    python -X utf8 research/foundry/s-calendar2/run.py            # everything (placebos 200 x 2 per main rule)
    python -X utf8 research/foundry/s-calendar2/run.py --quick    # no placebos (smoke)
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (ROOT, os.path.join(ROOT, "tools", "quant"), os.path.join(ROOT, "research", "foundry", "calendar")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402
from tools.quant import events_study as EVS  # noqa: E402

N_VARIANTS = 20                     # 12 (section 2) + 8 (addendum A, bb21371d)
FAMILY = "s-calendar2"
QUICK = "--quick" in sys.argv
RISK = 250.0
PROP_NOTE = "fits every MFFU account (each trade is one session, 18:00 -> 15:55 ET, no weekend hold)"


# ------------------------------------------------------------------------------------------------ day frame
def frame(sym):
    b = H.load_bars(sym, "5m")
    g = H.day_table(sym)
    tr = pd.concat([g["h"] - g["l"], (g["h"] - g["pc"]).abs(), (g["l"] - g["pc"]).abs()], axis=1).max(axis=1)
    g["atr"] = tr.rolling(14).mean().shift(1)
    g["t18"] = b[b["mod"] >= 18 * 60].groupby("day")["t"].min()
    g["t1600"] = b[b["mod"] == 960].groupby("day")["t"].min()
    g["t1600"] = g["t1600"].fillna(b.groupby("day")["t"].max())
    g.index = pd.DatetimeIndex(g.index)
    g = g[g.index.dayofweek < 5]                       # trading days only (a Sunday-dated stub, if any, is not a day)
    ym = g.index.to_period("M")
    g["pos"] = g.groupby(ym).cumcount() + 1            # 1 = first trading day of the month
    g["from_end"] = g.groupby(ym).cumcount(ascending=False)   # 0 = last trading day of the month
    first_m, last_m = ym.min(), ym.max()
    g.loc[ym == first_m, "pos"] = np.nan               # data starts mid-month: positions unknown
    g.loc[ym == last_m, "from_end"] = np.nan           # data ends mid-month: month end unknown
    return g


def full_session(g, mask, side=1, stop_atr=1.0):
    rows = []
    for day in g.index[pd.Series(mask, index=g.index).fillna(False).to_numpy(bool)]:
        x = g.loc[day]
        if not (np.isfinite(x["atr"]) and np.isfinite(x["t18"])):
            continue
        rows.append({"time": int(x["t18"]), "side": side, "stop_pts": stop_atr * x["atr"], "exit_time": int(x["t1600"])})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ K1 Ariel monthly effect
def k1(g, sym, last=9):
    nxt_last = g["from_end"] == 0                      # day -1 of next month = last trading day of this month
    return full_session(g, nxt_last | (g["pos"] <= last), 1)


# ------------------------------------------------------------------------------------------------ K2 dash for cash
T1_SWITCH = pd.Timestamp("2024-05-28")


def k2(g, sym, shift=0):
    base = np.where(g.index < T1_SWITCH, 3, 2) + shift      # T-3 under T+2, T-2 under T+1; shift +1 = a day earlier
    return full_session(g, g["from_end"].to_numpy() == base, -1)


# ------------------------------------------------------------------------------------------------ K3 lunar cycle
def new_moons_utc(y0=2020, y1=2028):
    """Meeus, Astronomical Algorithms ch. 49: true new moons (main periodic terms), UTC (TT-UTC ~69 s ignored)."""
    out = []
    for k in range(int((y0 - 2000) * 12.3685) - 1, int((y1 - 2000) * 12.3685) + 2):
        T = k / 1236.85
        jde = 2451550.09766 + 29.530588861 * k + 0.00015437 * T**2 - 0.000000150 * T**3 + 0.00000000073 * T**4
        E = 1 - 0.002516 * T - 0.0000074 * T**2
        M = math.radians((2.5534 + 29.10535670 * k - 0.0000014 * T**2) % 360)
        Mp = math.radians((201.5643 + 385.81693528 * k + 0.0107582 * T**2) % 360)
        F = math.radians((160.7108 + 390.67050284 * k - 0.0016118 * T**2) % 360)
        Om = math.radians((124.7746 - 1.56375588 * k + 0.0020672 * T**2) % 360)
        jde += (-0.40720 * math.sin(Mp) + 0.17241 * E * math.sin(M) + 0.01608 * math.sin(2 * Mp) + 0.01039 * math.sin(2 * F)
                + 0.00739 * E * math.sin(Mp - M) - 0.00514 * E * math.sin(Mp + M) + 0.00208 * E * E * math.sin(2 * M)
                - 0.00111 * math.sin(Mp - 2 * F) - 0.00057 * math.sin(Mp + 2 * F) + 0.00056 * E * math.sin(2 * Mp + M)
                - 0.00042 * math.sin(3 * Mp) + 0.00042 * E * math.sin(M + 2 * F) + 0.00038 * E * math.sin(M - 2 * F)
                - 0.00024 * E * math.sin(2 * Mp - M) - 0.00017 * math.sin(Om))
        out.append(pd.Timestamp("2000-01-01 12:00", tz="UTC") + pd.Timedelta(days=jde - 2451545.0))
    return pd.DatetimeIndex(out)


NM_ET_DATES = pd.DatetimeIndex(new_moons_utc().tz_convert(H.ET).tz_localize(None).normalize())


def k3(g, sym, half=7):
    d = g.index.values.astype("datetime64[D]").astype(np.int64)
    nm = NM_ET_DATES.values.astype("datetime64[D]").astype(np.int64)
    dist = np.abs(d[:, None] - nm[None, :]).min(axis=1)
    return full_session(g, dist <= half, 1)


# ------------------------------------------------------------------------------------------------ addendum A: T1 / T2
NYSE_HOL = pd.DatetimeIndex(pd.to_datetime("""2021-11-25 2021-12-24 2022-01-17 2022-02-21 2022-04-15 2022-05-30 2022-06-20 2022-07-04
2022-09-05 2022-11-24 2022-12-26 2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-11-23
2023-12-25 2024-01-01 2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25 2025-01-01
2025-01-09 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25 2026-01-01 2026-01-19
2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25""".split()))


def nyse_pos(g):
    d = g.index[~g.index.isin(NYSE_HOL)]
    ym = d.to_period("M")
    f = pd.DataFrame(index=d)
    f["pos"] = f.groupby(ym).cumcount() + 1
    f["from_end"] = f.groupby(ym).cumcount(ascending=False)
    f.loc[ym == ym.min(), "pos"] = np.nan
    f.loc[ym == ym.max(), "from_end"] = np.nan
    return f.reindex(g.index)


def t1(g, sym, last=3):
    f = nyse_pos(g)
    return full_session(g, (f["from_end"] == 0) | (f["pos"] <= last), 1)


def t2(g, sym, stop=1.0):
    d = g.index[~g.index.isin(NYSE_HOL)]
    pre = {d[d < h].max() for h in NYSE_HOL if (d < h).any() and d.min() < h <= g.index.max()}
    return full_session(g, g.index.isin(list(pre)), 1, stop)


RULES = [
    ("K1", "Monthly effect: long trading days -1..+9", "Ariel 1987 JFE 'A monthly effect in stock returns'", k1, {"last": 9},
     [{"last": 8}, {"last": 10}]),
    ("K2", "Dash for cash: short the month-end liquidity sale day (T-3 under T+2, T-2 under T+1)",
     "Etula, Rinne, Suominen & Vaittinen 2020 RFS 33(1) 'Dash for cash'", k2, {"shift": 0}, [{"shift": 1}, {"shift": -1}]),
    ("K3", "Lunar cycle: long the new-moon window (+-7 calendar days)", "Dichev & Janes 2003 J. Investing; Yuan, Zheng & Zhu 2006 JEF",
     k3, {"half": 7}, [{"half": 6}, {"half": 8}]),
    ("T1", "Turn of the month, one session at a time (NYSE days -1..+3)", "Lakonishok & Smidt 1988 RFS", t1, {"last": 3},
     [{"last": 2}, {"last": 4}]),
    ("T2", "Pre-holiday, one session (last NYSE day before each holiday)", "Ariel 1990 JF; Lakonishok & Smidt 1988", t2, {"stop": 1.0},
     [{"stop": 0.75}, {"stop": 1.25}]),
]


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


def run_one(fn, g, sym, kw):
    sig = fn(g, sym, **kw)
    tr = H.simulate(sig, sym)
    return sig, tr, H.stats(tr, sym=sym)


def main():
    G = {s: frame(s) for s in ("NQ", "ES")}
    results = []
    for rid, name, src, fn, kw, nbs in RULES:
        g = G["NQ"]
        sig, tr, st = run_one(fn, g, "NQ", kw)
        tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
        pdir = H.placebo(sig, "NQ", 200, "direction") if not QUICK else {"p": None}
        ptim = H.placebo(sig, "NQ", 200, "time") if not QUICK else {"p": None}
        dsr = H.deflated_sharpe(H.daily(tr), N_VARIANTS).get("dsr")
        neigh = []
        for k in nbs:
            _, trn, stn = run_one(fn, g, "NQ", k)
            neigh.append({"params": k, "variants": 1, "periods": period_rows(trn, stn)})
        _, tr_es, st_es = run_one(fn, G["ES"], "ES", kw)
        tr_es.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
        es_rows = period_rows(tr_es, st_es)
        ev = evals(tr)
        corr = H.corr_with_current(H.daily(tr))
        ms = month_share(tr)
        prs = period_rows(tr, st)
        d = pd.to_datetime(tr["day"])
        pf21 = pf_of(tr.loc[d < "2026-01-01", "r"])
        pf26 = pf_of(tr.loc[d >= "2026-01-01", "r"])
        # ---- STRONG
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
        # ---- WATCH
        watch = (all(p["trades"] > 0 and p["net"] > 0 for p in prs) and (pf21 or 0) >= 1.10 and (pf26 or 0) >= 1.10 and nb_ok
                 and not QUICK and min(pdir["p"], ptim["p"]) < 0.10)
        verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")
        allr = tr["r"].to_numpy() * RISK
        r = {"id": rid, "name": name, "source": src, "family": FAMILY, "data": "NQ 5m 2021-10..2026-12-17 (ES 5m from 2025-04-14)",
             "params": kw, "neighbours": neigh, "variants": 4, "periods": prs, "es": {"periods": es_rows, "trades": int(len(tr_es))},
             "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
             "pf_2021_25": pf21, "pf_2026": pf26,
             "eval": ev.get("2026H1", {}), "eval_by_period": ev, "corr_live": corr,
             "all": {"trades": int(len(tr)), "net": round(float(allr.sum()), 0), "max_dd": round(dd(allr), 0),
                     "usd_month": round(float(allr.sum()) / ((pd.Timestamp(H.END) - pd.Timestamp("2021-10-01")).days / 30.437), 0)},
             "prop_note": PROP_NOTE, "prices": {"builder50k": 91.80, "builder25k": [63, 43], "rapid25k": 97.20},
             "verdict": verdict, "why": "; ".join(why) or "passes every STRONG check"}
        results.append(r)
        print(rid, verdict, r["why"], flush=True)
    json.dump(results, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    md = ["| id | rule | PF P1 / P2 / P3 / fresh | net $ at $250 risk P1 / P2 / P3 / fresh | $/mo P1 / P2 / P3 / fresh | tr/wk | maxDD ALL | p side / time | DSR | ES 2025 net | neighbours 2021-25 net | top month | 50K pass / days (H1) | 25K pass / days (H1) | corr LIT / ATLAS | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        P, e = r["periods"], r["eval"]
        md.append(f"| {r['id']} | {r['name']} | " + " / ".join(str(p['pf']) for p in P) + " | " + " / ".join(f"{p['net']:+,.0f}" for p in P)
                  + " | " + " / ".join(f"{p['usd_month']:+,.0f}" for p in P) + " | " + " / ".join(f"{p['per_week']:.1f}" for p in P)
                  + f" | {r['all']['max_dd']:,.0f} | {r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {r['es']['periods'][0]['net']:+,.0f} | "
                  + " / ".join(f"{n['periods'][0]['net']:+,.0f}" for n in r["neighbours"]) + f" | {r['month_share_max']} | "
                  f"{e.get('p50k')}% / {e.get('days50k')} | {e.get('p25k')}% / {e.get('days25k')} | {r['corr_live'].get('lit_usd')} / {r['corr_live'].get('atlas_usd')} | {r['verdict']} |")
    open(os.path.join(HERE, "results.md"), "w").write("\n".join(md) + "\n\nWhy:\n" + "\n".join(f"- {r['id']}: {r['why']}" for r in results) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
