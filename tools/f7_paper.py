"""F7 paper forward tracker (day-1221-f7track): VIX1D/VIX overnight long, PAPER ONLY (no orders, no bot, no live file).

    python -X utf8 tools/f7_paper.py              decide every new night up to the next session, grade what the bars now cover
    python -X utf8 tools/f7_paper.py --show       print the ledger summary, change nothing

Rules = research/quant/study1221/f7_overnight.py exactly (no tuning, no new parameter):
  * ratio = CBOE VIX1D close / VIX close (data/CBOE_vol_1d.csv, data/VIX_1d.csv; refreshed free from CBOE by tools/data_pull.py,
    step 1 of tools/hubs/nightly.py), put on the NQ trading days (data/NQ_1d.csv) with ffill limit 3, shifted 1 day: trading day
    D uses the close of the session before it.
  * q = share of the previous 249 days' ratios below today's (rolling 250, min 60). Signal = q >= 2/3 and ATR14 known.
  * ATR14 = mean true range of the 14 NQ daily bars before D. Stop = 0.5 x ATR14 below the fill.
  * Long 1 MNQ at the open of the first ETH bar at/after 18:00 ET that opens day D, flat at the 09:30 ET open of D (or stopped).
    Graded with tools/quant/harness.py simulate() on data/NQ_5m.csv: $1.90 round trip + 1 tick every fill (the study's costs).
  * $ at $250 risk (the card's sizing) = net $ per MNQ / (stop pts x $2) x 250 (fractional micros, costs in).
Every input is published before 18:00 ET of the entry night (CBOE closes 16:15, the NQ daily bar 17:00); the script itself runs
later (nightly, after 19:25 ET), so `decided_at` is after the entry by design; nothing after 18:00 feeds the decision.

Ledger research/quant/f7_paper/ledger.json: one row per trading day D from START, appended in order and never re-decided. A
signal row waits as status "pending" until the 5m bars reach 09:35 ET of D, then is graded once ("closed", or "no_session" when
the 18:00 / 09:30 bar is missing, as the backtest skips those). Re-running is idempotent. Futures data only, no network here.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (ROOT, os.path.join(ROOT, "tools", "quant")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ET = ZoneInfo("America/New_York")
START = "2026-12-22"                  # first forward trading day (entry Mon 2026-12-21 18:00 ET)
HIST_START = "2021-10-19"             # common.daily() starts here: the rolling window must see the same days
LEDGER = os.path.join(ROOT, "research", "quant", "f7_paper", "ledger.json")
WIN, MINP, CUT, STOP_ATR = 250, 60, 2 / 3, 0.5      # f7_overnight.py's numbers (not tuned here)
RISK_USD = 250.0
PV = 2.0                              # $ per point per MNQ


def _data_dir(data_dir=None):
    return data_dir or os.environ.get("QUANT_DATA") or os.path.join(ROOT, "data")


def _full_closure(d: dt.date) -> bool:
    try:
        from engine.cme_calendar import full_closure
        return full_closure(d)
    except Exception:  # noqa: BLE001
        return (d.month, d.day) in ((1, 1), (12, 25))


def next_session(d: dt.date) -> dt.date:
    d += dt.timedelta(days=1)
    while d.weekday() >= 5 or _full_closure(d):
        d += dt.timedelta(days=1)
    return d


def _ctx(data_dir, name):
    df = pd.read_csv(os.path.join(data_dir, f"{name}_1d.csv"))
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


def _nq_daily(data_dir):
    b = pd.read_csv(os.path.join(data_dir, "NQ_1d.csv"))
    idx = pd.DatetimeIndex(pd.to_datetime(b["time"].astype(np.int64), unit="s").dt.normalize())
    out = b[["high", "low", "close"]].set_index(idx)
    return out[~out.index.duplicated()].sort_index()


def signal_table(upto: dt.date, data_dir=None) -> pd.DataFrame:
    """One row per trading day (NQ_1d days from HIST_START, then CME sessions up to `upto`): ratio (known at the prior close),
    q, atr, signal, stop_pts, ready (the prior session's VIX, VIX1D and NQ daily bar are all in data/)."""
    dd = _data_dir(data_dir)
    nq = _nq_daily(dd)
    days = list(nq.index[nq.index >= HIST_START])
    d = days[-1].date() if days else dt.date.fromisoformat(HIST_START)
    while True:
        d = next_session(d)
        if d > upto:
            break
        days.append(pd.Timestamp(d))
    idx = pd.DatetimeIndex(days)
    vix = _ctx(dd, "VIX")["close"]
    cb = _ctx(dd, "CBOE_vol")
    v = vix.reindex(idx, method="ffill", limit=3)
    c = cb.reindex(idx, method="ffill", limit=3)
    ratio = (c["vix1d"] / v).shift(1)
    q = ratio.rolling(WIN, min_periods=MINP).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True)
    # ATR14 of the NQ daily bars before D (strategies.atr14: rolling 14 of true range, shifted 1)
    h, lo, cl = nq["high"].to_numpy(float), nq["low"].to_numpy(float), nq["close"].to_numpy(float)
    pc = np.r_[np.nan, cl[:-1]]
    tr = pd.Series(np.nanmax(np.c_[h - lo, np.abs(h - pc), np.abs(lo - pc)], axis=1), index=nq.index)
    atr_roll = tr.rolling(14).mean()
    atr = pd.Series([atr_roll[atr_roll.index < x].iloc[-1] if (atr_roll.index < x).any() else np.nan for x in idx], index=idx)
    prev = pd.Series([pd.NaT] + list(idx[:-1]), index=idx)
    last_vix, last_v1d = vix.dropna().index.max(), cb["vix1d"].dropna().index.max()
    last_nq = nq.index.max()
    out = pd.DataFrame({"prev": prev, "ratio": ratio, "q": q, "atr": atr}, index=idx)
    out["ready"] = [bool(pd.notna(p) and last_vix >= p and last_v1d >= p and last_nq >= p) for p in prev]
    out["signal"] = (out["q"] >= CUT) & np.isfinite(out["atr"])
    out["stop_pts"] = STOP_ATR * out["atr"]
    return out


