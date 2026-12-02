"""Strategy-learn 2026-12-02: learn LIT and the ATLAS members (EMA, MACD, S/R) deeper. PAPER RESEARCH ONLY, nothing live changes.

    python -X utf8 research/strategy-learn-2026-12-02/run.py   -> strategies.json (+ numbers for RESULT.md) next to this file

Trades = the live configs re-walked by the identity-checked research copies already in the repo:
  LIT   tools/lit_edge (sessions extended to the last bar, as research/learned-exit-2026-12-01/lit_run.py), LIT live size, costs
        as engine/costs.py (+1 tick entry, +1 tick non-target exit, $0.50/micro commission overlay).
  EMA / S/R   research/learned-exit-2026-12-01/atlas_run.py (POL None = live), $500 risk, ATLAS costs (engine/costs.py).
  MACD  research/atlas/macd-be-2026-11-30/run.py trades_of (exact BE rule hook), $500 risk, ATLAS costs.
Breakeven what-ifs: LIT and EMA and MACD by their own simulators (exact); S/R by a 1m path replay (approx, noted).
Features are known before the entry unless marked "hindsight" (the day's own shape: describes, cannot be traded).
"""
from __future__ import annotations

import collections
import datetime as dt
import importlib.util
import json
import logging
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
os.chdir(REPO)
logging.disable(logging.WARNING)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from tools import lit_final as F  # noqa: E402

_M, _C = F.market("cisd", [])
F.SESS[:] = [str(d[0]) for d in _M.days if str(d[0]) >= F.SESS[0]]
from tools import lit_edge as E  # noqa: E402
from tools import lit_rev_exit as RX  # noqa: E402


def _load(name, rel):
    p = os.path.join(REPO, rel)
    sys.path.insert(0, os.path.dirname(p))
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ET = ZoneInfo("America/New_York")
TICK, PV = 0.25, 2.0
SPANS = {"2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Nov": ("2026-07-01", "2026-11-30"),
         "2021-25": ("2021-11-01", "2025-12-31")}
BE_GRID = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)
t0 = time.time()


def say(s):
    print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)


