"""x-blind shared pieces: bars -> sessions -> anonymous units, and the one fill simulator used for reader, random and ORB."""
from __future__ import annotations
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FIRST, LAST = "2021-10-18", "2026-10-16"
CUT = 600                       # 10:00 ET; bars opening before this are visible
FLAT = 955                      # last bar opens 15:55, trade closed at its close
COST_USD, USD_PT = 2.90, 2.0    # 1 MNQ round trip incl. 1 tick slippage each side
SMIN, SMAX, RRMIN = 50.0, 1000.0, 0.5   # stop distance in units (1000 = one average day), least target in R


def load():
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    t = pd.to_datetime(d["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    d["mod"] = t.dt.hour * 60 + t.dt.minute
    day = t.dt.tz_localize(None).dt.normalize()
    d["sess"] = (day + pd.to_timedelta((d["mod"] >= 1080).astype(int), unit="D")).dt.strftime("%Y-%m-%d")
    d = d[(d["mod"] < 1020) | (d["mod"] >= 1080)]
    return {s: g.reset_index(drop=True) for s, g in d.groupby("sess", sort=True)}


def rth(g):
    return g[(g["mod"] >= 570) & (g["mod"] < 960)]


def table(S):
    """One row per session with an RTH: bar count, range, ADR of the 20 sessions BEFORE it."""
    r = []
    for s, g in S.items():
        x = rth(g)
        if len(x) >= 30:
            r.append((s, len(x), len(g), x["high"].max() - x["low"].min()))
    T = pd.DataFrame(r, columns=["sess", "n", "nall", "rng"])
    T["adr"] = T["rng"].rolling(20, min_periods=20).mean().shift(1)
    return T


def eligible(T):
    ok = []
    for i in range(3, len(T)):
        w = T.iloc[i - 3:i + 1]
        if T.sess[i] < FIRST or T.sess[i] > LAST or not np.isfinite(T.adr[i]):
            continue
        if T.n[i] == 78 and (w.n >= 75).all() and (w.nall >= 250).all():
            ok.append(i)
    return ok


def units(g, k):
    """Real bars -> anonymous units (mirrored days swap high and low)."""
    f = lambda p: k["base"] + k["m"] * (p - k["ref"]) * 1000.0 / k["adr"]
    o, c = f(g["open"]), f(g["close"])
    a, b = f(g["high"]), f(g["low"])
    return pd.DataFrame(dict(mod=g["mod"], open=o, high=np.maximum(a, b), low=np.minimum(a, b), close=c, volume=g["volume"]))


def after(g, k):
    """Bars from 10:00 to 15:55 in units as arrays."""
    x = units(g[(g["mod"] >= CUT) & (g["mod"] <= FLAT)], k)
    return x[["open", "high", "low", "close"]].to_numpy(float)


def valid(p, last):
    if p["side"] not in ("long", "short") or p["type"] not in ("market", "limit", "stop"):
        return False
    s = 1 if p["side"] == "long" else -1
    e = last if p["type"] == "market" else p["entry"]
    if not all(isinstance(v, (int, float)) and np.isfinite(v) for v in (e, p["stop"], p["target"])):
        return False
    r = s * (e - p["stop"])
    if not (SMIN <= r <= SMAX) or s * (p["target"] - e) < RRMIN * r:
        return False
    if p["type"] == "limit" and s * (last - e) < 0:
        return False
    if p["type"] == "stop" and s * (e - last) < 0:
        return False
    return True


def sim(B, side, typ, entry, stop, target, tick, adr):
    """One trade on 5m bars in units. Conservative: same bar stop + target = stop; limits need 1 tick through;
    a gap through the stop fills at the bar open; a limit's own fill bar cannot pay the target.
    Orders live until 15:00. Returns None (no fill) or dict(R, usd, gross_pts, exit)."""
    s = side
    pt = adr / 1000.0
    inpos, e = False, None
    for i in range(len(B)):
        o, h, l, c = B[i]
        hi, lo = (h, l) if s > 0 else (-l, -h)       # favourable-side view
        O, E, SL, TP = s * o, s * entry, s * stop, s * target
        can_tp = True
        if not inpos:
            if typ == "market":
                e = o
                if s * (e - stop) <= 0 or s * (target - e) <= 0:
                    return None
            else:
                if i >= 60:                           # 15:00
                    return None
                if typ == "limit":
                    if O <= E:
                        e = o
                    elif lo <= E - tick:
                        e, can_tp = entry, False
                    else:
                        continue
                else:
                    if O >= E:
                        e = o
                    elif hi >= E:
                        e = entry
                    else:
                        continue
                if s * (e - stop) <= 0 or s * (target - e) <= 0:
                    return None
            inpos = True
            risk = s * (e - stop)
            opened_here = True
        else:
            opened_here = False
        x = why = None
        if lo <= SL:
            x = s * (O if (O < SL and not opened_here) else SL); why = "stop"
        elif can_tp and hi >= TP + tick:
            x = target; why = "target"
        elif i == len(B) - 1:
            x = c; why = "close"
        if x is not None:
            g = s * (x - e) * pt
            usd = g * USD_PT - COST_USD
            return dict(R=usd / (risk * pt * USD_PT), usd=usd, pts=g, risk_pts=risk * pt, why=why, bar=i)
    return None


def orb(B, orh, orl, tick, adr):
    """09:30-10:00 range: first side traded through after 10:00 (before 15:00), stop at the other end, target 2R, flat 15:55."""
    for i in range(min(60, len(B))):
        o, h, l, c = B[i]
        up, dn = h >= orh, l <= orl
        if up or dn:
            s = (1 if o - orl >= orh - o else -1) if (up and dn) else (1 if up else -1)
            e = orh if s > 0 else orl
            st = orl if s > 0 else orh
            return sim(B[i:], s, "stop", e, st, e + 2 * s * (orh - orl), tick, adr)
    return None
