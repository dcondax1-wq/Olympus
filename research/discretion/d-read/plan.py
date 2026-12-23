"""Morning plan (d-read): the pre-registered 09:15 ET plan, run walk-forward on every session and graded.

    python -X utf8 research/discretion/d-read/plan.py            -> results.json + RESULT.md (beside this file)

Rules: PREREG.md (commit 4211b068). Research only; reads data/, imports tools/hubs/dayplan_model.py for the comparison only.
"""
from __future__ import annotations

import bisect
import datetime as dt
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DATA = os.path.join(ROOT, "data")
ET = "America/New_York"
K = 30.0
WARM = 60
CUT = 915            # minutes after 18:00 -> 09:15 ET (bar close <= cut)
RTH0, RTH1 = 930, 1320
P2_START = dt.date(2026, 1, 1)
COST = 1.0           # NQ points per round trip
COND13 = ["gap", "loc", "onpos", "onsize", "ptype", "prng", "vix", "vxn_vix", "vixchg", "gex", "event", "dow", "es_lead"]
LEVELS = ["PDH", "PDL", "PDC", "ONH", "ONL"]


# ------------------------------------------------------------------------------------------------ data
def _sessions(path):
    b = pd.read_csv(path)
    t = pd.to_datetime(b["time"], unit="s", utc=True).dt.tz_convert(ET)
    s = t + pd.Timedelta(hours=6)
    b["day"] = s.dt.date
    b["smin"] = (s.dt.hour * 60 + s.dt.minute).astype(int)
    b = b[(b["smin"] < 1380) & (pd.to_datetime(b["day"]).dt.weekday < 5)]
    return b


def build_days():
    b = _sessions(os.path.join(DATA, "NQ_5m.csv"))
    rows, paths = [], {}
    for day, g in b.groupby("day", sort=True):
        sm = g["smin"].values
        h, l, c, o = g["high"].values, g["low"].values, g["close"].values, g["open"].values
        on = sm + 5 <= CUT
        rth = (sm >= RTH0) & (sm < RTH1)
        r = {"day": day, "on_n": int(on.sum()), "rth_n": int(rth.sum())}
        if on.any():
            r.update(on_h=h[on].max(), on_l=l[on].min(), px=c[on][-1], on_o=o[on][0])
        if rth.any():
            r.update(rth_o=o[rth][0], rth_h=h[rth].max(), rth_l=l[rth].min(), rth_c=c[rth][-1])
            paths[day] = (h[rth], l[rth], c[rth])
        rows.append(r)
    d = pd.DataFrame(rows)
    d = d[(d["rth_n"] >= 30)].reset_index(drop=True)
    # ES lead (2025-04-14+)
    e = _sessions(os.path.join(DATA, "ES_5m.csv"))
    es = {}
    for day, g in e.groupby("day", sort=True):
        on = g["smin"].values + 5 <= CUT
        if on.sum() >= 150:
            es[day] = (g["open"].values[on][0], g["close"].values[on][-1])
    d["es_ret"] = [(es[x][1] / es[x][0] - 1) if x in es else np.nan for x in d["day"]]
    return d, paths


def _daily(name, col="close"):
    f = pd.read_csv(os.path.join(DATA, name))
    f["date"] = pd.to_datetime(f["date"]).dt.date
    return f.sort_values("date")[["date", col]].dropna()


def _prior(series_df, col, days):
    ks = list(series_df["date"])
    vs = list(series_df[col])
    out = []
    for day in days:
        i = bisect.bisect_left(ks, day) - 1
        out.append((vs[i], vs[i - 1] if i >= 1 else np.nan) if i >= 0 else (np.nan, np.nan))
    return out


def _events():
    f = pd.read_csv(os.path.join(ROOT, "research", "quant", "events", "calendar_verified.csv"))
    f = f[f["use"] == True]  # noqa: E712
    ev = {}
    for _, r in f.iterrows():
        dd = dt.date.fromisoformat(r["date"])
        if r["kind"] == "fomc":
            ev[dd] = "fomc"
        elif r["kind"] in ("cpi", "nfp", "ppi") and ev.get(dd) != "fomc":
            ev[dd] = "data"
    return ev


