"""s-combo members: per-trade lists at equal risk ($250) for every rule passing screen S (PREREG a3f5f577).
Trade files = the lanes' own output; auction / ict / orb (no trade files) are re-run from their own code (s-book runner pattern).
Output frame columns: day (Timestamp), entry_t, exit_t, side, risk_pts, target_pts, reason, r (net R incl. costs), usd ($250 risk), member."""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDRY = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(FOUNDRY))
for p in (ROOT, os.path.join(ROOT, "tools", "quant")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402

RISK = 250.0
CACHE = os.path.join(HERE, "cache")
_MOD = {}


def _load(name, rel):
    if name in _MOD:
        return _MOD[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(FOUNDRY, rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    _MOD[name] = mod
    return mod


# --------------------------------------------------------------------------- trade-file members
CSV = {  # (lane, id) -> {sym: file}
    ("calendar", "C1"): "calendar/trades_C1_{S}.csv", ("calendar", "C4"): "calendar/trades_C4_{S}.csv",
    ("trend", "N4"): "trend/trades_N4_{S}.csv", ("trend", "N5"): "trend/trades_N5_{S}.csv",
    ("s-calendar2", "K1"): "s-calendar2/trades_K1_{S}.csv", ("s-calendar2", "K2"): "s-calendar2/trades_K2_{S}.csv",
    ("s-calendar2", "K3"): "s-calendar2/trades_K3_{S}.csv", ("s-calendar2", "T2"): "s-calendar2/trades_T2_{S}.csv",
    ("s-dailyrev", "D4"): {"NQ": "s-dailyrev/trades_D4_main.csv", "ES": "s-dailyrev/trades_D4_es.csv"},
    ("s-events", "E4"): "s-events/trades_E4_{S}.csv",
    ("s-overnight", "O1"): "s-overnight/trades_O1_{S}.csv", ("s-overnight", "O5"): "s-overnight/trades_O5_{S}.csv",
    ("s-raschke", "T1i"): {"NQ": "s-raschke/trades_T1i_main.csv", "ES": "s-raschke/trades_T1i_es.csv"},
    ("s-trend", "C6s"): "s-trend/trades_C6s_{S}.csv", ("s-trend", "C7s"): "s-trend/trades_C7s_{S}.csv",
    ("s-trend", "C8s"): "s-trend/trades_C8s_{S}.csv",
    ("s-volbreak", "WVB"): "s-volbreak/trades_WVB_{S}.csv", ("s-volbreak", "NR7S"): "s-volbreak/trades_NR7S_{S}.csv",
    ("s-volbreak", "NR4S"): "s-volbreak/trades_NR4S_{S}.csv",
    ("s-volume", "s-volume-W4"): {"NQ": "s-volume/trades_W4_NQ.csv"}, ("s-volume", "s-volume-W5"): {"NQ": "s-volume/trades_W5_NQ.csv"},
}
REGEN = {("auction", f"auction-{k}") for k in ("POC", "SPF", "OD", "OTD", "ORR", "IBN", "IBW", "ONI")} | \
        {("ict", "S4-5m"), ("ict", "S8-5m"), ("ict", "S10-5m")} | {("orb", k) for k in ("ZBA5", "ACDA", "ACDC", "DUAL")}


def _csv_path(lane, mid, sym):
    v = CSV[(lane, mid)]
    rel = v.get(sym) if isinstance(v, dict) else v.format(S=sym)
    if rel is None:
        return None
    p = os.path.join(FOUNDRY, rel)
    return p if os.path.exists(p) else None


def _atr10(sym):
    R = _load("scombo_dailyrev", "s-dailyrev/run.py")
    fr = R.daily_bars
    d = fr(sym)
    a = d["atr10"]
    a.index = pd.to_datetime(a.index).tz_localize(None).normalize() if getattr(a.index, "tz", None) is None else \
        pd.to_datetime(a.index).tz_convert(None).normalize()
    return a


def from_csv(lane, mid, sym):
    p = _csv_path(lane, mid, sym)
    if p is None:
        return None
    t = pd.read_csv(p)
    pv = H.pv_of(sym)
    if "entry_t" not in t:                       # s-trend format (usd already at $250 risk, r net per micro)
        et = pd.to_datetime(t["entry_et"], utc=True)
        xt = pd.to_datetime(t["exit_et"], utc=True)
        out = pd.DataFrame({"entry_t": (et.astype("int64") // 10**9), "exit_t": (xt.astype("int64") // 10**9),
                            "side": t["side"], "risk_pts": t["risk_pts"], "target_pts": np.nan, "reason": t["why"],
                            "r": t["r"].astype(float)})
        out["day"] = pd.to_datetime(t["day"])
    else:
        risk_pts = t["risk_pts"].astype(float)
        if lane == "s-dailyrev":                 # stopless: the lane's own risk unit = ATR10 of the signal day (s-dailyrev qty())
            a = _atr10(sym)
            sd = pd.to_datetime(t["et"].str[:10])
            risk_pts = sd.map(a).astype(float).to_numpy()
            risk_pts = pd.Series(risk_pts)
        risk_usd = risk_pts * pv * t["qty"].astype(float)
        out = pd.DataFrame({"entry_t": t["entry_t"].astype(np.int64), "exit_t": t["exit_t"].astype(np.int64), "side": t["side"],
                            "risk_pts": risk_pts, "target_pts": (t["target"] - t["entry"]).abs() if "target" in t else np.nan,
                            "reason": t["reason"], "r": t["usd"].astype(float) / risk_usd})
        out["day"] = pd.to_datetime(t["day"])
    return out


# --------------------------------------------------------------------------- re-run members (lane code)
def from_regen(lane, mid, sym):
    if lane == "auction":
        A = _load("scombo_auction", "auction/run.py")
        rule = mid.split("-", 1)[1]
        S = A.sessions(sym)
        sig = pd.DataFrame(A.build(sym, rule, A.RULES[rule][1], S, A.ROW_MAIN[sym]))
        tr = H.simulate(sig, sym)
    elif lane == "ict":
        sys.path.insert(0, os.path.join(FOUNDRY, "ict"))
        R = _load("scombo_ict", "ict/run.py")
        sid = mid.split("-")[0]
        name, fn, pname, pmain, neigh, src = R.I.STRATS[sid]
        B = R.bars(sym)
        if sid == "S4":                          # s-book's exact call (matched the leaderboard)
            tr = H.simulate(pd.DataFrame(R.I.s4_po3(B, deadline=660)), sym, eod_mod=R.I.EOD)
        else:
            tr = R.sim(fn(B, **{pname: pmain}, E=None), sym)
    elif lane == "orb":
        O = _load("scombo_orb", "orb/orb_run.py")
        m = O.Mkt(sym, "5m")
        O.PV_CUR = m.pv
        st = O.STRATS[mid]
        tr = O.frame(st[3](m, st[4]), m)
    else:
        raise KeyError(mid)
    if len(tr) == 0:
        return None
    pv = H.pv_of(sym)
    risk_usd = tr["risk_pts"].astype(float) * pv * tr["qty"].astype(float)
    tp = (tr["target"] - tr["entry"]).abs() if "target" in tr else np.nan
    out = pd.DataFrame({"entry_t": tr["entry_t"].astype(np.int64), "exit_t": tr["exit_t"].astype(np.int64), "side": tr["side"],
                        "risk_pts": tr["risk_pts"].astype(float), "target_pts": tp, "reason": tr.get("reason", tr.get("why")),
                        "r": tr["usd"].astype(float) / risk_usd})
    out["day"] = pd.to_datetime(tr["day"])
    return out


def member(lane, mid, sym="NQ", use_cache=True):
    os.makedirs(CACHE, exist_ok=True)
    cp = os.path.join(CACHE, f"{mid}_{sym}.pkl")
    if use_cache and os.path.exists(cp):
        return pd.read_pickle(cp)
    t = from_csv(lane, mid, sym) if (lane, mid) in CSV else (from_regen(lane, mid, sym) if (lane, mid) in REGEN else None)
    if t is not None:
        t = t[np.isfinite(t["r"]) & (t["day"] <= pd.Timestamp(H.END))].copy()
        t["usd"] = t["r"] * RISK
        t["member"] = mid
        t = t.sort_values("entry_t").reset_index(drop=True)
    pd.to_pickle(t, cp)
    return t
