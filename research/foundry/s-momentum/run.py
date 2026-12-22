"""Foundry wave 2 lane s-momentum: the 5 pre-registered rules of PREREG.md (commit f376e04a), NQ + ES. Paper research only.
-> results.json (wave schema), results.md, trades_<id>_<sym>.csv.

    python -X utf8 research/foundry/s-momentum/run.py            # everything (placebos 200 x 2 per main rule)
    python -X utf8 research/foundry/s-momentum/run.py --quick    # no placebos (smoke)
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

N_VARIANTS = 15
FAMILY = "s-momentum"
QUICK = "--quick" in sys.argv
RISK = 250.0
MAXQ = 20
PREREG = "f376e04a"


# ------------------------------------------------------------------------------------------------ day x minute grids
class Grid:
    def __init__(self, sym):
        self.sym = sym
        b = H.load_bars(sym, "5m")
        self.tick = H.tick_of(sym)
        self.pv = H.pv_of(sym)
        k = pd.MultiIndex.from_arrays([b["day"].values, b["mod"].values])
        f = pd.DataFrame({c: b[c].values for c in ("open", "high", "low", "close", "volume", "seg", "t")}, index=k)
        f = f[~f.index.duplicated()]
        self.P = {c: f[c].unstack() for c in f.columns}        # rows = day, cols = minute of day
        self.days = self.P["close"].index
        d1 = H.load_bars(sym, "1d")
        tr = pd.concat([d1["high"] - d1["low"], (d1["high"] - d1["close"].shift()).abs(),
                        (d1["low"] - d1["close"].shift()).abs()], axis=1).max(axis=1)
        atr = tr.rolling(14).mean()
        atr.index = pd.DatetimeIndex(d1["day"].values)
        self.atr = prev_value(atr, self.days)                    # known at the prior close
        # prior RTH close (15:55 bar close of the previous trading day) and its segment
        self.pc = self.P["close"][955].shift(1)
        self.pc_seg = self.P["seg"][955].shift(1)

    def c(self, mod):
        return self.P["close"][mod] if mod in self.P["close"] else pd.Series(np.nan, index=self.days)

    def same_seg(self, mods, with_pc=False):
        s = self.P["seg"]
        base = s[mods[0]]
        ok = base.notna()
        for m in mods[1:]:
            ok &= s[m] == base
        if with_pc:
            ok &= self.pc_seg == base
        return ok

    def window(self, start, end):
        """low / high of bars starting start..end-5 (minutes of day)."""
        cols = [m for m in range(start, end, 5) if m in self.P["low"]]
        return self.P["low"][cols].min(axis=1, skipna=False), self.P["high"][cols].max(axis=1, skipna=False)


def prev_value(series, days):
    s = series.dropna().sort_index()
    idx = np.searchsorted(s.index.values, pd.DatetimeIndex(days).values, side="left") - 1
    out = np.where(idx >= 0, s.values[np.clip(idx, 0, None)], np.nan)
    return pd.Series(out, index=days)


def make_sig(G, day_mask, side, entry_mod, hold_min=30):
    """Signals at entry_mod on the masked days with side; stop = 1 tick beyond the 30 min before entry, >= 0.10 ATR14."""
    lo, hi = G.window(entry_mod - 30, entry_mod)
    op = G.P["open"].get(entry_mod)
    t = G.P["t"].get(entry_mod)
    if op is None:
        return pd.DataFrame(columns=["time", "side", "stop", "exit_time", "qty"])
    m = day_mask.fillna(False) & (side != 0) & op.notna() & lo.notna() & hi.notna() & G.atr.notna()
    # need the exit bar to exist (no early close) and the same roll segment through the exit
    ex_mod = entry_mod + hold_min
    if ex_mod in G.P["open"]:
        m &= G.P["open"][ex_mod].notna() & (G.P["seg"][ex_mod] == G.P["seg"][entry_mod])
    else:
        m &= False
    rows = []
    for d in G.days[m.to_numpy(bool)]:
        sd = int(side[d])
        o, a = float(op[d]), float(G.atr[d])
        minstop = 0.10 * a
        if sd == 1:
            sp = min(float(lo[d]) - G.tick, o - minstop)
        else:
            sp = max(float(hi[d]) + G.tick, o + minstop)
        dist = abs(o - sp)
        if dist <= 0:
            continue
        q = max(1, min(MAXQ, int(math.floor(RISK / (dist * G.pv)))))
        rows.append((int(t[d]), sd, sp, int(t[d]) + hold_min * 60, q))
    return pd.DataFrame(rows, columns=["time", "side", "stop", "exit_time", "qty"])


# ------------------------------------------------------------------------------------------------ the 5 rules
def m1(G, win=30):
    """Gao eta(r1, r12): r1 = prior close -> 09:30+win, r12 = (15:30-win) -> 15:30; trade when signs agree."""
    e1 = 570 + win - 5                      # bar whose close = 09:30 + win
    r1 = G.c(e1) - G.pc
    s12 = 930 - win - 5                     # close of this bar = 15:30 - win
    r12 = G.c(925) - G.c(s12)
    ok = G.same_seg([e1, s12, 925, 930], with_pc=True)
    s1, s2 = np.sign(r1), np.sign(r12)
    side = pd.Series(np.where((s1 == s2) & (s1 != 0), s1, 0), index=G.days).fillna(0).astype(int)
    return make_sig(G, ok, side, 930)


def _r1_side(G):
    r1 = G.c(595) - G.pc
    ok = G.same_seg([595, 930], with_pc=True)
    return ok, pd.Series(np.sign(r1).fillna(0).astype(int), index=G.days)


def m2(G, q=0.67):
    """Gao r1 sign, only on days with a first-half-hour range >= q-quantile of the prior 60 days."""
    lo, hi = G.window(570, 600)
    rng = hi - lo
    v = rng.dropna()
    thr = prev_value(v.rolling(60, min_periods=60).quantile(q), G.days)
    ok, side = _r1_side(G)
    return make_sig(G, ok & (rng >= thr), side, 930)


def m3(G, q=0.67):
    cols = [m for m in range(570, 600, 5)]
    vol = G.P["volume"][cols].sum(axis=1, min_count=6)
    v = vol.dropna()
    thr = prev_value(v.rolling(60, min_periods=60).quantile(q), G.days)
    ok, side = _r1_side(G)
    return make_sig(G, ok & (vol >= thr), side, 930)


_GEX = None


def gex():
    global _GEX
    if _GEX is None:
        df = H.context_1d("GEX")
        _GEX = df["gex"].astype(float).sort_index()
    return _GEX


def m4(G, look=252):
    g = gex()
    med = g.rolling(look, min_periods=look).median()
    pg, pm = prev_value(g, G.days), prev_value(med, G.days)
    r = G.c(925) - G.pc
    ok = G.same_seg([925, 930], with_pc=True) & pg.notna() & pm.notna()
    s = np.sign(r).fillna(0)
    side = pd.Series(np.where(pg < pm, s, -s), index=G.days).fillna(0).astype(int)
    return make_sig(G, ok, side, 930)


def m5(G, look=40):
    parts = []
    for h in range(570, 960, 30):
        a, z = h - 5, h + 25                 # slot return = close(h+25) - close(h-5)
        if a not in G.P["close"] or z not in G.P["close"]:
            continue
        ret = (G.c(z) - G.c(a)).where(G.same_seg([a, z]))
        v = ret.dropna()                     # early-close days have no slot: skip them, never blank 40 days
        mean = prev_value(v.rolling(look, min_periods=look).mean(), G.days)
        side = pd.Series(np.sign(mean).fillna(0).astype(int), index=G.days)
        ok = G.same_seg([h - 30 if h - 30 in G.P["seg"] else a, h])
        parts.append(make_sig(G, ok, side, h))
    return pd.concat(parts, ignore_index=True).sort_values("time").reset_index(drop=True)


RULES = [
    ("M1", "Gao timing: first and second-to-last half hour agree", "Gao, Han, Li, Zhou 2018 JFE 'Market intraday momentum' sec. 5 eta(r1,r12)",
     m1, {"win": 30}, [{"win": 25}, {"win": 35}]),
    ("M2", "Gao r1 on high first-half-hour volatility days", "Gao et al. 2018 sec. 4 (volatility)", m2, {"q": 0.67}, [{"q": 0.50}, {"q": 0.75}]),
    ("M3", "Gao r1 on high first-half-hour volume days", "Gao et al. 2018 sec. 4 (volume)", m3, {"q": 0.67}, [{"q": 0.50}, {"q": 0.75}]),
    ("M4", "Dealer-gamma regime switch: last 30 min momentum if GEX < median, reversal if >=",
     "Baltussen, Da, Lammers, Martens 2021 JFE 'Hedging demand and market intraday momentum' + long-gamma dealer hedging",
     m4, {"look": 252}, [{"look": 126}, {"look": 504}]),
    ("M5", "Intraday periodicity: each half hour traded in the sign of its own 40-day mean",
     "Heston, Korajczyk, Sadka 2010 JF 'Intraday patterns in the cross-section of stock returns'", m5, {"look": 40}, [{"look": 20}, {"look": 60}]),
]


# ------------------------------------------------------------------------------------------------ measures
def sim(sig, sym, pv):
    tr = H.simulate(sig, sym)
    if len(tr):
        tr["usd1"] = tr["pts"] * pv - H.comm_of(sym)
        tr["r"] = tr["usd"] / (tr["qty"] * tr["risk_pts"] * pv)          # R incl. costs, for the eval sim
    return tr


def period_rows(st):
    out = []
    for name, *_ in H.PERIODS:
        if name not in st.index:
            continue
        x = st.loc[name]
        out.append({"name": name, "trades": int(x["trades"]), "per_week": float(x["tr_wk"]),
                    "pf": None if pd.isna(x["PF"]) else float(x["PF"]), "net": float(x["net$"]), "usd_month": float(x["$/mo"]),
                    "max_dd": float(x["maxDD$"]), "win_pct": None if pd.isna(x["win%"]) else float(x["win%"])})
    return out


def month_share(tr):
    if len(tr) == 0 or tr["usd"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tr["usd"].sum()), 3)


def evals(tr):
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"]).dt.strftime("%Y-%m-%d")
    out = {}
    for (name, _, _), (ename, _, _) in zip(H.PERIODS, EVS.PERIODS):
        x = t[["day", "entry_t", "r"]]
        e50 = EVS.eval_sim(x, ename, target=3000, max_loss=2000, soft=1000, room_f=1.0, cap=RISK)
        e25 = EVS.eval_sim(x, ename, target=1500, max_loss=1000, soft=600, room_f=1.0, cap=RISK)
        er = EVS.eval_sim(x, ename, target=1500, max_loss=1000, soft=500, room_f=1.0, cap=RISK)
        out[name] = {"p50k": e50.get("pass"), "days50k": e50.get("med_days"), "p25k": e25.get("pass"),
                     "days25k": e25.get("med_days"), "p_rapid25k": er.get("pass"), "days_rapid25k": er.get("med_days")}
    return out


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else float("nan"))


def main():
    G = {s: Grid(s) for s in ("NQ", "ES")}
    results = []
    for rid, name, src, fn, kw, nbs in RULES:
        g = G["NQ"]
        sig = fn(g, **kw)
        tr = sim(sig, "NQ", g.pv)
        tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
        st = H.stats(tr, sym="NQ")
        st1 = H.stats(tr, col="usd1", sym="NQ")
        pdir = H.placebo(sig, "NQ", 200, "direction") if not QUICK else {"p": None}
        ptim = H.placebo(sig, "NQ", 200, "time") if not QUICK else {"p": None}
        dsr = H.deflated_sharpe(H.daily(tr), N_VARIANTS).get("dsr")
        neigh = []
        for k in nbs:
            tn = sim(fn(g, **k), "NQ", g.pv)
            neigh.append({"params": k, "variants": 1, "periods": period_rows(H.stats(tn, sym="NQ"))})
        ge = G["ES"]
        tr_es = sim(fn(ge, **kw), "ES", ge.pv)
        tr_es.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
        st_es = H.stats(tr_es, sym="ES")
        ev = evals(tr)
        corr = H.corr_with_current(H.daily(tr))
        ms = month_share(tr)
        prs = period_rows(st)
        y26 = tr[pd.to_datetime(tr["day"]) >= "2026-01-01"]["usd"].to_numpy(float)
        p1 = prs[0] if prs else {"net": 0, "pf": 0}
        all_pos = len(prs) == 4 and all(p["net"] > 0 and p["trades"] > 0 for p in prs)
        strong_periods = len(prs) == 4 and all(p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF for p in prs)
        es1 = next((p for p in period_rows(st_es) if p["name"].startswith("2021")), None)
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
        watch = (all_pos and (p1["pf"] or 0) >= 1.10 and len(y26) and pf(y26) >= 1.10 and nb_ok
                 and not QUICK and min(pdir["p"], ptim["p"]) < 0.10)
        verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")
        r = {"id": rid, "name": name, "source": src, "family": FAMILY, "prereg": PREREG,
             "data": "NQ 5m 2021-10..2026-12-17 (ES 5m from 2025-04-14); GEX_1d; $250 risk a trade, size follows the stop (max 20 micros)",
             "params": kw, "neighbours": neigh, "variants": 3, "periods": prs,
             "periods_1micro": period_rows(st1),
             "es": {"periods": period_rows(st_es), "trades": int(len(tr_es))},
             "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
             "eval": ev.get("2026H1", {}), "eval_by_period": ev, "corr_live": corr,
             "pf_2026": round(pf(y26), 3) if len(y26) else None,
             "all": {k: (None if pd.isna(v) else float(v)) for k, v in st.loc["ALL"].items()} if "ALL" in st.index else {},
             "prop_note": "fits every MFFU account (intraday, flat at 16:00 before MFFU's 16:10 auto-close; the live bot's own 15:55 flat rule would need a 16:00 exit)",
             "verdict": verdict, "why": "; ".join(why) or "passes every gauntlet check"}
        results.append(r)
        print(rid, verdict, r["why"], flush=True)
        print(H.report(tr, title=f"{rid} NQ ($250 risk)", sym="NQ"), flush=True)
    json.dump(results, open(os.path.join(HERE, "results.json" if not QUICK else "results_quick.json"), "w"), indent=1, default=str)
    md = ["| id | rule | PF P1 / P2 / P3 / fresh | net $ P1 / P2 / P3 / fresh ($250 risk) | tr/wk | $/mo ALL | maxDD ALL | p side / time | DSR | ES 2025 net (PF) | neighbours 2021-25 net | top month | 50K / 25K / Rapid pass % (H1) | corr LIT / ATLAS | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        P = r["periods"]
        es1 = r["es"]["periods"][0] if r["es"]["periods"] else {}
        e = r["eval"]
        md.append(f"| {r['id']} | {r['name']} | " + " / ".join(f"{p['pf']}" for p in P) + " | " + " / ".join(f"{p['net']:+,.0f}" for p in P)
                  + " | " + " / ".join(f"{p['per_week']:.1f}" for p in P) + f" | {r['all'].get('$/mo', 0):+,.0f} | {r['all'].get('maxDD$', 0):,.0f} | "
                  f"{r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {es1.get('net', 0):+,.0f} ({es1.get('pf')}) | "
                  + " / ".join(f"{n['periods'][0]['net']:+,.0f}" for n in r["neighbours"]) + f" | {r['month_share_max']} | "
                  f"{e.get('p50k')} / {e.get('p25k')} / {e.get('p_rapid25k')} | {r['corr_live'].get('lit_usd')} / {r['corr_live'].get('atlas_usd')} | "
                  f"{r['verdict']} |")
    open(os.path.join(HERE, "results.md" if not QUICK else "results_quick.md"), "w").write(
        "\n".join(md) + "\n\nWhy:\n" + "\n".join(f"- {r['id']}: {r['why']}" for r in results) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
