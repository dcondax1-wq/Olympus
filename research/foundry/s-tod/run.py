"""Foundry wave 4 lane s-tod: the 7 pre-registered time-of-day rules of PREREG.md (commit ea545a6f), NQ + ES. Paper research only.
-> results.json (wave schema), results.md, trades_<id>_NQ.csv / _ES.csv, mffu.json (s-funded's corrected MFFU sim on near-passers).

    python -X utf8 research/foundry/s-tod/run.py            # everything (placebos 200 x 2 per main rule)
    python -X utf8 research/foundry/s-tod/run.py --quick    # no placebos (smoke)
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
for p in (ROOT, os.path.join(ROOT, "tools", "quant"), os.path.join(HERE, "sprop")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402
from tools.quant import events_study as EVS  # noqa: E402
import mffu_sim as M  # noqa: E402

N_VARIANTS = 21
FAMILY = "s-tod"
QUICK = "--quick" in sys.argv
RISK = 250.0
MAXQ = 20
PREREG = "ea545a6f"
DATA_END = "2026-12-22"
PER = [("2021-10..2025-12", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"),
       ("2026Jul1-Oct16", "2026-07-01", "2026-10-16"), ("FRESH Oct17-Dec22", "2026-10-17", DATA_END)]
FH_END = 625          # last first-hour bar (10:25)
EXIT = 955            # exit at the open of the 15:55 bar


class Grid:
    def __init__(self, sym):
        self.sym = sym
        b = H.load_bars(sym, "5m")
        self.tick, self.pv = H.tick_of(sym), H.pv_of(sym)
        k = pd.MultiIndex.from_arrays([b["day"].values, b["mod"].values])
        f = pd.DataFrame({c: b[c].values for c in ("open", "high", "low", "close", "seg", "t")}, index=k)
        f = f[~f.index.duplicated()]
        self.P = {c: f[c].unstack() for c in f.columns}
        self.days = self.P["close"].index
        self.dow = pd.Series(pd.DatetimeIndex(self.days).dayofweek, index=self.days)
        d1 = H.load_bars(sym, "1d")
        tr = pd.concat([d1["high"] - d1["low"], (d1["high"] - d1["close"].shift()).abs(),
                        (d1["low"] - d1["close"].shift()).abs()], axis=1).max(axis=1)
        atr = tr.rolling(14).mean()
        atr.index = pd.DatetimeIndex(d1["day"].values)
        self.atr = prev_value(atr, self.days)
        self.ropen = self.P["open"][570]

    def cols(self, a, z):
        """bar start minutes a..z inclusive that exist."""
        return [m for m in range(a, z + 1, 5) if m in self.P["close"]]

    def lo(self, a, z):
        return self.P["low"][self.cols(a, z)].min(axis=1, skipna=False)

    def hi(self, a, z):
        return self.P["high"][self.cols(a, z)].max(axis=1, skipna=False)

    def seg_ok(self, a, z):
        s = self.P["seg"][self.cols(a, z)]
        return s.notna().all(axis=1) & (s.nunique(axis=1) == 1)


def prev_value(series, days):
    s = series.dropna().sort_index()
    idx = np.searchsorted(s.index.values, pd.DatetimeIndex(days).values, side="left") - 1
    out = np.where(idx >= 0, s.values[np.clip(idx, 0, None)], np.nan)
    return pd.Series(out, index=days)


def qty(G, dist):
    return max(1, min(MAXQ, int(math.floor(RISK / (dist * G.pv)))))


def late_side(G, D):
    """+1 / -1 / 0 using bars 09:30..D-5 (PREREG 'late side')."""
    fh_h, fh_l = G.hi(570, FH_END), G.lo(570, FH_END)
    d_h, d_l = G.hi(570, D - 5), G.lo(570, D - 5)
    s = np.where((d_h <= fh_h) & (d_l < fh_l), -1, np.where((d_l >= fh_l) & (d_h > fh_h), 1, 0))
    return pd.Series(s, index=G.days), fh_h, fh_l


def rows_to_df(rows):
    return pd.DataFrame(rows, columns=["time", "side", "stop", "exit_time", "qty"])


def fixed_entry(G, mask, side, entry, stop_fn, exit_mod=EXIT):
    """one signal per masked day at the open of bar `entry`; stop_fn(day, side, open) -> stop price."""
    op, t = G.P["open"].get(entry), G.P["t"].get(entry)
    if op is None or exit_mod not in G.P["open"]:
        return rows_to_df([])
    m = mask.fillna(False) & (side != 0) & op.notna() & G.atr.notna() & G.ropen.notna()
    m &= G.seg_ok(570, exit_mod) & G.P["open"][exit_mod].notna()
    texit = G.P["t"][exit_mod]
    rows = []
    for d in G.days[m.to_numpy(bool)]:
        sd, o = int(side[d]), float(op[d])
        sp = stop_fn(d, sd, o)
        if sp is None or not np.isfinite(sp) or (sp - o) * sd >= 0:
            continue
        rows.append((int(t[d]), sd, float(sp), int(texit[d]), qty(G, abs(o - sp))))
    return rows_to_df(rows)


def window_stop(G, a, z, minatr=0.10):
    lo, hi = G.lo(a, z), G.hi(a, z)

    def f(d, sd, o):
        if pd.isna(lo[d]) or pd.isna(hi[d]):
            return None
        m = minatr * float(G.atr[d])
        return min(float(lo[d]) - G.tick, o - m) if sd == 1 else max(float(hi[d]) + G.tick, o + m)
    return f


# ------------------------------------------------------------------------------------------------ the 7 rules
def t1(G, D=840, thursday=False):
    side, fh_h, fh_l = late_side(G, D)
    mask = pd.Series(True, index=G.days)
    if thursday:
        mask &= G.dow == 3

    def stop(d, sd, o):
        return float(fh_h[d]) + G.tick if sd == -1 else float(fh_l[d]) - G.tick
    return fixed_entry(G, mask, side, D, stop)


def t6(G, D=840):
    return t1(G, D, thursday=True)


def t2(G, D=840):
    side = pd.Series(np.sign(G.P["close"][D - 5] - G.ropen).fillna(0).astype(int), index=G.days)
    return fixed_entry(G, pd.Series(True, index=G.days), side, D, window_stop(G, D - 60, D - 5))


def t4(G, win=30):
    side = pd.Series(np.sign(G.P["close"][570 + win - 5] - G.ropen).fillna(0).astype(int), index=G.days)
    return fixed_entry(G, pd.Series(True, index=G.days), side, 840, window_stop(G, 780, 835))


def t5(G, thr=0.010):
    mv = (G.P["close"][945] - G.ropen) / G.ropen
    side = pd.Series(np.where(mv.abs() >= thr, np.sign(mv), 0), index=G.days).fillna(0).astype(int)
    return fixed_entry(G, pd.Series(True, index=G.days), side, 950, window_stop(G, 920, 945), exit_mod=960)


def scan_entry(G, mask, side, scan_a, scan_z, trig, stop_fn):
    """first bar in scan_a..scan_z whose close triggers (trig(day, mod, side) -> bool) -> enter at the next bar open."""
    m = mask.fillna(False) & (side != 0) & G.atr.notna() & G.seg_ok(570, EXIT) & G.P["open"][EXIT].notna()
    texit = G.P["t"][EXIT]
    C, O, T = G.P["close"], G.P["open"], G.P["t"]
    rows = []
    for d in G.days[m.to_numpy(bool)]:
        sd = int(side[d])
        for mod in range(scan_a, scan_z + 1, 5):
            if mod not in C or pd.isna(C.at[d, mod]):
                break
            if trig(d, mod, sd):
                e = mod + 5
                if e >= EXIT or pd.isna(O.at[d, e]):
                    break
                o = float(O.at[d, e])
                sp = stop_fn(d, sd, o, e)
                if sp is not None and np.isfinite(sp) and (sp - o) * sd < 0:
                    rows.append((int(T.at[d, e]), sd, float(sp), int(texit[d]), qty(G, abs(o - sp))))
                break
    return rows_to_df(rows)


def t3(G, lunch_end=810):
    side, _, _ = late_side(G, lunch_end)
    lh, ll = G.hi(720, lunch_end - 5), G.lo(720, lunch_end - 5)
    C = G.P["close"]

    def trig(d, mod, sd):
        return (C.at[d, mod] > lh[d]) if sd == 1 else (C.at[d, mod] < ll[d])

    def stop(d, sd, o, e):
        return float(ll[d]) - G.tick if sd == 1 else float(lh[d]) + G.tick
    return scan_entry(G, lh.notna() & ll.notna(), side, lunch_end, 895, trig, stop)


def t7(G, end=805):
    C, Hh, L = G.P["close"], G.P["high"], G.P["low"]
    cols = G.cols(570, 955)
    run_h = Hh[cols].cummax(axis=1).shift(1, axis=1)      # RTH high of all earlier bars
    run_l = L[cols].cummin(axis=1).shift(1, axis=1)
    res = []                                              # side decided at the trigger
    lo_w = {e: G.lo(e - 60, e - 5) for e in range(725, end + 10, 5)}
    hi_w = {e: G.hi(e - 60, e - 5) for e in range(725, end + 10, 5)}
    m = G.atr.notna() & G.seg_ok(570, EXIT) & G.P["open"][EXIT].notna()
    texit = G.P["t"][EXIT]
    for d in G.days[m.to_numpy(bool)]:
        for mod in range(720, end + 1, 5):
            c = C.at[d, mod] if mod in C else np.nan
            if pd.isna(c) or pd.isna(run_h.at[d, mod]):
                break
            sd = 1 if c > run_h.at[d, mod] else (-1 if c < run_l.at[d, mod] else 0)
            if sd == 0:
                continue
            e = mod + 5
            o = G.P["open"].at[d, e]
            if pd.isna(o):
                break
            o = float(o)
            mn = 0.10 * float(G.atr[d])
            sp = min(float(lo_w[e][d]) - G.tick, o - mn) if sd == 1 else max(float(hi_w[e][d]) + G.tick, o + mn)
            if np.isfinite(sp) and (sp - o) * sd < 0:
                res.append((int(G.P["t"].at[d, e]), sd, sp, int(texit[d]), qty(G, abs(o - sp))))
            break
    return rows_to_df(res)


RULES = [
    ("T1", "Afternoon trade toward the late extreme, first-hour extreme as the stop (14:00)",
     "m-study Handbook rules 1-2 + Dalton 'Mind over Markets'", t1, {"D": 840}, [{"D": 810}, {"D": 870}]),
    ("T2", "Afternoon drift with the day from the open (14:00 -> 15:55)",
     "Gao, Han, Li, Zhou 2018 intraday momentum, RTH move", t2, {"D": 840}, [{"D": 810}, {"D": 870}]),
    ("T3", "Lunch-range break after 13:30 toward the late side",
     "first principles + Handbook rule 2", t3, {"lunch_end": 810}, [{"lunch_end": 780}, {"lunch_end": 840}]),
    ("T4", "First-30-min direction (RTH only) traded 14:00 -> 15:55",
     "Gao et al. 2018, RTH-only first half hour", t4, {"win": 30}, [{"win": 15}, {"win": 60}]),
    ("T5", "15:50 close-imbalance window: day move >= 1% -> with it 15:50 -> 16:00",
     "Cheng & Madhavan 2009 LETF rebalancing + 15:50 closing-imbalance publication", t5, {"thr": 0.010}, [{"thr": 0.005}, {"thr": 0.015}]),
    ("T6", "T1 on Thursdays only", "Handbook rule 9 (Thursday biggest day)", t6, {"D": 840}, [{"D": 810}, {"D": 870}]),
    ("T7", "New RTH extreme at lunch (12:00-13:25) continues to 15:55",
     "Handbook rule 2 (lunch rarely holds the extreme)", t7, {"end": 805}, [{"end": 775}, {"end": 835}]),
]


# ------------------------------------------------------------------------------------------------ measures
def sim(sig, sym, pv):
    tr = H.simulate(sig, sym)
    if len(tr):
        tr["usd1"] = tr["pts"] * pv - H.comm_of(sym)
        tr["r"] = tr["usd"] / (tr["qty"] * tr["risk_pts"] * pv)
    return tr


def period_rows(st):
    out = []
    for name, *_ in PER:
        if name not in st.index:
            continue
        x = st.loc[name]
        out.append({"name": name, "trades": int(x["trades"]), "per_week": float(x["tr_wk"]),
                    "pf": None if pd.isna(x["PF"]) else float(x["PF"]), "net": float(x["net$"]), "usd_month": float(x["$/mo"]),
                    "max_dd": float(x["maxDD$"]), "win_pct": None if pd.isna(x["win%"]) else float(x["win%"])})
    return out


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else float("nan"))


def month_share(tr):
    if len(tr) == 0 or tr["usd"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tr["usd"].sum()), 3)


def evals(tr):
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"]).dt.strftime("%Y-%m-%d")
    out = {}
    for ename in ("2021-10..2025-12", "2026 Jan-Jun"):
        x = t[["day", "entry_t", "r"]]
        e50 = EVS.eval_sim(x, ename, target=3000, max_loss=2000, soft=1000, room_f=1.0, cap=RISK)
        e25 = EVS.eval_sim(x, ename, target=1500, max_loss=1000, soft=600, room_f=1.0, cap=RISK)
        er = EVS.eval_sim(x, ename, target=1500, max_loss=1000, soft=500, room_f=1.0, cap=RISK)
        out[ename] = {"p50k": e50.get("pass"), "days50k": e50.get("med_days"), "p25k": e25.get("pass"),
                      "days25k": e25.get("med_days"), "p_rapid25k": er.get("pass"), "days_rapid25k": er.get("med_days")}
    return out


def add_mae(tr, sym):
    """worst open loss $ of each trade (bars entry..exit), for the MFFU sim."""
    T, O, Hh, L, *_ = H.arrays(sym)
    pv = H.pv_of(sym)
    mae = []
    for r in tr.itertuples():
        i = int(np.searchsorted(T, r.entry_t))
        j = max(i + 1, int(np.searchsorted(T, r.exit_t)))
        if r.side == 1:
            w = (L[i:j].min() - r.entry)
        else:
            w = (r.entry - Hh[i:j].max())
        mae.append(min(0.0, float(w) * pv * r.qty - H.comm_of(sym) * r.qty))
    tr = tr.copy()
    tr["mae"] = np.minimum(np.array(mae), tr["usd"].to_numpy(float))
    return tr


def mffu(tr, start, end):
    """s-funded's corrected sim: an account bought on every trading day in [start, end]; paths run to the data end."""
    b = H.load_bars("NQ", "5m")
    days = sorted(d.strftime("%Y-%m-%d") for d in set(b["day"]) if "2021-10-18" <= d.strftime("%Y-%m-%d") <= DATA_END)
    t = tr.copy()
    t["d"] = pd.to_datetime(t["day"]).dt.strftime("%Y-%m-%d")
    by = {k: list(zip(g["usd"].astype(float), g["mae"].astype(float))) for k, g in t.sort_values("entry_t").groupby("d")}
    out = {}
    for key, (ev, fu, _) in M.CHAINS.items():
        res = []
        for si, s in enumerate(days):
            if not (start <= s <= end):
                continue
            rest = days[si:]
            if len(rest) < 40:
                continue
            it = iter([by.get(d, []) for d in rest] + [[]] * 400)
            res.append(M.run_chain(it, ev, fu))
        n = len(res)
        if not n:
            continue
        passed = [r for r in res if r["passed"]]
        pdays = [r["pass_day"] for r in passed]
        paid = [r for r in res if r["first_pay_day"]]
        out[key] = {"starts": n, "eval_pass_pct": round(100 * len(passed) / n, 1),
                    "eval_median_days": float(np.median(pdays)) if pdays else None,
                    "first_payout_pct_of_bought": round(100 * len(paid) / n, 1),
                    "first_payout_pct_of_passed": round(100 * len(paid) / len(passed), 1) if passed else None,
                    "owner_usd_mean_per_account": round(float(np.mean([r["owner_usd"] for r in res])), 0),
                    "fee": ev.price}
    return out


