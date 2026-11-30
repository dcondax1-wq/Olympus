"""Strategy factory core: sessions, trade simulation, stats, evals, placebo, Holm, look-ahead check. PAPER RESEARCH ONLY.
Contract: research/factory/SPEC.md. No knobs per spec beyond DESIGN: every spec gets the same protocol.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from engine import costs as C  # noqa: E402
from engine import analytics as AN  # noqa: E402

SPLITS = {"PICK": ("2026-01-01", "2026-06-30"), "CHECK": ("2026-07-01", "2026-11-30"), "REF": ("2021-01-01", "2025-12-31")}
POINT_VALUE = {"NQ": 2.0, "ES": 5.0, "GC": 10.0, "SI": 25.0, "HG": 2500.0, "CL": 100.0, "RTY": 5.0, "YM": 0.5}   # micro $/pt
TICK_SIZE = {"NQ": 0.25, "ES": 0.25, "GC": 0.1, "SI": 0.005, "HG": 0.0005, "CL": 0.01, "RTY": 0.1, "YM": 1.0}
MAX_MICROS = 40                      # MFFU Builder 50K cap
COMM = C.COMM_RT
STOP_SLIP_TICKS = C.STOP_SLIP_TICKS  # stop / time / flat exits
TARGET_THR_TICKS = C.TARGET_THR_TICKS
PLAN_50K = dict(AN.PLANS["builder_50k"])
PLAN_25K = {**PLAN_50K, "name": "MFFU Builder 25K", "start": 25000, "target": 1500, "mll": 1000, "dll": 600, "buffer": 1100}
PRICES = {"50K": 91.80, "25K": 63.0}
PLACEBO_RUNS = 500
MAX_VARIANTS = 12


# ----------------------------------------------------------------------------------------------------- spec
def load_spec(path: str):
    name = os.path.splitext(os.path.basename(path))[0]
    sp = importlib.util.spec_from_file_location(f"factory_spec_{name}", path)
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    D = getattr(mod, "DESIGN", None)
    if not isinstance(D, dict) or not callable(getattr(mod, "signals", None)):
        raise ValueError(f"{path}: needs a DESIGN dict and signals(day_bars, context, params)")
    D = {"symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55", "variants": [{}],
         "expect_trades_week": None, "other_symbols": [], **D}
    D.setdefault("name", name)
    if not D["variants"] or len(D["variants"]) > MAX_VARIANTS:
        raise ValueError(f"{path}: 1-{MAX_VARIANTS} pre-registered variants")
    for k in ("name", "hypothesis"):
        if not D.get(k):
            raise ValueError(f"{path}: DESIGN['{k}'] is required")
    return mod, D


def design_hash(D: dict) -> str:
    return hashlib.sha256(json.dumps(D, sort_keys=True, default=str).encode()).hexdigest()[:12]


# ----------------------------------------------------------------------------------------------------- data
_SESS: dict = {}


def _hm(s: str) -> int:
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def smod(mod):
    """Minutes since 18:00 ET (the session open): 18:00 -> 0, 09:30 -> 930, 16:59 -> 1379."""
    return (np.asarray(mod) - 1080) % 1440


def sessions(sym: str, tf: str) -> list:
    """[(date, day_bars dict)] for every CME session in data/<sym>_<tf>.csv (futures only)."""
    key = (sym, tf)
    if key in _SESS:
        return _SESS[key]
    from engine import data as DT
    b = DT.load(sym, tf)
    out = []
    if len(b):
        cut = np.flatnonzero(np.diff(b.tday)) + 1
        starts = np.r_[0, cut]
        ends = np.r_[cut, len(b)]
        for a, z in zip(starts, ends):
            day = {"t": b.t[a:z], "o": b.o[a:z], "h": b.h[a:z], "l": b.l[a:z], "c": b.c[a:z], "v": b.v[a:z],
                   "mod": b.mod[a:z], "date": b.date_str[a], "dow": int(b.dow[a])}
            day["smod"] = smod(day["mod"])
            out.append((b.date_str[a], day))
    _SESS[key] = out
    return out


def summary(day: dict) -> dict:
    m = day["mod"]
    rth = (m >= 570) & (m < 960)
    s = {"open": float(day["o"][0]), "high": float(day["h"].max()), "low": float(day["l"].min()), "close": float(day["c"][-1]),
         "date": day["date"]}
    if rth.any():
        s.update(rth_high=float(day["h"][rth].max()), rth_low=float(day["l"][rth].min()), rth_close=float(day["c"][rth][-1]),
                 rth_open=float(day["o"][rth][0]))
    else:
        s.update(rth_high=None, rth_low=None, rth_close=None, rth_open=None)
    return s


def _vix():
    p = os.path.join(ROOT, "data", "VIX_1d.csv")
    if not os.path.exists(p):
        return {}
    import pandas as pd
    df = pd.read_csv(p)
    if "date" in df:
        d = df["date"].astype(str).str[:10]
    else:
        d = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
    return dict(zip(d, df["close"].astype(float)))


def contexts(sym: str, tf: str, others=()) -> list:
    """[(date, day_bars, context)] in order."""
    S = sessions(sym, tf)
    vix = _vix()
    vdates = sorted(vix)
    oth = {o: dict(sessions(o, tf)) for o in others}
    out, daily, trs = [], [], []
    for k, (d, day) in enumerate(S):
        prev = daily[-1] if daily else None
        vp = None
        if vdates:
            import bisect
            j = bisect.bisect_left(vdates, d) - 1
            vp = vix[vdates[j]] if j >= 0 else None
        ctx = {"date": d, "dow": day["dow"], "prev": prev, "daily": daily[-30:], "atr_d": float(np.mean(trs[-14:])) if trs else None,
               "vix_prev": vp, "other": {o: oth[o].get(d) for o in others}}
        out.append((d, day, ctx))
        s = summary(day)
        if prev:
            trs.append(max(s["high"], prev["close"]) - min(s["low"], prev["close"]))
        daily.append(s)
    return out


# ----------------------------------------------------------------------------------------------------- simulation
def _cut(day: dict, n: int) -> dict:
    return {k: (v[:n] if isinstance(v, np.ndarray) else v) for k, v in day.items()}


def simulate_one(day: dict, e: dict, D: dict, flip: bool = False) -> dict | None:
    """One entry -> a trade dict, or None (no fill / invalid / too wide). flip = mirror direction, stop and target distances."""
    sym = D["symbol"]
    tick, pv = TICK_SIZE.get(sym, 0.25), POINT_VALUE.get(sym, 2.0)
    n = len(day["t"])
    i = int(e["i"])
    if i + 1 >= n:
        return None
    flat = _hm(D["flat_by"])
    flat_s = (flat - 1080) % 1440
    ex_s = (int(e["exit_mod"]) - 1080) % 1440 if e.get("exit_mod") is not None else None
    sm = day["smod"]
    d = int(e["dir"])
    # fill
    if e.get("entry") is None:
        j = i + 1
        ref = float(day["o"][j])
        fill = ref + d * D["entry_slip_ticks"] * tick
    else:
        ref = float(e["entry"])
        j, fill = None, ref
        for k in range(i + 1, min(n, i + 1 + int(e.get("limit_bars", 6)))):
            if sm[k] >= flat_s:
                break
            if (d == 1 and day["l"][k] <= ref - tick) or (d == -1 and day["h"][k] >= ref + tick):
                j = k
                fill = min(ref, float(day["o"][k])) if d == 1 else max(ref, float(day["o"][k]))
                break
        if j is None:
            return None
    if sm[j] >= flat_s:
        return None
    stop_d = (ref - float(e["stop"])) * d
    tgt_d = (float(e["target"]) - ref) * d if e.get("target") is not None else None
    if stop_d <= 0 or (tgt_d is not None and tgt_d <= 0):
        return {"invalid": True}
    if flip:
        d = -d
        fill = ref + (fill - ref) * -1 if e.get("entry") is None else ref
    stop = ref - d * stop_d
    tgt = ref + d * tgt_d if tgt_d is not None else None
    risk_pts = abs(fill - stop)
    per = (risk_pts + STOP_SLIP_TICKS * tick) * pv + COMM
    q = min(MAX_MICROS, int(D["risk_usd"] // per)) if per > 0 else 0
    if q < 1:
        return {"too_wide": True}
    xp, kind, mae = None, None, 0.0
    k = j
    while k < n:
        if k > j and (sm[k] >= flat_s or (ex_s is not None and sm[k] >= ex_s)):
            xp, kind = float(day["o"][k]) - d * STOP_SLIP_TICKS * tick, "TIME"
            break
        lo, hi, op = float(day["l"][k]), float(day["h"][k]), float(day["o"][k])
        adverse = (lo - fill) if d == 1 else (fill - hi)
        mae = min(mae, adverse)
        hit_stop = lo <= stop if d == 1 else hi >= stop
        if hit_stop:
            base = min(stop, op) if (d == 1 and k > j) else (max(stop, op) if k > j else stop)
            xp, kind = base - d * STOP_SLIP_TICKS * tick, "STOP"
            break
        if tgt is not None and ((d == 1 and hi >= tgt + TARGET_THR_TICKS * tick) or (d == -1 and lo <= tgt - TARGET_THR_TICKS * tick)):
            xp, kind = tgt, "TARGET"
            break
        k += 1
    if xp is None:
        k = n - 1
        xp, kind = float(day["c"][-1]) - d * STOP_SLIP_TICKS * tick, "EOD"
    pts = (xp - fill) * d
    usd = pts * pv * q - COMM * q
    return {"date": day["date"], "entry_t": int(day["t"][j]), "exit_t": int(day["t"][k]), "i": i, "j": j, "k": k, "dir": d,
            "fill": round(fill, 4), "stop": round(stop, 4), "target": None if tgt is None else round(tgt, 4), "exit": round(xp, 4),
            "kind": kind, "qty": q, "risk_pts": round(risk_pts, 4), "pts": round(pts, 4), "usd": round(usd, 2),
            "mae_usd": round(min(0.0, mae) * pv * q - COMM * q, 2), "tag": e.get("tag", "")}


def run_variant(mod, D: dict, params: dict, ctxs: list, check_lookahead: bool = True) -> dict:
    """All sessions -> trades (+ the flipped twin of each, for the placebo) and counters."""
    trades, flips = [], []
    cnt = {"signals": 0, "invalid": 0, "too_wide": 0, "no_fill": 0, "busy": 0, "lookahead": 0}
    look_examples = []
    for d, day, ctx in ctxs:
        if len(day["t"]) < 2:
            continue
        es = mod.signals(day, ctx, params) or []
        es = sorted(es, key=lambda x: int(x["i"]))
        busy_until = -1
        for e in es:
            cnt["signals"] += 1
            if check_lookahead:
                cut = _cut(day, int(e["i"]) + 1)
                again = mod.signals(cut, ctx, params) or []
                same = any(int(x["i"]) == int(e["i"]) and int(x["dir"]) == int(e["dir"])
                           and abs(float(x["stop"]) - float(e["stop"])) < 1e-9
                           and (x.get("target") is None) == (e.get("target") is None)
                           and (x.get("target") is None or abs(float(x["target"]) - float(e["target"])) < 1e-9) for x in again)
                if not same:
                    cnt["lookahead"] += 1
                    if len(look_examples) < 3:
                        look_examples.append({"date": d, "i": int(e["i"])})
            if int(e["i"]) < busy_until:
                cnt["busy"] += 1
                continue
            t = simulate_one(day, e, D)
            if t is None:
                cnt["no_fill"] += 1
                continue
            if t.get("invalid"):
                cnt["invalid"] += 1
                continue
            if t.get("too_wide"):
                cnt["too_wide"] += 1
                continue
            busy_until = t["k"]
            trades.append(t)
            f = simulate_one(day, e, D, flip=True)
            flips.append(f if f and "usd" in f else {"usd": 0.0, "date": d})
    return {"trades": trades, "flips": flips, "counts": cnt, "lookahead_examples": look_examples}


# ----------------------------------------------------------------------------------------------------- numbers
def in_split(date: str, split: str) -> bool:
    a, z = SPLITS[split]
    return a <= date <= z


def split_dates(ctxs: list, split: str) -> list:
    return [d for d, _, _ in ctxs if in_split(d, split)]


def daily_series(trades: list, dates: list) -> tuple:
    by, low = {d: 0.0 for d in dates}, {d: 0.0 for d in dates}
    for t in trades:
        if t["date"] in by:
            low[t["date"]] = min(low[t["date"]], by[t["date"]] + t["mae_usd"])
            by[t["date"]] += t["usd"]
    return [by[d] for d in dates], [low[d] for d in dates]


def pf(x) -> float | None:
    x = np.asarray(x, float)
    g, l_ = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l_), 2) if l_ > 0 else (None if g == 0 else 99.0)


def max_dd(daily) -> float:
    eq = np.cumsum(np.r_[0.0, daily])
    return round(float((eq - np.maximum.accumulate(eq)).min()), 2)


def sharpe(daily) -> float | None:
    x = np.asarray(daily, float)
    if len(x) < 5 or x.std() == 0:
        return None
    return round(float(x.mean() / x.std() * math.sqrt(252)), 2)


def stats(trades: list, dates: list) -> dict:
    ts = [t for t in trades if t["date"] in set(dates)]
    usd = [t["usd"] for t in ts]
    daily, _ = daily_series(ts, dates)
    ns = len(dates)
    weeks, months = ns / 5.0, ns / 21.0
    net = float(np.sum(usd)) if usd else 0.0
    return {"sessions": ns, "first": dates[0] if dates else None, "last": dates[-1] if dates else None,
            "trades": len(ts), "per_week": round(len(ts) / weeks, 2) if weeks else 0.0,
            "win_pct": round(100.0 * sum(1 for u in usd if u > 0) / len(usd), 1) if usd else None,
            "pf": pf(usd), "net": round(net, 2), "per_month": round(net / months, 2) if months else 0.0,
            "max_dd": max_dd(daily), "avg_trade": round(net / len(usd), 2) if usd else None, "sharpe": sharpe(daily),
            "targets": sum(1 for t in ts if t["kind"] == "TARGET"), "stops": sum(1 for t in ts if t["kind"] == "STOP")}


def evals(trades: list, dates: list) -> dict:
    daily, lows = daily_series(trades, dates)
    days = [{"date": d, "pnl": p, "low_intraday": lo} for d, p, lo in zip(dates, daily, lows)]
    out = {}
    for k, plan in (("50K", PLAN_50K), ("25K", PLAN_25K)):
        if not days:
            out[k] = None
            continue
        r = AN.rolling_evals(days, plan)
        passes = [x["days"] for x in r["runs"] if x["result"] == "PASS"]
        n = len(r["runs"])
        pr = len(passes) / n if n else 0.0
        out[k] = {"starts": n, "pass_pct": round(100 * pr, 1), "fail_pct": round(100 * r["fail"] / n, 1) if n else None,
                  "open_pct": round(100 * r["open"] / n, 1) if n else None,
                  "median_sessions_to_pass": float(np.median(passes)) if passes else None,
                  "cost_per_pass": round(PRICES[k] / pr, 2) if pr else None}
    return out


def placebo_p(trades: list, flips: list, dates: set, runs: int = PLACEBO_RUNS, seed: int = 11) -> dict:
    """Random direction flips (same times, stop / target distances): p = share of runs with net >= the real net."""
    idx = [k for k, t in enumerate(trades) if t["date"] in dates]
    if not idx:
        return {"p": 1.0, "n": 0, "real": 0.0}
    a = np.array([trades[k]["usd"] for k in idx])
    b = np.array([flips[k]["usd"] for k in idx])
    real = float(a.sum())
    rng = np.random.default_rng(seed)
    m = rng.random((runs, len(idx))) < 0.5
    nets = np.where(m, a, b).sum(axis=1)
    p = (1 + int((nets >= real).sum())) / (runs + 1)
    return {"p": round(p, 4), "n": len(idx), "real": round(real, 2), "placebo_median": round(float(np.median(nets)), 2)}


def holm(ps: list) -> list:
    """Holm step-down adjusted p-values (same order as ps)."""
    m = len(ps)
    order = sorted(range(m), key=lambda k: ps[k])
    adj, run = [1.0] * m, 0.0
    for r, k in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[k]))
        adj[k] = round(run, 4)
    return adj


def portfolio(trades: list, books: dict | None, ctx_dates: list) -> dict:
    """Correlation of daily $ with LIT / ATLAS / BLITZ and whether LIT+ATLAS+spec beats LIT+ATLAS (Sharpe and net / max DD)."""
    if not books:
        return {"available": False, "note": "no research/factory/_books.json (run python tools/factory/books.py)"}
    sess = set(books["sessions"])
    out = {"available": True, "books_through": books["sessions"][-1], "risk_usd_books": books["risk_usd"], "splits": {}}
    for sp in ("PICK", "CHECK", "REF"):
        dates = [d for d in ctx_dates if in_split(d, sp) and d in sess]
        if len(dates) < 20:
            continue
        me, _ = daily_series(trades, dates)
        me = np.array(me)
        row = {"sessions": len(dates)}
        for b in ("LIT", "ATLAS", "BLITZ"):
            x = np.array([books["daily"][b].get(d, 0.0) for d in dates])
            row[f"corr_{b}"] = round(float(np.corrcoef(me, x)[0, 1]), 3) if me.std() > 0 and x.std() > 0 else None
        base = np.array([books["daily"]["LIT"].get(d, 0.0) + books["daily"]["ATLAS"].get(d, 0.0) for d in dates])
        both = base + me
        row["corr_LIT_ATLAS"] = round(float(np.corrcoef(me, base)[0, 1]), 3) if me.std() > 0 and base.std() > 0 else None
        row["sharpe_base"], row["sharpe_with"] = sharpe(base), sharpe(both)
        rb = float(base.sum()) / abs(max_dd(base)) if max_dd(base) else None
        rw = float(both.sum()) / abs(max_dd(both)) if max_dd(both) else None
        row["net_over_dd_base"] = None if rb is None else round(rb, 2)
        row["net_over_dd_with"] = None if rw is None else round(rw, 2)
        row["adds"] = bool(row["sharpe_with"] is not None and row["sharpe_base"] is not None
                           and row["sharpe_with"] > row["sharpe_base"] and (rb is None or (rw is not None and rw >= rb)))
        out["splits"][sp] = row
    hold = [out["splits"][s]["adds"] for s in ("CHECK", "REF") if s in out["splits"]]
    out["adds"] = bool(hold) and all(hold)
    return out


# ----------------------------------------------------------------------------------------------------- verdict
def verdict(card: dict, holm_p: float | None) -> tuple:
    S = card["splits"]
    P, Ck, R = S["PICK"], S["CHECK"], S.get("REF")
    why = []
    if card["counts"]["lookahead"]:
        return "NO", [f"look-ahead: {card['counts']['lookahead']} signals change when later bars are cut off"]
    ok = lambda s, f: s and s["trades"] >= 5 and s["net"] > 0 and (s["pf"] or 0) >= f  # noqa: E731
    pick_ok, check_ok = ok(P, 1.2), ok(Ck, 1.1)
    core = ok(P, 1.1) and ok(Ck, 1.1)
    has_ref = bool(R and R["sessions"] >= 100)
    ref_ok = (not has_ref) or ok(R, 1.05)
    tpw_ok = 1.5 <= (Ck["per_week"] or 0) <= 5
    p = holm_p if holm_p is not None else card["placebo"]["p"]
    p_ok = p < 0.05
    adds = card["portfolio"].get("adds") if card["portfolio"].get("available") else None
    if not pick_ok:
        why.append(f"PICK Jan-Jun not good enough (net ${P['net']:,.0f}, PF {P['pf']})")
    if not check_ok:
        why.append(f"CHECK Jul-Nov fails (net ${Ck['net']:,.0f}, PF {Ck['pf']})")
    if not ref_ok:
        why.append(f"2021-25 fails (net ${R['net']:,.0f}, PF {R['pf']})")
    if not tpw_ok:
        why.append(f"{Ck['per_week']} trades/week on CHECK (want 1.5-5, owner 2-4)")
    if not p_ok:
        why.append(f"placebo p {p} (Holm) not < 0.05")
    if adds is False:
        why.append("does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs)")
    if adds is None:
        why.append("portfolio check not run (no books cache)")
    if pick_ok and check_ok and ref_ok and tpw_ok and p_ok and adds:
        return "PASS", ["every gate passed: owner yes/no card (live money is his call)"]
    if core:
        return "WATCH", why
    return "NO", why