def features(d):
    d = d.copy()
    full = d["rth_n"] >= 75
    rng = (d["rth_h"] - d["rth_l"]).where(full)
    d["pdh"], d["pdl"], d["pdc"] = d["rth_h"].shift(1), d["rth_l"].shift(1), d["rth_c"].shift(1)
    d["p_rng_raw"] = (d["rth_h"] - d["rth_l"]).shift(1)
    d["adr"] = rng.shift(1).rolling(20, min_periods=15).mean()
    d["graded"] = full & (d["on_n"] >= 150) & d["adr"].notna() & d["pdc"].notna() & d["px"].notna()
    A = d["adr"]
    d["x_gap"] = (d["px"] - d["pdc"]) / A
    d["x_onsize"] = (d["on_h"] - d["on_l"]) / A
    d["x_prng"] = d["p_rng_raw"] / A
    d["x_ploc"] = (d["pdc"] - d["pdl"]) / (d["pdh"] - d["pdl"]).replace(0, np.nan)
    d["x_onpos"] = (d["px"] - d["on_l"]) / (d["on_h"] - d["on_l"]).replace(0, np.nan)
    vix, vxn, gex = _daily("VIX_1d.csv"), _daily("VXN_1d.csv"), _daily("GEX_1d.csv", "gex")
    pv = _prior(vix, "close", d["day"])
    d["x_vix"] = [a for a, _ in pv]
    d["x_vixchg"] = [(a / b - 1) if b == b and b else np.nan for a, b in pv]
    pn = _prior(vxn, "close", d["day"])
    d["x_vxn_vix"] = [n / v if v == v and v else np.nan for (n, _), v in zip(pn, d["x_vix"])]
    d["x_gex"] = [a for a, _ in _prior(gex, "gex", d["day"])]
    d["x_es"] = (d["px"] / d["on_o"] - 1) - d["es_ret"]
    ev = _events()
    d["event"] = [ev.get(x, "none") for x in d["day"]]
    d["dow"] = ["mon" if x.weekday() == 0 else "fri" if x.weekday() == 4 else "mid" for x in d["day"]]
    d["gap"] = np.where(d["x_gap"] > 0.10, "up", np.where(d["x_gap"] < -0.10, "down", "flat"))
    d["loc"] = np.where(d["px"] > d["pdh"], "above", np.where(d["px"] < d["pdl"], "below", "inside"))
    d["onpos"] = np.where(d["x_onpos"] >= 2 / 3, "top", np.where(d["x_onpos"] <= 1 / 3, "bottom", "mid"))
    d["ptype"] = np.where(d["x_ploc"] >= 2 / 3, "top", np.where(d["x_ploc"] <= 1 / 3, "bottom", "mid"))
    for name, x in (("onsize", "x_onsize"), ("prng", "x_prng"), ("vix", "x_vix"), ("vxn_vix", "x_vxn_vix"),
                    ("vixchg", "x_vixchg"), ("gex", "x_gex"), ("es_lead", "x_es")):
        d[name] = _terciles(d[x].values)
    return d


def _terciles(x):
    out = []
    for i in range(len(x)):
        past = x[max(0, i - 252):i]
        past = past[np.isfinite(past)]
        if len(past) < 60 or not np.isfinite(x[i]):
            out.append("na")
            continue
        a, b = np.quantile(past, [1 / 3, 2 / 3])
        out.append("t1" if x[i] <= a else "t3" if x[i] > b else "t2")
    return out


# -------------------------------------------------------------------------------------------- outcomes
def reaction(h, l, level, above, A):
    """first-touch reaction: 1 reject, 0 break, None unresolved / no touch"""
    hit = np.where(h >= level)[0] if above else np.where(l <= level)[0]
    if not len(hit):
        return None
    i = hit[0]
    brk, rej = (level + 0.10 * A, level - 0.15 * A) if above else (level - 0.10 * A, level + 0.15 * A)
    for j in range(i, len(h)):
        b = h[j] >= brk if above else l[j] <= brk
        r = (l[j] <= rej if above else h[j] >= rej) if j > i else False
        if b:
            return 0
        if r:
            return 1
    return None


def trade(h, l, c, o, level, long):
    d = abs(level - o)
    stop = o - d if long else o + d
    for j in range(len(h)):
        tg = h[j] >= level if long else l[j] <= level
        st = l[j] <= stop if long else h[j] >= stop
        if st:
            return -d - COST, d
        if tg:
            return d - COST, d
    pnl = (c[-1] - o) if long else (o - c[-1])
    return pnl - COST, d