# ================================================================================================ market facts per day
def day_facts():
    d1 = pd.read_csv("data/NQ_1d.csv")
    d1["day"] = pd.to_datetime(d1["time"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    d1 = d1.drop_duplicates("day").set_index("day")
    c = d1["close"].values
    tr = np.maximum(d1["high"].values - d1["low"].values,
                    np.abs(d1["high"].values - np.r_[c[0], c[:-1]]), )
    tr = np.maximum(tr, np.abs(d1["low"].values - np.r_[c[0], c[:-1]]))
    days = list(d1.index)
    vix = pd.read_csv("data/VIX_1d.csv")
    vix = vix.iloc[:, :5]
    vix.columns = ["date", "o", "h", "l", "c"]
    vix = vix[vix["date"].astype(str).str.match(r"\d{4}-")]
    vd, vc = list(vix["date"].astype(str)), vix["c"].astype(float).values
    m5 = pd.read_csv("data/NQ_5m.csv")
    ts = pd.to_datetime(m5["time"], unit="s", utc=True).dt.tz_convert(ET)
    m5["d"], m5["hm"] = ts.dt.strftime("%Y-%m-%d"), ts.dt.hour * 100 + ts.dt.minute
    op = m5[m5["hm"] == 930].drop_duplicates("d").set_index("d")["open"]
    cl = m5[m5["hm"] == 1555].drop_duplicates("d").set_index("d")["close"]
    rth_days = sorted(set(op.index) & set(cl.index))
    out = {}
    for k, day in enumerate(days):
        f = {}
        if k >= 21:
            ch = np.abs(np.diff(c[k - 11:k]))
            f["er10"] = float(abs(c[k - 1] - c[k - 11]) / ch.sum()) if ch.sum() else 0.0
            f["tr20"] = float(np.sign(c[k - 1] - c[k - 21]))
            f["atr14"] = float(tr[k - 14:k].mean())
        o, h, l, cc = (float(d1[x].iloc[k]) for x in ("open", "high", "low", "close"))
        f["body"] = abs(cc - o) / (h - l) if h > l else 0.0
        f["day_dir"] = float(np.sign(cc - o))
        j = int(np.searchsorted(vd, day)) - 1
        f["vix"] = float(vc[j]) if j >= 0 else None
        out[day] = f
    for k in range(1, len(rth_days)):
        dd, pd_ = rth_days[k], rth_days[k - 1]
        if dd in out:
            out[dd]["gap_pct"] = float((op[dd] - cl[pd_]) / cl[pd_] * 100.0)
    return out


def buckets(t, DF):
    """Pre-trade facts (and the hindsight day shape) of one trade."""
    lt = dt.datetime.fromtimestamp(t["entry_t"], ET)
    hm = lt.hour + lt.minute / 60.0
    f = DF.get(t["day"], {})
    b = {"hour": f"{lt.hour:02d}:00", "weekday": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][lt.weekday()],
         "session": ("Asia 18-02" if hm >= 18 or hm < 2 else "London 02-08" if hm < 8 else "NY pre 08-09:30" if hm < 9.5
                     else "RTH AM 09:30-12" if hm < 12 else "RTH PM 12-16"),
         "side": "long" if t["dir"] > 0 else "short"}
    v = f.get("vix")
    b["vix"] = "n/a" if v is None else "<15" if v < 15 else "15-20" if v < 20 else "20-25" if v < 25 else "25+"
    er = f.get("er10")
    b["regime"] = "n/a" if er is None else "trend (ER10>=0.35)" if er >= 0.35 else "range (ER10<0.35)"
    tr = f.get("tr20")
    b["vs_20d_trend"] = "n/a" if not tr else "with" if tr == t["dir"] else "against"
    g = f.get("gap_pct")
    if hm < 9.5 or g is None:
        b["gap"] = "before 09:30 (n/a)"
    else:
        size = "small <0.25%" if abs(g) < 0.25 else "mid 0.25-0.75%" if abs(g) < 0.75 else "big >0.75%"
        b["gap"] = size if abs(g) < 0.25 else f"{size} {'with' if np.sign(g) == t['dir'] else 'against'}"
    bd = f.get("body")
    b["day_shape_hindsight"] = "n/a" if bd is None else ("trend day with" if bd >= 0.6 and f["day_dir"] == t["dir"] else
                                                       "trend day against" if bd >= 0.6 else
                                                       "chop day (body<0.3)" if bd < 0.3 else "mixed day")
    risk_pts = t["risk"]
    b["stop_size"] = "<10 pts" if risk_pts < 10 else "10-20 pts" if risk_pts < 20 else "20-35 pts" if risk_pts < 35 else "35+ pts"
    return b


# ================================================================================================ 1m path replay
class _B1:
    """1m bars (2021+) from the MACD context: t (bar open), h, l."""

    def __init__(self, X):
        self.t, self.h, self.l = np.asarray(X.Xt), np.asarray(X.Xh), np.asarray(X.Xl)


class Path:
    def __init__(self, B):
        self.B = B

    def walk(self, t, be_x=None, be_off=1.25):
        """From the entry bar to the bar before the stored exit: MFE path facts and (be_x) whether a stop moved to entry+off
        after +be_x R would have been hit first (armed from the next bar). Direction-space."""
        B, d, e, risk = self.B, t["dir"], t["e_d"], t["risk"]
        k0 = int(np.searchsorted(B.t, t["entry_t"]))
        k1 = int(np.searchsorted(B.t, t["exit_t"]))
        hi = B.h[k0:k1] * d if d > 0 else -B.l[k0:k1]
        lo = B.l[k0:k1] * d if d > 0 else -B.h[k0:k1]
        if not len(hi):
            return None
        fav, adv = (hi - e) / risk, (lo - e) / risk
        mfe_run = np.maximum.accumulate(fav)
        o = {"mfe": float(mfe_run[-1]), "bars": int(len(hi))}
        j1 = np.flatnonzero(fav >= 1.0)
        o["min_to_1r"] = int(j1[0]) if len(j1) else None
        o["mae_before_1r"] = float(-min(0.0, adv[:j1[0] + 1].min())) if len(j1) else float(-min(0.0, adv.min()))
        for x in (1.0, 2.0, 3.0, 5.0):
            jx = np.flatnonzero(fav >= x)
            if len(jx) and jx[0] + 1 < len(adv):
                o[f"back_after_{x:g}r"] = float(adv[jx[0] + 1:].min())      # deepest pullback (R) after first +xR
            else:
                o[f"back_after_{x:g}r"] = None
        if be_x is not None:
            jx = np.flatnonzero(fav >= be_x)
            o["be_hit"] = False
            if len(jx):
                rest = lo[jx[0] + 1:] - e
                hit = np.flatnonzero(rest <= be_off)
                o["be_hit"] = bool(len(hit))
        return o


# ================================================================================================ money helpers
def sessions():
    return [str(d[0]) for d in _M.days]


def stats(rows, a, b, sess):
    S = [x for x in sess if a <= x <= b]
    p = np.array([r["usd"] for r in rows if a <= r["day"] <= b])
    if not len(S):
        return None
    byd = collections.defaultdict(float)
    for r in rows:
        if a <= r["day"] <= b:
            byd[r["day"]] += r["usd"]
    eq = np.cumsum([byd.get(x, 0.0) for x in S])
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
    gl = -p[p < 0].sum() if len(p) else 0.0
    return {"n": int(len(p)), "tpw": round(len(p) / (len(S) / 5), 2), "win": round(100 * float((p > 0).mean()), 1) if len(p) else None,
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
            "per_month": round(float(p.sum()) / (len(S) / 21)), "max_dd": round(dd)}


def group(rows, key, spans=("2026", "2021-25")):
    out = {}
    for sp in spans:
        a, b = ("2026-01-01", "2026-12-31") if sp == "2026" else SPANS[sp]
        g = collections.defaultdict(list)
        for r in rows:
            if a <= r["day"] <= b:
                g[r["b"][key]].append(r)
        tab = {}
        for k, L in sorted(g.items()):
            p = np.array([x["usd"] for x in L])
            gl = -p[p < 0].sum()
            tab[k] = {"n": len(L), "win": round(100 * float((p > 0).mean()), 1), "avg_r": round(float(np.mean([x["R"] for x in L])), 2),
                      "net": round(float(p.sum())), "per_trade": round(float(p.mean())),
                      "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None}
        out[sp] = tab
    return out


def streaks(rows, sess):
    rows = sorted(rows, key=lambda r: r["entry_t"])
    o = {}
    for sp, (a, b) in list(SPANS.items()) + [("all", ("2021-11-01", "2026-12-31"))]:
        R = [r for r in rows if a <= r["day"] <= b]
        cur = best = 0
        cur_usd = best_usd = 0.0
        runs = []
        for r in R:
            if r["usd"] < 0:
                cur += 1; cur_usd += r["usd"]
                if cur > best:
                    best, best_usd = cur, cur_usd
            else:
                if cur:
                    runs.append(cur)
                cur, cur_usd = 0, 0.0
        if cur:
            runs.append(cur)
        S = [x for x in sess if a <= x <= b]
        byd = collections.defaultdict(float)
        for r in R:
            byd[r["day"]] += r["usd"]
        eq = np.cumsum([byd.get(x, 0.0) for x in S])
        peak, pk_i, eps = 0.0, -1, []
        trough = 0.0
        for i, v in enumerate(eq):
            if v >= peak:
                if pk_i >= 0 and peak - trough > 0:
                    eps.append({"from": S[pk_i] if pk_i >= 0 else S[0], "to": S[i], "sessions": i - pk_i, "depth": round(peak - trough)})
                peak, pk_i, trough = v, i, v
            else:
                trough = min(trough, v)
        open_dd = None
        if len(eq) and eq[-1] < peak:
            open_dd = {"since": S[pk_i] if pk_i >= 0 else S[0], "sessions": len(eq) - 1 - pk_i, "depth": round(peak - min(eq[pk_i:]) if pk_i >= 0 else peak - eq.min()),
                       "now_below_peak": round(peak - eq[-1])}
        big = [e_ for e_ in eps if e_["depth"] >= 500]
        o[sp] = {"trades": len(R), "max_losing_streak": best, "max_streak_usd": round(best_usd),
                 "losing_streaks_3plus": sum(1 for x in runs if x >= 3), "median_streak": float(np.median(runs)) if runs else 0,
                 "dd_episodes_500plus": len(big),
                 "median_recovery_sessions": float(np.median([e_["sessions"] for e_ in big])) if big else None,
                 "longest_recovery": max(eps, key=lambda e_: e_["sessions"]) if eps else None,
                 "deepest_dd": max(eps + ([open_dd] if open_dd else []), key=lambda e_: e_["depth"]) if (eps or open_dd) else None,
                 "open_dd": open_dd}
    return o


# ================================================================================================ LIT
def lit_costed(U):
    out = []
    for u in U:
        x = dict(u)
        ext = 0.0 if str(u["exit"]).startswith("TARGET") else TICK
        x["pts"] = round(u["pts"] - TICK - ext - 0.25, 4)
        x["w1"] = round(u["w1"] - TICK, 4)
        x["legs"] = [(1.0, x["pts"])]
        out.append(x)
    return out


def lit_units(be_r):
    c = E.ctx()
    out = []
    for t in c["T"]:
        BX = c[60] if t["tf"] == 1 else c[300]
        B = BX.B
        d = t["dir"]
        fill = int(np.searchsorted(B.t, t["entry_t"]))
        entry, stop, tg = t["entry_px"] * d, t["stop_px"] * d, t["target_px"] * d
        risk = entry - stop
        kind, pts, worst, mfe, kx = E.manage({}, BX, fill, d, entry, stop, tg, int(B.day[fill]), risk, be_r=be_r)
        out.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(B.t[kx]) + B.secs, "dir": d, "exit": kind,
                    "risk": round(risk, 2), "tgt": round(tg - entry, 2), "pts": round(pts, 4), "w1": round(worst, 4),
                    "legs": [(1.0, pts)], "mfe": round(mfe, 3), "tf": t["tf"], "m": 1.0, "floored": False,
                    "live_exit": t.get("exit"), "e_d": entry})
    return out


