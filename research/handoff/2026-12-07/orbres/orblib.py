"""ORB research engine (paper only). NQ 5m futures bars, RTH 09:30-15:55 ET. See DESIGN.md (pre-registered).
One trade a day, $500 risk sizing (and 1 MNQ), $2.90 RT + 1 tick slippage per side (stress +1 tick per side)."""
from __future__ import annotations

import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DATA = os.path.join(ROOT, "data")
TICK, PV, COMM, RISK_USD, QMAX = 0.25, 2.0, 2.90, 500.0, 50
SPANS = {"pick": ("2026-01-01", "2026-06-30"), "julnov": ("2026-07-01", "2026-11-30"), "h2125": ("2021-10-01", "2025-12-31")}


def _days(sym):
    df = pd.read_csv(os.path.join(DATA, f"{sym}_5m.csv"))
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    df["date"] = et.dt.strftime("%Y-%m-%d")
    df["mod"] = et.dt.hour * 60 + et.dt.minute
    r = df[(df["mod"] >= 570) & (df["mod"] <= 950)]
    out = {}
    for d, g in r.groupby("date", sort=True):
        if len(g) < 70 or g["mod"].iloc[0] != 570:
            continue                                              # half days / holes skipped
        out[d] = {k: g[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume")} | \
                 {"mod": g["mod"].to_numpy(int), "t": g["time"].to_numpy(np.int64)}
    return out


def load():
    D = _days("NQ")
    E = _days("ES")
    vix = pd.read_csv(os.path.join(DATA, "VIX_1d.csv")).set_index("date")["close"]
    days = sorted(D)
    ctx = {}
    closes, orvol = [], {L: [] for L in (5, 15, 30)}
    for k, d in enumerate(days):
        b = D[d]
        c = {"prev_close": closes[-1] if closes else np.nan,
             "sma20": float(np.mean(closes[-20:])) if len(closes) >= 20 else np.nan,
             "vix": float(vix[vix.index < d].iloc[-1]) if (vix.index < d).any() else np.nan}
        for L in (5, 15, 30):
            n = L // 5
            v = b["volume"][:n].sum()
            h = orvol[L][-20:]
            c[f"rvol{L}"] = v / np.mean(h) if len(h) >= 20 else np.nan
            orvol[L].append(v)
        n6 = 6
        c["or30w"] = b["high"][:n6].max() - b["low"][:n6].min()
        ctx[d] = c
        closes.append(b["close"][-1])
    return D, E, ctx, days


def or_box(b, L):
    n = L // 5
    return b["high"][:n].max(), b["low"][:n].min(), n


def signal(b, L, entry, W):
    """-> (side, i_entry, entry_ref_price, fill_kind, i_break) or None. fill_kind: 'stop' | 'mkt' | 'lim'."""
    hi, lo, n = or_box(b, L)
    H, Lo, C, O, M = b["high"], b["low"], b["close"], b["open"], b["mod"]
    wm = W
    for i in range(n, len(H)):
        if M[i] >= wm:
            return None
        if entry == "E1":
            up, dn = H[i] >= hi + TICK, Lo[i] <= lo - TICK
            if up and dn:
                return None
            if up:
                return 1, i, max(O[i], hi + TICK), "stop", i
            if dn:
                return -1, i, min(O[i], lo - TICK), "stop", i
        else:
            s = 1 if C[i] > hi else (-1 if C[i] < lo else 0)
            if s == 0:
                continue
            if i + 1 >= len(H) or M[i + 1] >= wm:
                return None
            if entry == "E2":
                return s, i + 1, O[i + 1], "mkt", i
            edge = hi if s == 1 else lo
            for j in range(i + 1, len(H)):
                if M[j] >= wm:
                    return None
                if (s == 1 and Lo[j] <= edge) or (s == -1 and H[j] >= edge):
                    px = min(edge, O[j]) if s == 1 else max(edge, O[j])
                    return s, j, px, "lim", i
            return None
    return None


def walk(b, side, i, ref, kind, stop, tgt, trail, slip=1):
    """Walk 5m bars from entry bar i. Returns (pts per micro incl. slippage, exit reason, i_exit)."""
    H, Lo, O, C = b["high"], b["low"], b["open"], b["close"]
    s = side
    fill = ref + s * slip * TICK
    sp = stop
    last = len(H) - 1
    for k in range(i, len(H)):
        hk, lk = (H[k], Lo[k]) if s == 1 else (-Lo[k], -H[k])
        spn, tpn = s * sp, (s * tgt if not np.isnan(tgt) else np.inf)
        if lk <= spn:
            if k == i and kind == "mkt":
                px = sp
            elif k == i:
                px = sp                                     # stop/limit entry bar: conservative, stopped
            else:
                px = sp if s * O[k] > spn else O[k]
            return (px - s * slip * TICK - fill) * s, "STOP", k
        if hk >= tpn and not (k == i and kind in ("stop", "lim")):
            px = tgt if k == i or s * O[k] < tpn else O[k]
            return (px - s * slip * TICK - fill) * s, "TARGET", k
        if k == last:
            return (C[k] - s * slip * TICK - fill) * s, "EOD", k
        if trail and k >= 2:
            if s == 1:
                sp = max(sp, Lo[k - 2:k + 1].min() - TICK)
            else:
                sp = min(sp, H[k - 2:k + 1].max() + TICK)
    return None


def trade(b, L, entry, W, stop_rule, tgt_rule, side_override=None, slip=1):
    sg = signal(b, L, entry, W)
    if sg is None:
        return None
    side, i, ref, kind, ib = sg
    hi, lo, n = or_box(b, L)
    wid = hi - lo
    s0 = side
    if stop_rule == "opp":
        sp = (lo - TICK) if s0 == 1 else (hi + TICK)
    elif stop_rule == "mid":
        sp = (hi + lo) / 2 - s0 * TICK
    else:                                                    # breakout-bar extreme
        sp = (b["low"][ib] - TICK) if s0 == 1 else (b["high"][ib] + TICK)
    s = side_override if side_override is not None else s0
    if s != s0:                                              # placebo: same stop distance, mirrored
        sp = ref - s * abs(ref - sp)
    risk = (ref - sp) * s
    if risk <= TICK:
        return None
    trail = tgt_rule == "TRAIL"
    if tgt_rule in ("HOLD", "TRAIL"):
        tp = np.nan
    elif tgt_rule.endswith("R"):
        tp = ref + s * float(tgt_rule[:-1]) * risk
    else:                                                    # "1W" / "2W": OR width multiples
        tp = ref + s * float(tgt_rule[:-1]) * wid
    w = walk(b, s, i, ref, kind, sp, tp, trail, slip)
    if w is None:
        return None
    pts, why, kx = w
    q = int(min(QMAX, math.floor(RISK_USD / (risk * PV))))
    return {"side": s, "i": i, "mod": int(b["mod"][i]), "t": int(b["t"][i]), "risk": risk, "pts": pts, "why": why,
            "q": q, "usd1": pts * PV - COMM, "usd500": (pts * PV - COMM) * q if q > 0 else 0.0, "R": pts / risk}


def es_agrees(E, d, L, side, t_entry):
    b = E.get(d)
    if b is None:
        return None
    hi, lo, n = or_box(b, L)
    for i in range(n, len(b["high"])):
        if b["t"][i] + 300 > t_entry:                        # only ES bars completed before the NQ entry bar
            break
        if side == 1 and b["high"][i] >= hi + TICK:
            return True
        if side == -1 and b["low"][i] <= lo - TICK:
            return True
    return False


def confirm_ok(name, D, E, ctx, d, L, tr):
    c, b, s = ctx[d], D[d], tr["side"]
    if name == "C1":
        r = es_agrees(E, d, L, s, tr["t"])
        return r                                             # None = no ES data that day
    if name == "C2":
        return bool(c[f"rvol{L}"] >= 1.5) if not np.isnan(c[f"rvol{L}"]) else False
    if name == "C3":
        return bool((b["open"][0] - c["prev_close"]) * s > 0) if not np.isnan(c["prev_close"]) else False
    if name == "C4":
        return bool((c["prev_close"] - c["sma20"]) * s > 0) if not np.isnan(c["sma20"]) else False
    if name == "C5":
        return bool(15 <= c["vix"] <= 30) if not np.isnan(c["vix"]) else False
    raise KeyError(name)


def run(D, E, ctx, days, cfg, conf=None, slip=1, side_fn=None):
    L, entry, W, st, tg = cfg
    out = []
    for d in days:
        so = side_fn(d) if side_fn else None
        tr = trade(D[d], L, entry, W, st, tg, side_override=None, slip=slip)
        if tr is None:
            continue
        if conf:
            ok = confirm_ok(conf, D, E, ctx, d, L, tr)
            if ok is False:
                continue
            if ok is None and conf == "C1":
                tr["no_es"] = True
        if so is not None:
            tr = trade(D[d], L, entry, W, st, tg, side_override=tr["side"] * so, slip=slip)
            if tr is None:
                continue
        tr["day"] = d
        out.append(tr)
    return out


def span_stats(trs, days, a, b, col="usd500"):
    S = [d for d in days if a <= d <= b]
    T = [t for t in trs if a <= t["day"] <= b]
    p = np.array([t[col] for t in T]) if T else np.zeros(0)
    byd = {}
    for t in T:
        byd[t["day"]] = byd.get(t["day"], 0.0) + t[col]
    eq = np.cumsum([byd.get(d, 0.0) for d in S]) if S else np.zeros(1)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
    gl = -p[p < 0].sum()
    wk = max(len(S) / 5, 1e-9)
    return {"trades": len(T), "tpw": round(len(T) / wk, 2), "win": round(100 * float((p > 0).mean()), 1) if len(p) else None,
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl > 0 else None, "net": round(float(p.sum())),
            "per_month": round(float(p.sum()) / max(len(S) / 21, 1e-9)), "max_dd": round(dd)}


def full_stats(trs, days, col="usd500"):
    o = {k: span_stats(trs, days, a, b, col) for k, (a, b) in SPANS.items()}
    o["years"] = {y: span_stats(trs, days, f"{y}-01-01" if y != "2021" else "2021-10-01", f"{y}-12-31", col)["net"]
                  for y in ("2021", "2022", "2023", "2024", "2025", "2026")}
    return o


def daily(trs, days, col="usd500"):
    byd = {}
    for t in trs:
        byd[t["day"]] = byd.get(t["day"], 0.0) + t[col]
    return np.array([byd.get(d, 0.0) for d in days])