# ------------------------------------------------------------------------------------------- counting
class Bin:
    def __init__(self):
        self.n = defaultdict(float)
        self.s = defaultdict(float)
        self.N = 0.0
        self.S = 0.0

    def base(self):
        return self.S / self.N if self.N else 0.5

    def p(self, key):
        b = self.base()
        return (self.s[key] + K * b) / (self.n[key] + K)

    def add(self, keys, y):
        self.N += 1
        self.S += y
        for k in keys:
            self.n[k] += 1
            self.s[k] += y


class Multi:
    def __init__(self, k):
        self.k = k
        self.n = defaultdict(lambda: np.zeros(k))
        self.T = np.zeros(k)

    def base(self):
        return self.T / self.T.sum() if self.T.sum() else np.ones(self.k) / self.k

    def p(self, key):
        b = self.base()
        v = self.n[key]
        return (v + K * b) / (v.sum() + K)

    def add(self, keys, y):
        self.T[y] += 1
        for k in keys:
            self.n[k][y] += 1


def stack(b, ps):
    return float(min(0.98, max(0.02, b + sum(p - b for p in ps))))


def stack_m(b, ps):
    v = b + sum(p - b for p in ps)
    v = np.clip(v, 0.01, None)
    return v / v.sum()


# ---------------------------------------------------------------------------------------------- run
def run():
    d, paths = build_days()
    d = features(d)
    g = d[d["graded"]].reset_index(drop=True)
    bias, scen = Bin(), Multi(4)
    touch, react = Bin(), Bin()
    rng_hist, rng_cond = [], defaultdict(list)
    recs = defaultdict(list)   # piece -> list of dict(day, y, base, full, each{cond:p})
    trades = []
    seen = 0
    for _, r in g.iterrows():
        day, A, px = r["day"], r["adr"], r["px"]
        h, l, c = paths[day]
        cats = {k: r[k] for k in COND13}
        keys = [(k, cats[k]) for k in COND13]
        live = seen >= WARM
        # ---------- outcomes
        y_bias = int(r["rth_c"] > r["rth_o"])
        up, dn = r["rth_h"] > r["on_h"], r["rth_l"] < r["on_l"]
        y_scen = 0 if up and not dn else 1 if dn and not up else 2 if up and dn else 3
        lv = {"PDH": r["pdh"], "PDL": r["pdl"], "PDC": r["pdc"], "ONH": r["on_h"], "ONL": r["on_l"]}
        lev_rows = []
        for kind, level in lv.items():
            if not np.isfinite(level) or level == px:
                continue
            above = level > px
            if kind == "ONH" or kind == "ONL":
                if (kind == "ONH") != above:
                    continue
            dist = abs(level - px) / A
            dcat = "near" if dist < 0.25 else "mid" if dist <= 0.6 else "far"
            y_t = int(r["rth_h"] >= level) if above else int(r["rth_l"] <= level)
            y_r = reaction(h, l, level, above, A) if y_t else None
            side = "with_gap" if (above and r["gap"] == "up") or (not above and r["gap"] == "down") else \
                "against_gap" if r["gap"] != "flat" else "flat"
            tkeys = [("kind_gap", (kind, r["gap"])), ("dist", dcat)] + keys
            rkeys = [("kind", kind), ("kind_gap", (kind, side)), ("vix", cats["vix"]), ("onsize", cats["onsize"]),
                     ("gex", cats["gex"]), ("event", cats["event"])]
            lev_rows.append((kind, level, above, dist, y_t, y_r, tkeys, rkeys))
        ratio = (r["rth_h"] - r["rth_l"]) / A
        # ---------- forecast (only prior information) + grade
        if live:
            b = bias.base()
            each = {k: bias.p(kk) for k, kk in zip(COND13, keys)}
            recs["bias"].append(dict(day=day, y=y_bias, base=b, full=stack(b, each.values()), each=each))
            bm = scen.base()
            each = {k: scen.p(kk) for k, kk in zip(COND13, keys)}
            recs["scenario"].append(dict(day=day, y=y_scen, base=bm, full=stack_m(bm, list(each.values())), each=each))
            best = None
            for kind, level, above, dist, y_t, y_r, tkeys, rkeys in lev_rows:
                b = touch.base()
                each = {k: touch.p((k, kk)) for k, kk in tkeys}
                pf = stack(b, each.values())
                recs["touch"].append(dict(day=day, kind=kind, y=y_t, base=b, full=pf, each=each))
                if y_r is not None:
                    br = react.base()
                    eachr = {k: react.p((k, kk)) for k, kk in rkeys}
                    recs["reaction"].append(dict(day=day, kind=kind, y=y_r, base=br,
                                                 full=stack(br, eachr.values()), each=eachr))
                o = r["rth_o"]
                if (level > o) == above and 0.10 <= abs(level - o) / A <= 0.35:
                    if best is None or pf > best[0]:
                        best = (pf, kind, level, above)
            if best is not None:
                pnl, risk = trade(h, l, c, r["rth_o"], best[2], best[3])
                flags = []
                if r["event"] == "fomc":
                    flags.append("fomc")
                if r["x_onsize"] > 1.0:
                    flags.append("on_spent")
                if r["x_vixchg"] == r["x_vixchg"] and r["x_vixchg"] > 0.15:
                    flags.append("vix_jump")
                trades.append(dict(day=day, p=best[0], kind=best[1], long=best[3], pnl=pnl, R=pnl / risk,
                                   risk=risk, flags=flags))
            if len(rng_hist) >= WARM:
                q25, med, q75 = np.quantile(rng_hist, [0.25, 0.5, 0.75])
                mult, each = 1.0, {}
                for k in ("onsize", "vix", "event"):
                    v = rng_cond[(k, cats[k])]
                    mc = (len(v) * float(np.median(v)) + K * med) / (len(v) + K) if v else med
                    each[k] = mc / med
                    mult *= mc / med
                recs["range"].append(dict(day=day, y=ratio, base=(q25, q75), full=(q25 * mult, q75 * mult),
                                          each={k: (q25 * m, q75 * m) for k, m in each.items()}))
        # ---------- learn today's outcome (available after 16:00)
        bias.add(keys, y_bias)
        scen.add(keys, y_scen)
        for kind, level, above, dist, y_t, y_r, tkeys, rkeys in lev_rows:
            touch.add(tkeys, y_t)
            if y_r is not None:
                react.add(rkeys, y_r)
        rng_hist.append(ratio)
        for k in ("onsize", "vix", "event"):
            rng_cond[(k, cats[k])].append(ratio)
        seen += 1
    return g, recs, trades