def _bars(data_dir):
    import harness as H
    if data_dir:
        H.DATA = data_dir
    return H, H.load_bars("NQ", "5m")


def grade(day: dt.date, stop_pts: float, data_dir=None) -> dict:
    """Grade one signal on the 5m bars: {"status": pending | no_session | closed, ...trade fields}."""
    H, b = _bars(_data_dir(data_dir))
    D = pd.Timestamp(day)
    exit_dt = dt.datetime.combine(day, dt.time(9, 30), ET)
    if len(b) == 0 or int(b["t"].iloc[-1]) < int(exit_dt.timestamp()):
        return {"status": "pending"}                    # the 09:30 bar of D is not in data/ yet
    sub = b[b["day"] == D]
    eth = sub[sub["mod"] >= 18 * 60]
    opn = sub[sub["mod"] == 570]
    if eth.empty or opn.empty:
        return {"status": "no_session"}
    sig = pd.DataFrame([{"time": int(eth["t"].min()), "side": 1, "stop_pts": float(stop_pts), "exit_time": int(opn["t"].min())}])
    tr = H.simulate(sig, "NQ")
    if tr.empty:
        return {"status": "no_session"}
    t = tr.iloc[0]
    usd = float(t["usd"])
    risk_usd = float(t["risk_pts"]) * PV
    return {"status": "closed", "entry_et": pd.Timestamp(int(t["entry_t"]), unit="s", tz="UTC").tz_convert(ET).isoformat(),
            "exit_et": pd.Timestamp(int(t["exit_t"]), unit="s", tz="UTC").tz_convert(ET).isoformat(),
            "entry": round(float(t["entry"]), 2), "exit": round(float(t["exit"]), 2), "stop": round(float(t["stop"]), 2),
            "reason": str(t["reason"]), "pts": round(float(t["pts"]), 2), "usd_1mnq": round(usd, 2), "r": round(float(t["r"]), 3),
            "usd_250risk": round(usd / risk_usd * RISK_USD, 2) if risk_usd > 0 else None}


