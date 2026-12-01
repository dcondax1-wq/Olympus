"""Pre-registered hybrid exit plans (DESIGN.md): map + learned probs at entry -> legs [(weight, hook)].
hook = {"fix": target R | None (live), "locks": [(trigger R, stop R), ...], "cut_t": epoch | None}. PAPER RESEARCH ONLY.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import draws as DW  # noqa: E402
from engine import dol_map as DM  # noqa: E402

TICK = 0.25
CAP = 8.0
VARIANTS = ("P13", "P12", "P12BE", "EVT", "BLEND", "EVMAX", "TRAIL", "TRAILP", "CLEAR30", "CLEAR45", "REV15", "REV30")
PLAIN = {
    "P13": "1/3 off at the most likely draw (>= 2R), rest rides to today's target",
    "P12": "1/2 off at the most likely draw (>= 2R), rest rides to today's target",
    "P12BE": "1/2 off at the most likely draw, rest to today's target with stop to entry",
    "EVT": "one target = the pool with the best probability x R (where the market wants to go)",
    "BLEND": "target = half today's RR target + half the best probability x R pool",
    "EVMAX": "target = today's RR target, pushed further when a stronger draw sits beyond it",
    "TRAIL": "today's target; stop steps up behind each pool once it is swept",
    "TRAILP": "stop steps behind swept pools + 1/3 off at the most likely draw",
    "CLEAR30": "hold for the far target only on a clear, HTF-aligned draw (prob >= 30%), else take the near draw",
    "CLEAR45": "as CLEAR30 with prob >= 45%",
    "REV15": "exit early (once +1R) when the learned map says the other side is now 15 pts more likely",
    "REV30": "exit early when the learned map says the other side is now 30 pts more likely",
}
_C = {}
_REV = {}


def models():
    if "W" not in _C:
        _C["W"] = DW.models()
        _C["M"] = DW.dmap()
    return _C["M"], _C["W"]


def entry_pools(T, price, dr, risk):
    """Target-side unswept pools at fill time T (closed 5m bars only): [(R, q, pool)] sorted by R; q None w/o a model."""
    key = (int(T), round(float(price), 2), int(dr), round(float(risk), 4))
    if key in _C:
        return _C[key]
    M, W = models()
    n = M.n_at(T)
    m = M.at(n, float(price))
    DM.draw_probs(m, risk, W.get(DM.month_key(T)))
    out = sorted(((x["dist_pts"] / risk, x.get("prob"), x) for x in m["pools"] if not x["swept"] and x["side"] == dr),
                 key=lambda z: z[0])
    _C[key] = out
    return out


def _argmax(c, f):
    best, bv = None, None
    for z in c:
        v = f(z)
        if bv is None or v > bv:
            best, bv = z, v
    return best


def plan(name, T, price, dr, risk, TL, exit_t=None):
    """Legs for variant `name`; [(1.0, {})] = live. TL = the live target in R."""
    live = [(1.0, {})]
    P = entry_pools(T, price, dr, risk)
    C = [z for z in P if 1.0 <= z[0] <= CAP and z[1] is not None]
    ML = _argmax([z for z in C if z[0] >= 2.0 and z[0] < TL - 1e-9], lambda z: (z[1], -z[0]))
    EV = _argmax([z for z in C if z[0] >= 1.5], lambda z: z[1] * z[0])
    tk = TICK / risk
    if name in ("P13", "P12", "P12BE"):
        if ML is None:
            return live
        w = 1 / 3 if name == "P13" else 0.5
        rest = {"locks": [(ML[0], 0.0)]} if name == "P12BE" else {}
        return [(w, {"fix": ML[0]}), (1 - w, rest)]
    if name in ("EVT", "BLEND", "EVMAX"):
        if EV is None:
            return live
        r = EV[0] if name == "EVT" else 0.5 * TL + 0.5 * EV[0] if name == "BLEND" else max(TL, EV[0])
        return [(1.0, {"fix": min(r, CAP)})]
    if name in ("TRAIL", "TRAILP"):
        d = [z[0] for z in P if z[2]["tier"] <= 2 and 1.0 <= z[0] <= TL]
        locks = [(d[0] + tk, 0.0)] + [(d[i] + tk, d[i - 1]) for i in range(1, len(d))] if d else []
        if name == "TRAIL" or ML is None:
            return [(1.0, {"locks": locks})] if locks else live
        return [(1 / 3, {"fix": ML[0], "locks": locks}), (2 / 3, {"locks": locks})]
    if name in ("CLEAR30", "CLEAR45"):
        thr = 0.30 if name == "CLEAR30" else 0.45
        far = [z for z in C if z[0] >= 0.75 * min(TL, 4.0) and z[2]["clear"] and z[2]["htf_align"] >= 0 and z[1] >= thr]
        if far:
            return live
        near = _argmax([z for z in C if z[0] >= 1.5], lambda z: (z[1], -z[0]))
        if near is None:
            return live
        return [(1.0, {"fix": min(near[0], TL)})]
    if name in ("REV15", "REV30"):
        ct = rev_cut(T, price, dr, risk, exit_t, 0.15 if name == "REV15" else 0.30, name == "REV15")
        return [(1.0, {"cut_t": ct})] if ct else live
    raise ValueError(name)


def rev_scores(T, price, dr, risk, exit_t):
    """[(close_t, s_target, s_opposite, profit >= 1R)] at every 5m close from T + 15 min until the live exit."""
    key = (int(T), round(float(price), 2), int(dr), int(exit_t or 0))
    if key in _REV:
        return _REV[key]
    M, W = models()
    out = []
    if exit_t:
        n0 = M.n_at(int(T) + 900)
        n1 = M.n_at(int(exit_t) - 1)
        for n in range(max(n0, 50), n1 + 1):
            tc = int(M.tc[n - 1])
            if tc < T + 900 or tc >= exit_t:
                continue
            mdl = W.get(DM.month_key(tc))
            if mdl is None:
                break
            m = M.at(n)
            r = 2.0 * m["atr"]
            DM.draw_probs(m, r, mdl)
            st = max([x["prob"] for x in m["pools"] if not x["swept"] and x["side"] == dr and 0.5 <= x["dist_atr"] <= 10] or [0.0])
            so = max([x["prob"] for x in m["pools"] if not x["swept"] and x["side"] == -dr and 0.5 <= x["dist_atr"] <= 10] or [0.0])
            out.append((tc, st, so, (m["price"] - price) * dr >= risk))
    _REV[key] = out
    return out


def rev_cut(T, price, dr, risk, exit_t, margin, need_profit):
    for tc, st, so, prof in rev_scores(T, price, dr, risk, exit_t):
        if need_profit and not prof:
            continue
        if so - st >= margin:
            return tc
    return None