def main():
    G = {s: Grid(s) for s in ("NQ", "ES")}
    results, mf = [], {}
    for rid, name, src, fn, kw, nbs in RULES:
        g = G["NQ"]
        sig = fn(g, **kw)
        tr = sim(sig, "NQ", g.pv)
        tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
        st = H.stats(tr, periods=PER, sym="NQ")
        st1 = H.stats(tr, col="usd1", periods=PER, sym="NQ")
        pdir = H.placebo(sig, "NQ", 200, "direction") if not QUICK else {"p": None}
        ptim = H.placebo(sig, "NQ", 200, "time") if not QUICK else {"p": None}
        dsr = H.deflated_sharpe(H.daily(tr, end=DATA_END), N_VARIANTS).get("dsr")
        neigh = []
        for k in nbs:
            tn = sim(fn(g, **k), "NQ", g.pv)
            neigh.append({"params": k, "variants": 1, "periods": period_rows(H.stats(tn, periods=PER, sym="NQ"))})
        ge = G["ES"]
        tr_es = sim(fn(ge, **kw), "ES", ge.pv)
        tr_es.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
        st_es = H.stats(tr_es, periods=PER, sym="ES")
        ev = evals(tr)
        corr = H.corr_with_current(H.daily(tr))
        ms = month_share(tr)
        prs = period_rows(st)
        y26 = tr[pd.to_datetime(tr["day"]) >= "2026-01-01"]["usd"].to_numpy(float)
        p1 = prs[0] if prs else {"net": 0, "pf": 0}
        all_pos = len(prs) == 4 and all(p["net"] > 0 and p["trades"] > 0 for p in prs)
        n_pos = sum(1 for p in prs if p["net"] > 0)
        strong_periods = len(prs) == 4 and all(p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF for p in prs)
        es_rows = period_rows(st_es)
        es1 = next((p for p in es_rows if p["name"].startswith("2021")), None)
        nb_ok = all(n_["periods"] and n_["periods"][0]["net"] > 0 for n_ in neigh)
        why = []
        if not strong_periods:
            bad = [f"{p['name']} net {p['net']:+,.0f} PF {p['pf']}" for p in prs if not (p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF)]
            why.append("net<=0 or PF<1.15 in " + "; ".join(bad))
        if not QUICK and not (pdir["p"] < 0.05 and ptim["p"] < 0.05):
            why.append(f"placebo p side {pdir['p']} / time {ptim['p']}")
        if dsr is None or not dsr >= 0.95:
            why.append(f"DSR {dsr}")
        if not (es1 and es1["net"] > 0):
            why.append(f"ES 2025-04..12 net {es1['net'] if es1 else 'n/a'}")
        for n_ in neigh:
            if not (n_["periods"] and n_["periods"][0]["net"] > 0):
                why.append(f"neighbour {n_['params']} 2021-25 net {n_['periods'][0]['net'] if n_['periods'] else 'n/a'}")
        if ms is None or ms > 0.40:
            why.append(f"top month share {ms}")
        watch = (all_pos and (p1["pf"] or 0) >= 1.10 and len(y26) > 0 and pf(y26) >= 1.10 and nb_ok
                 and not QUICK and min(pdir["p"], ptim["p"]) < 0.10)
        verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")
        if verdict != "FAIL" or n_pos >= 3:
            trm = add_mae(tr, "NQ")
            mf[rid] = {"2021-25 starts": mffu(trm, "2021-10-18", "2025-12-31"), "2026 starts": mffu(trm, "2026-01-01", DATA_END)}
        r = {"id": rid, "name": name, "source": src, "family": FAMILY, "prereg": PREREG,
             "data": f"NQ 5m 2021-10..{DATA_END} (ES 5m from 2025-04-14); $250 risk a trade, size follows the stop (max 20 micros)",
             "params": kw, "neighbours": neigh, "variants": 3, "periods": prs, "periods_1micro": period_rows(st1),
             "es": {"periods": es_rows, "trades": int(len(tr_es))},
             "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
             "eval": ev.get("2021-10..2025-12", {}), "eval_by_period": ev, "corr_live": corr,
             "mffu": mf.get(rid), "pf_2026": round(pf(y26), 3) if len(y26) else None,
             "all": {k: (None if pd.isna(v) else float(v)) for k, v in st.loc["ALL"].items()} if "ALL" in st.index else {},
             "prop_note": ("fits every MFFU account (intraday, flat 16:00 before MFFU's 16:10 auto-close; the live bot's 15:55 flat "
                           "would need a 16:00 exit)") if rid == "T5" else "fits every MFFU account (intraday, flat 15:55)",
             "verdict": verdict, "why": "; ".join(why) or "passes every gauntlet check"}
        results.append(r)
        print(rid, verdict, r["why"], flush=True)
        print(H.report(tr, title=f"{rid} NQ ($250 risk)", sym="NQ"), flush=True)
    json.dump(results, open(os.path.join(HERE, "results.json" if not QUICK else "results_quick.json"), "w"), indent=1, default=str)
    json.dump(mf, open(os.path.join(HERE, "mffu.json" if not QUICK else "mffu_quick.json"), "w"), indent=1, default=str)
    md = ["| id | rule | PF P1 / P2 / P3 / fresh | net $ P1 / P2 / P3 / fresh ($250 risk) | tr/wk P1..P4 | $/mo P1 | maxDD P1 | p side / time | DSR | ES 2025 net (PF) | neighbours 2021-25 net | top month | 50K / 25K / Rapid pass % (2021-25 starts) | corr LIT / ATLAS | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        P = r["periods"]
        es1 = r["es"]["periods"][0] if r["es"]["periods"] else {}
        e = r["eval"]
        md.append(f"| {r['id']} | {r['name']} | " + " / ".join(f"{p['pf']}" for p in P) + " | " + " / ".join(f"{p['net']:+,.0f}" for p in P)
                  + " | " + " / ".join(f"{p['per_week']:.1f}" for p in P) + f" | {P[0]['usd_month']:+,.0f} | {P[0]['max_dd']:,.0f} | "
                  f"{r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {es1.get('net', 0):+,.0f} ({es1.get('pf')}) | "
                  + " / ".join(f"{n['periods'][0]['net']:+,.0f}" for n in r["neighbours"]) + f" | {r['month_share_max']} | "
                  f"{e.get('p50k')} / {e.get('p25k')} / {e.get('p_rapid25k')} | {r['corr_live'].get('lit_usd')} / {r['corr_live'].get('atlas_usd')} | "
                  f"{r['verdict']} |")
    open(os.path.join(HERE, "results.md" if not QUICK else "results_quick.md"), "w").write(
        "\n".join(md) + "\n\nWhy:\n" + "\n".join(f"- {r['id']}: {r['why']}" for r in results) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