# ------------------------------------------------------------------------------------------- grading
def _brier(p, y, multi=False):
    if multi:
        e = np.zeros(len(p))
        e[y] = 1
        return float(((np.asarray(p) - e) ** 2).sum())
    return (p - y) ** 2


def _pval(diff):
    diff = np.asarray(diff)
    if len(diff) < 3 or diff.std(ddof=1) == 0:
        return 1.0
    t = diff.mean() / (diff.std(ddof=1) / math.sqrt(len(diff)))
    return 0.5 * math.erfc(t / math.sqrt(2))


def period(day):
    return "P2" if day >= P2_START else "P1"


def grade_bin(rows, multi=False, conds=None):
    out = {}
    for per in ("P1", "P2"):
        rr = [x for x in rows if period(x["day"]) == per]
        if not rr:
            continue
        bb = np.array([_brier(x["base"], x["y"], multi) for x in rr])
        res = {"n": len(rr)}
        if multi:
            res["base_hit"] = float(np.mean([int(np.argmax(x["base"]) == x["y"]) for x in rr]))
        else:
            res["base_rate"] = float(np.mean([x["y"] for x in rr]))
            res["base_hit"] = float(np.mean([int((x["base"] >= 0.5) == (x["y"] == 1)) for x in rr]))
        res["brier_base"] = float(bb.mean())
        for name in ["full"] + list(conds or []):
            pp = [x["full"] if name == "full" else x["each"][name] for x in rr]
            m = np.array([_brier(p, x["y"], multi) for p, x in zip(pp, rr)])
            hit = np.mean([int(np.argmax(p) == x["y"]) if multi else int((p >= 0.5) == (x["y"] == 1))
                           for p, x in zip(pp, rr)])
            res[name] = {"brier": float(m.mean()), "skill": float(1 - m.mean() / bb.mean()),
                         "p": _pval(bb - m), "hit": float(hit)}
        out[per] = res
    return out


def kept(gr, conds):
    k = []
    for c in conds:
        a, b = gr.get("P1", {}).get(c), gr.get("P2", {}).get(c)
        if a and b and a["skill"] > 0 and a["p"] < 0.05 and b["skill"] > 0:
            k.append(c)
    return k


def lean_rows(rows, keep, multi=False):
    out = []
    for x in rows:
        ps = [x["each"][c] for c in keep]
        full = (stack_m(x["base"], ps) if multi else stack(x["base"], ps)) if ps else x["base"]
        out.append(dict(x, full=full))
    return out


