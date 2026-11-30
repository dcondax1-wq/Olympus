"""Empire news (research/empire/news/DESIGN.md). PAPER ONLY.  python -X utf8 research/empire/news/news2.py"""
import json, os, sys, collections, datetime as dt
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research/news")); sys.path.insert(0, ROOT)
import news as W  # noqa
from news import TICK, SPANS, walk, _rr, score
COSTS = {"base": (4, 4), "stress": (8, 6)}


def impulse(DY, d, m0):
    B = DY.B; r0 = DY.bar_at(d, m0)
    if r0 is None or r0 < 1: return None
    body = B["c"][r0] - B["o"][r0]
    if abs(body) < 0.5 * B["atr5"][r0 - 1]: return None
    return r0, (1 if body > 0 else -1)


def second(DY, d, m0, flat, cost, fade):
    x = impulse(DY, d, m0)
    if not x: return None
    r0, D = x; B = DY.B; o0 = B["o"][r0]
    for k in (r0 + 1, r0 + 2):
        if k + 1 >= len(B["o"]) or B["day"][k] != B["day"][r0]: return None
        thru = D * (B["c"][k] - o0) < 0
        pb = D * (B["c"][k] - B["o"][k]) < 0
        if fade and thru:
            ext = max(B["h"][r0:k + 1]) if D > 0 else min(B["l"][r0:k + 1])
            return _rr(B, k + 1, -D, ext + D * TICK, 2.0, flat, cost)
        if not fade and pb and not thru:
            stop = B["l"][k] - TICK if D > 0 else B["h"][k] + TICK
            return _rr(B, k + 1, D, stop, 2.0, flat, cost)
        if thru and not fade: return None
    return None


def drift(DY, d, cost):
    B = DY.B; a, z = DY.bar_at(d, 840), DY.bar_at(d, 865); e = DY.bar_at(d, 870)
    if None in (a, z, e): return None
    mv = B["c"][z] - B["o"][a]
    if abs(mv) < 0.5 * B["atr5"][a - 1]: return None
    D = 1 if mv > 0 else -1
    Wd = DY.window(d, 840, 870); hi, lo = B["h"][Wd].max(), B["l"][Wd].min()
    stop = (lo - TICK) if D > 0 else (hi + TICK)
    if abs(B["o"][e] - stop) > 125: return None
    return walk(B, e, D, stop, None, 955, cost)


def run(name, DY, d, cost):
    if name == "E1": return second(DY, d, 510, 630, cost, False)
    if name == "E2": return second(DY, d, 510, 630, cost, True)
    if name == "E3": return drift(DY, d, cost)
    if name == "E4": return second(DY, d, 840, 955, cost, False)


def main():
    EV = W.calendar(); B = W.N.bars(5); DY = W.Day(B)
    S = [d for d in DY.dates if "2021-11-01" <= d <= "2026-11-20" and dt.date.fromisoformat(d).weekday() < 5]
    e830 = sorted(d for d, s in EV.items() if s & {"CPI", "NFP", "PPI", "NFP_rule"} and d in DY.idx)
    fomc = sorted(d for d, s in EV.items() if "FOMC" in s and d in DY.idx)
    non = [d for d in S if d not in EV]
    res = {}
    for nm in ("E1", "E2", "E3", "E4"):
        days = fomc if nm in ("E3", "E4") else e830
        o = {}
        for ck, c in COSTS.items():
            T = [dict(t, day=d) for d in days for t in [run(nm, DY, d, c)] if t]
            o[ck] = score(T, S)
            if ck == "base": o["trades"] = [(t["day"], t["dir"], round(t["pnl"]), t["exit"]) for t in T]
        Tp = [dict(t, day=d) for d in non for t in [run(nm, DY, d, COSTS["base"])] if t]
        o["placebo"] = score(Tp, S)
        res[nm] = o
        print(nm, " | ".join(f"{sp}: n{o['base'][sp]['n']} PF {o['base'][sp]['pf']} ${o['base'][sp]['net']} (stress PF {o['stress'][sp]['pf']}; placebo n{o['placebo'][sp]['n']} PF {o['placebo'][sp]['pf']})" for sp in SPANS), "WF", o["base"]["walk_forward"], flush=True)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
main()
