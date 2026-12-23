"""d-native signal builders: one function per PREREG row. Each returns (native_specs, template_specs) for the SAME triggers.
nb = None | "down" | "up" picks the native neighbour (PREREG column 'neighbours'); template neighbours change only the target.
Research only. PREREG.md commit 3e9e3aa4.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from engine import H, ROOT, TICK, arrays

_CTX = {}


def ctx(sym):
    if sym in _CTX:
        return _CTX[sym]
    b = H.load_bars(sym, "5m")
    A = arrays(sym)
    n = len(b)
    close = b["close"]
    e9 = close.ewm(span=9, adjust=False).mean().to_numpy()
    e20 = close.ewm(span=20, adjust=False).mean().to_numpy()
    rth = b["rth"].to_numpy()
    mod = A["MOD"]
    pos = np.arange(n)
    days = {}
    dayv = b["day"].to_numpy()
    rp = pos[rth]
    rd = dayv[rth]
    cut = np.r_[0, np.flatnonzero(rd[1:] != rd[:-1]) + 1, len(rp)]
    for a, z in zip(cut[:-1], cut[1:]):
        days[pd.Timestamp(rd[a])] = rp[a:z]
    on = (~rth) & ((mod >= 18 * 60) | (mod < 570))
    onp = pos[on]
    ond = dayv[on]
    ondays = {}
    cut = np.r_[0, np.flatnonzero(ond[1:] != ond[:-1]) + 1, len(onp)]
    for a, z in zip(cut[:-1], cut[1:]):
        ondays[pd.Timestamp(ond[a])] = onp[a:z]
    O, Hh, L, C = A["O"], A["H"], A["L"], A["C"]
    V = b["volume"].to_numpy(float)
    rows = []
    vwap = np.full(n, np.nan)
    vsd = np.full(n, np.nan)
    va = {}
    for D, ix in days.items():
        o, h, l, c = O[ix[0]], Hh[ix].max(), L[ix].min(), C[ix[-1]]
        oi = ondays.get(D)
        onh, onl = (Hh[oi].max(), L[oi].min()) if oi is not None and len(oi) else (np.nan, np.nan)
        rows.append((D, o, h, l, c, onh, onl, mod[ix[0]] == 570, len(ix)))
        tp = (Hh[ix] + L[ix] + C[ix]) / 3
        v = V[ix]
        cv = np.maximum(np.cumsum(v), 1)
        vw = np.cumsum(tp * v) / cv
        var = np.maximum(np.cumsum(v * tp * tp) / cv - vw ** 2, 0)
        vwap[ix], vsd[ix] = vw, np.sqrt(var)
        # volume at price (each bar's volume spread evenly over its ticks)
        lo = int(round(l / TICK)); hi = int(round(h / TICK))
        prof = np.zeros(hi - lo + 1)
        for k in ix:
            a = int(round(L[k] / TICK)) - lo; z = int(round(Hh[k] / TICK)) - lo
            prof[a:z + 1] += V[k] / (z - a + 1)
        va[D] = (lo, prof)
    d = pd.DataFrame(rows, columns=["day", "o", "h", "l", "c", "onh", "onl", "full", "nbars"]).set_index("day")
    d["rng"] = d.h - d.l
    for k in ("h", "l", "c", "o"):
        d["pd" + k] = d[k].shift(1)
    d["adr20"] = d.rng.rolling(20).mean().shift(1)
    # Crabel stretch: 10-day mean of min(H-O, O-L), known before today
    d["stretch"] = np.minimum(d.h - d.o, d.o - d.l).rolling(10).mean().shift(1)
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    nd = set(pd.to_datetime(ev.loc[ev.impact == "high", "date"]).dt.normalize())
    d["news"] = [x in nd for x in d.index]
    d["prev"] = [None] + list(d.index[:-1])
    _CTX[sym] = dict(b=b, A=A, d=d, days=days, ondays=ondays, e9=e9, e20=e20, vwap=vwap, vsd=vsd, va=va)
    return _CTX[sym]


def value_area(va_entry, pct):
    lo, prof = va_entry
    tot = prof.sum()
    p = int(np.argmax(prof))
    a = z = p
    acc = prof[p]
    while acc < pct * tot and (a > 0 or z < len(prof) - 1):
        up = prof[z + 1] if z < len(prof) - 1 else -1
        dn = prof[a - 1] if a > 0 else -1
        if up >= dn:
            z += 1; acc += up
        else:
            a -= 1; acc += dn
    return (lo + a) * TICK, (lo + z) * TICK   # VAL, VAH


def tmpl(C, i, side, extreme, k=2.0):
    """template twin: market next open, stop 1 tick beyond the setup extreme, target k*R from the signal close, $250."""
    ref = C[i]
    stop = extreme - side * TICK
    sd = side * (ref - stop)
    if sd < TICK:
        return None
    return {"i": int(i), "side": int(side), "ent": ("mkt",), "stop_d": float(sd), "tg": [("pts", k * sd, None)]}


def iter_days(c, need=("adr20",)):
    for D, ix in c["days"].items():
        if D not in c["d"].index:
            continue
        row = c["d"].loc[D]
        if not row.full or row.nbars < 70:
            continue
        if any(not np.isfinite(row[x]) for x in need):
            continue
        yield D, ix, row


def pick(nb, main, down, up):
    return {None: main, "down": down, "up": up}[nb]


# ============================================================================================== builders
def orb_n(sym, nb=None):
    c = ctx(sym); A = c["A"]; O, Hh, L, C = A["O"], A["H"], A["L"], A["C"]
    k = pick(nb, 10.0, 7.5, 12.5)
    nat, tem = [], []
    for D, ix, row in iter_days(c):
        i = ix[0]
        if C[i] == O[i]:
            continue
        side = 1 if C[i] > O[i] else -1
        ext = L[i] if side == 1 else Hh[i]
        sd = side * (C[i] - ext)
        if sd >= TICK:
            cap = int(max(1, np.floor(100000.0 / (C[i] * A["pv"]))))
            nat.append({"i": int(i), "side": side, "ent": ("mkt",), "stop_d": float(sd), "tg": [("R", k, None)],
                        "size": ("risk", 250.0, cap)})
        t = tmpl(C, i, side, ext)
        if t:
            tem.append(t)
    return nat, tem


def orb_c(sym, nb=None):
    c = ctx(sym); A = c["A"]; O, Hh, L, C, MOD = A["O"], A["H"], A["L"], A["C"], A["MOD"]
    f = pick(nb, 1.0, 0.75, 1.25)
    nat, tem = [], []
    for D, ix, row in iter_days(c, ("adr20", "stretch")):
        st = f * row.stretch
        if st < TICK:
            continue
        op = O[ix[0]]
        up, dn = op + st, op - st
        for k in ix:
            if MOD[k] >= 690:
                break
            hu, hd = Hh[k] >= up, L[k] <= dn
            if hu and hd:
                break
            if hu or hd:
                side = 1 if hu else -1
                lvl = up if hu else dn
                opp = dn if hu else up
                i = k - 1
                eoff = side * (lvl - C[i])
                if eoff > 0:
                    nat.append({"i": int(i), "side": side, "ent": ("stop", float(eoff), 1), "stop_d": float(side * (C[i] - opp)),
                                "tg": [], "cut": 690})
                # template trigger = the crossing bar k, extreme = its opposite end
                t = tmpl(C, k, side, L[k] if side == 1 else Hh[k])
                if t:
                    tem.append(t)
                break
    return nat, tem


def ibx_signals(sym, gap=0.10):
    c = ctx(sym); A = c["A"]; O, Hh, L, C, MOD = A["O"], A["H"], A["L"], A["C"], A["MOD"]
    out = []
    for D, ix, row in iter_days(c, ("adr20", "pdc")):
        if row.news:
            continue
        ib = ix[MOD[ix] < 630]
        if len(ib) < 12:
            continue
        ibh, ibl = Hh[ib].max(), L[ib].min()
        gp = (O[ix[0]] - row.pdc) / row.adr20
        if abs(gp) < gap:
            continue
        side = 1 if gp > 0 else -1
        for k in ix[12:]:
            if MOD[k] > 900:
                break
            if (side == 1 and C[k] > ibh) or (side == -1 and C[k] < ibl):
                out.append((k, side, ibh, ibl))
                break
    return out


def ibx_n(sym, nb=None):
    C = ctx(sym)["A"]["C"]
    N = pick(nb, 30, 15, 60)
    nat, tem = [], []
    for k, side, ibh, ibl in ibx_signals(sym):
        ibm = (ibh + ibl) / 2
        sd = side * (C[k] - ibm)
        if sd < TICK:
            continue
        edge = ibh if side == 1 else ibl
        nat.append({"i": int(k), "side": side, "ent": ("mkt",), "stop_d": float(sd), "tg": [],
                    "reent": (float(side * (C[k] - edge)), N)})
        tem.append({"i": int(k), "side": side, "ent": ("mkt",), "stop_d": float(sd), "tg": [("pts", 2 * sd, None)]})
    return nat, tem


def ibx_v(sym, nb=None):
    C = ctx(sym)["A"]["C"]
    x = pick(nb, 1.0, 0.75, 1.25)
    nat, tem = [], []
    for k, side, ibh, ibl in ibx_signals(sym):
        ibm = (ibh + ibl) / 2
        sd = side * (C[k] - ibm)
        if sd < TICK:
            continue
        tgt = (ibh + x * (ibh - ibl)) if side == 1 else (ibl - x * (ibh - ibl))
        td = side * (tgt - C[k])
        if td > TICK:
            nat.append({"i": int(k), "side": side, "ent": ("mkt",), "stop_d": float(sd), "tg": [("pts", float(td), None)]})
        tem.append({"i": int(k), "side": side, "ent": ("mkt",), "stop_d": float(sd), "tg": [("pts", 2 * sd, None)]})
    return nat, tem


def od_signals(sym, thr=0.10):
    c = ctx(sym); A = c["A"]; O, Hh, L, C = A["O"], A["H"], A["L"], A["C"]
    out = []
    for D, ix, row in iter_days(c):
        adr = row.adr20
        o = O[ix[0]]
        mv = C[ix[2]] - o
        if abs(mv) < thr * adr:
            continue
        if mv > 0 and L[ix[:3]].min() >= o - 0.05 * adr:
            out.append((ix[2], 1, L[ix[:3]].min()))
        if mv < 0 and Hh[ix[:3]].max() <= o + 0.05 * adr:
            out.append((ix[2], -1, Hh[ix[:3]].max()))
    return out


def od_n(sym, nb=None):
    C = ctx(sym)["A"]["C"]
    thr = pick(nb, 0.10, 0.075, 0.125)
    nat, tem = [], []
    for i, side, ext in od_signals(sym, thr):
        t = tmpl(C, i, side, ext)
        if t:
            tem.append(t)
            nat.append({**t, "tg": []})
    return nat, tem


def od_t(sym, nb=None):
    C = ctx(sym)["A"]["C"]
    N = pick(nb, 30, 15, 60)
    nat, tem = [], []
    for i, side, ext in od_signals(sym):
        t = tmpl(C, i, side, ext)
        if t:
            tem.append(t)
            nat.append({**t, "tg": [], "trail": ("bucket", N)})
    return nat, tem


def od_g(sym, nb=None):
    c = ctx(sym); A = c["A"]; Hh, L, C, MOD = A["H"], A["L"], A["C"], A["MOD"]
    endm = pick(nb, 600, 585, 615)      # first window ends at 10:00 (09:45 / 10:15)
    nat, tem = [], []
    for D, ix, row in iter_days(c, ("adr20", "pdc")):
        w = ix[MOD[ix] < endm]
        if len(w) == 0:
            continue
        r = C[w[-1]] - row.pdc
        if r == 0:
            continue
        side = 1 if r > 0 else -1
        e = ix[MOD[ix] == 925]
        if len(e):
            qv = int(max(1, min(40, np.floor(1000.0 / (row.adr20 * A["pv"])))))
            nat.append({"i": int(e[0]), "side": side, "ent": ("mkt",), "stop_d": float(row.adr20), "tg": [],
                        "size": ("qty", qv), "cut": 940})
        # template: signal = the 10:00 bar (entry 10:05 open), stop beyond the 09:30-10:00 extreme on the wrong side
        t0 = ix[MOD[ix] == 600]
        w30 = ix[MOD[ix] < 600]
        if len(t0):
            ext = L[w30].min() if side == 1 else Hh[w30].max()
            t = tmpl(C, t0[0], side, ext)
            if t:
                tem.append(t)
    return nat, tem


def ema_n(sym, nb=None):
    c = ctx(sym); A = c["A"]; O, Hh, L, C, MOD = A["O"], A["H"], A["L"], A["C"], A["MOD"]
    e9, e20, vw = c["e9"], c["e20"], c["vwap"]
    pr = pick(nb, 1.0, 0.75, 1.25)
    nat, tem = [], []
    for D, ix, row in iter_days(c):
        adr = row.adr20
        ib = ix[MOD[ix] < 630]
        if len(ib) < 12:
            continue
        ibh, ibl = Hh[ib].max(), L[ib].min()
        done = {1: False, -1: False}
        hh = np.maximum.accumulate(Hh[ix]); ll = np.minimum.accumulate(L[ix])
        for p in range(12, len(ix)):
            i = ix[p]
            if MOD[i] < 630:
                continue
            if MOD[i] > 870:
                break
            for side in (1, -1):
                if done[side]:
                    continue
                if side == 1:
                    ok = e9[i] > e20[i] and C[i] > vw[i] and hh[p - 1] > ibh and L[i] <= e20[i] and C[i] > e20[i]
                else:
                    ok = e9[i] < e20[i] and C[i] < vw[i] and ll[p - 1] < ibl and Hh[i] >= e20[i] and C[i] < e20[i]
                if not ok:
                    continue
                done[side] = True
                ext_t = min(L[i], C[i] - 0.05 * adr) if side == 1 else max(Hh[i], C[i] + 0.05 * adr)
                t = tmpl(C, i, side, ext_t)
                if t:
                    tem.append(t)
                hi_, lo_ = Hh[i], L[i]
                eoff = side * ((hi_ + TICK if side == 1 else lo_ - TICK) - C[i])
                sd = side * (C[i] - (lo_ - TICK if side == 1 else hi_ + TICK))
                if eoff > 0 and sd >= TICK:
                    nat.append({"i": int(i), "side": side, "ent": ("stop", float(eoff), 1), "stop_d": float(sd),
                                "tg": [("R", pr, 0.5)], "be_R": pr})
    return nat, tem


def va_n(sym, nb=None):
    c = ctx(sym); A = c["A"]; O, Hh, L, C, MOD = A["O"], A["H"], A["L"], A["C"], A["MOD"]
    pct = pick(nb, 0.70, 0.60, 0.80)
    nat, tem = [], []
    for D, ix, row in iter_days(c):
        pv_ = row.prev
        if pv_ is None or pv_ not in c["va"]:
            continue
        val, vah = value_area(c["va"][pv_], pct)
        o = O[ix[0]]
        if val <= o <= vah:
            continue
        side = -1 if o > vah else 1
        m = MOD[ix]
        bucket = (m - 570) // 30
        ends = [p for p in range(len(ix)) if p == len(ix) - 1 or bucket[p + 1] != bucket[p]]
        inside = [(val <= C[ix[p]] <= vah) for p in ends]
        for q in range(1, len(ends)):
            if MOD[ix[ends[q]]] + 5 > 780:
                break
            if inside[q] and inside[q - 1]:
                a0 = ends[q - 2] + 1 if q >= 2 else 0
                seg = ix[a0:ends[q] + 1]
                i = ix[ends[q]]
                ext = Hh[seg].max() if side == -1 else L[seg].min()
                tgt = val if side == -1 else vah
                td = side * (tgt - C[i])
                t = tmpl(C, i, side, ext)
                if t and td > TICK:
                    tem.append(t)
                    nat.append({**t, "tg": [("pts", float(td), None)]})
                break
    return nat, tem


def vw_n(sym, nb=None):
    c = ctx(sym); A = c["A"]; Hh, L, C, MOD = A["H"], A["L"], A["C"], A["MOD"]
    vw, sd_ = c["vwap"], c["vsd"]
    band = pick(nb, 2.0, 1.5, 2.5)
    nat, tem = [], []
    for D, ix, row in iter_days(c):
        done = {1: False, -1: False}
        for i in ix:
            if MOD[i] < 600:
                continue
            if MOD[i] > 900:
                break
            s = sd_[i]
            if not np.isfinite(s) or s <= 0:
                continue
            for side in (1, -1):
                if done[side]:
                    continue
                if (side == -1 and C[i] > vw[i] + band * s) or (side == 1 and C[i] < vw[i] - band * s):
                    done[side] = True
                    stop = vw[i] - side * (band + 1) * s
                    sdist = side * (C[i] - stop)
                    td = side * (vw[i] - C[i])
                    t = tmpl(C, i, side, L[i] if side == 1 else Hh[i])
                    if t:
                        tem.append(t)
                    if sdist >= TICK and td > TICK:
                        nat.append({"i": int(i), "side": side, "ent": ("mkt",), "stop_d": float(sdist), "tg": [("pts", float(td), None)]})
    return nat, tem


def oops_signals(sym):
    c = ctx(sym); A = c["A"]; O, Hh, L, C, MOD = A["O"], A["H"], A["L"], A["C"], A["MOD"]
    out = []
    for D, ix, row in iter_days(c, ("adr20", "pdh", "pdl")):
        o = O[ix[0]]
        if o < row.pdl:
            side, lvl = 1, row.pdl
        elif o > row.pdh:
            side, lvl = -1, row.pdh
        else:
            continue
        for p, k in enumerate(ix):
            if MOD[k] >= 930:
                break
            if (side == 1 and Hh[k] >= lvl) or (side == -1 and L[k] <= lvl):
                prev = ix[:p]
                ext = min(L[prev].min(), O[k]) if (side == 1 and p) else (O[k] if p == 0 else max(Hh[prev].max(), O[k]))
                out.append((k, side, lvl, ext))
                break
    return out


def _oops(sym, hold, ticks):
    C = ctx(sym)["A"]["C"]
    nat, tem = [], []
    for k, side, lvl, ext in oops_signals(sym):
        i = k - 1
        eoff = side * (lvl - C[i])
        stop = ext - side * ticks * TICK
        sd = side * (C[i] - stop)
        if eoff > 0 and sd >= TICK:
            nat.append({"i": int(i), "side": side, "ent": ("stop", float(eoff), 1), "stop_d": float(sd), "tg": [], "hold": hold})
        t = tmpl(C, k, side, ext)
        if t:
            tem.append(t)
    return nat, tem


def gap_on(sym, nb=None):
    return _oops(sym, ("oops", pick(nb, 5, 3, 7)), 1)


def gap_oi(sym, nb=None):
    return _oops(sym, ("eod",), pick(nb, 1, 4, 8))


def gap_f(sym, nb=None):
    c = ctx(sym); A = c["A"]; O, Hh, L, C, MOD = A["O"], A["H"], A["L"], A["C"], A["MOD"]
    mx = pick(nb, 0.0075, 0.005, 0.010)
    nat, tem = [], []
    for D, ix, row in iter_days(c, ("adr20", "pdc", "onh", "onl")):
        o = O[ix[0]]
        g = o - row.pdc
        if not (abs(g) > 4 * TICK and abs(g) < mx * row.pdc):
            continue
        i = ix[0] - 1
        if MOD[i] != 565:
            continue
        side = -1 if g > 0 else 1
        sd = abs(g) + side * (C[i] - o) * 0   # 1:1 against the trade, measured from the open
        stop = o - side * abs(g)
        sdist = side * (C[i] - stop)
        td = side * (row.pdc - C[i])
        if sdist >= TICK and td > TICK:
            nat.append({"i": int(i), "side": side, "ent": ("mkt",), "stop_d": float(sdist), "tg": [("pts", float(td), None)]})
        ext = row.onh if side == -1 else row.onl
        t = tmpl(C, i, side, ext)
        if t:
            tem.append(t)
    return nat, tem


def sw_n(sym, nb=None):
    c = ctx(sym); A = c["A"]; O, Hh, L, C, MOD = A["O"], A["H"], A["L"], A["C"], A["MOD"]
    W = pick(nb, 6, 4, 8)
    nat, tem = [], []
    for D, ix, row in iter_days(c, ("adr20", "pdh", "pdl", "onh", "onl")):
        if row.news:
            continue
        ro = O[ix[0]]
        hh = np.maximum.accumulate(Hh[ix]); ll = np.minimum.accumulate(L[ix])
        done = {1: False, -1: False}
        for p in range(4, len(ix)):
            i = ix[p]
            if MOD[i] > 660:
                break
            for side, levels in ((-1, (row.pdh, row.onh)), (1, (row.pdl, row.onl))):
                if done[side]:
                    continue
                for Lv in levels:
                    if side == -1:
                        hit = ro < Lv and hh[p - 1] < Lv and Hh[i] >= Lv + TICK and C[i] < Lv
                    else:
                        hit = ro > Lv and ll[p - 1] > Lv and L[i] <= Lv - TICK and C[i] > Lv
                    if not hit:
                        continue
                    done[side] = True
                    t = tmpl(C, i, side, Hh[i] if side == -1 else L[i])
                    if t:
                        tem.append(t)
                    # displacement + FVG within W bars
                    brk = Hh[ix[p - 3:p]].max() if side == 1 else L[ix[p - 3:p]].min()
                    for q in range(p + 1, min(p + 1 + W, len(ix))):
                        k = ix[q]
                        if MOD[k] >= 930:
                            break
                        disp = (C[k] > brk and L[k] > Hh[k - 2]) if side == 1 else (C[k] < brk and Hh[k] < L[k - 2])
                        if not disp:
                            continue
                        P = L[k] if side == 1 else Hh[k]
                        ext = L[ix[p:q + 1]].min() if side == 1 else Hh[ix[p:q + 1]].max()
                        stop = ext - side * TICK
                        risk = side * (P - stop)
                        if risk < TICK:
                            break
                        pools = [x for x in ((row.pdh, row.onh) if side == 1 else (row.pdl, row.onl)) if side * (x - P) >= risk]
                        if not pools:
                            break
                        draw = min(pools) if side == 1 else max(pools)
                        eoff = side * (P - C[k])
                        nat.append({"i": int(k), "side": side, "ent": ("limit", float(eoff), W), "stop_d": float(side * (C[k] - stop)),
                                    "tg": [("pts", float(side * ((P + draw) / 2 - C[k])), 0.5), ("pts", float(side * (draw - C[k])), None)],
                                    "be_R": float(abs((draw - P) / 2) / risk)})
                        break
                    break
    return nat, tem


def r_82(sym, nb=None):
    c = ctx(sym); A = c["A"]; O, Hh, L, C, MOD = A["O"], A["H"], A["L"], A["C"], A["MOD"]
    pt = pick(nb, 5, 3, 10)
    d = c["d"]
    nat, tem = [], []
    for D, ix, row in iter_days(c, ("adr20", "pdh", "pdl", "pdo", "pdc")):
        rg = row.pdh - row.pdl
        if rg <= 0:
            continue
        fo, fc = (row.pdo - row.pdl) / rg, (row.pdc - row.pdl) / rg
        if fo >= 0.8 and fc <= 0.2:
            side, lvl = 1, row.pdl
        elif fo <= 0.2 and fc >= 0.8:
            side, lvl = -1, row.pdh
        else:
            continue
        probe = None
        for p, k in enumerate(ix):
            if MOD[k] >= 840:
                break
            if (side == 1 and L[k] <= lvl - pt * TICK) or (side == -1 and Hh[k] >= lvl + pt * TICK):
                probe = p
                break
        if probe is None:
            continue
        for p in range(probe + 1, len(ix)):
            k = ix[p]
            if MOD[k] >= 870:
                break
            if (side == 1 and Hh[k] >= lvl) or (side == -1 and L[k] <= lvl):
                prev = ix[:p]
                ext = L[prev].min() if side == 1 else Hh[prev].max()
                i = k - 1
                stop = ext - side * TICK
                sd = side * (C[i] - stop)
                eoff = side * (lvl - C[i])
                if sd >= TICK:
                    ent = ("stop", float(eoff), 1) if eoff > 0 else ("mkt",)
                    nat.append({"i": int(i), "side": side, "ent": ent, "stop_d": float(sd), "tg": [], "be_R": 1.0})
                t = tmpl(C, k, side, min(ext, L[k]) if side == 1 else max(ext, Hh[k]))
                if t:
                    tem.append(t)
                break
    return nat, tem


def _wilder(x, n):
    out = np.full(len(x), np.nan)
    if len(x) <= n:
        return out
    out[n] = np.nansum(x[1:n + 1])
    for k in range(n + 1, len(x)):
        out[k] = out[k - 1] - out[k - 1] / n + x[k]
    return out


def r_hg(sym, nb=None):
    c = ctx(sym); A = c["A"]; Hh, L, C, MOD = A["H"], A["L"], A["C"], A["MOD"]
    thr = pick(nb, 30.0, 25.0, 35.0)
    idx = np.concatenate([ix for D, ix, row in iter_days(c)])
    h, l, cl = Hh[idx], L[idx], C[idx]
    tr = np.r_[np.nan, np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - cl[:-1]), np.abs(l[1:] - cl[:-1])])]
    up, dn = np.r_[np.nan, h[1:] - h[:-1]], np.r_[np.nan, l[:-1] - l[1:]]
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    atr, sp, sm = _wilder(tr, 14), _wilder(pdm, 14), _wilder(mdm, 14)
    pdi, mdi = 100 * sp / atr, 100 * sm / atr
    dx = 100 * np.abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9)
    adx = pd.Series(dx).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    e = pd.Series(cl).ewm(span=20, adjust=False).mean().to_numpy()
    days = A["DAY"][idx]
    nat, tem = [], []
    done = set()
    for t in range(25, len(idx) - 1):
        g = idx[t]
        if MOD[g] < 600 or MOD[g] > 900:
            continue
        if not (adx[t - 1] > thr and adx[t - 1] > adx[t - 2]):
            continue
        if pdi[t - 1] > mdi[t - 1] and l[t] <= e[t]:
            side = 1
        elif mdi[t - 1] > pdi[t - 1] and h[t] >= e[t]:
            side = -1
        else:
            continue
        key = (days[t], side)
        if key in done:
            continue
        if side == 1:
            P, ext, tgt = h[t] + TICK, l[t - 4:t + 1].min(), h[t - 20:t].max()
        else:
            P, ext, tgt = l[t] - TICK, h[t - 4:t + 1].max(), l[t - 20:t].min()
        if side * (tgt - P) <= TICK:
            continue
        done.add(key)
        stop = ext - side * TICK
        nat.append({"i": int(g), "side": side, "ent": ("stop", float(side * (P - cl[t])), 1), "stop_d": float(side * (cl[t] - stop)),
                    "tg": [("pts", float(side * (tgt - cl[t])), None)]})
        tt = tmpl(C, g, side, ext)
        if tt:
            tem.append(tt)
    return nat, tem


def on_i(sym, nb=None):
    c = ctx(sym); A = c["A"]; O, C, MOD = A["O"], A["C"], A["MOD"]
    fr = pick(nb, 0.20, 0.15, 0.25)
    nat, tem = [], []
    for D, ix, row in iter_days(c, ("adr20", "pdc", "onh", "onl")):
        rg = row.onh - row.onl
        if rg <= 0:
            continue
        o = O[ix[0]]
        x = (o - row.onl) / rg
        if x >= 1 - fr and o > row.pdc:
            side, ext = -1, row.onh
        elif x <= fr and o < row.pdc:
            side, ext = 1, row.onl
        else:
            continue
        i = ix[0] - 1
        if MOD[i] != 565:
            continue
        mid = (row.onh + row.onl) / 2
        stop = ext - side * 0.5 * abs(ext - mid)
        sd = side * (C[i] - stop)
        td = side * (mid - C[i])
        if sd >= TICK and td > TICK:
            nat.append({"i": int(i), "side": side, "ent": ("mkt",), "stop_d": float(sd), "tg": [("pts", float(td), None)], "tstop": 630})
        t = tmpl(C, i, side, ext)
        if t:
            tem.append(t)
    return nat, tem


def on_f(sym, nb=None):
    c = ctx(sym); A = c["A"]; Hh, L, C, MOD = A["H"], A["L"], A["C"], A["MOD"]
    W = pick(nb, 6, 4, 8)
    nat, tem = [], []
    for D, ix, row in iter_days(c, ("adr20", "onh", "onl")):
        for side, Lv, opp in ((-1, row.onh, row.onl), (1, row.onl, row.onh)):
            for p in range(1, len(ix)):
                i = ix[p]
                if MOD[i] > 720:
                    break
                beyond = (C[i] > Lv) if side == -1 else (C[i] < Lv)
                if beyond:
                    for q in range(p + 1, min(p + 1 + W, len(ix))):
                        k = ix[q]
                        back = (C[k] < Lv) if side == -1 else (C[k] > Lv)
                        if back:
                            seg = ix[p:q + 1]
                            ext = Hh[seg].max() if side == -1 else L[seg].min()
                            t = tmpl(C, k, side, ext)
                            td = side * (opp - C[k])
                            if t:
                                tem.append(t)
                                if td > TICK:
                                    nat.append({**t, "tg": [("pts", float(td), None)]})
                            break
                    break
    return nat, tem


VERSIONS = [
    ("ORB-N", "orb", "Zarattini & Aziz 5-min ORB (10R, 4x leverage cap)", orb_n),
    ("ORB-C", "orb", "Crabel stretch ORB, MOC exit", orb_c),
    ("IBX-N", "ib_break", "IB break with the gap, Dalton hold + 30m re-entry exit", ibx_n),
    ("IBX-V", "ib_break", "IB break with the gap, target 1 IB extension", ibx_v),
    ("OD-N", "opening_drive", "Dalton Open-Drive, hold to close", od_n),
    ("OD-T", "opening_drive", "Dalton Open-Drive, 30m trailing", od_t),
    ("OD-G", "opening_drive", "Gao et al. intraday momentum (last half-hour)", od_g),
    ("EMA-N", "trend_pullback", "Brooks first EMA20 pullback: stop entry, 50% at 1R, BE, run", ema_n),
    ("VA-N", "value_reversion", "Dalton 80% rule (value-area re-entry)", va_n),
    ("VW-N", "value_reversion", "VWAP 2-sigma fade to VWAP", vw_n),
    ("GAP-ON", "gap", "Williams Oops!, first profitable open (overnight)", gap_on),
    ("GAP-OI", "gap", "Williams Oops!, day-trade form", gap_oi),
    ("GAP-F", "gap", "Carter-style small-gap fill (1:1)", gap_f),
    ("SW-N", "sweep_reversal", "ICT sweep + displacement + FVG limit, partial, draw on liquidity", sw_n),
    ("R-82", "raschke", "Raschke 80-20, BE at 1R, out at close", r_82),
    ("R-HG", "raschke", "Raschke Holy Grail on 5m", r_hg),
    ("ON-I", "overnight", "Dalton overnight inventory correction", on_i),
    ("ON-F", "overnight", "Dalton failed auction at the overnight extreme", on_f),
]