def grade_range(rows):
    out = {}
    for per in ("P1", "P2"):
        rr = [x for x in rows if period(x["day"]) == per]
        if not rr:
            continue
        cov = lambda key: float(np.mean([int(x[key][0] <= x["y"] <= x[key][1]) for x in rr]))  # noqa: E731
        width = lambda key: float(np.mean([x[key][1] - x[key][0] for x in rr]))  # noqa: E731
        res = {"n": len(rr), "base_cov": cov("base"), "full_cov": cov("full"),
               "base_width": width("base"), "full_width": width("full")}
        # pinball (q25,q75) loss: lower = better
        def pin(key):
            ls = []
            for x in rr:
                y = x["y"]
                for a, q in zip((0.25, 0.75), x[key]):
                    ls.append(max(a * (y - q), (a - 1) * (y - q)))
            return np.array(ls)
        pb, pf = pin("base"), pin("full")
        res["pinball_skill"] = float(1 - pf.mean() / pb.mean())
        res["p"] = _pval(pb - pf)
        out[per] = res
    return out


def grade_trades(trades, sel):
    out = {}
    for per in ("P1", "P2"):
        tt = [t for t in trades if period(t["day"]) == per and sel(t)]
        if not tt:
            out[per] = {"n": 0}
            continue
        pn = np.array([t["pnl"] for t in tt])
        R = np.array([t["R"] for t in tt])
        days = (max(t["day"] for t in tt) - min(t["day"] for t in tt)).days or 1
        wins = pn[pn > 0].sum()
        loss = -pn[pn < 0].sum()
        eq = np.cumsum(pn * 2)
        dd = float((np.maximum.accumulate(np.concatenate([[0], eq]))[1:] - eq).max())
        out[per] = {"n": len(tt), "win": float((pn > 0).mean()), "avg_R": float(R.mean()),
                    "pf": float(wins / loss) if loss else None, "net_usd_mnq": float(pn.sum() * 2),
                    "usd_per_trade": float(pn.mean() * 2), "per_week": len(tt) / (days / 7),
                    "usd_month": float(pn.sum() * 2) / (days / 30.44), "maxdd_usd_mnq": dd,
                    "p_win_mean": _pval(-pn)}
    return out


def compare_existing(recs):
    sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
    import dayplan_model as M  # noqa: E402
    days = M.day_table(M.load_bars())
    oos = M.walk_forward(days, pieces=["N_pdh", "N_pdl", "N_onh", "N_onl", "N_gapfill"])
    mp = {"N_pdh": "PDH", "N_pdl": "PDL", "N_onh": "ONH", "N_onl": "ONL", "N_gapfill": "PDC"}
    mine = {(x["day"], x["kind"]): x for x in recs["touch"]}
    out = {}
    for piece, kind in mp.items():
        f = oos[piece]
        res = {}
        for per in ("P1", "P2"):
            rows = []
            for _, z in f.iterrows():
                m = mine.get((z["day"], kind))
                if m is None or period(z["day"]) != per:
                    continue
                rows.append((z["p"], z["clim"], z["y"], m["full"], m["base"], m["y"],
                             m["each"]["kind_gap"]))
            if not rows:
                continue
            a = np.array(rows, dtype=float)
            bt, bb = ((a[:, 0] - a[:, 2]) ** 2).mean(), ((a[:, 1] - a[:, 2]) ** 2).mean()
            mf, mb = ((a[:, 3] - a[:, 5]) ** 2).mean(), ((a[:, 4] - a[:, 5]) ** 2).mean()
            mk = ((a[:, 6] - a[:, 5]) ** 2).mean()
            res[per] = {"n": len(rows), "hub_skill": float(1 - bt / bb), "mine_full_skill": float(1 - mf / mb),
                        "mine_kindgap_skill": float(1 - mk / mb), "hub_brier": float(bt), "mine_full_brier": float(mf),
                        "mine_kindgap_brier": float(mk)}
        out[kind] = res
    return out