def lit_rows(be_r=None):
    U = lit_units(be_r)
    L = E.lit_size(lit_costed(U))
    by = {u["entry_t"]: u for u in U}
    rows = []
    for l in L:
        u = by[l["entry_t"]]
        rows.append({"day": l["day"], "entry_t": l["entry_t"], "exit_t": u["exit_t"], "dir": u["dir"], "exit": u["exit"],
                     "usd": float(l["pnl"]), "R": float(l["r"]), "risk": u["risk"], "tgt_r": round(u["tgt"] / u["risk"], 2),
                     "e_d": u["e_d"], "qty": l["qty"]})
    return rows


# ================================================================================================ main
def main():
    DF = day_facts()
    say(f"day facts {len(DF)} days")
    sess = [s for s in sessions() if dt.date.fromisoformat(s).weekday() < 5]
    c = E.ctx()
    say(f"LIT ctx: {len(c['T'])} trades, last {c['T'][-1]['day']}")
    S = {}
    # ---- LIT live + BE grid (live BE = +1R; 'off' = no BE)
    lit_live = lit_rows(None)
    bad = sum(1 for r, t in zip(sorted(lit_live, key=lambda r: r["entry_t"]), sorted(c["T"], key=lambda t: t["entry_t"]))
              if r["exit"] != t["exit"])
    say(f"LIT identity: {bad} of {len(lit_live)} exits differ from the stored live run")
    lit_be = {"off": lit_rows(1e9)}
    for x in BE_GRID:
        lit_be[f"{x:g}R"] = lit_rows(x)
    S["LIT"] = {"rows": lit_live, "be": lit_be, "be_live": "1R", "be_note": "LIT already moves the stop to entry + 1.25 pts at +1R (live)."}
    # ---- ATLAS members
    AR = _load("atlas_run_sl", "research/learned-exit-2026-12-01/atlas_run.py")
    MB = _load("macd_be_sl", "research/atlas/macd-be-2026-11-30/run.py")
    from engine import lit
    from tools import second_md as SM
    from tools import second_sr as SR
    d = AR.SE.load()
    erows = AR.ema_rows()
    EX0 = dict(AR.EMA_X)

    def ema_rows_for(be):
        AR.EMA_X = {**EX0, "be": be, "beo": 1.25}
        T = AR.ema_trades(erows, None)
        AR.EMA_X = dict(EX0)
        out = []
        for t in T:
            u = AR.usd500(t)
            if u is None:
                continue
            out.append({"day": t["day"], "entry_t": t["entry_t"], "exit_t": t["exit_t"], "dir": t["dir"], "exit": t["exit_kind"],
                        "usd": float(u), "R": float(u) / 500.0, "risk": t["risk"], "tgt_r": round(abs(t["target"] - t["entry"]) / t["risk"], 2),
                        "e_d": t["entry"] * t["dir"]})
        return out
    ema_live = ema_rows_for(EX0.get("be"))
    ema_be = {"off": ema_rows_for(None)}
    for x in BE_GRID:
        ema_be[f"{x:g}R"] = ema_rows_for(x)
    S["EMA"] = {"rows": ema_live, "be": ema_be, "be_live": "1R", "be_note": "EMA already moves the stop to entry + 1.25 pts at +1R (live)."}
    say(f"EMA {len(ema_live)} trades")
    M = lit.Market()
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **MB.GEN)
    E20 = SM.ema(X.c, 20)
    P = Path(_B1(X))
    say(f"1m bars {dt.datetime.fromtimestamp(int(P.B.t[0]), ET):%Y-%m-%d} .. {dt.datetime.fromtimestamp(int(P.B.t[-1]), ET):%Y-%m-%d}")

    def md_rows_for(rule):
        out = []
        for rec in MB.trades_of(X, C, rule, E20):
            dr = int(rec["dir"])
            out.append({"day": rec["day"], "entry_t": int(rec["entry_t"]), "exit_t": int(rec["exit_t"]), "dir": dr,
                        "exit": str(rec["exit_kind"]).upper(), "usd": float(rec["usd"]), "R": float(rec["usd"]) / 500.0,
                        "risk": float(rec["risk_pts"]), "tgt_r": round(abs(rec["target"] - rec["entry"]) / rec["risk_pts"], 2),
                        "e_d": rec["entry"] * dr})
        return out
    md_live = md_rows_for(None)
    md_be = {"off": md_live}
    for x in BE_GRID:
        md_be[f"{x:g}R"] = md_rows_for(("be", x, 1.25))
    S["MACD"] = {"rows": md_live, "be": md_be, "be_live": "off", "be_note": "MACD has no breakeven (live); 2026-11-30 study rejected 6 BE rules."}
    say(f"MACD {len(md_live)} trades")
    T_live = SR.run_key(AR.SR_KEY)
    sr_T = AR.sr_trades(T_live, None)
    sr_live = []
    for t in sr_T:
        u = AR.usd500(t)
        if u is None:
            continue
        sr_live.append({"day": t["day"], "entry_t": t["entry_t"], "exit_t": t["exit_t"], "dir": t["dir"], "exit": t["exit_kind"],
                        "usd": float(u), "R": float(u) / 500.0, "risk": t["risk"], "tgt_r": 2.0, "e_d": t["entry"] * t["dir"], "_t": t})
    sr_be = {"off": sr_live}
    for x in (0.5, 1.0, 1.5):
        L = []
        for r in sr_live:
            w = P.walk(r, be_x=x)
            if w and w.get("be_hit") and r["exit"] != "BE":
                tb = {**r["_t"], "run_pts": 1.25 - TICK, "mkt_share": 1.0}
                tb.pop("usd500", None)
                u = AR.usd500(tb)
                L.append({**r, "usd": float(u), "R": float(u) / 500.0, "exit": "BE"})
            else:
                L.append(r)
        sr_be[f"{x:g}R"] = L
    S["S/R"] = {"rows": sr_live, "be": sr_be, "be_live": "off", "be_note": "S/R has a 2R target and no breakeven; BE what-if by a 1m path replay (approximate)."}
    say(f"S/R {len(sr_live)} trades")
    # ---- per-trade facts + path
    for nm, s in S.items():
        for r in s["rows"]:
            r["b"] = buckets(r, DF)
            w = P.walk(r)
            r["path"] = w
        say(f"{nm}: facts + path done")
    S["ATLAS (EMA+MACD+S/R)"] = {"rows": sorted(S["EMA"]["rows"] + S["MACD"]["rows"] + S["S/R"]["rows"], key=lambda r: r["entry_t"]),
                                 "be": None}
    # ---- outputs
    res = {"made": "2026-12-02", "script": "research/strategy-learn-2026-12-02/run.py", "lit_identity_mismatch": bad,
           "data_to": max(r["day"] for s in S.values() for r in s["rows"]), "sessions_to": sess[-1], "strategies": {}}
    keys = ("hour", "weekday", "session", "side", "vix", "regime", "vs_20d_trend", "gap", "day_shape_hindsight", "stop_size")
    for nm, s in S.items():
        rows = s["rows"]
        o = {"money": {sp: stats(rows, a, b, sess) for sp, (a, b) in SPANS.items()},
             "exits": {sp: dict(collections.Counter(r["exit"] for r in rows if a <= r["day"] <= b)) for sp, (a, b) in SPANS.items()},
             "tables": {k: group(rows, k) for k in keys}, "streaks": streaks(rows, sess),
             "since_golive": {**stats(rows, "2026-10-19", "2026-11-30", sess), "from": "2026-10-19", "to": "2026-11-30",
                              "trades": [{"day": r["day"], "exit": r["exit"], "usd": round(r["usd"]), "R": round(r["R"], 2)}
                                         for r in rows if r["day"] >= "2026-10-19"]}}
        # runner profile (5R+ targets) vs full stop-outs
        def prof(L):
            P_ = [x["path"] for x in L if x.get("path")]
            if not L:
                return None
            def med(v):
                v = [x for x in v if x is not None]
                return round(float(np.median(v)), 2) if v else None
            return {"n": len(L), "usd_avg": round(float(np.mean([x["usd"] for x in L]))),
                    "min_to_1r_med": med([p["min_to_1r"] for p in P_]),
                    "reached_1r_pct": round(100 * float(np.mean([p["min_to_1r"] is not None for p in P_])), 1) if P_ else None,
                    "mae_before_1r_med": med([p["mae_before_1r"] for p in P_]),
                    "hold_min_med": med([p["bars"] for p in P_]),
                    "stop_pts_med": med([x["risk"] for x in L]), "target_r_med": med([x["tgt_r"] for x in L]),
                    "with_20d_trend_pct": round(100 * float(np.mean([x["b"]["vs_20d_trend"] == "with" for x in L])), 1),
                    "trend_regime_pct": round(100 * float(np.mean([x["b"]["regime"].startswith("trend") for x in L])), 1),
                    "vix20plus_pct": round(100 * float(np.mean([x["b"]["vix"] in ("20-25", "25+") for x in L])), 1),
                    "rth_pct": round(100 * float(np.mean([x["b"]["session"].startswith("RTH") for x in L])), 1),
                    "trend_day_with_pct_hindsight": round(100 * float(np.mean([x["b"]["day_shape_hindsight"] == "trend day with" for x in L])), 1),
                    "top_sessions": collections.Counter(x["b"]["session"] for x in L).most_common(3)}
        run = [r for r in rows if r["exit"].startswith("TARGET") and r["tgt_r"] >= 5]
        stp = [r for r in rows if r["exit"] == "STOP"]
        oth = [r for r in rows if r not in run and r not in stp]
        o["runner_profile"] = {"runners_5r_plus_target": prof(run), "stop_outs": prof(stp), "everything_else": prof(oth)}
        # revisit: of the target winners, how deep did they pull back after first +1/2/3R (R); share back to entry (<= +0.05R)
        tg = [r for r in rows if r["exit"].startswith("TARGET") and r.get("path")]
        rv = {}
        for x in ("1", "2", "3", "5"):
            v = [r["path"][f"back_after_{x}r"] for r in tg if r["path"].get(f"back_after_{x}r") is not None]
            if v:
                thr = [1.25 / r["risk"] for r in tg if r["path"].get(f"back_after_{x}r") is not None]
                rv[f"after_{x}R"] = {"n": len(v),
                                     "came_back_to_be_stop_pct": round(100 * float(np.mean([y <= th for y, th in zip(v, thr)])), 1),
                                     "came_back_to_half_r_pct": round(100 * float(np.mean([y <= 0.5 for y in v])), 1),
                                     "median_low_after_R": round(float(np.median(v)), 2)}
        o["target_winners_revisit"] = {"n_target_wins": len(tg), **rv}
        # all trades that reached +xR: how they ended
        rr = {}
        for x in ("1", "2", "3", "5"):
            L = [r for r in rows if r.get("path") and r["path"]["mfe"] >= float(x)]
            if L:
                rr[f"reached_{x}R"] = {"n": len(L), "ended_target_pct": round(100 * float(np.mean([r["exit"].startswith("TARGET") for r in L])), 1),
                                       "ended_full_stop_pct": round(100 * float(np.mean([r["exit"] == "STOP" for r in L])), 1),
                                       "ended_be_pct": round(100 * float(np.mean([r["exit"] in ("BE", "LOCK") for r in L])), 1),
                                       "avg_usd": round(float(np.mean([r["usd"] for r in L])))}
        o["after_reaching"] = rr
        if s.get("be"):
            base = {r["entry_t"]: r for r in s["be"]["off"]}
            be = {}
            for v, L in s["be"].items():
                m = {sp: stats(L, a, b, sess) for sp, (a, b) in SPANS.items()}
                kill = save = 0
                kill_usd = save_usd = 0.0
                for r in L:
                    b0 = base.get(r["entry_t"])
                    if b0 is None or abs(b0["usd"] - r["usd"]) < 1:
                        continue
                    if r["usd"] < b0["usd"]:
                        kill += 1; kill_usd += b0["usd"] - r["usd"]
                    else:
                        save += 1; save_usd += r["usd"] - b0["usd"]
                be[v] = {"money": m, "vs_no_be": {"winners_cut": kill, "usd_lost_on_winners": round(kill_usd),
                                                  "losers_saved": save, "usd_saved_on_losers": round(save_usd),
                                                  "net": round(save_usd - kill_usd)}}
            o["be_grid"] = be
            o["be_live"], o["be_note"] = s["be_live"], s["be_note"]
        hb = collections.defaultdict(dict)
        for sp, (a, b) in SPANS.items():
            for r in rows:
                if a <= r["day"] <= b:
                    x = hb[r["b"]["hour"]].setdefault(sp, {"n": 0, "net": 0.0})
                    x["n"] += 1; x["net"] = round(x["net"] + r["usd"])
        o["hour_by_span"] = dict(sorted(hb.items()))
        res["strategies"][nm] = o
        say(f"{nm}: tables done")
    json.dump(res, open(os.path.join(HERE, "full.json"), "w", encoding="utf-8"), indent=1, default=str)
    say("full.json written")


if __name__ == "__main__":
    main()