def load_ledger(path=LEDGER) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            lg = json.load(fh)
        if isinstance(lg, dict) and isinstance(lg.get("rows"), list):
            return lg
    except (OSError, ValueError):
        pass
    return {"id": "f7_paper", "rows": []}


def _pf(x):
    w, l_ = sum(v for v in x if v > 0), -sum(v for v in x if v < 0)
    return round(w / l_, 2) if l_ > 0 else (None if w == 0 else 99.0)


def summarize(rows: list) -> dict:
    closed = [r for r in rows if r.get("status") == "closed"]
    u = [r["usd_1mnq"] for r in closed]
    u250 = [r.get("usd_250risk") or 0.0 for r in closed]
    return {"nights": len(rows), "signals": sum(1 for r in rows if r.get("signal")), "trades": len(closed),
            "pending": sum(1 for r in rows if r.get("status") == "pending"), "wins": sum(1 for x in u if x > 0),
            "pf": _pf(u), "net_usd_1mnq": round(sum(u), 2), "net_usd_250risk": round(sum(u250), 2)}


def _running(rows):
    u, u250 = [], []
    for r in rows:
        if r.get("status") == "closed":
            u.append(r["usd_1mnq"])
            u250.append(r.get("usd_250risk") or 0.0)
        if r.get("status") in ("closed", "flat", "no_session"):
            r["run_trades"], r["run_pf"], r["run_net_usd"], r["run_net_250"] = len(u), _pf(u), round(sum(u), 2), round(sum(u250), 2)


def update(now=None, data_dir=None, path=LEDGER, start=START, say=print) -> dict:
    """Decide new nights, grade pending ones, write the ledger (atomic). -> the ledger. No network."""
    now_et = dt.datetime.fromtimestamp(now if now is not None else dt.datetime.now().timestamp(), ET)
    upto = next_session(now_et.date()) if now_et.hour >= 17 else now_et.date()
    lg = load_ledger(path)
    rows = lg["rows"]
    have = {r["day"] for r in rows}
    tab = signal_table(upto, data_dir)
    tab = tab[(tab.index >= start) & (tab.index.date <= upto)]
    added = 0
    for D, x in tab.iterrows():
        day = D.strftime("%Y-%m-%d")
        if day in have:
            continue
        if not x["ready"]:
            break                                       # wait for the prior session's data; later days wait too (order kept)
        sig = bool(x["signal"])
        rows.append({"day": day, "night": (x["prev"].strftime("%Y-%m-%d") if pd.notna(x["prev"]) else None),
                     "signal": sig, "vix1d_vix": None if pd.isna(x["ratio"]) else round(float(x["ratio"]), 4),
                     "pctile": None if pd.isna(x["q"]) else round(float(x["q"]), 4),
                     "atr14": None if pd.isna(x["atr"]) else round(float(x["atr"]), 2),
                     "stop_pts": round(float(x["stop_pts"]), 2) if sig else None,
                     "status": "pending" if sig else "flat", "decided_at": now_et.isoformat(timespec="seconds")})
        have.add(day)
        added += 1
    graded = 0
    for r in rows:
        if r.get("status") == "pending":
            g = grade(dt.date.fromisoformat(r["day"]), r["stop_pts"], data_dir)
            if g["status"] != "pending":
                r.update(g)
                r["graded_at"] = now_et.isoformat(timespec="seconds")
                graded += 1
    _running(rows)
    lg.update(id="f7_paper", rule="research/quant/study1221/f7_overnight.py (paper only)", start=start,
              asof=now_et.isoformat(timespec="seconds"), summary=summarize(rows), rows=rows)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(lg, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, path)
    s = lg["summary"]
    say(f"F7 paper: +{added} night(s), {graded} graded; {s['trades']} trades, PF {s['pf']}, net ${s['net_usd_1mnq']:+,.0f} per MNQ "
        f"(${s['net_usd_250risk']:+,.0f} at $250 risk), {s['pending']} pending")
    return lg


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="F7 VIX1D/VIX overnight long: paper forward ledger")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args(argv)
    if a.show:
        print(json.dumps(load_ledger().get("summary", {}), indent=1))
        return 0
    update()
    return 0


if __name__ == "__main__":
    sys.exit(main())