def main():
    g, recs, trades = run()
    res = {"prereg_commit": "4211b068", "days_graded": {p: sum(period(x["day"]) == p for x in recs["bias"])
                                                       for p in ("P1", "P2")},
           "first_day": str(recs["bias"][0]["day"]), "last_day": str(recs["bias"][-1]["day"])}
    tconds = ["kind_gap", "dist"] + COND13
    rconds = ["kind", "kind_gap", "vix", "onsize", "gex", "event"]
    spec = {"bias": (False, COND13), "scenario": (True, COND13), "touch": (False, tconds),
            "reaction": (False, rconds)}
    for piece, (multi, conds) in spec.items():
        gr = grade_bin(recs[piece], multi, conds)
        kp = kept(gr, conds)
        lean = grade_bin(lean_rows(recs[piece], kp, multi), multi) if kp else None
        res[piece] = {"grade": gr, "kept": kp, "lean": lean}
    # per level kind touch + reaction (full plan)
    for piece in ("touch", "reaction"):
        res[piece]["by_kind"] = {k: grade_bin([x for x in recs[piece] if x["kind"] == k]) for k in LEVELS}
        kp = res[piece]["kept"]
        res[piece]["lean_by_kind"] = {k: grade_bin(lean_rows([x for x in recs[piece] if x["kind"] == k], kp))
                                      for k in LEVELS} if kp else None
    res["range"] = grade_range(recs["range"])
    res["trades"] = {
        "all_candidates": grade_trades(trades, lambda t: True),
        "A_plus": grade_trades(trades, lambda t: t["p"] >= 0.75 and not t["flags"]),
        "p75_flagged": grade_trades(trades, lambda t: t["p"] >= 0.75 and t["flags"]),
        "below_p75": grade_trades(trades, lambda t: t["p"] < 0.75),
    }
    # A+ hit rate of the TARGET (level reached at all) separately from the trade
    res["compare_hub"] = compare_existing(recs)
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    with open(os.path.join(HERE, "trades.csv"), "w") as f:
        f.write("day,kind,long,p,pnl_pts,R,flags\n")
        for t in trades:
            f.write(f"{t['day']},{t['kind']},{int(t['long'])},{t['p']:.3f},{t['pnl']:.2f},{t['R']:.3f},"
                    f"{'|'.join(t['flags'])}\n")
    print(json.dumps({k: res[k] for k in ("days_graded", "first_day", "last_day")}, default=str))
    for piece in spec:
        print(piece, "kept:", res[piece]["kept"])
        for per in ("P1", "P2"):
            gp = res[piece]["grade"].get(per, {})
            print(" ", per, "n", gp.get("n"), "base_hit %.3f" % gp.get("base_hit", 0),
                  "full skill %.4f p %.3g hit %.3f" % (gp["full"]["skill"], gp["full"]["p"], gp["full"]["hit"]))
    print("range", res["range"])
    print(json.dumps(res["trades"], indent=0))
    print(json.dumps(res["compare_hub"], indent=0))




def extras():
    """Post-hoc descriptive numbers (NOT pre-registered; labelled so in RESULT.md)."""
    g, recs, trades = run()
    r = json.load(open(os.path.join(HERE, "results.json")))
    out = {}
    tmap = {(x["day"], x["kind"]): x["y"] for x in recs["touch"]}
    for per in ("P1", "P2"):
        ap = [t for t in trades if period(t["day"]) == per and t["p"] >= 0.75 and not t["flags"]]
        out[f"aplus_target_reached_{per}"] = float(np.mean([tmap[(t["day"], t["kind"])] for t in ap]))
        out[f"aplus_n_{per}"] = len(ap)
    lean = lean_rows(recs["scenario"], r["scenario"]["kept"], True)
    for per in ("P1", "P2"):
        for thr in (0.45, 0.55):
            rr = [x for x in lean if period(x["day"]) == per and max(x["full"]) >= thr]
            out[f"scen_top>={thr}_{per}"] = {"n": len(rr), "hit": float(np.mean([int(np.argmax(x["full"]) == x["y"])
                                                                                   for x in rr])) if rr else None}
    lt = lean_rows(recs["touch"], r["touch"]["kept"])
    for per in ("P1", "P2"):
        for lo, hi in ((0.8, 1.01), (0.6, 0.8), (0.4, 0.6), (0.2, 0.4), (0.0, 0.2)):
            rr = [x for x in lt if period(x["day"]) == per and lo <= x["full"] < hi]
            out[f"touch_calib_{lo}-{hi}_{per}"] = {"n": len(rr), "pred": float(np.mean([x["full"] for x in rr])) if rr else None,
                                                   "real": float(np.mean([x["y"] for x in rr])) if rr else None}
    names = ["up-break", "down-break", "both", "inside"]
    for per in ("P1", "P2"):
        rr = [x for x in recs["scenario"] if period(x["day"]) == per]
        out[f"scen_base_{per}"] = {n: float(np.mean([x["y"] == i for x in rr])) for i, n in enumerate(names)}
    r["posthoc"] = out
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(r, f, indent=1, default=str)
    print(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
    extras()
